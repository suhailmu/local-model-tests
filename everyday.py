"""Five everyday C++ tasks (vendor_cpp/tasks2): same requests, repair message and held-out tests as Sonnet 5.5 had on 2026-12-11."""
import json,shutil,sys,tempfile
from common import *
sys.path.insert(0,str(ROOT/"vendor_cpp/harness"))
import core,execute
TASKS=ROOT/"vendor_cpp/tasks2"
REPAIR="Your program did not compile. Compiler output:\n\n```\n{err}\n```\n\nReply with the complete corrected source file in one fenced code block."  # harness/orchestrate.py REPAIR_TEXT
def build(task,code):
    d=tempfile.mkdtemp(prefix="cpp_"); return d,execute.compile_source(code,"cpp",d,bool(task.get("cpp_sanitize")))
def grade(task,code):
    d,b=build(task,code); gp=execute.run_groups(task,"cpp",b)[1] if b["ok"] else {}; shutil.rmtree(d,ignore_errors=True); return b,gp
if __name__=="__main__":
    tasks=core.load_tasks(str(TASKS))
    if sys.argv[1]=="check":
        for t in tasks:
            for kind in("reference","naive"):
                f=[x for x in (TASKS/t["id"]/kind).iterdir() if x.suffix==".cpp"][0]; b,gp=grade(t,f.read_text()); print(t["id"],kind,"compiled" if b["ok"] else "COMPILE FAIL",f"{sum(map(bool,gp.values()))}/{len(t['groups'])}")
        sys.exit()
    key,effort,reps=sys.argv[1],sys.argv[2],int(sys.argv[3]); p=RES/f"everyday.{key}.{effort}.jsonl"; done={json.loads(l)["id"] for l in p.open()} if p.exists() else set()
    with p.open("a") as f:
        for rep in range(1,reps+1):
            for t in tasks:
                i=f"{t['id']}#{rep}"
                if i in done: continue
                ms=[{"role":"system","content":core.system_prompt()},{"role":"user","content":core.user_prompt(t,"cpp")}]
                r=chat(key,ms,effort,32000); c=core.extract_code(r["content"],"cpp"); wall,out=r["wall"],r.get("out") or 0; first=False; rep_used=False; gp={}; log="" if c else "no code block"
                if c:
                    b,gp=grade(t,c); first=b["ok"]
                    if not first:
                        rep_used=True; r2=chat(key,ms+[{"role":"assistant","content":r["content"]},{"role":"user","content":REPAIR.format(err=b["stderr_head"])}],effort,32000)
                        wall+=r2["wall"]; out+=r2.get("out") or 0; c=core.extract_code(r2["content"],"cpp") or c; b,gp=grade(t,c); log="" if b["ok"] else b["stderr"][-1500:]
                n=len(t["groups"]); f.write(json.dumps(dict(id=i,code=c,wall=wall,out=out,done=r.get("done"),error=r.get("error"),first_compile=first,repair=rep_used,score=core.score_groups(t,gp),passed=sum(map(bool,gp.values())),total=n,solved=len(gp)>=n and all(gp.values()),groups=gp,log=log),ensure_ascii=False)+"\n"); f.flush()
                print(key,i,sum(map(bool,gp.values())),"/",n,f"{wall:.0f}s {out} tok",r.get("done"),"repair" if rep_used else "",r.get("error") or "",flush=True)
