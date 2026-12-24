"""Clean speed test: nothing else running, unique prompts (no prompt-cache hits), non-test abstracts."""
import json,random,subprocess,sys
from common import *; from metadata import make,Meta
rows=[r for r in json.load(open(ROOT/"data/pubmed_meta.json")) if r["split"]!="test"]; key=sys.argv[1]
class Saved(list):
    """Write the file after every run, so that a time limit loses nothing."""
    def append(self,x): super().append(x); json.dump(dict(runs=list(self)),open(RES/f"speed.{key}.json","w"),indent=1)
out=Saved()
subprocess.run(["ollama","stop",MODELS[key]],capture_output=True); time.sleep(5)
r=chat(key,[{"role":"user","content":"Say hi."}],"low",200); out.append(dict(kind="cold_start",wall=r["wall"]))
rng=random.Random(99)
for n_abs,label in ((1,"~0.5k"),(10,"~4k"),(40,"~15k"),(80,"~30k")):
    for rep in range(3):
        s=rng.sample(rows,min(n_abs,len(rows))) if n_abs<=len(rows) else rows+rng.sample(rows,n_abs-len(rows))
        r=chat(key,[{"role":"user","content":f"Run {rng.random()}.\n\n"+"\n\n".join(x["abstract"] for x in s)+"\n\nWrite a 300-word overview of the main themes above."}],"low",3000)
        out.append(dict(kind="long",label=label,rep=rep,prompt=r.get("prompt"),out=r.get("out"),pp=r["prompt"]/max(r["prompt_s"],1e-6),tg=r["out"]/max(r["gen_s"],1e-6),ttft=r["prompt_s"],wall=r["wall"],err=r.get("error")))
for th in ([False,"low","high"] if key=="qwen4" else ["low","high"]):
    for x in rows[:25]:
        m=make(x); m[1]["content"]=f"[{rng.random()}] "+m[1]["content"]; r=chat(key,m,th,12000,Meta.model_json_schema()); out.append(dict(kind="metadata",think=str(th),out=r.get("out"),wall=r["wall"],tg=r["out"]/max(r["gen_s"],1e-6)))
ps=subprocess.run(["ollama","ps"],capture_output=True,text=True).stdout
fp=subprocess.run("for p in $(pgrep -f 'ollama'); do footprint $p 2>/dev/null | grep -E 'Footprint|phys_footprint'; done",shell=True,capture_output=True,text=True).stdout
json.dump(dict(runs=out,ps=ps,footprint=fp),open(RES/f"speed.{key}.json","w"),indent=1); print("speed",key,"done"); print(ps,fp)
