import json, os, time, urllib.request, urllib.error
from pathlib import Path
ROOT=Path(__file__).parent; RES=Path(os.environ.get("RES_DIR") or ROOT/"results"); RES.mkdir(exist_ok=True)
MODELS={"qwen4":"qwen4:35b-a3b","glimmer":"muse-glimmer-1.5:30b-nvfp4","qwencoder":"qwen3-coder-next:q4_K_M"}
CTX=int(os.environ.get("CTX") or 49152)
def chat(key,messages,think,max_tokens=8000,fmt=None,timeout=2400):
    body={"model":MODELS[key],"messages":messages,"stream":False,"think":think,"options":{"num_ctx":CTX,"num_predict":max_tokens},"keep_alive":"2h"}
    if think=="none": body.pop("think")  # a model without a thinking mode
    if think=="off": body["think"]=False  # a model with a thinking mode that is switched off
    if fmt: body["format"]=fmt
    t=time.time()
    try:
        r=json.load(urllib.request.urlopen(urllib.request.Request("http://localhost:11434/api/chat",json.dumps(body).encode(),{"Content-Type":"application/json"}),timeout=timeout))
    except urllib.error.HTTPError as e: return dict(error=f"HTTP {e.code} {e.read()[:300]!r}",content="",wall=time.time()-t)
    except Exception as e: return dict(error=repr(e)[:300],content="",wall=time.time()-t)
    m=r["message"]
    return dict(content=m.get("content",""),thinking=m.get("thinking") or "",done=r.get("done_reason"),out=r.get("eval_count"),prompt=r.get("prompt_eval_count"),
        gen_s=(r.get("eval_duration") or 0)/1e9,prompt_s=(r.get("prompt_eval_duration") or 0)/1e9,wall=time.time()-t)
def run(name,key,think,items,make,max_tokens=8000,fmt=None):
    """Resumable: one JSON line per item in results/<name>.<model>.<think>.jsonl"""
    p=RES/f"{name}.{key}.{think}.jsonl"; done={json.loads(l)["id"] for l in p.open()} if p.exists() else set(); t0=time.time()
    with p.open("a") as f:
        for it in items:
            if it["id"] in done: continue
            r=chat(key,make(it),think,max_tokens,fmt); f.write(json.dumps(dict(id=it["id"],**r),ensure_ascii=False)+"\n"); f.flush()
    print(f"{name} {key} {think}: {len(items)} items, {time.time()-t0:.0f}s",flush=True)
def load(name,key,think): 
    p=RES/f"{name}.{key}.{think}.jsonl"
    return {r["id"]:r for r in map(json.loads,p.open())} if p.exists() else {}
