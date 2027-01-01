// Photoreal layer, part 9: light that belongs to places and to things that move. After dark every lamp throws its own pool
// and every lit shop window its own patch on the sidewalk (one picture of the whole city from above); by day whatever moves near
// the viewer throws a real shadow (a second, small shadow map drawn for movers alone); cars carry their headlight beams along.
(() => {
  const R = App.real, Q = R.parts, { S, small } = Q, U = RS.U, LI = R.li = {}, TOP = 160;
  const one = new THREE.DataTexture(new Uint8Array([40, 20, 0, 0]), 1, 1); one.needsUpdate = true;
  Object.assign(U, { uLit: { value: one }, uLitB: { value: new THREE.Vector4(0, 0, 1, 1) }, uMs: { value: one }, uMm: { value: new THREE.Matrix4() }, uMk: { value: 0 } });
  RS.common += `
uniform sampler2D uLit;uniform highp sampler2D uMs;uniform vec4 uLitB;uniform mat4 uMm;uniform float uMk;
// light of the street lamps (r cool, g warm) and the shop windows (b) at a place in the city; a holds the height of the ground
vec3 lampAt(vec3 w,vec3 n){vec2 q=vec2((w.x-uLitB.x)/uLitB.z,(-w.z-uLitB.y)/uLitB.w),e=vec2(2.5/uLitB.z,2.5/uLitB.w);vec4 a=textureLod(uLit,q,0.);float hg=uLitB.z<2.?2.:w.y-a.a*${TOP}.,s=.62;
 if(abs(n.y)<.85&&uLitB.z>2.){vec2 g=vec2(dot(textureLod(uLit,q+vec2(e.x,0.),0.).rgb-textureLod(uLit,q-vec2(e.x,0.),0.).rgb,vec3(1.)),dot(textureLod(uLit,q+vec2(0.,e.y),0.).rgb-textureLod(uLit,q-vec2(0.,e.y),0.).rgb,vec3(1.)));float l=length(g);s+=.38*dot(vec2(n.x,-n.z),g)/max(l,1e-3)*smoothstep(0.,.05,l);}
 float u=mix(s,n.y>0.?1.:.2,smoothstep(.4,.95,abs(n.y)));vec3 L=a.r*vec3(1.,.86,.66)+a.g*vec3(1.,.66,.35);
 return L*1.9*smoothstep(12.5,6.,hg)*u+a.b*vec3(1.,.8,.55)*1.5*smoothstep(4.8,1.4,hg)*u+L*.16*smoothstep(45.,8.,hg)+vec3(.082,.075,.078);}
// 1 in the sun, 0 where something that moves stands in its way
float movers(vec3 w,vec3 n){if(uMk<.5)return 1.;vec3 q=(uMm*vec4(w+n*.05,1.)).xyz;vec2 b=min(q.xy,1.-q.xy);if(min(b.x,b.y)<0.||q.z>1.)return 1.;float t=1./float(textureSize(uMs,0).x),s=0.,z=q.z-.00035;float r=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))*6.283;mat2 m=mat2(cos(r),sin(r),-sin(r),cos(r));for(int i=0;i<6;i++){float f=(float(i)+.5)/6.,a=float(i)*2.4;s+=step(z,textureLod(uMs,q.xy+m*vec2(cos(a),sin(a))*sqrt(f)*1.7*t,0.).r);}return mix(1.,s/6.,smoothstep(0.,.06,min(b.x,b.y)));}
`;

  /* ---------- lamp light ---------- */
  // lamps: [x, y, height of the light, , radius of the globe]; small radius = the arm lamps with their white diodes
  LI.lamps = async globes => {
    const [x0, y0, w, h] = (b => [b.x, b.y, b.z, b.w])(U.uSvfB.value), px = small ? 3 : 1.55, W = Math.ceil(w / px), H = Math.ceil(h / px), sx = W / w, sy = H / h, A = new Float32Array(W * H * 3), rest = () => new Promise(r => setTimeout(r)); let t0 = performance.now(); const br = async () => { if (performance.now() - t0 > 9) { await rest(); t0 = performance.now(); } };
    const spot = (x, y, r, c, f) => { const i0 = Math.max(0, Math.floor((x - r - x0) * sx)), i1 = Math.min(W - 1, Math.ceil((x + r - x0) * sx)), j0 = Math.max(0, Math.floor((y - r - y0) * sy)), j1 = Math.min(H - 1, Math.ceil((y + r - y0) * sy)); for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const dx = (i + .5) / sx + x0 - x, dy = (j + .5) / sy + y0 - y, d = dx * dx + dy * dy; if (d < r * r) A[(j * W + i) * 3 + c] += f(d) * (1 - d / (r * r)); } };
    const seen = new Set(); for (const [x, y, z, , r] of globes) { const arm = r < .1, k = Math.round(x / (arm ? 2 : 1.4)) + ',' + Math.round(y / (arm ? 2 : 1.4)); if (seen.has(k)) continue; seen.add(k); const H_ = clamp(z - gz(x, y), 2.2, 11), q = hash(x * 3.3 + y * 1.7), a = arm ? .5 * (.82 + .36 * q) : .3, hh = H_ * H_; spot(x, y, H_ * 3.4, arm ? 0 : 1, d => a * (hh / (hh + d)) ** 1.5); await br(); }
    for (const f of R.fr.L) { if (!f.sh) continue; for (let i = 0; i < f.sh.length; i += 2) { const u0 = f.sh[i] / 10, u1 = f.sh[i + 1] / 10, n = Math.max(1, Math.round((u1 - u0) / 2.2)); if (hash(f.k * 1.3 + i) < .1) continue; const a = .17 * (.55 + .8 * hash(f.k * 3.7 + i)); for (let m = 0; m < n; m++) { const p = f.F.P(u0 + (u1 - u0) * (m + .5) / n, 0, 1.1 + (f.d || 0)); spot(p[0], -p[2], 5.2, 2, d => a * Math.exp(-d / 5.5)); } } await br(); }
    const D = new Uint8Array(W * H * 4), G = 4, gw = Math.ceil(W / G) + 2, gh = Math.ceil(H / G) + 2, Z = new Float32Array(gw * gh); for (let j = 0; j < gh; j++) { for (let i = 0; i < gw; i++) Z[j * gw + i] = gz(x0 + i * G / sx, y0 + j * G / sy); await br(); }
    for (let j = 0; j < H; j++) { const v = (j + .5) / G, J = v | 0, fj = v - J; for (let i = 0; i < W; i++) { const u = (i + .5) / G, I = u | 0, fi = u - I, o = J * gw + I, b = j * W + i; for (let c = 0; c < 3; c++) D[b * 4 + c] = Math.min(255, A[b * 3 + c] * 255 + .5); D[b * 4 + 3] = clamp(((Z[o] * (1 - fi) + Z[o + 1] * fi) * (1 - fj) + (Z[o + gw] * (1 - fi) + Z[o + gw + 1] * fi) * fj) / TOP * 255 + .5, 0, 255); } await br(); }
    const t = new THREE.DataTexture(D, W, H); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; ren.initTexture(t); U.uLit.value = t; U.uLitB.value.set(x0, y0, w, h); LI.size = [W, H];
  };

  /* ---------- shadows of whatever moves ---------- */
  const MS = new THREE.Scene(), oc = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 400), pairs = []; let mt; MS.matrixWorldAutoUpdate = false;
  const flat = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide });
  // o: a mesh (or instanced mesh) that is drawn in the city; its shadow shares everything with it. m: a material of its own where the shape is made in the shader
  LI.cast = (o, m = flat) => { const q = o.isInstancedMesh ? new THREE.InstancedMesh(o.geometry, m, 1) : new THREE.Mesh(o.geometry, m); if (o.isInstancedMesh) q.instanceMatrix = o.instanceMatrix; q.matrixWorld = o.matrixWorld; q.matrixAutoUpdate = q.matrixWorldAutoUpdate = false; q.frustumCulled = false; pairs.push([o, q]); MS.add(q); };
  LI.castAll = g => g.traverse(o => { if (o.isMesh && o.receiveShadow) LI.cast(o); });
  const shown = o => { for (; o; o = o.parent) if (!o.visible) return false; return true; }, V = new THREE.Vector3(), B = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);
  LI.shadow = () => {
    const st = App.view === 'street', on = U.uNight.value < .5 && pairs.length && (st || C.r < 420); U.uMk.value = on ? 1 : 0; if (!on) return;
    if (!mt) { const K = small ? 1024 : 2048; mt = new THREE.WebGLRenderTarget(K, K); mt.depthTexture = new THREE.DepthTexture(K, K, THREE.UnsignedIntType); mt.depthTexture.minFilter = mt.depthTexture.magFilter = THREE.NearestFilter; U.uMs.value = mt.depthTexture; }
    const h = st ? 62 : clamp(C.r * .6, 60, 170), s = R.sun(), e = h * 2 / mt.width; let fx, fy, fz; if (st) { cam.getWorldDirection(V); const l = Math.hypot(V.x, V.z) || 1; fx = cam.position.x + V.x / l * h * .78; fz = cam.position.z + V.z / l * h * .78; fy = cam.position.y; } else { fx = C.t[0]; fz = -C.t[1]; fy = gz(C.t[0], C.t[1]); }
    oc.left = oc.bottom = -h; oc.right = oc.top = h; oc.near = 1; oc.far = 420; oc.up.set(0, 0, -1); oc.position.set(0, 0, 0); oc.lookAt(-s[0], -s[1], -s[2]); oc.updateMatrixWorld(); V.set(fx, fy, fz).applyQuaternion(oc.quaternion.clone().invert()); V.x = Math.round(V.x / e) * e; V.y = Math.round(V.y / e) * e; V.z += 200; oc.position.copy(V.applyQuaternion(oc.quaternion)); oc.updateProjectionMatrix(); oc.updateMatrixWorld();
    U.uMm.value.copy(B).multiply(oc.projectionMatrix).multiply(oc.matrixWorldInverse);
    pairs.forEach(([o, q]) => { q.visible = o.count !== 0 && shown(o); if (o.isInstancedMesh) q.count = o.count; });
    const t = ren.getRenderTarget(); ren.setRenderTarget(mt); ren.clear(); ren.render(MS, oc); ren.setRenderTarget(t);
  };

  /* ---------- headlights ---------- */
  let beam; LI.beams = n => {
    const cv = document.createElement('canvas'); cv.width = 256; cv.height = 128; const x = cv.getContext('2d'), d = x.createImageData(256, 128); for (let j = 0; j < 128; j++) for (let i = 0; i < 256; i++) { const u = i / 255 * 19, v = (j / 127 - .5) * 9; let s = 0; [-.62, .62].forEach(c => { const a = .42 + u * .13, k = (v - c - u * .02) / a; s += Math.exp(-k * k) * Math.min(1, u / 1.6) * Math.exp(-u / 6.2) * 1.05; }); s *= 1 - Math.max(0, u - 13) / 6; const b = (j * 256 + i) * 4; d.data[b] = d.data[b + 1] = d.data[b + 2] = 255; d.data[b + 3] = clamp(s, 0, 1) * 255; } x.putImageData(d, 0, 0);
    const t = new THREE.CanvasTexture(cv); beam = new THREE.InstancedMesh(new THREE.PlaneGeometry(19, 9).rotateX(-Math.PI / 2).rotateY(Math.PI).translate(-11.7, .03, 0), new THREE.MeshBasicMaterial({ map: t, color: new THREE.Color(.13, .12, .1), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -16, polygonOffsetUnits: -24 }), n); beam.frustumCulled = false; beam.count = 0; beam.userData.noCast = true; S.add(beam); return beam; };
  LI.beam = () => beam;
})();
