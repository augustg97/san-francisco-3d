# Lettering that was read too large runs into the line above or below it. This brings overlapping lines of one sign or awning apart, and lifts one
# of two sign boards that stand in the same place. Runs after fr_read.py and fr_rest.py, before cityfile.py open.   usage: python3 tools/sg_fit.py
import json, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import cityfile as C
def fit(A):
    n = drop = 0
    for _ in range(12):
        T = [q for q in A if q[0] == 't']; hit = 0
        for i in range(len(T)):
            for j in range(i):
                a, b = T[i], T[j]
                if a not in A or b not in A: continue
                dx, dy = abs(a[2] - b[2]), abs(a[3] - b[3]); W, H = (a[5] + b[5]) / 2, .8 * (a[4] + b[4]) / 2
                if min(W - dx, a[5], b[5]) < .06 * min(a[5], b[5]) or dy >= H * .99: continue
                hit = 1; n += 1
                kv, kh = dy / H, dx / W
                if kv < .3 and kh < .3: A.remove(min(a, b, key=lambda q: q[4] * q[5])); drop += 1
                elif kv >= kh: # the way that costs the least
                    big, sm = (a, b) if a[4] >= b[4] else (b, a); want = dy / .8 * 2 - sm[4]
                    if want >= sm[4]: big[4] = round(want, 1)
                    else: big[4] = sm[4] = round(dy / .8, 1)
                else: a[5] = round(a[5] * kh, 1); b[5] = round(b[5] * kh, 1)
        if not hit: break
    return n, drop
if __name__ == '__main__':
    F = C.packed(); s = d = l = 0
    for f in F:
        for x in f['x']:
            if x[0] in ('cl', 'sg') and len(x) > 7 and isinstance(x[7], list): n, k = fit(x[7]); s += n > 0; d += k
        B = [x for x in f['x'] if x[0] == 'sg' and x[1] == 'box']
        for i in range(len(B)):
            for j in range(i):
                p, q = B[i], B[j]; w = min(p[3], q[3]) - max(p[2], q[2]); h = min(p[5], q[5]) - max(p[4], q[4])
                if w > .05 and h > .05 and abs((p[8] if len(p) > 8 and p[8] is not None else .1) - (q[8] if len(q) > 8 and q[8] is not None else .1)) < .01:
                    m = min(p, q, key=lambda r: (r[3] - r[2]) * (r[5] - r[4])); o = (m[8] if len(m) > 8 and m[8] is not None else .1) + .035; m[8:9] = [round(o, 3)]; l += 1
    print('signs with lines brought apart', s, '- lines dropped as second readings', d, '- boards lifted', l); C.pack(F, C.ROOT + C.FR)
