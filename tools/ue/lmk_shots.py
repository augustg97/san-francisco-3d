"""Street photos of a landmark for whoever models it: up to six straight views each, cut from placed 360 photos (Mapillary, CC BY-SA 4.0) that see the building freely.
usage: lmk_shots.py <survey folder> <out folder> name..."""
import os, sys, json, glob
sys.path.insert(0, '/home/user/sf/tools'); sys.path.insert(0, '/home/user/sf/tools/ue')
import cv2, numpy as np, concurrent.futures as cf
from fr_shot import fetch, pose, Pano, R
SV, OUT = sys.argv[1], sys.argv[2]; D = np.load(R + 'g/dsm.npy', mmap_mode='r'); os.makedirs(OUT, exist_ok=True)
Z = np.load(R + 'mly_xy.npz'); HAVE = {f[:-5] for f in os.listdir(R + 'pose2')}; XY, ID, WHO = Z['xy'], Z['id'], Z['who']
def h(x, y): return np.asarray(D[np.clip(((1180 - y) * 4).astype(int), 0, 8919), np.clip(((x + 1400) * 4).astype(int), 0, 12399)])
picks = {}
for name in sys.argv[3:]:
    j = json.load(open(f'{SV}/{name}.json')); P = np.vstack(j['outline_city_data']); c = (P.min(0) + P.max(0)) / 2; top = j['scan_top'] if name not in ('old_saint_marys', 'huntington_hotel') else j['ground_low'] + 50; H = top - j['ground_low']; half = np.ptp(P, 0).max() / 2
    d = np.hypot(*(XY - c).T); k = np.flatnonzero((d > half * .75 + 8) & (d < half + 40 + H * .9)); k = [i for i in k if ID[i] in HAVE]; best = []
    for i in k:
        o = XY[i]; oz = float(h(o[:1], o[1:])[0]) + 2.5; free = []
        for p in P[::max(1, len(P) // 24)]:
            for zt in (j['ground_low'] + H * .35, top - H * .15):
                s = np.linspace(.03, .93, 60); free.append(np.all(h(o[0] + (p[0] - o[0]) * s, o[1] + (p[1] - o[1]) * s) < oz + (zt - oz) * s + 1))
        v = np.mean(free) + (.25 if str(WHO[i]).startswith('marker_geo') else 0); best.append((v - abs(np.log(d[i] / (half + H * .45))) * .25, i, np.degrees(np.arctan2(*(XY[i] - c)))))
    best.sort(reverse=True); take = []
    for b in best:
        if all(abs((b[2] - t[2] + 180) % 360 - 180) > 38 for t in take): take.append(b)
        if len(take) == 6: break
    picks[name] = [(ID[i], a, s) for s, i, a in take]; picks[name + '/'] = (c, j['ground_low'], top, half)
want = {i for n, v in picks.items() if n[-1] != '/' for i, *_ in v}; Q = {q['id']: q for f in ('mly_box.json',) for q in json.load(open(R + f)) if q['id'] in want}
def cut(a):
    name, n, i, az, s = a; c, g0, top, half = picks[name + '/']
    q = Q.get(i); f = q and q['is_pano'] and fetch(i)
    if not f: return
    ps, p = pose(q); im = Pano(q, ps); im._i = cv2.imread(f)
    if im._i is None: return
    im.H, im.W = im._i.shape[:2]; o = np.array(im.c); e = np.r_[c - o[:2], 0]; dist = np.linalg.norm(e); e /= dist; r = np.array([e[1], -e[0], 0]); near = max(dist - half * .6, 6); hi = (top + 3 - o[2]) / near; lo = (g0 - 1 - o[2]) / near; w = min(half * 1.25 / near, 1.6); hi = min(hi, 3.2)
    W = 1100; px = 2 * w / W; rows = int((hi - lo) / px)
    if rows > 1500: px = (hi - lo) / 1500; rows = 1500; W = int(2 * w / px)
    u, v = np.meshgrid((np.arange(W) - W / 2) * px, hi - np.arange(rows) * px); b, _ = im.sample(o + e + r * u[..., None] + np.array([0, 0, 1.]) * v[..., None], cv2.INTER_AREA)
    cv2.imwrite(f'{OUT}/{name}_{n}.jpg', b, [1, 86]); return name, n, i, (q.get('creator') or {}).get('username'), round(float(o[0]), 1), round(float(o[1]), 1), round(float(o[2]), 1), round(float(s), 2)
todo = [(n, k, *v) for n, V in picks.items() if n[-1] != '/' for k, v in enumerate(V)]
with cf.ThreadPoolExecutor(3) as ex, open(f'{OUT}/credits.tsv', 'w') as f:
    f.write('picture\tphoto\tphotographer (Mapillary, CC BY-SA 4.0)\tstands at x\ty\theight\n')
    for r in ex.map(cut, todo):
        if r: f.write(f'{r[0]}_{r[1]}.jpg\t{r[2]}\t{r[3]}\t{r[4]}\t{r[5]}\t{r[6]}\n'); print(*r)
