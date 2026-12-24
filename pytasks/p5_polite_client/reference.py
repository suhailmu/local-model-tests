class PoliteClient:
    def __init__(self, fetch, clock, sleep, rate=3, max_retries=3):
        self.f,self.c,self.s,self.gap,self.m,self.last=fetch,clock,sleep,1/rate,max_retries,None
    def _until(self,t):
        d=t-self.c()
        if d>0: self.s(d)
    def get(self,url):
        nb=None
        for k in range(self.m+1):
            t=[x for x in (nb,None if self.last is None else self.last+self.gap) if x is not None]
            if t: self._until(max(t))
            self.last=self.c(); h={}
            try: st,h,b=self.f(url)
            except OSError: st=None
            if st==200: return b
            if st is not None and st!=429 and not 500<=st<=599: raise ValueError(f"HTTP {st}")
            w=2**k
            for a,v in (h or {}).items():
                if a.lower()=="retry-after":
                    try: w=max(w,float(v))
                    except (TypeError,ValueError): pass
            nb=self.c()+w
        raise RuntimeError("retries exhausted")
