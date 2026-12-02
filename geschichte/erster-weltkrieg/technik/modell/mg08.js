/* 3D-Modell der Maschinengewehre MG 08 (auf Schlitten 08) und MG 08/15 für die Seite „Technik im Modell“ (02.12.2026).
   Geometrie übernommen aus dem claude.ai-Entwurf „Maschinengewehr 08 3D“ (02.12.2026),
   Steuerung, Farben und Laden nach dem Muster von modell/l31.js und modell/mk2.js (Versionswechsel).
   Maßstab: 1 Einheit = 1 m, Laufachse bei y = 0, Mündung in +x.
   Gehäuse, Schlitten, Zweibein, Schulterstütze und Schlossmechanik sind angenähert; der Bewegungsablauf ist schematisch.
   Benötigt modell/vendor/three-0.159.0.min.js (MIT-Lizenz, siehe three-LICENSE.txt). */
(function () {
  "use strict";
  const root = document.getElementById("mg08");
  if (!root) return;
  const cv = root.querySelector("canvas");
  const msg = root.querySelector(".mg-msg");
  const labels = ["0", "1", "2", "3", "4"].map((k) => root.querySelector('[data-label="' + k + '"]'));
  const reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const state = { version: "mg08", spin: !reduce, cut: false, run: false };
  const VIEWS = {
    drei: { theta: 0.7, phi: 1.2, dist: 2.0, tx: 0.0 },
    seite: { theta: 0.0, phi: 1.55, dist: 2.1, tx: 0.0 },
    oben: { theta: 0.0, phi: 0.06, dist: 2.1, tx: 0.0 },
    vorne: { theta: Math.PI / 2, phi: 1.45, dist: 1.9, tx: 0.2 },
    hinten: { theta: -Math.PI / 2 + 0.25, phi: 1.3, dist: 1.6, tx: -0.2 },
    schloss: { theta: 0.35, phi: 1.35, dist: 0.9, tx: -0.2 }
  };
  const c = { theta: 0.7, phi: 1.2, dist: 2.0, tTheta: 0.7, tPhi: 1.2, tDist: 2.0, tx: 0, ttx: 0 };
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
  renderer.toneMappingExposure = 1.1;

  const scene = new T.Scene();
  scene.background = new T.Color(0x15181c);
  scene.fog = new T.Fog(0x15181c, 5, 10);
  const cam = new T.PerspectiveCamera(32, 1, 0.01, 40);

  const hemi = new T.HemisphereLight(0xdfe8f5, 0x3a2f28, 1.0);
  scene.add(hemi);
  const key = new T.DirectionalLight(0xfff1dc, 2.5);
  key.position.set(1.2, 2.6, 1.6);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera;
  sc.left = -1.3; sc.right = 1.3; sc.top = 1.3; sc.bottom = -1.3; sc.near = 0.1; sc.far = 8;
  key.shadow.bias = -0.0003;
  key.shadow.normalBias = 0.003;
  scene.add(key);
  const fill = new T.DirectionalLight(0x9fb4d0, 0.6);
  fill.position.set(-1.5, 0.8, -1.2);
  scene.add(fill);

  const FLOOR = -0.4;
  const groundMat = new T.MeshStandardMaterial({ color: 0x22272d, roughness: 1 });
  const ground = new T.Mesh(new T.CircleGeometry(4, 72), groundMat);
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = FLOOR;
  ground.receiveShadow = true;
  scene.add(ground);
  const ringMat = new T.MeshBasicMaterial({ color: 0x353b43 });
  const ring = new T.Mesh(new T.RingGeometry(1.05, 1.056, 128), ringMat);
  ring.rotation.x = -Math.PI / 2; ring.position.y = FLOOR + 0.001;
  scene.add(ring);

  const std = (col, r, m, extra) => new T.MeshStandardMaterial(Object.assign({ color: col, roughness: r, metalness: m || 0 }, extra || {}));
  const STAHL = 0x2b2e32;
  const mats = {
    steel: std(STAHL, 0.42, 0.7),
    shell: std(STAHL, 0.42, 0.7, { transparent: true, side: T.DoubleSide }),
    bright: std(0x8c8f93, 0.3, 0.85),
    inner: std(0x9a9da1, 0.3, 0.85),
    wood: std(0x6b4426, 0.6, 0),
    brass: std(0xb08a3e, 0.35, 0.85),
    belt: std(0x8a7a5a, 0.9, 0),
    dark: std(0x0b0b0c, 0.9, 0),
    sled: std(0x3a3e3a, 0.6, 0.5),
    box: std(0x4a4d43, 0.7, 0.3)
  };

  const add = (parent, geo, mat) => {
    const m = new T.Mesh(geo, mat);
    m.castShadow = true; m.receiveShadow = true;
    parent.add(m);
    return m;
  };
  const box = (parent, sx, sy, sz, x, y, z, mat) => {
    const m = add(parent, new T.BoxGeometry(sx, sy, sz), mat);
    m.position.set(x, y, z);
    return m;
  };
  const tubeX = (parent, r0, r1, x0, x1, mat, y, z, open) => {
    const m = add(parent, new T.CylinderGeometry(r1, r0, x1 - x0, 32, 1, !!open), mat);
    m.rotation.z = -Math.PI / 2;
    m.position.set((x0 + x1) / 2, y || 0, z || 0);
    return m;
  };
  const rod = (parent, a, b, r, mat) => {
    const A = new T.Vector3(a[0], a[1], a[2]);
    const B = new T.Vector3(b[0], b[1], b[2]);
    const d = B.clone().sub(A);
    const m = add(parent, new T.CylinderGeometry(r, r, d.length(), 10), mat);
    m.position.copy(A).add(B).multiplyScalar(0.5);
    m.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), d.normalize());
    return m;
  };

  /* Patronen 7,92 × 57 mm (vereinfacht), entlang der Laufachse ausgerichtet */
  const cartGeo = new T.CylinderGeometry(0.0059, 0.006, 0.08, 10);
  cartGeo.rotateZ(Math.PI / 2);
  const beltPath = (parent, pts, n) => {
    const curve = new T.CatmullRomCurve3(pts.map((p) => new T.Vector3(p[0], p[1], p[2])));
    if (n > 1) {
      const inst = new T.InstancedMesh(cartGeo, mats.brass, n);
      const dm = new T.Object3D();
      for (let i = 0; i < n; i++) {
        dm.position.copy(curve.getPoint(i / (n - 1)));
        dm.updateMatrix();
        inst.setMatrixAt(i, dm.matrix);
      }
      inst.castShadow = true;
      parent.add(inst);
    }
    add(parent, new T.TubeGeometry(curve, 60, 0.004, 4, false), mats.belt);
  };

  /* Gemeinsamer Waffenkörper: Gehäuse, Zuführer, Kühlmantel, Lauf, Schloss mit Kniegelenk */
  const shellParts = [];
  const buildGun = (light) => {
    const g = new T.Group();
    const jr = light ? 0.0445 : 0.0545;
    shellParts.push(box(g, 0.42, 0.12, 0.105, -0.15, -0.015, 0, mats.shell));
    shellParts.push(box(g, 0.3, 0.012, 0.1, -0.2, 0.051, 0, mats.shell));
    shellParts.push(box(g, 0.06, 0.085, 0.17, 0.035, -0.005, 0, mats.shell));
    shellParts.push(tubeX(g, jr, jr, 0.065, 0.64, mats.shell, 0, 0, false));
    tubeX(g, jr + 0.004, jr + 0.004, 0.065, 0.085, mats.steel);
    tubeX(g, jr + 0.004, jr + 0.004, 0.62, 0.64, mats.steel);
    const cap = add(g, new T.CylinderGeometry(0.014, 0.014, 0.012, 16), mats.steel);
    cap.position.set(0.58, jr + 0.004, 0);
    const plug = add(g, new T.CylinderGeometry(0.01, 0.01, 0.01, 12), mats.steel);
    plug.position.set(0.12, -jr - 0.004, 0);
    /* Mündungsaufsatz */
    tubeX(g, 0.03, 0.02, 0.64, 0.71, mats.steel);
    tubeX(g, 0.02, 0.02, 0.71, 0.73, mats.steel);
    const bore = add(g, new T.CircleGeometry(0.005, 16), mats.dark);
    bore.rotation.y = Math.PI / 2; bore.position.set(0.7302, 0, 0);
    /* Korn und Visier */
    box(g, 0.02, 0.012, 0.014, 0.6, jr + 0.006, 0, mats.steel);
    box(g, 0.004, 0.022, 0.004, 0.6, jr + 0.022, 0, mats.bright);
    box(g, 0.05, 0.012, 0.03, -0.06, 0.062, 0, mats.steel);
    const leaf = box(g, 0.006, 0.045, 0.026, -0.075, 0.09, 0, mats.bright);
    leaf.rotation.z = 0.15;
    /* Spannhebel rechts */
    rod(g, [-0.3, -0.005, 0.055], [-0.255, -0.06, 0.07], 0.006, mats.steel);
    const kn = add(g, new T.SphereGeometry(0.011, 12, 10), mats.steel);
    kn.position.set(-0.25, -0.066, 0.072);
    /* Innenleben */
    const inner = new T.Group();
    g.add(inner);
    const barrel = tubeX(inner, 0.011, 0.009, -0.13, 0.715, mats.inner);
    const ext = new T.Group(); inner.add(ext);
    [1, -1].forEach((s) => box(ext, 0.2, 0.035, 0.006, -0.22, -0.01, s * 0.032, mats.inner));
    const lock = box(inner, 0.065, 0.05, 0.05, -0.165, -0.008, 0, mats.bright);
    const link1 = add(inner, new T.BoxGeometry(0.06, 0.016, 0.03), mats.inner);
    const link2 = add(inner, new T.BoxGeometry(0.06, 0.016, 0.03), mats.inner);
    const knee = add(inner, new T.CylinderGeometry(0.009, 0.009, 0.036, 12), mats.bright);
    knee.rotation.x = Math.PI / 2;
    const crank = add(inner, new T.CylinderGeometry(0.01, 0.01, 0.075, 12), mats.bright);
    crank.rotation.x = Math.PI / 2;
    const chamberRound = add(inner, new T.CylinderGeometry(0.006, 0.006, 0.075, 10), mats.brass);
    chamberRound.rotation.z = Math.PI / 2;
    return { g, inner, barrel, ext, lock, link1, link2, knee, crank, chamberRound, jr };
  };

  /* MG 08 auf Schlitten 08 */
  const heavy = buildGun(false);
  scene.add(heavy.g);
  {
    const g = heavy.g;
    /* Griffstück mit zwei Handgriffen und Abzugsplatte */
    box(g, 0.035, 0.12, 0.12, -0.378, -0.015, 0, mats.steel);
    [1, -1].forEach((s) => {
      rod(g, [-0.395, 0.035, s * 0.05], [-0.445, 0.035, s * 0.06], 0.006, mats.steel);
      rod(g, [-0.395, -0.065, s * 0.05], [-0.445, -0.065, s * 0.06], 0.006, mats.steel);
      const gr = add(g, new T.CylinderGeometry(0.016, 0.016, 0.1, 14), mats.wood);
      gr.position.set(-0.45, -0.015, s * 0.06);
    });
    box(g, 0.006, 0.03, 0.05, -0.405, -0.01, 0, mats.bright);
    /* Gurt: von rechts in den Zuführer, leerer Gurt links heraus */
    beltPath(g, [[0.035, -0.005, 0.07], [0.035, -0.01, 0.14], [0.04, -0.08, 0.22], [0.06, -0.25, 0.28], [0.06, -0.33, 0.3]], 26);
    beltPath(g, [[0.035, -0.005, -0.07], [0.035, -0.04, -0.13], [0.04, -0.15, -0.17]], 0);
    /* Patronenkasten am Boden */
    box(g, 0.26, 0.17, 0.11, 0.06, FLOOR + 0.085, 0.32, mats.box);
    /* Schlitten 08 (Form angenähert): Kufen, Streben, Wiege, Höhenrichtmaschine */
    const sled = new T.Group();
    g.add(sled);
    [1, -1].forEach((s) => {
      rod(sled, [-0.75, FLOOR + 0.02, s * 0.24], [0.42, FLOOR + 0.02, s * 0.24], 0.014, mats.sled);
      rod(sled, [0.42, FLOOR + 0.02, s * 0.24], [0.5, FLOOR + 0.08, s * 0.24], 0.014, mats.sled);
      rod(sled, [0.3, FLOOR + 0.02, s * 0.24], [0.02, -0.09, s * 0.06], 0.012, mats.sled);
      rod(sled, [-0.55, FLOOR + 0.02, s * 0.24], [-0.12, -0.14, s * 0.07], 0.012, mats.sled);
    });
    rod(sled, [0.42, FLOOR + 0.02, -0.24], [0.42, FLOOR + 0.02, 0.24], 0.012, mats.sled);
    rod(sled, [-0.75, FLOOR + 0.02, -0.24], [-0.75, FLOOR + 0.02, 0.24], 0.012, mats.sled);
    rod(sled, [-0.55, FLOOR + 0.02, -0.24], [-0.55, FLOOR + 0.02, 0.24], 0.012, mats.sled);
    box(sled, 0.34, 0.02, 0.09, -0.08, -0.085, 0, mats.sled);
    const pivot = add(sled, new T.CylinderGeometry(0.018, 0.018, 0.13, 14), mats.sled);
    pivot.rotation.x = Math.PI / 2; pivot.position.set(0.02, -0.085, 0);
    rod(sled, [-0.3, -0.08, 0], [-0.3, -0.26, 0], 0.01, mats.bright);
    const wheel = add(sled, new T.TorusGeometry(0.045, 0.006, 8, 24), mats.sled);
    wheel.rotation.x = Math.PI / 2; wheel.position.set(-0.3, -0.24, 0);
    rod(sled, [-0.3, -0.26, 0], [-0.55, FLOOR + 0.02, 0], 0.01, mats.sled);
  }

  /* MG 08/15 mit Zweibein, Pistolengriff, Schulterstütze und Gurttrommel */
  const light = buildGun(true);
  scene.add(light.g);
  {
    const g = light.g;
    box(g, 0.035, 0.12, 0.112, -0.378, -0.015, 0, mats.steel);
    const sh = new T.Shape();
    sh.moveTo(-0.395, 0.035);
    sh.lineTo(-0.66, 0.012);
    sh.lineTo(-0.66, -0.12);
    sh.quadraticCurveTo(-0.5, -0.085, -0.43, -0.075);
    sh.lineTo(-0.395, -0.06);
    sh.closePath();
    const sg = new T.ExtrudeGeometry(sh, { depth: 0.03, bevelEnabled: true, bevelThickness: 0.006, bevelSize: 0.005, bevelSegments: 3 });
    sg.translate(0, 0, -0.015);
    add(g, sg, mats.wood);
    box(g, 0.006, 0.135, 0.042, -0.663, -0.054, 0, mats.steel);
    const pg = box(g, 0.034, 0.11, 0.03, -0.33, -0.12, 0, mats.wood);
    pg.rotation.z = -0.22;
    const tg = add(g, new T.TorusGeometry(0.022, 0.003, 8, 20, Math.PI), mats.steel);
    tg.rotation.z = Math.PI; tg.position.set(-0.28, -0.075, 0);
    const tr = box(g, 0.004, 0.022, 0.005, -0.285, -0.085, 0, mats.steel);
    tr.rotation.z = -0.2;
    const hd = add(g, new T.TorusGeometry(0.04, 0.005, 8, 20, Math.PI), mats.steel);
    hd.position.set(0.32, light.jr, 0);
    [1, -1].forEach((s) => {
      rod(g, [0.1, -0.045, s * 0.02], [0.24, FLOOR + 0.01, s * 0.17], 0.008, mats.steel);
      const ft = add(g, new T.CylinderGeometry(0.018, 0.018, 0.006, 14), mats.steel);
      ft.position.set(0.24, FLOOR + 0.004, s * 0.17);
    });
    box(g, 0.02, 0.02, 0.05, 0.1, -0.05, 0, mats.steel);
    const drum = add(g, new T.CylinderGeometry(0.09, 0.09, 0.085, 32), mats.box);
    drum.rotation.x = Math.PI / 2;
    drum.position.set(0.035, -0.115, 0.135);
    box(g, 0.05, 0.08, 0.02, 0.035, -0.05, 0.09, mats.steel);
    beltPath(g, [[0.035, -0.005, 0.07], [0.035, -0.01, 0.1], [0.035, -0.035, 0.12]], 5);
  }

  /* Kniegelenk: Lauf und Schloss gleiten zurück, das Gelenk knickt nach unten ein (schematisch) */
  const L = 0.06;
  function pose(gun, p) {
    const s = Math.sin(Math.PI * Math.min(1, p * 2));
    const recoil = 0.018 * Math.min(1, p * 4 > 1 ? s : p * 4);
    const fold = Math.max(0, Math.sin(Math.PI * Math.max(0, (p - 0.1) / 0.8)));
    gun.barrel.position.x = (-0.13 + 0.715) / 2 - recoil;
    gun.ext.position.x = -recoil;
    const crankX = -0.315 - recoil;
    const d = 0.12 - 0.065 * fold;
    const lockRear = crankX + d;
    gun.lock.position.x = lockRear + 0.0325;
    const half = d / 2;
    const drop = Math.sqrt(Math.max(0, L * L - half * half));
    const kx = crankX + half, ky = -0.008 - drop;
    gun.knee.position.set(kx, ky, 0);
    gun.crank.position.set(crankX, -0.008, 0);
    gun.link1.position.set((lockRear + kx) / 2, (-0.008 + ky) / 2, 0);
    gun.link1.rotation.z = Math.atan2(-0.008 - ky, lockRear - kx);
    gun.link2.position.set((crankX + kx) / 2, (-0.008 + ky) / 2, 0);
    gun.link2.rotation.z = Math.atan2(ky + 0.008, kx - crankX);
    gun.chamberRound.position.set(lockRear + 0.07, -0.004, 0);
    gun.chamberRound.visible = fold < 0.5;
  }
  pose(heavy, 0); pose(light, 0);

  const anchorsOf = (gun) => [
    new T.Vector3(0.45, 0.0, 0), new T.Vector3(0.3, gun.jr + 0.02, 0), new T.Vector3(-0.2, 0.06, 0),
    new T.Vector3(0.035, 0.05, 0.09), new T.Vector3(-0.07, 0.12, 0)
  ];
  const anchors = { mg08: anchorsOf(heavy), mg0815: anchorsOf(light) };

  let dirty = true;

  /* Farben je Farbschema aus technik.css */
  function applyTheme() {
    const cs = getComputedStyle(root);
    const bg = (cs.getPropertyValue("--mg-bg") || "#15181c").trim();
    const gr = (cs.getPropertyValue("--mg-ground") || "#22272d").trim();
    const rg = (cs.getPropertyValue("--mg-ring") || "#353b43").trim();
    const dark = (cs.getPropertyValue("--mg-dark") || "1").trim() === "1";
    scene.background.set(bg);
    scene.fog.color.set(bg);
    groundMat.color.set(gr);
    ringMat.color.set(rg);
    hemi.intensity = dark ? 1.0 : 1.25;
    renderer.toneMappingExposure = dark ? 1.1 : 1.0;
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
    c.tPhi = Math.min(2.4, Math.max(0.05, c.tPhi - dy * 0.006));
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
  function zoom(f) { c.tDist = Math.min(5, Math.max(0.35, c.tDist * f)); dirty = true; }

  function setPressed(btn, on) { btn.setAttribute("aria-pressed", on ? "true" : "false"); }
  function syncToggles() {
    root.querySelectorAll("[data-toggle]").forEach((b) => setPressed(b, state[b.dataset.toggle]));
  }
  root.querySelectorAll("[data-view]").forEach((btn) => btn.addEventListener("click", () => {
    const v = VIEWS[btn.dataset.view];
    let t = v.theta;
    while (t - c.theta > Math.PI) t -= Math.PI * 2;
    while (c.theta - t > Math.PI) t += Math.PI * 2;
    c.tTheta = t; c.tPhi = v.phi; c.tDist = v.dist; c.ttx = v.tx;
    state.spin = false;
    if (btn.dataset.view === "schloss") state.cut = true;
    root.querySelectorAll("[data-view]").forEach((b) => setPressed(b, b === btn));
    syncToggles();
    dirty = true;
  }));
  root.querySelectorAll("[data-zoom]").forEach((btn) => btn.addEventListener("click", () => zoom(btn.dataset.zoom === "in" ? 0.85 : 1.18)));
  root.querySelectorAll("[data-toggle]").forEach((btn) => btn.addEventListener("click", () => {
    state[btn.dataset.toggle] = !state[btn.dataset.toggle];
    if (btn.dataset.toggle === "spin" && state.spin) root.querySelectorAll("[data-view]").forEach((b) => setPressed(b, false));
    if (btn.dataset.toggle === "run" && !state.run) { pose(heavy, 0); pose(light, 0); }
    syncToggles();
    dirty = true;
  }));
  syncToggles();

  /* Ausführung: MG 08 auf Schlitten oder MG 08/15 mit Zweibein */
  function setVersion(v) {
    state.version = v;
    heavy.g.visible = v === "mg08";
    light.g.visible = v === "mg0815";
    root.querySelectorAll("[data-version]").forEach((b) => setPressed(b, b.dataset.version === v));
    root.querySelectorAll("[data-nur]").forEach((el) => { el.hidden = el.dataset.nur !== v; });
    dirty = true;
  }
  root.querySelectorAll("[data-version]").forEach((btn) => btn.addEventListener("click", () => setVersion(btn.dataset.version)));
  setVersion(state.version);

  /* Nur zeichnen, wenn das Modell sichtbar ist */
  let visible = true;
  if (window.IntersectionObserver) new IntersectionObserver((en) => { visible = en[0].isIntersecting; if (visible) dirty = true; }).observe(cv);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) dirty = true; });

  const ease = (k) => (reduce ? 1 : k);
  const target = new T.Vector3();
  const tmp = new T.Vector3();
  let cutK = 0, phase = 0;
  function loop() {
    requestAnimationFrame(loop);
    if (!visible || document.hidden) return;
    const cutT = state.cut ? 1 : 0;
    const moving = state.spin || state.run || drag || Math.abs(cutT - cutK) > 1e-3 ||
      Math.abs(c.tTheta - c.theta) > 1e-4 || Math.abs(c.tPhi - c.phi) > 1e-4 ||
      Math.abs(c.tDist - c.dist) > 1e-4 || Math.abs(c.ttx - c.tx) > 1e-4;
    if (!moving && !dirty) return;
    dirty = false;
    const gun = state.version === "mg0815" ? light : heavy;

    if (state.spin && !drag) { c.tTheta += 0.003; c.theta += 0.003; }
    c.theta += (c.tTheta - c.theta) * 0.08;
    c.phi += (c.tPhi - c.phi) * 0.08;
    c.dist += (c.tDist - c.dist) * 0.1;
    c.tx += (c.ttx - c.tx) * 0.08;
    target.set(c.tx, -0.08, 0);
    const sp = Math.sin(c.phi);
    /* schmale Kästen: Abstand vergrößern, damit die Waffe nicht abgeschnitten wird */
    const d = c.dist * Math.max(1, 1.2 / cam.aspect);
    cam.position.set(target.x + d * sp * Math.sin(c.theta), target.y + d * Math.cos(c.phi), target.z + d * sp * Math.cos(c.theta));
    if (cam.position.y < FLOOR + 0.02) cam.position.y = FLOOR + 0.02;
    cam.lookAt(target);
    ground.visible = c.phi < 1.62;
    ring.visible = ground.visible;

    /* Schnitt: Gehäuse und Kühlmantel werden durchscheinend und zeigen Lauf und Schloss */
    cutK += (cutT - cutK) * ease(0.1);
    mats.shell.opacity = 1 - 0.82 * cutK;
    mats.shell.depthWrite = cutK < 0.05;
    shellParts.forEach((m) => { m.castShadow = cutK < 0.5; });

    if (state.run) { phase = (phase + (reduce ? 0.004 : 0.012)) % 1; pose(gun, phase); }

    anchors[state.version].forEach((a, i) => {
      const el = labels[i];
      if (!el) return;
      tmp.copy(a).project(cam);
      const x = (tmp.x * 0.5 + 0.5) * W, y = (-tmp.y * 0.5 + 0.5) * H;
      el.style.transform = "translate(" + x.toFixed(1) + "px," + y.toFixed(1) + "px) translate(-50%, -100%)";
      el.style.opacity = (tmp.z < 1 && cutK > 0.5 ? (cutK - 0.5) * 2 : 0).toFixed(2);
    });

    renderer.render(scene, cam);
  }
  loop();
  root.classList.add("ready");
})();
