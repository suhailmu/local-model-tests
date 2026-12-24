"""Second, independent key for the long documents: read the facts back from the text with patterns, then answer each question from them."""
import json,re,sys
from pathlib import Path
D=Path(__file__).parent/"data"; C=r"[KXTR][MNPQ]-\d{4}"; bad=0
for f in("longdoc.json","longdoc_xl.json"):
    X=json.load(open(D/f)); T={}
    for d in X["docs"]:
        S={}
        for p in d["text"].split("\n\n")[2:]:
            c=re.search(C,p)[0]
            if p.startswith("Amendment"): (S[c].__setitem__("n",int(m[1])) if (m:=re.search(r"corrected to (\d+)",p)) else S[c].__setitem__("pi",re.search(r"investigator is now (.+?), who replaced",p)[1])); continue
            g=lambda *r: next(m[1] for x in r if (m:=re.search(x,p)))
            assert c not in S; S[c]=dict(n=int(g(r"(\d+) patients")),sae=int(g(r"reported (\d+) serious",r"serious adverse events is (\d+)",r"serious adverse events (\d+),")),city=g(r"center in (\w+)\.",r"leads study \S+ in (\w+)\.",r"\((\w+)\), study"),cond=g(r"patients with (\w+)",r"^\w+ for (\w+) \("),drug=g(r"examined (\w+)",r"received (\w+) or",r"^(\w+) for"),pi=g(r"investigator is ([A-Z]\. \w+)",r"^([A-Z]\. \w+) leads",r"investigator, ([A-Z]\. \w+),"),status=g(r"status is: (.+?)\.",r"recorded as (.+?)\.",r"status (active|completed|suspended|closed to enrollment)\."))
        T[d["tag"]]=S
    for q in X["qs"]:
        S=T[q["doc"]]; s=q["q"]; c=re.findall(C,s); m=lambda k: [v for v in S.values() if all(v[a]==b for a,b in k.items())]; codes=lambda k: sorted(x for x,v in S.items() if all(v[a]==b for a,b in k.items()))
        w=lambda key: next((x for x in {v[key] for v in S.values()} if re.search(rf"\b{re.escape(x)}\b",s)),None); k={a:w(a) for a in("drug","cond","city") if w(a)}
        if q["a"]=="NOT FOUND": a="NOT FOUND" if (c[0] not in S or "cost" in s) else "?"
        elif "How many studies" in s: a=str(len(m(k)))
        elif "total number of serious" in s: a=str(sum(v["sae"] for v in m(k)))
        elif "enrolled the most" in s: a=max(codes(k),key=lambda x:S[x]["n"])
        elif "also leads" in s: a=", ".join(x for x in S if S[x]["pi"]==S[c[0]]["pi"] and x!=c[0])
        elif "with the status" in s: a=", ".join(codes(dict(k,status=re.search(r'"(.+?)"',s)[1])))
        elif "serious" in s: a=str(S[c[0]]["sae"])
        elif "How many patients" in s: a=str(S[c[0]]["n"])
        elif "city" in s: a=S[c[0]]["city"]
        else: a=S[c[0]]["pi"]
        if a!=q["a"]: bad+=1; print("DIFFERENT",q["id"],"|",s,"| key",q["a"],"| from the text",a)
    print(f,len(X["qs"]),"questions")
print("differences:",bad)
