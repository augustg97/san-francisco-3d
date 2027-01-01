// small helpers that the page and the builders beside it (real-work.js) share
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t;
const hash = n => { const s = Math.sin(n * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
class Grow { constructor(T = Float32Array, n = 4096) { this.a = new T(n); this.length = 0; } push(...v) { const n = this.length + v.length; if (n > this.a.length) { const b = new this.a.constructor(Math.max(n, this.a.length * 2)); b.set(this.a.subarray(0, this.length)); this.a = b; } this.a.set(v, this.length); this.length = n; } done() { return this.a.slice(0, this.length); } }
const nums = v => v instanceof Grow ? v.done() : v.length === undefined || Array.isArray(v) ? Float32Array.from(v) : v;
// a frame along a facade: u along the wall, y up, o out from the wall
const frame3_ = (a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy), t = [dx / l, dy / l], n = [dy / l, -dx / l]; return { l, t, n, a, P: (u, y, o) => [a[0] + t[0] * u + n[0] * o, y, -(a[1] + t[1] * u + n[1] * o)] }; };
// files that the page asked for while its scripts were still loading (index.html)
const pre = u => { const P = globalThis.PRE, p = P && P[u]; if (p) { delete P[u]; return p; } return fetch(u); };
// full descriptions of the fronts, a block of the city at a time
const blocks = new Map(), block = u => { let p = blocks.get(u); if (p) blocks.delete(u); else p = fetch(u).then(r => { if (!r.ok) throw Error(u + ' ' + r.status); return r.json(); }).catch(e => { blocks.delete(u); throw e; }); blocks.set(u, p); if (blocks.size > 12) blocks.delete(blocks.keys().next().value); return p; }, whole = async (u, L) => { const B = await block(u); return L.map(([k, gs]) => B[k] && { ...B[k], gs }).filter(Boolean); };
// a picture cut into strips of half a million pixels, so that the card takes it in small bites and makes the smaller copies itself
const cut = async (im, W, H) => { const o = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }, n = Math.max(1, Math.floor(524288 / W)), s = []; for (let y = 0; y < H; y += n) s.push([y, await createImageBitmap(im, 0, y, W, Math.min(n, H - y), o)]); im.close?.(); return { W, H, L: [s] }; };
const bites = d => d ? d.L.flatMap(s => s.map(q => q[1])) : [];
