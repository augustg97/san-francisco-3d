# Arrays from export.js -> .glb files for Unreal. usage: pack.py <in> <out>
# or, for one piece of a larger area (city.js): pack.py <in> <out> <piece>
# Axes: glTF x east, y up, z south, metres, origin at the corner itself. Every surface keeps its name as material slot; uv0 metres (or sheet), uv1 = r,g, uv2 = b,d0, uv3 = d1,d2.
import sys, os, json, struct, io, numpy as np
from PIL import Image
I, O, TAG = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else ''); Image.MAX_IMAGE_PIXELS = None; os.makedirs(O, exist_ok=True); P = json.load(open(f'{I}/places.json'))
def read(f):
    b = open(f'{I}/{f}.bin', 'rb').read(); n, m = struct.unpack_from('<2I', b); o = 8; r = []
    for k in (3, 3, 2, 3, 3): r.append(np.frombuffer(b, '<f4', n * k, o).reshape(-1, k)); o += n * k * 4
    ix = np.frombuffer(b, '<u4', m, o).reshape(-1, 3).copy(); q = r[0][ix]; g = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); back = (g * r[1][ix].sum(1)).sum(1) < 0
    ix[back] = ix[back][:, [0, 2, 1]]; return r + [ix] # the page draws both sides; Unreal wants every triangle wound the way its normal points
class Glb:
    def __init__(s): s.b = io.BytesIO(); s.j = dict(asset={'version': '2.0', 'generator': 'sf3d'}, scene=0, scenes=[{'nodes': []}], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[]); s.m = {}; s.t = {}
    def view(s, raw, target=None):
        while s.b.tell() % 4: s.b.write(b'\0')
        v = dict(buffer=0, byteOffset=s.b.tell(), byteLength=len(raw)); s.b.write(raw)
        if target: v['target'] = target
        s.j['bufferViews'].append(v); return len(s.j['bufferViews']) - 1
    def acc(s, a, typ, ct=5126, target=34962, mm=False, norm=False):
        v = dict(bufferView=s.view(a.tobytes(), target), componentType=ct, count=len(a), type=typ)
        if mm: v['min'] = np.atleast_1d(a.min(0)).tolist(); v['max'] = np.atleast_1d(a.max(0)).tolist()
        if norm: v['normalized'] = True
        s.j['accessors'].append(v); return len(s.j['accessors']) - 1
    def tex(s, name, png, mime='image/png'):
        if name not in s.t:
            s.j.setdefault('images', []).append(dict(name=name, mimeType=mime, bufferView=s.view(png))); s.j.setdefault('samplers', [{}]); s.j.setdefault('textures', []).append(dict(source=len(s.j['images']) - 1, sampler=0, name=name)); s.t[name] = len(s.j['textures']) - 1
        return s.t[name]
    def mat(s, name, tex=None, mask=False, col=None):
        if name not in s.m:
            m = dict(name=name, doubleSided=True, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.8))
            if tex is not None: m['pbrMetallicRoughness']['baseColorTexture'] = {'index': tex}
            if col: m['pbrMetallicRoughness']['baseColorFactor'] = [*col, 1]
            if mask: m['alphaMode'] = 'MASK'; m['alphaCutoff'] = .42
            s.j['materials'].append(m); s.m[name] = len(s.j['materials']) - 1
        return s.m[name]
    def prim(s, p, n, u, c, d, ix, mat):
        l = np.linalg.norm(n, axis=1, keepdims=True); n = np.where(l > .01, n / np.maximum(l, 1e-6), [0, 1, 0]); f = lambda a: np.ascontiguousarray(a, '<f4')
        return dict(attributes=dict(POSITION=s.acc(f(p), 'VEC3', mm=True), NORMAL=s.acc(f(n), 'VEC3'), TEXCOORD_0=s.acc(f(u), 'VEC2'), TEXCOORD_1=s.acc(f(c[:, :2]), 'VEC2'), TEXCOORD_2=s.acc(f(np.stack([c[:, 2], d[:, 0]], 1)), 'VEC2'), TEXCOORD_3=s.acc(f(d[:, 1:]), 'VEC2')), indices=s.acc(np.ascontiguousarray(ix.ravel(), '<u4'), 'SCALAR', 5125, 34963), material=mat)
    def mesh(s, name, prims):
        s.j['meshes'].append(dict(name=name, primitives=prims)); s.j['nodes'].append(dict(name=name, mesh=len(s.j['meshes']) - 1)); s.j['scenes'][0]['nodes'].append(len(s.j['nodes']) - 1)
    def save(s, f):
        while s.b.tell() % 4: s.b.write(b'\0')
        B = s.b.getvalue(); s.j['buffers'] = [{'byteLength': len(B)}]; J = json.dumps({k: v for k, v in s.j.items() if v != []}, separators=(',', ':')).encode(); J += b' ' * (-len(J) % 4)
        with open(f, 'wb') as h: h.write(struct.pack('<3I', 0x46546C67, 2, 28 + len(J) + len(B)) + struct.pack('<2I', len(J), 0x4E4F534A) + J + struct.pack('<2I', len(B), 0x004E4942)); h.write(B)
        print(os.path.basename(f), round(os.path.getsize(f) / 1e6, 1), 'MB', len(s.j['meshes']), 'meshes', len(s.j['materials']), 'materials')
def png(name):
    f = next(x for x in os.listdir(I) if x.startswith('tex_' + name + '_')); w, h = map(int, f[:-5].split('_')[-2:]); a = np.fromfile(f'{I}/{f}', np.uint8).reshape(h, w, 4)[::-1]; b = io.BytesIO(); im = Image.fromarray(a); im.convert('RGBA').save(b, 'PNG'); return b.getvalue()
def part(r, keep):
    p, n, u, c, d, ix = r; ix = ix[keep]; un, inv = np.unique(ix, return_inverse=True); return p[un], n[un], u[un], c[un], d[un], inv.reshape(-1, 3).astype(np.uint32)
S = {k: read('m_' + k) for k in P['sizes']}
for k, up in (('E_PAINT', .008), ('E_TRACK', .004)): # laid on the road, a hair above it
    if k in S: S[k][0] = S[k][0] + np.array([0, up, 0], '<f4')
def tiles(fname, names, size, lo=0, hi=1e9, pre='t'):
    G = Glb(); C = {}
    for k in names:
        r = S[k]; m = r[0][r[5]].mean(1); dist = np.hypot(m[:, 0], m[:, 2]); ok = (dist >= lo) & (dist < hi); cell = np.floor(m[:, [0, 2]] / size).astype(int) if size else np.zeros((len(m), 2), int); ids = cell[:, 0] * 1000 + cell[:, 1]
        for q in np.unique(ids[ok]): C.setdefault(int(q), []).append((k, ok & (ids == q)))
    for q, L in sorted(C.items()):
        pr = []
        for k, keep in L:
            tx = None
            if k[:2] in ('S_', 'L_') and k != 'L_SIGNAL': tx = G.tex(k, png(k[2:]))
            pr.append(G.prim(*part(S[k], keep), G.mat(k, tx, mask=tx is not None)))
        G.mesh(f'{pre}_{q}'.replace('-', 'm'), pr)
    if C: G.save(f'{O}/{fname}.glb')
N = list(S); pick = lambda *a: [k for k in N if k.startswith(a)]
if not TAG:
    tiles('ground', pick('E_ROAD', 'E_WALK', 'E_LOT', 'E_KERB', 'E_PAINT', 'E_TRACK'), 64, pre='gr')
    tiles('fronts', pick('F_', 'G_', 'EMIT', 'S_', 'L_'), 24, pre='fr')
    tiles('street', pick('P_'), 24, pre='st')
    tiles('walls', pick('B_', 'R_'), 24, hi=230, pre='wl')
    tiles('far', pick('B_', 'R_'), 150, lo=230, pre='fa')
elif TAG == 'far': tiles('far', list(N), 250, pre='fa')
elif TAG == 'bridge': tiles('bridge', list(N), 300, pre='br')
elif TAG.endswith('_p'): tiles(TAG, list(N), 0, pre=f'pl_{TAG[:-2]}') # one mesh for the square
elif TAG.endswith('_l'): tiles(f'{TAG}_fronts', pick('F_', 'G_', 'EMIT', 'S_', 'L_'), 34, pre=f'fr_{TAG[:-2]}')
elif TAG != 'life':
    tiles(f'{TAG}_ground', pick('E_'), 50, pre=f'gr_{TAG}'); tiles(f'{TAG}_fronts', pick('F_', 'G_', 'EMIT', 'S_', 'L_'), 34, pre=f'fr_{TAG}'); tiles(f'{TAG}_street', pick('P_'), 50, pre=f'st_{TAG}'); tiles(f'{TAG}_walls', pick('B_', 'R_'), 50, pre=f'wl_{TAG}')
if TAG and TAG != 'life': sys.exit()
G = Glb()
for k, parts in P['kinds'].items():
    pr = []
    for nm, kk, col, tx in parts:
        r = read(nm); m = G.mat('S_' + tx if kk.startswith('psign') else {'car': 'C_BODY', 'cg': 'C_GLASS', 'ct0': 'C_TRIM', 'ct1': 'C_TRIM', 'cablecar': 'P_CABLECAR', 'cablepane': 'G_CLEAR'}.get(kk, 'T_' + kk.upper() + ('_' + tx if tx else '')), G.tex(tx, png(tx)) if tx else None, mask=kk in ('leaf2', 'palm')); pr.append(G.prim(*r, m))
    G.mesh('k_' + k, pr)
G.save(f'{O}/kinds.glb')
json.dump(dict(origin=[P['x'], P['y']], kinds={k: [[p[1], p[2]] for p in v] for k, v in P['kinds'].items()}, places=P['places']), open(f'{O}/places.json', 'w'))
