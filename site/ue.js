// The page as a clear layer over Unreal (index.html?ui): search, panel, layers, compass and time of day, with no 3D of its own.
// Unreal calls sf.cam, sf.look, sf.hit and sf.mode with its own numbers (cm, degrees). The page answers through say():
// window.ue.sf.say(json) where that object exists, and always as a console line that starts with "SF ".
if (App.ui) (() => {
  const Q = new URLSearchParams(location.search), O = (Q.get('o') || '-925,130').split(',').map(Number), A = (Q.get('area') || '-1016,-20,-96,700').split(',').map(Number), B = document.body, el = $('#stage');
  const say = m => { const s = JSON.stringify(m); console.log('SF ' + s); try { window.ue?.sf?.say?.(s); } catch (e) { } };
  const inA = (x, y) => x > A[0] && x < A[2] && y > A[1] && y < A[3], r1 = v => Math.round(v * 10) / 10, toU = (x, y, z) => [r1((x - O[0]) * 100), r1((O[1] - y) * 100), r1(z * 100)], toP = (X, Y) => [X / 100 + O[0], O[1] - Y / 100], yaw = a => r1(((-a * 180 / Math.PI) % 360 + 540) % 360 - 180);
  App.plain = true; App.view = 'street'; $('#cover')?.remove(); paint = () => { }; shadows = () => { }; placeLabels = () => { };
  const no = () => { }, stub = cv => ({ domElement: cv, shadowMap: {}, capabilities: { getMaxAnisotropy: () => 8 }, setPixelRatio: no, setSize: no, render: no }); App.ui.ren = stub;
  const tag = document.createElement('div'); tag.id = 'aim'; tag.innerHTML = '<i></i><span></span>'; el.append(tag); const txt = tag.lastChild;
  let hintT; const tell = t => { const h = $('#hint'); h.textContent = t; h.style.opacity = 1; clearTimeout(hintT); hintT = setTimeout(() => h.style.opacity = 0, 5200); };

  // the building at a spot on a wall: step in from the face, then look around it
  const find = (x, y, z, nx, ny) => { const ok = L => L.filter(b => b.g + b.h + 9 > z).sort((a, b) => a.h - b.h)[0] || L[0]; for (const d of [.3, 1, 2, 3.2]) { const L = App.at(x - nx * d, y - ny * d); if (L.length) return ok(L); } if (Math.hypot(nx, ny) < .3) return null; for (const d of [1.2, 2.6]) for (let k = 0; k < 8; k++) { const L = App.at(x + Math.cos(k * .785) * d, y + Math.sin(k * .785) * d); if (L.length) return ok(L); } return null; };
  // a fence, a tree or a car in front of a building counts as the building behind it: on along the line of sight, up to 45 m, until well under the ground
  let ez = null; const beyond = (x, y, z) => { if (ez == null) return null; const dx = x - C.x, dy = y - C.y, l = Math.hypot(dx, dy) || 1, k = .5 / l, dz = (z - ez) * k; for (let i = 1; i < 90; i++) { const X = x + dx * k * i, Y = y + dy * k * i, Z = z + dz * i; if (Z < gz(X, Y) - 3) return null; const b = App.at(X, Y).filter(b => b.g + b.h + 2 > Z)[0]; if (b) return b; } return null; };
  const at = (X, Y, Z, nx = 0, ny = 0) => { const [x, y] = toP(X, Y); return find(x, y, Z / 100, nx, -ny) || park(x, y) || (Math.hypot(nx, ny) < .3 ? null : beyond(x, y, Z / 100)); }, park = (x, y) => { const k = (App.parks || []).find(k => inPoly(x, y, k.P)), p = k && App.places.find(p => p.name === k.n); return p?.b || null; }, nm = b => b.pl?.name || b.n || b.hn || b.a || 'Building';
  let quiet = false, ready = false, want = null, goT = 0, seen = null;
  const go = (x, y, h, pitch = .1) => { if (quiet) return; if (!inA(x, y)) { tell('That part of the city is not built in Unreal yet.'); return; } C.x = x; C.y = y; C.h = h; C.yaw = 0; clearTimeout(goT); goT = setTimeout(() => { say({ go: toU(x, y, gz(x, y)), yaw: yaw(h), pitch: r1(pitch * 180 / Math.PI) }); App.emit('stroll'); }, 30); };
  window.sf = {
    // the eye, many times a second: place in cm, yaw in degrees
    cam(X, Y, Z, w) { const [x, y] = toP(X, Y), far = Math.hypot(x - C.x, y - C.y) > 8; C.x = x; C.y = y; C.h = -w * Math.PI / 180; C.yaw = 0; ez = Z / 100; if (!ready) return; App.compass(); if (far || !seen) { seen = [x, y]; App.emit('stroll'); } },
    // what the middle of the view rests on; no numbers when it is the sky or the street
    look(X, Y, Z, nx, ny) { const b = ready && X != null ? at(X, Y, Z, nx, ny) : null, t = b ? nm(b) : ''; if (txt.textContent !== t && t) txt.textContent = t; tag.classList.toggle('on', !!t); },
    hit(X, Y, Z, nx, ny) { if (!ready) { want = [X, Y, Z, nx, ny]; return; } const b = at(X, Y, Z, nx, ny); if (!b) return null; quiet = true; App.openB(b); quiet = false; return nm(b); },
    // 'walk': the mouse turns the head. 'point': the mouse points at things
    mode(m) { B.classList.toggle('walking', m === 'walk'); if (m === 'walk') document.activeElement?.blur(); },
    find() { sf.mode('point'); $('#q').focus(); }, lens: k => App.setLens(k), time: k => { App.night = k === 'night'; App.dusk = k === 'evening'; App.emit('night'); }, tell
  };
  App.listeners.push(k => {
    if (k === 'ready') {
      ready = true; App.view = 'street'; const cv = ren.domElement; cv.remove(); scene.clear(); city.geometry.dispose(); city = null; App.night = false; App.dusk = false;
      App.setView = App.play = App.setWalk = no; App.stand = (x, y, h) => go(x, y, h, C.pitch);
      App.flyTo = (x, y) => { const b = App.sel && Math.hypot((App.sel.C || cen(App.sel.P))[0] - x, (App.sel.C || cen(App.sel.P))[1] - y) < 5 ? App.sel : { C: [x, y], h: 20, P: [] }, s = App.standBy(b); if (s) go(s[0], s[1], s[2], .25); };
      App.lookAt = p => { if (quiet) return; const a = Math.atan2(-p.eye.z - C.y, p.eye.x - C.x); C.h = a; C.yaw = 0; say({ yaw: yaw(a) }); };
      App.turn = a => { C.yaw += a; say({ yaw: yaw(C.h + C.yaw) }); };
      App.select = b => { App.sel = b || null; say({ sel: b ? b.i : -1 }); };
      App.nextTime = () => { if (App.night) App.night = false; else if (App.dusk) { App.dusk = false; App.night = true; } else App.dusk = true; App.emit('night'); };
      setTimeout(() => { App.select(null); $('[data-t=city]').click(); App.loadSearch?.(); say({ ready: 1 }); tell('Click a building to read about it. Tab shows search and layers.'); if (want) sf.hit(...want); }, 0);
    }
    if (!ready) return; if (k === 'lens') say({ lens: App.lens }); if (k === 'night') say({ time: App.night ? 'night' : App.dusk ? 'evening' : 'day' });
  });

  // clicks and drags beside the panels belong to Unreal
  let p0 = null, mv = 0; const mine = e => !e.target.closest('.float,dialog,#hits');
  addEventListener('contextmenu', e => e.preventDefault());
  el.addEventListener('pointerdown', e => { if (!mine(e)) return; document.activeElement?.blur(); p0 = [e.clientX, e.clientY]; mv = 0; el.setPointerCapture(e.pointerId); });
  el.addEventListener('pointermove', e => { if (!p0) return; const dx = e.clientX - p0[0], dy = e.clientY - p0[1]; mv += Math.abs(dx) + Math.abs(dy); p0 = [e.clientX, e.clientY]; if (mv > 5) say({ drag: [dx, dy] }); });
  el.addEventListener('pointerup', e => { if (!p0) return; p0 = null; if (mv <= 5) say({ click: [+(e.clientX / innerWidth).toFixed(5), +(e.clientY / innerHeight).toFixed(5)] }); });
  // sources open in the ordinary browser
  addEventListener('click', e => { const a = e.target.closest('a[href]'); if (a) { e.preventDefault(); if (/^https:/.test(a.href)) say({ open: a.href }); } }, true);
  // any walking key gives the mouse back to Unreal
  addEventListener('keydown', e => { if ($('#lb').open || /INPUT|TEXTAREA/.test(e.target.tagName)) return; const k = e.key; if (/^([wasd]|Arrow\w+|Tab|Escape| )$/i.test(k)) { e.preventDefault(); e.stopImmediatePropagation(); say({ walk: k }); } }, true);
})();
