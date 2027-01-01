# fronts that no open photo shows well: borrow the description of the most alike front near by, fitted to this wall. Marked est:1.
import json,os,math,sys; R='/home/user/sf/raw/'; sys.path.insert(0,'/home/user/sf/tools'); from pano import ground; import numpy as np
G=json.load(open(R+'groups.json')); BL=json.load(open('/home/user/sf/site/data/buildings.json')); box=[float(v) for v in sys.argv[1:5]] or [-1e9,1e9,-1e9,1e9]; S={}
for x in os.listdir(R+'spec'): f=json.load(open(R+'spec/'+x)); S[int(x[:-5])]=f
def good(i,f):
    if f.get('cut') or f.get('est'): return False
    n=len(f['W'])+3*len(f['co']); return n>=max(3,.3*G[i]['l']/2.6*max(1,(f['top']-4)/3.6)) and f.get('h',0)<.45
bad=lambda i,f: f.get('est') or not f.get('cut') and (len(f['W'])+3*len(f['co'])<.22*G[i]['l']/2.6*max(1,(f['top']-4)/3.6) and f.get('h',0)>.35 or len(f['W'])+len(f['co'])+len(f['g'])==0)
D=[(i,f,(G[i]['a'][0]+G[i]['e'][0])/2,(G[i]['a'][1]+G[i]['e'][1])/2) for i,f in S.items() if G[i]['main'] and good(i,f)]; n=0; rs=lambda v:round(float(v),3)
def fit(f,g,L0):
    L=g['l']; H=g['top']-g['g0']; ku=L/L0; kz=H/f['top']; U=lambda v:rs(v*ku); Z=lambda v:rs(v*kz); q=json.loads(json.dumps(f))
    q.update(b=g['b'],a=g['a'],e=g['e'],z0=rs(g['g0']),top=rs(H),est=1); q.pop('h',0)
    if 'gz' in q: q['gz']=Z(q['gz'])
    q['W']=[[round(w[0]*ku),round(w[1]*ku),round(w[2]*kz),round(w[3]*kz),*w[4:]] for w in q['W']]
    for c in q['co']: c[0]=U(c[0]); c[1]=U(c[1]); o=c[3]; o['z0']=Z(o['z0']); o['z1']=Z(o['z1']); o['F']=[[Z(a),Z(b)] for a,b in o['F']]
    a,e=np.array(g['a']),np.array(g['e']); t=(e-a)/L; nn=np.array([t[1],-t[0]]); gu=lambda u:(lambda p:float(ground(np.float32([[p[0]]]),np.float32([[p[1]]]))[0,0]))(a+t*u+nn*1.2)-q['z0']
    for it in q['g']:
        it[1]=U(it[1]); it[2]=U(it[2]); z=max(0,gu((it[1]+it[2])/2)); h=it[4]-it[3]; it[3]=rs(z+.05); it[4]=rs(max(z+2.1,min(z+h,Z(it[4])+.6))); it[5].pop('st',0)
        for k in('d','d2'):
            if k in it[5]: it[5][k]=[U(it[5][k][0]),U(it[5][k][1]),*it[5][k][2:]]
    X=[]
    for x in q['x']:
        k=x[0]
        if k in('sign','blade'): continue
        if k=='aw': x[1]=U(x[1]); x[2]=U(x[2]); x[3]=Z(x[3]); x[4]=Z(x[4]); x[7]=''
        elif k=='fe': x[1]=U(x[1]); x[2]=U(x[2]); x[3]=[Z(v) for v in x[3]]
        elif k=='run': x[1]=Z(x[1]); x[3]=rs(L)
        elif k=='crown': x[2]=rs(L); x[3]=Z(x[3])
        X.append(x)
    q['x']=X; return q
for i,g in enumerate(G):
    if not g['main'] or g['l']<3.2: continue
    m=((g['a'][0]+g['e'][0])/2,(g['a'][1]+g['e'][1])/2)
    if not(box[0]<=m[0]<box[1] and box[2]<=m[1]<box[3]) or i in S and not bad(i,S[i]): continue
    H=g['top']-g['g0']; b=BL[g['b']]; best=(1e9,)
    if H>42 or H<3.2: continue
    for j,f,x,y in D:
        if j==i: continue
        L0=G[j]['l']; kz=H/f['top']; ku=g['l']/L0
        if not(.8<kz<1.25 and .72<ku<1.38): continue
        c=BL[G[j]['b']]; s=abs(math.log(kz))*4+abs(math.log(ku))*2+abs((b[4] or 1915)-(c[4] or 1915))/25+math.hypot(x-m[0],y-m[1])/350+(b[5]!=c[5])*.4-(g['b']==G[j]['b'])*1.
        if s<best[0]: best=(s,j)
    if best[0]<3: json.dump(dict(fit(S[best[1]],g,G[best[1]]['l']),don=best[1]),open(R+f'spec/{i}.json','w'),separators=(',',':'),ensure_ascii=False); n+=1
print(len(D),'good fronts to borrow from;',n,'filled')
