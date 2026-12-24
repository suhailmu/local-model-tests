"""Dev check for e5: the old program (naive/solution.cpp, the spec), the Python oracle and the fast reference
must print the same bytes on every committed case and on extra random exports (fixed seeds).
Usage: python3 -I crosscheck_e5.py"""
import os
import random
import subprocess
import sys
import tempfile

TASK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "e5-speed-up-dedupe")
sys.path.insert(0, os.path.join(TASK, "dev"))
import make_cases  # noqa: E402
import model  # noqa: E402


def build(src, out):
    subprocess.run(["clang++", "-std=c++20", "-O2", "-o", out, src], check=True)


def run(binary, text):
    return subprocess.run([binary], input=text.encode(), capture_output=True, check=True).stdout.decode()


with tempfile.TemporaryDirectory() as tmp:
    old, ref = os.path.join(tmp, "old"), os.path.join(tmp, "ref")
    build(os.path.join(TASK, "naive", "solution.cpp"), old)
    build(os.path.join(TASK, "reference", "solution.cpp"), ref)
    inputs = []
    cdir = os.path.join(TASK, "cases")
    for g in sorted(os.listdir(cdir)):
        if g == "large":
            continue
        for fn in sorted(os.listdir(os.path.join(cdir, g))):
            if fn.endswith(".in"):
                with open(os.path.join(cdir, g, fn), newline="") as f:
                    inputs.append((f"{g}/{fn}", f.read()))
    rng = random.Random(5599)
    for i in range(40):
        n = rng.choice([50, 300, 2000, 8000])
        inputs.append((f"extra_{i}", make_cases.random_lines(rng, n, max(5, n // rng.choice([2, 5, 20])),
                                                             link=rng.choice([0.0, 0.1, 0.4]))))
    bad = 0
    for name, text in inputs:
        a, b, c = run(old, text), run(ref, text), model.solve(text)
        if not (a == b == c):
            bad += 1
            print("MISMATCH", name, "old==ref", a == b, "old==oracle", a == c)
    print(f"{len(inputs)} inputs, {bad} mismatches")
