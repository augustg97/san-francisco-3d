# walls of every building row as the page draws them: {row:[[x0,y0,x1,y1,z0,z1,nb]...]}
import json,gzip,base64,numpy as np
def walls():
    j=json.load(open('/home/user/sf/site/real/shape.json')); r=np.frombuffer(gzip.decompress(base64.b64decode(j['z'])),np.uint8); n=j['n']; a=(r[:n].astype(np.uint16)|(r[n:2*n].astype(np.uint16)<<8)).astype(np.int16).astype(int); i=0; S={}
    while i<n:
        b=a[i]; k=a[i+1]; i+=2; W=[]
        for _ in range(k): W.append([v/10 for v in a[i:i+6]]+[int(a[i+6])]); i+=7
        S[int(b)]=W; k=a[i]; i+=1
        for _ in range(k):
            m=a[i+1]; i+=2
            for _ in range(m): i+=1+2*a[i]
        k=a[i]; i+=1
        for _ in range(k): i+=1; i+=1+3*a[i]; i+=1+3*a[i]; i+=1+2*a[i]
    return S
if __name__=='__main__':
    import sys; sys.path.insert(0,'/home/user/sf/tools'); import fr_skin as K,math; S=walls(); print(len(S)); [print(w) for w in S[1145]]
    out=[]
    for f in K.fronts():
        a=np.array(f['a']); e=np.array(f['e']); L=math.dist(a,e); t=(e-a)/L; n=np.array([t[1],-t[0]]); top=f['z0']+f['top']; cov=0; zz=[]; oo=[]
        if f.get('cut'): continue
        for w in S.get(f['b'],[]):
            if w[4]<-200: continue
            p,q=np.array(w[:2])-a,np.array(w[2:4])-a; op,oq=p@n,q@n; up,uq=sorted((p@t,q@t)); l=max(0,min(uq,L)-max(up,0))
            if l<=.5 or abs(op-oq)>.35*abs(uq-up) or min(op,oq)<-4.5 or max(op,oq)>1 or w[5]<top+.8 or w[4]>top+1.2: continue
            cov+=l; zz.append((w[5]-top,l)); oo.append((op+oq)/2)
        if cov>.6*L: out.append((f['k'],round(L,1),round(cov/L,2),round(sum(z*l for z,l in zz)/sum(l for _,l in zz),1),round(float(np.mean(oo)),1),round(f['top'],1)))
    print(len(out)); print(sorted(out,key=lambda x:-x[1])[:25]); h=np.array([[o[3],o[4]] for o in out]); print(np.histogram(h[:,1],[-4.5,-3.5,-2.5,-1.5,-.5,1]),np.percentile(h[:,0],[10,50,90]))
