# close-up surfaces cut from the open street photos: sidewalk slabs, asphalt, cable car track, covers -> site/blk/*.jpg
import sys; sys.path.insert(0,'/home/user/sf/tools'); from pv import *
import pickle
O='/home/user/sf/site/blk/'; L={p.id:p for p in all_()}
W=pickle.load(open('/tmp/s/q_w_mil.pkl','rb')); MR=pickle.load(open('/tmp/s/q_r_mil.pkl','rb')); TR=pickle.load(open('/tmp/s/q_r_mar.pkl','rb'))
json.dump({'w':[q[:3] for q in W],'r':[q[:3] for q in MR],'t':[q[:3] for q in TR]},open(R+'surf_src.json','w'))
def quad(im,q,n=256,s=None):
    k=im.shape[0]/330; q=np.float32(q)*k; c=q.mean(0); q=c+(q-c)*.965; return cv2.warpPerspective(im,cv2.getPerspectiveTransform(q.astype(np.float32),np.float32([[0,0],[n,0],[n,n],[0,n]])),(n,n),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
Q=[('w',1,[(2,9),(154,7),(156,163),(0,165)]),('w',1,[(156,7),(320,8),(322,162),(158,162)]),('w',1,[(0,168),(157,166),(160,322),(2,322)]),('w',1,[(160,165),(323,164),(327,320),(162,320)]),('w',6,[(65,3),(226,3),(226,147),(64,147)]),('w',6,[(65,152),(224,150),(222,308),(63,310)]),('w',7,[(131,12),(325,10),(327,150),(135,153)]),('w',7,[(137,158),(327,152),(327,312),(140,314)]),('w',4,[(135,30),(286,30),(286,194),(133,196)]),('w',4,[(133,200),(287,198),(285,328),(133,328)]),('w',11,[(138,122),(305,118),(316,288),(150,291)]),('w',13,[(70,182),(230,182),(222,326),(66,326)]),('w',13,[(80,22),(245,22),(232,178),(70,180)]),('w',15,[(8,142),(160,142),(168,298),(10,300)]),('w',15,[(168,142),(326,142),(328,298),(172,298)]),('w',17,[(126,114),(279,114),(279,284),(126,286)]),('w',19,[(8,28),(148,22),(148,190),(6,188)]),('w',19,[(150,22),(313,32),(313,198),(150,192)]),('w',20,[(12,124),(190,121),(196,290),(18,294)]),('w',23,[(22,12),(180,12),(192,180),(22,170)]),('r',13,[(0,63),(142,66),(142,205),(0,202)]),('w',8,[(24,0),(150,0),(165,148),(24,145)]),('w',8,[(24,150),(167,151),(172,325),(24,325)]),('w',3,[(22,60),(145,62),(155,206),(22,204)]),('w',18,[(88,4),(258,4),(262,140),(88,136)])]
at=[]
for s,i,q in Q:
    im=(W if s=='w' else MR)[i][3]; t=quad(im,q).astype(np.float32); m=t.reshape(-1,3).mean(0); g=m.mean(); lo=cv2.GaussianBlur(t,(0,0),60,borderType=cv2.BORDER_REFLECT); t=t/(lo*.6+m*.4); tint=(m/g); tint=tint/np.array([.93,1.,1.06])*(np.array([.97,1.,1.03])); t=t*(1+.55*(tint-1))*118; at.append(np.clip(t,0,255))
A=np.vstack([np.hstack(at[i:i+5]) for i in range(0,25,5)]).astype(np.uint8); cv2.imwrite(O+'slab.jpg',A,[cv2.IMWRITE_JPEG_QUALITY,86])
def tile(im,n=512,b=.22):   # flatten and make it repeat
    im=im.astype(np.float32); k=im.shape[0]; lo=cv2.GaussianBlur(im,(0,0),k*.09,borderType=cv2.BORDER_REFLECT); im=im/lo*118; B=int(k*b); m=k-B; t=im[:m,:m].copy(); w=np.linspace(0,1,B)[:,None,None]; w=w*w*(3-2*w)
    c=im.copy(); c[:B]=im[:B]*w+im[m:]*(1-w); c=c[:m]; d=c.copy(); w2=w.transpose(1,0,2); d[:,:B]=c[:,:B]*w2+c[:,m:]*(1-w2); return cv2.resize(d[:,:m],(n,n),interpolation=cv2.INTER_AREA)
g=lambda im:im.astype(np.float32)
asp=tile(MR[14][3][60:450,30:420]); a2=tile(TR[8][3][0:310,130:440]); a3=tile(MR[10][3][150:450,100:400]); con=tile(MR[3][3][130:450,0:320])
print([x.shape for x in(asp,a2,a3,con)])
cv2.imwrite(O+'asph.png',np.dstack([con.mean(-1),a3.mean(-1),asp.mean(-1)]).clip(0,255).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,9])
# the track: a longer strip around patch 17, straightened
i,x,y,_=TR[17]; p=L[i]; print('track',i,x,y,p.c,p.tag)
c,s=.9877,.1564
for r in(0,):
    u,v=np.meshgrid(np.arange(-3,3,.005),-np.arange(-1.6,1.6,.005)); X=x+u*c-v*s; Y=y+u*s+v*c; P=np.dstack([X,Y,ground(X,Y)]).astype(np.float32); im,_=p.sample(P); cv2.imwrite('/tmp/s/trk.jpg',im)
cv2.imwrite('/tmp/s/slab.jpg',cv2.resize(A,(900,900),interpolation=cv2.INTER_AREA))
# track strip: 1.7 m across, repeating along
T=im[146:486,360:900].astype(np.float32); conc=T[180:240].reshape(-1,3).mean(0); T=T/conc*np.array([112,120,124.]); row=cv2.GaussianBlur(T.mean(-1),(0,0),40); T*= (row.mean(1,keepdims=True)/row)[...,None]
k=T.shape[1]; b=110; m=k-b; t=T.copy(); w=np.linspace(0,1,b)[None,:,None]; w=w*w*(3-2*w); t[:,:b]=T[:,:b]*w+T[:,m:]*(1-w); t=cv2.resize(t[:,:m],(1024,512),interpolation=cv2.INTER_LANCZOS4); sh=cv2.GaussianBlur(t,(0,0),1.6); t=np.clip(t+(t-sh)*.8,0,255); g_=t.mean(-1,keepdims=True)+1; ch=(t/g_).mean(1,keepdims=True); t=np.clip(g_*(1+(ch-1)*.55),0,255); cv2.imwrite(O+'track.jpg',t.astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,88]); print('track length',m*.005,'centre row',(316-146)/340)
# covers: manholes, vault lids, ramp pads
def cut(pid,x,y,h,px=.003,rot=0):
    p=next(q for i,q in L.items() if i.endswith(pid) and np.hypot(q.c[0]-x,q.c[1]-y)<12); a=np.arange(-h,h,px); u,v=np.meshgrid(a,-a); c,s=np.cos(rot),np.sin(rot); X=x+u*c-v*s; Y=y+u*s+v*c; i,_=p.sample(np.dstack([X,Y,ground(X,Y)]).astype(np.float32)); return i
N=256; D=np.zeros((N*2,N*4,4),np.uint8)
def put(k,im,al): im=cv2.resize(im,(N,N),interpolation=cv2.INTER_AREA if im.shape[0]>N else cv2.INTER_CUBIC).astype(np.float32); r,c=divmod(k,4); D[r*N:r*N+N,c*N:c*N+N]=np.dstack([np.clip(im,0,255),al]).astype(np.uint8)
yy,xx=np.mgrid[0:N,0:N]; disc=np.clip((N/2-10-np.hypot(xx-N/2+.5,yy-N/2+.5)),0,1)*255; lvl=lambda i,g:i*(g/i.reshape(-1,3).mean(0))
a=cut('36040',-907,168.3,.75); put(0,lvl(a[int((490-300-68)/300*500):int((490-300+68)/300*500),int((713-600-70)/300*500):int((713-600+70)/300*500)].astype(np.float32),np.array([62,66,70.])),disc)
a=cut('63658',-898.44,163.76,.75); 
cv2.imwrite('/tmp/s/mhb.png',a)
g=lambda S,i,q:quad(S[i][3],q).astype(np.float32); sq=np.full((N,N),255.); 
put(1,g(W,12,[(167,10),(318,6),(328,288),(174,292)])*np.array([1.02,1,.98]),sq); put(2,g(W,16,[(58,3),(107,3),(107,82),(60,82)]),sq); put(3,g(MR,22,[(135,70),(210,70),(210,183),(135,183)]),sq); put(4,g(W,22,[(136,137),(290,140),(292,205),(140,205)]),sq); put(5,g(W,16,[(160,-20),(255,-20),(262,136),(166,136)]),sq)
cv2.imwrite(O+'decal.png',D); cv2.imwrite('/tmp/s/dec.png',np.vstack([D[...,:3],cv2.resize(t,(1024,512)).astype(np.uint8)]))
