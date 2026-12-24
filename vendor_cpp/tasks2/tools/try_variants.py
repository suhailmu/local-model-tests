"""Dev helper: run a task's dev/model.py on one input file, and every variant; show which differ.
Usage: python3 -I try_variants.py <task_dir> <input_file>"""
import importlib.util
import os
import sys

task_dir, inp = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location("model", os.path.join(task_dir, "dev", "model.py"))
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)
with open(inp, newline="") as f:
    text = f.read()
ok = model.solve(text)
print(ok, end="")
print("----")
for name, flags in model.VARIANTS.items():
    out = model.solve(text, **flags)
    print(f"{name:28} {'same' if out == ok else 'DIFF: ' + out.replace(chr(10), ' | ')}")
