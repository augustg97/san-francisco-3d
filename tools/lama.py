# fills hidden parts of a picture (big-lama network, weights read from the published archive, no code from it is run)
import pickle,zipfile,torch,numpy as np,torch.nn as nn,torch.nn.functional as Fn
def weights(p):
    z=zipfile.ZipFile(p); root=z.namelist()[0].split('/')[0]; DT={'FloatStorage':(np.float32,4),'LongStorage':(np.int64,8)}
    class O:
        def __setstate__(s,d): s.d=d
    def rebuild(st,off,size,stride,*a): return torch.from_numpy(st.copy())[off:].as_strided(size,stride) if size else torch.from_numpy(st.copy())[off]
    class U(pickle.Unpickler):
        def find_class(s,m,n):
            if m.startswith('__torch__'): return O
            if (m,n)==('torch._utils','_rebuild_tensor_v2'): return rebuild
            if (m,n)==('collections','OrderedDict'):
                from collections import OrderedDict; return OrderedDict
            if m=='torch' and n in DT: return n
            if m=='torch.jit._pickle': return lambda x,*a:x
            raise ValueError((m,n))
        def persistent_load(s,q): return np.frombuffer(z.read(f'{root}/data/{q[2]}'),DT[q[1]][0])
    import io; o=U(io.BytesIO(z.read(root+'/data.pkl'))).load(); S={}
    def walk(x,n):
        for k,v in x.d.items():
            if isinstance(v,O): walk(v,n+[k])
            elif isinstance(v,torch.Tensor): S['.'.join(n+[k])]=v
    walk(o,[]); return S
class FU(nn.Module):
    def __init__(s,a,b): super().__init__(); s.conv_layer=nn.Conv2d(a*2,b*2,1,bias=False); s.bn=nn.BatchNorm2d(b*2)
    def forward(s,x):
        h,w=x.shape[-2:]; f=torch.fft.rfftn(x.float(),dim=(-2,-1),norm='ortho'); f=torch.stack((f.real,f.imag),2).flatten(1,2); f=torch.relu(s.bn(s.conv_layer(f))); n,c,H,W=f.shape; f=f.float().view(n,c//2,2,H,W); return torch.fft.irfftn(torch.complex(f[:,:,0],f[:,:,1]),s=(h,w),dim=(-2,-1),norm='ortho')
class ST(nn.Module):
    def __init__(s,a,b): super().__init__(); s.conv1=nn.Sequential(nn.Conv2d(a,b//2,1,bias=False),nn.BatchNorm2d(b//2),nn.ReLU()); s.fu=FU(b//2,b//2); s.conv2=nn.Conv2d(b//2,b,1,bias=False)
    def forward(s,x): x=s.conv1(x); return s.conv2(x+s.fu(x))
class FFC(nn.Module):
    def __init__(s,a,b,k,gi,go,st=1,p=0):
        super().__init__(); ag=int(a*gi); al=a-ag; bg=int(b*go); bl=b-bg; C=lambda i,o:nn.Conv2d(i,o,k,st,p,bias=False,padding_mode='reflect') if i and o else None
        s.convl2l=C(al,bl); s.convl2g=C(al,bg); s.convg2l=C(ag,bl); s.convg2g=ST(ag,bg) if ag and bg else None
    def forward(s,l,g):
        a=s.convl2l(l); b=s.convl2g(l) if s.convl2g else None
        if g is not None:
            if s.convg2l: a=a+s.convg2l(g)
            if s.convg2g: b=b+s.convg2g(g)
        return a,b
class FBA(nn.Module):
    def __init__(s,a,b,k,gi,go,st=1,p=0): super().__init__(); s.ffc=FFC(a,b,k,gi,go,st,p); bg=int(b*go); s.bn_l=nn.BatchNorm2d(b-bg); s.bn_g=nn.BatchNorm2d(bg) if bg else None
    def forward(s,x): l,g=s.ffc(*x); return torch.relu(s.bn_l(l)),(torch.relu(s.bn_g(g)) if g is not None else None)
class RB(nn.Module):
    def __init__(s,d): super().__init__(); s.conv1=FBA(d,d,3,.75,.75,1,1); s.conv2=FBA(d,d,3,.75,.75,1,1)
    def forward(s,x): y=s.conv2(s.conv1(x)); return x[0]+y[0],x[1]+y[1]
class Net(nn.Module):
    def __init__(s):
        super().__init__(); L=[nn.ReflectionPad2d(3),FBA(4,64,7,0,0),FBA(64,128,3,0,0,2,1),FBA(128,256,3,0,0,2,1),FBA(256,512,3,0,.75,2,1)]+[RB(512) for _ in range(18)]+[nn.Identity()]
        for c in(512,256,128): L+=[nn.ConvTranspose2d(c,c//2,3,2,1,1),nn.BatchNorm2d(c//2),nn.ReLU()]
        L+=[nn.ReflectionPad2d(3),nn.Conv2d(64,3,7),nn.Sigmoid()]; s.model=nn.ModuleList(L)
    def forward(s,im,m):
        x=torch.cat([im*(1-m),m],1); M=s.model; x=(M[0](x),None)
        for k in range(1,23): x=M[k](x)
        x=torch.cat(x,1)
        for k in range(24,len(M)): x=M[k](x)
        return m*x+(1-m)*im
def net(p='/home/user/sf/raw/ml/lama/big-lama.pt'):
    S=weights(p); n=Net(); T={k.split('generator.',1)[1]:v for k,v in S.items() if 'generator.' in k}; r=n.load_state_dict(T,strict=False); assert not r.missing_keys,(r.missing_keys[:8],r.unexpected_keys[:8]); return n.eval()
