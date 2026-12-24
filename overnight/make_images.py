"""30 invented images with known answers. Run with a Python that has matplotlib and PIL."""
import json,random
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).parent/"data"; I=D/"img"; X=[]
F=lambda n,s: ImageFont.truetype(n,s); HV="/System/Library/Fonts/Helvetica.ttc"
hand=[p for p in("/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf","/System/Library/Fonts/Noteworthy.ttc","/System/Library/Fonts/Supplemental/Brush Script.ttf","/System/Library/Fonts/Supplemental/Chalkduster.ttf") if Path(p).exists()]
def add(k,i,q,a,**x): X.append(dict(id=f"{k}{i+1}",kind=k,img=f"{k}{i+1}.png",q=q,a=a,**x))
def save(k,i): plt.savefig(I/f"{k}{i+1}.png",dpi=110,bbox_inches="tight"); plt.close()
for i in range(3):
    R=random.Random(100+i); N=np.random.default_rng(100+i)
    # bar
    c=["Tampa","Oslo","Lyon","Perth","Quito","Leeds"]; v=[R.randint(12,95) for _ in c]; plt.figure(figsize=(6.4,4)); plt.bar(c,v,color="#4a78a8"); plt.ylim(0,100); plt.grid(axis="y",alpha=.4); plt.ylabel("Patients enrolled"); save("bar",i); a,b=R.sample(range(6),2); add("bar",i,f"Read the chart. About how many patients did {c[a]} and {c[b]} enroll? Give the two numbers in this order, separated by a comma.",[v[a],v[b]],tol=3)
    # line crossing
    m=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]; k=R.randint(4,9); A=[60-1.5*j+R.uniform(-2,2) for j in range(12)]; B=[A[j]-(3+2.2*(k-j)) if j<k else A[j]+4+1.8*(j-k) for j in range(12)]; plt.figure(figsize=(6.4,4)); plt.plot(m,A,"o-",label="Placebo",color="#b0413e"); plt.plot(m,B,"s-",label="Drug",color="#33658a"); plt.legend(); plt.grid(alpha=.3); plt.ylabel("Mean score"); save("line",i); add("line",i,"In which month is the Drug line above the Placebo line for the first time? Give the three-letter month.",m[k])
    # forest
    n=9; nm=[f"{x} {2012+j}" for j,x in enumerate(R.sample(["Abbott","Bauer","Chen","Dimas","Egan","Fuchs","Gupta","Hauge","Ito","Jonas","Kovac","Lund"],n))]; plt.figure(figsize=(6.6,4.6)); cr=[]
    for j in range(n):
        while 1:
            h=np.exp(N.normal(-.25,.3)); w=N.uniform(.12,.55); lo,hi=h*np.exp(-w),h*np.exp(w)
            if abs(np.log(lo))>.07 and abs(np.log(hi))>.07: break
        if lo<1<hi: cr.append(nm[j])
        plt.plot([lo,hi],[n-j]*2,"k-",lw=1.3); plt.plot(h,n-j,"s",color="k",ms=6)
    plt.axvline(1,color="gray",ls="--"); plt.xscale("log"); plt.xticks([.3,.5,1,2],["0.3","0.5","1","2"]); plt.minorticks_off(); plt.yticks(range(n,0,-1),nm); plt.xlabel("Hazard ratio (95% confidence interval)"); save("forest",i); add("forest",i,"This is a forest plot. List the studies whose 95% confidence interval includes 1. Give each name with its year, separated by commas.",cr)
    # survival curves
    med=[R.randint(16,30),R.randint(7,14)]; plt.figure(figsize=(6.4,4.2)); true=[]
    for M,cl,lb in zip(med,("#33658a","#b0413e"),("Drug","Placebo")):
        t=np.sort(N.exponential(M/np.log(2),160)); s=1-np.arange(1,161)/160; j=np.argmax(s<=.5); true.append(round(float(t[j]),1)); plt.step(np.r_[0,t],np.r_[1,s],where="post",color=cl,label=lb)
    plt.xlim(0,48); plt.ylim(0,1); plt.xticks(range(0,49,6)); plt.yticks([0,.25,.5,.75,1]); plt.grid(alpha=.35); plt.legend(); plt.xlabel("Months"); plt.ylabel("Fraction alive"); save("survival",i); add("survival",i,"These are survival curves. What is the median survival in months for Drug and for Placebo? Give the two numbers in this order, separated by a comma.",true,tol=1.5)
    # table
    im=Image.new("RGB",(900,470),"white"); d=ImageDraw.Draw(im); f=F(HV,20); hd=["Patient","Sex","Age","ALT (U/L)","CRP (mg/L)","Status"]; xs=[20,150,240,330,490,660]; [d.text((x,14),h,font=f,fill="black") for x,h in zip(xs,hd)]; d.line((10,44,890,44),fill="black",width=2); ok=[]
    for j in range(10):
        r=[f"P-{R.randint(100,999)}",R.choice("FM"),R.randint(24,88),R.randint(12,95),round(R.uniform(.5,14),1),R.choice(["on treatment","completed","withdrawn"])]; [d.text((x,54+j*40),str(y),font=f,fill="black") for x,y in zip(xs,r)]; d.line((10,86+j*40,890,86+j*40),fill="#cccccc")
        if r[3]>40 and r[4]<7: ok.append(r[0])
    im.save(I/f"table{i+1}.png"); add("table",i,"Which patients have an ALT above 40 and a CRP below 7? Give the patient codes, separated by commas.",ok)
    # patient flow
    s=R.randint(380,620); ex=R.randint(60,140); rn=s-ex; a1=rn//2+R.randint(-3,3); a2=rn-a1; l1,w1,l2,w2=[R.randint(3,19) for _ in range(4)]; im=Image.new("RGB",(900,640),"white"); d=ImageDraw.Draw(im); f=F(HV,19)
    def box(x,y,w,h,t): d.rectangle((x,y,x+w,y+h),outline="black",width=2); d.multiline_text((x+12,y+10),t,font=f,fill="black",spacing=6)
    box(320,20,260,50,f"Screened (n = {s})"); box(610,100,270,50,f"Not eligible (n = {ex})"); box(320,180,260,50,"Randomized"); box(90,290,300,50,f"Drug group (n = {a1})"); box(510,290,300,50,"Placebo group"); box(90,390,300,82,f"Lost to follow-up (n = {l1})\nWithdrew consent (n = {w1})"); box(510,390,300,82,f"Lost to follow-up (n = {l2})\nWithdrew consent (n = {w2})"); box(90,530,300,50,"Analyzed"); box(510,530,300,50,"Analyzed")
    for q in((450,70,450,180),(450,125,610,125),(450,230,450,260),(240,260,660,260),(240,260,240,290),(660,260,660,290),(240,340,240,390),(660,340,660,390),(240,472,240,530),(660,472,660,530)): d.line(q,fill="black",width=2)
    im.save(I/f"flow{i+1}.png"); add("flow",i,"This is a patient flow diagram. Some numbers are not shown. How many patients were analyzed in the placebo group?",[a2-l2-w2],tol=0)
    # shapes
    im=Image.new("RGB",(760,560),"white"); d=ImageDraw.Draw(im); cells=R.sample([(x,y) for x in range(9) for y in range(6)],34); col={"blue":"#2b6cb0","red":"#c53030","green":"#2f855a"}; n=0
    for x,y in cells:
        s=R.choice(["circle","triangle","square"]); c=R.choice(list(col)); X0,Y0=x*82+16+R.randint(0,14),y*90+14+R.randint(0,16); n+=(s=="triangle" and c=="blue")
        d.ellipse((X0,Y0,X0+50,Y0+50),fill=col[c]) if s=="circle" else d.rectangle((X0,Y0,X0+48,Y0+48),fill=col[c]) if s=="square" else d.polygon([(X0+25,Y0),(X0,Y0+50),(X0+50,Y0+50)],fill=col[c])
    im.save(I/f"shapes{i+1}.png"); add("shapes",i,"How many blue triangles are in this image?",[n],tol=0)
    # arrows
    fig,ax=plt.subplots(figsize=(6.6,5)); P=[(x+R.uniform(-.18,.18),y+R.uniform(-.15,.15)) for x in range(4) for y in range(3)]; R.shuffle(P); L="ABCDEFGHJKLM"; o=list(L); R.shuffle(o); ch=o[:R.randint(5,6)]; oth=o[len(ch):]; E=list(zip(ch,ch[1:]))+[(oth[0],oth[1]),(oth[1],oth[2]),(oth[3],ch[R.randint(1,3)])]; p=dict(zip(L,P))
    for u,w in E: ax.annotate("",xy=p[w],xytext=p[u],arrowprops=dict(arrowstyle="-|>",lw=1.6,color="#444",shrinkA=17,shrinkB=17,connectionstyle="arc3,rad=.12"))
    for q,(x,y) in p.items(): ax.text(x,y,q,ha="center",va="center",fontsize=14,bbox=dict(boxstyle="circle",fc="#fff3c4",ec="#444"))
    ax.set_xlim(-.5,3.5); ax.set_ylim(-.5,2.5); ax.axis("off"); save("arrows",i); add("arrows",i,f"Start at {ch[0]} and follow the arrows until no arrow leaves the circle. At which letter do you stop?",ch[-1])
    # scanned form
    sy=["Headache","Nausea","Rash","Fatigue","Dizziness","Cough","Fever","Back pain"]; tk=sorted(R.sample(range(8),R.randint(3,4))); im=Image.new("L",(760,560),244); d=ImageDraw.Draw(im); d.text((40,24),"Symptoms in the last 7 days (mark all that apply)",font=F(HV,24),fill=30)
    for j,x in enumerate(sy):
        a,b=60+(j%2)*340,100+(j//2)*95; d.rectangle((a,b,a+34,b+34),outline=30,width=3); d.text((a+52,b+4),x,font=F(HV,26),fill=30)
        if j in tk: d.line((a+5,b+15,a+15,b+29),fill=60,width=5); d.line((a+15,b+29,a+40,b-6),fill=60,width=5)
        elif R.random()<.3: d.line((a+60,b+40,a+130,b+42),fill=120,width=2)
    im=im.rotate(R.uniform(-5,5),fillcolor=225,expand=True,resample=Image.BICUBIC); ar=np.array(im).astype(float)+N.normal(0,14,(im.height,im.width)); Image.fromarray(ar.clip(0,255).astype("uint8")).save(I/f"form{i+1}.png"); add("form",i,"Which symptoms are marked on this form? Give them separated by commas.",[sy[j] for j in tk])
    # handwriting
    dose,hr,days=R.choice([5,10,15,20,25]),R.choice([6,8,12]),R.randint(5,14); dg="Velmorab"; im=Image.new("RGB",(760,360),"#fbfaf5"); d=ImageDraw.Draw(im); f=F(hand[i%len(hand)],42); [d.text((40,40+j*72),t,font=f,fill="#1d2f6f") for j,t in enumerate([f"{dg} {dose} mg tablets",f"1 tablet every {hr} hours",f"for {days} days, with food"])]; im=im.rotate(R.uniform(-3,3),fillcolor="#fbfaf5",resample=Image.BICUBIC); im.save(I/f"note{i+1}.png"); add("note",i,"Read this note. How many tablets does the patient take in total?",[24//hr*days],tol=0)
Y=[dict(x,id=f"{x['id']}#{r}") for r in(1,2) for x in X]; json.dump(Y,open(D/"vision.json","w"),indent=1); print(len(X),"images"); [print(x["id"],x["a"]) for x in X]
T=[Image.open(I/x["img"]).convert("RGB").resize((420,300)) for x in X]; S=Image.new("RGB",(420*5,300*6),"white"); [S.paste(t,((j%5)*420,(j//5)*300)) for j,t in enumerate(T)]; S.save("/private/tmp/claude-501/s/026759980812/scratchpad/sheet.png")
