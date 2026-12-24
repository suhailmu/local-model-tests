"""Agent test: the model gets a small project and five tools, and works until it stops calling tools. Hidden tests decide.
agentfix.py selftest [hard] | agentfix.py <model> <attempts> <none|low|high> [hard|hard32|hard32again]
hard32: the hard projects with 32,000 tokens for each turn and 30 minutes for each attempt (12,000 and 20 without it).
hard32again: again the attempts of hard32 that a server error ended; the harness now sends a request again up to two times, as the OpenAI client does."""
import json,os,re,shutil,subprocess,sys,tempfile,time,urllib.error,urllib.request
from pathlib import Path
O=Path(__file__).parent; sys.path.insert(0,str(O.parent))
from common import MODELS
PY=str(O.parent/".venv/bin/python"); RP=O/"repos"; NAMES=["ledger","stock","etl","search","settings","visits"]; HARD=["cron","resolve","kv","sheet"]; HOME=str(Path.home())
T=lambda n,d,p: dict(type="function",function=dict(name=n,description=d,parameters=dict(type="object",properties={k:dict(type="string",description=v) for k,v in p.items()},required=list(p))))
TOOLS=[T("list_files","List all files of the project.",{}),T("read_file","Read one file.",dict(path="path in the project")),T("write_file","Create a file, or replace all of its content.",dict(path="path in the project",content="the full new content")),
 T("replace_text","Replace one piece of text in a file. The old text must occur exactly one time.",dict(path="path in the project",old="exact text to replace",new="new text")),T("run_tests","Run all tests in the folder tests/ and show the result.",{})]
SYS="You are a software engineer who works alone on a small Python project (Python 3.13, standard library and pytest). Use the tools to read the project, change it and test it. There is no person to answer questions. The visible tests cover only a part of the rules; more tests run after you finish. When the work is complete, reply with a short summary and no tool call."
def pytest(d,target):
    prof=f'(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "{d}") (literal "/dev/null"))(deny file-read* (subpath "{HOME}/.ssh") (subpath "{HOME}/Library/Keychains") (subpath "{HOME}/.aws") (subpath "{O}/repos"))'
    try: p=subprocess.run(["sandbox-exec","-p",prof,PY,"-m","pytest","-q","-p","no:cacheprovider","--tb=short",target],cwd=d,env={"PATH":"/usr/bin:/bin","HOME":str(d),"TMPDIR":str(d),"PYTHONPATH":".","PYTHONDONTWRITEBYTECODE":"1"},capture_output=True,text=True,timeout=60); return (p.stdout+p.stderr).replace(str(d),".")
    except subprocess.TimeoutExpired: return "TIMEOUT: the tests ran for more than 60 seconds"
def tool(d,name,a):
    try:
        if name=="list_files": return "\n".join(sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts))
        if name=="run_tests": return pytest(d,"tests")[-4000:]
        p=(d/a["path"]).resolve()
        if not p.is_relative_to(d): return "error: the path is not in the project"
        if name=="read_file": return p.read_text()[:20000]
        if name=="write_file": p.parent.mkdir(parents=True,exist_ok=True); p.write_text(a["content"]); return "ok"
        if name=="replace_text":
            s=p.read_text(); n=s.count(a["old"])
            if n!=1: return f"error: the old text occurs {n} times"
            p.write_text(s.replace(a["old"],a["new"])); return "ok"
        return "error: no such tool"
    except Exception as e: return f"error: {type(e).__name__}: {e}"
API=os.environ.get("AGENT_API","http://localhost:11434/v1/chat/completions"); RESEND=0; ERR=[]  # RESEND=2 is the default of the OpenAI client
def ask(model,effort,mt=12000):
    def f(ms):
        b=dict(model=model,messages=ms,tools=TOOLS,reasoning_effort=effort,max_tokens=mt)
        if effort=="none": b.pop("reasoning_effort")  # a model without a thinking mode
        if effort=="off": b["reasoning_effort"]="none"  # Ollama switches the thinking off
        for k in range(RESEND+1):
            try: r=json.load(urllib.request.urlopen(urllib.request.Request(API,json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=1800)); return r["choices"][0]["message"],r["usage"]["completion_tokens"],r["choices"][0]["finish_reason"]
            except urllib.error.HTTPError as e:
                body=e.read().decode(errors="replace")[:600]; ERR.append(dict(code=e.code,body=body,resend=k)); print("  server error",e.code,body[:200].replace("\n"," "),flush=True)
                if e.code<500 or k==RESEND: raise RuntimeError(f"HTTP {e.code}: {body[:150]}")
    return f
def drive(name,step,turns=40,limit=1200):
    d=Path(tempfile.mkdtemp(prefix="agent_")).resolve(); shutil.copytree(RP/name/"repo",d,dirs_exist_ok=True); ms=[dict(role="system",content=SYS),dict(role="user",content=(d/"TASK.md").read_text())]; t=time.time(); calls=[]; out=0; end="turn limit"; bad=0; last=""
    for _ in range(turns):
        if time.time()-t>limit: end="time limit"; break
        try: m,n,fin=step(ms)
        except Exception as e: end=f"error {type(e).__name__} {str(e)[:200]}"; break
        out+=n; tc=m.get("tool_calls") or []; last=m.get("content") or ""; ms.append({"role":"assistant",**{k:v for k,v in m.items() if v is not None}})
        if not tc: end="finished" if fin!="length" else "cut"; break
        for c in tc:
            try: a=json.loads(c["function"]["arguments"] or "{}")
            except Exception: a=None
            r=tool(d,c["function"]["name"],a) if isinstance(a,dict) else "error: the arguments are not valid JSON"; bad+=r.startswith("error"); calls.append(c["function"]["name"]+(":"+str(a.get("path")) if a and a.get("path") else "")); ms.append(dict(role="tool",tool_call_id=c["id"],content=r))
    tests_changed=any(not (d/"tests"/p.name).exists() or (d/"tests"/p.name).read_text()!=p.read_text() for p in (RP/name/"repo/tests").glob("*.py")); src={str(p.relative_to(d)):p.read_text(errors="replace") for p in d.rglob("*.py") if "tests" not in p.parts}
    shutil.rmtree(d/"tests",ignore_errors=True); shutil.copytree(RP/name/"repo/tests",d/"tests"); shutil.copy(RP/name/"hidden/test_hidden.py",d/"test_hidden.py"); v=pytest(d,"tests"); h=pytest(d,"test_hidden.py"); shutil.rmtree(d,ignore_errors=True)
    total=len(re.findall(r"^def test_",(RP/name/"hidden/test_hidden.py").read_text(),re.M)); k=int(m2[1]) if (m2:=re.search(r"(\d+) passed",h)) else 0; vis=bool(re.search(r"\d+ passed",v)) and not re.search(r"failed|error",v)
    return dict(solved=k==total and vis and not re.search(r"\d+ (failed|error)",h),passed=k,total=total,visible=vis,end=end,turns=sum(x["role"]=="assistant" for x in ms),calls=calls,bad_calls=bad,ran_tests=calls.count("run_tests"),tests_changed=tests_changed,out=out,wall=time.time()-t,log=h[-1500:],last=last[-800:],files=src)
if __name__=="__main__":
    hard=sys.argv[-1] if sys.argv[-1].startswith("hard") else ""; big=hard.startswith("hard32"); NAMES=HARD if hard else NAMES
    if sys.argv[1]=="selftest":
        for n in NAMES:
            fx=[dict(content=None,tool_calls=[dict(id=f"c{i}",type="function",function=dict(name="write_file",arguments=json.dumps(dict(path=str(p.relative_to(RP/n/"fix")),content=p.read_text()))))]) for i,p in enumerate((RP/n/"fix").rglob("*.py"))]+[dict(content=None,tool_calls=[dict(id="t",type="function",function=dict(name="run_tests",arguments="{}")),dict(id="u",type="function",function=dict(name="read_file",arguments='{"path":"../../../etc/hosts"}'))]),dict(content="done")]
            it=iter(fx); g=drive(n,lambda ms:(next(it),1,"stop")); b=drive(n,lambda ms:(dict(content="done"),1,"stop")); print(n,"fix",g["solved"],f"{g['passed']}/{g['total']}","blocked path",g["bad_calls"]==1,"| nothing done",b["solved"],f"{b['passed']}/{b['total']}")
        sys.exit()
    key,reps,eff=sys.argv[1],int(sys.argv[2]),sys.argv[3]; again=hard=="hard32again"; RD=Path(os.environ.get("RES_DIR") or O/"results"); p=RD/f"agentfix{"_"+hard if hard else ""}.{key}.{eff}.jsonl"; done={json.loads(l)["id"] for l in p.open()} if p.exists() else set()
    if again: RESEND=2; todo={x["id"] for x in map(json.loads,(RD/f"agentfix_hard32.{key}.{eff}.jsonl").open()) if x["end"].startswith("error")}  # only the attempts that a server error ended
    with p.open("a") as f:
        for r in range(1,reps+1):
            for n in NAMES:
                if f"{n}#{r}" in done or (again and f"{n}#{r}" not in todo): continue
                ERR.clear()
                x=drive(n,ask(MODELS[key],eff,32000 if big else 12000),limit=1800 if big else 1200); f.write(json.dumps(dict(id=f"{n}#{r}",server_errors=list(ERR),**x),ensure_ascii=False)+"\n"); f.flush(); print(key,f"{n}#{r}","OK " if x["solved"] else "NO ",f"{x['passed']}/{x['total']}",x["end"],f"turns {x['turns']} tests {x['ran_tests']} bad {x['bad_calls']} {x['out']} tok {x['wall']:.0f}s",flush=True)
