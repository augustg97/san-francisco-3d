// The compass: shows which way you face, and turns you. Drag the dial, tap a letter, or use Q and E.
(() => {
  const el = $('#comp'), ring = $('#comp svg g'), mid = $('#compm'), T = 2 * Math.PI, wrap = a => ((a % T) + T) % T, near = a => { a = wrap(a); return a > Math.PI ? a - T : a; };
  const NAMES = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'], FULL = ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest'], still = matchMedia('(prefers-reduced-motion:reduce)');
  const L = [...ring.querySelectorAll('text')], tri = ring.querySelector('path');
  // bearings run clockwise from north; the scene's angles run counterclockwise from east
  const bearing = () => wrap(Math.PI / 2 - (App.view === 'street' ? App.facing() + C.yaw : C.az + Math.PI));
  const turn = d => { App.turn(-d); C.lastDrag = performance.now(); };
  let anim = 0, last = null; const stop = () => { cancelAnimationFrame(anim); anim = 0; };
  App.face = b => { stop(); const d = near(b - bearing()); if (still.matches) return turn(d); const n = 420 + Math.abs(d) * 260, t0 = performance.now(); let done = 0; const step = t => { const k = clamp((t - t0) / n, 0, 1), e = d * (1 - Math.pow(1 - k, 3)); turn(e - done); done = e; anim = k < 1 ? requestAnimationFrame(step) : 0; }; anim = requestAnimationFrame(step); };
  App.compass = () => { const b = bearing(); if (last !== null && Math.abs(near(b - last)) < .002) return; last = b; L.forEach((t, i) => { const a = i * Math.PI / 2 - b; t.setAttribute('x', (Math.sin(a) * 31).toFixed(1)); t.setAttribute('y', (-Math.cos(a) * 31 + 4.6).toFixed(1)); }); tri.setAttribute('transform', `rotate(${(-b * 180 / Math.PI).toFixed(1)})`); const i = Math.round(b / T * 8) % 8, deg = Math.round(b * 180 / Math.PI) % 360; if (mid.textContent !== NAMES[i]) mid.textContent = NAMES[i]; el.setAttribute('aria-valuenow', deg); el.setAttribute('aria-valuetext', `Facing ${FULL[i]}, ${deg} degrees`); };
  let from = null, moved = 0; const ang = e => { const r = el.getBoundingClientRect(), x = e.clientX - r.left - r.width / 2, y = e.clientY - r.top - r.height / 2; return [Math.atan2(x, -y), Math.hypot(x, y) / r.width]; };
  el.addEventListener('pointerdown', e => { stop(); from = ang(e)[0]; moved = 0; el.setPointerCapture(e.pointerId); });
  el.addEventListener('pointermove', e => { if (from === null) return; const a = ang(e)[0], d = near(a - from); from = a; moved += Math.abs(d); if (moved > .06) turn(-d); });
  el.addEventListener('pointerup', e => { if (from === null) return; from = null; if (moved > .06) return; const [a, r] = ang(e); App.face(r < .2 ? 0 : Math.round(wrap(a + bearing()) / (Math.PI / 2)) * Math.PI / 2); });
  el.addEventListener('pointercancel', () => { from = null; });
  el.addEventListener('keydown', e => { const k = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key]; if (k) App.face(bearing() + k * Math.PI / 12); else if (e.key === 'Home' || e.key === 'Enter' || e.key === ' ') App.face(0); else return; e.preventDefault(); e.stopPropagation(); });
  addEventListener('keydown', e => { if (e.metaKey || e.ctrlKey || e.altKey || /INPUT|TEXTAREA/.test(e.target.tagName) || $('#lb').open) return; const k = e.key.toLowerCase(); if (k === 'q' || k === 'e') App.face(bearing() + (k === 'e' ? 1 : -1) * Math.PI / 4); else if (k === 'n') App.face(0); });
})();
