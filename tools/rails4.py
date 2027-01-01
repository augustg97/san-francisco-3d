# track centre lines from the strips of rails3.py: rough hand seeds, then the best path through the known profile (cable slot darkest, rails .53 m each side); the two tracks of a street are solved together
import numpy as np,json
from scipy.ndimage import gaussian_filter1d as gf
SD=dict(powell=dict(PN=[(0,145),(40,145),(100,160),(200,170),(430,160),(490,160)],PS=[(0,258),(40,258),(80,262),(105,290),(180,292),(275,290)]),
 jackson=dict(JA=[(28,243),(60,240),(300,225),(500,212),(700,205),(1040,218),(1200,207),(1390,205),(1490,195)],JB=[(1268,250),(1300,247),(1400,248),(1490,246)]),
 washington=dict(W=[(35,240),(100,240),(310,238),(345,228),(400,220),(425,232),(470,290),(500,325),(530,325),(620,277),(690,255),(890,212),(1100,205),(1200,207),(1480,197)]),
 mason=dict(MN=[(262,160),(300,160),(450,170),(560,175),(690,160),(850,130),(1000,147),(1150,155),(1290,162)],MS=[(25,262),(100,265),(300,275),(450,280),(560,290),(690,275),(850,247),(1000,262),(1150,268),(1290,285)]),
 hyde=dict(HN=[(0,162),(60,160),(180,155),(290,180),(372,205)],HS=[(0,275),(60,275),(180,272),(290,295),(340,302),(500,285),(595,287),(800,280),(940,265),(1010,280),(1110,285),(1200,285),(1320,280),(1470,268),(1600,250),(1690,270),(1800,290),(1890,313)],HM=[(618,170),(800,165),(970,150),(1010,160),(1200,185),(1320,175),(1470,160),(1690,160),(1800,185),(1890,203)]))
PAIR=dict(PN='PS',MN='MS',HN='HS',HM='HS'); out={}
U=np.arange(-1.3,1.31,.08); a=np.abs(U); tp=np.interp(a,[0,.08,.18,.3,.42,.53,.64,.75,1.3],[-4,-2.5,.6,1,0,-.8,0,.2,.2]); tp-=tp.mean(); tp/=np.linalg.norm(tp); DS=np.arange(-.32,.33,.08)
for nm,D in SD.items():
    z=np.load(f'/tmp/rl_{nm}.npz'); q,n,T=z['q'],z['n'],z['T']; g=gf(np.clip(z['h'],-.3,.3),6,axis=0)[::3]; q=q[::3]; n=n[::3]; sd=lambda k:np.interp(np.arange(len(q)),*np.array(D[k],float).T)/3*.08-6.5
    rs=lambda c,i:np.interp(c+U,T,g[i])@tp
    for k,S in D.items():
        if k=='HS' or k in out: continue
        a0,b0=S[0][0],min(len(q),S[-1][0]); c=sd(k); I=np.arange(a0,b0); j=PAIR.get(k); R=np.array([[rs(c[i]+d,i) for d in DS] for i in I]); best=None
        for G in(np.arange(2.72,3.29,.08) if j else [0]):
            Q=R
            if j: s=D[j]; Q=R+np.array([[rs(c[i]+d+G,i) for d in DS] if s[0][0]<=i<=s[-1][0] else [0]*len(DS) for i in I])
            C=np.zeros_like(Q); B=np.zeros(Q.shape,int); C[0]=Q[0]; dd=np.abs(DS[:,None]-DS[None]); pen=dd*1.5+(dd>.1)*9
            for i in range(1,len(Q)): t=C[i-1][None]-pen; B[i]=t.argmax(1); C[i]=Q[i]+t.max(1)
            if best is None or C[-1].max()>best[0]: best=(C[-1].max(),G,B,C)
        _,G,B,C=best; o=np.zeros(len(I),int); o[-1]=C[-1].argmax()
        for i in range(len(I)-1,0,-1): o[i-1]=B[i][o[i]]
        lat=c[I]+gf(DS[o],4)
        def put(name,lt,I):
            P=q[I]+n[I]*lt[:,None]; P=np.c_[gf(P[:,0],7,mode='nearest'),gf(P[:,1],7,mode='nearest')]; P=P[4:-4]; l=np.r_[0,np.hypot(*np.diff(P,axis=0).T).cumsum()]; k2=np.arange(0,l[-1],1.5); out[name]=np.c_[np.interp(k2,l,P[:,0]),np.interp(k2,l,P[:,1])].round(3).tolist(); print(name,len(P),'gauge',round(float(G),2),out[name][0],out[name][-1])
        put(k,lat,I)
        if j: s=D[j]; m=(I>=s[0][0])&(I<=s[-1][0]); put({'HN':'HSs','HM':'HSn'}.get(k,j),(lat+G)[m],I[m])
        # the short single stretches of the paired tracks
        if k in('MN',): 
            I2=np.arange(D[j][0][0],a0+1); c2=sd(j); w=np.linspace(0,1,len(I2)); e=lat[0]+G-c2[I2[-1]]; R2=np.array([[rs(c2[i]+e+d,i) for d in DS] for i in I2]); put('MSs',c2[I2]+e,I2)
        if k=='HM': I2=np.arange(372,619); c2=sd('HS'); e1=0; put('HSm',c2[I2]+lat[0]+G-c2[618],I2)
json.dump(out,open('/home/user/sf/raw/rails_new.json','w'))
