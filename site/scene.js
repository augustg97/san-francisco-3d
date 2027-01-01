// 3D scene. World units are metres: X east, Y up, Z south (so Z = -north).
const App = { d: 0, view: 'city', walk: false, lens: 'all', night: false, playing: false, B: [], M: null, places: [], listeners: [],
  emit(k) { this.listeners.forEach(f => f(k)); } };
const $ = s => document.querySelector(s);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t;
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;

/* ---------- lenses: colours for buildings ---------- */
const ERA = [[1906, 1909, '#8f2d12', '1906 to 1909'], [1910, 1919, '#b8502c', '1910s'], [1920, 1939, '#d9825a', '1920s and 30s'], [1940, 1989, '#ecb898', '1940s to 80s'], [1990, 2100, '#f6e1d3', '1990 on']];
const MONEY = [[0, 2e6, '#d5ebe9', 'Under $2M'], [2e6, 1e7, '#9fd0cf', '$2M to 10M'], [1e7, 5e7, '#5aa9ad', '$10M to 50M'], [5e7, 2e8, '#22788a', '$50M to 200M'], [2e8, 1e12, '#0a4057', 'Over $200M']];
const USES = [['Homes', '#f47230', ['Apartments', 'Condominiums']], ['Offices', '#257de0', ['Office']], ['Shops and hotels', '#00b894', ['Retail', 'Hotel']], ['Other', '#c3c9cb', []]];
const useGroup = u => USES.find(g => g[2].includes(u)) || USES[3];
const LENS = {
  all: { n: 'Everything' },
  design: { n: 'Architecture', key: ERA.map(e => [e[2], e[3]]), c: b => { const e = ERA.find(e => b.y >= e[0] && b.y <= e[1]); return e ? e[2] : '#c9ced0'; } },
  past: { n: 'History', key: [['#2d8fb5', 'Open water in 1848, approximate']] },
  money: { n: 'Money', key: MONEY.map(e => [e[2], e[3]]), c: b => b.v ? MONEY.find(e => b.v < e[1])[2] : '#c9ced0' },
  city: { n: 'City life', key: USES.map(u => [u[1], u[0]]), c: b => b.u ? useGroup(b.u)[1] : '#c3c9cb' },
  now: { n: 'News', key: [['#ff8a4c', 'Towers approved or proposed']] },
  screen: { n: 'On screen' }
};
App.hide = []; App.wide = () => App.lens === 'all'; App.box = () => { const b = App.M.box; return [b[0], b[0] + b[2], b[1], b[1] + b[3]]; }; const hid = o => { App.hide.push(o); return o; };
App.LENS = LENS; App.useGroup = useGroup; App.USES = USES;

/* ---------- colours for buildings people will recognise ---------- */
const SKIN = { '0259026': '#6b3f35', '0291012': '#e6e4dd', '0290011': '#3d6660', '0290012': '#8a8f86', '0285006': '#dccfb6', '0295008': '#c79f72', '0297001': '#b59b7c', '0292001': '#d6bc98', '0288027': '#33506b', '0288007': '#a88a63', '0293009': '#ece8de', '0287009': '#eae4d6', '0287010': '#dfd3bf', '0291001': '#cfcabd', '0289005': '#eceae4', '0289004': '#d3cfca', '3708056': '#d4d6d3', '3708057': '#8d8676', '3719020': '#7fa1ad', '0283022': '#a9593d', '0297007': '#8a4331', '0283004A': '#a7664b', '0294001': '#e3dcc9', '3721003': '#d5cfc6', '3720008': '#8fb3ae', '3737030': '#8fb3ae', '3736114': '#8fb3ae' };
const STY = { '0288027': 2, '0290011': 2, '0289005': 1 };
const BRICK = ['#c9a98a', '#d8c6ab', '#b98f74', '#e2d6c2', '#a9674c', '#cdb99e', '#dcd5c8', '#c3937a', '#e6ddcd', '#b7a893', '#d6b79c'];
const POST = ['#cfcac1', '#bfc3c2', '#d8d5cd', '#a9adac', '#b8a999'];
const GLASS = ['#7c98a3', '#8ea9ae', '#6b8795', '#97adb0'];
const hash = n => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };

/* ---------- terrain ---------- */
let G; // the bay lies east of a line that runs down the waterfront from north to south
const inBay = (x, y) => { const S = App.M.shore; if (y >= S[0][1]) return x > S[0][0]; for (let i = 1; i < S.length; i++) if (y >= S[i][1]) { const a = S[i - 1], b = S[i]; return x > a[0] + (b[0] - a[0]) * (a[1] - y) / (a[1] - b[1]); } return x > S[S.length - 1][0]; };
// a list of numbers that grows in place; plain arrays run out of room at this size
class Grow { constructor(T = Float32Array, n = 4096) { this.a = new T(n); this.length = 0; } push(...v) { const n = this.length + v.length; if (n > this.a.length) { const b = new this.a.constructor(Math.max(n, this.a.length * 2)); b.set(this.a.subarray(0, this.length)); this.a = b; } this.a.set(v, this.length); this.length = n; } done() { return this.a.slice(0, this.length); } }
const nums = v => v instanceof Grow ? v.done() : v.length === undefined || Array.isArray(v) ? Float32Array.from(v) : v;
function gz(x, y) {
  if (App.green && App.green.gz) { const h = App.green.gz(x, y); if (h !== null) return h; }
  const fx = clamp((x - G.x0) / G.s, 0, G.nx - 1.001), fy = clamp((y - G.y0) / G.s, 0, G.ny - 1.001), i = fx | 0, j = fy | 0, u = fx - i, v = fy - j;
  const a = G.z[j * G.nx + i] / 10, b = G.z[j * G.nx + i + 1] / 10, c = G.z[(j + 1) * G.nx + i] / 10, e = G.z[(j + 1) * G.nx + i + 1] / 10;
  return u >= v ? a + (b - a) * u + (e - b) * v : a + (e - c) * u + (c - a) * v;
}
App.gz = gz;

/* ---------- route ---------- */
let RT = [];
function routeAt(d) {
  d = clamp(d, 0, App.M.len - .01); let i = 0; while (i < RT.length - 2 && RT[i + 1].d <= d) i++;
  const a = RT[i], b = RT[i + 1], t = (d - a.d) / (b.d - a.d); return [lerp(a.x, b.x, t), lerp(a.y, b.y, t)];
}
function dirAt(d) { const a = routeAt(Math.max(0, d - 7)), b = routeAt(Math.min(App.M.len, d + 13)); const x = b[0] - a[0], y = b[1] - a[1], l = Math.hypot(x, y) || 1; return [x / l, y / l]; }
App.routeAt = routeAt; App.dirAt = dirAt;

/* ---------- mesh builder ---------- */
const buf = { p: new Grow, n: new Grow, c: new Grow, w: new Grow, s: new Grow, id: new Grow(Int32Array) };
function tri(a, b, c, n, w, s, id) { for (let k = 0; k < 3; k++) { const q = [a, b, c][k]; buf.p.push(q[0], q[1], q[2]); buf.n.push(...n); buf.c.push(1, 1, 1); buf.w.push(...w[k]); buf.s.push(...s); buf.id.push(id); } }
// vertical or sloping wall between two ground points; style 0 masonry, 1 postwar, 2 glass, 3 tower fins, 4 blank
function wall(a, b, y0, y1, a2, b2, g, H, u0, len, st, seed, id, noStore, yb = y1) {
  const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy); if (l < .05) return; const n = [dy / l, 0, dx / l];
  const A = [a[0], y0, -a[1]], B = [b[0], y0, -b[1]], C = [b2[0], yb, -b2[1]], D = [a2[0], y1, -a2[1]], s = [st, seed, noStore ? 1 : 0];
  const wa = [u0, y0 - g, len, H], wb = [u0 + l, y0 - g, len, H], wc = [u0 + l, y1 - g, len, H], wd = [u0, y1 - g, len, H];
  tri(A, B, C, n, [wa, wb, wc], s, id); tri(A, C, D, n, [wa, wc, wd], s, id);
}
function cap(poly, y, id, seed) { const v = poly.map(p => new THREE.Vector2(p[0], p[1])); THREE.ShapeUtils.triangulateShape(v, []).forEach(f => tri(...f.map(i => [poly[i][0], y, -poly[i][1]]), [0, 1, 0], [[0, 0, 1, 1], [0, 0, 1, 1], [0, 0, 1, 1]], [-1, seed, 0], id)); }
const inPoly = (x, y, P) => { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const a = P[i], b = P[j]; if ((a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; };
const cen = P => { let x = 0, y = 0, a = 0; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const f = P[j][0] * P[i][1] - P[i][0] * P[j][1]; a += f; x += (P[j][0] + P[i][0]) * f; y += (P[j][1] + P[i][1]) * f; } return a ? [x / 3 / a, y / 3 / a] : P[0]; };
const pairs = f => { const o = []; for (let i = 0; i < f.length; i += 2) o.push([f[i] / 10, f[i + 1] / 10]); return o; };
const ccw = P => { let a = 0; P.forEach((p, i) => { const q = P[(i + 1) % P.length]; a += p[0] * q[1] - q[0] * p[1]; }); return a < 0 ? P.slice().reverse() : P; };
const scaleP = (P, c, k) => P.map(p => [c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k]);

// walls, roof levels and sloping roofs measured by the 2023 laser scan, per building row
App.shapes = async j => { const u = Uint8Array.from(atob(j.z), c => c.charCodeAt(0)), raw = new Uint8Array(await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()), n = j.n, a = new Int16Array(n); for (let i = 0; i < n; i++) a[i] = raw[i] | raw[n + i] << 8;
  const S = new Map(), flat = new Set(j.flat || []); let i = 0; const D = () => a[i++] / 10;
  while (i < n) { const o = { w: [], r: [], t: [] }, row = a[i++]; S.set(row, o);
    for (let k = a[i++]; k--;) o.w.push([D(), D(), D(), D(), D(), D(), a[i++]]);
    for (let k = a[i++]; k--;) { const y = D(), m = a[i++], V = [], R = []; for (let r = 0; r < m; r++) { const c = a[i++], q = []; for (let v = 0; v < c; v++) { const p = new THREE.Vector2(D(), D()); q.push(p); V.push(p.x, p.y); } R.push(q); } o.r.push([y, V, THREE.ShapeUtils.triangulateShape(R[0].slice(), R.slice(1).map(r => r.slice())).flat(), R.map(r => r.length)]); }
    for (let k = a[i++]; k--;) { const y0 = D(), V = []; for (let v = a[i++]; v--;) V.push([D(), D(), D()]); const F = a.subarray(i + 1, i + 1 + a[i] * 3); i += 1 + a[i] * 3; const E = a.subarray(i + 1, i + 1 + a[i] * 2); i += 1 + a[i] * 2; o.t.push({ y0, V, F, E, flat: flat.has(row * 10 + o.t.length) }); } }
  // the Ferry Building's clock tower is modelled by hand
  { const f = S.get(1835), c = [1177.3, 660.5], in_ = (x, y) => Math.hypot(x - c[0], y - c[1]) < 12; if (f) { f.w = f.w.filter(w => w[4] < 9 && !(w[5] > 30 && in_((w[0] + w[2]) / 2, (w[1] + w[3]) / 2))); f.r = [];
      // its roof is five long gables, taken from the scan's average cross-section
      const m = [1189.71, 670.24], u = [.5885, -.8085], v = [-.8085, -.5885], R = [[-30, 12], [-27.6, 12.2], [-27.4, 16.9], [-23, 17.8], [-19, 16.6], [-12.6, 19.4], [-10.9, 20.9], [-9.2, 19.6], [-4, 17.2], [-3.4, 19.2], [3.6, 21.8], [10.4, 19.1], [10.8, 17.3], [15.1, 18.3], [18.3, 17.1], [21, 17.2]], V = [], F = [], E = [], n = R.length; [-100.5, 100.5].forEach(k => R.forEach(([q, h]) => V.push([m[0] + u[0] * k + v[0] * q, m[1] + u[1] * k + v[1] * q, h]))); for (let i = 0; i < n - 1; i++) { F.push(i, i + 1, n + i + 1, i, n + i + 1, n + i); E.push(i, i + 1, n + i + 1, n + i); } f.t = [{ y0: 11, V, F, E }]; } }
  App.SH = S; App.gone = j.gone; return S; };
// hand each face of a sloping roof to f, and each strip of wall under its edge to e
function slope(m, f, e) { const W = v => [v[0], v[2], -v[1]], n = m.F.length, FN = [], at = new Map(); for (let k = 0; k < n; k += 3) { const A = [m.V[m.F[k]], m.V[m.F[k + 1]], m.V[m.F[k + 2]]].map(W), u = [0, 1, 2].map(i => A[1][i] - A[0][i]), v = [0, 1, 2].map(i => A[2][i] - A[0][i]), q = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...q) || 1, s = q[1] < 0 ? -1 : 1; FN.push([q.map(x => x * s / l), l, s, A]); for (let c = 0; c < 3; c++) { const i = m.F[k + c]; (at.get(i) || at.set(i, []).get(i)).push(k / 3); } }
  // faces that nearly line up share one smooth normal, so scan noise does not show as facets
  FN.forEach(([q, , s, A], t) => { const N = [0, 1, 2].map(c => { const o = [0, 0, 0]; at.get(m.F[t * 3 + c]).forEach(j => { const [r, l] = FN[j]; if (r[0] * q[0] + r[1] * q[1] + r[2] * q[2] > (m.flat ? .985 : .72)) for (let i = 0; i < 3; i++) o[i] += r[i] * l; }); const l = Math.hypot(...o) || 1; return o.map(x => x / l); }); f(s < 0 ? [A[0], A[2], A[1]] : A, q, s < 0 ? [N[0], N[2], N[1]] : N); });
  for (let k = 0; k < m.E.length; k += 2) { const a = m.V[m.E[k]], b = m.V[m.E[k + 1]]; if (Math.max(a[2], b[2]) > m.y0 + .15) e(a, b); } }
App.slope = slope;
function buildCity() {
  const cells = new Map(), K = 30, key = (x, y) => Math.floor(x / K) + ',' + Math.floor(y / K);
  App.B.forEach(b => { if (!b.P.length) return; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; b.P.forEach(p => { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }); for (let x = Math.floor(x0 / K); x <= Math.floor(x1 / K); x++) for (let y = Math.floor(y0 / K); y <= Math.floor(y1 / K); y++) { const k = x + ',' + y; (cells.get(k) || cells.set(k, []).get(k)).push(b); } });
  App.at = (x, y) => (cells.get(key(x, y)) || []).filter(b => inPoly(x, y, b.P));
  App.B.forEach(b => {
    const seed = hash(b.i + 1), top = b.g + b.h; b.v0 = buf.id.length;
    const st = STY[b.p] ?? (b.y && b.y < 1940 ? 0 : b.y && b.y < 1985 ? 1 : b.y ? 2 : b.h > 45 ? 1 + (seed > .5) : 0);
    b.skin = SKIN[b.p] || (st === 0 ? BRICK : st === 1 ? POST : GLASS)[Math.floor(seed * 97) % (st === 0 ? 11 : st === 1 ? 5 : 4)];
    const F = App.SH.get(b.i); if (F) {
      F.w.forEach(([x0, y0, x1, y1, z0, z1, nb]) => { const l = Math.hypot(x1 - x0, y1 - y0), nx = (y1 - y0) / l, ny = (x0 - x1) / l, g = gz((x0 + x1) / 2 + nx, (y0 + y1) / 2 + ny), p = [x0, y0], q = [x1, y1]; wall(p, q, z0 < -200 ? Math.min(b.g, g) - 5 : z0, z1, p, q, g, z1 - g, 0, l, nb && b.h < 45 || l < 2.4 ? 4 : st, seed, b.i, b.h < 9 && b.d < 0); });
      F.r.forEach(([y, V, T]) => { for (let k = 0; k < T.length; k += 3) tri(...[0, 1, 2].map(j => [V[T[k + j] * 2], y, -V[T[k + j] * 2 + 1]]), [0, 1, 0], [[0, 0, 1, 1], [0, 0, 1, 1], [0, 0, 1, 1]], [-1, seed, 0], b.i); });
      F.t.forEach(m => slope(m, (A, n) => tri(...A, n, [[0, 0, 1, 1], [0, 0, 1, 1], [0, 0, 1, 1]], [-1, seed, 0], b.i), (a, b_, n) => wall(a, b_, m.y0, a[2], a, b_, m.y0, 1, 0, 1, 4, seed, b.i, 1, b_[2])));
    }
    b.v1 = buf.id.length;
  });
  // Salesforce Tower: rounded square, tapering
  const M = App.M, f1 = routeAt(1650), f2 = routeAt(1780), ang = Math.atan2(f2[1] - f1[1], f2[0] - f1[0]); App.soma = ang;
  const ring = (c, r, a, k) => Array.from({ length: k }, (_, i) => { const t = i / k * Math.PI * 2, cs = Math.cos(t), sn = Math.sin(t), q = r / Math.pow(Math.pow(Math.abs(cs), 4.5) + Math.pow(Math.abs(sn), 4.5), 1 / 4.5); return [c[0] + (cs * Math.cos(a) - sn * Math.sin(a)) * q, c[1] + (cs * Math.sin(a) + sn * Math.cos(a)) * q]; });
  const extra = (n, h, skin, fn, y, v, q, a) => { const b = { i: App.B.length, n, h, g: 5, y, u: 'Office', v: v || 0, q: q || 0, s: 0, un: 0, sale: 0, a, p: '', side: '', d: -1, d1: -1, P: [], skin, hero: 1 }; b.v0 = buf.id.length; fn(b.i); b.v1 = buf.id.length; App.B.push(b); return b; };
  const stack = (P0, prof, H, st, id, seed, g) => { for (let k = 0; k < prof.length - 1; k++) { const [t0, w0] = prof[k], [t1, w1] = prof[k + 1], c = cen(P0), A = scaleP(P0, c, w0), B = scaleP(P0, c, w1); let u = 0, tot = 0; A.forEach((p, i) => { const q = A[(i + 1) % A.length]; tot += Math.hypot(q[0] - p[0], q[1] - p[1]); }); A.forEach((p, i) => { const j = (i + 1) % A.length; wall(p, A[j], g + t0 * H, g + t1 * H, B[i], B[j], g, H, u, tot, st, seed, id, 1); u += Math.hypot(A[j][0] - p[0], A[j][1] - p[1]); }); if (k === prof.length - 2) cap(B, g + t1 * H, id, seed); } };
  // the same measured outlines as the detailed towers
  const loft = (zs, f, g, H, st, id, seed) => { zs.slice(1).forEach((z1, j) => { const z0 = zs[j], A = f(z0), B = f(z1); let u = 0, tot = 0; A.forEach((p, i) => { const q = A[(i + 1) % A.length]; tot += Math.hypot(q[0] - p[0], q[1] - p[1]); }); A.forEach((p, i) => { const k = (i + 1) % A.length; wall(p, A[k], z0, z1, B[i], B[k], g, H, u, tot, st, seed, id, 1); u += Math.hypot(A[k][0] - p[0], A[k][1] - p[1]); }); }); cap(f(zs[zs.length - 1]), zs[zs.length - 1], id, seed); };
  M.sft = TW.sf.c; extra('Salesforce Tower', 326.6, '#b9c9cf', id => loft([1, 140, 180, 204, 228, 252, 270, 285, 295, 305, 315, 325, 331.6], z => Array.from({ length: 40 }, (_, i) => TW.sfp(i * 9, z)), 5, 326, 3, id, .5), 2018, 1950055492, 1420430, '415 Mission St').C = TW.sf.c;
  const tp = M.tap = TW.tp.c, tq = h => [[-h, -h], [h, -h], [h, h], [-h, h]].map(p => TW.tpp(...p));
  extra('Transamerica Pyramid', 260, '#e9e4da', id => { const g = gz(...tp); loft([g - 1, 212, 264], z => tq(TW.tph(z)), g, 260, 1, id, .3); [-1, 1].forEach(s => loft([130, 209.5], () => ccw([[s * 2, -3.7], [s * 13.6, -3.7], [s * 13.6, 3.9], [s * 2, 3.9]].map(p => TW.tpp(...p))), g, 260, 4, id, .3)); }, 1972, 0, 0, '600 Montgomery St').C = tp;
  extra('181 Fremont', 245, '#7f9ca8', id => loft([1, 55, 80, 115, 135, 155, 195, 232], z => [0, 1, 2, 3].map(k => TW.f1p(k, z)), 5, 227, 2, id, .7), 2018, 0, 0, '181 Fremont St').C = TW.f1.c;
}

function facadeMaterial(U) {
  const m = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, U);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aW;attribute vec3 aS;varying vec4 vW;flat varying vec3 vS;flat varying vec2 vD;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=aW;vS=aS;vD=aW.zw;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec4 vW;flat varying vec3 vS;flat varying vec2 vD;uniform float uLens,uNight,uT;vec3 gGlow;
float h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float bnd(float a,float b,float x,float w){return smoothstep(a-w,a+w,x)*(1.-smoothstep(b-w,b+w,x));}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
gGlow=vec3(0.);
if(vS.x<-.5){diffuseColor.rgb=mix(mix(diffuseColor.rgb,vec3(.62,.62,.6),.55),diffuseColor.rgb,uLens);}
else{
 float u=vW.x,v=vW.y,L=vD.x,H=vD.y,seed=vS.y,st=vS.x;vec3 base=diffuseColor.rgb;
 float gf=vS.z>.5?0.:4.6;
 if(st>3.5){float br=h2(floor(vec2(u*.7+floor(v*1.6)*.5,v*1.6)));base*=.86+.06*br*(1.-smoothstep(.2,.8,fwidth(v)*1.6));}
 else{
  float bw=st<.5?2.75:st<1.5?3.1:st<2.5?1.7:1.55,fh=st<.5?3.6:st<2.5?3.9:4.6;
  float n=max(1.,floor(L/bw)),cu=u/L*n,iu=floor(cu),fu=fract(cu);
  float topm=st<.5?1.5:.7,nv=max(1.,floor((H-gf-topm)/fh)),cv=(v-gf)/max(.5,H-gf-topm)*nv,iv=floor(cv),fv=fract(cv);
  float du=fwidth(cu),dv=fwidth(cv),far=smoothstep(.45,1.1,max(du,dv));
  float x0=st<.5?.24:st<1.5?.06:.05,x1=st<.5?.76:st<1.5?.94:.95,y0=st<.5?.22:st<1.5?.32:st<2.5?.1:.2,y1=st<.5?.8:st<1.5?.86:st<2.5?.96:.98;
  if(st<.5&&seed>.55&&mod(iu,3.)<1.){x0=.12;x1=.88;}
  float w=bnd(x0,x1,fu,du)*bnd(y0,y1,fv,dv);w=mix(w,(x1-x0)*(y1-y0),far);
  float inside=step(gf,v)*step(v,H-topm);w*=inside;
  float r=h2(vec2(iu+seed*91.,iv+seed*37.));r=mix(r,.5,far);
  vec3 gl=mix(vec3(.17,.23,.28),vec3(.52,.63,.7),r*.55+.25*clamp(v/90.,0.,1.));
  if(st>1.5)gl=mix(gl,base,.42);
  if(st>2.5){gl=mix(gl,vec3(.66,.75,.8),.35);}
  float frame=(bnd(x0-.07,x1+.07,fu,du)*bnd(y0-.09,y1+.05,fv,dv)-bnd(x0,x1,fu,du)*bnd(y0,y1,fv,dv))*inside*(1.-far);
  base*=1.-.05*h2(vec2(seed,iv))*(1.-far);
  if(st<.5)base=mix(base,base*1.16,frame*.8);
  if(st<.5&&seed>.38&&L>8.&&L<34.&&abs(iu-floor(n*.5))<.6&&v>gf+1.&&v<H-3.){
   float plat=bnd(0.,.05,fv,dv)+.6*bnd(.2,.225,fv,dv)+.5*bnd(-.04,.04,fract(cu*7.),fwidth(cu*7.))*step(fv,.22)+.8*bnd(-.035,.035,fv-fu*.95-.03,dv+du);
   base=mix(base,vec3(.12),clamp(plat,0.,1.)*.8*(1.-far));gl=mix(gl,vec3(.1),clamp(plat,0.,1.)*.7*(1.-far));}
  vec3 col=mix(base,gl,w*mix(.92,.3,uLens));
  if(st<.5&&v>H-1.5){float k=(v-(H-1.5))/1.5;col=base*(k<.2?.62:k<.8?1.1:.92);}
  float p=st<.5?.36:.3;float lit=step(1.-p,h2(vec2(iu*1.7+seed*13.,iv*2.3+seed*71.)));lit=mix(lit,p,far);
  gGlow+=w*lit*vec3(1.,.74,.42)*(.55+.45*r);
  if(v<gf){float m=max(1.,floor(L/4.8)),cs=u/L*m,fs=fract(cs),ds=fwidth(cs),dh=fwidth(v);
   float sh=bnd(.07,.93,fs,ds)*bnd(.45,3.3,v,dh);float sg=bnd(3.45,4.25,v,dh)*bnd(.05,.95,fs,ds);float q=h2(vec2(floor(cs)+3.,seed*53.));
   vec3 aw=q<.25?vec3(.12,.27,.22):q<.45?vec3(.42,.12,.12):q<.62?vec3(.13,.2,.34):q<.78?vec3(.72,.55,.2):vec3(.2);
   vec3 g2=mix(base*.9,vec3(.14,.18,.2)+.12*q,sh*mix(.95,.35,uLens));g2=mix(g2,aw,sg*(q>.35?.9:0.)*(1.-uLens));col=mix(g2,base*.7,smoothstep(.4,1.2,ds));
   gGlow+=(sh*(q>.3?1.:.15)*vec3(1.,.8,.55)*.8+sg*aw*.8)*(1.-smoothstep(.4,1.2,ds));}
  if(st>2.5&&v>H*.9){vec3 dn=.5+.5*cos(vec3(0.,1.6,3.6)+u*.09+uT*.35+v*.05);gGlow+=dn*.9;}
  base=col;}
 base*=mix(.74,1.,smoothstep(0.,14.,v));
 gGlow+=base*vec3(1.,.66,.36)*.42*(1.-smoothstep(0.,16.,v));
 diffuseColor.rgb=base;}`)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=gGlow*uNight*(1.-.5*uLens);');
  };
  return m;
}

// ground and water dissolve into the haze where the city data ends
function hazy(m, x0, x1, y0, y1, w) { m.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vG;').replace('#include <fog_vertex>', '#include <fog_vertex>\nvG=(modelMatrix*vec4(transformed,1.)).xz;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vG;').replace('#include <dithering_fragment>', `vec2 hz=max(abs(vec2(vG.x,-vG.y)-vec2(${((x0 + x1) / 2).toFixed(1)},${((y0 + y1) / 2).toFixed(1)}))-vec2(${((x1 - x0) / 2).toFixed(1)},${((y1 - y0) / 2).toFixed(1)}),0.);gl_FragColor.rgb=mix(gl_FragColor.rgb,fogColor,smoothstep(0.,${w.toFixed(1)},length(hz)));`); }; m.customProgramCacheKey = () => 'hz' + w + x1; return m; }
/* ---------- scene assembly ---------- */
let ren, scene, cam, sun, hemi, sky, city, U = { uLens: { value: 0 }, uNight: { value: 0 }, uT: { value: 0 } }, hist, ghosts, lamps, bus = [], cable = [], signs = [], water, labels = [], focus = new THREE.Vector3(), low;
const V = (x, y, h = 0) => new THREE.Vector3(x, h, -y);
const mat = (c, o = {}) => new THREE.MeshLambertMaterial({ color: c, ...o });

function ribbon(lines, w, off, step, out) { // flat strips draped over the ground
  lines.forEach(L => { let pr = null; for (let i = 0; i < L.length - 1; i++) { const [ax, ay] = L[i], [bx, by] = L[i + 1], l = Math.hypot(bx - ax, by - ay), n = Math.max(1, Math.ceil(l / step)), nx = -(by - ay) / l, ny = (bx - ax) / l; for (let k = 0; k <= n; k++) { const x = lerp(ax, bx, k / n), y = lerp(ay, by, k / n), cur = [-1, 0, 1].map(s => { const X = x + nx * w / 2 * s, Y = y + ny * w / 2 * s; return [X, gz(X, Y) + off, -Y]; }); if (pr) for (let s = 0; s < 2; s++) out.push(...pr[s], ...pr[s + 1], ...cur[s + 1], ...pr[s], ...cur[s + 1], ...cur[s]); pr = cur; } } }); return out;
}
const rim = k => { const [a, b, c, d] = App.box(); return [a + k, b - k, c + k, d - k]; };
function flat(arr, color, po, extra) { arr = nums(arr); for (let i = 0; i < arr.length; i += 9) { if ((arr[i + 5] - arr[i + 2]) * (arr[i + 6] - arr[i]) - (arr[i + 3] - arr[i]) * (arr[i + 8] - arr[i + 2]) < 0) for (let k = 0; k < 3; k++) { const t = arr[i + 3 + k]; arr[i + 3 + k] = arr[i + 6 + k]; arr[i + 6 + k] = t; } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(arr, 3)); g.setAttribute('normal', new THREE.BufferAttribute(arr.map((_, i) => i % 3 === 1 ? 1 : 0), 3)); const m = new THREE.Mesh(g, hazy(mat(color, { side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -po, polygonOffsetUnits: -po * 2, ...extra }), ...rim(120), 420)); m.receiveShadow = true; return m; }
function box(w, h, d, c, x, y, z, ry = 0, o) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat(c, o)); m.position.set(x, y, z); m.rotation.y = ry; m.castShadow = true; return m; }
function merge(list) { const g = new THREE.BufferGeometry(), p = [], n = [], c = [], col = new THREE.Color(); list.forEach(([q, hex, x, y, z]) => { const t = q.index ? q.toNonIndexed() : q; t.translate(x, y, z); col.set(hex); p.push(...t.attributes.position.array); n.push(...t.attributes.normal.array); for (let i = 0; i < t.attributes.position.count; i++) c.push(col.r, col.g, col.b); }); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); return g; }
function inst(geo, list, colors, o = {}) { const m = new THREE.InstancedMesh(geo, new THREE.MeshLambertMaterial({ vertexColors: true, ...o }), list.length), M4 = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), c = new THREE.Color(); list.forEach((t, i) => { M4.compose(new THREE.Vector3(t[0], t[1], t[2]), q.setFromAxisAngle(up, t[3] || 0), new THREE.Vector3(t[4] || 1, t[5] || t[4] || 1, t[4] || 1)); m.setMatrixAt(i, M4); if (colors) m.setColorAt(i, c.set(colors[i])); }); m.castShadow = true; scene.add(m); return m; }

function buildScene() {
  const M = App.M, cv = document.createElement('canvas'); low = innerWidth < 700; const stage = $('#stage'); stage.prepend(cv);
  ren = new THREE.WebGLRenderer({ canvas: cv, antialias: true, powerPreference: 'high-performance' }); ren.setPixelRatio(Math.min(devicePixelRatio, low ? 1.5 : 2));
  ren.toneMapping = THREE.ACESFilmicToneMapping; ren.shadowMap.enabled = !low; ren.shadowMap.type = THREE.PCFSoftShadowMap; ren.shadowMap.autoUpdate = false;
  scene = new THREE.Scene(); scene.fog = new THREE.Fog('#dfe5e3', 700, 3300); cam = new THREE.PerspectiveCamera(50, 1, .4, 40000);
  hemi = new THREE.HemisphereLight('#dbeaf5', '#d2c3ae', 2.35); scene.add(hemi); sun = new THREE.DirectionalLight('#fff0d8', 2.7); sun.castShadow = !low; sun.shadow.mapSize.set(4096, 4096); Object.assign(sun.shadow.camera, { left: -330, right: 330, top: 330, bottom: -330, near: 10, far: 1500 }); sun.shadow.bias = -.0006; sun.shadow.normalBias = .5; scene.add(sun, sun.target);
  sky = new THREE.Mesh(new THREE.SphereGeometry(6000, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { a: { value: new THREE.Color('#5d9cc6') }, b: { value: new THREE.Color('#dfe5e3') }, c: { value: new THREE.Color('#cfdde3') } }, vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec3 p;uniform vec3 a,b,c;void main(){float h=max(p.y,0.);vec3 k=mix(b,c,smoothstep(.03,.16,h));k=mix(k,a,smoothstep(.06,.7,h));gl_FragColor=vec4(k,1.);\n#include <colorspace_fragment>\n}' })); scene.add(hid(sky));

  // ground and bay
  { const p = [], ix = []; const NX = G.nx + 2, NY = G.ny + 2; for (let J = 0; J < NY; J++) for (let I = 0; I < NX; I++) { const i = clamp(I - 1, 0, G.nx - 1), j = clamp(J - 1, 0, G.ny - 1), x = G.x0 + i * G.s + (I ? I === NX - 1 ? 260 : 0 : -4200), y = G.y0 + j * G.s + (J ? J === NY - 1 ? 1000 : 0 : -4200); p.push(x, inBay(x, y) ? -6 : G.z[j * G.nx + i] / 10, -y); } for (let j = 0; j < NY - 1; j++) for (let i = 0; i < NX - 1; i++) { const a = j * NX + i, b = a + 1, c = a + NX, e = c + 1; ix.push(a, b, e, a, e, c); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); g.computeVertexNormals(); const m = new THREE.Mesh(g, hazy(mat('#c9c6bf', { side: THREE.DoubleSide }), ...rim(120), 420)); m.receiveShadow = true; scene.add(hid(m)); App.ground = m;
    water = new THREE.Mesh(new THREE.PlaneGeometry(12000, 12000), hazy(new THREE.MeshPhongMaterial({ color: '#4d8ca3', shininess: 60, specular: '#99aaaa' }), ...rim(0), 1500)); water.rotation.x = -Math.PI / 2; water.position.set(3000, -.4, 0); scene.add(water); }
  // streets
  const isR = s => ['Sutter Street', 'Market Street', '1st Street'].includes(s.n);
  const road = new Grow; M.streets.forEach(s => s.w && ribbon([s.P], s.w, .14, 8, road)); scene.add(hid(flat(road, '#7f8485', 1)));
  M.parks.forEach(k => { const P = ccw(pairs(k.p)), a = []; THREE.ShapeUtils.triangulateShape(P.map(p => new THREE.Vector2(...p)), []).forEach(f => f.forEach(i => a.push(P[i][0], gz(...P[i]) + .4, -P[i][1]))); scene.add(hid(flat(a, '#7fa06a', 2))); });
  const rail = new Grow; M.rails.forEach(r => ribbon([pairs(r)], .35, .24, 8, rail)); scene.add(hid(flat(rail, '#3b4042', 3)));
  { const dash = [], zeb = []; for (let d = 6; d < 1790; d += 9) { const X = [137, 284, 430, 576, 723, 869, 1007, 1145, 1292, 1437, 1593, 1801]; if (X.some(x => Math.abs(x - d) < 14)) continue; ribbon([[routeAt(d), routeAt(d + 3)]], .16, .26, 3, dash); }
    [0, 137, 284, 430, 576, 723, 869, 1007, 1145, 1292].forEach(x => [-9.5, 9.5].forEach(o => { const c = routeAt(clamp(x + o, 1, 1430)), t = dirAt(clamp(x + o, 14, 1420)); for (let k = -5; k <= 5; k += 1.25) { const px = c[0] - t[1] * k, py = c[1] + t[0] * k; ribbon([[[px - t[0] * 1.6, py - t[1] * 1.6], [px + t[0] * 1.6, py + t[1] * 1.6]]], .6, .27, 4, zeb); } })); scene.add(hid(flat(dash.concat(zeb), '#f3f0e6', 4))); }
  // the route itself
  { const L = []; for (let d = 0; d <= M.len; d += 4) L.push(routeAt(d)); App.line = new THREE.Group(); [7, 15].forEach(wd => { const r = ribbon([L], wd, .6, 4, []), q = new THREE.Group(); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(r, 3)); const a = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: '#e0481b', side: THREE.DoubleSide, toneMapped: false, fog: false, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -12 })), b = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: '#ff6a3a', side: THREE.DoubleSide, transparent: true, opacity: .62, depthTest: false, depthWrite: false, toneMapped: false, fog: false })); b.renderOrder = 5; q.add(a, b); App.line.add(q); }); scene.add(App.line);
    const dg = new THREE.CircleGeometry(.42, 14), D = []; dg.rotateX(-Math.PI / 2); for (let d = 0; d < M.len; d += 3.2) { const p = routeAt(d); D.push([p[0], gz(...p) + .34, -p[1]]); } App.dots = new THREE.InstancedMesh(dg, new THREE.MeshBasicMaterial({ color: '#e0481b', toneMapped: false, polygonOffset: true, polygonOffsetFactor: -6, polygonOffsetUnits: -12 }), D.length); const m4 = new THREE.Matrix4(); D.forEach((q, i) => App.dots.setMatrixAt(i, m4.makeTranslation(...q))); scene.add(App.dots);
    App.me = new THREE.Mesh(new THREE.ConeGeometry(9, 24, 20), new THREE.MeshBasicMaterial({ color: '#152028', depthTest: false, transparent: true, toneMapped: false, fog: false })); App.me.rotation.x = Math.PI; App.me.renderOrder = 6; scene.add(App.me); }

  buildCity();
  { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(buf.p.done(), 3)); g.setAttribute('normal', new THREE.BufferAttribute(buf.n.done(), 3)); g.setAttribute('color', new THREE.BufferAttribute(buf.c.done(), 3)); g.setAttribute('aW', new THREE.BufferAttribute(buf.w.done(), 4)); g.setAttribute('aS', new THREE.BufferAttribute(buf.s.done(), 3)); App.ids = buf.id.done(); city = new THREE.Mesh(g, facadeMaterial(U)); city.castShadow = city.receiveShadow = true; scene.add(hid(city)); Object.keys(buf).forEach(k => buf[k] = null); }

  // Transit Center: a raised deck with a garden, spanning First Street
  { const P = ccw(pairs(M.transit)), a = [], r = [], uv = []; P.forEach((p, i) => { const q = P[(i + 1) % P.length], A = [p[0], 13, -p[1]], B = [q[0], 13, -q[1]], C = [q[0], 26, -q[1]], D = [p[0], 26, -p[1]]; a.push(...A, ...B, ...C, ...A, ...C, ...D); const l = Math.hypot(q[0] - p[0], q[1] - p[1]) / 13; uv.push(0, 0, l, 0, l, 1, 0, 0, l, 1, 0, 1); }); THREE.ShapeUtils.triangulateShape(P.map(p => new THREE.Vector2(...p)), []).forEach(f => { f.forEach(i => r.push(P[i][0], 26, -P[i][1])); f.forEach(i => { a.push(P[i][0], 13, -P[i][1]); uv.push(P[i][0] / 13, P[i][1] / 13); }); }); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(a, 3)); g.computeVertexNormals(); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); const c2 = document.createElement('canvas'); c2.width = c2.height = 256; { const x = c2.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, 256, 256); x.fillStyle = '#b4bfc1'; for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 5; k++) { const an = k * Math.PI * .4 + i + j; x.beginPath(); x.ellipse(32 + i * 64 + Math.cos(an) * 15, 32 + j * 64 + Math.sin(an) * 15, 12, 6, an, 0, 7); x.fill(); } } const tx = new THREE.CanvasTexture(c2); tx.wrapS = tx.wrapT = THREE.RepeatWrapping; tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8;
    const m = App.tc = new THREE.Mesh(g, mat('#f4f6f4', { map: tx, side: THREE.DoubleSide, emissive: '#ffe2b8', emissiveIntensity: 0 })); m.castShadow = true; scene.add(m, hid(flat(r, '#6f9a58', 0)));
    const c = cen(P), t = [], col = [], leg = [], ax = [-Math.sin(App.soma), Math.cos(App.soma)]; for (let i = 0; i < 260; i++) { const x = c[0] + (hash(i) - .5) * 420, y = c[1] + (hash(i + 500) - .5) * 420; if (inPoly(x, y, P)) { t.push([x, 26, -y, 0, .55 + hash(i + 9) * .5]); col.push(['#5f8a4a', '#77a35a', '#4e7a48'][i % 3]); } } App.pt = [t, col];
    for (let k = -210; k <= 210; k += 17) [-19, 19].forEach(o => { const x = c[0] + ax[0] * k + Math.cos(App.soma) * o, y = c[1] + ax[1] * k + Math.sin(App.soma) * o; if (Math.min(...RT.map((q, i) => i ? segD(x, y, RT[i - 1], q) : 99)) > 8 && inPoly(x, y, P)) leg.push([x, 9, -y]); }); inst(merge([[new THREE.CylinderGeometry(.6, .6, 9, 8), '#dfe3e0', 0, 0, 0]]), leg); }
  // the pit at 50 First
  { const P = ccw(pairs(M.pit)), c = cen(P), a = [], y = gz(...c) + .5; THREE.ShapeUtils.triangulateShape(P.map(p => new THREE.Vector2(...p)), []).forEach(f => f.forEach(i => a.push(P[i][0], y, -P[i][1]))); scene.add(flat(a, '#8a7458', 3)); P.forEach((p, i) => { const q = P[(i + 1) % P.length], l = Math.hypot(q[0] - p[0], q[1] - p[1]); scene.add(box(l, 2.6, .2, '#2f6a4e', (p[0] + q[0]) / 2, y + 1.2, -(p[1] + q[1]) / 2, Math.atan2(q[1] - p[1], q[0] - p[0]))); }); App.pitC = c; for (let i = 0; i < 9; i++) scene.add(box(.7, 4 + hash(i) * 3, .7, '#9aa0a0', c[0] + (hash(i + 3) - .5) * 36, y + 2, -(c[1] + (hash(i + 8) - .5) * 36))); }
  // trees, lamps, cars
  { const T = merge([[new THREE.CylinderGeometry(.16, .24, 4, 6), '#6b5a48', 0, 2, 0], ...Array.from({ length: 4 }, (_, i) => { const a = i * 2.1, r = i ? .95 : 0; return [new THREE.IcosahedronGeometry(i ? 1.45 : 1.9, i > 1 ? 0 : 1), ['#ffffff', '#e4eadf', '#f4f6ee'][i % 3], Math.cos(a) * r, 4.6 + (i * .73 % 2.6), Math.sin(a) * r]; })]), L = [], C = []; M.trees.forEach((t, i) => { const x = t[0] / 10, y = t[1] / 10; L.push([x, gz(x, y), -y, hash(i) * 6, t[2] === 1 ? 1.25 : .85 + hash(i + 40) * .3]); C.push(t[2] === 1 ? ['#8fae5c', '#9db866', '#84a556'][i % 3] : ['#4d7a49', '#5b8a50', '#466f45'][i % 3]); }); hid(inst(T, L.concat(App.pt[0]), C.concat(App.pt[1])));
    const lg = merge([[new THREE.CylinderGeometry(.12, .3, 8.6, 8), '#b08a3a', 0, 4.3, 0], [new THREE.BoxGeometry(1.9, .12, .12), '#b08a3a', 0, 7.8, 0]]), gl = merge([[new THREE.SphereGeometry(.36, 10, 8), '#fff', -.9, 8.2, 0], [new THREE.SphereGeometry(.36, 10, 8), '#fff', .9, 8.2, 0], [new THREE.SphereGeometry(.42, 10, 8), '#fff', 0, 9.1, 0]]), LL = []; const a = routeAt(1455), b = routeAt(1590), l = Math.hypot(b[0] - a[0], b[1] - a[1]), t = [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; for (let k = -330; k < 620; k += 32) [-13.5, 13.5].forEach(o => { const x = a[0] + t[0] * k - t[1] * o, y = a[1] + t[1] * k + t[0] * o; if (!inBay(x, y)) LL.push([x, gz(x, y), -y, Math.atan2(t[1], t[0])]); }); hid(inst(lg, LL)); lamps = hid(inst(gl, LL, null, { emissive: '#ffdf9a', emissiveIntensity: .25 }));
    const cg = merge([[new THREE.BoxGeometry(4.3, .62, 1.75), '#ffffff', 0, .78, 0], [new THREE.BoxGeometry(2.5, .5, 1.5), '#8fa3ad', -.15, 1.32, 0], [new THREE.BoxGeometry(1.9, .1, 1.42), '#ffffff', -.15, 1.6, 0], ...[-1.35, 1.35].flatMap(o => [-.82, .82].map(k => { const w = new THREE.CylinderGeometry(.34, .34, .2, 12); w.rotateX(Math.PI / 2); return [w, '#3a3a3a', o, .34, k]; }))]), CL = [], CC = []; for (let d = 14; d < 1425; d += 6.4) { if ([0, 137, 284, 430, 576, 723, 869, 1007, 1145, 1292, 1437].some(x => Math.abs(x - d) < 15)) continue;[-5.1, 5.1].forEach((o, k) => { if (hash(d * 3 + k) < .42) return; const p = routeAt(d), t = dirAt(d), x = p[0] - t[1] * o, y = p[1] + t[0] * o; CL.push([x, gz(x, y) + .1, -y, Math.atan2(t[1], t[0]) + Math.PI]); CC.push(['#d9dcdc', '#2d3336', '#8d9498', '#f1f1ee', '#5c6b78', '#7c2f28', '#33506b'][Math.floor(hash(d + k * 9) * 7)]); }); } hid(inst(cg, CL, CC)); }
  // transit in motion: the 2 Sutter bus and Powell cable cars
  { const mk = () => { const g = new THREE.Group(); g.add(box(12, 2.5, 2.5, '#d8dbd9', 0, 1.9, 0), box(12.05, .7, 2.55, '#b3262b', 0, .95, 0), box(11.4, .95, 2.56, '#2b3438', 0, 2.35, 0), box(3.4, .4, 2, '#c8ccca', 1, 3.3, 0)); scene.add(g); return g; }; bus = [{ g: mk(), d: 900 }, { g: mk(), d: 260 }];
    const pw = M.streets.filter(s => s.n === 'Powell Street').map(s => s.P).flat().filter(p => Math.abs(p[1]) < 500).sort((a, b) => a[1] - b[1]); if (pw.length > 2) { const cc = () => { const g = new THREE.Group(); g.add(box(8, 1, 2.3, '#7a1f1f', 0, 1, 0), box(4.4, 1.25, 2.1, '#caa055', 1.4, 2.1, 0), box(8.3, .22, 2.5, '#efe6d0', 0, 2.95, 0), box(5, .3, 1.3, '#efe6d0', 0, 3.2, 0), box(3, .5, 2.2, '#4b2b1c', -2.4, 1.7, 0)); scene.add(g); return g; }; const lo = pw[0], hi = pw[pw.length - 1]; cable = [{ g: cc(), t: .3, v: 1, o: 1.7 }, { g: cc(), t: .62, v: -1, o: -1.7 }].map(c => ({ ...c, a: [-142 - (hi[1] - lo[1]) * 0 + 10.5, -190], b: [-156, 190] })); const near = y => pw.reduce((m, p) => Math.abs(p[1] - y) < Math.abs(m[1] - y) ? p : m); const A = near(-190), B = near(190); cable.forEach(c => { c.a = A; c.b = B; }); } }
  // monuments
  { const m = [684, 198], y = gz(...m); scene.add(box(5.5, .8, 5.5, '#b7b2a6', m[0], y + .5, -m[1], .6), box(3.6, 2.2, 3, '#c4bfb2', m[0], y + 1.9, -m[1], .6)); for (let i = 0; i < 5; i++) { const b = box(.55, 1.9, .5, '#3a3f38', m[0] + (hash(i) - .5) * 2, y + 3.9 + hash(i + 5), -m[1] + (hash(i + 2) - .5) * 1.6, i); b.rotation.z = (hash(i + 7) - .5) * .9; scene.add(b); } const w = new THREE.Mesh(new THREE.TorusGeometry(1, .22, 8, 20), mat('#343a34')); w.position.set(m[0] + .6, y + 4.1, -m[1]); scene.add(w);
    const g = [127, 133], gy = gz(...g), ga = Math.atan2(routeAt(1000)[1] - routeAt(200)[1], routeAt(1000)[0] - routeAt(200)[0]);[[-4.6, 3.4, 4], [4.6, 3.4, 4], [0, 5.2, 5]].forEach(([o, h, w]) => { const x = g[0] + Math.cos(ga) * o, y = g[1] + Math.sin(ga) * o; const r = new THREE.Mesh(new THREE.ConeGeometry(w * .75, 1.5, 4), mat('#2f8f74')); r.rotation.y = ga + Math.PI / 4; r.scale.set(1, 1, .6); r.position.set(x, gy + h + 1, -y); scene.add(r); });[-7, -2.4, 2.4, 7].forEach(o => scene.add(box(.7, 4, .7, '#d9d4c6', g[0] + Math.cos(ga) * o, gy + 2, -(g[1] + Math.sin(ga) * o))));
    const bg = App.B.find(b => b.p === '0295008'); if (bg) { const s = new THREE.Shape(); for (let i = 0; i < 10; i++) { const r = i % 2 ? 1.6 : 4, a = i * Math.PI / 5 + Math.PI / 2; s[i ? 'lineTo' : 'moveTo'](Math.cos(a) * r, Math.sin(a) * r); } const e = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: .8, bevelEnabled: false }), mat('#d9ab45', { emissive: '#d9ab45', emissiveIntensity: .35 })); const c = cen(bg.P); e.position.set(c[0], bg.g + bg.h + 24, -c[1]); App.star = e; const top = box(16, 16, 14, '#c79f72', c[0], bg.g + bg.h + 8, -c[1], ga); scene.add(e, hid(top)); }
    // Ferry Building
    const f = [1177.3, 660.5], fa = Math.atan2(-36, 27); scene.add(hid(box(11.2, 41, 11.2, '#d9d4c7', f[0], 27, -f[1], fa)), hid(box(9.2, 8, 9.2, '#e4dfd3', f[0], 51.5, -f[1], fa)), hid(box(7, 6.5, 7, '#d9d4c7', f[0], 58.7, -f[1], fa))); const sp = new THREE.Mesh(new THREE.ConeGeometry(3.4, 12, 12), mat('#8b8f88')); sp.position.set(f[0], 68, -f[1]); scene.add(hid(sp));
    // Bay Bridge, west span
    const p0 = [1500, -205], p1 = [3450, 2130], pts = []; for (let k = 0; k <= 80; k++) { const t = k / 80, s = (t * 4) % 1, seg = Math.floor(t * 4); pts.push(new THREE.Vector3(lerp(p0[0], p1[0], t), 62 + 88 * Math.pow(Math.abs(s - .5) * 2, 2), -lerp(p0[1], p1[1], t))); } const br = Math.atan2(p1[1] - p0[1], p1[0] - p0[0]), lm = new THREE.LineBasicMaterial({ color: '#8b999d' }); scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), lm), box(Math.hypot(p1[0] - p0[0], p1[1] - p0[1]), 6, 16, '#8b999d', (p0[0] + p1[0]) / 2, 58, -(p0[1] + p1[1]) / 2, br)); for (let k = 0; k <= 4; k++) scene.add(box(5, 152, 14, '#93a1a5', lerp(p0[0], p1[0], k / 4), 76, -lerp(p0[1], p1[1], k / 4), br)); }
  // 1848 water, drawn through the two markers
  { const S = [[308, 667], [430, 520], [560, 345], [640, 245], [679, 198], [690, 158], [770, 118], [885, 62], [1000, 12], [1070, -34], [1210, -110], [1400, -190], [1556, -262], [1556, 856], [308, 856]], a = []; const v = S.map(p => new THREE.Vector2(...p)); THREE.ShapeUtils.triangulateShape(v, []).forEach(f => f.forEach(i => a.push(S[i][0], 6.7, -S[i][1]))); hist = new THREE.Group(); const w = flat(a, '#2d8fb5', 0, { transparent: true, opacity: .74, emissive: '#1d5f7c', emissiveIntensity: .35 }); hist.add(w); const l = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(S.slice(0, 13).map(p => V(p[0], p[1], 7.2))), 120, 1.1, 6), new THREE.MeshBasicMaterial({ color: '#f2fbff' })); hist.add(l);
    for (let i = 0; i < 16; i++) { const x = 740 + hash(i) * 380, y = 200 + hash(i + 20) * 420, g = new THREE.Group(), a = hash(i + 4) * 6; g.add(box(16, 2.4, 4.2, '#4a3423', 0, 1.2, 0)); [-4.5, 0, 4.5].forEach(o => { g.add(box(.3, 14, .3, '#5b4634', o, 8, 0), box(.2, .2, 5, '#5b4634', o, 11, 0)); }); g.position.set(x, 6.4, -y); g.rotation.y = a; hist.add(g); } hist.visible = false; scene.add(hist); }
  // towers that do not exist yet
  { ghosts = new THREE.Group(); const gm = new THREE.MeshBasicMaterial({ color: '#ff8a4c', transparent: true, opacity: .34, depthWrite: false }), em = new THREE.LineBasicMaterial({ color: '#ffd9c2' }); App.places.filter(p => p.ghost).forEach(p => { let P, c; if (p.id === 'fifty') { P = ccw(pairs(App.M.pit)); c = cen(P); P = scaleP(P, c, .72); } else { const b = App.B.find(b => b.p === p.at && b.P.length); P = b ? b.P : ccw(pairs(App.M.box0 || [])); if (!b) return; c = cen(P); if (p.id === 'firstmission') P = scaleP(P, c, 1.35); } const s = new THREE.Shape(P.map(q => new THREE.Vector2(...q))), g = new THREE.ExtrudeGeometry(s, { depth: p.ghost, bevelEnabled: false }); g.rotateX(-Math.PI / 2); g.translate(0, gz(...c), 0); ghosts.add(new THREE.Mesh(g, gm), new THREE.LineSegments(new THREE.EdgesGeometry(g, 30), em)); }); ghosts.visible = false; scene.add(ghosts); }
  paint();
  // street signs in the world
  BLOCKS.concat([{ a: 1950, from: 'Natoma', st: 'First' }]).forEach((b, i) => { const c = document.createElement('canvas'); c.width = 512; c.height = 112; const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, 512, 112); x.strokeStyle = '#111'; x.lineWidth = 8; x.strokeRect(6, 6, 500, 100); x.fillStyle = '#111'; x.font = '800 62px Overpass,Arial,sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(b.from === 'First' ? '1st' : b.from, 256, 62, 470); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; const p = routeAt(clamp(b.a, 2, 1945)), d = dirAt(b.a), o = b.a >= 1437 ? 13 : 8.2, X = p[0] + d[1] * o + d[0] * 8, Y = p[1] - d[0] * o + d[1] * 8; const m = new THREE.Mesh(new THREE.PlaneGeometry(3.6, .8), new THREE.MeshBasicMaterial({ map: t, side: THREE.DoubleSide, toneMapped: false })); m.position.set(X - d[0] * .12, gz(X, Y) + 4.4, -Y + d[1] * .12); m.rotation.y = Math.atan2(d[1], d[0]) - Math.PI / 2; const pole = box(.14, 4.8, .14, '#5b6366', X, gz(X, Y) + 2.4, -Y); scene.add(hid(m), hid(pole)); });
}
const segD = (x, y, a, b) => { const dx = b.x - a.x, dy = b.y - a.y, t = clamp(((x - a.x) * dx + (y - a.y) * dy) / (dx * dx + dy * dy), 0, 1); return Math.hypot(x - a.x - dx * t, y - a.y - dy * t); };

function paint() { const c = city.geometry.attributes.color, L = LENS[App.lens], col = new THREE.Color(); App.B.forEach(b => { col.set(App.sel === b ? '#ff7a3d' : L.c ? L.c(b) : b.skin); for (let i = b.v0; i < b.v1; i++) c.setXYZ(i, col.r, col.g, col.b); }); c.needsUpdate = true; U.uLens.value = L.c ? 1 : 0; hist.visible = App.lens === 'past'; ghosts.visible = App.lens === 'now'; }

/* ---------- records, fetched a map tile at a time ---------- */
App.R = {}; { const P = {}; App.loadRec = k => k < 0 || k == null ? Promise.resolve() : P[k] || (P[k] = fetch(`data/r/${Math.floor(k / 10)}_${k % 10}.json`).then(r => { if (!r.ok) throw Error(r.status); return r.json(); }).then(j => { Object.assign(App.R, j); App.RT.add(k); }).catch(e => { delete P[k]; console.error('records', k, e.message); })); }
App.RT = new Set(); fetch('data/names.json').then(r => r.json()).then(j => { App.NM = j; App.emit?.('names'); }).catch(e => console.error('names', e.message));
App.recOf = b => { if (!b || !b.p) return null; const a = App.R[b.p], c = typeof REC !== 'undefined' ? REC[b.p] : null; if (!a || !c) return a || c || null; const o = { ...a, ...c }; if (a.nr && c.nr) o.nr = { ...a.nr, ...c.nr }; if (a.pm && c.pm) o.pm = c.pm.length ? c.pm : a.pm; return o; };

/* ---------- boot ---------- */
async function boot() {
  const bar = $('#loadb'), get = async (u, total, from, share) => { const r = await fetch(u); if (!r.ok) throw Error(u + ' ' + r.status); const rd = r.body.getReader(), parts = []; let n = 0; for (; ;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; bar.style.width = Math.min(98, from + n / total * share) + '%'; } return JSON.parse(await new Blob(parts).text()); };
  const [M, B, SHJ] = await Promise.all([get('data/meta.json', 430000, 5, 10), get('data/buildings.json', 1760000, 12, 34), get('real/shape.json', 2860000, 46, 48)]); await App.shapes(SHJ);
  App.M = M; G = M.grid; M.streets = M.streets.map(([n, w, rw, p, a, b, ow, ped]) => ({ n, w: ped ? 0 : w, rw, P: pairs(p), a, b, ow, ped })); { let d = 0; RT = M.route.map((p, i) => { const x = p[0] / 10, y = p[1] / 10; if (i) { const q = M.route[i - 1]; d += Math.hypot(x - q[0] / 10, y - q[1] / 10); } return { x, y, d }; }); M.len = d; }
  // rows whose surveyed height belongs to a tower, gable or pagoda that is modelled on its own
  const LOW = { 1750: 4, 5561: 22, 5254: 5, 1365: 15 };
  App.B = B.map(r => r[0] in SHJ.gone ? { ...rowOf(r), P: [], C: cen(ccw(pairs(r[16]))) } : rowOf(r));
  function rowOf(r) { return { i: r[0], n: r[1], h: LOW[r[0]] || r[2], h0: r[2], g: r[3], y: r[4], u: r[5], v: r[6], q: r[7], s: r[8], un: r[9], sale: r[10], a: r[11], p: r[12], side: r[13], d: r[14], d1: r[15], P: ccw(pairs(r[16])), hn: r[17], nb: r[18], tl: r[19], f: r[20] }; }
  M.n0 = M.towers.length; if (typeof TOWERX !== 'undefined') M.towers.push(...TOWERX);
  App.places = PLACES.map(p => { const o = { ...p, off: p.d < 0 }; if (typeof p.at === 'string') { const L0 = App.B.filter(b => b.p === p.at), L1 = L0.filter(b => b.P.length), L = L1.length ? L1 : L0, b = L.filter(b => b.d >= 0).sort((a, c) => (c.d1 - c.d) - (a.d1 - a.d))[0] || L[0]; o.b = L.slice().sort((a, c) => c.h - a.h)[0]; { const q = o.off ? o.b : b; o.c = q.C || cen(q.P); } o.hh = p.hh || o.b.h0; o.side = p.side || b.side; o.d = p.d ?? (b.d + b.d1) / 2; } else { o.c = p.at; o.hh = p.ghost ? 10 : 8; } return o; }).sort((a, b) => a.d - b.d);
  App.stops = App.places.filter(p => !p.off);
  await new Promise(r => setTimeout(r, 30)); buildScene(); App.places.find(p => p.id === 'sft').b = App.B.find(b => b.n === 'Salesforce Tower'); App.B.find(b => b.n === 'Salesforce Tower').pl = App.places.find(p => p.id === 'sft');
  App.places.forEach((p, i) => { if (p.off) { const s = App.nearStreet(...p.c), D = Math.hypot(p.c[0] - s[0], p.c[1] - s[1]), k = Math.min(9, D) / (D || 1), x = s[0] + (p.c[0] - s[0]) * k, y = s[1] + (p.c[1] - s[1]) * k; p.eye = V(x, y, gz(x, y) + 8 + (i % 3) * 2); p.top = V(p.c[0], p.c[1], gz(...p.c) + Math.max(p.hh, 8) + 4); if (p.b) p.b.pl = p; return; } const r = routeAt(p.d), t = dirAt(p.d), s = p.side === 'L' ? 1 : -1, o = p.d > 1437 ? 15 : 9.5, x = r[0] - t[1] * s * o, y = r[1] + t[0] * s * o; p.eye = V(x, y, gz(x, y) + 7 + (i % 3) * 2.6); if (p.id === 'transit') p.eye = V(...routeAt(1868), 19); p.top = V(p.c[0], p.c[1], gz(...p.c) + Math.max(p.hh, 8) + 4); if (p.b && p.id !== 'sft') p.b.pl = p; });
  light(0); makeLabels(); controls(); App.night = document.documentElement.dataset.theme === 'dark' || (!document.documentElement.dataset.theme && matchMedia('(prefers-color-scheme:dark)').matches);
  $('#load').remove(); home(); App.emit('ready'); App.emit('view'); App.emit('night'); requestAnimationFrame(frame); App.setLens('all');
}
