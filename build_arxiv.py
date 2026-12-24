"""Very new AI papers from arXiv: first submitted 2026-12-15 or later, so neither model can have seen them.
Answer key: the categories that the authors chose. 6 papers for each of 10 primary categories."""
import json,random,re,time,urllib.parse,urllib.request
from xml.etree import ElementTree as ET
N={"a":"http://www.w3.org/2005/Atom","x":"http://arxiv.org/schemas/atom"}
CATS=["cs.AI","cs.CL","cs.CV","cs.LG","cs.RO","cs.CR","cs.IR","cs.SE","cs.HC","cs.MA"]
clean=lambda s:re.sub(r"\s+"," ",s).strip()
def get(c):
    q=urllib.parse.urlencode(dict(search_query=f"cat:{c} AND submittedDate:[202612150000 TO 202612232359]",start=0,max_results=150,sortBy="submittedDate",sortOrder="descending"))
    for a in range(4):
        try:
            r=ET.fromstring(urllib.request.urlopen(urllib.request.Request("https://export.arxiv.org/api/query?"+q,headers={"User-Agent":"python-urllib"}),timeout=60).read())
            if r.findall("a:entry",N): return r
        except Exception as e: print(c,repr(e)[:100],flush=True)
        time.sleep(4*(a+1))
    return ET.Element("x")
random.seed(20261223); rows=[]; seen=set()
for c in CATS:
    pool=[]
    for e in get(c).findall("a:entry",N):
        i=e.findtext("a:id",namespaces=N).rsplit("/",1)[1]; p=e.find("x:primary_category",N).get("term"); ab=clean(e.findtext("a:summary",namespaces=N))
        if p!=c or i in seen or not 120<=len(ab.split())<=450: continue
        pool.append(dict(id=i,title=clean(e.findtext("a:title",namespaces=N)),abstract=ab,primary=p,cats=[t.get("term") for t in e.findall("a:category",N) if t.get("term") in CATS],published=e.findtext("a:published",namespaces=N)))
    k=random.sample(pool,min(6,len(pool))); seen|={r["id"] for r in k}; rows+=k; print(c,"pool",len(pool),"kept",len(k),flush=True); time.sleep(3)
json.dump(rows,open("data/arxiv_ai.json","w"),indent=1,ensure_ascii=False)
print(len(rows),"papers",min(r["published"] for r in rows),"to",max(r["published"] for r in rows),"mean words",sum(len(r["abstract"].split()) for r in rows)//max(len(rows),1))
