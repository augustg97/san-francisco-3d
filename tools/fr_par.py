# raw/par.json: how far the wall stands above each front, from the laser scan. Run before fr_read.py; it reads the fronts as they are before the raise.
import sys,json,math,numpy as np; sys.path.insert(0,'/home/user/sf/tools'); from cityfile import packed
D=np.asarray(np.load('/home/user/sf/raw/g/dsm.npy',mmap_mode='r')); X0,Y1,C=-1400,1180,.25
o=[]; F=packed()
for f in F:
    a,e=np.array(f['a']),np.array(f['e']); L=math.dist(a,e)
    if L<1.5: continue
    t=(e-a)/L; n=np.array([t[1],-t[0]]); u=np.arange(.5,max(.6,L-.4),.25); z=f['z0']+f['top']
    M=[]
    for q in(.1,.3,.5,.7,.9): 
        p=a+u[:,None]*t-n*q; c=((p[:,0]-X0)/C).astype(int); r=((Y1-p[:,1])/C).astype(int); k=(c>=0)&(r>=0)&(r<D.shape[0])&(c<D.shape[1]); M.append(np.where(k,D[np.clip(r,0,D.shape[0]-1),np.clip(c,0,D.shape[1]-1)],np.nan)-z)
    m=np.nanmax(np.array(M),0); o.append((f['k'],float(np.nanpercentile(m,30)),float(np.nanpercentile(m,50)),float(np.nanpercentile(m,70)),bool(f.get('cut')),f['top']))
A=np.array([x[1:4] for x in o]); c=np.array([x[4] for x in o]); print(len(o)); 
for w in(c,~c): print(w.sum(),[np.round(np.nanpercentile(A[w,i],[5,25,50,75,90,95]),2).tolist() for i in range(3)])
print([x for x in o if x[0] in('4689','5104','1792','9603')]); q=A[~c]; print('steady .3-2.5:',((q[:,0]>.3)&(q[:,2]<2.6)&(q[:,2]-q[:,0]<.5)).sum())
json.dump({x[0]:x[1:4] for x in o},open('/home/user/sf/raw/par.json','w'))
