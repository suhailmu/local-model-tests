import pytest, random, time
from solution import *
ap=lambda x,y,e=1e-9: abs(x-y)<=e
def test_mcnemar(): assert ap(mcnemar_exact(10,2),0.03857421875) and mcnemar_exact(0,0)==1.0 and mcnemar_exact(5,5)==1.0 and ap(mcnemar_exact(0,6),0.03125) and 0<=mcnemar_exact(2400,2600)<0.01
def test_wilson():
    a,b=wilson(8,10); assert ap(a,0.4901624715,1e-6) and ap(b,0.9433178485,1e-6); assert wilson(0,0)==(0.0,1.0); a,b=wilson(0,20); assert ap(a,0,1e-9) and ap(b,0.1611251581,1e-6)
def test_holm(): assert all(ap(x,y) for x,y in zip(holm([0.01,0.04,0.03,0.005]),[0.03,0.06,0.06,0.02])) and holm([])==[] and holm([0.9,0.8])==[1.0,1.0]
def test_auroc():
    assert auroc([0,0,1,1],[.1,.4,.35,.8])==0.75 and auroc([0,1],[1,1])==0.5
    with pytest.raises(ValueError): auroc([1,1],[1,2])
    r=random.Random(1); y=[r.randrange(2) for _ in range(100000)]; t=time.time(); auroc(y,[r.random() for _ in y]); assert time.time()-t<5
def test_kappa():
    assert ap(cohen_kappa(["a","a","b","b"],["a","b","b","b"]),0.5) and cohen_kappa([1,1],[1,1])==1.0
    for x in (([],[]),([1],[1,2])):
        with pytest.raises(ValueError): cohen_kappa(*x)
