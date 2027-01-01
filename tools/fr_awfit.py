# an awning measured short is stretched to where its cloth really ends in the photo surface
import cv2,numpy as np,sys; sys.path.insert(0,'/home/user/sf/tools'); from fr_skin import margin
def fit(sk,I,f):
    n=0; IM={}
    for x in f['x']:
        if x[0]!='aw' or x[4]-x[3]<.4: continue
        l='a' if x[3]<4.6 else 'b'
        if l not in I: continue
        if l not in IM: IM[l]=cv2.imread(f'{sk}_{l}.webp')
        im=IM[l]
        if im is None: continue
        z0,z1=I[l][:2]; p=im.shape[0]/(z1-z0); y0,y1=max(0,int((z1-x[4]+.12)*p)),min(im.shape[0],int((z1-x[3]-.1)*p))
        if y1-y0<4: continue
        C=im[y0:y1].astype(np.float32); C=np.median(C,0); C=cv2.blur(C[None],(5,1))[0]; W=len(C); m=margin(f,x,3.2); a,b=x[1],x[2]
        for s,u,mm in((-1,a,m[0]),(1,b,m[1])):
            i=int(u*p); k=0; q=C[max(0,min(i,i-s*int(.9*p))):max(i,i-s*int(.9*p))+1]
            if len(q)<4: continue
            r=np.median(q,0); k=0; bad=0; last=0
            while k<mm*p and 0<=i+s*k<W:
                if np.abs(C[i+s*k]-r).max()<26: last=k; bad=0
                else:
                    bad+=1
                    if bad>.12*p: break
                k+=1
            if last/p>.12 and (last<mm*p-.2*p or mm<1.): u2=u+s*last/p; n+=1; x[1 if s<0 else 2]=round(float(u2),3)
    return n
if __name__=='__main__':
    import fr_skin as K,json,os; n=t=0; ex=[]
    for f in K.fronts():
        q=K.OUT+f['k']
        if any(x[0]=='aw' for x in f['x']) and os.path.exists(q+'.json') and os.path.exists(q+'.done'):
            o=[x[1:3] for x in f['x'] if x[0]=='aw']; c=fit(q,json.load(open(q+'.json')),f); t+=len(o); n+=c
            if c and len(ex)<12: ex.append((f['k'],o,[x[1:3] for x in f['x'] if x[0]=='aw']))
    print(t,n); [print(e) for e in ex]
