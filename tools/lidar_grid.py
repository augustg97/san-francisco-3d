# laser points -> 0.25 m grids in local metres: raw/g/{top,last,int,veg,gnd}_<strip>.npy  (row 0 = north)
import json,os,sys,math,numpy as np,laspy,time
os.chdir('/home/user/sf/raw'); os.makedirs('g',exist_ok=True)
M=np.array(json.load(open('fit.json'))); X0,Y0,X1,Y1=-1400,-1050,1700,1180; R=.25; W=int((X1-X0)/R); H=int((Y1-Y0)/R); NS=8; HS=H//NS
E=json.load(open('ept_h.json')); B0,B1,S=-13638427,4536043,21110
def loc(X,Y):
    lon=np.degrees(X/6378137)+122.407; lat=np.degrees(2*np.arctan(np.exp(Y/6378137))-math.pi/2)-37.789
    return lon*M[0,0]+lat*M[1,0]+M[2,0], lon*M[0,1]+lat*M[1,1]+M[2,1]
def boxof(k):
    d,x,y,z=map(int,k.split('-')); s=S/2**d; a=B0+x*s; b=B1+y*s; c=[loc(np.array(p),np.array(q)) for p in(a,a+s) for q in(b,b+s)]; return min(float(p[0]) for p in c),min(float(p[1]) for p in c),max(float(p[0]) for p in c),max(float(p[1]) for p in c)
if __name__=='__main__':
    s=int(sys.argv[1]); t=time.time(); r0=s*HS; r1=r0+HS+(H-HS*NS if s==NS-1 else 0); yT=Y1-r0*R; yB=Y1-r1*R; h=r1-r0
    P=[]
    for k in E:
        if int(k.split('-')[0])>9 or not E[k] or not os.path.exists(f'ept/{k}.laz'): continue
        b=boxof(k)
        if b[1]>yT or b[3]<yB or b[0]>X1 or b[2]<X0: continue
        try: L=laspy.read(f'ept/{k}.laz')
        except Exception as e: print('bad',k,e); continue
        x,y=loc(np.asarray(L.x),np.asarray(L.y)); c=((x-X0)/R).astype(np.int32); r=((yT-y)/R).astype(np.int32); cl=np.asarray(L.classification); m=(y<yT)&(y>yB)&(x>X0)&(x<X1)&(cl!=7)&(cl!=18)
        if not m.any(): continue
        n=np.asarray(L.number_of_returns)[m]; q=np.asarray(L.return_number)[m]
        P.append((r[m]*W+c[m],np.asarray(L.z)[m].astype(np.float32),np.asarray(L.intensity)[m].astype(np.float32),(q>=n),(n>1)&(q<n),cl[m]))
    I,Z,A,la,ve,C=[np.concatenate(v) for v in zip(*P)]; del P; print(s,len(I)/1e6,'M',round(time.time()-t),'s classes',dict(zip(*np.unique(C,return_counts=True))) if s==3 else '',flush=True)
    N=h*W; f=lambda: np.full(N,np.nan,np.float32)
    top=np.full(N,-999,np.float32); np.maximum.at(top,I,Z); last=np.full(N,-999,np.float32); np.maximum.at(last,I[la],Z[la])
    m=Z>last[I]-.35; m&=la; cnt=np.bincount(I[m],minlength=N); it=(np.bincount(I[m],A[m],N)/np.maximum(1,cnt)).astype(np.float32)
    vg=np.minimum(255,np.bincount(I[ve],minlength=N)).astype(np.uint8); g=C==2; gnd=np.full(N,999,np.float32); np.minimum.at(gnd,I[g],Z[g])
    for k,v in dict(top=top,last=last,int=it,veg=vg,gnd=gnd).items(): np.save(f'g/{k}_{s}.npy',v.reshape(h,W))
    print(s,'ok',round(time.time()-t),flush=True)
