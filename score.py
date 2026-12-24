"""Score every test. Paired bootstrap (10,000 resamples of items) for differences, Glimmer minus Qwen4."""
import json,re,unicodedata,sys
import numpy as np
from common import *
rows={r["pmid"]:r for r in json.load(open(ROOT/"data/pubmed_meta.json"))}; VOC={l.strip().lower() for l in open(ROOT/"data/mesh_descriptors.txt") if l.strip()}
rng=np.random.default_rng(0)
def boot(a,b=None):
    a=np.array(a,float); d=a if b is None else a-np.array(b,float); i=rng.integers(0,len(d),(10000,len(d))); m=d[i].mean(1); return d.mean(),*np.percentile(m,[2.5,97.5])
def fmt(t): return f"{t[0]:+.3f} [{t[1]:+.3f}, {t[2]:+.3f}]"
def nrm(s): return re.sub(r"\W+"," ",unicodedata.normalize("NFKC",s).lower()).strip()
def f1(g,p):
    g={x.lower() for x in g}; p={x.strip().lower() for x in p}; k=len(g&p); return 2*k/(len(g)+len(p)) if g or p else 1.
def meta(key,th):
    out={}
    for i,r in load("metadata",key,th).items():
        g=rows[i]; o=dict(json=0,study=0,species=0,mesh=0,valid=0,quote=0,reg=0,out=r.get("out"),wall=r["wall"])
        try: m=json.loads(r["content"]); o["json"]=1
        except Exception: out[i]=o; continue
        o.update(study=int(m["study_type"]==g["study_type"]),species=int(m["species"]==g["species"]),mesh=f1(g["mesh"],m["mesh_headings"]),valid=np.mean([x.strip().lower() in VOC for x in m["mesh_headings"]]) if m["mesh_headings"] else 0,
            quote=int(len(nrm(m.get("key_quote","")))>20 and nrm(m.get("key_quote","")) in nrm(g.get("abstract",""))),reg=int({x.strip() for x in m["registry_ids"]}==set(g["registry_ids"])),n=m["sample_size"],res=m["primary_result"],m=m)
        o["score"]=.4*o["study"]+.2*o["species"]+.4*o["mesh"]; out[i]=o
    return out
def ans(t):
    m=re.findall(r"ANSWER:\s*(.+)",re.sub(r"[*`]","",t or "")); return m[-1].strip() if m else ""
def qa(name,key,th):
    items={x["id"]:x for x in json.load(open(ROOT/{"claims":"data/claims.json","reasoning":"data/reasoning.json","mmlu":"data/mmlu_pro_sample.json","simpleqa":"data/simpleqa_sample.json"}[name]))}; out={}
    for i,r in load(name,key,th).items():
        x=items[i]; a=ans(r["content"])
        if name=="claims": ok=a.lower().rstrip(".").replace(" ","_")==x["label"]
        elif name=="mmlu": ok=a[:1].upper()==x["a"]
        elif name=="simpleqa": ok=None
        elif x["kind"]=="stats":
            f=lambda s:[float(n) for n in re.findall(r"-?\d+(?:\.\d+)?",s.replace(",",""))]; g,p=f(x["a"]),f(a); tol=[.011,.01,.11] if len(g)==3 else [.11,1.01]; ok=len(g)==len(p) and all(abs(u-v)<=t for u,v,t in zip(g,p,tol))
        else: ok=nrm(a)==nrm(x["a"])
        out[i]=dict(ok=ok,a=a,gold=x.get("label") or x.get("a"),kind=x.get("kind") or x.get("cat") or x.get("topic"),out=r.get("out"),wall=r["wall"],done=r.get("done"),q=x.get("q0"))
    return out
if __name__=="__main__":
    print("== METADATA"); M={}
    for k,ths in (("qwen4",(False,"low","high")),("glimmer",("low","high"))):
        for th in ths:
            v=meta(k,th)
            if v: M[k,th]=v; g=lambda f:np.mean([x.get(f,0) or 0 for x in v.values()]); print(f"{k:8}{str(th):6} n={len(v)} json={g('json'):.2f} score={g('score'):.3f} study={g('study'):.3f} species={g('species'):.3f} meshF1={g('mesh'):.3f} meshValid={g('valid'):.3f} quoteVerbatim={g('quote'):.3f} registry={g('reg'):.3f} tok={g('out'):.0f} s={g('wall'):.1f}")
    for a,b in ((("glimmer","low"),("qwen4","low")),(("glimmer","low"),("qwen4",False)),(("glimmer","high"),("qwen4","high"))):
        if a in M and b in M:
            c=sorted(set(M[a])&set(M[b])); print(a,"-",b,{f:fmt(boot([M[a][i].get(f,0) for i in c],[M[b][i].get(f,0) for i in c])) for f in("score","study","species","mesh","valid","quote")})
    for n,ths in (("claims",(False,"low","high","xhigh")),("reasoning",("high","xhigh")),("mmlu",("low",))):
        print("==",n.upper()); Q={}
        for k in MODELS:
            for th in ths:
                v=qa(n,k,th)
                if v:
                    Q[k,th]=v; kinds=sorted({x["kind"] or "" for x in v.values()}) ; lab=sorted({x["gold"] for x in v.values()}) if n=="claims" else kinds
                    print(f"{k:8}{str(th):6} n={len(v)} acc={np.mean([x['ok'] for x in v.values()]):.3f} tok={np.mean([x['out'] or 0 for x in v.values()]):.0f} s={np.mean([x['wall'] for x in v.values()]):.1f} cut={sum(x['done']!='stop' for x in v.values())}",{l:f"{sum(x['ok'] for x in v.values() if (x['gold'] if n=='claims' else x['kind'])==l)}/{sum((x['gold'] if n=='claims' else x['kind'])==l for x in v.values())}" for l in lab})
        for th in ths:
            if ("glimmer",th) in Q and ("qwen4",th) in Q: a,b=Q["glimmer",th],Q["qwen4",th]; c=sorted(set(a)&set(b)); print("  diff",th,fmt(boot([a[i]["ok"] for i in c],[b[i]["ok"] for i in c])))
    print("== CODE")
    for k,e in ((k,e) for e in("high","xhigh") for k in MODELS):
        p=RES/f"code.{k}.{e}.jsonl"
        if p.exists():
            v=[json.loads(l) for l in p.open()]
            for L in("py","cpp"):
                w=[x for x in v if x["lang"]==L]
                if w: print(k,e,L,f"solved {sum(x['solved'] for x in w)}/{len(w)}  mean share {np.mean([x['passed']/x['total'] for x in w]):.3f} tok={np.mean([x['out'] or 0 for x in w]):.0f} s={np.mean([x['wall'] for x in w]):.0f} repairs={sum(x.get('repair',False) for x in w)} cut={sum(x['done']!='stop' for x in w)}",{t:"".join("Y" if x["solved"] else "n" for x in w if x["id"].startswith(t)) for t in sorted({x["id"].split("#")[0] for x in w})})
    print("== DSPY"); D={}
    for n in("dspy_xml","dspy_chat","dspy_json","dspy_gepa"):
        for k in MODELS:
            p=RES/f"{n}.{k}.jsonl"
            if p.exists(): v={x["id"]:x for x in map(json.loads,p.open())}; D[n,k]=v; print(n,k,f"n={len(v)} parsed={sum(x['ok'] for x in v.values())}",{f:round(float(np.mean([x[f] for x in v.values()])),3) for f in("score","study","species","mesh","wall")})
        if (n,"glimmer") in D and (n,"qwen4") in D: a,b=D[n,"glimmer"],D[n,"qwen4"]; c=sorted(set(a)&set(b)); print("   diff G-Q",fmt(boot([a[i]["score"] for i in c],[b[i]["score"] for i in c])))
    for k in MODELS:
        if ("dspy_gepa",k) in D and ("dspy_xml",k) in D: a,b=D["dspy_gepa",k],D["dspy_xml",k]; c=sorted(set(a)&set(b)); print("   GEPA gain",k,fmt(boot([a[i]["score"] for i in c],[b[i]["score"] for i in c])))
