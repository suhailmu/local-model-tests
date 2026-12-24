"""Claims (inference from abstracts), generated reasoning, MMLU-Pro, SimpleQA Verified."""
import json,random,re,sys
from common import *
def claims(): return json.load(open(ROOT/"data/claims.json"))
def mk_claim(it): return [{"role":"user","content":f"Abstract:\n{it['abstract']}\n\nClaim: {it['claim']}\n\nJudging only from the abstract, is the claim supported (stated or directly follows), contradicted (the abstract says otherwise), or not_stated (the abstract gives no information that settles it)? End with one line: ANSWER: supported, ANSWER: contradicted or ANSWER: not_stated"}]
def reasoning():  # interleave the three kinds, so a run cut short still covers all of them
    by={}
    for x in json.load(open(ROOT/"data/reasoning.json")): by.setdefault(x["kind"],[]).append(x)
    return [x for t in zip(*by.values()) for x in t]
def mk_q(it): return [{"role":"user","content":it["q"]}]
def mmlu():
    p=ROOT/"data/mmlu_pro_sample.json"
    if not p.exists():
        from datasets import load_dataset
        d=load_dataset("TIGER-Lab/MMLU-Pro",split="test"); rng=random.Random(20261221); out=[]
        for cat,n in (("health",45),("biology",35),("computer science",25),("psychology",15)):
            for r in rng.sample([x for x in d if x["category"]==cat],n): out.append(dict(id=f"mmlu{r['question_id']}",cat=cat,question=r["question"],options=r["options"],a=r["answer"]))
        json.dump(out,open(p,"w"),indent=1,ensure_ascii=False)
    return json.load(open(p))
def mk_mmlu(it): return [{"role":"user","content":it["question"]+"\n\n"+"\n".join(f"{'ABCDEFGHIJ'[i]}. {o}" for i,o in enumerate(it["options"]))+"\n\nEnd with one line: ANSWER: <letter>"}]
def simpleqa():
    p=ROOT/"data/simpleqa_sample.json"
    if not p.exists():
        from datasets import load_dataset
        d=load_dataset("google/simpleqa-verified",split="eval") ; rng=random.Random(20261221)
        rows=[dict(r) for r in d]; print(rows[0].keys()); out=[dict(id=f"sqa{r['original_index']}",q0=r["problem"],a=r["answer"],topic=r["topic"]) for r in rng.sample(rows,100)]
        json.dump(out,open(p,"w"),indent=1,ensure_ascii=False)
    return json.load(open(p))
def mk_sqa(it): return [{"role":"user","content":it["q0"]+"\n\nAnswer from memory in a few words. If you do not know, say UNKNOWN instead of guessing. End with one line: ANSWER: <answer or UNKNOWN>"}]
SETS={"claims":(claims,mk_claim,8000),"reasoning":(reasoning,mk_q,32000),"mmlu":(mmlu,mk_mmlu,12000),"simpleqa":(simpleqa,mk_sqa,8000)}
if __name__=="__main__":
    key=sys.argv[1]
    for spec in sys.argv[2:]:
        s,th,*n=spec.split(":"); f,m,mt=SETS[s]; run(s,key,{"off":False}.get(th,th),f()[:int(n[0])] if n else f(),m,mt)
