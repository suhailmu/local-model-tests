"""C++ (4 tasks from an earlier test, same prompts, tests and one repair turn) and 8 Python tasks. Thinking high."""
import json,re,shutil,subprocess,sys,tempfile
from common import *
sys.path.insert(0,str(ROOT/"vendor_cpp/harness"))
PY=str(ROOT/".venv/bin/python"); HOME=str(Path.home())
def grade_py(task,code):
    d=Path(tempfile.mkdtemp(prefix="pytask_")).resolve(); (d/"solution.py").write_text(code); shutil.copy(ROOT/"pytasks"/task/"test_hidden.py",d)
    prof=f'(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "{d}") (literal "/dev/null"))(deny file-read* (subpath "{HOME}/.ssh") (subpath "{HOME}/Library/Keychains") (subpath "{HOME}/.aws"))'
    env={"PATH":"/usr/bin:/bin","HOME":str(d),"TMPDIR":str(d),"DSPY_CACHEDIR":str(d/"c"),"PYTHONDONTWRITEBYTECODE":"1"}
    try: p=subprocess.run(["sandbox-exec","-p",prof,PY,"-m","pytest","-q","-p","no:cacheprovider","--tb=line","test_hidden.py"],cwd=d,env=env,capture_output=True,text=True,timeout=120); o=p.stdout+p.stderr
    except subprocess.TimeoutExpired: o="TIMEOUT"
    n=len(re.findall(r"^def test_",(ROOT/"pytasks"/task/"test_hidden.py").read_text(),re.M)); m=re.search(r"(\d+) passed",o); k=int(m[1]) if m else 0
    shutil.rmtree(d,ignore_errors=True); return dict(passed=k,total=n,solved=k==n,log=o[-1500:])
def pycode(t):
    b=re.findall(r"^```[ \t]*(?:python|py)?[ \t]*\n(.*?)^```",t,re.S|re.M); return max(b,key=len) if b else None
if __name__=="__main__":
    key,reps=sys.argv[1],int(sys.argv[2]); which=sys.argv[3] if len(sys.argv)>3 else "both"; effort=sys.argv[4] if len(sys.argv)>4 else "high"
    p=RES/f"code.{key}.{effort}.jsonl"; done={json.loads(l)["id"] for l in p.open()} if p.exists() else set(); f=p.open("a")
    def save(r): f.write(json.dumps(r,ensure_ascii=False)+"\n"); f.flush(); print(key,r["id"],r["passed"],"/",r["total"],f"{r['wall']:.0f}s {r['out']} tok",r.get("done"),flush=True)
    for rep in range(1,reps+1):
        if which in("both","py"):
            for t in sorted(x.name for x in (ROOT/"pytasks").iterdir() if x.is_dir()):
                i=f"{t}#{rep}"
                if i in done: continue
                r=chat(key,[{"role":"system","content":"You are an expert Python programmer. Python 3.13. Reply with exactly one complete module in one fenced ```python code block."},{"role":"user","content":(ROOT/"pytasks"/t/"prompt.md").read_text()}],effort,32000)
                c=pycode(r["content"]); g=grade_py(t,c) if c else dict(passed=0,total=1,solved=False,log="no code block")
                save(dict(id=i,lang="py",code=c,**{k:r.get(k) for k in("wall","out","done","gen_s","error")},**g))
        if which in("both","cpp"):
            import core,execute
            for task in core.load_tasks(str(ROOT/"vendor_cpp/tasks")):
                i=f"{task['id']}#{rep}"
                if i in done: continue
                ms=[{"role":"system","content":core.system_prompt()},{"role":"user","content":core.user_prompt(task,"cpp")}]
                r=chat(key,ms,effort,32000); c=core.extract_code(r["content"],"cpp"); wall,out=r["wall"],r.get("out") or 0; rep_used=False; d=tempfile.mkdtemp(prefix="cpp_"); log=""; s=0.0; gp={}
                if c:
                    b=execute.compile_source(c,"cpp",d,bool(task.get("cpp_sanitize")))
                    if not b["ok"]:
                        rep_used=True; r2=chat(key,ms+[{"role":"assistant","content":r["content"]},{"role":"user","content":"The program did not compile. Compiler output:\n\n"+b["stderr_head"]+"\n\nFix it. Reply with exactly one complete source file in one fenced code block."}],effort,32000)
                        wall+=r2["wall"]; out+=r2.get("out") or 0; c=core.extract_code(r2["content"],"cpp") or c; shutil.rmtree(d); d=tempfile.mkdtemp(prefix="cpp_"); b=execute.compile_source(c,"cpp",d,bool(task.get("cpp_sanitize")))
                    if b["ok"]: _,gp=execute.run_groups(task,"cpp",b); s=core.score_groups(task,gp)
                    else: log=b["stderr"][-1500:]
                else: log="no code block"
                shutil.rmtree(d,ignore_errors=True); n=len(task["groups"])
                save(dict(id=i,lang="cpp",code=c,wall=wall,out=out,done=r.get("done"),gen_s=r.get("gen_s"),error=r.get("error"),repair=rep_used,score=s,passed=sum(map(bool,gp.values())),total=n,solved=bool(gp) and all(gp.values()),groups=gp,log=log))
