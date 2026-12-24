"""Dev check: the example input and output shown in each task's prompt.md must be exactly cases/sample/1.in
and 1.out (the sample group tests what the model was shown). Usage: python3 -I check_samples.py"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = 0
for t in sorted(os.listdir(ROOT)):
    p = os.path.join(ROOT, t, "prompt.md")
    if not os.path.isfile(p):
        continue
    with open(p, newline="") as f:
        prompt = f.read()
    blocks = re.findall(r"^```[a-z]*\n(.*?)^```$", prompt, re.S | re.M)
    with open(os.path.join(ROOT, t, "cases", "sample", "1.in"), newline="") as f:
        sin = f.read()
    with open(os.path.join(ROOT, t, "cases", "sample", "1.out"), newline="") as f:
        sout = f.read()
    ok_in = sin in blocks
    ok_out = sout in blocks
    bad += not (ok_in and ok_out)
    print(f"{t:22} sample input shown: {ok_in}  sample output shown: {ok_out}")
print("OK" if not bad else f"{bad} task(s) with a sample mismatch")
