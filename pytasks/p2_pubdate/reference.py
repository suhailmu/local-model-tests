import re, calendar
M={m.lower():i for i,m in enumerate(calendar.month_name) if m}; M.update({m.lower():i for i,m in enumerate(calendar.month_abbr) if m}); M["sept"]=9
S=dict(spring=3,summer=6,autumn=9,fall=9,winter=12)
def normalize_pubdate(s):
    s=re.sub(r"\s+"," ",(s or "").strip()); m=re.match(r"(\d{4})(?!\d)",s)
    if not m: return None
    y=m[1]; rest=s[4:]
    if not rest.startswith(" "): return y
    rest=rest.strip(); q=re.match(r"([1-4])(?:st|nd|rd|th) quarter",rest,re.I)
    if q: return f"{y}-{(int(q[1])-1)*3+1:02d}"
    t=re.match(r"([A-Za-z]+|\d{1,2})\.?(?: (\d{1,2})(?!\d))?",rest)
    if not t: return y
    w=t[1].lower()
    if w in S: return f"{y}-{S[w]:02d}"
    mo=int(w) if w.isdigit() else M.get(w)
    if not mo or not 1<=mo<=12: return y
    if t[2] and 1<=int(t[2])<=calendar.monthrange(int(y),mo)[1]: return f"{y}-{mo:02d}-{int(t[2]):02d}"
    return f"{y}-{mo:02d}"
