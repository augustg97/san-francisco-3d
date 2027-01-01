# benches, extra bins, hydrants, mailboxes and utility cabinets that many street photos agree on -> site/data/street.json (hyd, bench, cab, mail, more can). Safe to run again.
import json,numpy as np; src=open('/home/user/sf/tools/st_props.py').read().split('\nP=np.load')[0]; exec(src); OUT='/home/user/sf/site/data/street.json'; D=json.load(open(OUT)); F=json.load(open(R+'feat.json')); r2=lambda v:round(float(v),2)
old={k:np.array([v[:2] for v in D.get(k,[]) if isinstance(v,list) and len(v)<5+99*(k!='can') and not isinstance(v[0],list)],float).reshape(-1,2) for k in('meter','pay','can','can2','rack','shelter','lamps','post','stop','sig')}; D['can']=[v for v in D['can'] if len(v)<5]; EV=cKDTree(np.vstack([v for v in old.values() if len(v)])); CN=cKDTree(np.vstack([old['can'],old['can2']])); placed=[]; n={}
W={'fire-hydrant':('hyd',.55),'mailbox':('mail',.75),'junction-box':('cab',.75),'bench':('bench',1.),'trash-can':('can',.75)}; [D.__setitem__(k,[]) for k in('hyd','mail','cab','bench')]
for kind in W:
    k,back=W[kind]; P=np.array([v[1:3] for v in F if v[0]==kind],float)
    if not len(P): continue
    # many sightings of one thing make one thing
    TQ=cKDTree(P); done=np.zeros(len(P),bool); rad={'cab':5,'hyd':38,'bench':5,'can':8,'mail':22}[k]
    for i in np.argsort([-len(TQ.query_ball_point(p,12. if kind=='fire-hydrant' else 3.)) for p in P]):
        if done[i]: continue
        J_=TQ.query_ball_point(P[i],rad); done[J_]=1; p=np.median(P[TQ.query_ball_point(P[i],3.)],0)
        if not ok(*p): continue
        q_,t,e,nn=kerb(p,back)
        if e>6 or k=='can' and (len(J_)<4 or CN.query(p)[0]<14) or len(TQ.query_ball_point(p,12. if k in('hyd','mail') else 5.))<{'hyd':2,'mail':2,'cab':2,'bench':2,'can':3}[k]: continue
        for s in(0,1.2,-1.2,2.2,-2.2):   # a free spot along the kerb
            c=q_+t*s
            if EV.query(c)[0]>.75 and all(np.hypot(*(c-z))>1.1 for z in placed): break
        else: continue
        placed.append(c); a=float(np.arctan2(t[1],t[0])); D[k].append([r2(c[0]),r2(c[1]),round(a,2)]+([0,1] if k=='can' else []))
D['vend']=[]   # sidewalk vendors with a permit from the city: a table near the curb. No names are kept.
for q in json.load(open(R+'city/34ws-kyf6.json')):
    if 'point' not in q: continue
    p=np.array(loc(*q['point']['coordinates']))
    if not ok(*p): continue
    q_,t,e,nn=kerb(p,1.25)
    if e>14: continue
    for s in(0,2.5,-2.5,5,-5,7.5,-7.5):
        c=q_+t*s
        if EV.query(c)[0]>1.6 and all(np.hypot(*(c-z))>1.9 for z in placed): placed.append(c); D['vend'].append([r2(c[0]),r2(c[1]),round(float(np.arctan2(t[1],t[0])),2)]); break
json.dump(D,open(OUT,'w'),separators=(',',':')); print({k:len(v) for k,v in D.items()})
