"""python run.py MODEL  -> results/<item>.<model>.json (skips what exists). Prints no answers, so the judge stays blind."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).parent; sys.path.insert(0,str(H.parent)); R=H/"results"; R.mkdir(exist_ok=True)
SYSTEM="You are a careful senior engineer. Answer from the text of the request only. Do not use tools and do not run commands."
def schedule_text(p):
    L=["Plan these jobs on one computer so that the last job ends as early as possible.","","JOBS (minutes, GPU, memory in GB, CPU cores, jobs that must end first)"]
    for j,d in p["jobs"].items(): L.append(f"- {j}: {d['minutes']} min, GPU {'yes' if d['gpu'] else 'no'}, {d['memory']} GB, {d['cores']} cores, after: {', '.join(d['after']) or 'nothing'}"+(f"; cannot start before minute {d['not_before']}" if d.get("not_before") else ""))
    b=p["blocked"]; c=p["limits"]
    L+=["","RULES",f"- Jobs can run at the same time. At each moment: at most one job on the GPU, at most {c['memory']} GB of memory and at most {c['cores']} cores in total.",
        "- A job runs without a pause from its start to its end. It can start at the minute when another job ends.",f"- The computer is not available from minute {b[0]} to minute {b[1]}. No job can run in that time, also not in part."]
    if p.get("deadline"): L.append(f"- The last job must end at minute {p['deadline']} or earlier.")
    L+=["- If no plan can obey all the rules, say so.","","Start minutes are whole numbers, and the plan starts at minute 0. End your answer with one JSON object and nothing after it:",'{"possible": true, "start": {"<job>": <minute>, ...}, "last_job_ends": <minute>}','or {"possible": false, "reason": "<one sentence>"}']
    return "\n".join(L)
def items():
    c=(H/"challenge.md").read_text(); out=[("plan1",c),("plan2",c)]
    return out+[(o["id"],schedule_text(o["problem"])) for o in json.loads((H/"schedules.json").read_text())]
def cloud(model,text):
    d=tempfile.mkdtemp(prefix="plan-"); env={k:v for k,v in os.environ.items() if not k.startswith("CLAUDE")}; t=time.time()
    if model=="codex":
        o=Path(d)/"o.md"; r=subprocess.run(["codex","exec","--ephemeral","--ignore-user-config","--ignore-rules","--skip-git-repo-check","-s","read-only","-C",d,"-m","gpt-6-astra","-c","model_reasoning_effort=high","--json","-o",str(o),SYSTEM+"\n\n"+text],capture_output=True,text=True,env=env,stdin=subprocess.DEVNULL,timeout=1500)
        ran=r.stdout.count('"command_execution"'); return dict(content=o.read_text() if o.exists() else "",tools=ran,error=None if o.exists() else (r.stdout+r.stderr)[-400:],wall=time.time()-t)
    r=subprocess.run(["claude","-p","--safe-mode","--model",model,"--effort","high","--tools","","--strict-mcp-config","--no-session-persistence","--system-prompt",SYSTEM,"--output-format","json"],input=text,capture_output=True,text=True,env=env,cwd=d,timeout=1500)
    try: j=json.loads(r.stdout); j=j[-1] if isinstance(j,list) else j
    except Exception: return dict(content="",error=(r.stdout+r.stderr)[-400:],wall=time.time()-t)
    return dict(content=j.get("result","") if not j.get("is_error") else "",error=j.get("result") if j.get("is_error") else None,models=list((j.get("modelUsage") or {}).keys()),turns=j.get("num_turns"),out=(j.get("usage") or {}).get("output_tokens"),wall=time.time()-t)
def local(model,text):
    from common import chat
    r=chat(model,[{"role":"system","content":SYSTEM},{"role":"user","content":text}],"high",32000); r["thinking"]=len(r.get("thinking") or ""); return r
def one(a):
    model,(i,text)=a; p=R/f"{i}.{model}.json"
    if p.exists(): return f"{i} {model} exists"
    r=(local if model in("glimmer","qwen4") else cloud)(model,text)
    if r.get("error"): return f"{i} {model} ERROR {str(r['error'])[:200]}"
    p.write_text(json.dumps(r,ensure_ascii=False)); return f"{i} {model} ok {r['wall']:.0f}s words {len(r['content'].split())} done {r.get('done')} out {r.get('out')} tools {r.get('tools')} {r.get('models','')}"
if __name__=="__main__":
    m=sys.argv[1]; w=1 if m in("glimmer","qwen4") else 4
    with ThreadPoolExecutor(w) as ex:
        for x in ex.map(one,[(m,i) for i in items()]): print(x,flush=True)
