"""Suite E tables from runs/<run-id>/results.jsonl (graded) and gen.jsonl: per arm mean score, per-task mean
score, cost per full pass, mean time per attempt, first-try compile rate; then integrity checks (finish_reason
'error', transport faults, served host, reasoning tokens) and each failed attempt's failed groups.
Usage: python3 -I everyday_table.py [run_id]"""
import collections
import json
import os
import sys

WT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUN = sys.argv[1] if len(sys.argv) > 1 else "everyday-cpp"
RUN_DIR = os.path.join(WT, "runs", RUN)
CFG = json.load(open(os.path.join(WT, "configs", "models_everyday.json")))
ARMS = [m["key"] for m in CFG["models"]]
HOST = {m["key"]: m["provider_name"] for m in CFG["models"]}
TASKS = ["e1-stock-holds", "e2-invoice-bugs", "e3-bank-csv", "e4-library-fines", "e5-speed-up-dedupe"]
SHORT = {t: t.split("-")[0] for t in TASKS}


def jl(name):
    p = os.path.join(RUN_DIR, name)
    return [json.loads(x) for x in open(p) if x.strip()] if os.path.isfile(p) else []


res = {r["key"]: r for r in jl("results.jsonl")}
gen = jl("gen.jsonl")
spent = sum(r.get("cost") or 0 for r in gen)
by_arm = collections.defaultdict(list)
for r in res.values():
    by_arm[r["model"]].append(r)

print(f"run {RUN}: {len(gen)} generation records, {len(res)} graded, spend ${spent:.4f}\n")
head = "| Arm | Attempts | Mean score | " + " | ".join(SHORT[t] for t in TASKS) + \
       " | Full passes | Cost (total) | Cost per attempt | Cost per full pass | Mean time per attempt | First-try compile |"
print(head)
print("|" + "---|" * (head.count("|") - 1))
for arm in ARMS:
    rs = by_arm.get(arm, [])
    if not rs:
        print(f"| {arm} | 0 |" + " |" * (len(TASKS) + 7))
        continue
    n = len(rs)
    mean = sum(r["score"] or 0 for r in rs) / n
    per = []
    for t in TASKS:
        s = [r["score"] or 0 for r in rs if r["task"] == t]
        per.append(f"{sum(s) / len(s):.2f} ({len(s)})" if s else "-")
    full = sum(1 for r in rs if (r["score"] or 0) >= 1.0)
    cost = sum(r.get("cost") or 0 for r in rs)
    wall = sum(r.get("wall_s") or 0 for r in rs) / n
    first = sum(1 for r in rs if r.get("compile_first_try")) / n
    cpp = f"${cost / full:.4f}" if full else "no full pass"
    print(f"| {arm} | {n} | {mean:.3f} | " + " | ".join(per) +
          f" | {full}/{n} | ${cost:.4f} | ${cost / n:.4f} | {cpp} | {wall:.0f} s | {first:.0%} |")

print("\nIntegrity checks")
bad = 0
for r in gen:
    for c in r.get("calls", []):
        issues = []
        if c.get("finish_reason") == "error" or c.get("native_finish_reason") == "error":
            issues.append("finish_reason error")
        if not c.get("ok"):
            issues.append(f"call not ok: http {c.get('http_status')} {str(c.get('error'))[:120]}")
        if c.get("served_provider") and c["served_provider"] != HOST[r["model"]]:
            issues.append(f"served by {c['served_provider']}")
        if c.get("finish_reason") == "length":
            issues.append("hit max_tokens")
        if r["model"] == "kimi-k3.1-pro-thinking-off" and (c.get("reasoning_tokens") or 0) > 0:
            issues.append(f"reasoning tokens {c['reasoning_tokens']}")
        if (c.get("http_attempts") or 1) > 1:
            issues.append(f"http attempts {c['http_attempts']} {c.get('http_statuses')}")
        if issues:
            bad += 1
            print(f"  {r['key']} {c.get('purpose')}: " + "; ".join(issues))
    if r.get("status") != "generated":
        bad += 1
        print(f"  {r['key']}: status {r.get('status')}")
print(f"  {bad} issue(s) in {len(gen)} records")

print("\nAttempts below 1.0 (failed groups; failure class)")
for arm in ARMS:
    for r in sorted(by_arm.get(arm, []), key=lambda x: (x["task"], x["repeat"])):
        if (r["score"] or 0) < 1.0:
            failed = [g for g, ok in (r.get("group_pass") or {}).items() if not ok]
            reasons = set()
            for g in failed:
                for c in (r.get("groups") or {}).get(g, {}).get("cases", []):
                    if not c.get("pass"):
                        reasons.add(c.get("reason"))
            print(f"  {arm} {SHORT[r['task']]} r{r['repeat']}: score {r['score']:.2f}; "
                  f"class {r.get('failure_class') or r.get('failure_gen')}; "
                  f"{'repaired; ' if r.get('repaired') else ''}failed {', '.join(failed) or '-'} "
                  f"({', '.join(sorted(x for x in reasons if x)) or '-'})")
