# corner curves + merge into site/data/rails.json;  rails5.py view -> overlays on the aerial
import sys; sys.path.insert(0,'/home/user/sf/tools')
from st_tile import *
F='/home/user/sf/site/data/rails.json'; r0='/home/user/sf/raw/rails_osm.json'
if not os.path.exists(r0): open(r0,'w').write(open(F).read())
N={k:np.array(v) for k,v in json.load(open(R+'rails_new.json')).items()}
def cat(*k):
    P=np.vstack([N[q] for q in k]); P=P[np.argsort(P[:,1])]; Q=[P[0]]
    for p in P[1:]:
        if p[1]>Q[-1][1]+1.2: Q.append(p)
    return np.array(Q)
N['HS']=cat('HSs','HSm','HSn'); N['MS']=cat('MSs','MS')
def ln(P,end,m=12):  # point and direction of travel off the given end
    Q=P[-m:] if end else P[:m][::-1]; c=Q.mean(0); d=np.linalg.svd(Q-c)[2][0]; d=d*np.sign(d@(Q[-1]-Q[0])); return c+d*((Q[-1]-c)@d),d
def bend(a,ea,b,eb,Rr):  # trims a and b to the tangent points and returns the arc between them
    A,B=N[a],N[b]; p,d=ln(A,ea); q,e=ln(B,eb); t=np.linalg.solve(np.c_[d,-e],q-p); X=p+d*t[0]; th=np.arccos(np.clip(-(d@e),-1,1)); th=np.pi-np.arccos(np.clip(d@-e,-1,1)) if False else np.arccos(np.clip(d@e,-1,1)); L=Rr/np.tan(th/2) if False else Rr*np.tan((np.pi-th)/2)
    T1,T2=X-d*L,X-e*L; o=T1+np.array([-d[1],d[0]])*Rr*np.sign(np.cross(np.r_[d,0],np.r_[X-e*L-T1,0])[2]); a0=np.arctan2(*(T1-o)[::-1]); a1=np.arctan2(*(T2-o)[::-1]); s=(a1-a0+np.pi)%(2*np.pi)-np.pi; k=max(6,int(abs(s)*Rr/1.2)); u=a0+s*np.linspace(0,1,k); arc=np.c_[o[0]+np.cos(u)*Rr,o[1]+np.sin(u)*Rr]
    def lay(P,end,T,dd): Q=P if end else P[::-1]; Q=Q[(Q-T)@dd<-.8]; return np.vstack([Q,[T]]) if True else Q
    return lay(A,ea,T1,d),arc,lay(B,eb,T2,e)[::-1]
if __name__=='__main__':
    RR=dict(zip(('PJ','JJ','JH','JM','MW','HW','WP'),map(float,(os.environ.get('RR') or '17.5,17.5,16,19,18,20,15.5').split(',')))); C={}
    N['PN']=N['PN'][N['PN'][:,1]>444]; N['PS']=N['PS'][N['PS'][:,1]>449]; N['HN']=N['HN'][N['HN'][:,1]>290]; HS=N['HS']; N['HSa']=HS[(HS[:,1]>290)&(HS[:,1]<461)]; N['HSb']=HS[HS[:,1]>=461]
    C['PJ']=bend('PN',1,'JA',1,RR['PJ']); C['JJ']=bend('PN',1,'JB',1,RR['JJ']); C['JH']=bend('JA',0,'HM',0,RR['JH']); C['JM']=bend('JB',0,'MN',0,RR['JM']); C['MW']=(bend('MS',0,'W',1,RR['MW'])); 
    # Mason south track meets Washington mid-block of W: cut W there
    W=N['W']; k=np.argmin(np.hypot(*(W-N['MS'][0]).T)); N['We']=W[k:]; C['MW']=bend('MS',0,'We',0,RR['MW']); C['HW']=bend('HSb',0,'W',0,RR['HW']); C['WP']=bend('W',1,'PS',1,RR['WP'])
    T=[]
    ja=C['PJ'][2]; ja=np.vstack([ja[:1],ja[1:][(ja[1:]-C['JH'][0][-1])@(ja[-1]-ja[-9])<0],C['JH'][0][-1:]]); T+=[C['PJ'][0],C['PJ'][1],ja,C['JH'][1],C['JH'][2],C['JJ'][1],C['JJ'][2] if 0 else None]
    jb=C['JJ'][2]; e=C['JM'][0][-1]; jb=np.vstack([jb[(jb-e)@(jb[-1]-jb[-9])<0],[e]]); T+=[jb,C['JM'][1],C['JM'][2],C['MW'][0],C['MW'][1],C['HW'][0],C['HW'][1]]
    w=C['WP'][0]; s=C['HW'][2][0]; w=np.vstack([[s],w[(w-s)@(w[9]-w[0])>0]]); T+=[w,C['WP'][1],C['WP'][2],np.vstack([[(-931.3,283.7)],N['HN']]),np.vstack([[(-934.25,283.7)],N['HSa']])]
    T=[t for t in T if t is not None and len(t)>1]; out=[q for q in json.load(open(r0)) if not(q['k']==1 and min(q['p'][1],q['p'][-1])/20>283 and max(q['p'][0],q['p'][-2])/20<-930)]
    out=[q for q in out if not(q['k']==1 and len(q['p'])//2==33)]+[dict(k=1,p=np.round(t*20).astype(int).ravel().tolist()) for t in T]; json.dump(out,open(F,'w'),separators=(',',':')); print(len(out),'pieces')
    os_=json.load(open(r0)); pl=lambda x,y:next(np.array(q['p']).reshape(-1,2)/20 for q in os_ if abs(q['p'][0]/20-x)<1 and abs(q['p'][1]/20-y)<1); up,dn=pl(-62,-529.9),pl(-219.8,448); L=dict(ho=[up,C['PJ'][0],C['PJ'][1],ja[::-1],C['JH'][1],C['JH'][2]],hi=[C['HW'][0],C['HW'][1],w,C['WP'][1],C['WP'][2],dn],mo=[up,C['JJ'][0],C['JJ'][1],jb[::-1],C['JM'][1],C['JM'][2]],mi=[C['MW'][0],C['MW'][1],C['MW'][2],C['WP'][0][(C['WP'][0]-C['MW'][2][-1])@(C['WP'][0][9]-C['WP'][0][0])>0],C['WP'][1],C['WP'][2],dn])
    lines=[]
    for k,a in L.items():
        P=[np.asarray(a[0][0],float)]
        for q in a:
            q=np.asarray(q,float); q=q if np.hypot(*(q[0]-P[-1]))<=np.hypot(*(q[-1]-P[-1])) or len(P)<2 else q[::-1]
            for p in q:
                if .7<np.hypot(*(p-P[-1])): P.append(p)
        P=np.array(P); st=np.hypot(*np.diff(P,axis=0).T); d=np.arctan2(*np.diff(P,axis=0).T[::-1]); tw=np.abs((np.diff(d)+np.pi)%(2*np.pi)-np.pi); print(k,len(P),round(st.sum()),'m, longest gap',round(st.max(),1),'sharpest turn',round(float(np.degrees(tw.max()))),P[np.argmax(tw)+1].round()); lines.append(dict(k=k,p=P.round(2).ravel().tolist()))
    json.dump(lines,open('/home/user/sf/raw/cable_lines.json','w'))
    V=[]
    for cx,cy in((-262,676),(-974,565),(-398,664),(-384,561),(-955,463),(-242,580)):
        im=year(os.environ.get('YR','2025'),cx-14,cy+14,350); im=cv2.convertScaleAbs(cv2.resize(im,None,fx=1.4,fy=1.4,interpolation=cv2.INTER_CUBIC),alpha=1.5,beta=-40)
        for q in out:
            p=np.array(q['p']).reshape(-1,2)/20; cv2.polylines(im,[np.round((p-[cx-14,cy+14])*[1.4/PX*16,-1.4/PX*16]).astype(np.int32)],False,(0,0,255),1,cv2.LINE_AA,4)
        V.append(im)
    cv2.imwrite('/tmp/s/r5.png',np.vstack([np.hstack(V[:3]),np.hstack(V[3:])]))
