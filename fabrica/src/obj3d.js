// Objeto 3D liviano para el inicio de cada web. Se carga después del contenido.
import {
  Scene, PerspectiveCamera, WebGLRenderer, Group, Mesh, MeshStandardMaterial, MeshPhysicalMaterial,
  CylinderGeometry, LatheGeometry, TorusGeometry, BoxGeometry, ConeGeometry, SphereGeometry, ExtrudeGeometry, Shape, Path,
  Vector2, CanvasTexture, AmbientLight, DirectionalLight, PMREMGenerator, SRGBColorSpace,
  ACESFilmicToneMapping, Color, RepeatWrapping
} from 'three';
import { RoomEnvironment } from '../node_modules/three/examples/jsm/environments/RoomEnvironment.js';

const lerp = (a, b, t) => a + (b - a) * t;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const ease = (t) => 1 - Math.pow(1 - clamp(t, 0, 1), 3);

function lathe(points, seg) {
  return new LatheGeometry(points.map(([x, y]) => new Vector2(x, y)), seg);
}

function textTexture(o, size) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const x = c.getContext('2d');
  x.fillStyle = o.bg; x.fillRect(0, 0, size, size);
  const r = size / 2;
  x.strokeStyle = o.fg; x.fillStyle = o.fg;
  x.lineWidth = size * 0.012;
  x.beginPath(); x.arc(r, r, r * 0.92, 0, Math.PI * 2); x.stroke();
  x.beginPath(); x.arc(r, r, r * 0.64, 0, Math.PI * 2); x.stroke();
  const ring = (o.ring || '').toUpperCase();
  if (ring) {
    x.font = `600 ${size * 0.075}px Georgia, serif`;
    x.textAlign = 'center'; x.textBaseline = 'middle';
    const chars = ring.split('');
    const step = (Math.PI * 2) / chars.length;
    chars.forEach((ch, i) => {
      x.save(); x.translate(r, r); x.rotate(i * step - Math.PI / 2 + Math.PI / 2);
      x.fillText(ch, 0, -r * 0.78); x.restore();
    });
  }
  x.font = `700 ${size * (o.center.length > 4 ? 0.17 : 0.24)}px Georgia, serif`;
  x.textAlign = 'center'; x.textBaseline = 'middle';
  x.fillText(o.center, r, r * (o.sub ? 0.9 : 1));
  if (o.sub) { x.font = `600 ${size * 0.08}px Georgia, serif`; x.fillText(o.sub.toUpperCase(), r, r * 1.28); }
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  return t;
}

function metal(color, rough = 0.28) { return new MeshStandardMaterial({ color, metalness: 1, roughness: rough }); }
function lacquer(color, rough = 0.22) { return new MeshPhysicalMaterial({ color, metalness: 0.1, roughness: rough, clearcoat: 1, clearcoatRoughness: 0.08 }); }

// ── Objetos ──────────────────────────────────────────────
function seal(o, q) {
  const g = new Group();
  const handle = new Mesh(lathe([[0, 0], [0.34, 0.02], [0.42, 0.25], [0.3, 0.55], [0.22, 0.9], [0.24, 1.2], [0.42, 1.48], [0.46, 1.62], [0.36, 1.78], [0, 1.82]], q), lacquer(o.dark));
  handle.material = lacquer(o.handle || o.dark);
  handle.position.y = 0.32; g.add(handle);
  const collar = new Mesh(new CylinderGeometry(0.62, 0.66, 0.16, q), metal(o.accent));
  collar.position.y = 0.26; g.add(collar);
  const base = new Mesh(new CylinderGeometry(0.86, 0.86, 0.22, q), metal(o.accent, 0.35));
  base.position.y = 0.08; g.add(base);
  const ring = new Mesh(new TorusGeometry(0.86, 0.025, 8, q), metal(o.accent, 0.2));
  ring.rotation.x = Math.PI / 2; ring.position.y = 0.19; g.add(ring);
  const face = new Mesh(new CylinderGeometry(0.84, 0.84, 0.01, q), new MeshStandardMaterial({ map: textTexture({ bg: o.faceBg, fg: o.faceFg, ring: o.ring, center: o.center, sub: o.sub }, 512), metalness: 0.4, roughness: 0.5 }));
  face.position.y = -0.035; g.add(face);
  g.position.y = -0.9;
  const wrap = new Group(); wrap.add(g);
  wrap.userData.rest = { rx: 0.35, rz: -0.18 };
  return wrap;
}

function pen(o, q) {
  const g = new Group();
  const body = new Mesh(lathe([[0, -1.9], [0.12, -1.86], [0.17, -1.5], [0.2, -0.4], [0.2, 0.7], [0.19, 0.75], [0, 0.75]], q), lacquer(o.dark));
  g.add(body);
  const cap = new Mesh(lathe([[0, 0.7], [0.215, 0.72], [0.225, 1.5], [0.2, 1.95], [0.1, 2.02], [0, 2.03]], q), lacquer(o.dark));
  g.add(cap);
  [0.78, 0.9, 1.75].forEach((y) => { const r = new Mesh(new TorusGeometry(0.222, 0.018, 8, q), metal(o.accent)); r.rotation.x = Math.PI / 2; r.position.y = y; g.add(r); });
  const clip = new Mesh(new BoxGeometry(0.05, 0.95, 0.06), metal(o.accent)); clip.position.set(0, 1.45, 0.24); g.add(clip);
  const grip = new Mesh(lathe([[0, -1.9], [0.12, -1.88], [0.1, -2.1], [0, -2.12]], q), metal(o.accent, 0.4)); g.add(grip);
  const nib = new Mesh(new ConeGeometry(0.1, 0.55, q, 1, false), metal(o.accent, 0.18));
  nib.rotation.x = Math.PI; nib.position.y = -2.35; nib.scale.z = 0.35; g.add(nib);
  g.scale.setScalar(0.62);
  const wrap = new Group(); wrap.add(g);
  wrap.userData.rest = { rx: 0.25, rz: -0.85 };
  return wrap;
}

function wax(o, q) {
  const sh = new Shape();
  const n = 64;
  for (let i = 0; i <= n; i++) {
    const a = (i / n) * Math.PI * 2;
    const rr = 1 + 0.06 * Math.sin(a * 7) + 0.04 * Math.sin(a * 13 + 1) + 0.03 * Math.sin(a * 3 + 2);
    const px = Math.cos(a) * rr, py = Math.sin(a) * rr;
    i ? sh.lineTo(px, py) : sh.moveTo(px, py);
  }
  const geo = new ExtrudeGeometry(sh, { depth: 0.12, bevelEnabled: true, bevelThickness: 0.1, bevelSize: 0.1, bevelSegments: 4, curveSegments: q });
  geo.center();
  const bump = textTexture({ bg: '#808080', fg: '#ffffff', ring: o.ring, center: o.center, sub: o.sub }, 512);
  bump.wrapS = bump.wrapT = RepeatWrapping; bump.repeat.set(0.5, 0.5); bump.offset.set(0.5, 0.5);
  const face = new MeshPhysicalMaterial({ color: o.accent, roughness: 0.42, metalness: 0, clearcoat: 0.35, clearcoatRoughness: 0.35, bumpMap: bump, bumpScale: 4 });
  const side = new MeshPhysicalMaterial({ color: o.accent, roughness: 0.5, metalness: 0, clearcoat: 0.2 });
  const m = new Mesh(geo, [face, side]);
  const wrap = new Group(); wrap.add(m);
  wrap.userData.rest = { rx: -0.2, rz: 0.1 };
  wrap.userData.spin = 0.18;
  return wrap;
}

function key(o, q) {
  const g = new Group();
  const house = new Shape();
  house.moveTo(-0.7, -0.6); house.lineTo(0.7, -0.6); house.lineTo(0.7, 0.25); house.lineTo(0, 0.85); house.lineTo(-0.7, 0.25); house.lineTo(-0.7, -0.6);
  const hole = new Path(); hole.moveTo(-0.25, -0.35); hole.lineTo(0.25, -0.35); hole.lineTo(0.25, 0.1); hole.lineTo(-0.25, 0.1); hole.lineTo(-0.25, -0.35);
  house.holes.push(hole);
  const bow = new Mesh(new ExtrudeGeometry(house, { depth: 0.16, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.05, bevelSegments: 3, curveSegments: 8 }), metal(o.accent, 0.22));
  bow.position.set(0, 1.15, -0.08); g.add(bow);
  const shaft = new Mesh(new CylinderGeometry(0.11, 0.11, 2.1, q), metal(o.accent, 0.25)); shaft.position.y = -0.4; g.add(shaft);
  [[-1.0, 0.36], [-1.2, 0.26], [-1.38, 0.42]].forEach(([y, w]) => { const t = new Mesh(new BoxGeometry(w, 0.13, 0.12), metal(o.accent, 0.25)); t.position.set(w / 2, y, 0); g.add(t); });
  g.scale.setScalar(0.72);
  const wrap = new Group(); wrap.add(g);
  wrap.userData.rest = { rx: 0.1, rz: -0.5 };
  return wrap;
}

function building(o, q) {
  const g = new Group();
  const c = document.createElement('canvas'); c.width = 256; c.height = 512;
  const x = c.getContext('2d');
  x.fillStyle = o.faceBg; x.fillRect(0, 0, 256, 512);
  const lit = [];
  for (let r = 0; r < 10; r++) for (let k = 0; k < 4; k++) { const on = (r * 7 + k * 3) % 5 < 2; lit.push(on); x.fillStyle = on ? o.accent : 'rgba(0,0,0,.28)'; x.fillRect(22 + k * 56, 24 + r * 47, 38, 30); }
  const tex = new CanvasTexture(c); tex.colorSpace = SRGBColorSpace;
  const mat = new MeshStandardMaterial({ map: tex, emissiveMap: tex, emissive: new Color(o.accent), emissiveIntensity: 0.35, roughness: 0.7, metalness: 0.1 });
  const roof = new MeshStandardMaterial({ color: o.dark, roughness: 0.6 });
  const tower = new Mesh(new BoxGeometry(1.1, 2.2, 1.1), [mat, mat, roof, roof, mat, mat]); tower.position.y = 0.1; g.add(tower);
  const low = new Mesh(new BoxGeometry(0.8, 1.1, 0.9), [mat, mat, roof, roof, mat, mat]); low.position.set(0.95, -0.45, 0.1); g.add(low);
  const plinth = new Mesh(new BoxGeometry(2.4, 0.12, 1.6), new MeshStandardMaterial({ color: o.dark, roughness: 0.5 })); plinth.position.set(0.4, -1.06, 0.1); g.add(plinth);
  g.scale.setScalar(0.85);
  const wrap = new Group(); wrap.add(g);
  wrap.userData.rest = { rx: 0.22, rz: 0 };
  wrap.userData.spin = 0.35;
  return wrap;
}

function tooth(o, q) {
  const g = new Group();
  const enamel = new MeshPhysicalMaterial({ color: '#F6F3EC', roughness: 0.18, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.06, sheen: 0.3 });
  const crown = new Mesh(lathe([[0, -0.05], [0.62, -0.02], [0.78, 0.25], [0.84, 0.6], [0.78, 0.9], [0.55, 1.02], [0.2, 0.96], [0, 0.92]], q), enamel);
  g.add(crown);
  [[0.36, 0.36], [-0.36, 0.36], [0.36, -0.36], [-0.36, -0.36]].forEach(([x, z]) => {
    const c = new Mesh(new SphereGeometry(0.34, q / 2, q / 4), enamel); c.position.set(x, 0.92, z); c.scale.y = 0.55; g.add(c);
  });
  [[-0.38, 0.22], [0.38, -0.22]].forEach(([x, rz]) => {
    const r = new Mesh(lathe([[0, -1.25], [0.12, -1.15], [0.24, -0.6], [0.36, 0], [0, 0]], q), enamel);
    r.position.x = x; r.rotation.z = rz; g.add(r);
  });
  const ring = new Mesh(new TorusGeometry(1.25, 0.022, 8, q), metal(o.accent, 0.2));
  ring.rotation.x = Math.PI / 2.4; ring.position.y = 0.35; g.add(ring);
  const spark = new Mesh(new SphereGeometry(0.07, 16, 8), metal(o.accent, 0.15)); spark.position.set(1.25, 0.35, 0); g.add(spark);
  g.position.y = -0.1;
  g.scale.setScalar(0.95);
  const wrap = new Group(); wrap.add(g);
  wrap.userData.rest = { rx: 0.28, rz: -0.12 };
  wrap.userData.spin = 0.3;
  return wrap;
}

function scales(o, q) {
  const g = new Group();
  const m = metal(o.accent, 0.24);
  const base = new Mesh(lathe([[0, -1.6], [0.75, -1.6], [0.78, -1.5], [0.55, -1.42], [0.2, -1.3], [0.12, -1.2], [0, -1.2]], q), lacquer(o.dark));
  g.add(base);
  const col = new Mesh(new CylinderGeometry(0.06, 0.08, 2.6, q), m); col.position.y = 0.05; g.add(col);
  const top = new Mesh(new SphereGeometry(0.13, q / 2, q / 4), m); top.position.y = 1.42; g.add(top);
  const beam = new Mesh(new BoxGeometry(2.6, 0.06, 0.06), m); beam.position.y = 1.2; g.add(beam);
  const pivot = new Mesh(new TorusGeometry(0.12, 0.03, 8, q), m); pivot.position.y = 1.2; g.add(pivot);
  [-1.25, 1.25].forEach((x) => {
    [-0.28, 0.28].forEach((dx) => {
      const ch = new Mesh(new CylinderGeometry(0.012, 0.012, 1.15, 6), m);
      ch.position.set(x + dx / 2, 0.66, 0); ch.rotation.z = dx > 0 ? -0.24 : 0.24; g.add(ch);
    });
    const pan = new Mesh(lathe([[0, -0.08], [0.32, -0.06], [0.44, 0.04], [0.46, 0.08], [0, 0.0]], q), m);
    pan.position.set(x, 0.08, 0); g.add(pan);
  });
  g.scale.setScalar(0.78);
  const wrap = new Group(); wrap.add(g);
  wrap.userData.rest = { rx: 0.18, rz: 0 };
  wrap.userData.spin = 0.32;
  return wrap;
}

const KINDS = { seal, pen, wax, key, building, tooth, scales };

export function mount(el, opts) {
  const o = Object.assign({ kind: 'seal', accent: '#C29B5A', dark: '#0E3B5C', faceBg: '#e8dcc4', faceFg: '#5b4520', ring: '', center: '', sub: '' }, opts || {});
  const small = matchMedia('(max-width: 760px)').matches;
  const rm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const q = small ? 32 : 64;
  let renderer;
  try { renderer = new WebGLRenderer({ antialias: !small, alpha: true, powerPreference: 'low-power' }); } catch (e) { return null; }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, small ? 1.5 : 2));
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  el.appendChild(renderer.domElement);
  renderer.domElement.setAttribute('aria-hidden', 'true');
  const scene = new Scene();
  if (!small) { const pm = new PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture; pm.dispose(); }
  scene.add(new AmbientLight(0xffffff, small ? 0.9 : 0.35));
  if (small) { const fl = new DirectionalLight(0xffffff, 1.1); fl.position.set(-4, 2, 3); scene.add(fl); }
  const dl = new DirectionalLight(0xffffff, 1.6); dl.position.set(3, 4, 5); scene.add(dl);
  const cam = new PerspectiveCamera(32, 1, 0.1, 50); cam.position.set(0, 0, 7.2);
  const obj = (KINDS[o.kind] || seal)(o, q);
  scene.add(obj);
  const rest = obj.userData.rest || { rx: 0, rz: 0 };

  function size() {
    const w = el.clientWidth || 300, h = el.clientHeight || 300;
    renderer.setSize(w, h, false);
    renderer.domElement.style.width = '100%'; renderer.domElement.style.height = '100%';
    cam.aspect = w / h; cam.updateProjectionMatrix();
  }
  size();
  addEventListener('resize', size);

  let px = 0, py = 0, tx = 0, ty = 0, scroll = 0, t0 = performance.now(), visible = true, raf = 0;
  if (!small) addEventListener('pointermove', (e) => { tx = (e.clientX / innerWidth - 0.5); ty = (e.clientY / innerHeight - 0.5); }, { passive: true });
  const host = el.closest('[data-o3d-host]') || el.parentElement;
  function readScroll() { const r = host.getBoundingClientRect(); scroll = clamp(-r.top / Math.max(1, r.height), 0, 1); }
  addEventListener('scroll', readScroll, { passive: true }); readScroll();

  function frame(now) {
    const t = (now - t0) / 1000;
    const intro = rm ? 1 : ease(t / 1.6);
    px = lerp(px, tx, 0.06); py = lerp(py, ty, 0.06);
    const spin = obj.userData.spin != null ? obj.userData.spin : 0.25;
    obj.rotation.y = (rm ? 0.6 : t * spin) + (1 - intro) * -2.4 + px * 0.6 + scroll * 1.6;
    obj.rotation.x = rest.rx + py * 0.3 + scroll * (o.kind === 'seal' ? 0.9 : 0.4);
    obj.rotation.z = rest.rz;
    const s = (small ? 0.82 : 1) * (0.6 + 0.4 * intro);
    obj.scale.setScalar(s);
    obj.position.y = (rm ? 0 : Math.sin(t * 1.1) * 0.08) - scroll * 1.2 + (1 - intro) * 0.6;
    renderer.domElement.style.opacity = String(intro * (1 - scroll * 0.7));
    renderer.render(scene, cam);
    if (visible && !rm) raf = requestAnimationFrame(frame);
  }
  new IntersectionObserver((e) => {
    visible = e[0].isIntersecting;
    if (visible && !rm) { cancelAnimationFrame(raf); raf = requestAnimationFrame(frame); }
  }).observe(el);
  document.addEventListener('visibilitychange', () => { if (document.hidden) cancelAnimationFrame(raf); else if (visible && !rm) raf = requestAnimationFrame(frame); });
  requestAnimationFrame(frame);
  if (rm) requestAnimationFrame(() => frame(performance.now()));
  el.classList.add('o3d-on');
  return { renderer, scene };
}

window.O3D = { mount };
document.querySelectorAll('[data-o3d]').forEach((el) => {
  try { mount(el, JSON.parse(el.getAttribute('data-o3d') || '{}')); } catch (e) { /* sin 3D: la web sigue igual */ }
});
