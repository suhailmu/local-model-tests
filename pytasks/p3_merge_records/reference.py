import re, unicodedata
from collections import defaultdict
def merge_records(records):
    n=len(records); p=list(range(n))
    def find(x):
        while p[x]!=x: p[x]=p[p[x]]; x=p[x]
        return x
    def union(a,b): p[find(a)]=find(b)
    def s(v): return "" if v is None else str(v).strip()
    P={}; D={}; TT=defaultdict(list); pm=[]
    for i,r in enumerate(records):
        a=s(r.get("pmid")); pm.append(a)
        if a: union(i,P.setdefault(a,i))
        d=re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)\s*","",s(r.get("doi")).lower()).strip()
        if d: union(i,D.setdefault(d,i))
        t="".join(c for c in unicodedata.normalize("NFKD",s(r.get("title"))) if not unicodedata.combining(c)).lower()
        t="".join(c for c in t if c.isalnum())
        y=s(r.get("year"))
        if len(t)>=20 and y: TT[(t,int(y))].append(i)
    def link(a,b):
        # a, b: index lists; union pairs that do not have two different PMIDs
        A=defaultdict(list); B=defaultdict(list)
        for i in a: A[pm[i]].append(i)
        for i in b: B[pm[i]].append(i)
        for k,v in A.items():
            if k:
                for t in (B.get(k),B.get("")):
                    if t:
                        for i in t: union(v[0],i)
                        for i in v: union(i,t[0])
            else:
                for t in B.values():
                    for i in t: union(v[0],i)
                    for i in v: union(i,t[0])
    for (t,y),v in list(TT.items()):
        link(v,v)
        if (t,y+1) in TT: link(v,TT[(t,y+1)])
    c=defaultdict(list)
    for i in range(n): c[find(i)].append(i)
    return sorted(c.values())
