"""Put the abstracts back. The repository has only the IDs, because the abstracts belong to their authors and publishers.
Gets the text from PubMed (E-utilities) and arXiv, and adds the field "abstract" to the files in data/. Takes about one minute. arXiv sometimes refuses
requests for some time (error 429). In that case, run the program again later: it keeps the text that it has."""
import json,re,time,urllib.parse,urllib.request
from pathlib import Path
from xml.etree import ElementTree as ET
D=Path(__file__).parent/"data"; T=lambda e: re.sub(r"\s+"," ","".join(e.itertext())).strip() if e is not None else ""
def get(url,data=None):
    for a in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url,data,{"User-Agent":"local-model-tests"}),timeout=60).read()
        except Exception as ex:
            if a==3: print("no answer from",url.split("/")[2],"-",ex); return None
            time.sleep(5*2**a)
F={f:json.load(open(D/f)) for f in("pubmed_meta.json","roles.json","claims.json","arxiv_ai.json","ai_claims.json")}
K=lambda r: r.get("pmid") or r.get("paper") or r["id"]
def save():
    for f,rows in F.items():
        for r in rows:
            if K(r) in A: r["abstract"]=A[K(r)]
        json.dump(rows,open(D/f,"w"),indent=1,ensure_ascii=False)
A={}; ids=sorted({r["pmid"] for f in("pubmed_meta.json","roles.json","claims.json") for r in F[f]})
b=get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi",urllib.parse.urlencode(dict(db="pubmed",retmode="xml",id=",".join(ids))).encode())
for a in ET.fromstring(b).findall("PubmedArticle") if b else []:
    A[a.findtext("MedlineCitation/PMID")]=" ".join((f"{t.get('Label')}: " if t.get("Label") else "")+T(t) for t in a.findall("MedlineCitation/Article/Abstract/AbstractText"))
save(); N="{http://www.w3.org/2005/Atom}"; ax=[r["id"] for r in F["arxiv_ai.json"] if "abstract" not in r]
for i in range(0,len(ax),20):
    b=get("https://export.arxiv.org/api/query?"+urllib.parse.urlencode(dict(id_list=",".join(ax[i:i+20]),max_results=20)))
    for e in ET.fromstring(b).findall(N+"entry") if b else []: A[e.findtext(N+"id").split("/abs/")[-1]]=T(e.find(N+"summary"))
    save()
    if i+20<len(ax): time.sleep(4)
missing=sorted({K(r) for rows in F.values() for r in rows if "abstract" not in r}); print(len(A),"abstracts added;","missing: "+", ".join(missing) if missing else "none missing")
