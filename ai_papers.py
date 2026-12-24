"""Very new AI papers (arXiv, submitted from 2026-12-15): choose the authors' categories; judge hard claims.
Usage: ai_papers.py run <model> cats:low claims:low claims:high   |   ai_papers.py score"""
import json,re,sys
import numpy as np
from common import *
NAMES={"cs.AI":"Artificial Intelligence","cs.CL":"Computation and Language","cs.CV":"Computer Vision and Pattern Recognition","cs.LG":"Machine Learning","cs.RO":"Robotics","cs.CR":"Cryptography and Security","cs.IR":"Information Retrieval","cs.SE":"Software Engineering","cs.HC":"Human-Computer Interaction","cs.MA":"Multiagent Systems"}
SCHEMA={"type":"object","properties":{"primary":{"type":"string","enum":list(NAMES)},"categories":{"type":"array","items":{"type":"string","enum":list(NAMES)}}},"required":["primary","categories"]}
def mk_cat(r): return [{"role":"system","content":"You classify new arXiv papers. Read the title and abstract and return JSON.\n\n- primary: the one arXiv category that the authors most probably chose as the primary category.\n- categories: every category in the list that the authors probably chose, the primary category included. Most papers have one to three.\n\nCategories:\n"+"\n".join(f"{k}: {v}" for k,v in NAMES.items())},{"role":"user","content":f"Title: {r['title']}\n\nAbstract: {r['abstract']}"}]
from qa import mk_claim
papers=lambda:json.load(open(ROOT/"data/arxiv_ai.json")); claims=lambda:json.load(open(ROOT/"data/ai_claims.json"))
DROP={"2612.37174v1-supported"}  # the second blind check still found two readings; dropped before scoring
def boot(d): d=np.array(d,float); rng=np.random.default_rng(0); m=d[rng.integers(0,len(d),(10000,len(d)))].mean(1); return f"{d.mean():+.3f} [{np.percentile(m,2.5):+.3f}, {np.percentile(m,97.5):+.3f}]"
def ans(t): m=re.findall(r"ANSWER:\s*(.+)",re.sub(r"[*`]","",t or "")); return m[-1].strip().lower().rstrip(".").replace(" ","_") if m else ""
if __name__=="__main__" and sys.argv[1]=="run":
    for s in sys.argv[3:]:
        n,th=s.split(":")
        if n=="cats": run("aicats",sys.argv[2],th,papers(),mk_cat,12000,SCHEMA)
        else: run("aiclaims",sys.argv[2],th,claims(),mk_claim,16000)
if __name__=="__main__" and sys.argv[1]=="score":
    G={r["id"]:r for r in papers()}; L={r["id"]:r for r in claims() if r["id"] not in DROP}
    for th in("low","high"):
        S={}
        for k in MODELS:
            v=load("aicats",k,th)
            if not v: continue
            o={}
            for i,r in v.items():
                try: m=json.loads(r["content"]); g=set(G[i]["cats"]); p=set(m["categories"])|{m["primary"]}; o[i]=(m["primary"]==G[i]["primary"],2*len(g&p)/(len(g)+len(p)))
                except Exception: o[i]=(0,0)
            S[k]=o; w=[r["wall"] for r in v.values()]; print(f"cats {k:8}{th:5} n={len(o)} primary={sum(x[0] for x in o.values())}/{len(o)} F1={np.mean([x[1] for x in o.values()]):.3f} s={np.mean(w):.1f} cut={sum(r.get('done')!='stop' for r in v.values())}")
        if len(S)==2: a,b=S["glimmer"],S["qwen4"]; c=sorted(set(a)&set(b)); print("  G-Q primary",boot([a[i][0]-b[i][0] for i in c]),"F1",boot([a[i][1]-b[i][1] for i in c]),"same primary",len(c))
    for th in("low","high"):
        S={}
        for k in MODELS:
            v=load("aiclaims",k,th)
            if not v: continue
            S[k]={i:ans(r["content"])==L[i]["label"] for i,r in v.items() if i in L}; w=[r["wall"] for r in v.values()]
            print(f"claims {k:8}{th:5} right={sum(S[k].values())}/{len(S[k])} s={np.mean(w):.1f} cut={sum(r.get('done')!='stop' for r in v.values())}",{l:f"{sum(S[k][i] for i in S[k] if L[i]['label']==l)}/{sum(L[i]['label']==l for i in S[k])}" for l in("supported","contradicted","not_stated")})
            for i in S[k]:
                if not S[k][i]: print("    wrong:",i,"->",ans(v[i]["content"]),"|",L[i]["claim"])
        if len(S)==2:  # resample papers, not claims, because three claims share one abstract
            a,b=S["glimmer"],S["qwen4"]; by={}
            for i in a: by.setdefault(L[i]["paper"],[]).append(a[i]-b[i])
            print("  G-Q",boot([np.mean(x) for x in by.values()]))
