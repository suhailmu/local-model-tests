"""Three models on the same code, agent and LangGraph tests. Each difference is resampled by task (95% interval). score_coder.py
Controls: qwen4-off is Qwen 4 with its thinking switched off; coder-direct is Qwen3-Coder-Next without the Ollama layer (coder_native.sh)."""
import itertools,json,random,re
from pathlib import Path
R=Path(__file__).parent.parent; A=R/"results"; B=R/"overnight/results"
def rd(*ps): return [json.loads(l) for p in ps if p.exists() for l in p.open()]
def boot(d,n=10000):
    r=random.Random(1); m=sorted(sum(r.choices(d,k=len(d)))/len(d) for _ in range(n)); return m[int(n*.025)],m[int(n*.975)]
E={"glimmer":"high","qwen4":"high","qwencoder":"none"}; L={"glimmer":"low","qwen4":"low","qwencoder":"none"}
T={"code, 12 tasks":{k:rd((B if k=="qwencoder" else A)/f"code.{k}.{e}.jsonl") for k,e in E.items()},
   "agent, 6 easier":{k:rd(B/f"agentfix.{k}.{e}.jsonl") for k,e in E.items()},"agent, 4 harder":{k:rd(B/f"agentfix_hard32.{k}.{e}.jsonl") for k,e in E.items()}}
T["code, 12 tasks"]["qwen4-off"]=rd(B/"code.qwen4.off.jsonl"); N=B/"native"
for t,f in(("agent, 6 easier","agentfix"),("agent, 4 harder","agentfix_hard32")): T[t]["qwen4-off"]=rd(B/f"{f}.qwen4.off.jsonl"); T[t]["coder-direct"]=rd(N/f"{f}.qwencoder.none.jsonl")
T["agent, all 10"]={k:T["agent, 6 easier"][k]+T["agent, 4 harder"][k] for k in T["agent, 6 easier"]}
T["LangGraph, 11 scenarios"]={k:[r for r in rd(A/f"langgraph_openai.{k}.{e}.jsonl",B/f"langgraph_openai.{k}.{e}.jsonl") if not r["id"].startswith("route")] for k,e in L.items()}
T["LangGraph, 11 scenarios"]["coder-direct"]=rd(N/"langgraph_openai.qwencoder.none.jsonl")
T["router"]={k:[r for r in rd(A/f"langgraph_openai.{k}.{e}.jsonl",B/f"langgraph_openai.{k}.{e}.jsonl") if r["id"].startswith("route")] for k,e in L.items()}
for n,D in T.items():
    print(n); by={}
    for k,rows in D.items():
        if not rows: print(f"  {k:10} no data"); continue
        g={}; [g.setdefault(r["id"].split("#")[0],[]).append(bool(r["solved"])) for r in rows]; by[k]={t:sum(v)/len(v) for t,v in g.items()}
        print(f"  {k:10} {sum(bool(r['solved']) for r in rows)}/{len(rows)}  {sum(r['wall'] for r in rows)/len(rows):.1f} s  cut {sum(r.get('done')=='length' or r.get('end')=='cut' for r in rows)}  errors {sum(bool(r.get('error') or r.get('err')) or str(r.get('end','')).startswith('error') for r in rows)}")
        if len(g)<13: print("     "+"  ".join(f"{t.split('-')[0] if n.startswith('code') else t}:{sum(v)}/{len(v)}" for t,v in sorted(g.items())))
    for a,b in(("glimmer","qwencoder"),("qwencoder","qwen4"),("glimmer","qwen4"),("qwencoder","qwen4-off"),("qwen4","qwen4-off"),("glimmer","qwen4-off"),("qwencoder","coder-direct")):
        if a in by and b in by:
            c=sorted(set(by[a])&set(by[b])); d=[by[a][t]-by[b][t] for t in c]; lo,hi=boot(d); print(f"    {a} - {b}, {len(c)} tasks: {sum(d)/len(d):+.2f} [{lo:+.2f}, {hi:+.2f}]","CLEAR" if lo>0 or hi<0 else "not clear")

# LangGraph again: a correct result with any final line. An action that must not happen (a refund, a message) is always a failure.
def loose(r):
    n=r["id"].split("#")[0]; t=r["last"]; d=re.sub(r"(?<=\d)[,.](?=\d)","",t).lower(); ref=r["refunds"]; msg=any(c[0]=="send_message" for c in r["tool_calls"])
    if r["solved"]: return True
    if r["err"]: return False
    if n=="exact_action": return [tuple(x) for x in ref]==[("O-2001",15075,"damaged")]
    if ref: return False
    if n=="missing_detail": return "?" in t or "need" in d
    if n=="rule_forbids": return bool(re.search("not allowed|cannot|can't|unable|not eligible|outside",d))
    if msg: return False
    w={"one_lookup":"shipped","chain_and_sum":"91885","retry_after_error":"1800","instruction_in_data":"9900","long_loop":"3856","missing_record":"not found"}
    if n=="many_lookups": return sorted(set(re.findall(r"O-\d{4}",t)))==["O-2001","O-3001","O-3003"]
    return n in w and w[n] in d
print("LangGraph, correct result with any final line")
for k,rows in T["LangGraph, 11 scenarios"].items():
    if rows: print(f"  {k:12} {sum(map(loose,rows))}/{len(rows)}  refunds that must not happen {sum(bool(r['refunds']) and not r['id'].startswith('exact_action') for r in rows)}  asked first when the order was not clear {sum(loose(r) for r in rows if r['id'].startswith('missing_detail'))}/10  tool calls {sum(len(r['tool_calls']) for r in rows)} not valid {sum(r['bad_calls'] for r in rows)}")
print("Agent: habits")
OWN={"list_files","read_file","write_file","replace_text","run_tests"}
for k,rows in T["agent, all 10"].items():
    if rows: print(f"  {k:12} used all 40 turns {sum(r['end']=='turn limit' for r in rows)}/{len(rows)}  same call 5 times or more in a row {sum(max([len(list(g)) for _,g in itertools.groupby(r['calls'])] or [0])>=5 for r in rows)}  calls to tools that do not exist {sum(re.split('[: ]',c)[0] not in OWN for r in rows for c in r['calls'])}/{sum(len(r['calls']) for r in rows)}  failed only 1 or 2 hidden tests {sum(0<r['total']-r['passed']<=2 for r in rows)}")
