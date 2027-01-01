# check sheet: the picture of a front beside the drawing of its description. fr_view.py out.jpg <front> ...
import sys,json,cv2,numpy as np,os; R='/home/user/sf/raw/'; G=json.load(open(R+'groups.json')); S=26
rgb=lambda h:tuple(int(h[i:i+2],16) for i in(5,3,1))
def draw(i):
    f=json.load(open(R+f'spec/{i}.json')); L=G[i]['l']; H=f['top']+1.5; w,h=int((L+2)*S),int((H+.8)*S); v=np.full((h,w,3),(235,215,190),'uint8'); X=lambda u:int((u+1)*S); Y=lambda z:int((H-z)*S); r=lambda a,b,c,d,col,t=-1:cv2.rectangle(v,(X(a),Y(d)),(X(b),Y(c)),col if isinstance(col,tuple) else rgb(col),t)
    r(0,L,0,f['top'],f['m'][1]); 
    if f.get('gz'): r(0,L,0,f['gz'],f['gm'][1])
    tr=f['w'].get('t',f['t'])
    def win(a,b,c,d,n=1,ar=0):
        if f['w'].get('st')==3: r(a-.12,b+.12,c-.1,d+.12,tr)
        r(a,b,c,d,f['sc']); 
        for k in range(n): q=(b-a)/n; r(a+k*q+.07,a+(k+1)*q-.07,c+.07,d-.07,(90,70,55)); 
        if f['w']['k']=='dh': r(a,b,(c+d)/2-.03,(c+d)/2+.03,f['sc'])
        if ar: cv2.putText(v,'A',(X((a+b)/2)-4,Y(d)+10),0,.35,(0,255,255),1)
    for a,b,c,d,n,ar in f['W']: win(a/100,b/100,c/100,d/100,n,ar)
    for a,b,k,o in f['co']:
        r(a,b,o['z0'],o['z1'],tuple(int(min(255,c*1.12)) for c in rgb(f['m'][1]))); r(a,b,o['z0'],o['z1'],(255,120,0),1); ch=o['ch']
        for s,t in o['F']: win(a+ch+.2,b-ch-.2,s,t,o['n']); 
        if ch>.2:
            for s,t in o['F']: r(a+.1,a+ch-.08,s,t,(90,70,55)); r(b-ch+.08,b-.1,s,t,(90,70,55))
    for k,a,b,c,d,o in f['g']:
        r(a,b,c,d,{'s':(80,60,30),'n':(30,30,90),'d':(60,60,150),'r':o.get('c','#999999')}[k]); r(a,b,c,d,{'s':(255,255,0),'n':(0,0,255),'d':(0,0,255),'r':(200,180,255)}[k],1)
        for q in('d','d2'):
            if q in o: r(o[q][0],o[q][1],c,c+2.2,(0,0,255),1)
        cv2.putText(v,k+str(o.get('w',''))+('A' if o.get('ar') else ''),(X(a)+2,Y(c)-3),0,.3,(255,255,255),1)
    for x in f['x']:
        if x[0]=='aw': r(*x[1:5],x[6]); cv2.putText(v,x[7],(X(x[1])+2,Y((x[3]+x[4])/2)),0,.33,rgb(x[8]['c']),1)
        elif x[0]=='sign': r(*x[1:5],x[6]); [cv2.putText(v,q[0],(X(x[1])+2,Y(x[4]-(x[4]-x[3])*q[2])+4),0,.33,rgb(q[4]),1) for q in x[7]]
        elif x[0]=='blade': r(x[1]-.1,x[1]+.1,x[2],x[3],x[5]); cv2.putText(v,''.join(q[0] for q in x[6]),(X(x[1]),Y(x[3])),0,.33,(0,0,255),1)
        elif x[0]=='fe': [r(x[1],x[2],z,z+1,x[4],1) for z in x[3]]
        elif x[0]=='crown': r(0,L,x[3]-{'cl':1.27,'sm':.64,'mis':1.1,'pag':1.1,'cap':.22}[x[4]]*x[5],x[3],f['t'] if x[4]!='mis' else '#8a4a33')
    cv2.putText(v,f'{i} b{f["b"]} m{f["m"][0]} d{f["d"]} h{f["h"]}',(2,11),0,.36,(0,0,0),1); return v
def photo(i,k=0):
    M=json.load(open(R+f'rc_meta/{i}.json')); g=G[i]; L=g['l']; top=g['top']; f=json.load(open(R+f'spec/{i}.json')); H=f['top']+1.5; w,h=int((L+2)*S),int((H+.8)*S); v=np.zeros((h,w,3),'uint8')
    for m in M:
        if m[1]!=k: continue
        im=cv2.imread(R+f'rc2/{i}_{m[0]}_{m[1]}.jpg'); im=cv2.resize(im,None,fx=S*.02,fy=S*.02,interpolation=3); x=int((m[2]+1)*S); y=int((H-(m[3]-f['z0']))*S); 
        x0=max(0,x); y0=max(0,y); a=im[y0-y:,x0-x:][:h-y0,:w-x0]
        if a.size: v[y0:y0+a.shape[0],x0:x0+a.shape[1]]=a
    return v
if __name__=='__main__':
    T=[]
    for i in map(int,sys.argv[2:]):
        try: a,b=photo(i),draw(i); T.append(np.hstack([a,np.zeros((a.shape[0],4,3),'uint8'),b,np.zeros((a.shape[0],12,3),'uint8')]))
        except Exception as e: print(i,repr(e)[:80])
    W=1950; rows=[];row=[];x=0
    for t in T:
        if t.shape[1]>W: t=cv2.resize(t,None,fx=W/t.shape[1],fy=W/t.shape[1])
        if x+t.shape[1]>W and row: rows.append(row);row=[];x=0
        row.append(t);x+=t.shape[1]
    rows.append(row); I=[]
    for r in rows:
        h=max(t.shape[0] for t in r); o=np.zeros((h+6,W,3),'uint8'); x=0
        for t in r: o[h-t.shape[0]:h,x:x+t.shape[1]]=t; x+=t.shape[1]
        I.append(o)
    cv2.imwrite(sys.argv[1],np.vstack(I),[1,90])
