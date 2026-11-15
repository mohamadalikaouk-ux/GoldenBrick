/* Interactive 3D viewer (Three.js, vendored). Draws ONLY from the estimate's own numbers: footprint, floors,
   storey height, facade, structure; or room size/height. It is a conceptual massing, not a design. */
(function () {
  const FACADE = {
    plaster_paint: {wall: 0xe8dcc8, trim: 0xb8a98c}, local_stone: {wall: 0xcdb88f, trim: 0x9a8760},
    glass_and_stone: {wall: 0xc9c3b6, trim: 0x8d8777}, metal_cladding: {wall: 0x9aa4ad, trim: 0x6f7a84},
  };
  const FLOOR_COLOR = {economy: 0xd8d2c4, standard: 0xc2a77d, premium: 0x8b6b4a};

  function box(w, h, d, color, x, y, z, opts) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d),
      new THREE.MeshStandardMaterial(Object.assign({color, roughness: 0.85}, opts || {})));
    m.position.set(x, y, z); m.castShadow = true; m.receiveShadow = true; return m;
  }

  function building(s, root) {
    const L = s.length_m, W = s.width_m, n = Math.max(1, s.floors), H = s.storey_m;
    const f = FACADE[s.facade] || FACADE.plaster_paint, glassy = s.facade === "glass_and_stone";
    for (let i = 0; i < n; i++) {
      root.add(box(L, H - 0.25, W, f.wall, 0, i * H + (H - 0.25) / 2, 0));
      root.add(box(L + 0.3, 0.25, W + 0.3, f.trim, 0, i * H + H - 0.125, 0));          // slab edge
      const cols = Math.max(2, Math.round(L / 3.2)), wm = new THREE.MeshStandardMaterial(
        {color: 0x2c4a6b, roughness: 0.15, metalness: 0.4, transparent: true, opacity: 0.85});
      const ww = glassy ? (L / cols) * 0.8 : 1.2, wh = glassy ? H * 0.65 : H * 0.42;
      for (let c = 0; c < cols; c++) {
        const x = -L / 2 + (c + 0.5) * (L / cols);
        for (const side of [1, -1]) {
          const win = new THREE.Mesh(new THREE.PlaneGeometry(ww, wh), wm);
          win.position.set(x, i * H + H * 0.55, side * (W / 2 + 0.01));
          if (side < 0) win.rotation.y = Math.PI; root.add(win);
        }
      }
      if (i === 0) {                                                                       // entrance door
        const door = box(1.1, 2.1, 0.08, 0x5a3b22, 0, 1.05, W / 2 + 0.04); root.add(door);
      }
    }
    const top = n * H;
    if (s.structure === "steel") {                                                         // low-pitch roof
      const g = new THREE.CylinderGeometry(0, 1, 1, 4, 1, false);
      const shape = new THREE.Shape(); shape.moveTo(-W / 2, 0); shape.lineTo(0, W * 0.12); shape.lineTo(W / 2, 0); shape.closePath();
      const geo = new THREE.ExtrudeGeometry(shape, {depth: L + 0.6, bevelEnabled: false});
      const roof = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({color: 0x6f7a84, roughness: 0.5, metalness: 0.5}));
      roof.rotation.y = Math.PI / 2; roof.position.set(-(L + 0.6) / 2, top, 0); roof.castShadow = true; root.add(roof);
    } else {                                                                               // flat roof + parapet
      root.add(box(L + 0.3, 0.2, W + 0.3, 0x777777, 0, top + 0.1, 0));
      root.add(box(L + 0.3, 0.6, 0.15, f.trim, 0, top + 0.5, W / 2 + 0.07));
      root.add(box(L + 0.3, 0.6, 0.15, f.trim, 0, top + 0.5, -W / 2 - 0.07));
    }
    return {size: Math.max(L, W, top)};
  }

  function room(s, root) {
    const L = s.length_m, W = s.width_m, H = s.height_m, t = 0.12;
    root.add(box(L, 0.1, W, FLOOR_COLOR[s.finish_quality] || FLOOR_COLOR.standard, 0, 0.05, 0));
    const wall = 0xece6da;
    root.add(box(L, H, t, wall, 0, H / 2, -W / 2));                                        // back wall
    root.add(box(t, H, W, wall, -L / 2, H / 2, 0));                                        // left wall
    root.add(box(t, H, W, wall, L / 2, H / 2, 0, {transparent: true, opacity: 0.18}));     // cut-away walls
    root.add(box(L, H, t, wall, 0, H / 2, W / 2, {transparent: true, opacity: 0.18}));
    root.add(box(1.0, 2.05, t + 0.02, 0x5a3b22, L * 0.25, 1.025, -W / 2 + 0.01));          // door
    root.add(box(1.4, 1.1, t + 0.02, 0x2c4a6b, -L * 0.15, 1.5, -W / 2 + 0.01, {transparent: true, opacity: 0.8}));
    return {size: Math.max(L, W, H)};
  }

  window.mountViewer = function (el, scene) {
    if (!window.THREE || !scene) return false;
    const w = el.clientWidth || 640, h = 380;
    const renderer = new THREE.WebGLRenderer({antialias: true});
    renderer.setSize(w, h); renderer.shadowMap.enabled = true; renderer.setClearColor(0xf1efe9);
    el.innerHTML = ""; el.appendChild(renderer.domElement);
    const sc = new THREE.Scene(), root = new THREE.Group(); sc.add(root);
    sc.add(new THREE.HemisphereLight(0xffffff, 0x665544, 0.55));
    const sun = new THREE.DirectionalLight(0xffffff, 0.65); sun.position.set(30, 50, 25); sun.castShadow = true; sc.add(sun);
    const info = scene.kind === "room" ? room(scene, root) : building(scene, root);
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshStandardMaterial({color: 0x6f8f5e, roughness: 1}));
    sc.fog = new THREE.Fog(0xf1efe9, info.size * 4, info.size * 14);
    ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; sc.add(ground);
    const cam = new THREE.PerspectiveCamera(45, w / h, 0.1, 1000);
    let yaw = 0.8, pitch = 0.45, dist = info.size * 2.4, auto = true;
    const target = new THREE.Vector3(0, (scene.kind === "room" ? scene.height_m : scene.floors * scene.storey_m) / 2, 0);
    const place = () => {
      cam.position.set(target.x + dist * Math.cos(pitch) * Math.sin(yaw), target.y + dist * Math.sin(pitch),
                       target.z + dist * Math.cos(pitch) * Math.cos(yaw)); cam.lookAt(target);
    };
    let drag = null, stopped = false;
    const cv = renderer.domElement; cv.style.cursor = "grab"; cv.style.touchAction = "none"; cv.style.width = "100%";
    cv.addEventListener("pointerdown", e => { drag = [e.clientX, e.clientY]; auto = false; cv.setPointerCapture(e.pointerId); });
    cv.addEventListener("pointerup", () => drag = null);
    cv.addEventListener("pointermove", e => {
      if (!drag) return; yaw -= (e.clientX - drag[0]) * 0.008;
      pitch = Math.min(1.45, Math.max(0.05, pitch + (e.clientY - drag[1]) * 0.006)); drag = [e.clientX, e.clientY];
    });
    cv.addEventListener("wheel", e => { e.preventDefault(); dist = Math.min(info.size * 6, Math.max(info.size * 0.8, dist * (1 + e.deltaY * 0.001))); }, {passive: false});
    (function loop() {
      if (stopped || !document.body.contains(cv)) { renderer.dispose(); return; }
      if (auto) yaw += 0.004; place(); renderer.render(sc, cam); requestAnimationFrame(loop);
    })();
    return true;
  };
})();
