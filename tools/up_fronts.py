# the upper walls of old and mid-height tall buildings as real window rows, from what was read off the photos (site/real-looks.js) -> fronts.json: the foot stays as it is, the wall above gets its storeys
# runs after fr_split.py on fronts.json as written by the front programs; raw/fronts_feet.json keeps the feet, so a second run starts from them
import json,gzip,base64,re,os,collections,numpy as np
S='/home/user/sf/site/'; FF='/home/user/sf/raw/fronts_feet.json'; ld=lambda: json.loads(gzip.decompress(base64.b64decode(json.load(open(S+'data/fronts.json'))['z'])))
LK={int(a):json.loads(b.replace("'",'"')) for a,b in re.findall(r'^  (\d+): (\[.*?\]),?$',open(S+'real-looks.js').read(),re.M)}
B=json.load(open(S+'data/buildings.json')); F=ld(); feet=json.load(open(FF)) if os.path.exists(FF) else {}
F=[feet.get(f['k'],f) if f.get('up') else f for f in F]; MAT={0:0,1:1,2:2,3:2,4:2}; n=0; tot=0; cnt=collections.Counter(); out=[]
mul=lambda h,k: '#'+''.join('%02x'%max(0,min(255,round(int(h[i:i+2],16)*k))) for i in(1,3,5))
def lab(h):
    v=[((int(h[i:i+2],16)/255)+.055)/1.055 for i in(1,3,5)]; v=[t**2.4 for t in v]; X=[.4124*v[0]+.3576*v[1]+.1805*v[2],.2126*v[0]+.7152*v[1]+.0722*v[2],.0193*v[0]+.1192*v[1]+.9505*v[2]]; c=[t**(1/3) for t in(X[0]/.95,X[1],X[2]/1.089)]; return 116*c[1]-16,500*(c[0]-c[1]),200*(c[1]-c[2])
def grow(f):
    global n,tot
    i=f['b']; q=LK.get(i)
    if not q or not f.get('cut'): return f
    kind,mat,wall,trim,bay,fl,ww,wh,panes,gr,glass,mir,arch,old=q; H=B[i][3]+B[i][2]-f['z0']; l=float(np.hypot(f['e'][0]-f['a'][0],f['e'][1]-f['a'][1])); c=f['cut']
    if kind==1 or H>64 or H-c<5 or l<2.5: cnt['left']+=1; return f
    par=1.5 if old else .9; z0=max(c,min(gr,H*.45)) if gr>c+1.2 else c; nf=max(1,round((H-par-c)/fl)); h=(H-par-c)/nf; edge=min(.9,l*.06); m=max(1,round((l-2*edge)/bay)); w=(l-2*edge)/m
    if m*nf>330: cnt['too many']+=1; return f
    W=[]; x=[]
    for r in range(nf):
        zb=c+r*h; top=r==nf-1
        for s in range(m):
            u=edge+(s+.5)*w; d=ww*w/2
            if kind==3: d=w/2-.05
            z=zb+(1-wh)*h*(.5 if kind!=3 else .6); W.append([round((u-d)*100),round((u+d)*100),round(z*100),round((z+wh*h)*100),panes,1 if arch and top else 0])
    if kind==2 and l>6:
        for s in range(m+1): u=edge+s*w; d=(1-ww)*w*.4; x.append(['pil',round(max(0,u-d),2),round(min(l,u+d),2),round(c+.1,2),round(H-par-.1,2),mul(wall,1.04) if old else wall])
    R=lambda z,d,t: ['run',round(z,2),0.0,round(l,2),[[0,0],[d*.35,.03],[d*.5,t*.5],[d*.85,t*.66],[d,t*.95],[0,t]],trim]
    if old:
        x+=[R(c+.02,.28,.34)]+([R(c+h*(nf-1)-.12,.3,.3)] if nf>3 else [])+([R(c+h-.1,.18,.2)] if nf>6 else [])+[['crown',0,round(l,2),round(H,2),'cl',round(min(1.9,.7+H*.022),2),trim]]
    else: x+=[['crown',0,round(l,2),round(H,2),'sm',.5,trim]]
    g={k:v for k,v in f.items() if k!='cut'}; low=[w for w in f['W'] or [] if w[3]<=c*100+12]; hg=[(q[1]*100,q[2]*100,q[4]*100) for q in f.get('g') or [] if len(q)>4 and all(isinstance(v,(int,float)) for v in q[1:5]) and q[4]>c]; W=[w for w in W if not any(w[0]<b and w[1]>a and w[2]<z for a,b,z in hg)]; g['W']=low+W; lowcrown=[q for q in f['x'] if q[0]=='crown' and q[3]>c-.6]; g['x']=[q for q in f['x'] if q not in lowcrown and not(q[0]=='pil' and len(q)>4 and False)]+x
    g['gz']=c; gm=f['m']; p_,w_=lab(gm[1]),lab(wall)
    if old and np.hypot(p_[1]-w_[1],p_[2]-w_[2])<13 and p_[0]-w_[0]<34: gm=[gm[0],mul(wall,1.08)]; g['t']=trim   # one stone from the sidewalk to the roof: the foot was read off a sunny picture
    g['gm']=gm; g['m']=[MAT[mat],wall]; g['t']=trim; g['top']=round(H,2); g['w']={'st':3 if old else 0,'k':'dh' if old and panes<3 else 'fx','r':.2 if old else .16}; g['sc']='#3c3d3b' if int(wall[1:3],16)>120 else '#8d887c'; g['up']=1
    feet[f['k']]=f; n+=1; tot+=len(W); return g
out=[grow(f) for f in F]; json.dump(feet,open(FF,'w')); z=base64.b64encode(gzip.compress(json.dumps(out,separators=(',',':')).encode(),9,mtime=0)).decode(); j=json.load(open(S+'data/fronts.json')); j['z']=z; json.dump(j,open(S+'data/fronts.json','w')); print(n,'walls grown,',tot,'windows;',dict(cnt))
