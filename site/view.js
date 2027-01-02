// Labels, camera, movement and the switches. Two ways to look: the city from the air, and the street on foot.

/* ---------- labels ---------- */
const HOODS = [['Nob Hill', -330, 470], ['Tenderloin', -640, -330], ['Chinatown', 60, 640], ['Financial District', 560, 420], ['Union Square', -10, -150], ['South of Market', 640, -300]];
function makeLabels() {
  const root = $('#marks'), add = (cls, text, pos, o) => { const e = document.createElement(o.click ? 'button' : 'div'); e.className = 'mk ' + cls; e.textContent = text; if (o.click) e.onclick = o.click; root.append(e); labels.push({ e, pos, w: 0, h: 0, ...o }); };
  App.places.forEach(p => add('pin', p.name, null, { k: 'place', p, pr: p.ph.length ? 2 : 1, click: () => App.open(p) }));
  App.M.towers.forEach((t, i) => { const dp = App.places.find(p => p.name === t[0]); if (!dp || dp.off) add('pin', t[0], V(t[1], t[2], gz(t[1], t[2]) + t[3] + 4), { dp, k: 'tower', i, h0: t[3], pr: t[3] / 100 + (/^(Salesforce|Transam)/.test(t[0]) ? 9 : 0), click: () => App.openTower(i) }); });
  BLOCKS.forEach(b => { const p = routeAt(b.a); add('road', b.from, V(p[0], p[1], gz(...p) + 6), { k: 'sign', pr: 5, d: b.a }); });
  HOODS.forEach(h => add('hood', h[0], V(h[1], h[2], gz(h[1], h[2]) + 60), { k: 'hood', pr: 20 }));
  add('road', 'Shoreline in 1848, approximate', V(900, 95, 12), { k: 'hist', pr: 9 }); add('road', 'Yerba Buena Cove', V(980, 330, 12), { k: 'hist', pr: 8 });
}
const tmp = new THREE.Vector3();
// which towers can be seen from a point: a line to three heights on each, checked against every building between
App.sight = (x, y) => { const e = gz(x, y) + 1.7; return App.M.towers.map((t, i) => { const D = Math.hypot(t[1] - x, t[2] - y), n = Math.max(2, Math.floor((D - 30) / 7)), base = gz(t[1], t[2]); let seen = 0;[.97, .8, .6].forEach(f => { for (let k = 1; k < n; k++) { const u = k * 7 / D, h = e + (base + t[3] * f - e) * u; if (h < 320 && App.at(x + (t[1] - x) * u, y + (t[2] - y) * u).some(b => b.g + b.h > h)) return; } seen += 33; }); return [i, seen]; }).filter(v => v[1]); };
let seenKey = '', seenL = [];
App.seen = () => { if (App.walk) return App.M.vis[Math.round(App.d / 10)] || []; const [x, y] = App.here(), k = Math.round(x / 8) + ',' + Math.round(y / 8); if (k !== seenKey) { seenKey = k; seenL = App.sight(x, y); } return seenL; };
// a place is named on foot only where no building stands between you and it
let clrKey = '', clrMap = new Map(); const clear = (p, me) => { const k = Math.round(me[0] / 5) + ',' + Math.round(me[1] / 5); if (k !== clrKey) { clrKey = k; clrMap.clear(); } if (!clrMap.has(p)) { const ex = p.eye.x, ey = -p.eye.z, n = Math.ceil(Math.hypot(ex - me[0], ey - me[1]) / 5); let ok = true; for (let i = 1; i < n - 1; i++) if (App.at(me[0] + (ex - me[0]) * i / n, me[1] + (ey - me[1]) * i / n).some(b => b !== p.b && b.h > 5)) { ok = false; break; } clrMap.set(p, ok); } return clrMap.get(p); };
function placeLabels() {
  const W = $('#stage').clientWidth, H = $('#stage').clientHeight, st = App.view === 'street', seen = new Map(st ? App.seen() : []), used = [], cand = [], far = C.r > 1100, me = App.here();
  labels.forEach(l => { let ok = false, pr = l.pr, pos = l.pos;
    if (l.k === 'place') { const p = l.p, has = App.wide() || p.f.some(f => f[0] === App.lens); pos = st ? p.eye : p.top; const c = cam.position, dd = Math.hypot(pos.x - (st ? c.x : C.t[0]), -pos.z - (st ? -c.z : C.t[1])); ok = has && (st ? dd > 7 && dd < 170 && (App.walk && !p.off || clear(p, me)) : !App.wide() || (far ? p.hh > 200 : dd < C.r * .8)); if (far && p.hh > 200) pr += 12; pr += st ? 6 - dd / 40 : 5 - dd / C.r * 4; if (App.selP === p) { pr = 99; ok = st ? dd < 260 : true; } }
    else if (l.k === 'tower') { ok = st ? seen.has(l.i) && !(l.dp && Math.hypot(l.dp.eye.x - me[0], -l.dp.eye.z - me[1]) < 170) : !l.dp && App.lens !== 'now' && l.h0 > (far ? 200 : 125); pr = st ? 3 + (seen.get(l.i) || 0) / 60 + l.h0 / 200 : l.pr; }
    else if (l.k === 'sign') { ok = !st && App.walk && (C.r > 700 || Math.abs(l.d - App.d) < 420); }
    else if (l.k === 'hood') ok = !st && !App.walk && far; else ok = App.lens === 'past' && !st;
    if (!ok) { l.show = 0; return; } tmp.copy(pos).project(cam); const x = (tmp.x + 1) / 2 * W, y = (1 - tmp.y) / 2 * H; if (tmp.z > 1 || x < 20 || x > W - 20 || y < 60 || y > H - 40) { l.show = 0; return; } cand.push({ l, x, y, pr }); });
  const max = W < 600 ? 6 : far ? 12 : 10, sr = $('#stage').getBoundingClientRect(); ['#top', '#bottom', '#side', '#comp'].forEach(q => { const r = $(q).getBoundingClientRect(); if (r.width) used.push([r.left - sr.left, r.top - sr.top, r.right - sr.left, r.bottom - sr.top]); }); let n = 0;
  cand.sort((a, b) => b.pr - a.pr).forEach(c => { const l = c.l; if (!l.w) { l.w = l.e.offsetWidth; l.h = l.e.offsetHeight; } const gap = l.k === 'sign' || l.k === 'hood' ? 0 : 9, X = clamp(c.x - l.w / 2, 4, W - l.w - 4), Y = c.y - l.h - gap, r = [X - 8, Y - 5, X + l.w + 8, Y + l.h + gap]; if (n >= max || used.some(u => u[0] < r[2] && u[2] > r[0] && u[1] < r[3] && u[3] > r[1])) { l.show = 0; return; } used.push(r); n++; l.show = 1; l.e.style.transform = `translate(${X.toFixed(1)}px,${Y.toFixed(1)}px)`; });
  labels.forEach(l => { const v = l.show ? 'visible' : 'hidden'; if (l.v !== v) l.e.style.visibility = l.v = v; if (l.k === 'place') l.e.classList.toggle('on', App.selP === l.p); });
}

/* ---------- camera ---------- */
// t, r, az, el: the point looked at from the air, how far, from which side, how steep. x, y, h: where you stand and face.
const C = { t: [130, 60], r: 2100, az: -1.8, el: .56, x: -855, y: -145, h: .16, yaw: 0, pitch: .1, up: 0, pos: null, look: null, lastDrag: 0 };
const EDGE = () => App.M.edge || [-960, -500, 1330, 720], keep = p => { const e = EDGE(); return [clamp(p[0], e[0], e[2]), clamp(p[1], e[1], e[3])]; };
App.here = () => App.view === 'street' ? App.walk ? routeAt(App.d) : [C.x, C.y] : C.t;
const facing = () => { if (!App.walk) return C.h; const t = dirAt(App.d); return Math.atan2(t[1], t[0]); };
App.facing = () => facing();
function camGoal() {
  if (App.view === 'street') { let x = C.x, y = C.y; if (App.walk) { const p = routeAt(App.d), t = dirAt(App.d); x = p[0] + t[1] * .8; y = p[1] - t[0] * .8; } const e = gz(x, y) + (App.real?.on ? 2.15 : 2.9), a = facing() + C.yaw, pi = C.pitch; return { pos: V(x, y, e), look: V(x + Math.cos(a) * 60 * Math.cos(pi), y + Math.sin(a) * 60 * Math.cos(pi), e + Math.sin(pi) * 60), fov: innerWidth < 900 ? 74 : 64 }; }
  if (App.walk && App.playing) C.t = routeAt(App.d); const W = $('#stage').clientWidth / $('#stage').clientHeight, c = C.t, r = C.r / Math.min(1.25, Math.max(.6, W)) * 1.2, h = gz(...c) + Math.min(80, C.r * .04) + C.up;
  return { pos: V(c[0] + Math.cos(C.az) * Math.cos(C.el) * r, c[1] + Math.sin(C.az) * Math.cos(C.el) * r, h + Math.sin(C.el) * r), look: V(c[0], c[1], h), fov: 42 };
}
let last = 0, shKey = '';
function shadows(f) { const rl = App.real?.on, nt = rl ? U.uNight.value > .5 : App.night, st = App.view === 'street', k = st ? rl ? 170 : 260 : clamp(C.r * 1.05, 300, 1500), q = st ? 40 : Math.max(60, k / 8), key = App.view + Math.round(k / 80) + '|' + Math.round(f.x / q) + ',' + Math.round(f.z / q) + nt + (rl ? Math.round(RS.U.uDusk.value * 24) : ''); if (key === shKey || low && !rl) return; shKey = key; Object.assign(sun.shadow.camera, { left: -k, right: k, top: k, bottom: -k, far: 1400 + k * 2 }); sun.shadow.camera.updateProjectionMatrix(); const s = rl && !nt ? App.real.sun() : nt ? [.35, .8, .3] : [-.72, .62, .42]; sun.target.position.copy(f); sun.position.set(f.x + s[0] * (600 + k), f.y + s[1] * (600 + k), f.z + s[2] * (600 + k)); ren.shadowMap.needsUpdate = true; }
const keys = new Set(); let sayT = 0;
function step(dt) { // on foot: W and S or the arrows walk, A and D turn; walls stop you
  const go = (keys.has('ArrowUp') || keys.has('w') ? 1 : 0) - (keys.has('ArrowDown') || keys.has('s') ? 1 : 0), tn = (keys.has('ArrowLeft') || keys.has('a') ? 1 : 0) - (keys.has('ArrowRight') || keys.has('d') ? 1 : 0); if (!go && !tn) return;
  if (App.view === 'city') { const a = C.az + Math.PI, v = C.r * dt * .7; C.t = keep([C.t[0] + (Math.cos(a) * go - Math.sin(a) * tn) * v, C.t[1] + (Math.sin(a) * go + Math.cos(a) * tn) * v]); return; }
  if (App.walk) { App.setD(App.d + go * dt * 14, true); C.yaw += tn * dt * 1.5; } else { C.h += tn * dt * 1.5; if (go) App.stride(go * dt * (keys.has('Shift') ? 26 : 9)); }
}
App.stride = m => { const a = C.h + C.yaw, t = [[a, 1], [a + .7, .7], [a - .7, .7], [a + 1.35, .3], [a - 1.35, .3]]; for (const [q, k] of t) { const x = C.x + Math.cos(q) * m * k, y = C.y + Math.sin(q) * m * k, s = Math.sign(m) * .9; if (!App.at(x + Math.cos(q) * s, y + Math.sin(q) * s).length && !inBay(x, y)) { [C.x, C.y] = keep([x, y]); break; } } if (performance.now() - sayT > 300) { sayT = performance.now(); App.emit('stroll'); } };
function frame(t) {
  requestAnimationFrame(frame); const dt = Math.min(.05, (t - last) / 1000); last = t; if (document.hidden || App.away || App.real?.hold) return; step(dt);
  if (App.playing) { App.setD(App.d + dt * (App.view === 'street' ? 13 : 24), true); if (t - C.lastDrag > 2500) { C.yaw *= 1 - dt * 1.4; C.pitch = lerp(C.pitch, .1, dt * 1.2); } if (App.d >= App.M.len - 1) App.play(false); }
  const st = App.view === 'street', g = camGoal(), k = calm || !C.pos ? 1 : 1 - Math.exp(-dt * (st ? 9 : 5)); if (!C.pos) { C.pos = g.pos.clone(); C.look = g.look.clone(); } else { C.pos.lerp(g.pos, k); C.look.lerp(g.look, k); }
  cam.position.copy(C.pos); cam.lookAt(C.look); cam.fov = lerp(cam.fov, g.fov, k); cam.near = st ? .3 : clamp(C.r * .01, .5, 12); cam.updateProjectionMatrix(); { const f = App.real?.on ? st ? [150, 11000] : [1200 + C.r * .5, 19000 + C.r] : st ? [500, 3300] : [900 + C.r * .6, 3300 + C.r * .6]; scene.fog.near = lerp(scene.fog.near, f[0], k); scene.fog.far = lerp(scene.fog.far, f[1], k); } sky.position.copy(cam.position); focus.set(C.look.x, 20, C.look.z); if (st) focus.copy(C.pos); shadows(focus);
  App.line.visible = !st && App.walk; App.line.children.forEach((q, i) => q.visible = (C.r > 900) === !!i); App.dots.visible = st && App.walk && !App.real?.on; App.me.visible = !st && App.walk; { const p = routeAt(App.d), z = clamp(C.r / 1200, .5, 1.5); App.me.scale.setScalar(z); App.me.position.set(p[0], gz(...p) + 13 * z, -p[1]); }
  U.uT.value = t / 1000; const rl_ = App.real?.on, nn = App.night ? 1 : App.dusk && rl_ ? .3 : 0, du = App.dusk && !App.night ? 1 : 0, D_ = rl_ ? RS.U.uDusk : null; if (D_ && Math.abs(D_.value - du) > .002) { const q = calm ? du : lerp(D_.value, du, dt * 3); App.real.dusk(Math.abs(q - du) < .004 ? du : q); light(U.uNight.value); } if (Math.abs(U.uNight.value - nn) > .002) { U.uNight.value = calm ? nn : lerp(U.uNight.value, nn, dt * 3); light(U.uNight.value); }
  if (!calm) { bus.forEach(b => { b.d -= dt * 7; if (b.d < 5) b.d = 1430; }); cable.forEach(c => { c.t += c.v * dt * .022; if (c.t > 1 || c.t < 0) { c.v *= -1; } }); if (App.star) App.star.rotation.y += dt * .5; }
  const hit = b => st && Math.hypot(b.g.position.x - cam.position.x, b.g.position.z - cam.position.z) < 9;
  if (!App.real?.on) bus.forEach(b => { const p = routeAt(b.d), q = dirAt(b.d), x = p[0] - q[1] * 2.9, y = p[1] + q[0] * 2.9; b.g.position.set(x, gz(x, y) + .1, -y); b.g.rotation.y = Math.atan2(q[1], q[0]); b.g.visible = !hit(b); });
  if (!App.real?.on) cable.forEach(c => { const dx = c.b[0] - c.a[0], dy = c.b[1] - c.a[1], l = Math.hypot(dx, dy), x = c.a[0] + dx * c.t - dy / l * c.o, y = c.a[1] + dy * c.t + dx / l * c.o, h = gz(x, y), h2 = gz(x + dx / l * 4, y + dy / l * 4); c.g.position.set(x, h + .1, -y); c.g.rotation.set(0, Math.atan2(dy, dx), Math.atan2(h2 - h, 4), 'YXZ'); c.g.visible = !hit(c); });
  cam.updateMatrixWorld(); placeLabels(); App.compass?.();
  if (App.real?.on) { App.real.update(dt, t); App.real.render(); } else if (!App.cover) ren.render(scene, cam);
}
const mix = (a, b, t) => new THREE.Color(a).lerp(new THREE.Color(b), t);
App.relight = () => { shKey = ''; light(U.uNight.value); };
function light(n) { if (App.real?.on) { RS.U.uNight.value = n; App.real.light(n); water.material.color = mix('#2f5a68', '#0a1220', n); return; } sky.material.uniforms.a.value = mix('#5d9cc6', '#0a1430', n); sky.material.uniforms.b.value = mix('#dfe5e3', '#4a4266', n); sky.material.uniforms.c.value = mix('#cfdde3', '#38406b', n); scene.fog.color = mix('#dfe5e3', '#4a4266', n); hemi.intensity = lerp(2.35, 1.25, n); hemi.color = mix('#dbeaf5', '#8f98bd', n); hemi.groundColor = mix('#d2c3ae', '#5a4a4a', n); sun.intensity = lerp(2.7, .8, n); sun.color = mix('#fff0d8', '#bcc4de', n); App.tc.material.emissiveIntensity = .34 * n; lamps.material.emissiveIntensity = lerp(.25, 1.6, n); water.material.color = mix('#4d8ca3', '#1b2b4a', n); ren.toneMappingExposure = lerp(1, 1.25, n); }

/* ---------- switches ---------- */
App.setD = (d, soft) => { App.d = clamp(d, 0, App.M.len); App.emit(soft ? 'move' : 'jump'); };
function home() { Object.assign(C, { t: [130, 60], r: innerWidth < 900 ? 1700 : 2100, az: -1.8, el: .56, up: 0 }); }
App.home = () => { App.setWalk(false); App.view = 'city'; home(); App.emit('view'); };
App.setView = v => { if (v === App.view) return; if (v === 'street') { C.yaw = 0; C.pitch = .1; if (!App.walk) { const q = App.selP?.off && !App.sel ? { C: App.selP.c, h: App.selP.hh, id: App.selP.id, P: [] } : null, b = App.sel, s = b && b.P.length ? App.standBy(b) : q ? App.standBy(q) : App.nearStreet(...C.t); if (s) { [C.x, C.y, C.h] = s; if (q) C.pitch = clamp(Math.atan2(q.h * .45, Math.hypot(s[0] - q.C[0], s[1] - q.C[1])), .05, .7); if (b) C.pitch = clamp(Math.atan2(b.h * .45, 22), .08, .7); } } } else { C.t = keep(App.here()); C.r = 420; C.up = 0; C.az = facing() + Math.PI + .35; C.el = .62; } App.view = v; App.emit('view'); };
App.setWalk = on => { if (App.walk === on) return; if (!on && App.view === 'street') { const p = routeAt(App.d); [C.x, C.y] = p; C.h = facing(); } if (on && App.view === 'city') { C.t = [40, 60]; C.r = Math.max(C.r, 1500); C.az = -1.8; } App.walk = on; if (!on) App.play(false); App.emit('walk'); };
// from the air, a target is approached from the nearest bearing that no other building blocks
const airy = (x, y, r, me) => { const h0 = gz(x, y) + (me?.pl?.hh || me?.h || 20) * (me?.pl?.hh > 90 ? .3 : .6), free = az => { const n = Math.ceil(r / 7), l = Math.cos(C.el) * r; for (let i = 1; i <= n; i++) { const u = i / n, X = x + Math.cos(az) * l * u, Y = y + Math.sin(az) * l * u, h = h0 + (gz(x, y) + Math.sin(C.el) * r - h0) * u; if (h < 340 && App.at(X, Y).some(b => b !== me && b.g + b.h > h - (i > n * .6 ? 22 : 4))) return false; } return true; }; for (let k = 0; k < 13; k++) { const a = C.az + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * Math.PI / 6.5; if (free(a)) return a; } return C.az; };
// places too long or too far out for the usual view: [target, distance, direction, tilt, height]
const VC = { baybr: [[1690, 260], 620, 2.95, .3, 40] };
App.flyTo = (x, y, r = 380, b) => { const q = App.selP, w = q && VC[q.id]; if (w && Math.hypot(q.c[0] - x, q.c[1] - y) < 5) { C.t = w[0].slice(); [, C.r, C.az, C.el, C.up] = w; if (App.view === 'street') { App.view = 'city'; App.emit('view'); } return; } const H = (b || App.sel)?.pl?.hh || (b || App.sel)?.h || 0; C.t = keep([x, y]); C.r = r; C.up = H > 70 ? H * .3 : 0; if (App.view === 'street') { App.view = 'city'; C.el = Math.max(C.el, .5); App.emit('view'); } C.az = airy(...C.t, r * 1.2, b || App.sel); };
// the nearest street centre line: where to stand, and which way it runs
App.nearStreet = (x, y, max = 1e9) => { let best = max, o = null; App.M.streets.forEach(s => { if (/Tunnel/.test(s.n) || s.ped) return; const P = s.P; for (let i = 1; i < P.length; i++) { const [ax, ay] = P[i - 1], dx = P[i][0] - ax, dy = P[i][1] - ay, t = clamp(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1), 0, 1), px = ax + dx * t, py = ay + dy * t, q = Math.hypot(px - x, py - y); if (q < best && !App.at(px, py).length) { best = q; o = [px, py, Math.atan2(dy, dx), s.n, q]; } } }); return o; };
// where a landmark is best seen from, when the nearest street is the wrong side of it
const VP = { baybr: [1518, 200], gracec: [-472, 263], ferryb: [1112, 632], oldstmarys: [88, 324], phonex: [50, 637], singchong: [104, 326], singfat: [103, 335], sentinelb: [150, 820], floodman: [-352, 262], hiberniab: [-438, -938] };
App.standBy = b => { const c = b.C || cen(b.P), vp = VP[b.id]; if (vp) return [...vp, Math.atan2(c[1] - vp[1], c[0] - vp[0])]; const s = App.nearStreet(...c); if (!s) return null; const away = Math.atan2(s[1] - c[1], s[0] - c[0]), back = clamp(b.h * .7, 12, 120), run = [Math.cos(s[2]), Math.sin(s[2])]; let x = s[0], y = s[1]; for (const k of [1, -1]) { const X = s[0] + run[0] * back * k, Y = s[1] + run[1] * back * k; if (!App.at(X, Y).length) { x = X; y = Y; break; } } return [x + Math.cos(away) * 1.5, y + Math.sin(away) * 1.5, Math.atan2(c[1] - y, c[0] - x)]; };
App.stand = (x, y, h) => { App.setWalk(false); [C.x, C.y] = keep([x, y]); C.h = h; C.yaw = 0; C.pitch = .1; if (App.view !== 'street') { App.view = 'street'; App.emit('view'); } App.emit('stroll'); };
let realP;
App.setLens = l => { App.lens = l; paint(); App.emit('lens'); if (l === 'all' && !App.real?.ready && !App.plain) return loadReal(); if (App.real?.ready) App.real.set(l === 'all'); };
const PARTS = ['real-shaders.js', 'real-facades.js', 'real-looks.js', 'real-marks.js', 'real.js', 'real-light.js', 'real-life.js', 'real-bridge.js', 'real-ring.js', 'real-cars.js', 'real-green.js', 'real-fronts.js', 'real-build.js', 'real-roofs.js', 'real-yards.js', 'real-signs.js', 'real-pilot.js', 'real-gate.js', 'real-down.js', 'real-city.js', 'real-move.js', 'real-street.js'];
// the still picture of the opening view stays until the city behind it is complete
function uncover() { const c = $('#cover'), l = $('#load'); App.cover = 0; App.emit('uncover'); if (c) { c.classList.add('go'); setTimeout(() => c.remove(), 900); } l?.remove(); $('#rl').hidden = true; }
function loadReal() { const box = $('#rl'); if (!App.cover) box.hidden = false; const tick = f => { const w = Math.round(f * 100) + '%'; $('#rlb').style.width = w; const b = $('#loadb'); if (b) b.style.width = 50 + f * 50 + '%'; };
  realP = realP || Promise.all(PARTS.map(u => new Promise((k, x) => { const s = document.createElement('script'); s.async = false; s.src = u; s.onload = k; s.onerror = () => x(Error(u)); document.body.append(s); }))).then(() => App.real.load(tick));
  return realP.then(async () => { if (App.lens === 'all') await App.real.open(); requestAnimationFrame(() => requestAnimationFrame(uncover)); setTimeout(() => App.real.more().catch(e => console.error(e)), 250); }).catch(e => { console.error(e); App.plain = true; uncover(); App.emit('realfail'); }); }
App.setNight = n => { App.night = n; App.dusk = false; App.emit('night'); };
// the time of day goes round: day, evening, night
App.nextTime = () => { if (App.night) App.night = false; else if (App.dusk || !App.real?.on) { App.dusk = false; App.night = true; } else App.dusk = true; App.emit('night'); };
App.play = p => { if (p === App.playing) return; App.playing = p; if (p) { App.setWalk(true); if (App.view !== 'street') App.setView('street'); if (App.d > App.M.len - 5) App.setD(0); } App.emit('play'); };
App.select = b => { App.sel = b || null; paint(); if (App.real?.mark) App.real.mark(b || null); };
App.lookAt = p => { const c = App.here(), q = p.eye; let a = Math.atan2(-q.z - c[1], q.x - c[0]) - facing(); while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; C.yaw = a; C.pitch = clamp(Math.atan2(Math.min(p.hh || 20, 60) * .5, Math.hypot(q.x - c[0], -q.z - c[1]) + 8), .08, .6); C.lastDrag = performance.now(); };

/* ---------- pointer and keys ---------- */
function controls() {
  const el = ren.domElement, P = new Map(), ray = new THREE.Raycaster(), m = new THREE.Vector2(); let mv = 0, pd = 0, pa = 0, pm = 0, btn = 0;
  const aim = (cx, cy) => { const r = el.getBoundingClientRect(); m.set((cx - r.left) / r.width * 2 - 1, 1 - (cy - r.top) / r.height * 2); ray.setFromCamera(m, cam); };
  const onGround = (cx, cy) => { aim(cx, cy); const o = ray.ray.origin, d = ray.ray.direction; if (d.y > -.02) return null; let k = (o.y - gz(...C.t)) / -d.y; for (let i = 0; i < 4; i++) k = (o.y - gz(o.x + d.x * k, -(o.z + d.z * k))) / -d.y; return k > 0 && k < 9000 ? [o.x + d.x * k, -(o.z + d.z * k)] : null; }; App.onGround = onGround;
  const zoom = (f, cx, cy) => { const a = cx == null ? null : onGround(cx, cy), r = clamp(C.r * f, 90, 3600), q = r / C.r; if (a) C.t = keep([a[0] + (C.t[0] - a[0]) * q, a[1] + (C.t[1] - a[1]) * q]); C.r = r; };
  App.zoom = zoom; App.turn = a => { if (App.view === 'street') C.yaw += a; else C.az += a; };
  el.addEventListener('contextmenu', e => e.preventDefault());
  el.addEventListener('pointerdown', e => { P.set(e.pointerId, [e.clientX, e.clientY]); el.setPointerCapture(e.pointerId); mv = P.size > 1 ? 99 : 0; pd = 0; btn = e.button === 2 || e.shiftKey || e.ctrlKey ? 2 : 0; });
  el.addEventListener('pointermove', e => { const q = P.get(e.pointerId); if (!q) return; const dx = e.clientX - q[0], dy = e.clientY - q[1]; mv += Math.abs(dx) + Math.abs(dy); P.set(e.pointerId, [e.clientX, e.clientY]); C.lastDrag = performance.now(); const st = App.view === 'street';
    if (P.size === 2) { const [a, b] = [...P.values()], D = Math.hypot(a[0] - b[0], a[1] - b[1]), A = Math.atan2(b[1] - a[1], b[0] - a[0]), M = (a[1] + b[1]) / 2; if (pd) { if (st) App.walk ? App.setD(App.d + (D - pd) * .25) : App.stride((D - pd) * .15); else { zoom(pd / D, (a[0] + b[0]) / 2, M); let t = A - pa; if (Math.abs(t) < 1) C.az += t; C.el = clamp(C.el + (M - pm) * .003, .12, 1.5); } } pd = D; pa = A; pm = M; return; }
    if (st) { C.yaw += dx * .0042; C.pitch = clamp(C.pitch + dy * .0036, -.5, 1.35); } else if (btn === 2) { C.az -= dx * .005; C.el = clamp(C.el + dy * .004, .12, 1.5); } else { const v = C.r * 1.05 / el.clientHeight, a = C.az, f = v / Math.max(.35, Math.sin(C.el)); C.t = keep([C.t[0] + Math.sin(a) * dx * v - Math.cos(a) * dy * f, C.t[1] - Math.cos(a) * dx * v - Math.sin(a) * dy * f]); } });
  const up = e => { P.delete(e.pointerId); pd = 0; if (mv < 6 && e.type === 'pointerup') pick(e); }; el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
  el.addEventListener('wheel', e => { e.preventDefault(); if (App.view === 'street') App.walk ? App.setD(App.d - clamp(e.deltaY, -60, 60) * .12, true) : App.stride(-clamp(e.deltaY, -60, 60) * .06); else zoom(Math.exp(clamp(e.deltaY, -160, 160) * .0014), e.clientX, e.clientY); }, { passive: false });
  el.addEventListener('dblclick', e => { const g = onGround(e.clientX, e.clientY); if (!g) return; const s = App.nearStreet(...g, 60); if (s) App.stand(s[0], s[1], App.view === 'street' ? facing() + C.yaw : Math.abs(Math.cos(s[2] - C.az - Math.PI)) > 0 && Math.cos(s[2] - C.az - Math.PI) < 0 ? s[2] + Math.PI : s[2]); });
  const typing = e => /INPUT|TEXTAREA|SELECT/.test(e.target.tagName) || $('#lb').open || $('#side').contains(e.target), nm = k => k.length === 1 ? k.toLowerCase() : k;
  addEventListener('keydown', e => { if (typing(e) || e.metaKey || e.ctrlKey) return; const k = nm(e.key); if (/^(Arrow|[wasd]$|Shift)/.test(k)) { keys.add(k); if (k !== 'Shift') e.preventDefault(); } if (e.key === ' ' && e.target === document.body) { e.preventDefault(); App.play(!App.playing); } });
  addEventListener('keyup', e => keys.delete(nm(e.key))); addEventListener('blur', () => keys.clear());
  function pick(e) { aim(e.clientX, e.clientY); const h = ray.intersectObject(city)[0]; if (h) App.openB(App.B[App.ids[h.face.a]]); }
  const size = () => { const s = $('#stage'); ren.setSize(s.clientWidth, s.clientHeight, false); cam.aspect = s.clientWidth / s.clientHeight; const pad = innerWidth > 900 && !document.body.classList.contains('shut') ? 392 : 0; if (pad) cam.setViewOffset(s.clientWidth + pad * 0, s.clientHeight, pad / 2, 0, s.clientWidth, s.clientHeight); else cam.clearViewOffset(); cam.updateProjectionMatrix(); labels.forEach(l => l.w = 0); }; App.resize = size; new ResizeObserver(size).observe($('#stage')); size(); document.fonts?.ready.then(() => labels.forEach(l => l.w = 0)); new IntersectionObserver(e => App.away = !e[e.length - 1].isIntersecting).observe($('#stage'));
}
