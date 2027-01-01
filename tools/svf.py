import sys; sys.path.insert(0,'/home/user/sf/tools')
from geo import *
from PIL import Image,ImageDraw
S=4.; w,h=int((X1-X0)/S),int((Y1-Y0)/S); z_=np.load('/tmp/half.npz'); q_=np.where(z_['B'],z_['D5'],-9)[:h*8,:w*8]; H=np.sort(q_.reshape(h,8,w,8).swapaxes(1,2).reshape(h,w,64),-1)[...,40]; H=np.where(H<-5,0,H).astype(np.float32)
gx,gy=np.meshgrid(X0+(np.arange(w)+.5)*S,Y1-(np.arange(h)+.5)*S)
from scipy import ndimage as nd
T=nd.map_coordinates(Z,[(gy-Y0)/GS,(gx-X0)/GS],order=1,mode='nearest'); B=np.maximum(np.asarray(H),T)
LV=[1.5,7.,16.,30.,55.,95.,150.]; out=[]
P=np.pad(B,80,mode='edge')
for lv in LV:
    e=T+lv; vis=np.zeros_like(T)
    for a in np.arange(16)*np.pi/8:
        mx=np.zeros_like(T)
        for s in (1,2,3,4,5,6,8,10,13,17,22,28,36,46,60,78):
            dx,dy=int(round(np.cos(a)*s)),int(round(np.sin(a)*s)); q=P[80+dy:80+dy+h,80+dx:80+dx+w]; mx=np.maximum(mx,(q-e)/(s*S))
        vis+=1/(1+mx*mx)      # cos^2 of the horizon angle
    v=(vis/16)**1.3; ins=np.asarray(H)>e+1
    # inside a building: borrow the nearest open air value so walls read right
    idx=nd.distance_transform_edt(ins,return_distances=False,return_indices=True); out.append(v[tuple(idx)])
A=np.clip(np.vstack(out)*255,0,255).astype(np.uint8); Image.fromarray(A).save('/home/user/sf/site/real/svf.png',optimize=True); print(A.shape,A.mean())
