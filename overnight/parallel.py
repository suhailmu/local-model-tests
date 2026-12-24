"""Does a batch finish sooner with 2 or 4 requests at the same time? Starts its own server on port 11435 for each setting, and stops it. parallel.py <model> [1 2 4]"""
import json,os,subprocess,sys,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
O=Path(__file__).parent; sys.path.insert(0,str(O.parent))
from common import MODELS
key=sys.argv[1]; P="http://127.0.0.1:11435"; rows=json.load(open(O.parent/"data/pubmed_meta.json"))[:16]; out=O/"results/parallel.jsonl"
def post(base,path,b,t=900): return json.load(urllib.request.urlopen(urllib.request.Request(base+path,json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=t))
for m in MODELS.values():
    try: post("http://localhost:11434","/api/generate",dict(model=m,keep_alive=0),60)  # free the memory of the main server
    except Exception as e: print("unload",e)
time.sleep(5)
for n in map(int,sys.argv[2:] or(1,2,4)):
    s=subprocess.Popen(["ollama","serve"],env=dict(os.environ,OLLAMA_HOST="127.0.0.1:11435",OLLAMA_NUM_PARALLEL=str(n),OLLAMA_CONTEXT_LENGTH="8192",OLLAMA_MAX_LOADED_MODELS="1"),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try: urllib.request.urlopen(P+"/api/version",timeout=2); break
            except Exception: time.sleep(.5)
        ask=lambda r: post(P,"/api/chat",dict(model=MODELS[key],stream=False,think="low",options=dict(num_ctx=8192,num_predict=600),messages=[dict(role="user",content="Explain this abstract to a patient in about 150 words.\n\n"+r["abstract"])]))
        ask(rows[0]); lat=[]; t=time.time()
        def one(r): a=time.time(); x=ask(r); lat.append(time.time()-a); return x["eval_count"]
        with ThreadPoolExecutor(n) as ex: tok=sum(ex.map(one,rows))
        w=time.time()-t; r=dict(model=key,parallel=n,requests=len(rows),seconds=w,tokens=tok,tokens_per_s=tok/w,mean_latency=sum(lat)/len(lat)); open(out,"a").write(json.dumps(r)+"\n"); print(r,flush=True)
    finally: s.terminate(); s.wait(30); time.sleep(4)
