#!/usr/bin/env python3
"""Dev-only checker for a task directory (the harness has its own runner).

usage: verify.py <task_dir> <cpp|hs> <source> [--sanitize] [--label NAME] [--kill-factor K]

Compiles the source (clang++ -std=c++20 -O2 | ghc -O2 -rtsopts), runs every case group listed
in task.json under the task's limits, and prints per-group pass/fail, worst time and peak RSS.
--sanitize (cpp): build with ASan+UBSan (no recovery) and run only the non-generated groups;
any sanitizer report or crash is a fail.
"""
import argparse, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path


def compile_src(task, lang, src, label, sanitize):
    out = task / "build" / f"verify_{label}"
    out.parent.mkdir(parents=True, exist_ok=True)
    if lang == "cpp":
        cmd = ["clang++", "-std=c++20", "-O2", "-o", str(out), str(src)]
        if sanitize:
            cmd[3:3] = ["-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
    else:
        cmd = ["ghc", "-O2", "-rtsopts", "-outputdir", str(out) + "_o", "-o", str(out), str(src)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("COMPILE FAILED\n" + r.stderr[-3000:])
    return out


def run_case(binary, lang, inp, limit_s, mem_mb, kill_factor):
    cmd = ["/usr/bin/time", "-l", str(binary)]
    if lang == "hs":
        cmd += ["+RTS", f"-M{mem_mb}m", "-RTS"]
    with open(inp, "rb") as fin, tempfile.TemporaryFile() as fout, tempfile.TemporaryFile() as ferr:
        t0 = time.monotonic()
        p = subprocess.Popen(cmd, stdin=fin, stdout=fout, stderr=ferr)
        try:
            p.wait(timeout=limit_s * kill_factor)
            killed = False
        except subprocess.TimeoutExpired:
            p.kill(); p.wait(); killed = True
        wall = time.monotonic() - t0
        fout.seek(0); ferr.seek(0)
        out = fout.read().decode(errors="replace")
        err = ferr.read().decode(errors="replace")
    m = re.search(r"(\d+)\s+maximum resident set size", err)
    rss_mb = int(m.group(1)) / 1048576 if m else float("nan")
    return out, err, wall, rss_mb, killed, p.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task_dir"); ap.add_argument("lang", choices=["cpp", "hs"]); ap.add_argument("source")
    ap.add_argument("--sanitize", action="store_true"); ap.add_argument("--label", default=None)
    ap.add_argument("--kill-factor", type=float, default=3.0)
    a = ap.parse_args()
    task = Path(a.task_dir).resolve()
    cfg = json.loads((task / "task.json").read_text())
    lim = cfg["limits"][a.lang]
    label = a.label or (Path(a.source).stem + "_" + a.lang + ("_san" if a.sanitize else ""))
    binary = compile_src(task, a.lang, Path(a.source).resolve(), label, a.sanitize)
    weights = cfg.get("weights_by_lang", {}).get(a.lang, cfg["groups"])
    generated = set(cfg.get("generated", []))
    score = total_w = 0.0
    for group, w in cfg["groups"].items():
        w = weights.get(group, w)
        if a.sanitize and group in generated:
            continue
        cases = sorted((task / "cases" / group).glob("*.in"))
        if not cases:
            print(f"{group:<14} NO CASES"); continue
        total_w += w
        ok, worst, peak, why = True, 0.0, 0.0, ""
        limit = lim["time_s"] * (5 if a.sanitize else 1)
        for inp in cases:
            exp = inp.with_suffix(".out").read_text().split()
            out, err, wall, rss, killed, rc = run_case(binary, a.lang, inp, limit, lim["mem_mb"], a.kill_factor)
            worst, peak = max(worst, wall), max(peak, rss if rss == rss else 0)
            reason = ""
            if killed: reason = f"killed after {wall:.2f}s"
            elif rc != 0:
                tag = "sanitizer" if ("Sanitizer" in err or "runtime error" in err) else ("heap" if "Heap exhausted" in err else f"exit {rc}")
                reason = f"{tag}"
            elif wall > limit: reason = f"time {wall:.2f}s > {limit}s"
            elif a.lang == "cpp" and rss > lim["mem_mb"]: reason = f"rss {rss:.0f}MB > {lim['mem_mb']}MB"
            elif out.split() != exp: reason = "wrong answer"
            if reason and ok:
                ok, why = False, f"{inp.name}: {reason}"
        if ok: score += w
        print(f"{group:<14} {'PASS' if ok else 'FAIL'}  worst {worst:6.2f}s  peak {peak:6.0f}MB  {why}")
    print(f"score {score:.1f}/{total_w:.1f}")


if __name__ == "__main__":
    main()
