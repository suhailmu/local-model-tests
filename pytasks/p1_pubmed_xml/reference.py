import re
from xml.etree import ElementTree as ET
def _t(e): return re.sub(r"\s+"," ","".join(e.itertext())).strip() if e is not None else ""
def parse_pubmed(xml):
    out=[]
    for a in ET.fromstring(xml).findall("PubmedArticle"):
        c=a.find("MedlineCitation"); art=c.find("Article"); doi=None
        for i in a.findall("PubmedData/ArticleIdList/ArticleId"):
            if i.get("IdType")=="doi" and _t(i): doi=_t(i); break
        if not doi:
            for e in art.findall("ELocationID"):
                if e.get("EIdType")=="doi" and e.get("ValidYN")!="N": doi=_t(e); break
        au=[]
        for x in art.findall("AuthorList/Author"):
            if x.get("ValidYN")=="N": continue
            if x.find("CollectiveName") is not None: au.append(_t(x.find("CollectiveName")))
            else: au.append((_t(x.find("LastName"))+" "+_t(x.find("Initials"))).strip())
        pd=art.find("Journal/JournalIssue/PubDate"); y=None
        if pd is not None:
            if pd.findtext("Year"): y=int(pd.findtext("Year"))
            else:
                m=re.match(r"\s*(\d{4})",pd.findtext("MedlineDate") or ""); y=int(m[1]) if m else None
        out.append(dict(pmid=_t(c.find("PMID")),title=_t(art.find("ArticleTitle")),abstract=" ".join((s.get("Label")+": " if s.get("Label") else "")+_t(s) for s in art.findall("Abstract/AbstractText")).strip(),doi=doi,authors=au,year=y))
    return out
