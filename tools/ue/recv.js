// takes the arrays that export.js sends and writes them to the folder given
const http = require('http'), fs = require('fs'), path = require('path'), D = process.argv[2];
http.createServer((q, r) => { const h = { 'access-control-allow-origin': '*' }; if (q.method !== 'POST') { r.writeHead(200, h); return r.end('ok'); } const f = path.join(D, path.basename(decodeURIComponent(q.url))); q.pipe(fs.createWriteStream(f)).on('finish', () => { r.writeHead(200, h); r.end('ok'); }); }).listen(7701);
