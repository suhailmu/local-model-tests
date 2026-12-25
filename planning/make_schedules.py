"""Five small scheduling problems with a known best answer. Run: uv run --with ortools python make_schedules.py"""
import json, random
from pathlib import Path
from ortools.sat.python import cp_model
NAMES=["parse","clean","link","split","lists","facts","tables","train_a","train_b","tune","export","speed","report","demo"]
CAP=dict(gpu=1,memory=120,cores=18)
def solve(p,deadline=None):
    m=cp_model.CpModel(); H=2000; s={};iv={}
    for j,d in p["jobs"].items():
        s[j]=m.new_int_var(d.get("not_before",0)//5,H,j); iv[j]=m.new_fixed_size_interval_var(s[j],d["minutes"]//5,j)
        for a in d["after"]: m.add(s[j]>=s[a]+p["jobs"][a]["minutes"]//5)
    b0,b1=p["blocked"]; block=m.new_fixed_size_interval_var(b0//5,(b1-b0)//5,"block")
    for r,c in p["limits"].items(): m.add_cumulative([iv[j] for j in iv]+[block],[p["jobs"][j][r] for j in iv]+[c],c)
    for j in iv: m.add_no_overlap([iv[j],block])   # no job may run in the blocked window
    end=m.new_int_var(0,H,"end")
    for j,d in p["jobs"].items(): m.add(end>=s[j]+d["minutes"]//5)
    if deadline: m.add(end<=deadline//5)
    m.minimize(end); so=cp_model.CpSolver(); so.parameters.max_time_in_seconds=20; so.parameters.num_workers=6; st=so.solve(m)
    if st==cp_model.OPTIMAL: return int(so.value(end))*5,{j:int(so.value(s[j]))*5 for j in s}
    return (None,None) if st==cp_model.INFEASIBLE else ("?",None)
def errors(p,start):
    e=[]; J=p["jobs"]
    if set(start)!=set(J): return [f"jobs missing or unknown: {sorted(set(start)^set(J))}"]
    end={j:start[j]+J[j]["minutes"] for j in J}
    for j,d in J.items():
        if start[j]<d.get("not_before",0): e.append(f"{j} starts before its earliest time")
        for a in d["after"]:
            if start[j]<end[a]: e.append(f"{j} starts before {a} ends")
        if start[j]<p["blocked"][1] and end[j]>p["blocked"][0]: e.append(f"{j} runs in the blocked window")
    for t in sorted(set(start.values())):
        run=[j for j in J if start[j]<=t<end[j]]
        for r,c in p["limits"].items():
            if sum(J[j][r] for j in run)>c: e.append(f"{r} over the limit at minute {t}: {run}")
    if p.get("deadline") and max(end.values())>p["deadline"]: e.append("after the deadline")
    return e
def greedy(p):
    """What a careful person does first: take the jobs in order and start each as early as the rules permit."""
    st={}
    for j in p["jobs"]:
        t=max([p["jobs"][j].get("not_before",0)]+[st[a]+p["jobs"][a]["minutes"] for a in p["jobs"][j]["after"]])
        while True:
            q=dict(p,jobs={k:p["jobs"][k] for k in list(st)+[j]},deadline=None)
            if not errors(q,{**st,j:t}): break
            t+=5
        st[j]=t
    return max(st[j]+p["jobs"][j]["minutes"] for j in st)
def make(seed,n):
    r=random.Random(seed); names=NAMES[:n]; jobs={}
    for i,j in enumerate(names):
        gpu=int(r.random()<.35)
        jobs[j]=dict(minutes=r.choice([15,20,25,30,40,45,60,75,90]),gpu=gpu,memory=r.choice([20,30,40,50,60,70]),cores=r.choice([2,4,6,8,10,12]),after=sorted(r.sample(names[:i],min(i,r.choice([0,1,1,2]))),key=names.index))
    jobs[r.choice(names[3:])]["not_before"]=r.choice([60,90,120])
    b=r.choice([120,150,180]); return dict(jobs=jobs,limits=CAP,blocked=[b,b+30])
if __name__=="__main__":
    out=[]; seed=0; want=[(9,None),(11,None),(12,"tight"),(12,"impossible"),(14,None)]
    for n,kind in want:
        while True:
            seed+=1; p=make(seed,n); best,plan=solve(p); g=greedy(p)
            if best in (None,"?") or g<best*1.08: continue
            assert not errors(p,plan)
            if kind=="tight": p["deadline"]=best
            if kind=="impossible":
                p["deadline"]=best-15; assert solve(p,p["deadline"])[0] is None
            out.append(dict(id=f"s{len(out)+1}",seed=seed,problem=p,best=best,greedy=g,possible=kind!="impossible",plan=plan)); break
    Path("schedules.json").write_text(json.dumps(out,indent=1))
    for o in out: print(o["id"],"jobs",len(o["problem"]["jobs"]),"best",o["best"],"greedy",o["greedy"],"deadline",o["problem"].get("deadline"),"possible",o["possible"])
