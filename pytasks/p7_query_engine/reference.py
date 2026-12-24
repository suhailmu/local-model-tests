import re
TOK=re.compile(r'\s*(?:(\()|(\))|"([^"]*)"|\[([^\]]*)\]|([^\s()\[\]"]+))')
def W(s): return re.findall(r"[^\W_]+",s.lower())
def has(q,star,words,anchor=False,whole=False):
    n=len(q)
    if not n: return False
    for i in range(0,1 if anchor else len(words)-n+1):
        seg=words[i:i+n]
        if len(seg)==n and seg[:-1]==q[:-1] and (seg[-1].startswith(q[-1]) if star else seg[-1]==q[-1]):
            if whole and not star and len(words)!=n: continue
            return True
    return False
def term(t,tag,d):
    tag=(tag or "").lower().strip()
    if tag=="dp":
        m=re.fullmatch(r"\s*(\d{4})(?::(\d{4}))?\s*",t)
        if not m: raise ValueError(t)
        return int(m[1])<=d["year"]<=int(m[2] or m[1])
    star=t.rstrip().endswith("*"); q=W(t); ti,ab=W(d["title"]),W(d["abstract"]); mh=[W(x) for x in d["mesh"]]
    if tag=="ti": return has(q,star,ti)
    if tag=="ab": return has(q,star,ab)
    if tag=="tiab": return has(q,star,ti) or has(q,star,ab)
    if tag=="mh": return any(has(q,star,m,True,True) for m in mh)
    if tag: raise ValueError(tag)
    return has(q,star,ti) or has(q,star,ab) or any(has(q,star,m) for m in mh)
def matches(query,doc):
    toks=[]; i=0; query=query.rstrip()
    while i<len(query):
        m=TOK.match(query,i)
        if not m: raise ValueError(query[i:])
        i=m.end()
        if m[1]: toks.append(["("])
        elif m[2]: toks.append([")"])
        elif m[3] is not None: toks.append(["t",m[3],None])
        elif m[4] is not None:
            if not toks or toks[-1][0]!="t" or toks[-1][2] is not None: raise ValueError("tag")
            toks[-1][2]=m[4]
        elif m[5] in("AND","OR","NOT"): toks.append([m[5]])
        else: toks.append(["t",m[5],None])
    pos=0
    def operand():
        nonlocal pos
        if pos>=len(toks): raise ValueError("missing operand")
        t=toks[pos]; pos+=1
        if t[0]=="t": return term(t[1],t[2],doc)
        if t[0]=="(":
            v=expr()
            if pos>=len(toks) or toks[pos][0]!=")": raise ValueError("unbalanced")
            pos+=1; return v
        raise ValueError("operand")
    def expr():
        nonlocal pos
        v=operand()
        while pos<len(toks) and toks[pos][0]!=")":
            op="AND"
            if toks[pos][0] in("AND","OR","NOT"): op=toks[pos][0]; pos+=1
            r=operand(); v=(v and r) if op=="AND" else (v or r) if op=="OR" else (v and not r)
        return v
    v=expr()
    if pos!=len(toks): raise ValueError("unbalanced")
    return v
