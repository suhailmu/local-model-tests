"""Dev check: run each misreading in a task's dev/model.py (VARIANTS) on every case and print which groups
it fails. Proves the hidden groups discriminate each plausible wrong reading.
Usage: python3 -I variant_matrix.py <task_dir>"""
import importlib.util
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "harness"))
import core  # noqa: E402

task_dir = os.path.abspath(sys.argv[1])
spec = importlib.util.spec_from_file_location("model", os.path.join(task_dir, "dev", "model.py"))
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)
with open(os.path.join(task_dir, "task.json")) as f:
    task = json.load(f)
task["dir"] = task_dir
cases = core.list_cases(task)
generated = set(task.get("generated") or [])


skip_generated = "--skip-generated" in sys.argv


def run(flags):
    res = {}
    for g, lst in cases.items():
        if skip_generated and g in generated:
            res[g] = None
            continue
        ok = True
        for name, ip, op in lst:
            with open(ip, newline="") as f:
                text = f.read()
            with open(op, newline="") as f:
                exp = f.read()
            if not core.compare(task.get("compare", "exact"), exp, model.solve(text, **flags)):
                ok = False
                break
        res[g] = ok
    return res


rows = [("oracle", {})] + list(model.VARIANTS.items())
groups = list(task["groups"])
print(f"{'variant':28} " + " ".join(f"{g[:12]:>12}" for g in groups) + "   score")
for name, flags in rows:
    r = run(flags)
    score = core.score_groups(task, {g: v for g, v in r.items() if v is not None})
    cell = {True: "pass", False: "FAIL", None: "n/a"}
    print(f"{name:28} " + " ".join(f"{cell[r.get(g)]:>12}" for g in groups) + f"   {score:.2f}")
