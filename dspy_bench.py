"""DSPy: (A) typed output with two adapters, (B) GEPA with each model as student and as reflection model,
(C) the plain-language summary task from an earlier project (its articles and prompts are not in this repository) with its zero-shot and MIPROv2-winning prompts."""
import json,os,random,sys,time
os.environ.setdefault("DSPY_CACHEDIR",str(__import__("pathlib").Path(__file__).parent/"logs/dspy_cache"))
from typing import Literal
import dspy
from pydantic import BaseModel,Field
from common import *
VOC={l.strip().lower() for l in open(ROOT/"data/mesh_descriptors.txt") if l.strip()}
class ArticleMeta(BaseModel):
    study_type:Literal["randomized_controlled_trial","meta_analysis","systematic_review","narrative_review","case_report","observational_study","animal_or_lab_study"]
    species:Literal["humans","animals","both","neither"]
    mesh_headings:list[str]=Field(description="6 to 12 MeSH descriptor names")
class Index(dspy.Signature):
    """Extract metadata from the PubMed abstract."""
    title:str=dspy.InputField()
    abstract:str=dspy.InputField()
    meta:ArticleMeta=dspy.OutputField()
def lm(key,think,mt=12000,cls=None):
    return (cls or dspy.LM)("openai/"+MODELS[key],api_base=os.environ.get("API_BASE","http://localhost:11434/v1"),api_key="ollama",temperature=1.0,max_tokens=mt,cache=False,num_retries=1,reasoning_effort=think,timeout=1800)
def f1(gold,pred):
    g={x.lower() for x in gold}; p={x.strip().lower() for x in pred}; k=len(g&p); return 2*k/(len(g)+len(p)) if g or p else 1.0
def parts(gold,meta): return dict(study=float(meta.study_type==gold["study_type"]),species=float(meta.species==gold["species"]),mesh=f1(gold["mesh"],meta.mesh_headings))
def comp(p): return .4*p["study"]+.2*p["species"]+.4*p["mesh"]
def metric(gold,pred,trace=None,pred_name=None,pred_trace=None):
    m=getattr(pred,"meta",None)
    if m is None: return dspy.Prediction(score=0.0,feedback="No valid metadata was returned.")
    g=gold.gold; p=parts(g,m); f=[]
    f.append("study_type is right." if p["study"] else f"study_type should be {g['study_type']}, not {m.study_type}.")
    f.append("species is right." if p["species"] else f"species should be {g['species']}, not {m.species}.")
    have={x.lower() for x in m.mesh_headings}; gs={x.lower() for x in g["mesh"]}
    f.append(f"MeSH F1 {p['mesh']:.2f}. Target headings from PubMed's indexers (check tags such as Humans, Male, Adult or Rats are recorded elsewhere, so they are left out): {', '.join(g['mesh'])}. Missed: {', '.join(x for x in g['mesh'] if x.lower() not in have) or 'none'}. Not in the target: {', '.join(x for x in m.mesh_headings if x.lower() not in gs) or 'none'}. Not real MeSH descriptors: {', '.join(x for x in m.mesh_headings if x.lower() not in VOC) or 'none'}.")
    return dspy.Prediction(score=comp(p),feedback=" ".join(f))
rows=json.load(open(ROOT/"data/pubmed_meta.json"))
def split(s): 
    v=[dspy.Example(title=r["title"],abstract=r["abstract"],gold=r).with_inputs("title","abstract") for r in rows if r["split"]==s]; random.Random(1).shuffle(v); return v
def evaluate(prog,name,key,think,adapter,items):
    p=RES/f"{name}.{key}.jsonl"; done={json.loads(l)["id"] for l in p.open()} if p.exists() else set()
    with p.open("a") as f, dspy.context(lm=lm(key,think),adapter=adapter):
        for ex in items:
            if ex.gold["pmid"] in done: continue
            t=time.time()
            try: m=prog(title=ex.title,abstract=ex.abstract).meta; r=dict(ok=True,**parts(ex.gold,m),meta=m.model_dump())
            except Exception as e: r=dict(ok=False,study=0.,species=0.,mesh=0.,err=f"{type(e).__name__}: {str(e)[:400]}")
            r.update(id=ex.gold["pmid"],score=comp(r),wall=time.time()-t); f.write(json.dumps(r,ensure_ascii=False)+"\n"); f.flush()
    v=[json.loads(l) for l in p.open()]; print(name,key,f"n={len(v)} parsed={sum(x['ok'] for x in v)} score={sum(x['score'] for x in v)/len(v):.3f} study={sum(x['study'] for x in v)/len(v):.3f} species={sum(x['species'] for x in v)/len(v):.3f} mesh={sum(x['mesh'] for x in v)/len(v):.3f} s/item={sum(x['wall'] for x in v)/len(v):.1f}",flush=True)
CHAT=lambda: dspy.ChatAdapter(use_json_adapter_fallback=False)
XML=lambda: dspy.adapters.XMLAdapter(use_json_adapter_fallback=False)  # the DSPy 3.5 default
if __name__=="__main__":
    key,stage=sys.argv[1],sys.argv[2]; test=split("test")
    if stage=="adapters":
        evaluate(dspy.Predict(Index),"dspy_xml",key,"low",XML(),test); evaluate(dspy.Predict(Index),"dspy_json",key,"low",dspy.JSONAdapter(),test)
    if stage=="chat": evaluate(dspy.Predict(Index),"dspy_chat",key,"low",CHAT(),test)
    if stage=="gepa":
        out=RES/f"gepa_{key}.json"
        if not out.exists():
            t=time.time()
            with dspy.context(lm=lm(key,"low"),adapter=XML()):
                opt=dspy.GEPA(metric=metric,max_metric_calls=300,reflection_lm=lm(key,"high",32000),num_threads=1,track_stats=True,seed=7,reflection_minibatch_size=4)
                best=opt.compile(dspy.Predict(Index),trainset=split("train"),valset=split("val"))
            best.save(out); d=best.detailed_results; json.dump(dict(seconds=time.time()-t,val=[float(x) for x in d.val_aggregate_scores],instructions=[next(iter(c.predictors())).signature.instructions if hasattr(c,"predictors") else str(c) for c in d.candidates]),open(RES/f"gepa_{key}_trace.json","w"),indent=1)
            print("GEPA",key,f"{time.time()-t:.0f}s val",[round(float(x),3) for x in d.val_aggregate_scores],flush=True)
        prog=dspy.Predict(Index); prog.load(out); evaluate(prog,"dspy_gepa",key,"low",XML(),test)
    if stage=="summary":
        D=Path.home()/"code/dspy-2"; arts=[json.loads(l) for l in open(D/"data/test_articles.jsonl")]
        class PlainLanguageSummary(dspy.Signature):
            abstract:str=dspy.InputField(desc="Scientific article abstract")
            summary:str=dspy.OutputField(desc="One or two plain-language sentences, at most 40 words")
        runp=json.load(open(D/"results/run-20260808T143401Z/programs/mipro_v2.json")); zero=json.load(open(D/"results/run-20260808T143401Z/programs/zero_shot.json"))
        def ins(o): 
            if isinstance(o,dict):
                if "instructions" in o: return o["instructions"]
                for v in o.values():
                    r=ins(v)
                    if r: return r
        for nm,o in (("zero",zero),("mipro",runp)):
            pr=dspy.Predict(PlainLanguageSummary.with_instructions(ins(o))); p=RES/f"summary_{nm}.{key}.jsonl"; done={json.loads(l)["id"] for l in p.open()} if p.exists() else set()
            with p.open("a") as f, dspy.context(lm=lm(key,"low"),adapter=XML()):
                for a in arts:
                    if a["pmid"] in done: continue
                    t=time.time()
                    try: s=pr(abstract=a["abstract"]).summary; e=None
                    except Exception as x: s="";e=str(x)[:300]
                    f.write(json.dumps(dict(id=a["pmid"],summary=s,err=e,wall=time.time()-t),ensure_ascii=False)+"\n"); f.flush()
            print("summary",nm,key,"done",flush=True)
