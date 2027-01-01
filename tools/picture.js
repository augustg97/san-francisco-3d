// takes pictures of building fronts in the real page, as someone across the street would see them.
//   node tools/picture.js 625              front 625
//   node tools/picture.js buildings/bush-st/1011-352.json     every street front of that building
//   options: out=pictures  size=1280x800  away=14 (meters)  side=0 (meters along the wall)  site=site  night=1
// needs: npm install playwright && npx playwright install chromium. Without a graphics card the first picture takes 2 to 4 minutes, each further one about half a minute.
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib');
const A = process.argv.slice(2), opt = Object.fromEntries(A.filter(a => /^\w+=/.test(a)).map(a => a.split('='))), root = path.resolve(__dirname, '..', opt.site || 'site'), out = path.resolve(opt.out || 'pictures'), [W, H] = (opt.size || '1280x800').split('x').map(Number);
const F = JSON.parse(zlib.gunzipSync(Buffer.from(JSON.parse(fs.readFileSync(root + '/data/fronts.json')).z, 'base64'))), by = new Map(F.map(f => [f.k, f]));
const want = A.filter(a => !/^\w+=/.test(a)).flatMap(a => /\.json$/.test(a) ? JSON.parse(fs.readFileSync(a)).fronts.map(f => f.front) : [a]).filter(k => by.has(k) || console.log('no front', k));
const T = { html: 'text/html', js: 'text/javascript', json: 'application/json', webp: 'image/webp', png: 'image/png' };
const srv = http.createServer((q, r) => { const p = path.join(root, path.normalize(decodeURIComponent(q.url.split('?')[0])).replace(/\/$/, '/index.html')); if (!p.startsWith(root)) { r.writeHead(403); return r.end(); } fs.readFile(p, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': T[p.split('.').pop()] || 'application/octet-stream' }); r.end(e ? '' : d); }); });
(async () => { if (!want.length) { console.log('nothing to picture'); return; } fs.mkdirSync(out, { recursive: true }); await new Promise(k => srv.listen(0, '127.0.0.1', k));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await (await b.newContext({ viewport: { width: W, height: H } })).newPage(), log = [];
  p.on('pageerror', e => log.push(e.message)); await p.route('**/three@0.159.0/**', r => r.fulfill({ path: __dirname + '/three.min.js', contentType: 'text/javascript' }));
  await p.goto(`http://127.0.0.1:${srv.address().port}/`); const until = s => p.waitForFunction(s, null, { timeout: 420000, polling: 400 }); await until(`typeof App!=="undefined"&&App.B&&App.B.length>1800&&!document.querySelector("#load")`); await until('App.real&&App.real.on||App.plain'); if (await p.evaluate('!!App.plain')) throw Error('the page fell back to its plain view');
  await p.evaluate("App.noAdapt=1;document.body.classList.add('shut');App.resize();0"); await p.evaluate('window.__flow=App.real.fr.flow;App.real.fr.flow=()=>0;0'); // only this tool builds the fronts: the page would ask for less detail and undo it if (opt.night) await p.evaluate('App.setNight(true);0');
  console.log('page ready after', Math.round(process.uptime()), 's');
  const small = on => p.setViewportSize(on ? { width: 320, height: 200 } : { width: W, height: H }); // everything loads much faster behind a small picture
  let tries = 0; for (const k of want) { await small(true); const f = by.get(k), dx = f.e[0] - f.a[0], dy = f.e[1] - f.a[1], L = Math.hypot(dx, dy), t = [dx / L, dy / L], n = [dy / L, -dx / L], away = +(opt.away || Math.min(16, Math.max(9, L * .7))), s = L / 2 + +(opt.side || 0), x = f.a[0] + t[0] * s + n[0] * away, y = f.a[1] + t[1] * s + n[1] * away;
    await p.evaluate(`App.stand(${x},${y},${Math.atan2(-n[1], -n[0])});0`); await p.waitForTimeout(900); await p.evaluate("C.pos=C.look=null;0");
    for (let i = 0, ok = 0; i < 160 && ok < 2; i++, tries = i) { const q = await p.evaluate(`(()=>{const c=cam.position,t=performance.now();let g=1;while(g&&performance.now()-t<900)g=__flow(c.x,-c.z,110,60,3000);const L=App.real.fr.cells().filter(c=>c.q<109);return L.length&&L.every(c=>c.lv>=(c.q<60?2:1))})()`); ok = q ? ok + 1 : 0; if (process.env.DEBUG) console.log(i, Math.round(process.uptime()), q); await p.waitForTimeout(150); }
    console.log('front', k, 'loaded after', Math.round(process.uptime()), 's,', tries, 'steps'); await p.evaluate('C.pos=C.look=null;ren.shadowMap.needsUpdate=true;0'); await p.waitForTimeout(900); await small(false);
    // read straight from the 3D canvas, right after the page has drawn it: page.screenshot never gets its turn on a slow machine
    const shot = () => p.evaluate("App.resize(),new Promise(k=>requestAnimationFrame(()=>k(ren.domElement.toDataURL('image/png'))))");
    fs.writeFileSync(`${out}/${k}.png`, Buffer.from((await shot()).split(',')[1], 'base64')); console.log(`${out}/${k}.png  building ${f.b}  after ${Math.round(process.uptime())} s`); }
  if (log.length) { console.log('errors on the page:\n' + [...new Set(log)].slice(0, 8).join('\n')); process.exitCode = 1; } await b.close(); srv.close(); })().catch(e => { console.error(e.message); process.exit(1); });
