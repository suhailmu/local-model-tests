# 2026-12-23, after the run: the rule for conditions_some_patients in 42251764 was too strict (it rejected "diabetes duration of 10 years or more",
# which only some patients had). Changed for both models: Qwen 4 173 -> 175, Glimmer 175 -> 177 of 180.
"""Who gets what, and for which problem? Ten recent trials where the tested drug, the background treatment, the treated problem and the
other conditions of the patients are easy to mix up. Usage: roles.py <qwen4|glimmer> <attempts> | roles.py score"""
import json,re,sys
from pydantic import BaseModel
from common import *
class Roles(BaseModel):
    tested_treatment:str
    comparator:str
    background_treatments:list[str]
    treated_problem:str
    conditions_all_patients:list[str]
    conditions_some_patients:list[str]
SYSTEM="""You read abstracts of clinical trials. Read the title and abstract and return the roles as JSON. Use only what the abstract says.

- tested_treatment: the treatment that the trial evaluates.
- comparator: what the other group received instead.
- background_treatments: other treatments that all patients in both groups received; empty list if the abstract names none.
- treated_problem: the disease or problem that the tested treatment is meant to improve in this trial.
- conditions_all_patients: diseases or problems that every patient had, because the trial required them.
- conditions_some_patients: other diseases or problems that the abstract says only some of the patients had; empty list if it names none."""
# (must match, must not match) for each field; lists are joined with "; ". None = the list must be empty.
KEY={
"42778148":dict(tested_treatment=(["lorundrostat"],["placebo-lorun"]),comparator=(["placebo"],[]),background_treatments=(["sglt|sodium.glucose","renin|raas|ras "],["lorundrostat"]),treated_problem=(["hypertension|blood pressure|htn"],["diabet"]),conditions_all_patients=(["hypertension|htn","kidney|ckd"],["diabet"]),conditions_some_patients=(["diabet"],["hypertension","kidney"])),
"42555195":dict(tested_treatment=(["esaxerenone"],[]),comparator=(["angiotensin|arb"],["placebo"]),background_treatments=(["angiotensin|arb"],["esaxerenone"]),treated_problem=(["albuminuria"],[]),conditions_all_patients=(["hypertens","diabet"],[]),conditions_some_patients=None),
"43109210":dict(tested_treatment=(["semaglutide"],[]),comparator=(["placebo"],[]),background_treatments=None,treated_problem=(["quality of life|hrqol|depress"],["diabet","obes"]),conditions_all_patients=(["depress"],["diabet","obes"]),conditions_some_patients=None),
"42251764":dict(tested_treatment=(["evolocumab"],[]),comparator=(["placebo"],[]),background_treatments=None,treated_problem=(["cardiovascular|mace|coronary|infarction"],[]),conditions_all_patients=(["diabet"],[]),conditions_some_patients=(["atheroscl"],["(^|; )(high-risk |type 2 )?diabetes( mellitus)?(;|$)"])),
"42680109":dict(tested_treatment=(["nemolizumab"],[]),comparator=(["placebo"],[]),background_treatments=(["dialysis"],[]),treated_problem=(["prurit|itch"],["atopic|prurigo"]),conditions_all_patients=(["kidney|ckd|dialysis"],["atopic|prurigo"]),conditions_some_patients=None),
"42467386":dict(tested_treatment=(["empagliflozin"],[]),comparator=(["placebo"],[]),background_treatments=(["percutaneous|pci"],[]),treated_problem=(["infarction|stemi|ventric|lvef"],["diabet"]),conditions_all_patients=(["stemi|infarction"],["diabet"]),conditions_some_patients=(["diabet"],[])),
"42980248":dict(tested_treatment=(["metformin"],[]),comparator=(["placebo"],[]),background_treatments=(["copd|standard"],["metformin"]),treated_problem=(["copd|pulmonary|fev1|lung"],["diabet"]),conditions_all_patients=(["copd|pulmonary","emphysema"],["diabet"]),conditions_some_patients=None),
"41027507":dict(tested_treatment=(["ferric|iron|fcm"],[]),comparator=(["placebo"],[]),background_treatments=None,treated_problem=(["heart failure|hf|iron defic"],[]),conditions_all_patients=(["heart failure|hf","iron defic"],[]),conditions_some_patients=(["isch"],[])),
"43199700":dict(tested_treatment=(["crocin"],["metformin"]),comparator=(["placebo"],[]),background_treatments=(["metformin"],["crocin"]),treated_problem=(["athero|endothel|lipid|cardiovasc|vascular"],[]),conditions_all_patients=(["diabet"],[]),conditions_some_patients=None),
"42836357":dict(tested_treatment=(["dupilumab"],[]),comparator=(["placebo"],[]),background_treatments=None,treated_problem=(["esophagitis|eoe"],["asthma"]),conditions_all_patients=(["esophagitis|eoe"],["asthma"]),conditions_some_patients=(["asthma","dermatitis"],[])),
}
def field(rule,v):
    t="; ".join(v) if isinstance(v,list) else v; t=t.lower().replace("oesoph","esoph").strip()
    if rule is None: return t in("","none","not stated")
    return all(re.search(p,t) for p in rule[0]) and not any(re.search(p,t) for p in rule[1])
def grade(pmid,content):
    try: m=json.loads(content)
    except Exception: return {f:False for f in KEY[pmid]},None
    return {f:field(r,m[f]) for f,r in KEY[pmid].items()},m
if __name__=="__main__":
    D={r["pmid"]:r for r in json.load(open(ROOT/"data/roles.json"))}; assert set(D)==set(KEY)
    if sys.argv[1]=="score":
        for k in MODELS:
            S={i:grade(i.split("#")[0],r["content"]) for i,r in load("roles",k,"low").items()}; n=sum(len(g) for g,_ in S.values())
            print(k,"fields",sum(sum(g.values()) for g,_ in S.values()),"/",n,"| abstracts with all six right",sum(all(g.values()) for g,_ in S.values()),"/",len(S),"|",{f:sum(g[f] for g,_ in S.values()) for f in Roles.model_fields},"| s",round(sum(r["wall"] for r in load("roles",k,"low").values())/len(S),1))
            for i,(g,m) in S.items():
                for f,ok in g.items():
                    if not ok: print("   MISS",i,f,"->",m and m[f])
    else:
        items=[dict(D[p],id=f"{p}#{a}") for a in range(1,int(sys.argv[2])+1) for p in KEY]
        run("roles",sys.argv[1],"low",items,lambda r:[{"role":"system","content":SYSTEM},{"role":"user","content":f"Title: {r['title']}\n\nAbstract: {r['abstract']}"}],8000,Roles.model_json_schema())
