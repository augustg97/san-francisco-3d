# People as skinned .glb files with two clips, walk and stand. usage: folk.py <out> <id> ...   (bodies and clothes: MakeHuman, CC0)
import sys, json, math, numpy as np; sys.argv, A = [sys.argv[0], '/tmp/ue', sys.argv[1]], sys.argv
import importlib.util, types; src = open('/home/user/sf/tools/ue/pack.py').read().split("def png(")[0].replace("P = json.load(open(f'{I}/places.json'))", 'P = 0'); M = types.ModuleType('p'); sys.argv = ['p', '/tmp/ue', A[1]]; exec(src, M.__dict__)
R = '/home/user/sf/raw/people/'; BN = ['root', 'thigh_l', 'calf_l', 'foot_l', 'thigh_r', 'calf_r', 'foot_r', 'upperarm_l', 'lowerarm_l', 'upperarm_r', 'lowerarm_r']; PA = [-1, 0, 1, 2, 0, 4, 5, 0, 7, 0, 9]
def pose(ph, g):
    a = {}
    for n, sd in (('l', 1), ('r', -1)):
        f, c = math.sin(ph) * sd, math.cos(ph) * sd; sw = max(0, c); th = (f * .4 + .05) * g; fl = -(.05 + (.12 + .76 * sw ** 1.25) * g); mx = sw * g
        a['thigh_' + n], a['calf_' + n], a['foot_' + n] = th, fl, -((f * .4 + .05) * g + fl) * (1 - mx) + .12 * mx if g else 0; a['upperarm_' + n] = -f * .42 * g; a['lowerarm_' + n] = .06 + .22 * g + .2 * g * max(0, -f)
    return a
for i in A[2:]:
    d = json.load(open(f'{R}{i}.json')); v = np.array(d['v'], '<f4').reshape(-1, 3); u = np.array(d['u'], '<f4').reshape(-1, 2); w = np.array(d['w'], float).reshape(-1, 6); ix = np.array(d['i'], '<u4').reshape(-1, 3); J = d['j']
    if w.shape[0] != len(v): print(i, 'weights', w.shape, v.shape); continue
    G = M.Glb(); n = np.zeros_like(v); t = v[ix]; fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); key = np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].ravel(); acc = np.zeros((key.max() + 1, 3))
    for k in range(3): np.add.at(acc, key[ix[:, k]], fn)
    n = acc[key]; n = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).astype('<f4'); n[np.linalg.norm(n, axis=1) < .5] = [0, 1, 0]
    side = np.sign(w[:, 5]); z = np.sign(np.sum(v[:, 2] * side)) or 1 # the side whose weight says +1, and where it stands
    W = np.zeros((len(v), 11)); L = w[:, 0]; K = np.minimum(w[:, 1], L); F = np.minimum(w[:, 2], K); S_ = np.minimum(w[:, 3], 1 - L); E = np.minimum(w[:, 4], S_)
    for s, b in ((1, 1), (-1, 4)): q = side == s; W[q, b] = (L - K)[q]; W[q, b + 1] = (K - F)[q]; W[q, b + 2] = F[q]
    for s, b in ((1, 7), (-1, 9)): q = side == s; W[q, b] = (S_ - E)[q]; W[q, b + 1] = E[q]
    W[:, 0] = 1 - W[:, 1:].sum(1); W = np.clip(W, 0, 1); o = np.argsort(-W, 1)[:, :4]; ww = np.take_along_axis(W, o, 1); ww /= ww.sum(1, keepdims=True); o[ww <= 0] = 0
    at = lambda k, s: np.array([J[k][0], J[k][1], J[k][2] * s * z]); B = [np.zeros(3)]
    for s in (1, -1): B += [at('hip', s), at('knee', s), at('ank', s)]
    for s in (1, -1): B += [at('sh', s), at('el', s)]
    tx = G.tex('person', open(f'{R}{i}.png', 'rb').read()); m = G.mat('H_' + i, tx, mask=True); f = lambda a: np.ascontiguousarray(a, '<f4')
    pr = dict(attributes=dict(POSITION=G.acc(f(v), 'VEC3', mm=True), NORMAL=G.acc(f(n), 'VEC3'), TEXCOORD_0=G.acc(f(u), 'VEC2'), JOINTS_0=G.acc(np.ascontiguousarray(o, '<u2'), 'VEC4', 5123), WEIGHTS_0=G.acc(f(ww), 'VEC4')), indices=G.acc(np.ascontiguousarray(ix.ravel(), '<u4'), 'SCALAR', 5125, 34963), material=m)
    nd = G.j['nodes']
    for b, nm in enumerate(BN): nd.append(dict(name=nm, translation=[float(x) for x in (B[b] - (B[PA[b]] if PA[b] >= 0 else 0))], rotation=[0, 0, 0, 1], scale=[1, 1, 1], children=[c for c in range(11) if PA[c] == b])); nd[-1]['children'] or nd[-1].pop('children')
    ibm = np.tile(np.eye(4, dtype='<f4'), (11, 1, 1))
    for b in range(11): ibm[b][3, :3] = -B[b]
    G.j['skins'] = [dict(joints=list(range(11)), skeleton=0, inverseBindMatrices=G.acc(ibm.reshape(11, 16), 'MAT4', target=None))]; G.j['meshes'].append(dict(name=f'person_{i}', primitives=[pr])); nd.append(dict(name=f'person_{i}', mesh=0, skin=0)); G.j['scenes'][0]['nodes'] = [0, 11]; G.j['animations'] = []
    hip = B[1][1]
    for nm, g, T, nk in (('walk', 1, 1.0, 31), ('stand', 0, 2.0, 3)):
        ts = np.linspace(0, T, nk, dtype='<f4'); ti = G.acc(ts, 'SCALAR', target=None, mm=True); ch, sm = [], []
        P_ = [pose(2 * math.pi * k / (nk - 1), g) for k in range(nk)]
        for b in range(1, 11): q = np.array([[0, 0, math.sin(p[BN[b]] / 2), math.cos(p[BN[b]] / 2)] for p in P_], '<f4'); sm.append(dict(input=ti, output=G.acc(q, 'VEC4', target=None), interpolation='LINEAR')); ch.append(dict(sampler=len(sm) - 1, target=dict(node=b, path='rotation')))
        bob = np.array([[0, -.022 * g * abs(math.sin(2 * math.pi * k / (nk - 1))) * hip / .93, 0] for k in range(nk)], '<f4'); sm.append(dict(input=ti, output=G.acc(bob, 'VEC3', target=None), interpolation='LINEAR')); ch.append(dict(sampler=len(sm) - 1, target=dict(node=0, path='translation')))
        G.j['animations'].append(dict(name=nm, channels=ch, samplers=sm))
    G.save(f'{M.O}/person_{i}.glb')
