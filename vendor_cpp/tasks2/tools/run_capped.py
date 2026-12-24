"""Paid generation for suite E under a real spend cap. The harness guard reserves each block's worst case
(32,000 output tokens plus a repair and a retry: ~$1.12 for one $10/M attempt), which cannot enforce a $1.50 cap,
so this runs one (repeat, task) at a time through harness/run.py and starts one only if
    spend so far + projected cost <= CAP,
where the projection is 1.3 x the costliest earlier repeat of the same task, or PRIOR for a task's first repeat.
A task skipped once is skipped in later repeats too (run.py --repeats r would also fill the gap).
Every arm gets every (repeat, task) it runs, so arms stay comparable. Writes runs/<run-id>/stages.json.
Usage: python3 -I run_capped.py [max_repeat]   (generation only; grade afterwards with run.py --grade-only)"""
import json
import os
import subprocess
import sys

WT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(WT, "harness"))
import core  # noqa: E402
import orchestrate  # noqa: E402

CONFIG = os.path.join(WT, "configs", "models_everyday.json")
TASKS_DIR = os.path.join(WT, "tasks2")
RUN_ID = "everyday-cpp"
RUN_DIR = os.path.join(WT, "runs", RUN_ID)
CAP = 1.50
PRIOR = 0.30
MARGIN = 1.3
TASKS = ["e1-stock-holds", "e2-invoice-bugs", "e3-bank-csv", "e4-library-fines", "e5-speed-up-dedupe"]


def records():
    return orchestrate.read_jsonl(os.path.join(RUN_DIR, "gen.jsonl"))


def spent():
    return sum((r.get("cost") or 0.0) for r in records())


def stage_cost(task, rep):
    return sum((r.get("cost") or 0.0) for r in records() if r.get("task") == task and r.get("repeat") == rep)


def main():
    max_rep = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    with open(CONFIG) as f:
        cfg = json.load(f)
    os.makedirs(RUN_DIR, exist_ok=True)
    keys = [core.attempt_key(m["key"], t, "cpp", r) for r in range(1, cfg["repeats"] + 1) for t in TASKS
            for m in cfg["models"]]
    p = os.path.join(RUN_DIR, "plan.json")
    have = set(json.load(open(p)).get("keys", [])) if os.path.isfile(p) else set()
    with open(p, "w") as f:
        json.dump({"keys": sorted(have | set(keys))}, f, indent=1)
    sp = os.path.join(RUN_DIR, "stages.json")
    stages = json.load(open(sp)) if os.path.isfile(sp) else []
    skipped = {s["task"] for s in stages if s["decision"] == "skipped"}
    done = {(s["task"], s["repeat"]) for s in stages if s["decision"] == "ran"}
    for rep in range(1, max_rep + 1):
        for task in TASKS:
            if (task, rep) in done:
                continue
            if task in skipped:
                stages.append({"repeat": rep, "task": task, "decision": "skipped", "reason": "skipped earlier"})
                continue
            prev = [stage_cost(task, r) for r in range(1, rep)]
            proj = MARGIN * max(prev) if prev else PRIOR
            before = spent()
            entry = {"repeat": rep, "task": task, "spent_before": round(before, 5), "projected": round(proj, 5)}
            if before + proj > CAP:
                entry.update(decision="skipped", reason=f"spent {before:.4f} + projected {proj:.4f} > cap {CAP}")
                skipped.add(task)
                print(f"skip r{rep} {task}: {entry['reason']}", flush=True)
            else:
                print(f"run r{rep} {task}: spent {before:.4f}, projected {proj:.4f}", flush=True)
                proc = subprocess.run([sys.executable, "-I", os.path.join(WT, "harness", "run.py"), "--config", CONFIG,
                                       "--tasks-dir", TASKS_DIR, "--run-id", RUN_ID, "--paid", "--no-grade",
                                       "--repeats", str(rep), "--tasks", task])
                entry.update(decision="ran", exit=proc.returncode, cost=round(stage_cost(task, rep), 5),
                             spent_after=round(spent(), 5))
                print(f"  r{rep} {task}: cost {entry['cost']:.4f}, spent {entry['spent_after']:.4f}", flush=True)
            stages.append(entry)
            with open(sp, "w") as f:
                json.dump(stages, f, indent=1)
    print(f"done: spent {spent():.4f} of cap {CAP}", flush=True)


if __name__ == "__main__":
    main()
