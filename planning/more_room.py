"""The schedules that ended at the token limit, again with 64,000 tokens. Results in results64/."""
import json, os, sys
os.environ["CTX"]="81920"
from pathlib import Path
import run
sys.path.insert(0,str(run.H.parent)); from common import chat
D=run.H/"results64"; D.mkdir(exist_ok=True); T=dict(run.items())
for m,i in [("glimmer","s4"),("glimmer","s5"),("qwen4","s3"),("qwen4","s4"),("qwen4","s5")]:
    p=D/f"{i}.{m}.json"
    if p.exists(): continue
    r=chat(m,[{"role":"system","content":run.SYSTEM},{"role":"user","content":T[i]}],"high",64000,timeout=3600); r["thinking"]=len(r.get("thinking") or "")
    if not r.get("error"): p.write_text(json.dumps(r,ensure_ascii=False))
    print(i,m,f"{r['wall']:.0f}s",r.get("done"),r.get("out"),r.get("error",""),flush=True)
