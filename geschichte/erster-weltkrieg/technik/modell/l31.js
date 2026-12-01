/* 3D-Modell des Marine-Luftschiffs L 31 (LZ 72, Typ R) für die Seite „Technik im Modell“ (01.12.2026).
   Geometrie übernommen aus dem claude.ai-Entwurf „Zeppelin L 31 3D“ (01.12.2026),
   Steuerung, Farben und Laden nach dem Muster des Lützow-Modells (modell/luetzow.js).
   Maßstab: 1 Einheit = 1 m. Hüllenform, Gondeln, Leitwerk, Kiel, Tanks und Propeller sind angenähert;
   Zahl, Größe und Anordnung der Bomben sind schematisch.
   Benötigt modell/vendor/three-0.159.0.min.js (MIT-Lizenz, siehe three-LICENSE.txt). */
(function () {
  "use strict";
  const root = document.getElementById("l31");
  if (!root) return;
  const cv = root.querySelector("canvas");
  const msg = root.querySelector(".zp-msg");
  const labels = ["0", "1", "2", "3", "4", "5", "6"].map((k) => root.querySelector('[data-label="' + k + '"]'));
  const reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const state = { spin: !reduce, props: !reduce, xray: false, bombs: false, mg: false };
  const VIEWS = {
    drei: { theta: 0.7, phi: 1.25, dist: 255 },
    seite: { theta: 0.0, phi: 1.57, dist: 220 },
    vorne: { theta: Math.PI / 2, phi: 1.45, dist: 120 },
    oben: { theta: 0.0, phi: 0.06, dist: 225 },
    heck: { theta: -2.2, phi: 1.3, dist: 205 },
    unten: { theta: 0.4, phi: 2.35, dist: 205 }
  };
  const c = { theta: 0.7, phi: 1.25, dist: 255, tTheta: 0.7, tPhi: 1.25, tDist: 255 };
  const HUELLE = "#B9BDC2";
  function fail(text) { if (msg) { msg.textContent = text; msg.hidden = false; } }
  const T = window.THREE;
  if (!T) { fail("Das 3D-Modell konnte nicht geladen werden."); return; }
  let renderer;
  try { renderer = new T.WebGLRenderer({ canvas: cv, antialias: true }); }
  catch (e) { fail("WebGL ist in diesem Browser nicht verfügbar."); return; }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;

  const scene = new T.Scene();
  scene.background = new T.Color(0x15181c);
  scene.fog = new T.Fog(0x15181c, 600, 1400);
  const cam = new T.PerspectiveCamera(32, 1, 1, 3000);

  const hemi = new T.HemisphereLight(0xdfe8f5, 0x2e3238, 1.05);
  scene.add(hemi);
  const key = new T.DirectionalLight(0xfff1dc, 2.3);
  key.position.set(150, 260, 120);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera;
  sc.left = -120; sc.right = 120; sc.top = 120; sc.bottom = -120; sc.near = 10; sc.far = 800;
  key.shadow.bias = -0.0004;
  key.shadow.normalBias = 0.3;
  scene.add(key);
  const fill = new T.DirectionalLight(0x9fb4d0, 0.6);
  fill.position.set(-200, -60, -150);
  scene.add(fill);

  /* Boden als Maßstabshilfe, 70 m unter der Schiffsachse */
  const GROUND = -70;
  const groundMat = new T.MeshStandardMaterial({ color: 0x20252b, roughness: 1 });
  const ground = new T.Mesh(new T.CircleGeometry(700, 96), groundMat);
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = GROUND;
  ground.receiveShadow = true;
  scene.add(ground);
  let envMesh = null;

  const std = (c, r, m, extra) => new T.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: m || 0 }, extra || {}));
  const mats = {
    car: std(0x5d6268, 0.55, 0.45),
    alu: std(0xb7bcc2, 0.4, 0.7),
    dark: std(0x1c1d1f, 0.7, 0.3),
    wood: std(0x6b4a2b, 0.6, 0),
    glass: std(0x2a3a48, 0.2, 0.3),
    cell: std(0xe8dcb0, 0.8, 0, { transparent: true, opacity: 0.0, depthWrite: false }),
    mg: std(0x2a2c2f, 0.5, 0.5),
    bomb: std(0x3a3d40, 0.5, 0.5),
    inc: std(0x6b5a3a, 0.6, 0.2)
  };
  const envMat = std(HUELLE, 0.75, 0.15, { transparent: true, opacity: 1, side: T.DoubleSide, flatShading: true });
  const accent = new T.Color(0xf0a04b);

  const add = (parent, geo, mat) => {
    const m = new T.Mesh(geo, mat);
    m.castShadow = true; m.receiveShadow = true;
    parent.add(m);
    return m;
  };
  const rod = (parent, a, b, r, mat) => {
    const A = new T.Vector3(a[0], a[1], a[2]);
    const B = new T.Vector3(b[0], b[1], b[2]);
    const d = B.clone().sub(A);
    const m = add(parent, new T.CylinderGeometry(r, r, d.length(), 6), mat);
    m.position.copy(A).add(B).multiplyScalar(0.5);
    m.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), d.normalize());
    return m;
  };

  const ship = new T.Group();
  scene.add(ship);

  // Hüllenprofil (x: Bug +), Länge 198 m, größter Durchmesser 23,9 m, 25-eckiger Querschnitt (angenähert)
  const R = 11.95, XN = 99, XT = -99;
  const rad = (x) => {
    if (x > 35) { const t = Math.min(1, (x - 35) / (XN - 35)); return R * Math.sqrt(Math.max(0, 1 - t * t)); }
    if (x < -15) { const t = Math.min(1, (-15 - x) / (-15 - XT)); return R * Math.pow(Math.max(0, 1 - Math.pow(t, 1.8)), 0.8); }
    return R;
  };
  {
    const prof = [];
    for (let i = 0; i <= 160; i++) {
      const x = XT + (XN - XT) * i / 160;
      prof.push(new T.Vector2(Math.max(0.001, rad(x)), x));
    }
    const g = new T.LatheGeometry(prof, 25);
    g.rotateZ(-Math.PI / 2);
    const env = add(ship, g, envMat);
    env.castShadow = true;
    envMesh = env;
  }

  // Gerippe: Hauptringe alle 10 m, Längsträger
  const frame = new T.Group();
  ship.add(frame);
  const ringXs = [];
  for (let x = -95; x <= 95; x += 10) ringXs.push(x);
  ringXs.forEach((x) => {
    const r = rad(x);
    if (r < 0.8) return;
    const tor = new T.Mesh(new T.TorusGeometry(r - 0.15, 0.12, 4, 25), mats.alu);
    tor.rotation.y = Math.PI / 2;
    tor.position.x = x;
    frame.add(tor);
  });
  const lineMat = new T.LineBasicMaterial({ color: 0x8e959c, transparent: true, opacity: 0.0 });
  for (let k = 0; k < 25; k++) {
    const a = k * Math.PI * 2 / 25;
    const pts = [];
    for (let i = 0; i <= 80; i++) {
      const x = XT + 1 + (XN - XT - 2) * i / 80;
      const r = rad(x) - 0.2;
      pts.push(new T.Vector3(x, Math.cos(a) * r, Math.sin(a) * r));
    }
    frame.add(new T.Line(new T.BufferGeometry().setFromPoints(pts), lineMat));
  }
  // 19 Gaszellen
  for (let i = 0; i < ringXs.length - 1; i++) {
    const xc = (ringXs[i] + ringXs[i + 1]) / 2;
    const r = rad(xc) * 0.93;
    if (r < 1) continue;
    const cell = new T.Mesh(new T.SphereGeometry(1, 24, 16), mats.cell);
    cell.scale.set(4.7, r, r);
    cell.position.x = xc;
    frame.add(cell);
  }

  // Kiel mit Laufgang (dreieckiger Querschnitt, angenähert)
  const keel = new T.Group();
  ship.add(keel);
  for (let x = -75; x < 85; x += 5) {
    const xc = x + 2.5, yb = -rad(xc) + 0.5;
    [-1.3, 1.3].forEach((z) => rod(keel, [x, yb, z], [x + 5, -rad(x + 5) + 0.5, z], 0.08, mats.alu));
    rod(keel, [x, -rad(x) + 2.9, 0], [x + 5, -rad(x + 5) + 2.9, 0], 0.08, mats.alu);
    rod(keel, [x, -rad(x) + 0.5, -1.3], [x, -rad(x) + 2.9, 0], 0.05, mats.alu);
    rod(keel, [x, -rad(x) + 0.5, 1.3], [x, -rad(x) + 2.9, 0], 0.05, mats.alu);
    const walk = add(keel, new T.BoxGeometry(5, 0.08, 0.5), mats.wood);
    walk.position.set(xc, yb + 0.1, 0);
  }
  // Kraftstofftanks im Kiel
  [-55, -45, 40, 50, 60].forEach((x) => {
    const tk = add(keel, new T.CylinderGeometry(0.55, 0.55, 3.2, 14), mats.alu);
    tk.rotation.z = Math.PI / 2;
    tk.position.set(x, -rad(x) + 1.6, 0.6);
  });

  // Bombenlast im mittleren Kiel: 8 × 300 kg, 40 × 100 kg, 120 × 10 kg Brandbomben (Anordnung angenähert)
  const bombs = new T.Group();
  ship.add(bombs);
  const dm = new T.Object3D();
  const bombGeo = (len, dia) => {
    const g = new T.CylinderGeometry(dia / 2, dia / 2 * 0.6, len, 14);
    g.rotateZ(Math.PI / 2);
    return g;
  };
  const big = new T.InstancedMesh(bombGeo(1.9, 0.45), mats.bomb, 8);
  let n = 0;
  [-0.55, 0.55].forEach((z) => { [-8, -5.8, -3.6, -1.4].forEach((x) => { dm.position.set(x, -R + 1.7, z); dm.updateMatrix(); big.setMatrixAt(n++, dm.matrix); }); });
  bombs.add(big);
  const mid = new T.InstancedMesh(bombGeo(1.3, 0.3), mats.bomb, 40);
  n = 0;
  [-0.55, 0.55].forEach((z) => { for (let i = 0; i < 20; i++) { dm.position.set(1.2 + i * 1.45, -R + 1.7, z); dm.updateMatrix(); mid.setMatrixAt(n++, dm.matrix); } });
  bombs.add(mid);
  const inc = new T.InstancedMesh(new T.CylinderGeometry(0.08, 0.08, 0.6, 8), mats.inc, 120);
  n = 0;
  [-0.75, -0.25, 0.25, 0.75].forEach((z) => { for (let i = 0; i < 30; i++) { const x = -27 + i * 0.58; dm.position.set(x, -rad(x) + 1.3, z); dm.updateMatrix(); inc.setMatrixAt(n++, dm.matrix); } });
  bombs.add(inc);
  // Bombenklappen an der Unterseite
  const doors = add(ship, new T.BoxGeometry(56, 0.1, 1.8), mats.car);
  doors.position.set(2, -R - 0.02, 0);

  // Propeller: 4-flügelig, Lorenzen (Durchmesser angenähert)
  const props = [];
  const makeProp = (parent, x, y, z) => {
    const p = new T.Group();
    p.position.set(x, y, z);
    parent.add(p);
    add(p, new T.SphereGeometry(0.25, 10, 8), mats.dark);
    for (let k = 0; k < 4; k++) {
      const bl = add(p, new T.BoxGeometry(0.12, 2.6, 0.35), mats.wood);
      const a = k * Math.PI / 2;
      bl.position.set(0, Math.cos(a) * 1.35, Math.sin(a) * 1.35);
      bl.rotation.x = -a;
    }
    props.push(p);
    return p;
  };

  // MG-Stände: Material wird bei „MG-Stände“ hervorgehoben
  const mgMeshes = [];
  const mgAt = (parent, x, y, z, dir) => {
    const g = new T.Group();
    g.position.set(x, y, z);
    g.rotation.y = dir || 0;
    parent.add(g);
    const jacket = add(g, new T.CylinderGeometry(0.09, 0.09, 1.0, 10), mats.mg);
    jacket.rotation.z = Math.PI / 2;
    jacket.position.x = 0.5;
    const rec = add(g, new T.BoxGeometry(0.4, 0.18, 0.16), mats.mg);
    rec.position.x = -0.1;
    mgMeshes.push(jacket, rec);
  };

  // Gondel-Bauform: Kasten mit gerundetem Bug
  const gondola = (len, w, h) => {
    const g = new T.Group();
    add(g, new T.BoxGeometry(len, h, w), mats.car);
    const nose = add(g, new T.SphereGeometry(1, 20, 14), mats.car);
    nose.scale.set(1.4, h / 2, w / 2);
    nose.position.x = len / 2;
    return g;
  };
  const hang = (gx, gy, gz, len) => {
    [-len / 3, len / 3].forEach((dx) => {
      const x = gx + dx;
      rod(ship, [x, gy, gz], [x, -rad(x) * 0.98, gz * 0.5], 0.07, mats.dark);
    });
  };

  // Führergondel mit einem Motor und Druckpropeller
  {
    const x = 58, y = -rad(58) - 4.2;
    const g = gondola(16, 2.4, 2.6);
    g.position.set(x, y, 0);
    ship.add(g);
    const win = add(g, new T.BoxGeometry(4.5, 0.7, 2.45), mats.glass);
    win.position.set(5.6, 0.45, 0);
    const rad1 = add(g, new T.BoxGeometry(1.2, 1.2, 1.6), mats.dark);
    rad1.position.set(-5, 1.9, 0);
    hang(x, y + 1.3, 0, 16);
    makeProp(ship, x - 9.2, y, 0);
    mgAt(ship, x + 2, y + 0.6, 1.25, -Math.PI / 2);
    mgAt(ship, x + 2, y + 0.6, -1.25, Math.PI / 2);
  }
  // Seitengondeln mit je einem Motor
  const wingY = -R * 0.78 - 2.6, wingZ = R * 0.62 + 2.0;
  [1, -1].forEach((s) => {
    const x = -8;
    const g = gondola(7, 1.8, 2.2);
    g.position.set(x, wingY, s * wingZ);
    ship.add(g);
    rod(ship, [x + 2, wingY + 1.1, s * wingZ], [x + 2, -R * 0.75, s * R * 0.6], 0.07, mats.dark);
    rod(ship, [x - 2, wingY + 1.1, s * wingZ], [x - 2, -R * 0.75, s * R * 0.6], 0.07, mats.dark);
    makeProp(ship, x - 4.3, wingY, s * wingZ);
    mgAt(ship, x + 2.4, wingY + 0.6, s * (wingZ + 0.95), s > 0 ? -Math.PI / 2 : Math.PI / 2);
  });
  // Hintere Maschinengondel mit drei Motoren: ein Druckpropeller, zwei Seitenpropeller an Auslegern
  {
    const x = -36, y = -rad(-36) - 4.2;
    const g = gondola(18, 2.6, 2.8);
    g.position.set(x, y, 0);
    ship.add(g);
    [-4, 2].forEach((dx) => {
      const rd = add(g, new T.BoxGeometry(1.2, 1.2, 1.7), mats.dark);
      rd.position.set(dx, 2.0, 0);
    });
    hang(x, y + 1.4, 0, 18);
    makeProp(ship, x - 10.2, y, 0);
    [1, -1].forEach((s) => {
      rod(ship, [x - 1, y, s * 1.3], [x - 2.5, y, s * 5.2], 0.12, mats.dark);
      rod(ship, [x - 2.5, y, s * 5.2], [x - 2.5, y + 2.5, s * 3.0], 0.08, mats.dark);
      makeProp(ship, x - 3.0, y, s * 5.2);
    });
    mgAt(ship, x + 6, y + 0.6, 1.35, -Math.PI / 2);
    mgAt(ship, x + 6, y + 0.6, -1.35, Math.PI / 2);
  }

  // Plattform oben am Bug mit drei MG
  {
    const x = 72, y = rad(72);
    const pf = add(ship, new T.BoxGeometry(4.2, 0.25, 3.2), mats.dark);
    pf.position.set(x, y + 0.25, 0);
    [[0, 1.2], [1.2, 0], [0, -1.2]].forEach((p, i) => mgAt(ship, x + p[0], y + 0.9, p[1], [-Math.PI / 2, 0, Math.PI / 2][i]));
  }

  // Leitwerk: Kreuzleitwerk mit Höhen- und Seitenrudern, Heckstand (Form angenähert)
  {
    const sh = new T.Shape();
    sh.moveTo(-64, rad(-64) - 0.3);
    sh.lineTo(-83, rad(-83) + 10.5);
    sh.lineTo(-93, rad(-93) + 10.5);
    sh.lineTo(-93, Math.max(0.2, rad(-93) - 0.3));
    sh.closePath();
    const g = new T.ExtrudeGeometry(sh, { depth: 0.4, bevelEnabled: false });
    g.translate(0, 0, -0.2);
    const fsh = new T.Shape();
    fsh.moveTo(-93, Math.max(0.2, rad(-93) - 0.3));
    fsh.lineTo(-93, rad(-93) + 10.5);
    fsh.lineTo(-97, rad(-97) + 9.5);
    fsh.lineTo(-97, 0.3);
    fsh.closePath();
    const fg = new T.ExtrudeGeometry(fsh, { depth: 0.3, bevelEnabled: false });
    fg.translate(0, 0, -0.15);
    for (let k = 0; k < 4; k++) {
      const fin = new T.Group();
      fin.rotation.x = k * Math.PI / 2;
      ship.add(fin);
      add(fin, g, envMat);
      add(fin, fg, mats.car);
    }
    mgAt(ship, -98.2, 0.3, 0, Math.PI);
    const cock = add(ship, new T.BoxGeometry(1.4, 0.6, 1.2), mats.dark);
    cock.position.set(-97.8, -0.2, 0);
  }

  ship.position.y = 0;
  const target = new T.Vector3(0, -4, 0);
  const anchors = [
    new T.Vector3(72, 14, 0), new T.Vector3(58, -18.5, 0), new T.Vector3(-8, -15, wingZ),
    new T.Vector3(-8, -15, -wingZ), new T.Vector3(-36, -18.5, 0), new T.Vector3(-99, 3, 0), new T.Vector3(8, -14, 0)
  ];


  /* Farben aus dem Seitenschema (hell/dunkel) übernehmen */
  let dirty = true;
  function applyTheme() {
    const cs = getComputedStyle(root);
    const bg = (cs.getPropertyValue("--zp-bg") || "#15181c").trim();
    const gr = (cs.getPropertyValue("--zp-ground") || "#20252b").trim();
    const dark = (cs.getPropertyValue("--zp-dark") || "1").trim() === "1";
    scene.background.set(bg);
    scene.fog.color.set(bg);
    groundMat.color.set(gr);
    hemi.intensity = dark ? 1.05 : 1.2;
    /* Gerüst im hellen Schema dunkler, damit es vor dem hellen Grund sichtbar bleibt */
    lineMat.color.set(dark ? 0x8e959c : 0x4f575f);
    mats.alu.color.set(dark ? 0xb7bcc2 : 0x6f777f);
    renderer.toneMappingExposure = dark ? 1.05 : 0.95;
    dirty = true;
  }
  applyTheme();
  new MutationObserver(applyTheme).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme", "class"] });
  if (window.matchMedia) {
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    (mq.addEventListener ? mq.addEventListener("change", applyTheme) : mq.addListener(applyTheme));
  }

  /* Größe an den Kasten anpassen */
  let W = 1, H = 1;
  function resize() {
    const w = cv.clientWidth, h = cv.clientHeight;
    if (!w || !h) return;
    W = w; H = h;
    renderer.setSize(w, h, false);
    cam.aspect = w / h;
    cam.updateProjectionMatrix();
    dirty = true;
  }
  resize();
  if (window.ResizeObserver) new ResizeObserver(resize).observe(cv); else window.addEventListener("resize", resize);

  /* Steuerung: Ziehen dreht, Strg/⌘ + Mausrad oder Schaltflächen zoomen; die Seite scrollt normal weiter */
  let drag = null;
  cv.addEventListener("pointerdown", (e) => {
    drag = { x: e.clientX, y: e.clientY };
    try { cv.setPointerCapture(e.pointerId); } catch (x) {}
    cv.classList.add("grab");
  });
  cv.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    drag = { x: e.clientX, y: e.clientY };
    c.tTheta -= dx * 0.008; c.theta -= dx * 0.008;
    c.tPhi = Math.min(2.7, Math.max(0.05, c.tPhi - dy * 0.006));
    c.phi = c.tPhi;
    dirty = true;
  });
  const up = (e) => { drag = null; try { cv.releasePointerCapture(e.pointerId); } catch (x) {} cv.classList.remove("grab"); };
  cv.addEventListener("pointerup", up);
  cv.addEventListener("pointercancel", up);
  cv.addEventListener("wheel", (e) => {
    if (!e.ctrlKey && !e.metaKey) return;
    e.preventDefault();
    zoom(1 + e.deltaY * 0.0012);
  }, { passive: false });
  function zoom(f) { c.tDist = Math.min(650, Math.max(40, c.tDist * f)); dirty = true; }

  function setPressed(btn, on) { btn.setAttribute("aria-pressed", on ? "true" : "false"); }
  function syncToggles() {
    root.querySelectorAll("[data-toggle]").forEach((b) => setPressed(b, state[b.dataset.toggle]));
  }
  root.querySelectorAll("[data-view]").forEach((btn) => btn.addEventListener("click", () => {
    const v = VIEWS[btn.dataset.view];
    let t = v.theta;
    while (t - c.theta > Math.PI) t -= Math.PI * 2;
    while (c.theta - t > Math.PI) t += Math.PI * 2;
    c.tTheta = t; c.tPhi = v.phi; c.tDist = v.dist;
    state.spin = false;
    root.querySelectorAll("[data-view]").forEach((b) => setPressed(b, b === btn));
    syncToggles();
    dirty = true;
  }));
  root.querySelectorAll("[data-zoom]").forEach((btn) => btn.addEventListener("click", () => zoom(btn.dataset.zoom === "in" ? 0.85 : 1.18)));
  root.querySelectorAll("[data-toggle]").forEach((btn) => btn.addEventListener("click", () => {
    state[btn.dataset.toggle] = !state[btn.dataset.toggle];
    if (btn.dataset.toggle === "spin" && state.spin) root.querySelectorAll("[data-view]").forEach((b) => setPressed(b, false));
    syncToggles();
    dirty = true;
  }));
  syncToggles();

  /* Nur zeichnen, wenn das Modell sichtbar ist */
  let visible = true;
  if (window.IntersectionObserver) new IntersectionObserver((en) => { visible = en[0].isIntersecting; if (visible) dirty = true; }).observe(cv);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) dirty = true; });

  const mgBase = new T.Color(0x2a2c2f), bombBase = new T.Color(0x3a3d40), incBase = new T.Color(0x6b5a3a);
  const ease = (k) => (reduce ? 1 : k);
  let xK = 0, bK = 0, mK = 0;
  const tmp = new T.Vector3();
  function loop() {
    requestAnimationFrame(loop);
    if (!visible || document.hidden) return;
    const xT = state.xray || state.bombs ? 1 : 0, bT = state.bombs ? 1 : 0, mT = state.mg ? 1 : 0;
    const moving = state.spin || state.props || drag ||
      Math.abs(xT - xK) > 1e-3 || Math.abs(bT - bK) > 1e-3 || Math.abs(mT - mK) > 1e-3 ||
      Math.abs(c.tTheta - c.theta) > 1e-4 || Math.abs(c.tPhi - c.phi) > 1e-4 || Math.abs(c.tDist - c.dist) > 1e-3;
    if (!moving && !dirty) return;
    dirty = false;
    if (state.spin && !drag) { c.tTheta += 0.0025; c.theta += 0.0025; }
    c.theta += (c.tTheta - c.theta) * 0.08;
    c.phi += (c.tPhi - c.phi) * 0.08;
    c.dist += (c.tDist - c.dist) * 0.1;
    const sp = Math.sin(c.phi);
    /* schmale Kästen: Abstand vergrößern, damit das Luftschiff nicht abgeschnitten wird */
    const d = c.dist * Math.max(1, 1.45 / cam.aspect);
    cam.position.set(target.x + d * sp * Math.sin(c.theta), target.y + d * Math.cos(c.phi), target.z + d * sp * Math.cos(c.theta));
    if (cam.position.y < GROUND + 2) cam.position.y = GROUND + 2;
    cam.lookAt(target);
    ground.visible = cam.position.y > GROUND + 3 && c.phi < 1.75;

    /* Durchsicht: Hülle wird durchscheinend, Gerüst, Gaszellen, Kiel und Bomben erscheinen */
    xK += (xT - xK) * ease(0.08);
    envMat.opacity = 1 - 0.86 * xK;
    envMat.depthWrite = xK < 0.05;
    envMesh.castShadow = xK < 0.5;
    mats.cell.opacity = 0.32 * xK * (state.bombs && !state.xray ? 0.4 : 1);
    lineMat.opacity = 0.55 * xK;
    frame.visible = xK > 0.02;
    keel.visible = xK > 0.02;
    bombs.visible = xK > 0.02;

    bK += (bT - bK) * ease(0.1);
    mats.bomb.color.copy(bombBase).lerp(accent, bK);
    mats.inc.color.copy(incBase).lerp(accent, bK * 0.8);
    mats.bomb.emissive.copy(accent).multiplyScalar(0.3 * bK);
    mK += (mT - mK) * ease(0.1);
    mats.mg.color.copy(mgBase).lerp(accent, mK);
    mats.mg.emissive.copy(accent).multiplyScalar(0.35 * mK);

    if (state.props) props.forEach((p) => { p.rotation.x += 0.35; });

    /* Beschriftung der MG-Stände und des Bombenraums */
    anchors.forEach((a, i) => {
      const el = labels[i];
      if (!el) return;
      const k = i < 6 ? mK : bK;
      tmp.copy(a).project(cam);
      const x = (tmp.x * 0.5 + 0.5) * W, y = (-tmp.y * 0.5 + 0.5) * H;
      el.style.transform = "translate(" + x.toFixed(1) + "px," + y.toFixed(1) + "px) translate(-50%, -100%)";
      el.style.opacity = (tmp.z < 1 && k > 0.5 ? (k - 0.5) * 2 : 0).toFixed(2);
    });

    renderer.render(scene, cam);
  }
  loop();
  root.classList.add("ready");
})();
