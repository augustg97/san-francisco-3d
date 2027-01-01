# two readers, one list of marks: the second reader (f) knows storefronts and lobbies, the first (e) fire escapes and small windows -> raw/fdet
import json,os; R='/home/user/sf/raw/'; w,b,d,s,a,t,f_,g,c,m=range(10); GR={w:0,b:1,d:2,s:2,g:2,a:3,t:3,f_:4,c:5,m:5}; LOW={0:.3,1:.45,2:.5,3:.42,4:.36,5:.45}; n=0
def ov(p,q):
    x=min(p[4],q[4])-max(p[3],q[3]); y=min(p[6],q[6])-max(p[5],q[5])
    if x<=0 or y<=0: return 0,0
    i=x*y; A=(p[4]-p[3])*(p[6]-p[5]); B=(q[4]-q[3])*(q[6]-q[5]); return i/(A+B-i),i/min(A,B)
for fn in os.listdir(R+'fdet_f'):
    F=json.load(open(R+'fdet_f/'+fn)); E=json.load(open(R+'fdet_e/'+fn)) if os.path.exists(R+'fdet_e/'+fn) else []; out=[list(p) for p in F]
    for q in E:
        k=GR[q[1]]; hit=[p for p in out if p[0]==q[0] and GR[p[1]]==k and (lambda o:o[0]>.35 or o[1]>.6)(ov(p,q))]
        if hit:
            p=max(hit,key=lambda p:ov(p,q)[0])
            if p[1]==q[1] and ov(p,q)[0]>.5:
                if q[2]>p[2] and k in(0,1,4): p[2:]=q[2:]
                else: p[2]=max(p[2],q[2])
        elif q[2]>=LOW[k]: out.append(list(q))
    j=json.dumps(out,separators=(',',':')); p=R+'fdet/'+fn
    if not os.path.exists(p) or open(p).read()!=j: open(p,'w').write(j); n+=1
print(n,'changed')
