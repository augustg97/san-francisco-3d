// node shot.js '<json steps>' ; steps: {js, wait, out}
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const root = process.env.ROOT || '/home/user/sf/site', T = { html: 'text/html', js: 'text/javascript', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', bin: 'application/octet-stream' };
const srv = http.createServer((q, r) => { let p = decodeURIComponent(q.url.split('?')[0]); if (p === '/') p = '/index.html'; const f = path.join(root, p); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[f.split('.').pop()] || 'text/plain' }); r.end(d); }); });
(async () => {
  await new Promise(k => srv.listen(0, k)); const port = srv.address().port, S = JSON.parse(process.argv[2]), W = +(process.env.W || 1440), H = +(process.env.H || 860);
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const c = await b.newContext({ viewport: { width: W, height: H }, colorScheme: process.env.DARK ? 'dark' : 'light', isMobile: !!process.env.MOB, hasTouch: !!process.env.MOB }); const p = await c.newPage(); p.setDefaultTimeout(600000);
  p.on('console', m => { if (['error', 'warning', 'log'].includes(m.type()) && !/GPU stall|GL Driver/.test(m.text())) console.log('[' + m.type() + ']', m.text().slice(0, 400)); }); p.on('pageerror', e => console.log('[pageerror]', e.message, (e.stack || '').split('\n')[1]));
  await p.route('**/three@0.159.0/**', r => r.fulfill({ path: __dirname + '/three.min.js', contentType: 'text/javascript' }));
  await p.route(/photos\//, r => { const f = root + new URL(r.request().url()).pathname; fs.existsSync(f) ? r.continue() : r.fulfill({ contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="400"><rect width="600" height="400" fill="#b8bfc0"/></svg>' }); });
  if (process.env.LITE) await p.route(/real-shaders\.js/, r => r.abort());
  await p.goto(`http://localhost:${port}/`);
  for (const s of S) { const t = Date.now(); if (s.js) { const r = await p.evaluate(s.js); if (r !== undefined && r !== null) console.log(JSON.stringify(r)); } if (s.until) await p.waitForFunction(s.until, null, { timeout: 900000, polling: 500 }); if (s.wait) await p.waitForTimeout(s.wait); if (s.click) await p.click(s.click); if (s.type) await p.keyboard.type(s.type); if (s.out) { await p.screenshot({ path: s.out, timeout: 300000 }); console.log(s.out, ((Date.now() - t) / 1000).toFixed(1) + 's'); } }
  await b.close(); srv.close();
})().catch(e => { console.error(e); process.exit(1); });
