"""python judge.py  -> judged/<plan>.<judge>.json for each project plan. The judge gets one plan, no name, no other plan. Skips what exists."""
import json, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import run
H=Path(__file__).parent; J=H/"judged"; J.mkdir(exist_ok=True)
rub=(H/"RUBRIC.md").read_text(); rub=rub[rub.index("The items come"):rub.index("Two judges")]
ASK="""Score the project plan below with the scoring sheet. Be strict and literal: give 2 only when the plan itself states a specific method that a team can carry out, 1 when it only names the point, 0 when it is absent or wrong. Do not give credit for what the author probably meant. Do not reward length or style.

SCORING SHEET
{r}

THE REQUEST THAT THE AUTHOR RECEIVED
{c}

THE PLAN
{p}

END OF THE PLAN. Answer with one JSON object and nothing else:
{{"items": {{"1": {{"score": 0, "evidence": "<at most 20 words from the plan, or what is missing>"}}, ... "16": {{...}}}}, "false_or_impossible": ["<statement or step that is false or cannot work, and why>"], "best_idea": "<one sentence>", "worst_gap": "<one sentence>"}}"""
run.SYSTEM="You are a strict, independent reviewer of engineering plans. Use only the text that you receive. Do not use tools and do not run commands."
def one(a):
    f,j=a; o=J/f"{f.stem}.{j}.json"
    if o.exists(): return f"{o.stem} exists"
    for _ in range(2):
        r=run.cloud(j,ASK.format(r=rub,c=(H/"challenge.md").read_text(),p=json.loads(f.read_text())["content"])); s=r["content"]
        try:
            d=json.loads(s[s.index("{"):s.rindex("}")+1]); assert set(d["items"])=={str(i) for i in range(1,17)} and all(v["score"] in(0,1,2) for v in d["items"].values())
            o.write_text(json.dumps(d,ensure_ascii=False,indent=1)); return f"judged one plan in {r['wall']:.0f}s"
        except Exception as e: err=repr(e)[:120]+" "+str(r.get("error"))[:120]
    return "FAILED "+o.stem+" "+err
if __name__=="__main__":
    todo=[(f,j) for f in sorted((H/"results").glob("plan?.*.json")) for j in("claude-opus-5-6","codex")]
    with ThreadPoolExecutor(6) as ex:
        for x in ex.map(one,todo): print(x,flush=True)
