"""Overnight queue. Reads overnight/queue.txt again after each step, so tests can be added while it runs. Line: <cap in minutes> <python> <script and arguments>.
With arguments, runner.py <queue file> <stop time> ends when the queue is empty. <python> is "py" (project environment) or "lg" (LangGraph environment). Hard stop at 06:35; then the model server is stopped."""
import datetime as dt,os,signal,subprocess,sys,time
from pathlib import Path
O=Path(__file__).parent; R=O.parent; PY={"py":str(R/".venv/bin/python"),"lg":str(R/"langgraph_test/.venv/bin/python")}
ONCE=len(sys.argv)==3; Q=Path(sys.argv[1]) if ONCE else O/"queue.txt"; STOP=dt.datetime.fromisoformat(sys.argv[2]) if ONCE else dt.datetime(2026,12,24,6,35); ENV=dict(os.environ,RES_DIR=str(O/"results"),ROUTE="openai",PYTHONUNBUFFERED="1")
def log(*a): print(dt.datetime.now().strftime("%H:%M"),*a,flush=True)
(R/"logs/runner.pid").write_text(str(os.getpid())); done=[]
while dt.datetime.now()<STOP:
    todo=[l.strip() for l in Q.read_text().splitlines() if l.strip() and not l.startswith("#")]; todo=[l for l in todo if l not in done]
    if not todo and ONCE: break
    if not todo: time.sleep(5); continue
    l=todo[0]; done.append(l); cap,py,cmd=l.split(None,2); left=min((STOP-dt.datetime.now()).total_seconds(),float(cap)*60)
    log("start",cmd); t=time.time(); p=subprocess.Popen([PY[py],*cmd.split()],cwd=R,env=ENV,start_new_session=True)
    try: rc=p.wait(left); log("done" if rc==0 else f"FAILED rc={rc}",cmd,f"{(time.time()-t)/60:.1f} min")
    except subprocess.TimeoutExpired: os.killpg(p.pid,signal.SIGKILL); p.wait(); log("CUT at its limit",cmd,f"{(time.time()-t)/60:.1f} min")
try: os.kill(int((R/"logs/ollama.pid").read_text()),signal.SIGTERM); log("model server stopped")
except Exception as e: log("server stop:",e)
log("NIGHT DONE")
