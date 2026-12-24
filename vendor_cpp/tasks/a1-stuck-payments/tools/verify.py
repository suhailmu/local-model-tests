#!/usr/bin/env python3
"""Verify a task: the C++ reference passes every case; each naive variant is caught.

Usage: python3 -I verify.py <task_dir> <build_dir>
Compiles reference/solution.cpp into <build_dir> and runs every case. If tools/crosscheck_solution.hs
exists (an independent implementation, not model-facing), it is compiled and run too and must agree.
Then runs each naive variant (naive/variants.py --list) and prints the groups it fails.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

task = Path(sys.argv[1]).resolve()
build = Path(sys.argv[2]).resolve()
build.mkdir(parents=True, exist_ok=True)
meta = json.loads((task / "task.json").read_text())
groups = meta["groups"]


def same(a, b):
    if meta["compare"] == "tokens":
        return a.split() == b.split()
    return a == b


def cases():
    for g in groups:
        for f in sorted((task / "cases" / g).glob("*.in")):
            yield g, f, f.with_suffix(".out")


def run_solver(cmd, label, limit_s):
    failed = {}
    worst = 0.0
    outputs = {}
    for g, fin, fout in cases():
        t0 = time.time()
        try:
            r = subprocess.run(cmd, stdin=fin.open("rb"), capture_output=True, timeout=limit_s * 5)
            out = r.stdout.decode()
            ok = r.returncode == 0 and same(out, fout.read_text())
        except subprocess.TimeoutExpired:
            out, ok = "<timeout>", False
        dt = time.time() - t0
        worst = max(worst, dt)
        outputs[str(fin)] = out
        if not ok:
            failed.setdefault(g, []).append(fin.stem)
    passed = [g for g in groups if g not in failed]
    score = sum(groups[g] for g in passed) / sum(groups.values())
    return failed, score, worst, outputs


sub = subprocess.run
cpp = build / "ref_cpp"
r = sub(["clang++", "-std=c++20", "-O2", "-o", str(cpp), str(task / "reference/solution.cpp")], capture_output=True, text=True)
if r.returncode:
    sys.exit("C++ reference failed to compile:\n" + r.stderr)
solvers = [("ref-cpp", [str(cpp)], meta["limits"]["cpp"]["time_s"])]
xhs = task / "tools" / "crosscheck_solution.hs"
if xhs.exists():
    hs = build / "crosscheck_hs"
    (build / "hs").mkdir(exist_ok=True)
    r = sub(["ghc", "-O2", "-outputdir", str(build / "hs"), "-o", str(hs), str(xhs)], capture_output=True, text=True)
    if r.returncode:
        sys.exit("Haskell cross-check failed to compile:\n" + r.stderr + r.stdout)
    solvers.append(("xcheck-hs", [str(hs)], 4))

n_cases = sum(1 for _ in cases())
results = {}
for label, cmd, lim in solvers:
    failed, score, worst, outs = run_solver(cmd, label, lim)
    results[label] = outs
    status = "PASS all" if not failed else f"FAIL {failed}"
    print(f"{label:<10} {status}  ({n_cases} cases, score {score:.2f}, slowest case {worst*1000:.0f} ms, limit {lim} s)")
if len(results) > 1:
    a, b = list(results.values())[:2]
    print(f"C++ reference and cross-check agree on every case: {all(same(a[k], b[k]) for k in a)}")

variants = sub([sys.executable, "-I", str(task / "naive/variants.py"), "--list"], capture_output=True, text=True).stdout.split()
for v in variants:
    failed, score, _, _ = run_solver([sys.executable, "-I", str(task / "naive/variants.py"), v], v, 5)
    print(f"naive {v:<18} score {score:.2f}  fails: {', '.join(sorted(failed)) or 'NOTHING (not caught!)'}")
