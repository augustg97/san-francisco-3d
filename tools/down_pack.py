# Union Square, the cable car turntable at Powell and Market, and the glass corner store at Geary and Stockton (built as .glb by tools of their own, in the private archive, downtown/built)
# -> site/real/down.bin (gzip) and down.json: positions in 1/400 m, normals in 1/127, one material number per corner; equal corners are stored once
import json,struct,gzip,sys,os,numpy as np
R='/home/user/sf/raw/down/'; W='/home/user/sf/site/real/'
SETS=[('square',['square_plaza','square_monument','square_canopies','square_furniture'],None,(-44.6,-173.6,23.84)),('turn',['square_turntable'],None,(-59.8,-532.9,11.6)),('store',['corner_corner'],None,(53.6,-264.1,17.3)),('palm',['square_palm'],'lod0',(0,0,0)),('palm1',['square_palm'],'lod1',(0,0,0))]
def read(f):
    b=open(R+f+'.glb','rb').read(); n=struct.unpack_from('<I',b,12)[0]; j=json.loads(b[20:20+n]); B=28+n
    def acc(i):
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; c={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]; t={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]; s=v.get('byteStride',0); o=B+v.get('byteOffset',0)+a.get('byteOffset',0)
        assert s in(0,c*np.dtype(t).itemsize); return np.frombuffer(b,t,a['count']*c,o).reshape(-1,c)
    for m in j['meshes']:
        for p in m['primitives']:
            A=p['attributes']; I=acc(p['indices']).ravel() if 'indices' in p else np.arange(j['accessors'][A['POSITION']]['count']); q=j['materials'][p['material']]
            yield m.get('name',''),q,acc(A['POSITION'])[I],acc(A['NORMAL'])[I],(acc(A['TEXCOORD_1']) if 'TEXCOORD_1' in A else np.zeros((j['accessors'][A['POSITION']]['count'],2),'<f4'))[I],'TEXCOORD_1' in A
MAT=[]; OUT=[]; blob=b''
def mat(f,q):
    g=q['pbrMetallicRoughness']; c=[round(v,4) for v in g['baseColorFactor'][:3]]; n=q['name']; k='slab' if 'plaza' in f and 'baseColorTexture' in g else 'diamond' if n=='granite_a' else 'wash' if n in('granite_mid','shaft') and 'monument' in f else 'stain' if n=='stained_glass' else 'lamp' if n=='lamp_glass' else 'cloth' if 'umbrella' in n else 'leaf' if n in('leaf','frond','frond_dry') else ''
    m=[n,c,round(g.get('metallicFactor',0),2),round(g.get('roughnessFactor',.7),2),k]
    if m not in MAT: MAT.append(m)
    return MAT.index(m)
for name,files,only,at in SETS:
    P={0:[],1:[]}
    for f in files:
        for mesh,q,p,n,uv,has in read(f):
            if only and mesh!=only: continue
            kl=int(q.get('alphaMode')=='BLEND'); mi=mat(f,q); keep=MAT[mi][4] in('diamond','stain'); u=np.round(uv*(256 if keep else 0)).clip(-32768,32767)
            P[kl].append(np.c_[np.round(p*400),np.round(n*127),np.full(len(p),mi),u].astype('<i4'))
    for kl,L in P.items():
        if not L: continue
        V=np.vstack(L); t=V.reshape(-1,3,9); d=np.cross(t[:,1,:3]-t[:,0,:3],t[:,2,:3]-t[:,0,:3]).any(1); V=t[d].reshape(-1,9); U,I=np.unique(V,axis=0,return_inverse=True); I=I.ravel()
        # corners in the order of their first use pack much smaller
        first=np.full(len(U),len(I)); np.minimum.at(first,I,np.arange(len(I))); o=np.argsort(first,kind='stable'); r=np.empty(len(U),int); r[o]=np.arange(len(U)); U=U[o]; I=r[I]; assert abs(U[:,:3]).max()<32768
        parts=[U[:,:3].astype('<i2').T.tobytes(),U[:,7:9].astype('<i2').T.tobytes(),I.astype('<u4').tobytes(),U[:,3:6].astype('i1').T.tobytes(),U[:,6].astype('u1').tobytes()]; raw=b''.join(parts); raw+=b'\0'*(-len(raw)%4)
        OUT.append(dict(set=name,glass=kl,at=at,n=len(U),i=len(I),o=len(blob))); blob+=raw; print(name,'glass' if kl else 'solid',len(I)//3,'triangles',len(U),'corners')
pl=json.load(open(R+'square_places.json')); z=gzip.compress(blob,9,mtime=0); open(W+'down.bin','wb').write(z)
json.dump(dict(mat=MAT,sets=OUT,palms=[[*[round(v,2) for v in p['at']],round(p['scale'],3)] for p in pl['palms']],trees=[[round(v,2) if isinstance(v,float) else v for v in (t['at']+[t.get('height',8)])] for t in pl['trees']],shrubs=pl['shrubs'][:0]),open(W+'down.json','w'),separators=(',',':'))
print(len(MAT),'materials',len(z)//1000,'KB',os.path.getsize(W+'down.json')//1000,'KB'); print(pl['trees'][:2],pl['shrubs'][:3])
