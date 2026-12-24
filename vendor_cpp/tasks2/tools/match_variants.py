"""Dev diagnosis: run a compiled answer on a task's committed cases and report, per case where it is wrong,
which listed wrong readings (dev/model.py VARIANTS) give exactly its output.
Usage: python3 -I match_variants.py <task_dir> <binary> [group ...]"""
import importlib.util
import os
import subprocess
import sys

task_dir, binary = sys.argv[1], sys.argv[2]
groups = sys.argv[3:]
spec = importlib.util.spec_from_file_location("model", os.path.join(task_dir, "dev", "model.py"))
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)
cases = os.path.join(task_dir, "cases")


def norm(s):
    return [ln.rstrip() for ln in s.replace("\r\n", "\n").rstrip("\n").split("\n")]


for g in groups or sorted(os.listdir(cases)):
    gd = os.path.join(cases, g)
    if g.startswith("large") or not os.path.isdir(gd):
        continue
    for f in sorted(x for x in os.listdir(gd) if x.endswith(".in")):
        raw = open(os.path.join(gd, f), "rb").read()
        got = subprocess.run([binary], input=raw, capture_output=True, timeout=20).stdout.decode(errors="replace")
        want = open(os.path.join(gd, f[:-3] + ".out"), newline="").read()
        if norm(got) == norm(want):
            continue
        text = raw.decode("utf-8", errors="surrogateescape")
        same = [name for name, flags in model.VARIANTS.items() if norm(model.solve(text, **flags)) == norm(got)]
        gl, wl = norm(got), norm(want)
        first = next((i for i in range(max(len(gl), len(wl))) if (gl[i:i + 1] or [None]) != (wl[i:i + 1] or [None])), None)
        print(f"{g}/{f}: wrong; matches variants: {same or 'none'}")
        if first is not None:
            print(f"   first difference at line {first + 1}: got {gl[first:first + 1]} want {wl[first:first + 1]}")
