# how much each front's photo is to be lightened or darkened, and its white evened out (as in fr_atlas.py), for the paint fields -> raw/ga.json
import sys,json,math,numpy as np; sys.path.insert(0,'/home/user/sf/tools')
import fr_paint as FP, fr_atlas as FA; from concurrent.futures import ProcessPoolExecutor; import os
R='/home/user/sf/raw/'
if __name__=='__main__':
    F=[f for f in FP.fronts() if os.path.exists(R+f"paint/{f['k']}.json")]
    with ProcessPoolExecutor(4) as T: LK={k:(m,np.array(c),w) for k,m,c,w in T.map(FA.look,sorted({f['k'] for f in F}),chunksize=40)}
    GA={}; bb={}
    for f in F:
        if LK[f['k']][0]>0: bb.setdefault(f['b'],[]).append(f)
    for L_ in bb.values():
        for f in L_:
            m,c,_w=LK[f['k']]; S_=[(LK[g['k']][0],math.dist(g['a'],g['e'])) for g in L_ if np.abs(LK[g['k']][1]-c).max()<.045 and .3<LK[g['k']][0]/m<3.3]
            if len(S_)>1: t=math.exp(sum(w*math.log(v) for v,w in S_)/sum(w for v,w in S_)); t=t**.6*max(v for v,_ in S_)**.4; GA[f['k']]=float(np.clip((t/m)**.85,.75,1.7))
    dk=lambda k:(lambda m:min(1.5,(.12/m)**.45) if 0<m<.12 else 1)(LK[k][0]*GA.get(k,1)); GA={k:[GA.get(k,1)*dk(k)*v for v in LK[k][2]] for k in LK}
    for k,(m,c,_) in LK.items():
        r=float(np.clip((c[2]-c[0]-.05)/.07,0,1)*np.clip((m-.17)/.08,0,1)*np.clip((.42-m)/.07,0,1))
        if r>0: GA[k]=[v*(1-.38*r) for v in GA[k]]
    json.dump({k:[round(float(x),3) for x in v]+[round(float(LK[k][0]),3)] for k,v in GA.items()},open(R+'ga.json','w')); print(len(GA))
