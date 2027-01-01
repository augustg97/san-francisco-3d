"""Map layers for Unreal: which building stands where, and the color each layer gives it.
   python3 tools/ue/layers.py <out folder>      (needs numpy, scipy, Pillow)
ids.png     top view, half a metre a pixel, north up: red + 256 * green = the building's number + 1 (0 = none), blue = ground height in half metres.
            Footprints are grown by 1.6 m, so bays, signs and cornices count as their building.
lenses.png  one pixel per building, 128 to a row, one band per layer in the order layers.json lists.
layers.json where the top view lies (page metres and metres from Unreal's origin) and the sizes."""
import json, sys, os, re, ast, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'site') + '/'; out = sys.argv[1]; os.makedirs(out, exist_ok=True); O = (-925, 130); S = 2
B = json.load(open(R + 'data/buildings.json')); M = json.load(open(R + 'data/meta.json')); gone = json.load(open(R + 'real/shape.json')).get('gone', {}); js = open(R + 'scene.js').read()
K = {k: ast.literal_eval(re.search(r'const ' + k + r' = (\[\[.*?\]\]);', js).group(1)) for k in ('ERA', 'MONEY')}; USES = ast.literal_eval(re.search(r'const USES = (\[\[.*\]\]);', js).group(1))
def pairs(p):
    if isinstance(p[0], list): return [(x / 10, y / 10) for x, y in p]
    return [(p[i] / 10, p[i + 1] / 10) for i in range(0, len(p), 2)]
P = {r[0]: pairs(r[16]) for r in B if str(r[0]) not in gone and r[0] not in gone and len(r[16]) > 2}
X = np.array([q for p in P.values() for q in p]); x0, y0 = np.floor(X.min(0) - 4); x1, y1 = np.ceil(X.max(0) + 4); W, H = int((x1 - x0) * S), int((y1 - y0) * S)
im = Image.new('I', (W, H), 0); d = ImageDraw.Draw(im)
area = lambda p: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])))
for i, p in sorted(P.items(), key=lambda t: -area(t[1])): d.polygon([((x - x0) * S - .5, (y1 - y) * S - .5) for x, y in p], fill=i + 1)
ids = np.array(im); far, near = nd.distance_transform_edt(ids == 0, return_indices=True); ids = np.where(far <= 1.6 * S, ids[near[0], near[1]], 0)
G = M['grid']; Z = np.array(G['z'], float).reshape(G['ny'], G['nx']) / 10; yy, xx = np.mgrid[0:H, 0:W]; gz = nd.map_coordinates(Z, [((y1 - (yy + .5) / S) - G['y0']) / G['s'], ((xx + .5) / S + x0 - G['x0']) / G['s']], order=1, mode='nearest')
Image.fromarray(np.dstack([ids & 255, ids >> 8, np.clip(np.round(gz * 2), 0, 255).astype(int)]).astype(np.uint8)).save(out + '/ids.png')
n = max(P) + 2; rows = -(-n // 128); L = np.zeros((3 * rows, 128, 3), np.uint8) + 200; hx = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
for r in B:
    i, y, u, v = r[0] + 1, r[4], r[5], r[6]
    e = next((e for e in K['ERA'] if y and e[0] <= y <= e[1]), None); m = next(e for e in K['MONEY'] if v < e[1]) if v else None; g = next((g for g in USES if u in g[2]), USES[3]) if u else None
    for k, c in enumerate([e and e[2] or '#c9ced0', m and m[2] or '#c9ced0', g and g[1] or '#c3c9cb']): L[k * rows + i // 128, i % 128] = hx(c)
Image.fromarray(L).save(out + '/lenses.png')
json.dump({'west': x0, 'north': y1, 'px': 1 / S, 'w': W, 'h': H, 'unreal_cm': {'x_west': (x0 - O[0]) * 100, 'y_north': (O[1] - y1) * 100, 'cm_per_px': 100 / S}, 'row': 128, 'rows': rows, 'bands': ['design', 'money', 'city'], 'blue': 'ground height in half metres'}, open(out + '/layers.json', 'w'), indent=1); print(W, H, n, rows, int((ids > 0).mean() * 100), '% built')
