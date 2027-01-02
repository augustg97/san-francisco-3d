"""Narrow gaps between buildings that open onto a street -> site/data/yards.json 'g': [x0,y0,x1,y1, height]*10 in whole numbers.
Outlines of neighbors that touch in reality are often drawn 10 to 90 cm apart, and one looks through to the yard. Up to 0.95 m the gap gets a wall as high as the lower house; wider ones are real side passages and get a gate."""
import json, numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw
D = __file__.rsplit('/', 2)[0] + '/site/'; B = json.load(open(D + 'data/buildings.json')); S = json.load(open(D + 'real/shape.json')); gone = S['gone']; K = 10; st = np.ones((3, 3)); out = {}
M = {}
for r in B:
    p = r[16]
    if str(r[0]) in gone or not p: continue
    q = [(p[i] / 10, p[i + 1] / 10) for i in range(0, len(p) - 1, 2)] if not isinstance(p[0], list) else [(t[i] / 10, t[i + 1] / 10) for t in p[:1] for i in range(0, len(t) - 1, 2)]
    if len(q) > 2: M[r[0]] = (q, min(a for a, _ in q), min(b for _, b in q), max(a for a, _ in q), max(b for _, b in q))
X0, Y0, X1, Y1 = (min(m[1] for m in M.values()), min(m[2] for m in M.values()), max(m[3] for m in M.values()), max(m[4] for m in M.values())); T = 240; P = 30; tot = 0
for bx in np.arange(X0, X1, T):
    for by in np.arange(Y0, Y1, T):
        x0, y1, W = bx - P, by + T + P, int((T + 2 * P) * K); im = Image.new('I', (W, W), 0); d = ImageDraw.Draw(im); n = 0
        for i, m in M.items():
            if m[3] > x0 and m[1] < x0 + W / K and m[4] > y1 - W / K and m[2] < y1: d.polygon([((a - x0) * K, (y1 - b) * K) for a, b in m[0]], fill=i + 1); n += 1
        if not n: continue
        a = np.array(im); b = a > 0; c = nd.binary_closing(b, st, iterations=8) & ~b; lab, _ = nd.label(~b & ~c); sz = np.bincount(lab.ravel()); sz[0] = 0; big = np.isin(lab, np.flatnonzero(sz > 3e4)) # streets and large open places: over 300 square metres
        F, f = nd.label(nd.binary_dilation(big, st) & c, st)
        for i, o in enumerate(nd.find_objects(F)):
            s = tuple(slice(max(0, q.start - 12), q.stop + 12) for q in o); sub = F[s] == i + 1; ring = nd.binary_dilation(sub, st, iterations=3); ids = np.unique(a[s][ring]); ids = ids[ids > 0]
            if len(ids) < 2: continue
            best = None; Q = [np.argwhere((a[s] == k) & ring) for k in ids]
            for u in range(len(ids)):
                for v in range(u):
                    e = np.hypot(*(Q[u][:, None] - Q[v][None]).transpose(2, 0, 1)); j = np.unravel_index(e.argmin(), e.shape)
                    if best is None or e[j] < best[0]: best = (e[j], Q[u][j[0]], Q[v][j[1]], ids[u], ids[v])
            w, p, q, i1, i2 = best
            if not 1.5 <= w <= 17: continue
            X = lambda t: (x0 + (t[1] + s[1].start + .5) / K, y1 - (t[0] + s[0].start + .5) / K); A, C = X(p), X(q); mx, my = (A[0] + C[0]) / 2, (A[1] + C[1]) / 2
            if not (bx <= mx < bx + T and by <= my < by + T): continue
            out[(round(mx * 2), round(my * 2))] = [*(int(round(v * 10)) for v in (*A, *C)), int(i1 - 1), int(i2 - 1)]
G = [v for o in out.values() for v in o]; Y = json.load(open(D + 'data/yards.json')); Y['g'] = G
# what the filling wall is made of: the nearest front's wall of the two houses, as [material, color] in Y['gm'], one number per gap in Y['gk']
import sys, collections; sys.path.insert(0, D + '../tools'); from cityfile import packed
by = collections.defaultdict(list); [by[f['b']].append(f) for f in packed()]; pal = {}; gk = []
for j in range(0, len(G), 6):
    c = np.array([(G[j] + G[j + 2]) / 20, (G[j + 1] + G[j + 3]) / 20]); F = [(min(np.hypot(*(c - f['a'])), np.hypot(*(c - f['e']))), str(f['k']), f['m']) for b in G[j + 4:j + 6] for f in by[b]]
    gk.append(pal.setdefault(tuple(min(F)[2][:2]), len(pal)) if F and min(F)[0] < 12 else -1)
Y['gm'] = [list(k) for k in pal]; Y['gk'] = gk; print(len(pal), 'wall looks;', gk.count(-1), 'gaps without a front near'); json.dump(Y, open(D + 'data/yards.json', 'w'), separators=(',', ':')); w = np.array([np.hypot(o[2] - o[0], o[3] - o[1]) / 10 for o in out.values()]); print(len(out), 'gaps', np.histogram(w, [0, .35, .65, .95, 1.3, 1.8]))
