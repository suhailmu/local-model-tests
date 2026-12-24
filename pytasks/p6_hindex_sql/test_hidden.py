import sqlite3, random
from solution import author_stats_sql
def build(seed):
    r=random.Random(seed); A=[(i,f"A{r.randrange(1000):04d}_{i}") for i in range(1,13)]; P=[(i,f"T{i}",f"202{r.randrange(3,6)}-0{r.randrange(1,4)}-01") for i in range(1,31)]
    S=[]
    for p in P:
        for k,a in enumerate(r.sample(range(1,13),r.randrange(1,5)),1): S.append((p[0],a,k))
    C=[(r.randrange(1,31),min(30,int(r.expovariate(.12))+1)) for _ in range(160)]; C+=C[:25]+[(i,i) for i in range(1,20)]
    return A,P,S,C
def expect(A,P,S,C):
    cit={p[0]:len({a for a,b in C if b==p[0] and a!=b}) for p in P}; out=[]
    for i,n in A:
        ps=[s for s in S if s[1]==i]
        if len(ps)<3: continue
        v=sorted((cit[s[0]] for s in ps),reverse=True); h=sum(c>=k for k,c in enumerate(v,1)); la=0
        for s in ps:
            al=[x[2] for x in S if x[0]==s[0]]; la+=len(al)>=2 and s[2]==max(al)
        lp=max((p for p in P if p[0] in {s[0] for s in ps}),key=lambda p:(p[2],p[0])); out.append((n,len(ps),h,la,lp[1]))
    return sorted(out,key=lambda x:(-x[2],-x[1],x[0]))
def run(d):
    c=sqlite3.connect(":memory:"); c.executescript("create table authors(id integer primary key,name text);create table papers(id integer primary key,title text,pub_date text);create table authorship(paper_id integer,author_id integer,position integer);create table citations(citing_id integer,cited_id integer);")
    for t,rows in zip(("authors","papers","authorship","citations"),d): c.executemany(f"insert into {t} values({','.join('?'*len(rows[0]))})",rows) if rows else None
    return [tuple(x) for x in c.execute(author_stats_sql()).fetchall()]
def test_random():
    for s in range(12): d=build(s); assert run(d)==expect(*d),s
def test_zero_citations():
    d=([(1,"Zed"),(2,"Two")],[(i,f"T{i}","2025-01-01") for i in range(1,5)],[(1,1,1),(2,1,1),(3,1,1),(4,2,1)],[(1,1)]); assert run(d)==[("Zed",3,0,0,"T3")]
