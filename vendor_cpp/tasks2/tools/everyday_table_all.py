"""Suite E tables across every run dir that holds suite-E attempts (round 1 and round 2), latest record per key.
Per arm: repeats held per task, mean score (all attempts, and repeats 1-3 only, the set every arm has), per-task
mean, full passes, cost per attempt, mean time, first-try compile, mean output and reasoning tokens. Then
integrity checks (finish_reason 'error', truncation, transport, served host, reasoning tokens where thinking is
off) and every attempt below 1.0 with its failed groups.
Usage: python3 -I everyday_table_all.py"""
import collections
import json
import os

WT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNS = {"everyday-cpp": "models_everyday.json", "everyday-cpp-v4pro": "models_everyday.json",
        "everyday-cpp-flash128k": "models_everyday_128k.json"}
TASKS = ["e1-stock-holds", "e2-invoice-bugs", "e3-bank-csv", "e4-library-fines", "e5-speed-up-dedupe"]
SHORT = {t: t.split("-")[0] for t in TASKS}
ORDER = ["claude-sonnet-5.5", "claude-haiku-5.5", "kimi-k2.7-code", "kimi-k3.1-pro-thinking-off",
         "kimi-k3.1-pro-effort-low", "deepseek-v4.1-flash", "deepseek-v4-pro"]
LABEL = {"deepseek-v4.1-flash": "deepseek-v4.1-flash (128k)"}


def jl(path):
    return [json.loads(x) for x in open(path) if x.strip()] if os.path.isfile(path) else []


host, cap, gen, res, src = {}, {}, {}, {}, {}
for run, cfgname in RUNS.items():
    cfg = json.load(open(os.path.join(WT, "configs", cfgname)))
    for m in cfg["models"]:
        host[m["key"]] = m["provider_name"]
        cap[(run, m["key"])] = cfg["max_tokens"]
    for r in jl(os.path.join(WT, "runs", run, "gen.jsonl")):
        gen[r["key"]] = r
        src[r["key"]] = run
    for r in jl(os.path.join(WT, "runs", run, "results.jsonl")):
        res[r["key"]] = r

by_arm = collections.defaultdict(list)
for k, r in res.items():
    if r["task"] in TASKS:
        by_arm[r["model"]].append(r)
arms = [a for a in ORDER if a in by_arm] + sorted(a for a in by_arm if a not in ORDER)

print(f"{len(gen)} generation records (latest per key), {len(res)} graded; spend "
      f"${sum(g.get('cost') or 0 for g in gen.values()):.4f}\n")
print("Repeats held per arm and task")
for arm in arms:
    reps = {t: sorted(r["repeat"] for r in by_arm[arm] if r["task"] == t) for t in TASKS}
    print(f"  {arm}: " + "; ".join(f"{SHORT[t]} {','.join(map(str, v)) or '-'}" for t, v in reps.items()))

head = ("| Arm | Attempts | Mean score | Mean, repeats 1-3 | " + " | ".join(SHORT[t] for t in TASKS) +
        " | Full passes | Cost per attempt | Mean time | First-try compile | Output tokens (reasoning) |")
print("\n" + head)
print("|" + "---|" * (head.count("|") - 1))
for arm in arms:
    rs = by_arm[arm]
    n = len(rs)
    mean = sum(r["score"] or 0 for r in rs) / n
    r13 = [r for r in rs if r["repeat"] <= 3]
    m13 = sum(r["score"] or 0 for r in r13) / len(r13)
    per = []
    for t in TASKS:
        s = [r["score"] or 0 for r in rs if r["task"] == t]
        per.append(f"{sum(s) / len(s):.2f}" if s else "-")
    full = sum(1 for r in rs if (r["score"] or 0) >= 1.0)
    gs = [gen[r["key"]] for r in rs]
    cost = sum(g.get("cost") or 0 for g in gs)
    wall = sum(g.get("wall_s") or 0 for g in gs) / n
    first = sum(1 for g in gs if g.get("compile_first_try"))
    out = sum((g.get("tokens") or {}).get("completion") or 0 for g in gs) / n
    rea = sum((g.get("tokens") or {}).get("reasoning") or 0 for g in gs) / n
    print(f"| {LABEL.get(arm, arm)} | {n} | {mean:.3f} | {m13:.3f} ({len(r13)}) | " + " | ".join(per) +
          f" | {full}/{n} | ${cost / n:.4f} | {wall:.0f} s | {first}/{n} | {out:,.0f} ({rea:,.0f}) |")

print("\nIntegrity checks")
bad = 0
for k, r in sorted(gen.items()):
    if r["task"] not in TASKS:
        continue
    issues = []
    if r.get("status") != "generated":
        issues.append(f"status {r.get('status')}")
    if r.get("failure_gen"):
        issues.append(f"failure_gen {r['failure_gen']}")
    for c in r.get("calls", []):
        p = c.get("purpose")
        if c.get("finish_reason") == "error" or c.get("native_finish_reason") == "error":
            issues.append(f"{p}: finish_reason error")
        if c.get("finish_reason") == "length" or (c.get("completion_tokens") or 0) >= cap[(src[k], r["model"])]:
            issues.append(f"{p}: hit max_tokens")
        if not c.get("ok"):
            issues.append(f"{p}: call not ok http {c.get('http_status')} {str(c.get('error'))[:100]}")
        if c.get("served_provider") and c["served_provider"] != host[r["model"]]:
            issues.append(f"{p}: served by {c['served_provider']}")
        if r["model"].endswith("thinking-off") and (c.get("reasoning_tokens") or 0) > 0:
            issues.append(f"{p}: reasoning tokens {c['reasoning_tokens']}")
        if (c.get("http_attempts") or 1) > 1:
            issues.append(f"{p}: http attempts {c['http_attempts']} {c.get('http_statuses')}")
    if issues:
        bad += 1
        print(f"  {k}: " + "; ".join(issues))
print(f"  {bad} record(s) with notes")

print("\nAttempts below 1.0 (failed groups; failure class)")
for arm in arms:
    for r in sorted(by_arm[arm], key=lambda x: (x["task"], x["repeat"])):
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
