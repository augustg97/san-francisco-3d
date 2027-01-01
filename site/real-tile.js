/* San Francisco in 3D: unpacks beside the page: squares of street (back come plain pixels for every mip level), packed data, pictures in strips. */
importScripts('base.js');
const gun = async s => { const r = atob(s), a = new Uint8Array(r.length); for (let i = 0; i < r.length; i++) a[i] = r.charCodeAt(i); return new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); };
onmessage = async e => {
  const { id, b, n, z, im: pic } = e.data;
  try {
    if (z) { const j = await fetch(z).then(r => r.json()), L = await gun(j.z); delete j.z; postMessage({ id, L: { j, b: L } }, [L]); return; }
    if (pic) { const q = await createImageBitmap(await fetch(pic).then(r => r.blob()), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), L = await cut(q, q.width, q.height); postMessage({ id, L }, bites(L)); return; }
    const im = await createImageBitmap(b, { resizeWidth: n, resizeHeight: n, resizeQuality: 'high', colorSpaceConversion: 'none' }), c = new OffscreenCanvas(n, n), x = c.getContext('2d', { willReadFrequently: true });
    x.drawImage(im, 0, 0); im.close(); let a = new Uint8Array(x.getImageData(0, 0, n, n).data.buffer), w = n; const L = [a];
    // halve in squared values, close to what the card does in linear light
    while (w > 1) { const h = w >> 1, o = new Uint8Array(h * h * 4); for (let j = 0, q = 0; j < h; j++) for (let i = 0; i < h; i++, q += 4) { const p = (j * 2 * w + i * 2) * 4, r = p + w * 4; for (let k = 0; k < 3; k++) { const s = a[p + k], t = a[p + 4 + k], u = a[r + k], v = a[r + 4 + k]; o[q + k] = Math.sqrt((s * s + t * t + u * u + v * v) / 4) + .5; } o[q + 3] = 255; } L.push(o); a = o; w = h; }
    postMessage({ id, L }, L.map(v => v.buffer));
  } catch (_) { postMessage({ id, L: null }); }
};
