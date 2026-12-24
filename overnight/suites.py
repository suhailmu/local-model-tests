"""suites.py <model> <suite> <off|low|high> [filter]   or   suites.py score [suite]. Answers are saved one by one; the check runs on the saved text."""
import ast,base64,json,operator,random,re,sys
from pathlib import Path
O=Path(__file__).parent; sys.path[:0]=[str(O.parent),str(O)]
import common
from common import chat,load
common.RES=RES=O/"results"; J=lambda f: json.load(open(O/"data"/f)); U=lambda t,**k:[dict(role="user",content=t,**k)]
def ans(t):
    t=re.sub(r"\*\*|`","",t or ""); i=t.rfind("ANSWER:")
    if i<0: return ""
    l=[x.strip() for x in t[i+7:].split("\n") if x.strip()]; return l[0].strip(" .") if l else ""
low=lambda s: re.sub(r"\s+"," ",str(s)).strip().lower()
def calc(e):
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}; nums=[]
    def v(n):
        if isinstance(n,ast.BinOp): return ops[type(n.op)](v(n.left),v(n.right))
        if isinstance(n,ast.Constant) and isinstance(n.value,int): nums.append(n.value); return n.value
        raise ValueError
    return v(ast.parse(e.replace("×","*").replace("÷","/").replace("−","-").strip(),mode="eval").body),nums
def g_ladder(it,t):
    a=ans(t); k=it["kind"]
    if k=="countdown":
        try: g=json.loads(it["a"]); x,n=calc(a.split("=")[0]); return abs(x-g["target"])<1e-9 and sorted(n)==sorted(g["nums"])
        except Exception: return False
    if k=="knaves": return sorted(re.findall(r"[A-Z][a-z]+",a))==sorted(it["a"].split(", "))
    if k=="multiply": return re.sub(r"[,\s]","",a)==it["a"]
    if k=="path": return re.findall(r"\d+",a)==[it["a"]]
    if k=="zebra": return low(it["a"])==low(a) or (it["a"].split(",")[0] in a and re.findall(r"\d+",a)==[it["a"][-1]])
    if k=="trace": return re.sub(r"\s","",a)==re.sub(r"\s","",it["a"])
    if k=="swaps": return it["a"] in low(a)
    return low(a)==low(it["a"])
def g_long(it,t):
    a=ans(t); k=it["a"]; code=r"\b[KXTR][MNPQ]-\d{4}\b"
    if k=="NOT FOUND": return "not found" in low(a)
    if re.match(code,k): return sorted(re.findall(code,a))==sorted(re.findall(code,k))
    if k.isdigit(): return re.findall(r"\d+",a.replace(",",""))==[k]
    return low(k) in low(a)
def ladder(f=""): L=J("ladder.json"); return [x for x in L if not f or str(x["level"]) in f]
def longs(file):
    def go(f=""): X=J(file); d={x["tag"]:x["text"] for x in X["docs"]}; return [dict(x,doc_text=d[x["doc"]]) for x in X["qs"] if x["doc"].startswith(f)]
    return go
def mk_long(it): return U(it["doc_text"]+"\n\n---\nQuestion about the registry above: "+it["q"]+"\nUse only the registry. If the registry does not give the answer, write NOT FOUND.\n\nEnd with one line:\nANSWER: <only the answer>")
S={"ladder":(ladder,lambda it:U(it["q"]),g_ladder,16000),"longdoc":(longs("longdoc.json"),mk_long,g_long,8000),"longdoc_xl":(longs("longdoc_xl.json"),mk_long,g_long,8000)}
try:
    import items_text; S.update(items_text.suites(U,ans,low,J))
except ImportError: pass
def main(key,suite,th,f=""):
    items,make,grade,mt=S[suite]
    if suite=="longdoc_xl": common.CTX=131072
    if suite=="ladder" and th=="high": mt=32000  # long thinking must not be cut by the limit of the test
    its=items(f); common.run(suite,key,{"off":False}.get(th,th),its,make,mt); r=load(suite,key,{"off":False}.get(th,th)); print(suite,key,th,sum(grade(i,r[i["id"]]["content"]) for i in its if i["id"] in r),"of",len(its),flush=True)
def boot(d,n=10000):
    R=random.Random(1); m=[sum(R.choices(d,k=len(d)))/len(d) for _ in range(n)]; m.sort(); return m[int(n*.025)],m[int(n*.975)]
def score(only=""):
    for s,(items,_,grade,_) in S.items():
        if only and s!=only: continue
        its=items(); T={}
        for th in(False,"low","high"):
            G={}
            for k in("glimmer","qwen4"):
                r=load(s,k,th)
                if not r: continue
                v={i["id"]:(bool(grade(i,r[i["id"]]["content"])),r[i["id"]],i) for i in its if i["id"] in r}; G[k]=v; n=len(v); by={}
                for ok,_,i in v.values(): by.setdefault((i.get("kind",""),i.get("level") or i.get("n") or ""),[]).append(ok)
                cut=sum(x[1].get("done")=="length" for x in v.values()); err=sum(bool(x[1].get("error")) for x in v.values()); noans=sum("ANSWER:" not in x[1]["content"] for x in v.values()); w=sum(x[1]["wall"] for x in v.values())/n
                print(f"{s} {k} think={th}: {sum(x[0] for x in v.values())}/{n} = {sum(x[0] for x in v.values())/n:.3f} | {w:.1f} s, {sum(x[1].get('out') or 0 for x in v.values())/n:.0f} tok | cut {cut} err {err} no-answer-line {noans}")
                lv=sorted({b for _,b in by},key=str); print("    "+"  ".join(f"[{l}] {sum(sum(o) for (a,b),o in by.items() if b==l)}/{sum(len(o) for (a,b),o in by.items() if b==l)}" for l in lv)); ks=sorted({a for a,_ in by}); print("    "+"  ".join(f"{a}:{'/'.join(str(sum(by[(a,l)])) if (a,l) in by else '-' for l in lv)}" for a in ks))
            if len(G)==2:
                c=[i for i in G["glimmer"] if i in G["qwen4"]]; d=[G["glimmer"][i][0]-G["qwen4"][i][0] for i in c]; lo,hi=boot(d); print(f"  difference (Glimmer minus Qwen 4), n={len(c)}: {sum(d)/len(d):+.3f} [{lo:+.3f}, {hi:+.3f}]",'CLEAR' if lo>0 or hi<0 else 'not clear')
                for i in c:
                    a,b=G["glimmer"][i],G["qwen4"][i]
                    if not a[0] and not b[0] and low(ans(a[1]["content"]))==low(ans(b[1]["content"])): print("  CHECK KEY",i,"both said",ans(a[1]["content"])[:80],"| key",str(a[2].get("a"))[:80])
if __name__=="__main__":
    score(*sys.argv[2:]) if sys.argv[1]=="score" else main(*sys.argv[1:])
