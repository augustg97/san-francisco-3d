// runs in the page that city.js opens: builds the streets of one piece at full detail, sends them, goes on to the next
(async () => {
  const wait = ms => new Promise(r => setTimeout(r, ms)), say = (...a) => fetch('/log', { method: 'POST', body: a.join(' ') }), t0 = performance.now(), sec = () => Math.round((performance.now() - t0) / 1000) + ' s'; addEventListener('error', e => say('page error', e.message));
  const beat = setInterval(() => say('waiting', sec(), typeof App === 'undefined' ? 'no App' : [App.B?.length, !!document.querySelector('#load'), App.real?.on, App.real?.full, document.hidden].join(' ')), 30000);
  try {
    while (!(window.App || (typeof App !== 'undefined' && App))) await wait(200); while (!(App.B?.length > 1800 && !document.querySelector('#load'))) await wait(300); while (!(App.real && App.real.on)) await wait(300); App.real.hold = 1; while (App.real.full !== 1) await wait(300);
    const R = App.real, { o, jobs } = await (await fetch('/__jobs')).json(), src = await (await fetch('/__ue/export.js')).text(); App.noAdapt = 1; clearInterval(beat); say('page ready', sec(), ren.getContext().getParameter(ren.getContext().VERSION));
    for (const j of jobs) { const [x0, y0, x1, y1] = j.box, x = (x0 + x1) / 2, y = (y0 + y1) / 2, r = Math.hypot(x1 - x0, y1 - y0) / 2;
      if (j.mode === 'motion') { for (let k = 0; k < 200 && !R.mo.ready(); k++) await wait(200); const m = (0, eval)((await (await fetch('/__ue/motion.js')).text()).replace(/\(30, 40, -912, 150, 190\)\s*$/, `(30, 40, ${x}, ${y}, ${r})`)); R.hold = 1; await fetch('/raw/motion/motion.json', { method: 'POST', body: m }); await fetch('/done/motion', { method: 'POST', body: sec() + ' ' + Math.round(m.length / 1e6) + ' MB' }); continue; }
      if (j.mode !== 'life') { const q = j.mode === 'far' ? 60 : r; R.hold = 0; App.stand(x, y, 1.65); await wait(400); R.hold = 1; R.bd.still = 1; let idle = 0, n = 0; while (idle < 12 && n++ < 6000) { const a = R.stream(x, y, q), b = R.fr.flow(x, y, q + 20, j.light ? -1 : q + 10, 60, j.mode === 'far' ? 0 : q + 20); idle = a || b ? 0 : idle + 1; await wait(25); } }
      say(j.tag, 'ready to send', sec()); window.UE = { x: o[0], y: o[1], r: 200, far: j.far || 900, mode: j.mode, box: j.box, tag: j.mode === 'tile' ? j.tag + '_' : '', out: '/raw/' + j.tag + '/' }; const s = await (0, eval)(src);
      if (j.mode === 'life') { const S = App.real.mo.seats; if (S) await fetch('/raw/life/seats.json', { method: 'POST', body: JSON.stringify(S) }); }
      if (j.mode === 'life') { // where people and cars go: sidewalks, crossings and lanes as lines [x east, y north, height] from the same origin
        const r2 = v => Math.round(v * 100) / 100, seen = new Set(), W = [], X = [], line = P => P.map(p => [r2(p[0] - o[0]), r2(p[1] - o[1]), r2(gz(p[0], p[1]))]), hit = P => P.some(p => p[0] > x0 && p[0] < x1 && p[1] > y0 && p[1] < y1);
        for (let a = x0; a <= x1; a += 60) for (let b = y0; b <= y1; b += 60) R.ct.walks(a, b).forEach((L, k) => L.forEach(c => { const e = c.P[c.P.length - 1], id = k + [c.P[0][0], c.P[0][1], e[0], e[1]].map(v => v.toFixed(1)).join(); if (seen.has(id) || !hit(c.P)) return; seen.add(id); (k ? X : W).push(line(c.P)); }));
        const runs = App.life.runs().filter(q => hit(q.P)).map(q => ({ name: q.s.n, width: q.s.w, oneway: q.s.ow || 0, line: line(q.P), signals: (q.sg || []).map(g => ({ at: r2(g.u), wait: r2(g.w), off: g.off, ax: g.ax })) })); await fetch('/raw/life/paths.json', { method: 'POST', body: JSON.stringify({ walks: W, crossings: X, roads: runs }) }); say('paths', W.length, X.length, runs.length); }
      await fetch('/done/' + j.tag, { method: 'POST', body: sec() + ' ' + JSON.stringify({ tri: Object.values(s.sizes).reduce((a, v) => a + v[1], 0), kinds: s.kinds, places: s.places, log: s.log }) }); R.bd.still = 0; }
    await fetch('/end', { method: 'POST', body: sec() });
  } catch (e) { await say('FAILED', e.stack); await fetch('/end', { method: 'POST', body: 'with an error' }); }
})();
