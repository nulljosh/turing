// The Turing machine, for real: a tape of cells running off both sides, and a reading head holding one of them.
// Drawn many times with the lamp moved a little each time, then averaged, which is what makes the shadows soft.
(function () {
  var q = new URLSearchParams(location.search), size = +(q.get('s') || 1024), T = THREE, n = +(q.get('n') || 24);
  var num = function (k, d) { return q.has(k) ? +q.get(k) : d; }, lin = function (c, m) { return new T.Color(c).convertSRGBToLinear().multiplyScalar(m || 1); };
  var r = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setSize(size, size);
  r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap; r.outputEncoding = T.sRGBEncoding; r.physicallyCorrectLights = false;
  var sc = new T.Scene(), env = new T.Scene(); env.background = lin('#4a9ccb', .5);
  [[0, 7, 3, 9, 4, '#ffffff', 3.2], [-7, 2, 3, 3, 7, '#dcefff', 1.6], [7, 1, 3, 3, 7, '#ffe0c2', 1.1], [0, -6, 2, 9, 3, '#0f5a8c', .8]].forEach(function (p) {
    var m = new T.Mesh(new T.PlaneGeometry(p[3], p[4]), new T.MeshBasicMaterial({ color: lin(p[5], p[6]), side: 2 })); m.position.set(p[0], p[1], p[2]); m.lookAt(0, 0, 0); env.add(m); });
  sc.environment = new T.PMREMGenerator(r).fromScene(env, .03).texture;
  function clean(shape) { var pts = shape.getPoints(28).filter(function (p, i, all) { var o = all[(i + 1) % all.length]; return p.distanceTo(o) > 1e-4; }); return pts; }
  function rounded(P, w, h, rad, cx, cy) { var s = new T.Path(), x = cx - w / 2, y = cy - h / 2; s.moveTo(x + rad, y); s.lineTo(x + w - rad, y); s.absarc(x + w - rad, y + rad, rad, -Math.PI / 2, 0); s.absarc(x + w - rad, y + h - rad, rad, 0, Math.PI / 2); s.absarc(x + rad, y + h - rad, rad, Math.PI / 2, Math.PI); s.absarc(x + rad, y + rad, rad, Math.PI, Math.PI * 1.5); return new P(clean(s)); }
  function solid(shape, d, bev, color, rough, glow) {
    var g = new T.ExtrudeGeometry(shape, { depth: d - 2 * bev, bevelEnabled: true, bevelSize: bev, bevelOffset: -bev, bevelThickness: bev, bevelSegments: 10, curveSegments: 28 }); g.translate(0, 0, bev);
    var m = new T.Mesh(g, new T.MeshPhysicalMaterial({ color: lin(color), roughness: rough, clearcoat: .5, clearcoatRoughness: .2, envMapIntensity: num('e', .5), emissive: lin(glow || '#000'), emissiveIntensity: glow ? .35 : 0 }));
    m.castShadow = m.receiveShadow = true; return m; }
  var machine = new T.Group(); sc.add(machine);
  var ty = num('ty', .8), tape = solid(rounded(T.Shape, 18, 1.62, .1, 0, ty), .26, .05, '#f2f8fc', .45); machine.add(tape);
  var cols = ['#1fa8a1', '#f3c21f', '#1fa8a1', '#3a8fe0', '#ff7a0f', '#ee604e', '#f3c21f', '#1fa8a1', '#3a8fe0'];
  cols.forEach(function (c, i) { var lit = i === 4, w = lit ? 1.24 : 1.08, k = solid(rounded(T.Shape, w, w, .28, 0, 0), lit ? .56 : .36, .11, c, .2, lit && '#ff7a0f'); k.position.set((i - 4) * 1.42 + (i > 4 ? .16 : i < 4 ? -.16 : 0), ty, .2); machine.add(k); });
  // the head, one piece: a square eye around the cell it reads, and the leg it stands on. Together they and the tape are a T
  var W = 1.06, L = .78, top = ty + W, bot = num('bot', -2.62), rr = .42, f = .26, neck = ty - W, h = new T.Shape();
  h.moveTo(-L + rr, bot); h.lineTo(L - rr, bot); h.absarc(L - rr, bot + rr, rr, -Math.PI / 2, 0); h.lineTo(L, neck - f + .1); h.quadraticCurveTo(L, neck + .06, W - .1, neck + .2); h.quadraticCurveTo(W, neck + .26, W, neck + .46);
  h.lineTo(W, top - rr); h.absarc(W - rr, top - rr, rr, 0, Math.PI / 2); h.lineTo(-W + rr, top); h.absarc(-W + rr, top - rr, rr, Math.PI / 2, Math.PI); h.lineTo(-W, neck + .46); h.quadraticCurveTo(-W, neck + .26, -W + .1, neck + .2); h.quadraticCurveTo(-L, neck + .06, -L, neck - f + .1);
  h.lineTo(-L, bot + rr); h.absarc(-L + rr, bot + rr, rr, Math.PI, Math.PI * 1.5);
  h = new T.Shape(clean(h)); h.holes.push(rounded(T.Path, 1.42, 1.42, .34, 0, ty));
  var head = solid(h, .7, .1, '#ffffff', .28); head.position.z = .12; machine.add(head);
  var wall = new T.Mesh(new T.PlaneGeometry(80, 80), new T.MeshStandardMaterial({ color: lin(q.get('bg') || '#11477f'), roughness: 1, envMapIntensity: .35 })); wall.position.z = -num('w', 1.5); wall.receiveShadow = true; sc.add(wall);
  machine.rotation.set(num('rx', -.12), num('ry', -.42), num('rz', 0)); machine.position.set(num('x', 0), num('y', .35), 0);
  var key = new T.DirectionalLight('#ffffff', num('k', .98)); key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.bias = -.0012; key.shadow.normalBias = .02;
  Object.assign(key.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8, near: 1, far: 24 }); sc.add(key);
  sc.add(new T.AmbientLight('#c4e2f2', num('a', .32)));
  var cam = new T.PerspectiveCamera(num('f', 24), 1, .1, 60); cam.position.set(0, 0, num('z', 13.4)); cam.lookAt(0, 0, 0);
  var out = document.createElement('canvas'); out.width = out.height = size; document.body.appendChild(out); var c = out.getContext('2d');
  (function draw(i) {  // one lamp position per turn, so the page never blocks
    if (i === n) { window.done = true; return; }
    var t = i * 2.39996, d = Math.sqrt((i + .5) / n) * 1.5; key.position.set(-3.2 + Math.cos(t) * d, 6.4 + Math.sin(t) * d, 7.4);
    cam.setViewOffset(size, size, (i % 5) / 5 - .4, (i % 7) / 7 - .43, size, size); r.render(sc, cam); c.globalAlpha = 1 / (i + 1); c.drawImage(r.domElement, 0, 0);
    setTimeout(draw, 0, i + 1);
  })(0);
})();
