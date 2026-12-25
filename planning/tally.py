"""Total the judges' scores. python tally.py"""
import json
from pathlib import Path
from collections import defaultdict
H=Path(__file__).parent; T=defaultdict(dict); I=defaultdict(list)
for f in sorted((H/"judged").glob("*.json")):
    plan,rest=f.stem.split(".",1); model,judge=rest.rsplit(".",1); d=json.loads(f.read_text())
    s=sum(v["score"] for v in d["items"].values()); pen=min(4,len(d["false_or_impossible"])); T[model][(plan,judge)]=(s,pen)
    for i,v in d["items"].items(): I[(model,int(i))].append(v["score"])
for m in ["claude-opus-5-6","claude-sonnet-5-6","codex","glimmer","qwen4"]:
    if m not in T: continue
    n=[s-p for s,p in T[m].values()]; by={j:[s-p for (pl,jj),(s,p) in T[m].items() if jj==j] for j in("claude-opus-5-6","codex")}
    print(f"{m:18s} mean {sum(n)/len(n):.1f} of 32 = {100*sum(n)/len(n)/32:.0f}%  | Opus judge {by['claude-opus-5-6']} Codex judge {by['codex']} | raw and penalty {list(T[m].values())}")
print("\nitem  "+"  ".join(m[:12].ljust(12) for m in T))
for i in range(1,17): print(f"{i:4d}  "+"  ".join((" ".join(map(str,I[(m,i)]))).ljust(12) for m in T))
