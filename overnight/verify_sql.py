"""Second, independent key for the SQL questions: plain Python over the raw tables, no SQL logic."""
import datetime as dt,sqlite3,statistics as st,sys
from collections import Counter,defaultdict
from pathlib import Path
sys.path[:0]=[str(Path(__file__).parent)]
import items_text as I
c=sqlite3.connect(I.DB); c.row_factory=sqlite3.Row; T={t:[dict(r) for r in c.execute(f"select * from {t}")] for t in("sites","patients","visits","events","labs")}
D=dt.date.fromisoformat; S={s["id"]:s for s in T["sites"]}; P={p["id"]:p for p in T["patients"]}; by=lambda t:(lambda d:[d[r["patient_id"]].append(r) for r in T[t]] and d)(defaultdict(list)); V,E,L=by("visits"),by("events"),by("labs")
r2=lambda x,n: float(f"{x+1e-9:.{n}f}"); arms=["drug","placebo"]; pa=lambda a:[p for p in P.values() if p["arm"]==a]
alt={p:[x["value"] for x in sorted(L[p],key=lambda x:x["taken_on"]) if x["test"]=="ALT" and x["value"] is not None] for p in P}; alt={p:v for p,v in alt.items() if v}
n=Counter(p["site_id"] for p in P.values()); nm={s:S[s]["name"] for s in S}; A=[]
A.append(sorted(((nm[s],n[s]) for s in S),key=lambda x:(-x[1],x[0])))
A.append([(sum(not E[p] for p in P),)])
A.append([(nm[s],) for s in S if n[s]>len(P)/len(S)])
A.append([(a,r2(100*sum(any(e["serious"] for e in E[p["id"]]) for p in pa(a))/len(pa(a)),1)) for a in arms])
o=[]
for a in arms: k=Counter(t for p in pa(a) for t in {e["term"] for e in E[p["id"]]}); o+=[(a,t,x) for t,x in k.items() if x==max(k.values())]
A.append(o); A.append([(p,alt[p][-1]) for p in sorted(alt) if alt[p][-1]>70]); A.append([(sum(v[-1]>v[0] for v in alt.values()),)])
A.append([(a,r2(st.median([alt[p["id"]][0] for p in pa(a) if p["id"] in alt]),2)) for a in arms])
o=[]
for s in S:
    v=[x for p in P.values() if p["site_id"]==s for x in V[p["id"]]]
    if v: o.append((sum(x["visit_date"] is None for x in v)/len(v),nm[s]))
A.append([(b,r2(100*a,1)) for a,b in sorted(o,key=lambda x:(-round(x[0],12),x[1]))])
miss={p:{x["visit_no"] for x in V[p] if x["visit_date"] is None} for p in P}; A.append([(p,) for p in sorted(P) if any(k+1 in miss[p] for k in miss[p])])
A.append([(f,r2(st.mean((D(e["resolved"])-D(e["onset"])).days for e in T["events"] if e["resolved"] and e["serious"]==f),1)) for f in(0,1)])
x=D("2026-03-31"); A.append([(sum(D(e["onset"])<=x and (e["resolved"] is None or D(e["resolved"])>x) for e in T["events"]),)])
m=Counter(p["enrolled_on"][:7] for p in P.values()); A.append([(min(k for k in m if m[k]==max(m.values())),)]); t=0; o=[]
for k in sorted(m): t+=m[k]; o.append((k,t))
A.append(o); d={p:min((D(e["onset"])-D(P[p]["enrolled_on"])).days for e in E[p] if e["serious"]) for p in P if any(e["serious"] for e in E[p])}; A.append([(p,v) for p,v in d.items() if v==min(d.values())])
k=defaultdict(lambda:[0,0])
for p in P: q=k[S[P[p]["site_id"]]["country"]]; q[0]+=len(E[p]); q[1]+=1
b=max(k,key=lambda z:k[z][0]/k[z][1]); A.append([(b,r2(k[b][0]/k[b][1],2))])
g=Counter((p["arm"],"under 40" if (y:=int(p["enrolled_on"][:4])-p["birth_year"])<40 else "40 to 64" if y<65 else "65 and over") for p in P.values()); A.append([(*z,v) for z,v in g.items()])
A.append([(sum(not miss[p] and not E[p] for p in P),)]); A.append([(p,) for p in sorted(P) if any(a["term"]=="headache" and b["term"]=="nausea" and b["onset"]>a["onset"] for a in E[p] for b in E[p])])
o=[]
for s in S:
    q=[(-len(E[p]),p) for p in P if P[p]["site_id"]==s and E[p]]
    if q: o.append((nm[s],min(q)[1],-min(q)[0]))
A.append(o); far=D("9999-12-31"); end=lambda e: D(e["resolved"]) if e["resolved"] else far; A.append([(sum(any(D(a["onset"])<=end(b) and D(b["onset"])<=end(a) for i,a in enumerate(E[p]) for b in E[p][:i]) for p in P),)])
q=[]
for p in P: z=sorted(D(v["visit_date"]) for v in V[p] if v["visit_date"]); q+=[(-(b-a).days,p) for a,b in zip(z,z[1:])]
A.append([(min(q)[1],-min(q)[0])]); A.append([(len(P)-len(alt),)]); ch=lambda a: st.mean(alt[p["id"]][-1]-alt[p["id"]][0] for p in pa(a) if len(alt.get(p["id"],[]))>1); A.append([(r2(ch("drug")-ch("placebo"),2),)])
bad=0
for i,((w,o,ref),a) in enumerate(zip(I.Q,A)):
    f=lambda R:[tuple(round(float(z),3) if isinstance(z,(int,float)) else z for z in r) for r in R]; k,a=I.q(ref),f(a)
    if not o: k,a=sorted(k,key=str),sorted(a,key=str)
    ok=len(k)==len(a) and all(all(x==y or (isinstance(x,float) and abs(x-y)<.0051) for x,y in zip(r,s)) for r,s in zip(k,a))
    if not ok: bad+=1; print("DIFFERENT",i+1,w,"\n  SQL   ",k[:6],"\n  Python",a[:6])
print(len(A),"questions, differences:",bad)
