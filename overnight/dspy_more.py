"""DSPy, second round. dspy_more.py <model> fewshot|gepa|react|react_native [smoke]
fewshot: index task with 6 solved examples in the prompt. gepa: index task, feedback now names the permitted labels. react: the 24 questions about the longest registries, with a search tool instead of the whole text."""
import json,random,re,sys,time
from pathlib import Path
O=Path(__file__).parent; sys.path[:0]=[str(O.parent),str(O)]
import dspy_bench as B
from dspy_bench import *
import suites
LAB=" Permitted study_type values: "+", ".join(ArticleMeta.model_fields["study_type"].annotation.__args__)+". Permitted species values: humans, animals, both, neither. No other label is valid; a paper of a different kind gets the closest permitted label."
def metric2(gold,pred,trace=None,pred_name=None,pred_trace=None): r=metric(gold,pred); return dspy.Prediction(score=r.score,feedback=r.feedback+LAB)
def fewshot(key,smoke):
    ex=[dspy.Example(title=e.title,abstract=e.abstract,meta=ArticleMeta(study_type=e.gold["study_type"],species=e.gold["species"],mesh_headings=e.gold["mesh"][:12])).with_inputs("title","abstract") for e in split("train") if e.gold["mesh"]]
    kinds={}; [kinds.setdefault(e.meta.study_type,e) for e in ex]; pick=list(kinds.values())[:6]; pick+=[e for e in ex if e not in pick][:6-len(pick)]; p=dspy.Predict(Index); p.demos=pick; print("examples:",[e.meta.study_type for e in pick],flush=True)
    evaluate(p,"dspy_fewshot",key,"low",XML(),split("test")[:2 if smoke else None])
def gepa(key,smoke):
    out=RES/f"gepa2_{key}.json"
    if not out.exists():
        t=time.time()
        with dspy.context(lm=lm(key,"low"),adapter=XML()):
            opt=dspy.GEPA(metric=metric2,max_metric_calls=220,reflection_lm=lm(key,"high",32000),num_threads=1,track_stats=True,seed=11,reflection_minibatch_size=4,log_dir=str(O.parent/f"logs/gepa2_{key}"))
            best=opt.compile(dspy.Predict(Index),trainset=split("train"),valset=split("val"))
        best.save(out); d=best.detailed_results; json.dump(dict(seconds=time.time()-t,val=[float(x) for x in d.val_aggregate_scores]),open(RES/f"gepa2_{key}_log.json","w")); print("GEPA",key,f"{time.time()-t:.0f}s val",[round(float(x),3) for x in d.val_aggregate_scores],flush=True)
    pr=dspy.Predict(Index); pr.load(out); evaluate(pr,"dspy_gepa2",key,"low",XML(),split("test"))
class Ask(dspy.Signature):
    """Answer the question about a registry of studies. Use only the registry. An amendment in the registry replaces the earlier information about the same study. If the registry does not give the answer, answer NOT FOUND."""
    question:str=dspy.InputField()
    answer:str=dspy.OutputField(desc="only the answer: a number, a name, codes separated by commas, or NOT FOUND")
class NativeLM(dspy.LM):
    supports_function_calling=property(lambda self:True)  # DSPy does not know these local models, so it would use its text format
def react_native(key,smoke): react(key,smoke,True)
def react(key,smoke,native=False):
    docs={d["tag"]:d["text"].split("\n\n")[2:] for d in json.load(open(O/"data/longdoc.json"))["docs"]}; qs=[q for q in suites.longs("longdoc.json")() if q["n"]==262]; p=RES/f"dspy_react{'_native' if native else ''}.{key}.jsonl"; done={json.loads(l)["id"] for l in p.open()} if p.exists() else set()
    with p.open("a") as f, dspy.context(lm=lm(key,"low",cls=NativeLM) if native else lm(key,"low"),adapter=dspy.adapters.XMLAdapter(use_json_adapter_fallback=False,use_native_function_calling=True) if native else XML()):
        for q in qs[:2] if smoke else qs:
            if q["id"] in done: continue
            P=docs[q["doc"]]; calls=[]
            def search_registry(words:str,page:int=1)->str:
                """Find the paragraphs of the registry that contain ALL of the given words or codes (separated by spaces, upper or lower case). Shows 12 paragraphs on each page and the total number."""
                calls.append(["search",words,page]); w=words.lower().replace(",", " ").split(); h=[x for x in P if all(y in x.lower() for y in w)]; return f"{len(h)} paragraphs found, page {page} of {max(1,-(-len(h)//12))}:\n"+"\n".join(h[(int(page)-1)*12:int(page)*12])
            def calculate(expression:str)->str:
                """Calculate an arithmetic expression with numbers, + - * / and parentheses."""
                calls.append(["calculate",expression]); return str(suites.calc(expression)[0])
            t=time.time()
            try: r=dspy.ReAct(Ask,tools=[search_registry,calculate],max_iters=12)(question=q["q"]); a,e=str(r.answer),None
            except Exception as x: a,e="",f"{type(x).__name__}: {str(x)[:300]}"
            ok=suites.g_long(q,"ANSWER: "+a); f.write(json.dumps(dict(id=q["id"],kind=q["kind"],answer=a,key=q["a"],solved=ok,err=e,calls=calls,wall=time.time()-t),ensure_ascii=False)+"\n"); f.flush(); print(key,q["id"],"OK " if ok else "NO ",a[:60],"|",q["a"][:60],len(calls),"calls",f"{time.time()-t:.0f}s",e or "",flush=True)
if __name__=="__main__": dict(fewshot=fewshot,gepa=gepa,react=react,react_native=react_native)[sys.argv[2]](sys.argv[1],len(sys.argv)>3)
