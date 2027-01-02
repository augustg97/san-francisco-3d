"""Takes the 5 cm steps and small kinks out of the cable car lines (site/data/rails.json), also where one line goes on as another.
Lines that meet end to end are smoothed as one (a cubic fitted to 11 m around each point), then cut again at the old joints. Runs after rails5.py; safe to run twice."""
import json, numpy as np
from scipy.signal import savgol_filter
F = __file__.rsplit('/', 2)[0] + '/site/data/rails.json'; R = json.load(open(F)); P = [np.array(r['p'], float).reshape(-1, 2) / 20 for r in R]
T = lambda p, e: (lambda d: d / np.hypot(*d))(p[0] - p[min(4, len(p) - 1)] if e == 0 else p[-1] - p[-min(5, len(p))])
ends = [(i, e) for i, r in enumerate(R) for e in (0, 1) if r['k'] == 1]; pt = lambda a: P[a[0]][-a[1]]; J = {}; L = []
for n, a in enumerate(ends):
    for b in ends[n + 1:]:
        d = np.hypot(*(pt(a) - pt(b)))
        if a[0] != b[0] and d < .3: L.append((-(T(P[a[0]], a[1]) @ T(P[b[0]], b[1])), a, b))
for s, a, b in sorted(L, reverse=True): # the straightest way on first
    if s > .9 and a not in J and b not in J: J[a] = b; J[b] = a
done = set(); moved = []
for a in sorted(ends, key=lambda a: a in J):
    if a[0] in done: continue
    chain = []; c = a
    while c and c[0] not in done: done.add(c[0]); chain.append((c[0], c[1])); c = J.get((c[0], 1 - c[1]))
    Q = [P[i] if e == 0 else P[i][::-1] for i, e in chain]; q = np.concatenate([x if n == 0 else x[1:] for n, x in enumerate(Q)]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; ok = np.r_[True, np.diff(s) > 1e-6]; q, s = q[ok], s[ok]
    cut = np.r_[0, np.cumsum([np.hypot(*np.diff(x, axis=0).T).sum() for x in Q])]; n = max(12, int(round(s[-1]))); g = np.linspace(0, s[-1], n + 1); u = np.c_[np.interp(g, s, q[:, 0]), np.interp(g, s, q[:, 1])]; v = savgol_filter(u, 11, 3, axis=0) if len(u) > 11 else u
    for _ in range(2): v = savgol_filter(v, 11, 3, axis=0) if len(v) > 11 else v
    v[0], v[-1] = u[0], u[-1]; moved.append(np.abs(np.hypot(*(v - u).T)).max())
    for (i, e), x0, x1 in zip(chain, cut, cut[1:]):
        t = np.r_[x0, g[(g > x0 + .3) & (g < x1 - .3)], x1]; w = np.c_[np.interp(t, g, v[:, 0]), np.interp(t, g, v[:, 1])]; keep = [0]
        for k in range(1, len(w) - 1): # leave out what lies on a straight line
            a_, b_ = w[keep[-1]], w[k + 1]; d = b_ - a_; m = w[keep[-1] + 1:k + 1] - a_
            if np.abs(d[0] * m[:, 1] - d[1] * m[:, 0]).max() / np.hypot(*d) > .004 or np.hypot(*d) > 30: keep.append(k)
        w = w[keep + [len(w) - 1]]; R[i]['p'] = [round(float(z) * 20, 2) for z in (w if e == 0 else w[::-1]).ravel()]
# a short crossover between two tracks: one clean S from track to track, where the traced line wavers
Q = [np.array(r['p'], float).reshape(-1, 2) / 20 for r in R]
def on(c, w): # nearest point of another line, and which way that line runs there
    best = None
    for n, q in enumerate(Q):
        if n == w or R[n]['k'] != 1 or np.hypot(*np.diff(q, axis=0).T).sum() < 60: continue
        a, d = q[:-1], np.diff(q, axis=0); t = np.clip(((c - a) * d).sum(1) / (d * d).sum(1), 0, 1); f = a + d * t[:, None]; e = np.hypot(*(f - c).T); k = e.argmin()
        if best is None or e[k] < best[0]: best = (e[k], f[k], d[k] / np.hypot(*d[k]))
    return best
for n, r in enumerate(R):
    q = Q[n]; L = np.hypot(*np.diff(q, axis=0).T).sum()
    if r['k'] != 1 or L > 45: continue
    (e0, a, u), (e1, b, v) = on(q[0], n), on(q[-1], n); w = b - a
    if max(e0, e1) > .5: continue
    u, v = u * np.sign(u @ w), v * np.sign(v @ w); D = np.hypot(*w)
    if min(u @ w, v @ w) < .9 * D: continue
    t = np.linspace(0, 1, int(D) + 2)[:, None]; h = (2 * t ** 3 - 3 * t ** 2 + 1) * a + (t ** 3 - 2 * t ** 2 + t) * u * D + (3 * t ** 2 - 2 * t ** 3) * b + (t ** 3 - t ** 2) * v * D
    off = max(np.hypot(*(q - x).T).min() for x in h)
    if off < 1.2: R[n]['p'] = [round(float(z) * 20, 2) for z in h.ravel()]; print('crossover', n, 'drawn clean, moved at most', round(off, 2), 'm')
json.dump(R, open(F, 'w'), separators=(',', ':')); print(len(moved), 'runs; furthest move of a point', np.round(sorted(moved)[-6:], 2), 'm')
