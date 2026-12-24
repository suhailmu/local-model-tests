"""Fresh PubMed test set: MEDLINE-indexed English articles published from 2026-10-01 on (after Muse Glimmer 1.5's
stated 2026-02-28 knowledge cutoff; Qwen4's is not stated). Labels come from PubMed's own indexing."""
import json, random, re, time, urllib.parse, urllib.request
from collections import Counter
from xml.etree import ElementTree as ET
E="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
BASE='"2026/10/01"[dp]:"2026/12/31"[dp] AND medline[sb] AND hasabstract AND english[la]'
STRATA={ # label -> query; labels are the study_type enum
 "randomized_controlled_trial":'"randomized controlled trial"[pt] NOT "meta-analysis"[pt] NOT "systematic review"[pt]',
 "meta_analysis":'"meta-analysis"[pt]',
 "systematic_review":'"systematic review"[pt] NOT "meta-analysis"[pt]',
 "narrative_review":'review[pt] NOT "systematic review"[pt] NOT "meta-analysis"[pt] NOT "case reports"[pt]',
 "case_report":'"case reports"[pt] NOT review[pt]',
 "observational_study":'"observational study"[pt] NOT "randomized controlled trial"[pt] NOT review[pt] NOT "meta-analysis"[pt]',
 "animal_or_lab_study":'animals[mh:noexp] NOT humans[mh] NOT review[pt] NOT "systematic review"[pt] NOT "meta-analysis"[pt]',
}
CHECK={"Humans","Animals","Male","Female","Adult","Aged","Middle Aged","Young Adult","Adolescent","Child","Child, Preschool","Infant","Infant, Newborn","Aged, 80 and over","Mice","Rats","Pregnancy"}
REG=re.compile(r"\b(NCT\d{8}|ISRCTN\d{6,8}|ChiCTR[-A-Za-z0-9]*\d{6,}|CRD\d{8,}|CTRI/\d{4}/\d{2}/\d{6}|ACTRN\d{14}|DRKS\d{8}|jRCT\w?\d{9,10}|UMIN\d{9}|IRCT\w{10,}|KCT\d{7}|TCTR\d{11}|PACTR\d{15}|RBR-\w{6,8})\b")
def get(path,**p):
    for a in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(E+path,urllib.parse.urlencode(p).encode()),timeout=60) as r: return r.read()
        except Exception as ex:
            if a==4: raise
            time.sleep(2**a)
def text(el): return re.sub(r"\s+"," ","".join(el.itertext())).strip() if el is not None else ""
random.seed(20261221); rows=[]; counts={}
for label,q in STRATA.items():
    r=json.loads(get("esearch.fcgi",db="pubmed",retmode="json",retmax=9999,term=f"({q}) AND {BASE}"))["esearchresult"]
    counts[label]=int(r["count"]); ids=random.sample(r["idlist"],min(70,len(r["idlist"]))); time.sleep(.4)
    root=ET.fromstring(get("efetch.fcgi",db="pubmed",retmode="xml",id=",".join(ids))); time.sleep(.4); kept=0
    arts={a.findtext("MedlineCitation/PMID"):a for a in root.findall("PubmedArticle")}
    for pmid in ids:
        a=arts.get(pmid)
        if a is None or kept==25: continue
        ab=" ".join((f"{t.get('Label')}: " if t.get("Label") else "")+text(t) for t in a.findall("MedlineCitation/Article/Abstract/AbstractText"))
        if not 120<=len(ab.split())<=450: continue
        mh=[(m.find("DescriptorName").text,m.find("DescriptorName").get("MajorTopicYN")=="Y" or any(x.get("MajorTopicYN")=="Y" for x in m.findall("QualifierName"))) for m in a.findall("MedlineCitation/MeshHeadingList/MeshHeading")]
        names={n for n,_ in mh}
        if len([n for n in names if n not in CHECK])<4: continue
        species="both" if {"Humans","Animals"}<=names else "humans" if "Humans" in names else "animals" if "Animals" in names else "neither"
        rows.append(dict(pmid=pmid,title=text(a.find("MedlineCitation/Article/ArticleTitle")),abstract=ab,study_type=label,species=species,
            mesh=[n for n,_ in mh if n not in CHECK],mesh_major=[n for n,j in mh if j and n not in CHECK],
            registry_ids=sorted({m.group(1) for m in REG.finditer(ab)}),
            pub_types=[p.text for p in a.findall("MedlineCitation/Article/PublicationTypeList/PublicationType")],
            indexing=a.find("MedlineCitation").get("IndexingMethod") or "Manual/unspecified")); kept+=1
by={}
for r in rows: by.setdefault(r["study_type"],[]).append(r)
for v in by.values():
    for i,r in enumerate(v): r["split"]="train" if i<5 else "val" if i<10 else "test"
json.dump(rows,open("data/pubmed_meta.json","w"),indent=1,ensure_ascii=False)
print("population",counts); print("kept",Counter((r["study_type"],r["split"]) for r in rows if r["split"]=="test")); print(Counter(r["species"] for r in rows),Counter(r["indexing"] for r in rows),"with registry id",sum(bool(r["registry_ids"]) for r in rows),"mean words",sum(len(r["abstract"].split()) for r in rows)//len(rows))
