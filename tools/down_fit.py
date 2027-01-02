# makes room for the models of tools/down_pack.py: the park's pavilions leave (recorded under the hotel across the street), and the walls of 150 Stockton end where the glass corner store begins.
# Writes real/shape.json and data/fronts.json; can run again. Follow it with fr_split.py and cityfile.py.
import json,gzip,base64,numpy as np,math
P='/home/user/sf/site/'; OFF=[500,550,551,638,639]
j=json.load(open(P+'real/shape.json')); n=j['n']; r=np.frombuffer(gzip.decompress(base64.b64decode(j['z'])),'u1'); a=(r[:n].astype('u2')|(r[n:2*n].astype('u2')<<8)).astype('<i2').tolist(); out=[]; i=0
def skip(i):
    k=a[i]; i+=1+k*7; w1=i; k=a[i]; i+=1
    for _ in range(k):
        m=a[i+1]; i+=2
        for _ in range(m): i+=1+2*a[i]
    k=a[i]; i+=1
    for _ in range(k): i+=1; i+=1+a[i]*3; i+=1+a[i]*3; i+=1+a[i]*2
    return w1,i
while i<n:
    row=a[i]; w1,e=skip(i+1)
    if row==5545:
        W=[a[i+2+k*7:i+9+k*7] for k in range(a[i+1])]; K=[]
        for w in W:
            if w[:4]==[996,-2142,470,-2228]: w=[996,-2142,901,-2158]+w[4:]          # Geary Street: the page's wall up to the red granite
            elif w[:4]==[474,-2251,536,-2641]: w=[530,-2604,536,-2641]+w[4:]        # Stockton Street: the last metres
            elif w[:4]==[470,-2228,474,-2250]: continue
            K.append(w)
        out+=[row,len(K)]+[v for w in K for v in w]+a[w1:e]
    elif row not in OFF: out+=a[i:e]
    i=e
for q in OFF: j['gone'][str(q)]=-1
z=np.array(out,'<i2').view('u1').reshape(-1,2).T.tobytes(); j['n']=len(out); j['z']=base64.b64encode(gzip.compress(z,9,mtime=0)).decode(); json.dump(j,open(P+'real/shape.json','w')); print('shape',n,len(out))
F=json.load(open(P+'data/fronts.json')); CUT={'7536':(0,32.7),'7537':(38.,99)}
def rng(k,v):
    if k=='W': return v[0]/100,v[1]/100
    if k=='x': return (v[2],v[3]) if v[0] in('sg','run') else (v[1],v[1]) if not isinstance(v[2],(int,float)) or v[0] in('blade','lamp') else (v[1],v[2])
    return (v[0],v[1]) if isinstance(v[0],(int,float)) else (v[1],v[2])
for zk,t in list(F.items()):
    L=json.loads(gzip.decompress(base64.b64decode(t))); m=len(L); hit=0; L=[f for f in L if f['b'] not in OFF]
    for f in L:
        if f['k'] in CUT and not f.get('dn'):
            u0,u1=CUT[f['k']]; A,E=f['a'],f['e']; l=math.hypot(E[0]-A[0],E[1]-A[1]); u1=min(u1,l); q=lambda u:[round(A[0]+(E[0]-A[0])*u/l,2),round(A[1]+(E[1]-A[1])*u/l,2)]; f['a'],f['e']=q(u0),q(u1); f['dn']=1; hit=1
            for k in('W','g','x','co'):
                if k not in f: continue
                R=[]
                for v in f[k]:
                    try: s,t_=rng(k,v)
                    except Exception as x: print('kept out',k,v[:4]); continue
                    if k=='x' and v[0] in('run','crown') and min(t_,u1)-max(s,u0)>.5:
                        v=list(v); c=2 if v[0]=='run' else 1; s=v[c]=max(s,u0) if v[0]!='run' else max(v[c],u0); t_=v[c+1]=min(v[c+1],u1)
                        if u0: v[c]=round(v[c]-u0,3); v[c+1]=round(v[c+1]-u0,3)
                        R.append(v); continue
                    if s<u0-.05 or t_>u1+.05: 
                        if k in('g','x') and t_>u0+1 and s<u1-1: print('crosses the cut',f['k'],k,str(v)[:90])
                        continue
                    if u0:
                        d=u0*100 if k=='W' else u0; o=0 if k=='W' or isinstance(v[0],(int,float)) else 2 if v[0]=='sg' else 1; v=list(v); v[o]=round(v[o]-d,3)
                        if s!=t_ or k!='x': v[o+1]=round(v[o+1]-d,3)
                    R.append(v)
                f[k]=R
            if 'tr' in f: f['tr']=[0,round(u1-u0,2),0,0]   # how far the wall runs, and whether it turns the corner
            print(f['k'],'now',round(u1-u0,1),'m, windows',len(f['W']),'parts',len(f['g']),len(f['x']))
    if hit or len(L)<m: F[zk]=base64.b64encode(gzip.compress(json.dumps(L,separators=(',',':'),ensure_ascii=False).encode(),9,mtime=0)).decode(); print(zk,m,len(L))
json.dump(F,open(P+'data/fronts.json','w'),separators=(',',':'))
