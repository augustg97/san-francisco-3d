// Runs in the page after everything is loaded: lets traffic and people run beside the clock and writes down where they are. Returns JSON.
// cars: [kind, colour, [x, y, h, yaw, pitch] every .1 s or null]; folk: [person, [x, y, h, yaw, walking 0..1]]; cable: [line, [...]]
((SEC, WARM, CX, CY, R0) => {
  const R = App.real, L = App.life, V = L.moving(), P = R.mo.folk, r2 = v => Math.round(v * 100) / 100, r3 = v => Math.round(v * 1000) / 1000; const fl = R.fr.flow, st = R.stream; R.hold = 1; R.fr.flow = () => 0; R.stream = () => {};
  App.stand(CX, CY, 1.65); cam.position.set(CX, gz(CX, CY) + 1.65, -CY); cam.updateMatrixWorld(); let t = 0; const tick = () => { t += .1; R.ct.t = t; R.pl.phase(t); R.mo.update(.1); L.update(.1, false); };
  for (let i = 0; i < WARM * 10; i++) tick();
  const near = (x, y) => Math.hypot(x - CX, y - CY) < R0, C = V.map(v => [v.k, [v.c.r, v.c.g, v.c.b].map(r3), []]), F = P.map(q => [q.m, r2(q.s), []]), G = R.mo.movers().map((g, i) => [i, []]), sig = [];
  const g3 = g => { const e = new THREE.Euler().setFromQuaternion(g.quaternion, 'YXZ'); return [r2(g.position.x), r2(-g.position.z), r2(g.position.y), r3(e.y), r3(e.z)]; };
  for (let i = 0; i <= SEC * 10; i++) { tick(); V.forEach((v, j) => C[j][2].push(near(v.x, v.y) ? [r2(v.x), r2(v.y), r2(v.m[13]), r3(v.a), r3(Math.atan2(-v.m[1], Math.hypot(v.m[0], v.m[2])))] : null)); P.forEach((q, j) => F[j][2].push(q.x !== undefined && near(q.x, q.y) ? [r2(q.x), r2(q.y), r2(gz(q.x, q.y) + (q.cr ? .02 : .13)), r3(q.a || 0), r2(q.g)] : null)); R.mo.movers().forEach((g, j) => G[j][1].push(near(g.position.x, -g.position.z) ? g3(g) : null)); if (i % 10 === 0) sig.push([...(R.pl.state || [])]); }
  R.fr.flow = fl; R.stream = st; R.hold = 0; const some = a => a.some(Boolean), B = L.bulks.find(b => b.items[0]?.gap !== undefined);
  return JSON.stringify({ hz: 10, sec: SEC, cars: C.filter(c => some(c[2])), folk: F.filter(c => some(c[2])), cable: G.filter(c => some(c[1])), signal: sig, parked: B.items.filter(t => near(t.x, t.y)).map(t => [t.k, r2(t.x), r2(t.y)]) });
})(30, 40, -912, 150, 190)
