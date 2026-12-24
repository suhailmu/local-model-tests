"""Run each hidden test of the hard projects alone, with 60 seconds for each, on the files that the model left. One slow test then does not hide the others.
rescore_hard.py [suffix]   (default hard32)"""
import json,re,shutil,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import agentfix as A
suf=sys.argv[1] if len(sys.argv)>1 else "hard32"
def one(a):
    m,r,t=a; n=r["id"].split("#")[0]; d=Path(tempfile.mkdtemp(prefix="re_")).resolve()
    for k,v in r["files"].items(): p=d/k; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(v)
    shutil.copy(A.RP/n/"hidden/test_hidden.py",d/"test_hidden.py"); o=A.pytest(d,f"test_hidden.py::{t}"); shutil.rmtree(d,ignore_errors=True)
    return m,r["id"],t,"pass" if re.search(r"\b1 passed",o) else "slow" if o.startswith("TIMEOUT") else "fail"
J=[]; R={}
for m in("glimmer","qwen4"):
    p=A.O/f"results/agentfix_{suf}.{m}.high.jsonl"
    for l in p.open() if p.exists() else []:
        r=json.loads(l); R[m,r["id"]]=r; n=r["id"].split("#")[0]; J+=[(m,r,t) for t in re.findall(r"^def (test_\w+)",(A.RP/n/"hidden/test_hidden.py").read_text(),re.M)]
with ThreadPoolExecutor(4) as e: X=list(e.map(one,J))
for k,r in R.items():
    x=[(t,s) for m,i,t,s in X if (m,i)==k]; print(*k,"SOLVED" if r["solved"] else "no    ",f"{sum(s=='pass' for _,s in x)}/{len(x)}",r["end"][:40],"|",", ".join(f"{t[5:]}:{s}" for t,s in x if s!="pass")[:330])
