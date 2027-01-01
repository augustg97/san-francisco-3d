# everything that stands along the streets, outside the pilot box -> site/data/street.json. Posts sit where the 2023 laser scan shows one; what they carry comes from city records.
import sys,json,re,collections; sys.path.insert(0,'/home/user/sf/tools'); import numpy as np,base64,gzip
from scipy.spatial import cKDTree; from shapely.geometry import Point,shape; from lotwarp import warp
R='/home/user/sf/raw/'; J=lambda f:json.load(open(R+'curb/'+f+'.json')); FM=np.array(json.load(open(R+'fit.json')))
BX=(-1400,-1050,1700,1180); PB=(-1016,68,-824,260); PI=np.pi
def loc(lon,lat): return tuple(np.array([lon+122.407,lat-37.789,1])@FM)
G=json.load(open('/home/user/sf/site/real/ground.json')); b=gzip.decompress(base64.b64decode(G['z'])); nr,nw,nk=np.frombuffer(b[:12],np.uint32); q=np.frombuffer(b[12:],np.uint16); k=q[(nr+nw)*2:(nr+nw+nk)*2].reshape(-1,2)/20.+[-1400,-1050]; A=k[0::2]; B=k[1::2]; d=B-A; L=np.maximum(1e-6,np.hypot(*d.T)); T=d/L[:,None]; N=np.c_[T[:,1],-T[:,0]]
n=np.maximum(1,np.ceil(L/1.).astype(int)); ki=np.repeat(np.arange(len(L)),n); kf=np.concatenate([(np.arange(m)+.5)/m for m in n]); KP=A[ki]+d[ki]*kf[:,None]; KT=cKDTree(KP)
def kerb(p,back=.45,near=8):   # nearest kerb: point set back behind it, kerb direction, distance, side normal
    _,I=KT.query(p,k=near); I=np.unique(ki[I]); u=np.clip(((p-A[I])*T[I]).sum(1),0,L[I]); c=A[I]+T[I]*u[:,None]; e=np.hypot(*(np.asarray(p)-c).T); i=int(e.argmin()); return c[i]+N[I[i]]*back,T[I[i]],float(e[i]),N[I[i]]
def ok(x,y): return BX[0]<x<BX[2] and BX[1]<y<BX[3] and not(PB[0]<x<PB[2] and PB[1]<y<PB[3])
def recs(f,key='shape'):
    for r in J(f):
        g=r.get(key)
        if not g or not g.get('coordinates'): continue
        c=g['coordinates']
        while isinstance(c[0],list): c=c[0]
        x,y=loc(*c)
        if BX[0]<x<BX[2] and BX[1]<y<BX[3]:
            try: w=warp(Point(x,y)); x,y=w.x,w.y
            except Exception: pass
            yield x,y,r
P=np.load(R+'st_poles.npy'); M=json.load(open('/home/user/sf/site/data/meta.json')); TR=np.array(M['trees'],float).reshape(-1,7)[:,:2]/10 if not isinstance(M['trees'][0],list) else np.array([t[:2] for t in M['trees']],float)/10
PT=cKDTree(P[:,:2]); td=cKDTree(TR).query(P[:,:2])[0]; h,fill,ar,cr=P[:,2],P[:,6],P[:,7],P[:,8]; treey=(td<1.1)|((cr>230)&(ar>60)&(h<9.5)); post=~treey&(fill>.55)
out=dict(lamps=[],sig=[],stop=[],post=[],meter=[],pay=[],can=[],can2=[],rack=[],shelter=[],flag=[],wire=[])
S=[]; ND=collections.defaultdict(list)
for i,(nm,w,rw,p,a,b_,ow,ped) in enumerate(M['streets']):
    p=np.array(p,float).reshape(-1,2)/10
    if ped or w<4.5 or re.search('Tunnel|Ramp|Skyway|Highway|I-80|Freeway',nm): continue
    un=lambda u,v:(v-u)/(np.hypot(*(v-u))+1e-9); S.append((nm,w,p,a,b_,ow)); ND[a].append((nm,w,p[0],un(p[0],p[1]),0,ow,len(S)-1)); ND[b_].append((nm,w,p[-1],un(p[-1],p[-2]),1,ow,len(S)-1))
used=np.zeros(len(P),bool); r2=lambda v,k=2:round(float(v),k)
# ---- signals: one post at each corner, heads on the far side of every approach ----
sup=np.array([(x,y) for x,y,r in recs('m48z-6ji4') if r.get('sign_support')=='SIGNAL POLE' and r.get('active')=='1']); ST=cKDTree(sup); nsnap=0
for r in J('ybh5-27n2'):
    if r.get('type')!='SIGNAL' or not r.get('cnn'): continue
    a=ND.get(int(r['cnn']))
    if not a or len(a)<2: continue
    c=np.mean([e[2] for e in a],0)
    if not ok(*c): continue
    ax0=a[0][3]; th=float(np.arctan2(ax0[1],ax0[0])); dirs=[]
    for z in sorted([(float(np.arctan2(e[3][1],e[3][0])),e) for e in a],key=lambda z:-z[1][1]):   # two halves of one street count once
        q_=[k for k,y in enumerate(dirs) if abs((y[0]-z[0]+PI)%(2*PI)-PI)<.45]
        if q_:
            k=q_[0]; y=dirs[k]; f_=(lambda e:e[5]==0 or (e[5]>0)==(e[4]==1)); f2=(lambda e:e[5]==0 or (e[5]>0)!=(e[4]==1))
            if (f_(z[1]) or f_(y[1][:])) and (f2(z[1]) or f2(y[1])): dirs[k]=(y[0],(*y[1][:5],0,y[1][6]))
        else: dirs.append(z)
    dirs.sort(key=lambda z:z[0]); cor=[]
    for i in range(len(dirs)):    # a corner between each pair of neighbouring arms
        t0,e0=dirs[i]; t1,e1=dirs[(i+1)%len(dirs)]; g=(t1-t0)%(2*PI)
        if g>2.5 or g<.45: continue
        J_=KT.query_ball_point(c,36)
        if not J_: continue
        w_=KP[J_]-c; an=(np.arctan2(w_[:,1],w_[:,0])-t0)%(2*PI); in_=(an>.12)&(an<g-.12)
        if not in_.any(): continue
        r_=np.hypot(*w_.T); r_[~in_]=1e9; m_=int(r_.argmin()); 
        if r_[m_]<3: continue
        p=KP[J_][m_]; p=p+N[ki[J_[m_]]]*.8
        I=[k for k in PT.query_ball_point(p,5.2) if post[k] and not used[k] and 3.1<h[k]<12.5 and kerb(P[k,:2])[2]<2.2]; best=None
        if I:
            sc=[np.hypot(*(P[k,:2]-p))*.5+ar[k]*.02-fill[k]*1.5+(0 if 3.5<h[k]<6.5 else .4)+min(1.5,ST.query(P[k,:2])[0])*.6 for k in I]; best=I[int(np.argmin(sc))]
        if best is not None: x,y=P[best,:2]; used[best]=True; tall=h[best]>7; nsnap+=1
        else: q_,_,e,_=kerb(p,.6); x,y=(q_ if e<4 else p); tall=False
        cor.append((x,y,i,tall,float(h[best]) if best is not None else 4.3))
    if not cor: continue
    arr=[(t,e) for t,e in dirs if (e[5]==0 or (e[5]>0)==(e[4]==1)) and e[1]>=4.5]; rows=[]
    for x,y,i,tall,hh in cor:
        v=np.array([x,y])-c; f=[]
        for t,e in arr:   # traffic comes in along -e[3]; the far corners are those with v·e[3]<0
            if v@e[3]<-1.5: f.append(round(t,2))
        near=[(t,e) for t,e in arr if v@e[3]>1.5 and (e[3][0]*v[1]-e[3][1]*v[0])>0]  # near right side as drivers see it
        for t,e in near:
            if len(f)<2: f.append(round(t,2))
        pd=[]
        for t,e in dirs:  # walkers cross arm e when the other axis runs; the ped head faces across that arm
            s=np.sign(e[3][0]*v[1]-e[3][1]*v[0]); 
            if v@e[3]>0: pd.append(round(float(np.arctan2(-s*e[3][0],s*e[3][1])),2))
        rows.append([r2(x),r2(y),int(tall),f[:3],pd[:2],round(hh,1)])
    out['sig'].append(dict(n=int(r['cnn']),x=r2(c[0]),y=r2(c[1]),a=round(th,3),w=round(max(e[1] for e in a)/2,1),p=rows))
sigc=np.array([(s['x'],s['y']) for s in out['sig']])
# ---- lamps ----
def style(nm,x,y):
    if nm.startswith('Market Street'): return 1
    if nm.startswith('Grant Avenue') and 136<y<900: return 2
    if -260<x<1150 and -260<y<560 and not re.search('Mission|Howard|Folsom|Harrison',nm): return 3
    return 0
SP=[];SI=[]
for i,s in enumerate(S):
    p=s[2]
    for u,v in zip(p[:-1],p[1:]):
        for f in np.arange(0,1,max(.02,min(1,2/(np.hypot(*(v-u))+1e-6)))): SP.append(u+(v-u)*f); SI.append((i,(v-u)/(np.hypot(*(v-u))+1e-9)))
SKT=cKDTree(np.array(SP)); near=lambda p:SI[SKT.query(p)[1]]
lam=[k for k in np.where(~treey&(fill>.6)&(h>6.6)&(h<12.3))[0] if ok(*P[k,:2])]; lam.sort(key=lambda k:-(fill[k]*3-ar[k]*.012-cr[k]*.002)); kept=[]; KT2=[]
for k in lam:
    p=P[k,:2]; q_,t,e,nn=kerb(p)
    if e>1.8 or any(abs(p[0]-z[0])<9 and np.hypot(*(p-z))<9 for z in KT2): continue
    KT2.append(p); i,sd=near(p); s=S[i]; st=style(s[0],*p); a=-nn; a=float(np.arctan2(a[1],a[0])); u=P[k,3:5]; al=P[k,5]
    if st==0 and np.hypot(*u)>.75 and u@(-nn)>.3: a=float(np.arctan2(u[1],u[0]))
    if st: a=float(np.arctan2(t[1],t[0]))
    out['lamps'].append([r2(p[0]),r2(p[1]),r2(min(h[k],10.4),1),round(a,2),st])
# where trees hide them from the scan, the posts of Market Street and Grant Avenue go on at their usual step
for nm_,st_,gap in(('Market Street',1,29),('Grant Avenue',2,24)):
    for j in np.where(L>0)[0]:
        for f in np.arange(0,L[j],3):
            p=A[j]+T[j]*f+N[j]*.7
            if not ok(*p): continue
            dd,iq=SKT.query(p); s=S[SI[iq][0]]
            if not s[0].startswith(nm_) or dd>13 or style(s[0],*p)!=st_ or abs(SI[iq][1]@T[j])<.93: continue
            if min([abs((z[0]-p[0])*T[j][0]+(z[1]-p[1])*T[j][1]) for z in out['lamps'] if abs((z[0]-p[0])*N[j][0]+(z[1]-p[1])*N[j][1])<4 and abs(z[0]-p[0])<40 and abs(z[1]-p[1])<40] or [99])<gap or min([np.hypot(*(p-e[2])) for q in(s[3],s[4]) for e in ND[q]] or [99])<15: continue
            out['lamps'].append([r2(p[0]),r2(p[1]),8.6,round(float(np.arctan2(T[j][1],T[j][0])),2),st_])
# ---- stop signs ----
for x,y,r in recs('4542-gpa3'):
    a=ND.get(int(float(r['cnn'])))
    if not a or not ok(x,y): continue
    if len(sigc) and np.hypot(*(sigc-np.mean([e[2] for e in a],0)).T).min()<9: continue
    hd={'NB':PI/2,'SB':-PI/2,'EB':0,'WB':PI,'NEB':PI/4,'NWB':3*PI/4,'SEB':-PI/4,'SWB':-3*PI/4}.get((r.get('st_facing') or '').strip()); best=None
    for e in a:   # the arm this traffic comes in on
        if hd is None: break
        c=-(e[3]@np.array([np.cos(hd+.157),np.sin(hd+.157)]))
        if best is None or c>best[0]: best=(c,e)
    if not best or best[0]<.6: continue
    e=best[1]; bk=max([z[1]/2 for z in a if abs(z[3][0]*e[3][1]-z[3][1]*e[3][0])>.45] or [4])+1.6; rt=np.array([-e[3][1],e[3][0]]); p=e[2]+e[3]*bk+rt*(e[1]/2+.6); I=[k for k in PT.query_ball_point(p,3.4) if ~treey[k] and 1.9<h[k]<4.2 and kerb(P[k,:2])[2]<1.8 and not used[k]]
    if I: k=min(I,key=lambda k:np.hypot(*(P[k,:2]-p))); p=P[k,:2]; used[k]=True
    else: p,_,dd,_=kerb(p,.55)
    out['stop'].append([r2(p[0]),r2(p[1]),round(float(np.arctan2(e[3][1],e[3][0])),2)])
# ---- sign posts ----
def kind(L):
    L=L.upper()
    for a,b in(('STOP','' if 'BUS' in L or 'CABLE' in L else 'x'),('DO NOT ENTER','dne'),('ONE WAY','ow'),('NO LEFT','noleft'),('NO RIGHT','noright'),('SPEED LIMIT','sp'),('CABLE CAR','stop2'),('MUNI','muni'),('H/C','hc'),('TANS','tow'),('TA ','tow'),('TANP','tow'),('STCL','clean'),('NPRK','nopark'),('HR PRK','hr'),('PLO','load')):
        if a in L: return b if b!='x' else None
    return None
GP=collections.defaultdict(list)
for x,y,r in recs('m48z-6ji4'):
    if r.get('active')!='1' or r.get('status_code') not in('IS','In Service') or not ok(x,y): continue
    k=kind(r.get('legend') or ''); s=r.get('sign_support') or ''
    if not k or 'BIKE RACK' in s or 'OVERHEAD' in s: continue
    GP[(round(x/1.2),round(y/1.2))].append((x,y,k,s,r.get('legend')))
allow=out['lamps']; LT=cKDTree(np.array([l[:2] for l in allow])); SGN=np.array([p[:2] for s in out['sig'] for p in s['p']]); SGT=cKDTree(SGN); have=[]
for g in GP.values():
    x,y=np.mean([(z[0],z[1]) for z in g],0); s=collections.Counter(z[3] for z in g).most_common(1)[0][0]; ks=list(dict.fromkeys(z[2] for z in g))[:3]; p=np.array([x,y]); own=1
    if s in('LIGHT POLE','MUNI POLE','UTILITY POLE') or 'LANDOR' in s:
        dd,i=LT.query(p); 
        if dd<6: p=np.array(allow[i][:2]); own=0
    elif s=='SIGNAL POLE':
        dd,i=SGT.query(p)
        if dd<7: p=SGN[i]; own=0
    if own:
        I=[k for k in PT.query_ball_point(p,3) if not treey[k] and 2<h[k]<4 and not used[k] and kerb(P[k,:2])[2]<1.7]
        if I: k=min(I,key=lambda k:np.hypot(*(P[k,:2]-p))); p=P[k,:2]; used[k]=True
        else:
            q_,_,e,_=kerb(p,.5)
            if e>6: continue
            p=q_
    _,t,e,nn=kerb(p)
    if any(abs(p[0]-z[0])<.7 and abs(p[1]-z[1])<.7 for z in have[-400:]): continue
    have.append(p); i,sd=near(p); out['post'].append([r2(p[0]),r2(p[1]),round(float(np.arctan2(t[1],t[0])),2),own,'|'.join(ks)])
# ---- meters, pay stations, cans, racks, stops ----
def put(name,x,y,back,lim=5,gap=.6,extra=()):
    if not ok(x,y): return
    q_,t,e,nn=kerb(np.array([x,y]),back)
    if e>lim or any(abs(q_[0]-z[0])<gap and abs(q_[1]-z[1])<gap for z in out[name][-60:]): return
    out[name].append([r2(q_[0]),r2(q_[1]),round(float(np.arctan2(t[1],t[0])),2),*extra])
for x,y,r in recs('8vzz-qzz9'):
    if r['on_offstreet_type']!='ON' or r['active_meter_flag'] not in('M','P','T'): continue
    put('meter' if r['meter_type']=='SS' else 'pay',x,y,.45 if r['meter_type']=='SS' else .6,gap=.6 if r['meter_type']=='SS' else 12)
for x,y,r in recs('5buk-jp7b','point'): put('can2' if 'CEMENT' in r['cantype'] else 'can',x,y,.8,8)
for x,y,r in recs('hn4j-6fx5'):
    if r['placement']=='SIDEWALK':
        q_,t,e,_=kerb(np.array([x,y]))
        for j in range(min(4,int(float(r['racks'] or 1)))): put('rack',x+t[0]*j*.95,y+t[1]*j*.95,.75,7,.5)
for x,y,r in recs('i28k-bkz6'):
    if r.get('shelter')=='1': put('shelter',x,y,1.5,7,3)
    else: put('flag',x,y,.55,7,2)
out['tree']=[]; json.dump(out,open('/home/user/sf/site/data/street.json','w'),separators=(',',':'))
print({k:len(v) for k,v in out.items()},'signal corners on a scanned post',nsnap,'of',sum(len(s['p']) for s in out['sig'])); print(collections.Counter(l[4] for l in out['lamps']),collections.Counter(k for p in out['post'] for k in p[4].split('|')))
