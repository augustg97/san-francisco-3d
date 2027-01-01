// a builder beside the page: gets a few fronts or the equipment of a few roofs, sends back finished shapes (the same real-build.js and real-roofs.js that the page has)
self.document = { createElement: () => new OffscreenCanvas(1, 1), fonts: self.fonts };
importScripts('three.min.js', 'base.js');
const gz = () => 0, RS = { inject: m => m, glass: '' }, App = { real: { solidM: {}, parts: { U: {}, S: null, small: /small/.test(location.search), frame3: frame3_, lin: c => { const k = new THREE.Color(c); return [k.r, k.g, k.b]; } } } };
importScripts('real-build.js', 'real-roofs.js');
App.real.bd.err = (e, f) => console.warn('front', f.k, e.message);
const face = new FontFace('Overpass', "url(real/type/overpass.woff2)", { weight: '400 700' });
Promise.all([App.real.type(), face.load().then(f => self.fonts.add(f)).catch(() => 0)]).then(() => {
  onmessage = async ({ data: d }) => { let o = null; try { o = App.real.bd.make(d.rf ? d.L : await whole(d.u, d.L), d.lo, d.rf); if (o.S) o.S.im = await createImageBitmap(o.S.im, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); } catch (e) { console.warn('builder', e.message); } const T = []; if (o) { [o.W, o.G, o.T, o.S].forEach(q => q && Object.values(q).forEach(a => { if (a.buffer) T.push(a.buffer); else if (a.close) T.push(a); })); } postMessage({ id: d.id, o }, T); };
  postMessage({ ready: 1 });
});
