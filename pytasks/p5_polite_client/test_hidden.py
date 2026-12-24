import pytest
from solution import PoliteClient
class W:
    def __init__(s,script,dur=0.05): s.t=100.0; s.starts=[]; s.sleeps=[]; s.script=list(script); s.dur=dur
    def clock(s): return s.t
    def sleep(s,x): assert x>0; s.sleeps.append(x); s.t+=x
    def fetch(s,u):
        s.starts.append(s.t); s.t+=s.dur; r=s.script.pop(0)
        if isinstance(r,Exception): raise r
        return r
def mk(script,dur=0.05,**k): w=W(script,dur); return w,PoliteClient(w.fetch,w.clock,w.sleep,**k)
OK=(200,{},"ok")
def gaps(w): return [b-a for a,b in zip(w.starts,w.starts[1:])]
def test_rate():
    w,c=mk([OK]*4); [c.get("u") for _ in range(4)]; assert w.starts[0]==100 and all(abs(g-1/3)<1e-6 for g in gaps(w))
def test_no_needless_wait():
    w,c=mk([OK]*3,dur=1.0); [c.get("u") for _ in range(3)]; assert w.sleeps==[]
def test_backoff():
    w,c=mk([(500,{},""),(429,{},""),OSError("x"),OK]); assert c.get("u")=="ok"; assert [round(g,3) for g in gaps(w)]==[1.05,2.05,4.05]
def test_retry_after():
    w,c=mk([(429,{"RETRY-AFTER":"7"},""),(503,{"Retry-After":"1"},""),(503,{"retry-after":"Wed, 21 Oct"},""),OK]); c.get("u"); assert [round(g,3) for g in gaps(w)]==[7.05,2.05,4.05]
def test_exhaust():
    w,c=mk([(500,{},"")]*4)
    with pytest.raises(RuntimeError): c.get("u")
    assert len(w.starts)==4
def test_no_retry():
    w,c=mk([(404,{},"")])
    with pytest.raises(ValueError): c.get("u")
    assert len(w.starts)==1
def test_gap_after_failure_across_calls():
    w,c=mk([(404,{},""),OK])
    with pytest.raises(ValueError): c.get("u")
    c.get("u"); assert abs(gaps(w)[0]-1/3)<1e-6
