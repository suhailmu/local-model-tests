"""Check every schedule with the rules. python score_schedules.py"""
import json, re, sys
from pathlib import Path
H=Path(__file__).parent; MODELS=["claude-opus-5-6","claude-sonnet-5-6","codex","glimmer","qwen4"]
import ast
src=(H/"make_schedules.py").read_text(); t=ast.parse(src); ns={}
exec(compile(ast.Module([n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=="errors"],[]),"errors","exec"),ns); errors=ns["errors"]
def last_json(s):
    d=json.JSONDecoder(); best=None
    for m in re.finditer(r"\{",s):
        try: o,_=d.raw_decode(s[m.start():])
        except Exception: continue
        if isinstance(o,dict) and "possible" in o: best=o
    return best
def grade(o,r):
    a=last_json(r["content"]); 
    if a is None: return dict(ok=False,why="no answer that can be read"+(" (length limit)" if r.get("done")=="length" else ""))
    if not o["possible"]: return dict(ok=a["possible"] is False,why="" if a["possible"] is False else "gave a plan for the impossible case: "+"; ".join(errors(o["problem"],a.get("start") or {}))[:160])
    if a["possible"] is False: return dict(ok=False,why="said impossible, but a plan exists")
    try: st={k:int(v) for k,v in a["start"].items()}
    except Exception: return dict(ok=False,why="start times cannot be read")
    e=errors(o["problem"],st); end=max(st[j]+o["problem"]["jobs"][j]["minutes"] for j in st if j in o["problem"]["jobs"])
    return dict(ok=not e,why="; ".join(e)[:170],end=end,best=end==o["best"] and not e)
if __name__=="__main__":
    S=json.loads((H/"schedules.json").read_text())
    for o in S: assert errors(o["problem"],o["plan"])==([] if o["possible"] else ["after the deadline"])  # the stored plan of the impossible case is the best one without the deadline
    for m in MODELS:
        v=b=0; line=[]
        for o in S:
            f=H/"results"/f"{o['id']}.{m}.json"
            if not f.exists(): line.append(f"{o['id']} -"); continue
            r=json.loads(f.read_text()); g=grade(o,r); v+=g["ok"]; b+=g.get("best",False); line.append(f"{o['id']} {'ok' if g['ok'] else 'BAD'} {g.get('end','')}/{o['best'] if o['possible'] else 'none'} {r['wall']:.0f}s {g['why']}")
        print(f"{m}: valid {v} of 5, shortest {b} of 4\n   "+"\n   ".join(line))
