"""Procedurally generated, solver-verified problems: no published answer to memorise."""
import itertools, json, random
rng=random.Random(20261221); out=[]
# A. ordering/attribute puzzles, unique solution by brute force
N5=["Ana","Bo","Cleo","Dev","Eli"]; D=["RCT","cohort","case series","meta-analysis","registry"]; Y=["asthma","sepsis","lupus","gout","stroke"]
perms=list(itertools.permutations(range(5)))
def clue(sol):
    pos,d,y=sol; k=rng.randrange(7); i,j=rng.sample(range(5),2)
    nm=lambda i:N5[i]
    if k==0: return (f"{nm(i)} presents {'before' if pos[i]<pos[j] else 'after'} {nm(j)}.",lambda s,i=i,j=j,b=pos[i]<pos[j]:(s[0][i]<s[0][j])==b)
    if k==1: return (f"The person presenting the {D[d[i]]} speaks {'before' if pos[i]<pos[j] else 'after'} the person who studies {Y[y[j]]}.",lambda s,a=d[i],c=y[j],b=pos[i]<pos[j]:(s[0][s[1].index(a)]<s[0][s[2].index(c)])==b and s[1].index(a)!=s[2].index(c))
    if k==2: return (f"{nm(i)} does not study {Y[y[j]]}.",lambda s,i=i,c=y[j]:s[2][i]!=c)
    if k==3: return (f"The {D[d[i]]} is not about {Y[y[j]]}.",lambda s,a=d[i],c=y[j]:s[1].index(a)!=s[2].index(c))
    if k==4: return (f"{nm(i)} does not present the {D[d[j]]}.",lambda s,i=i,a=d[j]:s[1][i]!=a)
    if k==5 and abs(pos[i]-pos[j])==1: return (f"{nm(i)} and {nm(j)} present back to back.",lambda s,i=i,j=j:abs(s[0][i]-s[0][j])==1)
    return (f"Exactly {abs(pos[i]-pos[j])-1} talks come between {nm(i)}'s talk and the {Y[y[j]]} talk.",lambda s,i=i,c=y[j],g=abs(pos[i]-pos[j]):abs(s[0][i]-s[0][s[2].index(c)])==g)
def all_solutions(cl,limit=2):
    n=0; first=None
    for p in perms:
        for d in perms:
            for y in perms:
                s=(p,d,y)
                if all(c[1](s) for c in cl):
                    n+=1; first=first or s
                    if n>=limit: return n,first
    return n,first
while sum(o["kind"]=="puzzle" for o in out)<14:
    sol=tuple(rng.choice(perms) for _ in range(3)); cl=[]; seen=set(); cand=[(p,d,y) for p in perms for d in perms for y in rng.sample(perms,120)] if False else None
    pool=None
    for _ in range(200):
        t,f=clue(sol)
        if t in seen: continue
        new=[s for s in (pool if pool is not None else itertools.product(perms,perms,perms)) if f(s)]
        if pool is not None and len(new)==len(pool): continue
        seen.add(t); cl.append((t,f)); pool=new
        if len(pool)==1: break
    if len(pool)!=1 or pool[0]!=sol: continue
    # drop redundant clues
    order=sorted(range(5),key=lambda i:sol[0][i]); rng.shuffle(cl)
    out.append(dict(id=f"puzzle{len(out)}",kind="puzzle",q="Five researchers (Ana, Bo, Cleo, Dev, Eli) give one talk each, in slots 1 to 5. Each presents a different study type (RCT, cohort, case series, meta-analysis, registry) on a different disease (asthma, sepsis, lupus, gout, stroke).\n"+"\n".join(f"- {t}" for t,_ in cl)+"\nWork out the full schedule. End with one line in exactly this form, slots in order 1 to 5:\nANSWER: name/study type/disease; name/study type/disease; name/study type/disease; name/study type/disease; name/study type/disease",
        a="; ".join(f"{N5[i]}/{D[sol[1][i]]}/{Y[sol[2][i]]}" for i in order),n_clues=len(cl)))
# B. knights and knaves, 7 people, unique
NM=["Ann","Ben","Cat","Dan","Eve","Fay","Gus"]
while sum(o["kind"]=="knaves" for o in out)<14:
    st=[]
    for i in range(7):
        k=rng.randrange(5); a,b=rng.sample([x for x in range(7) if x!=i],2)
        st.append([(f"{NM[a]} is a knave.",lambda w,a=a:not w[a]),(f"{NM[a]} and {NM[b]} are the same type.",lambda w,a=a,b=b:w[a]==w[b]),(f"At least one of {NM[a]} and {NM[b]} is a knight.",lambda w,a=a,b=b:w[a] or w[b]),(f"Exactly {(n:=rng.randrange(2,6))} of the seven of us are knights.",lambda w,n=n:sum(w)==n),(f"If {NM[a]} is a knight, then {NM[b]} is a knave.",lambda w,a=a,b=b:(not w[a]) or (not w[b]))][k])
    sols=[w for w in itertools.product([True,False],repeat=7) if all(bool(st[i][1](w))==w[i] for i in range(7))]
    if len(sols)!=1 or not 2<=sum(sols[0])<=5: continue
    out.append(dict(id=f"knaves{len(out)}",kind="knaves",q="On an island, knights always tell the truth and knaves always lie. Seven islanders speak:\n"+"\n".join(f'- {NM[i]}: "{st[i][0]}"' for i in range(7))+"\nWho are the knights? End with one line in exactly this form, names in alphabetical order:\nANSWER: name, name, ...",a=", ".join(NM[i] for i in range(7) if sols[0][i])))
# C. clinical-trial and diagnostic arithmetic
for i in range(14):
    if i%2==0:
        n=rng.randrange(300,900); drop1,drop2=rng.randrange(8,30),rng.randrange(8,30); e1=rng.randrange(20,60); e2=e1+rng.randrange(15,60); d1,d2=rng.randrange(2,6),rng.randrange(2,6)
        r1=(e1+d1)/n; r2=(e2+d2)/n; import math
        a=f"{(r2-r1)*100:.2f}; {math.ceil(1/(r2-r1))}; {(1-r1/r2)*100:.1f}"
        q=f"A trial randomised {2*n} patients 1:1 to drug or placebo. In the drug arm {e1} patients had an observed event and {drop1} dropped out; {d1} of those dropouts were later found in registry follow-up to have had the event before the study ended. In the placebo arm {e2} had an observed event and {drop2} dropped out, {d2} of whom were later found to have had the event. All other dropouts were event-free. Using the intention-to-treat population and all known events, give the absolute risk reduction in percentage points (2 decimals), the number needed to treat (round up to a whole number) and the relative risk reduction in percent (1 decimal). End with one line in exactly this form:\nANSWER: ARR; NNT; RRR"
    else:
        s1,p1,s2,p2=[rng.randrange(70,98) for _ in range(4)]; prev=rng.choice([2,3,4,5,6,8,12]); N=100000
        D1=N*prev/100; tp=D1*s1/100*s2/100; fp=(N-D1)*(1-p1/100)*(1-p2/100); miss=D1-tp
        a=f"{100*tp/(tp+fp):.1f}; {round(miss)}"
        q=f"A disease affects {prev}% of {N:,} people screened. Everyone has test A (sensitivity {s1}%, specificity {p1}%). Only people positive on test A have test B (sensitivity {s2}%, specificity {p2}%, independent of test A given disease status). A person is called positive only if both tests are positive. Give the positive predictive value of a final positive result in percent (1 decimal) and the number of diseased people the programme misses (nearest whole number). End with one line in exactly this form:\nANSWER: PPV; missed"
    out.append(dict(id=f"stats{len(out)}",kind="stats",q=q,a=a))
json.dump(out,open("data/reasoning.json","w"),indent=1); print(len(out)); print(out[0]["q"],"\n",out[0]["a"]); print(out[15]["q"],"\n",out[15]["a"]); print(out[-1]["q"],"\n",out[-1]["a"]); print([o.get("n_clues") for o in out if o["kind"]=="puzzle"])
