"""Builds the test items with computed answers. Seeds are fixed. python gen.py writes overnight/data/{ladder,longdoc}.json and checks them."""
import contextlib,datetime as dt,heapq,io,itertools,json,random,sys
from pathlib import Path
D=Path(__file__).parent/"data"; END="\n\nEnd with one line in exactly this form:\nANSWER: "
NAMES=["Ann","Ben","Cat","Dan","Eve","Fay","Gus","Hal","Ivy","Jon","Kim","Leo"]
# ---------- ladder ----------
def trace(R,l):
    n=[6,14,30][l]; a,b,m=R.randint(2,9),R.randint(3,11),R.choice([7,11,13,17]); t=R.randrange(3)
    if t==0: c=f"xs = [{', '.join(str(R.randint(1,30)) for _ in range(6))}]\nfor i in range({n}):\n    k = (xs[i % 6] * {a} + i) % 6\n    xs[k], xs[i % 6] = xs[i % 6] + {b} % (i + 2), xs[k]\n    if xs[k] % 3 == 0:\n        xs[k] -= i\nprint(xs)"
    elif t==1: c=f"d = {{}}\nx = {R.randint(1,20)}\nfor i in range({n}):\n    x = (x * {a} + {b}) % {m*3}\n    key = 'abc'[x % 3]\n    d[key] = d.get(key, 0) * 2 % {m} + x\n    if len(d) == 3 and i % 4 == 0:\n        d.pop(min(d, key=d.get))\nprint(sorted(d.items()), x)"
    else: c=f"s = {''.join(R.choice('abcde') for _ in range(7))!r}\ntotal = 0\nfor i in range({n}):\n    j = (i * {a} + total) % len(s)\n    s = s[j+1:] + s[j] + s[:j]\n    if s[0] in 'ae':\n        s = s[::-1]\n    total += 'abcde'.index(s[-1]) * (i % 3 + 1)\nprint(s, total)"
    o=io.StringIO()
    with contextlib.redirect_stdout(o): exec(c,{})
    return "What does this Python program print? Work it out by hand.\n\n```python\n"+c+"\n```"+END+"<the exact printed line>",o.getvalue().strip()
def swaps(R,l):
    k=[12,30,60][l]; p=NAMES[:7]; it=["red book","blue cup","green hat","old map","brass key","white shell","black pen"]; R.shuffle(it); h=dict(zip(p,it)); s=[]
    for _ in range(k):
        a,b=R.sample(p,2)
        if R.random()<.8: h[a],h[b]=h[b],h[a]; s.append(f"{a} and {b} swap their objects.")
        else:
            c=R.choice([x for x in p if x not in(a,b)]); h[b],h[c],h[a]=h[a],h[b],h[c]; s.append(f"{a} gives their object to {b}, {b} gives theirs to {c}, and {c} gives theirs to {a}, all at the same time.")
    q=R.choice(p); start=dict(zip(p,it)); return "Each person holds one object at the start.\n"+"\n".join(f"- {x}: {start[x]}" for x in p)+"\n\nThen, in this order:\n"+"\n".join(f"{i+1}. {x}" for i,x in enumerate(s))+f"\n\nWhich object does {q} hold at the end?"+END+"<object>",h[q]
def knaves(R,l):
    n=[6,8,10][l]; p=NAMES[:n]
    while 1:
        st=[]
        for i in range(n):
            a,b=R.sample([x for x in range(n) if x!=i],2); k=R.randrange(5); c=R.randint(2,n-2)
            st.append([(f"{p[a]} is a knave.",lambda v,a=a:not v[a]),(f"{p[a]} and {p[b]} are of the same type.",lambda v,a=a,b=b:v[a]==v[b]),(f"If {p[a]} is a knight, then {p[b]} is a knave.",lambda v,a=a,b=b:not v[a] or not v[b]),
              (f"Exactly {c} of us are knights.",lambda v,c=c:sum(v)==c),(f"Exactly one of {p[a]} and {p[b]} is a knight.",lambda v,a=a,b=b:v[a]!=v[b])][k])
        sol=[v for v in itertools.product([0,1],repeat=n) if all(bool(v[i])==bool(st[i][1](v)) for i in range(n))]
        if len(sol)==1 and 2<=sum(sol[0])<=n-2: break
    return f"On an island, knights always tell the truth and knaves always lie. {n} islanders speak:\n"+"\n".join(f'- {p[i]}: "{st[i][0]}"' for i in range(n))+"\n\nWho are the knights?"+END+"<names of all the knights, separated by commas>",", ".join(p[i] for i in range(n) if sol[0][i])
def zebra(R,l):
    n,k=[(4,3),(5,3),(5,4)][l]; A=[["Ann","Ben","Cat","Dan","Eve"],["cat","dog","fish","parrot","horse"],["tea","coffee","milk","juice","water"],["nurse","pilot","baker","lawyer","farmer"]][:k]; A=[x[:n] for x in A]
    pos=[dict(zip(x,R.sample(range(n),n))) for x in A]; lab=lambda i,v:[f"{v}",f"the owner of the {v}",f"the person who drinks {v}",f"the {v}"][i]; C=[]
    for i,j in itertools.combinations(range(k),2):
        for a in A[i]:
            for b in A[j]:
                d=pos[i][a]-pos[j][b]; f=lambda t: (t[0].upper()+t[1:])
                if d==0: C.append((f(f"{lab(i,a)} is also {lab(j,b)}."),(i,j),lambda P,i=i,j=j,a=a,b=b:P[i][a]==P[j][b]))
                elif d==-1: C.append((f(f"{lab(i,a)} lives directly to the left of {lab(j,b)}."),(i,j),lambda P,i=i,j=j,a=a,b=b:P[i][a]+1==P[j][b]))
                elif d>1: C.append((f(f"{lab(i,a)} lives somewhere to the right of {lab(j,b)}, but not next to them."),(i,j),lambda P,i=i,j=j,a=a,b=b:P[i][a]>P[j][b]+1))
                if abs(d)==1: C.append((f(f"{lab(i,a)} lives next to {lab(j,b)}."),(i,j),lambda P,i=i,j=j,a=a,b=b:abs(P[i][a]-P[j][b])==1))
    for i in range(k):
        for a in A[i]:
            w=[x for x in range(n) if x!=pos[i][a]]; q=R.choice(w); C.append((f"{lab(i,a)[0].upper()+lab(i,a)[1:]} does not live in house {q+1}.",(i,i),lambda P,i=i,a=a,q=q:P[i][a]!=q))
    perms=list(itertools.permutations(range(n)))
    def count(cs):
        part=[[]]
        for i in range(k):
            c=[x for x in cs if max(x[1])==i]; new=[]
            for pr in part:
                for q in perms:
                    P=pr+[dict(zip(A[i],q))]
                    if all(x[2](P) for x in c): new.append(P)
                    if len(new)>40000: return 99
            part=new
        return len(part)
    R.shuffle(C); cs=C[:6]; rest=C[6:]
    while count(cs)!=1: cs.append(rest.pop())
    for c in list(cs):
        t=[x for x in cs if x is not c]
        if count(t)==1: cs=t
    R.shuffle(cs); i=R.randrange(1,k); a=R.choice(A[i]); who=[x for x in A[0] if pos[0][x]==pos[i][a]][0]; ends={1:"has the "+a,2:"drinks "+a,3:"is the "+a}[i]
    heads=["people: "+", ".join(A[0]),"pets: "+", ".join(A[1]),"drinks: "+", ".join(A[2])]+(["jobs: "+", ".join(A[3])] if k==4 else [])
    return f"{n} houses stand in a row, numbered 1 to {n} from left to right. One person lives in each. Each person has a different pet and a different drink"+(" and a different job" if k==4 else "")+".\n"+"\n".join("- "+h for h in heads)+"\n\nClues:\n"+"\n".join(f"{i+1}. {c[0]}" for i,c in enumerate(cs))+f"\n\nWho {ends}, and in which house?"+END+"<name>, house <number>",f"{who}, house {pos[0][who]+1}"
def multiply(R,l):
    a,b=[(3,3),(5,4),(7,6)][l]; x,y=R.randrange(10**(a-1)+1,10**a),R.randrange(10**(b-1)+1,10**b); return f"Calculate {x} × {y} without a tool."+END+"<number>",str(x*y)
def path(R,l):
    n=[8,12,18][l]; N=[chr(65+i) for i in range(n)]; E={}
    for i in range(1,n): E[(N[R.randrange(i)],N[i])]=R.randint(2,19)
    while len(E)<int(n*2): 
        a,b=sorted(R.sample(N,2))
        if (a,b) not in E: E[(a,b)]=R.randint(2,19)
    G={x:[] for x in N}
    for (a,b),w in E.items(): G[a].append((b,w)); G[b].append((a,w))
    def dj(s):
        d={s:0}; q=[(0,s)]
        while q:
            c,u=heapq.heappop(q)
            if c>d[u]: continue
            for v,w in G[u]:
                if c+w<d.get(v,1e9): d[v]=c+w; heapq.heappush(q,(c+w,v))
        return d
    s="A"; d=dj(s); t=max(d,key=d.get); e=list(E.items()); R.shuffle(e)
    return "These two-way roads connect towns. The number is the length in km.\n"+"\n".join(f"- {a} to {b}: {w}" for (a,b),w in e)+f"\n\nHow long is the shortest route from {s} to {t}, in km?"+END+"<number>",str(d[t])
def countdown(R,l):
    n=[4,5,6][l]
    while 1:
        v=[R.choice([1,2,3,4,5,6,7,8,9,10,25,50]) for _ in range(n)]; x=v[0]; e=str(v[0])
        for y in v[1:]:
            o=R.choice("+-*"); x=x+y if o=="+" else x-y if o=="-" else x*y; e=f"({e}{o}{y})"
        if 100<x<1000: break
    s=v[:]; R.shuffle(s); return f"Use the numbers {', '.join(map(str,s))} to make {x}. Use every number exactly one time. You can use +, -, *, / and parentheses."+END+"<one arithmetic expression, without an equals sign>",json.dumps(dict(nums=s,target=x,one=e))
def rules(R,l,want):
    k,m=[(5,5),(8,10),(11,15)][l]; T=["blicket","dax","wug","fep","zorp","mip","gazzer","toma","lorp","vusk","kern"][:k]
    lit=lambda v,x:(v[x[0]] if x[1] else not v[x[0]]); say=lambda x:("a " if x[1] else "not a ")+T[x[0]]
    while 1:
        rs=[]
        for _ in range(m):
            t=R.random(); a,b,c=[(i,R.random()<.72) for i in R.sample(range(k),3)]
            rs.append((f"Everything that is {say(a)} is {say(b)}.",lambda v,a=a,b=b:not lit(v,a) or lit(v,b)) if t<.45 else (f"Everything that is {say(a)} and {say(b)} is {say(c)}.",lambda v,a=a,b=b,c=c:not(lit(v,a) and lit(v,b)) or lit(v,c)) if t<.75 else (f"Everything that is {say(a)} is {say(b)} or {say(c)}, or both.",lambda v,a=a,b=b,c=c:not lit(v,a) or lit(v,b) or lit(v,c)))
        f=[(i,R.random()<.8) for i in R.sample(range(k),1+(l>0))]; W=[v for v in itertools.product([False,True],repeat=k) if all(r[1](v) for r in rs) and all(lit(v,x) for x in f)]
        if len(W)<2: continue
        q=[i for i in range(k) if i not in [x[0] for x in f]]; R.shuffle(q)
        for i in q:
            s={v[i] for v in W}; a="UNKNOWN" if len(s)==2 else "TRUE" if s=={True} else "FALSE"
            if a!=want: continue
            if a!="UNKNOWN": # it must need at least two rules
                direct=any(len({v[i] for v in itertools.product([False,True],repeat=k) if r[1](v) and all(lit(v,x) for x in f)})==1 for r in rs)
                if direct: continue
            return "Rules:\n"+"\n".join("- "+r[0] for r in rs)+"\n\nFacts:\n"+"\n".join(f"- Rolo is {say(x)}." for x in f)+f"\n\nStatement: Rolo is a {T[i]}.\nDo the rules and the facts prove the statement, prove that it is false, or leave it open?"+END+"TRUE, FALSE or UNKNOWN",a
def workdays(R,l):
    n=[8,25,60][l]; s=dt.date(2027,R.randint(1,9),R.randint(1,28)); hol=sorted({s+dt.timedelta(R.randint(1,int(n*1.5))) for _ in range(2+2*l)}); d=s; c=0
    while c<n:
        d+=dt.timedelta(1)
        if d.weekday()<5 and d not in hol: c+=1
    f=lambda x:f"{x.day} {x:%B %Y}"; return f"A contract is signed on {s:%A}, {f(s)}. The reply is due exactly {n} working days later; the day after the signature is the first day that can count. Saturdays, Sundays and these holidays are not working days: {'; '.join(map(f,hol))}. On which date is the reply due?"+END+"<YYYY-MM-DD>",d.isoformat()
KINDS=dict(trace=trace,swaps=swaps,knaves=knaves,zebra=zebra,multiply=multiply,path=path,countdown=countdown,rules=rules,workdays=workdays)
def ladder(n=3):
    out=[]
    for l in range(3):
        for i in range(n):
            for k,f in KINDS.items():
                R=random.Random(f"{k}-{l}-{i}-20261223"); q,a=f(R,l,["TRUE","FALSE","UNKNOWN"][i%3]) if k=="rules" else f(R,l); out.append(dict(id=f"{k}-L{l+1}-{i+1}",kind=k,level=l+1,q=q,a=a))
    return out
# ---------- long documents: an invented registry of studies ----------
CITY=["Tampa","Oslo","Lyon","Perth","Quito","Leeds","Osaka","Boise","Turin","Accra"]; COND=["asthma","gout","migraine","psoriasis","lupus","sepsis","glaucoma","anemia"]
DRUG=["Velmorab","Tacrisol","Ondarine","Pexalumab","Brivotan","Celozide","Zantorel","Mirafene","Losiprant","Durvexin"]; ST=["active","completed","suspended","closed to enrollment"]
def registry(R,n,tag):
    fam=["Okafor","Lindqvist","Marsh","Petrov","Alvarez","Nakata","Duval","Hassan","Keller","Byrne","Costa","Novak","Reyes","Sato","Weiss","Farrow","Ibarra","Jensen","Kaur","Moreau"]; ini="ABCDEFGHJKLMNPRSTVW"
    pis=[f"{i}. {f}" for f in fam for i in ini]; R.shuffle(pis); codes=[f"{a}{b}-{c}" for a in "KXTR" for b in "MNPQ" for c in range(1000,9999)]; codes=R.sample(codes,n+4); recs=[]
    pool=pis[:max(12,n//4)]; pair=pis[-3:]
    for i in range(n): recs.append(dict(code=codes[i],drug=R.choice(DRUG),cond=R.choice(COND),city=R.choice(CITY),pi=R.choice(pool),n=R.randint(24,980),start=dt.date(2024,1,1)+dt.timedelta(R.randint(0,1000)),status=R.choice(ST),sae=R.randint(0,29),am=None))
    two=R.sample(range(n),6)
    for j in range(3): recs[two[2*j]]["pi"]=recs[two[2*j+1]]["pi"]=pair[j]
    am=R.sample([i for i in range(int(n*.45)) if i not in two],max(4,n//18))
    note=["The monitoring visit found no open questions at that time.","Two sample shipments arrived late, but the samples were usable.","The ethics committee approved the second version of the consent form.","A local newspaper wrote about the center in the same month.","The pharmacy changed its storage procedure after an audit.","The data manager moved to a different office, and the paper files went to the archive.","The follow-up visits took place by telephone during the winter."]
    P=[]
    for i,r in enumerate(recs):
        v=R.randrange(3); s=f"{r['start'].day} {r['start']:%B %Y}"; x=R.sample(note,2)
        P.append((i,[f"Study {r['code']}. This study examined {r['drug']} in patients with {r['cond']} at the center in {r['city']}. The lead investigator is {r['pi']}. Enrollment started on {s}, and {r['n']} patients were enrolled. {x[0]} The team reported {r['sae']} serious adverse events. {x[1]} The status is: {r['status']}.",
          f"{r['pi']} leads study {r['code']} in {r['city']}. {x[0]} The first patient was enrolled on {s}; in total, {r['n']} patients with {r['cond']} received {r['drug']} or a control. The number of serious adverse events is {r['sae']}. The study is recorded as {r['status']}. {x[1]}",
          f"{r['drug']} for {r['cond']} ({r['city']}), study {r['code']}: {r['n']} patients, start date {s}, serious adverse events {r['sae']}, status {r['status']}. {x[0]} {x[1]} The lead investigator, {r['pi']}, signed the report."][v]))
    for i in am:
        r=recs[i]; r["am"]=R.choice(["n","pi"]); new=R.randint(24,980) if r["am"]=="n" else R.choice(pis[len(pool)+5:len(pool)+60]); r["new"]=new
        t=f"Amendment to study {r['code']}: "+(f"after a recount, the number of enrolled patients was corrected to {new}. The earlier number is not valid." if r["am"]=="n" else f"the lead investigator is now {new}, who replaced {r['pi']}.")
        P.append((R.uniform(n*.6,n-1),t))
    P.sort(key=lambda x:x[0]); doc=f"REGISTRY OF STUDIES ({tag})\n\nAn amendment replaces the earlier information about the same study.\n\n"+"\n\n".join(p[1] for p in P); return recs,am,codes[n:],doc
def sel(R,recs,keys,lo=3,hi=6,ok=lambda r:True):
    c={}
    for r in recs: c.setdefault(tuple(r[k] for k in keys),[]).append(r)
    c=[(k,v) for k,v in sorted(c.items()) if lo<=len(v)<=hi and all(ok(r) for r in v)]; return R.choice(c)
def longdoc(sizes=((55,2),(165,2),(262,2)),name=""):
    docs=[]; qs=[]
    for j in range(max(k for _,k in sizes)):
        for n,k in sizes:
            if j>=k: continue
            tag=f"{name}n{n}-{j+1}"; R=random.Random("doc"+tag); recs,am,absent,doc=registry(R,n,tag); Q=[]; plain=[r for r in recs if not r["am"]]
            for d in(.08,.5,.94): r=min(plain,key=lambda r:abs(recs.index(r)-d*n)); f=R.choice(["sae","n","city"]); Q.append((f"lookup{int(d*100):02}",f"{dict(sae='How many serious adverse events does the registry give for',n='How many patients were enrolled in',city='In which city is the center of')[f]} study {r['code']}?",str(r[f])))
            for r in R.sample([recs[i] for i in am],2): Q.append(("amended"+r["am"]+r["code"],f"{'How many patients were enrolled in' if r['am']=='n' else 'Who is the current lead investigator of'} study {r['code']}?",str(r["new"])))
            Q.append(("absent1",f"What is the status of study {absent[0]}?","NOT FOUND")); r=R.choice(plain); Q.append(("absent2",f"What was the total cost of study {r['code']}?","NOT FOUND"))
            ks=("cond","city") if n>100 else ("cond",); key,v=sel(R,recs,ks,3,7); Q.append(("count","How many studies are about "+key[0]+(f" and have their center in {key[1]}" if len(key)>1 else "")+"?",str(len(v))))
            ks=("drug","cond") if n>100 else ("drug",); key,v=sel(R,recs,ks); Q.append(("sum","What is the total number of serious adverse events in all studies of "+key[0]+(f" for {key[1]}" if len(key)>1 else "")+"?",str(sum(r["sae"] for r in v))))
            ks=("drug","city") if n>100 else ("city",); key,v=sel(R,recs,ks,3,6,lambda r:r["am"]!="n"); m=max(v,key=lambda r:r["n"]); assert sum(r["n"]==m["n"] for r in v)==1; Q.append(("max",("Of all studies of "+key[0]+f" with their center in {key[1]}" if len(key)>1 else f"Of all studies with their center in {key[0]}")+", which one enrolled the most patients? Give its code.",m["code"]))
            c={}
            for r in recs: c.setdefault(r["pi"],[]).append(r)
            two=[v for v in c.values() if len(v)==2 and not any(r["am"]=="pi" for r in v) and not any(x.get("new")==v[0]["pi"] for x in recs)]; v=R.choice(sorted(two,key=lambda v:v[0]["code"])); Q.append(("twohop",f"The lead investigator of study {v[0]['code']} also leads one other study. Give the code of the other study.",v[1]["code"]))
            key,v=sel(R,recs,("status","cond") if n<100 else ("status","cond","city"),2,5); Q.append(("list",f"Give the codes of all studies with the status \"{key[0]}\" that are about {key[1]}"+(f" and have their center in {key[2]}" if len(key)>2 else "")+".",", ".join(sorted(r["code"] for r in v))))
            docs.append(dict(tag=tag,n=n,text=doc)); qs+=[dict(id=f"{tag}:{i:02}{k}",doc=tag,n=n,kind="".join(c for c in k if c.isalpha())[:7].rstrip("KXTRMNPQ"),q=q,a=a) for i,(k,q,a) in enumerate(Q)]
    return dict(docs=docs,qs=qs)
if __name__=="__main__":
    L=ladder(); json.dump(L,open(D/"ladder.json","w"),indent=1); print(len(L),"ladder items;",{k:[x["a"][:40] for x in L if x["kind"]==k][-2:] for k in KINDS})
    for f,a in(("longdoc",dict()),("longdoc_xl",dict(sizes=((700,1),),name="xl-"))):
        X=longdoc(**a); json.dump(X,open(D/f"{f}.json","w"),indent=1); print(f,[(d["tag"],len(d["text"])) for d in X["docs"]],len(X["qs"])); [print("  ",q["id"],"|",q["q"],"|",q["a"]) for q in X["qs"][:12]]
