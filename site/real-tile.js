/* San Francisco in 3D: one square of street, unpacked beside the page. Sends back plain pixels for every mip level. */
onmessage = async e => {
  const { id, b, n } = e.data;
  try {
    const im = await createImageBitmap(b, { resizeWidth: n, resizeHeight: n, resizeQuality: 'high', colorSpaceConversion: 'none' }), c = new OffscreenCanvas(n, n), x = c.getContext('2d', { willReadFrequently: true });
    x.drawImage(im, 0, 0); im.close(); let a = new Uint8Array(x.getImageData(0, 0, n, n).data.buffer), w = n; const L = [a];
    // halve in squared values, close to what the card does in linear light
    while (w > 1) { const h = w >> 1, o = new Uint8Array(h * h * 4); for (let j = 0, q = 0; j < h; j++) for (let i = 0; i < h; i++, q += 4) { const p = (j * 2 * w + i * 2) * 4, r = p + w * 4; for (let k = 0; k < 3; k++) { const s = a[p + k], t = a[p + 4 + k], u = a[r + k], v = a[r + 4 + k]; o[q + k] = Math.sqrt((s * s + t * t + u * u + v * v) / 4) + .5; } o[q + 3] = 255; } L.push(o); a = o; w = h; }
    postMessage({ id, L }, L.map(v => v.buffer));
  } catch (_) { postMessage({ id, L: null }); }
};
