import math
from collections import Counter
from fractions import Fraction
def mcnemar_exact(b,c):
    n=b+c
    if n==0: return 1.0
    return float(min(Fraction(1),Fraction(2*sum(math.comb(n,i) for i in range(min(b,c)+1)),2**n)))
def wilson(k,n,z=1.959963984540054):
    if n==0: return (0.0,1.0)
    p=k/n; d=1+z*z/n; m=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0.0,m-h),min(1.0,m+h))
def holm(ps):
    o=sorted(range(len(ps)),key=lambda i:ps[i]); r=[0.0]*len(ps); m=0
    for k,i in enumerate(o): m=max(m,min(1.0,(len(ps)-k)*ps[i])); r[i]=m
    return r
def auroc(y,s):
    P=sum(1 for v in y if v); N=len(y)-P
    if not P or not N: raise ValueError
    o=sorted(range(len(y)),key=lambda i:s[i]); i=0; R=0.0
    while i<len(o):
        j=i
        while j<len(o) and s[o[j]]==s[o[i]]: j+=1
        R+=sum(1 for k in o[i:j] if y[k])*(i+1+j)/2; i=j
    return (R-P*(P+1)/2)/(P*N)
def cohen_kappa(a,b):
    if len(a)!=len(b) or not a: raise ValueError
    n=len(a); po=sum(x==y for x,y in zip(a,b))/n; A,B=Counter(a),Counter(b); pe=sum(A[k]*B[k] for k in A)/n**2
    return 1.0 if pe==1 else (po-pe)/(1-pe)
