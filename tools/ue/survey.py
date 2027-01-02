"""Survey sheet of a landmark from the laser scan: outlines of the building at every few meters of height, ridge and spire tops, a height map and a shaded picture.
usage: survey.py <out folder>   page meters: x east, y north, heights above sea level like the city data"""
import json, sys
from pathlib import Path
import cv2, numpy as np
ROOT = Path(__file__).resolve().parents[2]; T = np.load(ROOT / 'raw/g/top.npy', mmap_mode='r'); D = np.load(ROOT / 'raw/g/dsm.npy', mmap_mode='r'); BG = np.load(ROOT / 'raw/g/dtm.npy', mmap_mode='r')
B = {b[0]: b for b in json.load(open(ROOT / 'site/data/buildings.json'))}
L = {'grace_cathedral': [5592, 5561], 'fairmont': [1495], 'mark_hopkins': [1049, 1085, 1034, 1147], 'pacific_union_club': [5645], 'huntington_hotel': [1122], 'masonic': [1075], 'transamerica_pyramid': [1750], '555_california': [966], 'ferry_building': [1835],
     'old_saint_marys': [1365], 'russ_building': [610], 'hallidie_building': [81], 'hobart_building': [229], '140_new_montgomery': [1451], 'shell_building': [365], 'hunter_dulin': [67], 'humboldt_bank': [1533], '101_california': [812], 'westin_st_francis': [596]}
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); index = {}
for name, rows in L.items():
    P = [np.array(B[r][16], float).reshape(-1, 2) / 10 for r in rows]; A = np.vstack(P); pad = 30 if name == 'fairmont' else 8
    x0, y0, x1, y1 = A[:, 0].min() - pad, A[:, 1].min() - pad, A[:, 0].max() + pad, A[:, 1].max() + pad
    if name == 'fairmont': x0 = x0 - 70; y0 = y0 - 25; y1 = y1 + 15
    c0, c1, r0, r1 = int((x0 + 1400) * 4), int((x1 + 1400) * 4), int((1180 - y1) * 4), int((1180 - y0) * 4); x0, y1 = c0 / 4 - 1400, 1180 - r0 / 4
    t = np.array(T[r0:r1, c0:c1]); d = np.array(D[r0:r1, c0:c1]); h = np.where(t > -50, t, d); g = np.array(BG[r0 // 4:r1 // 4 + 1, c0 // 4:c1 // 4 + 1]); base = float(np.nanpercentile(g, 2))
    m = np.zeros(h.shape, np.uint8)
    for p in P: cv2.fillPoly(m, [np.round(np.c_[(p[:, 0] - x0) * 4, (y1 - p[:, 1]) * 4]).astype(np.int32)], 1)
    near = m if name in ('old_saint_marys', 'hallidie_building', 'masonic', 'huntington_hotel') else cv2.dilate(m, np.ones((9, 9), np.uint8)); inside = np.where(near > 0, h, -99); top = float(inside.max())
    if name == 'fairmont': near = np.ones_like(m); inside = h
    step = 2 if top - base < 60 else 4; lev = {}
    for z in np.arange(np.floor(base) + 4, top, step):
        k = cv2.morphologyEx((inside >= z).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)); cs, _ = cv2.findContours(k, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        q = [[[round(x0 + (a[0] + .5) / 4, 2), round(y1 - (a[1] + .5) / 4, 2)] for a in cv2.approxPolyDP(c, 1.6, True)[:, 0]] for c in cs if cv2.contourArea(c) > 40]
        if q: lev[str(round(float(z), 1))] = q
    j = {'name': name, 'rows': rows, 'city_name': B[rows[0]][1], 'address': B[rows[0]][11], 'floors': B[rows[0]][8], 'units': 'page meters, x east, y north, heights above sea level', 'ground_low': round(base, 2), 'ground_high': round(float(np.nanpercentile(g, 98)), 2), 'scan_top': round(top, 2),
         'outline_city_data': [p.tolist() for p in P], 'outlines_at_height': lev, 'height_map': {'file': name + '_h.png', 'first_pixel_center': [round(x0 + .125, 3), round(y1 - .125, 3)], 'step': .25, 'value': 'centimeters above sea level, 16 bit, first row is north'}}
    (out / (name + '.json')).write_text(json.dumps(j, separators=(',', ':'))); cv2.imwrite(str(out / (name + '_h.png')), np.clip(h * 100, 0, 65535).astype(np.uint16))
    s = cv2.medianBlur(h.astype(np.float32), 3); gy, gx = np.gradient(s, .25); n = np.dstack([-gx, gy, np.ones_like(s)]); n /= np.linalg.norm(n, axis=2, keepdims=True); sh = np.clip(n @ np.array([-.5, .5, .707]), 0, 1); v = np.clip((s - base) / max(top - base, 1), 0, 1)
    img = (cv2.applyColorMap((v * 255).astype(np.uint8), cv2.COLORMAP_VIRIDIS) * (.35 + .65 * sh[..., None])).astype(np.uint8); cv2.imwrite(str(out / (name + '.jpg')), cv2.resize(img, None, fx=2, fy=2), [1, 88]); index[name] = [round(base, 1), round(top, 1), len(lev)]; print(name, index[name], img.shape)
