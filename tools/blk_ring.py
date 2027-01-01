# the paint picture of the pilot block (site/blk/p.png): its outer ring still held raw readings of an aerial, blurred white and
# yellow smudges on the road. Takes them out and carries the clean lane lines on to the edge. Run once after marks_hyde.py.
import cv2,numpy as np
P='/home/user/sf/site/blk/p.png'; im=cv2.imread(P); S=im.shape[0]; k=S/1500; a=int(126*k); b=int(1382*k); o=im.copy()
keep=(slice(int(1395*k),S),slice(int(880*k),int(972*k)))   # the crossing at the south edge reads well
o[:a]=0; o[int(1249*k):]=0; o[:,:a]=0; o[:,b:]=0; o[keep]=im[keep]
def runs(v):   # middles of the painted runs across a line of pixels
    q=np.flatnonzero(v.max(1)>90); return [] if not len(q) else [(g[0],g[-1]) for g in np.split(q,np.flatnonzero(np.diff(q)>1)+1)]
def carry(get,side,edge,step,lo,hi):   # get(i): pixels across the street at position i; side: the street runs left to right
    A=[r for r in runs(get(edge)) if lo<r[0]<hi]; B=[r for r in runs(get(edge+step*120)) if lo-60<r[0]<hi+60]
    sl=float(np.median([(sum(min(B,key=lambda q:abs(sum(q)/2-sum(r)/2)))/2-sum(r)/2)/120 for r in A]))   # the lines of a street run side by side
    for r in A:
        m=sum(r)/2; s=sl; n=int(S*.09)+8; c=get(edge)[int(m)]
        if (c>0).sum()==0: c=get(edge)[r[0]]
        t=cv2.LINE_AA; f=lambda i:(edge-step*i,m-s*i); A_,B_=f(0),f(n); q=lambda z:tuple(int(round(v*16)) for v in (z if side else z[::-1]))
        lay=np.zeros_like(o); cv2.line(lay,q(A_),q(B_),[255 if v>90 else 0 for v in c],2,t,4); np.maximum(o,lay,out=o); print(r,round(s,3))
carry(lambda i:im[:,i],1,a+3,1,int(790*k),int(880*k))
carry(lambda i:im[:,i],1,b-4,-1,int(590*k),int(680*k))
carry(lambda i:im[i],0,a+3,1,int(660*k),int(740*k))
cv2.imwrite(P,o,[cv2.IMWRITE_PNG_COMPRESSION,9])
cv2.imwrite('/tmp/s/g.png',cv2.resize(o,(1500,1500),interpolation=cv2.INTER_AREA))
