import * as THREE from 'three';
import { loadAbbey, PointCloud } from './cloud.js';
import { Music } from './music.js';
import { Captions, photoCredits } from './captions.js';
import { Voice, MAX_RATE } from './voice.js';
import { colorAvailable, COLOR_PLACES, COLOR_ROOMS } from './color-files.js';
import tourPlan from './tour.json';
import placeTexts from './places.json';
import mapProjection from './minimap.json';
import mapTodayUrl from './minimap-today.webp?url';
import mapRebuiltUrl from './minimap-rebuilt.webp?url';
import mapProjectUrl from './minimap-projet.webp?url';
import { drawPlaces, fromAxes, linkOf, MAP_PLACES, onMap, placeIn } from './map-places.js';
import { isProject, PROJECT_INVENTED, PROJECT_LINKS, PROJECT_PLACES, PROJECT_TEXT, PROJECT_WIDE_TEXT } from './projet-textes.js';

const DEFAULT_DATA = 'https://earmm4k9vwqulmnw.public.blob.vercel-storage.com/abbaye';
const baseUrl = new URLSearchParams(location.search).get('data') || DEFAULT_DATA;
// A headset's browser has no more power to spare than a phone, whichever pointer it reports.
const isTouch = matchMedia('(pointer: coarse)').matches || /OculusBrowser|Quest/.test(navigator.userAgent);
// URL options: detail=<millions of points>, precharger=1 (download the tour first), lieux=<lieu,lieu>.
// Phones and tablets ignore the first two: they keep following their own frame rate, and such a
// download could be too much for them. Past 16 million points, a preloaded tour gains next to nothing.
const options = new URLSearchParams(location.search);
// A browser short of memory closes the page without a word and opens it again. Where the tour was is noted as it goes, and
// wiped when the page is left on purpose: a note still there means it was cut short. It then resumes, with less detail.
const TOUR_NOTE = 'tourAt';
const TOUR_NOTE_EVERY = 2000;
const TOUR_NOTE_AGE = 3_600_000;
const cutShort = readTourNote();
function readTourNote() {
  try {
    const note = JSON.parse(sessionStorage.getItem(TOUR_NOTE));
    return note && Date.now() - note.when < TOUR_NOTE_AGE ? note : null;
  } catch {
    return null;
  }
}
function wipeTourNote() {
  try { sessionStorage.removeItem(TOUR_NOTE); } catch { /* private mode */ }
}
addEventListener('pagehide', wipeTourNote);

// The same for the colours, the heaviest by far, wherever they are looked at: a note stands while a phone shows them, and
// goes as soon as the page is hidden or left. Found on arrival, it means the page was closed for want of memory: the next
// ones hold less, and after several in a row the colours wait to be asked for.
const COLOUR_NOTE = 'colourOpen';
const TROUBLE_NOTE = 'colourTrouble';
const TROUBLE_AGE = 7 * 86_400_000;
const TROUBLE_LIMIT = 3;
function readNote(name, age) {
  try {
    const note = JSON.parse(localStorage.getItem(name));
    return note && Date.now() - note.when < age ? note : null;
  } catch {
    return null;
  }
}
function writeNote(name, note) {
  try {
    if (note) localStorage.setItem(name, JSON.stringify({ ...note, when: Date.now() }));
    else localStorage.removeItem(name);
  } catch { /* private mode */ }
}
const colourTrouble = (() => {
  if (!isTouch) return 0;
  const before = readNote(TROUBLE_NOTE, TROUBLE_AGE)?.times ?? 0;
  if (!readNote(COLOUR_NOTE, TOUR_NOTE_AGE)) return before;
  writeNote(COLOUR_NOTE, null);
  writeNote(TROUBLE_NOTE, { times: before + 1 });
  return before + 1;
})();
function noteColours() {
  if (isTouch) writeNote(COLOUR_NOTE, colorWanted && colorScene && !document.hidden ? {} : null);
}
addEventListener('pagehide', () => { if (isTouch) writeNote(COLOUR_NOTE, null); });
document.addEventListener('visibilitychange', noteColours);

const preloadWanted = options.has('precharger') && !isTouch;
const DETAIL_MAX = preloadWanted ? 16 : 40;
const chosenDetail = isTouch ? 0
  : THREE.MathUtils.clamp(Number(options.get('detail')) || (preloadWanted ? DETAIL_MAX : 0), 0, DETAIL_MAX);
const chosenPlaces = options.get('lieux')?.split(',');
// The monks' rooms are a private space: only /admin loads them, from the private store behind api/prive.js
// (addresses come out as /api/prive?path=/chambres/…).
const isAdmin = location.pathname.replace(/\/+$/, '') === '/admin';
const PRIVATE_DATA = '/api/prive?path=';
// The films of the flights, for the headset (pipeline/film_360.mjs): beside the points, or in data/out while working.
const FILM_BASE = import.meta.env.DEV ? '' : baseUrl;

const canvas = document.getElementById('view');
const stats = document.getElementById('stats');
const showError = (message) => {
  const box = document.getElementById('error');
  box.textContent = message;
  box.hidden = false;
};

let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, alpha: false, antialias: false, powerPreference: 'high-performance' });
} catch {
  showError("Votre navigateur ne permet pas d'afficher cette vue 3D (WebGL indisponible).");
  throw new Error('WebGL unavailable');
}
// The points can arrive and still draw nothing: this too must not look like an endless wait.
const GRAPHICS_TROUBLE = "La carte graphique n'arrive pas à afficher les points. Mettez à jour son pilote ou essayez un autre navigateur.";
renderer.debug.onShaderError = (gl, program, vertexShader, fragmentShader) => {
  console.error('shader', gl.getProgramInfoLog(program), gl.getShaderInfoLog(vertexShader), gl.getShaderInfoLog(fragmentShader));
  showError(GRAPHICS_TROUBLE);
};
canvas.addEventListener('webglcontextlost', () => showError(GRAPHICS_TROUBLE));
// The card has lost everything, and the page keeps no copy: load it all again.
canvas.addEventListener('webglcontextrestored', () => {
  document.getElementById('error').hidden = true;
  cloud?.rest(0);
  colorScene = null;
  colorShown = null;
  document.body.classList.remove('coloured');
  if (colorWanted) setColor(true);
  stale = dirty = true;
});

let dataTrouble = false;
function showDataTrouble(error) {
  if (Boolean(error) === dataTrouble) return;
  dataTrouble = Boolean(error);
  if (error) {
    showError(`Les données de l'abbaye n'arrivent pas (${error.message}). La connexion à vercel-storage.com est peut-être bloquée par un antivirus, une extension du navigateur ou le réseau. Le chargement continue d'essayer.`);
  } else {
    document.getElementById('error').hidden = true;
  }
}
renderer.autoClear = false;
let pixelRatio = Math.min(devicePixelRatio, isTouch ? 1.25 : 1.5);
renderer.setPixelRatio(pixelRatio);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(70, 1, 0.05, 4000);
camera.up.set(0, 0, 1);

const target = new THREE.WebGLRenderTarget(1, 1, {
  minFilter: THREE.NearestFilter,
  magFilter: THREE.NearestFilter,
  depthTexture: new THREE.DepthTexture(1, 1, THREE.UnsignedIntType),
});

// Eye-dome lighting: without colour, depth edges are what make the walls readable.
const edl = new THREE.ShaderMaterial({
  depthTest: false,
  depthWrite: false,
  uniforms: {
    tColor: { value: target.texture },
    tDepth: { value: target.depthTexture },
    uTexel: { value: new THREE.Vector2() },
    uNear: { value: camera.near },
    uFar: { value: camera.far },
    uStrength: { value: 1 },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tColor, tDepth;
    uniform vec2 uTexel;
    uniform float uNear, uFar, uStrength;
    varying vec2 vUv;
    float logDepth(vec2 uv) {
      float d = texture2D(tDepth, uv).r;
      if (d >= 1.0) return log2(uFar);
      return log2(uNear * uFar / (uFar - d * (uFar - uNear)));
    }
    void main() {
      vec2 dirs[8];
      dirs[0] = vec2(1, 0); dirs[1] = vec2(-1, 0); dirs[2] = vec2(0, 1); dirs[3] = vec2(0, -1);
      dirs[4] = vec2(0.71, 0.71); dirs[5] = vec2(-0.71, 0.71); dirs[6] = vec2(0.71, -0.71); dirs[7] = vec2(-0.71, -0.71);
      float center = logDepth(vUv);
      float sum = 0.0;
      for (int i = 0; i < 8; i++) sum += max(center - logDepth(vUv + dirs[i] * uTexel * 1.5), 0.0);
      float shade = exp(-sum * 1.1 * uStrength);
      vec3 color = texture2D(tColor, vUv).rgb;
      gl_FragColor = vec4(color * shade, 1.0);
    }
  `,
});
const quadScene = new THREE.Scene();
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), edl);
quadScene.add(quad);
const quadCamera = new THREE.Camera();

// Improved rendering, computed on the fly from what the points draw on screen, in three steps:
// keep colour and distance together, close the gaps between points and hide what shows through
// them (screen-space visibility operator, after Pintus et al. 2011 and Bouchiba et al. 2017),
// then light the surfaces using normals estimated from the depth image.
const canImprove = renderer.capabilities.isWebGL2 && renderer.extensions.has('EXT_color_buffer_float');
const FILL_RADII = [1, 2, 4];
const fillOptions = {
  type: THREE.FloatType,
  minFilter: THREE.NearestFilter,
  magFilter: THREE.NearestFilter,
  depthBuffer: false,
};
let fillA = new THREE.WebGLRenderTarget(1, 1, fillOptions);
let fillB = new THREE.WebGLRenderTarget(1, 1, fillOptions);
const fullScreen = /* glsl */ `
  varying vec2 vUv;
  void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }
`;
const passOptions = { depthTest: false, depthWrite: false, vertexShader: fullScreen };

const seedPass = new THREE.ShaderMaterial({
  ...passOptions,
  uniforms: {
    tColor: { value: target.texture },
    tDepth: { value: target.depthTexture },
    uNear: { value: camera.near },
    uFar: { value: camera.far },
  },
  fragmentShader: /* glsl */ `
    uniform sampler2D tColor, tDepth;
    uniform float uNear, uFar;
    varying vec2 vUv;
    void main() {
      float d = texture2D(tDepth, vUv).r;
      float distance = d >= 1.0 ? 0.0 : uNear * uFar / (uFar - d * (uFar - uNear));
      gl_FragColor = vec4(texture2D(tColor, vUv).rgb, distance);
    }
  `,
});

const fillPass = new THREE.ShaderMaterial({
  ...passOptions,
  uniforms: {
    tPrev: { value: null },
    uTexel: { value: new THREE.Vector2() },
    uRadius: { value: 1 },
  },
  fragmentShader: /* glsl */ `
    uniform sampler2D tPrev;
    uniform vec2 uTexel;
    uniform float uRadius;
    varying vec2 vUv;
    void main() {
      vec4 here = texture2D(tPrev, vUv);
      float center = here.a > 0.0 ? here.a : 1e9;
      float limit = center - max(0.03, center * 0.02);
      vec2 dirs[8];
      dirs[0] = vec2(1, 0); dirs[1] = vec2(0.71, 0.71); dirs[2] = vec2(0, 1); dirs[3] = vec2(-0.71, 0.71);
      dirs[4] = vec2(-1, 0); dirs[5] = vec2(-0.71, -0.71); dirs[6] = vec2(0, -1); dirs[7] = vec2(0.71, -0.71);
      vec4 around[8];
      float nearest = 1e9;
      for (int i = 0; i < 8; i++) {
        around[i] = texture2D(tPrev, vUv + dirs[i] * uRadius * uTexel);
        if (around[i].a > 0.0) nearest = min(nearest, around[i].a);
      }
      // A pixel with something closer on opposite sides sits in a gap: what it shows is behind the surface.
      int pairs = 0;
      for (int i = 0; i < 4; i++) {
        float a = around[i].a, b = around[i + 4].a;
        if (a > 0.0 && b > 0.0 && a < limit && b < limit) pairs++;
      }
      vec4 sum = vec4(0.0);
      float count = 0.0;
      if (pairs < 3) {
        // A speck floating alone in front of everything is scanner noise: use what lies behind it.
        float clear = 0.0;
        for (int i = 0; i < 8; i++) {
          if (around[i].a <= 0.0) clear += 1.0;
          if (here.a > 0.0 && around[i].a > here.a + max(0.03, here.a * 0.02)) {
            sum += around[i];
            count += 1.0;
          }
        }
        // At the widest radius, nothing at all around it means a dot in the open sky.
        if (uRadius >= 4.0 && clear >= 8.0) gl_FragColor = vec4(0.0);
        else gl_FragColor = count >= 7.0 ? sum / count : here;
        return;
      }
      float cluster = nearest + max(0.03, nearest * 0.03);
      for (int i = 0; i < 8; i++) {
        if (around[i].a > 0.0 && around[i].a < cluster) {
          sum += around[i];
          count += 1.0;
        }
      }
      gl_FragColor = sum / count;
    }
  `,
});

const SKY_SHADER = /* glsl */ `
  uniform vec3 uSun, uHorizon, uZenith, uGlow;
  uniform float uDisc, uNight;
  vec3 sky(vec3 world) {
    float up = clamp(world.z * 1.4 + 0.15, 0.0, 1.0);
    return mix(uHorizon, uZenith, pow(up, 0.7));
  }
  vec3 openSky(vec3 world) {
    float toSun = max(dot(world, uSun), 0.0);
    vec3 color = sky(world) + uGlow * (pow(toSun, 5.0) * 0.45 + pow(toSun, 60.0) * 0.5);
    float above = smoothstep(-0.01, 0.02, world.z);
    color += above * uDisc * smoothstep(0.9993, 0.9997, toSun) * vec3(1.0, 0.97, 0.88);
    float star = fract(sin(dot(floor(world * 260.0), vec3(12.9898, 78.233, 37.719))) * 43758.5453);
    return color + above * uNight * step(0.9972, star) * star * vec3(0.8, 0.85, 1.0);
  }
`;

const shadePass = new THREE.ShaderMaterial({
  ...passOptions,
  uniforms: {
    tFill: { value: null },
    uTexel: { value: new THREE.Vector2() },
    uTan: { value: new THREE.Vector2() },
    uViewToWorld: { value: new THREE.Matrix3() },
    uSun: { value: new THREE.Vector3(0.45, -0.55, 0.7).normalize() },
    uHorizon: { value: new THREE.Color() },
    uZenith: { value: new THREE.Color() },
    uGlow: { value: new THREE.Color() },
    uAmbient: { value: new THREE.Color() },
    uKey: { value: new THREE.Color() },
    uDisc: { value: 0 },
    uNight: { value: 0 },
    uStrength: { value: 1 },
  },
  fragmentShader: /* glsl */ `
    uniform sampler2D tFill;
    uniform vec2 uTexel, uTan;
    uniform mat3 uViewToWorld;
    uniform vec3 uAmbient, uKey;
    uniform float uStrength;
    varying vec2 vUv;
    ${SKY_SHADER}
    vec3 viewPosition(vec2 uv, float z) { return vec3((uv * 2.0 - 1.0) * uTan * z, -z); }
    // On each side, follow the neighbour lying on the same surface.
    vec3 slope(vec2 step, vec3 center) {
      float a = texture2D(tFill, vUv + step).a, b = texture2D(tFill, vUv - step).a;
      bool useA = a > 0.0 && (b <= 0.0 || abs(a + center.z) < abs(b + center.z));
      if (useA) return viewPosition(vUv + step, a) - center;
      if (b > 0.0) return center - viewPosition(vUv - step, b);
      return vec3(0.0);
    }
    void main() {
      vec4 here = texture2D(tFill, vUv);
      vec3 ray = uViewToWorld * normalize(vec3((vUv * 2.0 - 1.0) * uTan, -1.0));
      if (here.a <= 0.0) {
        gl_FragColor = vec4(openSky(ray), 1.0);
        return;
      }
      float z = here.a;
      vec3 p = viewPosition(vUv, z);
      // A wide baseline: over a few pixels only, depth noise would look like a rough surface.
      vec3 dx = slope(vec2(uTexel.x * 5.0, 0.0), p);
      vec3 dy = slope(vec2(0.0, uTexel.y * 5.0), p);
      vec3 normal = cross(dx, dy);
      normal = dot(normal, normal) > 0.0 ? normalize(normal) : normalize(-p);
      if (dot(normal, p) > 0.0) normal = -normal;
      vec3 worldNormal = uViewToWorld * normal;

      vec2 dirs[8];
      dirs[0] = vec2(1, 0); dirs[1] = vec2(-1, 0); dirs[2] = vec2(0, 1); dirs[3] = vec2(0, -1);
      dirs[4] = vec2(0.71, 0.71); dirs[5] = vec2(-0.71, 0.71); dirs[6] = vec2(0.71, -0.71); dirs[7] = vec2(-0.71, -0.71);
      float edge = 0.0, occlusion = 0.0, weight = 1.0;
      vec3 color = here.rgb;
      for (int i = 0; i < 8; i++) {
        float near = texture2D(tFill, vUv + dirs[i] * uTexel * 1.5).a;
        if (near > 0.0) edge += max(log2(z) - log2(near), 0.0);
        float wide = texture2D(tFill, vUv + dirs[i] * uTexel * 8.0).a;
        if (wide > 0.0 && z - wide > z * 0.008 && z - wide < z * 0.25) occlusion += 1.0;
        // Laser speckle: average with the neighbours lying on the same surface.
        vec4 close = texture2D(tFill, vUv + dirs[i] * uTexel);
        if (i < 4 && close.a > 0.0 && abs(close.a - z) < z * 0.01 + 0.005) {
          color += close.rgb;
          weight += 1.0;
        }
      }
      color /= weight;
      vec3 light = (0.62 + 0.2 * worldNormal.z) * uAmbient + 0.4 * max(dot(worldNormal, uSun), 0.0) * uKey;
      float shade = exp(-edge * 1.1 * uStrength) * (1.0 - 0.055 * occlusion * uStrength);
      vec3 lit = color * light * shade;
      float haze = 1.0 - exp(-z / 600.0);
      gl_FragColor = vec4(mix(lit, sky(ray), haze), 1.0);
    }
  `,
});
let improved = canImprove;

// Occlusion: a small map of the farthest visible distance on screen. It lets the selection skip
// what hides behind walls and spend the point budget on the surfaces actually in view.
const OCCLUSION_STEP = 4;
const reduceOptions = { ...fillOptions };
const reduceA = new THREE.WebGLRenderTarget(1, 1, reduceOptions);
const reduceB = new THREE.WebGLRenderTarget(1, 1, reduceOptions);
const reducePass = new THREE.ShaderMaterial({
  ...passOptions,
  uniforms: { tPrev: { value: null }, uTexel: { value: new THREE.Vector2() } },
  fragmentShader: /* glsl */ `
    uniform sampler2D tPrev;
    uniform vec2 uTexel;
    varying vec2 vUv;
    void main() {
      // A few gaps in a wall do not make an opening; a mostly empty cell does.
      float farthest = 0.0;
      float empty = 0.0;
      for (int x = -2; x < 2; x++) {
        for (int y = -2; y < 2; y++) {
          float d = texture2D(tPrev, vUv + (vec2(x, y) + 0.5) * uTexel).a;
          if (d <= 0.0 || d >= 1e8) empty += 1.0;
          else farthest = max(farthest, d);
        }
      }
      gl_FragColor = vec4(0.0, 0.0, 0.0, empty >= 8.0 ? 1e9 : farthest);
    }
  `,
});
let occlusionBusy = false;
let occlusionAt = 0;

// Fly camera
const look = { yaw: 0, pitch: 0 };
const velocity = new THREE.Vector3();
const keys = new Set();
// Metres per second: flying freely, then on foot, in a headset or beside the guide.
const FREE_SPEED = 10;
const WALKING_SPEED = 1.6;
let speed = FREE_SPEED;
let flight = null;
let dirty = true;
let cleanup = null;
let headset = null;
// The rebuilt abbey has a walk of its own in there (see vr-walk.js).
let headsetWalk = null;
const headsetOn = () => Boolean(headset?.active || headsetWalk?.active);
let drone = null;
// The walk of a monk through the rebuilt abbey (see monk.js).
let monk = null;
let stale = true;
let cloud = null;
let colorScene = null;
let colorWanted = false;
// 'fluide', 'auto' or 'haute' (see color.js).
let colorQuality = 'auto';
try {
  const kept = localStorage.getItem('colorQuality');
  if (['fluide', 'haute'].includes(kept) && !isTouch) colorQuality = kept;
} catch { /* private mode */ }
// What is on screen in colour: 'outside', the place of a room, or nothing.
let colorShown = null;

const speedValue = document.getElementById('speed-value');
function setSpeed(value) {
  speed = THREE.MathUtils.clamp(value, 0.2, 40);
  speedValue.textContent = `${speed.toFixed(1).replace('.', ',')} m/s`;
  dirty = true;
}
const SPEED_STEP = 1.25;
document.getElementById('speed-down').addEventListener('click', () => setSpeed(speed / SPEED_STEP));
document.getElementById('speed-up').addEventListener('click', () => setSpeed(speed * SPEED_STEP));

function applyLook() {
  const cp = Math.cos(look.pitch);
  const dir = new THREE.Vector3(cp * Math.cos(look.yaw), cp * Math.sin(look.yaw), Math.sin(look.pitch));
  camera.lookAt(camera.position.clone().add(dir));
  camera.updateMatrixWorld();
  dirty = true;
}

// In the finest colours, every pixel of the screen counts; the points have no use for so many.
const ratioNow = () => (colorShown && colorQuality === 'haute' && !isTouch ? Math.max(pixelRatio, Math.min(devicePixelRatio, 2)) : pixelRatio);

function resize() {
  if (headsetOn()) return;
  const w = innerWidth, h = innerHeight;
  const ratio = ratioNow();
  renderer.setPixelRatio(ratio);
  renderer.setSize(w, h, false);
  target.setSize(Math.round(w * ratio), Math.round(h * ratio));
  edl.uniforms.uTexel.value.set(1 / target.width, 1 / target.height);
  fillA.setSize(target.width, target.height);
  fillB.setSize(target.width, target.height);
  fillPass.uniforms.uTexel.value.set(1 / target.width, 1 / target.height);
  shadePass.uniforms.uTexel.value.set(1 / target.width, 1 / target.height);
  reduceA.setSize(Math.ceil(target.width / OCCLUSION_STEP), Math.ceil(target.height / OCCLUSION_STEP));
  reduceB.setSize(Math.ceil(reduceA.width / OCCLUSION_STEP), Math.ceil(reduceA.height / OCCLUSION_STEP));
  camera.aspect = w / h;
  if (tour) fovGoal = tourFov();
  if (drone) camera.fov = fovGoal = droneFov();
  if (monk) camera.fov = fovGoal = monkFov();
  camera.updateProjectionMatrix();
  dirty = true;
}
addEventListener('resize', resize);

// event.code is the physical key: KeyW is printed Z on AZERTY keyboards, KeyA is Q, KeyQ is A.
const KEY_MOVES = {
  KeyW: [1, 0, 0], ArrowUp: [1, 0, 0],
  KeyS: [-1, 0, 0], ArrowDown: [-1, 0, 0],
  KeyA: [0, -1, 0], ArrowLeft: [0, -1, 0],
  KeyD: [0, 1, 0], ArrowRight: [0, 1, 0],
};
const VERTICAL = { KeyE: 1, KeyQ: -1, PageUp: 1, PageDown: -1 };

addEventListener('keydown', (event) => {
  if (drone) {
    pilotKey(event);
    return;
  }
  if (monk) {
    walkerKey(event);
    return;
  }
  if ((event.target instanceof HTMLInputElement || event.target.getAttribute?.('role') === 'slider') && event.code.startsWith('Arrow')) return;
  if (event.code === 'Space' && tour && !event.repeat && !event.target.closest?.('button, input, select, summary, a, dialog, .guide, .welcome')) {
    event.preventDefault();
    pauseTour();
  }
  if (event.key === '+' || event.key === '=') setSpeed(speed * SPEED_STEP);
  if (event.key === '-' || event.key === '_') setSpeed(speed / SPEED_STEP);
  if (event.code in KEY_MOVES || event.code in VERTICAL || event.code.startsWith('Shift')) {
    keys.add(event.code);
    if (!event.code.startsWith('Shift')) takeOver();
    flight = null;
    if (event.code.startsWith('Arrow') || event.code.startsWith('Page')) event.preventDefault();
  }
});
addEventListener('keyup', (event) => {
  keys.delete(event.code);
  monk?.keys.delete(event.code);
});
addEventListener('blur', () => {
  keys.clear();
  monk?.keys.clear();
});

// Further than a click that trembles: from there, the visitor means to look around.
const DRAG_START = 5;
const pointers = new Map();
let pinch = null;
canvas.addEventListener('pointerdown', (event) => {
  if (drone || cleanup?.pointerDown(event)) return;
  canvas.setPointerCapture(event.pointerId);
  pointers.set(event.pointerId, { x: event.clientX, y: event.clientY, startX: event.clientX, startY: event.clientY });
  pinch = null;
  flight = null;
  document.getElementById('help').hidden = true;
});
canvas.addEventListener('pointermove', (event) => {
  if (cleanup?.pointerMove(event)) return;
  const last = pointers.get(event.pointerId);
  if (!last) return;
  const dx = event.clientX - last.x, dy = event.clientY - last.y;
  if (tour && !tour.free) {
    if (Math.hypot(event.clientX - last.startX, event.clientY - last.startY) < DRAG_START) return;
    takeOver();
  }
  last.x = event.clientX;
  last.y = event.clientY;
  if (monk) {
    if (document.pointerLockElement) return;
    monk.lookAround(dx * 0.0042, dy * 0.0042);
  } else if (pointers.size === 1) {
    // Zoomed in, the same gesture covers less of the scene.
    const turn = 0.0035 * Math.min(camera.fov / NORMAL_FOV, 1);
    look.yaw += dx * turn;
    look.pitch = THREE.MathUtils.clamp(look.pitch + dy * turn, -1.55, 1.55);
    applyLook();
  } else if (pointers.size === 2) {
    const [a, b] = [...pointers.values()];
    const now = { d: Math.hypot(a.x - b.x, a.y - b.y) };
    if (pinch) {
      const forward = new THREE.Vector3();
      camera.getWorldDirection(forward);
      const right = new THREE.Vector3().crossVectors(forward, camera.up).normalize();
      camera.position.addScaledVector(forward, (now.d - pinch.d) * 0.012 * speed);
      camera.position.addScaledVector(right, -dx * 0.005 * speed);
      camera.position.z += dy * 0.005 * speed;
      camera.updateMatrixWorld();
      dirty = true;
    }
    pinch = now;
  }
});
const release = (event) => {
  if (cleanup?.pointerUp()) return;
  const start = pointers.get(event.pointerId);
  if (monk && start && event.type === 'pointerup' && Math.hypot(event.clientX - start.startX, event.clientY - start.startY) < DRAG_START) walkerClick(event);
  pointers.delete(event.pointerId);
  pinch = null;
};
canvas.addEventListener('pointerup', release);
canvas.addEventListener('pointercancel', release);
// Zoom: the field of view narrows, so that the visitor stays where they are and goes through no wall. A pinch on
// a trackpad reaches the page as a wheel with Ctrl. The plain wheel sets the speed, except while cleaning.
const ZOOM_FOV = { min: 12, max: 100 };
function zoom(amount) {
  takeOver();
  flight = null;
  camera.fov = fovGoal = THREE.MathUtils.clamp(camera.fov * Math.exp(amount), ZOOM_FOV.min, ZOOM_FOV.max);
  camera.updateProjectionMatrix();
  dirty = true;
}
canvas.addEventListener('wheel', (event) => {
  event.preventDefault();
  if (drone || monk) return;
  // With Shift held, some systems turn the wheel sideways.
  const delta = event.deltaY || event.deltaX;
  if (event.ctrlKey) zoom(delta * 0.01);
  else if (cleanup) zoom(delta * 0.0015);
  else setSpeed(speed * Math.exp(-delta * 0.0012));
}, { passive: false });

function goTo(position, duration = 1.2, view = null) {
  flight = { from: camera.position.clone(), to: new THREE.Vector3(...position), t: 0, duration };
  if (view) {
    // Turn the shortest way round.
    const turn = Math.atan2(Math.sin(view.yaw - look.yaw), Math.cos(view.yaw - look.yaw));
    flight.look = { yaw: look.yaw, pitch: look.pitch, turn, rise: view.pitch - look.pitch };
  }
  velocity.set(0, 0, 0);
}

// Drone view: outside, south-east of the cloister garth and looking down at it.
const OVERVIEW_OFFSET = new THREE.Vector3(38, -32, 30);
const CLOISTER = ['cloitre_est', 'cloitre_ouest', 'cloitre_sud'];
function overviewOf(abbey) {
  const stations = abbey.zones.filter((z) => CLOISTER.includes(z.id)).flatMap((z) => z.stations);
  const center = stations
    .reduce((sum, s) => sum.add(new THREE.Vector3(...s.position)), new THREE.Vector3())
    .divideScalar(stations.length);
  const position = center.clone().add(OVERVIEW_OFFSET);
  const yaw = Math.atan2(-OVERVIEW_OFFSET.y, -OVERVIEW_OFFSET.x);
  const pitch = -Math.atan2(OVERVIEW_OFFSET.z, Math.hypot(OVERVIEW_OFFSET.x, OVERVIEW_OFFSET.y));
  return { position: position.toArray(), yaw, pitch };
}
// Level view from the first station towards the middle of the zone.
function viewInto(zone) {
  const first = zone.stations[0].position;
  const middle = zone.stations.reduce((sum, s) => sum.add(new THREE.Vector3(...s.position)), new THREE.Vector3())
    .divideScalar(zone.stations.length);
  return { yaw: Math.atan2(middle.y - first[1], middle.x - first[0]), pitch: 0 };
}
// The scanner positions of a zone, a few metres apart at least and named after where they lie in it:
// a side when the zone is wide enough in that direction, and a level when it has several.
const VIEWPOINT_GAP = 2.5;
const SIDE_MIN_EXTENT = 4;
const LEVEL_MIN_EXTENT = 2.5;
function viewpointsOf(zone) {
  if (!zone) return [];
  const axis = (i) => zone.stations.map((s) => s.position[i]);
  const range = (i) => [Math.min(...axis(i)), Math.max(...axis(i))];
  const [[x0, x1], [y0, y1], [z0, z1]] = [range(0), range(1), range(2)];
  // Lay them out along the long side of the zone, so that the buttons read in the order of the place.
  const along = x1 - x0 >= y1 - y0 ? 0 : 1;
  const sorted = [...zone.stations].sort((a, b) => a.position[along] - b.position[along] || a.position[1 - along] - b.position[1 - along]);
  const kept = [];
  for (const station of sorted) {
    const [x, y, z] = station.position;
    if (kept.some((other) => Math.hypot(other.position[0] - x, other.position[1] - y, other.position[2] - z) < VIEWPOINT_GAP)) continue;
    kept.push(station);
  }
  const third = (value, low, high, minus, plus, min) => {
    if (high - low < min) return '';
    const t = (value - low) / (high - low);
    return t < 1 / 3 ? minus : t > 2 / 3 ? plus : '';
  };
  const names = kept.map((station) => {
    const [x, y, z] = station.position;
    const northSouth = third(y, y0, y1, 'Sud', 'Nord', SIDE_MIN_EXTENT);
    const eastWest = third(x, x0, x1, 'ouest', 'est', SIDE_MIN_EXTENT);
    const side = northSouth && eastWest ? `${northSouth}-${eastWest}`
      : northSouth || (eastWest && eastWest[0].toUpperCase() + eastWest.slice(1)) || 'Centre';
    const level = third(z, z0, z1, 'bas', 'haut', LEVEL_MIN_EXTENT);
    return level ? `${side}, ${level}` : side;
  });
  const seen = new Map();
  return kept.map((station, i) => {
    const total = names.filter((name) => name === names[i]).length;
    seen.set(names[i], (seen.get(names[i]) ?? 0) + 1);
    return { ...station, label: total > 1 ? `${names[i]} ${seen.get(names[i])}` : names[i] };
  });
}

let showZone = () => {};
let goToOnMap = () => {};
const PLACE_PREFIX = 'lieu:';
const REBUILT_PLACE_PREFIX = 'reconstruit:';
// The rebuilt parts one can go to directly: the one raised (see church.js), the place of the tour it belongs to, then where
// the camera stands and what it looks at.
const REBUILT_PREFIX = 'reconstitution:';
const REBUILT = [
  { id: 'tout', label: 'L’abbaye entière, à explorer librement', part: 'all', place: 'abords', from: [-52, -28, 24], to: [2, 14, 2] },
  { id: 'eglise', label: 'L’église abbatiale, vue du dehors', part: 'church', place: 'nef', from: [-26.8, 56.5, 16.8], to: [6, 36, 5] },
  { id: 'eglise-interieur', label: 'L’église abbatiale, à l’intérieur', part: 'church', place: 'nef', from: [-5.9, 39.7, 1.3], to: [37, 25, 5] },
  { id: 'clocher', label: 'La chambre des cloches, en haut du clocher', part: 'all', place: 'croisee', from: [23.9, 26.4, 22.6], to: [6.2, 14.8, 2] },
  { id: 'galeries', label: 'Les galeries du cloître', part: 'galleries', place: 'cloitre', from: [-10.2, 6.5, 0.2], to: [11.9, 19.2, 0.9] },
  { id: 'refectoire', label: 'Le grand réfectoire', part: 'refectory', place: 'grand_refectoire', from: [-20.0, -3.3, -0.2], to: [-5.1, -8.6, 1.4] },
  { id: 'aile-ouest', label: 'L’aile ouest, vue du dehors', part: 'west', place: 'mur_ouest', from: [-44.8, 11.2, 3], to: [-23.5, 20.8, 1.5] },
  { id: 'cellier', label: 'L’aile ouest : le cellier', part: 'west', place: 'mur_ouest', from: [-14.0, 33.2, -0.3], to: [-21.4, 22.2, -0.6] },
  { id: 'hotellerie', label: 'L’aile ouest : l’hôtellerie', part: 'west', place: 'mur_ouest', from: [-26.7, 10.2, -0.3], to: [-19.9, 12.8, -0.6] },
  { id: 'entree', label: 'L’aile ouest : l’entrée', part: 'west', place: 'mur_ouest', from: [-28.7, 6.8, -0.5], to: [-19.8, 4.1, -0.5] },
  { id: 'cuisine-interieur', label: 'L’aile ouest : l’ancienne cuisine', part: 'west', place: 'mur_ouest', from: [-23.5, 1.1, -0.6], to: [-30.1, -1.3, -1] },
  { id: 'cuisine', label: 'L’ancienne cuisine, vue du passe-plat', part: 'west', place: 'mur_ouest', from: [-27.4, -21.2, 0.6], to: [-28.9, -5.4, 1.6] },
  { id: 'projet-2030', label: 'Le Projet 2030, vu du ciel', part: 'projet', place: 'abords', from: [-50, -24, 22], to: [4, 14, 1] },
  { id: 'projet-2030-choeur', label: 'Le Projet 2030, avec le transept et le chœur', part: 'projet2', place: 'abords', from: [44, 62, 23], to: [15, 33, 4] },
];
const WHOLE = REBUILT.find(({ part }) => part === 'all');
const PROJECT = REBUILT.find(({ part }) => part === 'projet');
const PROJECT_WIDE = REBUILT.find(({ part }) => part === 'projet2');
// Three abbeys one can be in: that of today, the rebuilt one, the one of the project. A single rebuilt part belongs to today's.
const stateOf = (choice) => (isProject(choice?.part) ? 'projet' : choice?.part === 'all' ? 'rebuilt' : 'today');
const WHOLES = { rebuilt: WHOLE, projet: PROJECT };
// The one chosen, outside the tour.
let rebuilt = null;
// The sky over the abbey at a given moment: the sun's real course, and colours chosen by its height above the
// horizon in degrees. Scanned surfaces take the light too; they cast no shadows, having none to compute from.
const ABBEY_LATITUDE = THREE.MathUtils.degToRad(46.8303);
const ABBEY_LONGITUDE = THREE.MathUtils.degToRad(-1.0592);
// The survey was not laid out on true north: its walls stand 19° from it, against 13.5° on the plan and on the aerial
// photograph of the IGN. The sun is turned as much, clockwise, to strike the walls as it really does.
const SURVEY_NORTH = THREE.MathUtils.degToRad(5.5);
const SKY_REFRESH = 60_000;
const SKY_STAGES = [
  { height: -18, horizon: [0.03, 0.04, 0.08], zenith: [0.012, 0.018, 0.045], glow: [0, 0, 0], ambient: [0.72, 0.76, 0.9], key: [0, 0, 0], disc: 0, night: 1 },
  { height: -6, horizon: [0.2, 0.18, 0.27], zenith: [0.05, 0.08, 0.19], glow: [0.28, 0.13, 0.12], ambient: [0.78, 0.78, 0.88], key: [0, 0, 0], disc: 0, night: 0.1 },
  { height: 0, horizon: [0.62, 0.48, 0.42], zenith: [0.16, 0.25, 0.44], glow: [0.75, 0.33, 0.12], ambient: [0.66, 0.6, 0.6], key: [0.85, 0.48, 0.28], disc: 1, night: 0 },
  { height: 8, horizon: [0.8, 0.72, 0.62], zenith: [0.22, 0.38, 0.62], glow: [0.55, 0.36, 0.2], ambient: [0.86, 0.82, 0.8], key: [1, 0.82, 0.62], disc: 1, night: 0 },
  { height: 25, horizon: [0.74, 0.8, 0.86], zenith: [0.24, 0.44, 0.72], glow: [0.28, 0.25, 0.2], ambient: [1, 1, 1], key: [1, 0.97, 0.92], disc: 1, night: 0 },
  { height: 60, horizon: [0.7, 0.8, 0.9], zenith: [0.18, 0.38, 0.7], glow: [0.25, 0.24, 0.2], ambient: [1.02, 1.02, 1.02], key: [1, 1, 0.98], disc: 1, night: 0 },
];
const skyTime = document.getElementById('sky-time');
const skyHour = document.getElementById('sky-hour');
const skyNow = document.getElementById('sky-now');
// The visit's summer day, the abbey's real hour ('now'), or an hour of that same summer day chosen on the slider.
let skyLive = false;

function sunDirection(date) {
  const rad = Math.PI / 180;
  const days = date.getTime() / 86_400_000 - 10957.5;
  const anomaly = (357.529 + 0.98560028 * days) * rad;
  const ecliptic = (280.459 + 0.98564736 * days + 1.915 * Math.sin(anomaly) + 0.02 * Math.sin(2 * anomaly)) * rad;
  const tilt = (23.439 - 0.00000036 * days) * rad;
  const declination = Math.asin(Math.sin(tilt) * Math.sin(ecliptic));
  const ascension = Math.atan2(Math.cos(tilt) * Math.sin(ecliptic), Math.cos(ecliptic));
  const hourAngle = (280.46061837 + 360.98564736629 * days) * rad + ABBEY_LONGITUDE - ascension;
  const sinLat = Math.sin(ABBEY_LATITUDE), cosLat = Math.cos(ABBEY_LATITUDE);
  return new THREE.Vector3(
    -Math.cos(declination) * Math.sin(hourAngle),
    cosLat * Math.sin(declination) - sinLat * Math.cos(declination) * Math.cos(hourAngle),
    sinLat * Math.sin(declination) + cosLat * Math.cos(declination) * Math.cos(hourAngle),
  ).applyAxisAngle(new THREE.Vector3(0, 0, 1), -SURVEY_NORTH);
}

// The light the visit opens with: a clear day at the start of summer, a little before noon on the clocks. The sun is
// high enough to reach into the cloister, and still low enough from the side to bring out the stones.
const SUMMER_HOUR = 12.5;
// The rebuilt abbey is seen on an afternoon of late September: a lower sun, right in front of the south windows, that
// comes in through the thickness of the walls.
const AUTUMN_LIGHT = new Date(Date.UTC(2026, 8, 28, 13));
const summerDay = (hour) => new Date(Date.UTC(2026, 5, 21) + (hour - 2) * 3_600_000);

// The hour on the clocks at the abbey, whatever the visitor's time zone.
function abbeyHour(date) {
  const parts = new Intl.DateTimeFormat('fr-FR', { timeZone: 'Europe/Paris', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(date);
  const part = (type) => Number(parts.find((p) => p.type === type).value);
  return part('hour') + part('minute') / 60;
}

function showSky() {
  const now = new Date();
  const hour = skyLive ? abbeyHour(now) : Number(skyHour.value);
  const sun = sunDirection(skyLive ? now : summerDay(hour));
  const height = THREE.MathUtils.radToDeg(Math.asin(sun.z));
  const next = Math.max(SKY_STAGES.findIndex((stage) => stage.height > height), 1);
  const low = SKY_STAGES[next - 1];
  const high = SKY_STAGES[next] ?? low;
  const t = THREE.MathUtils.clamp((height - low.height) / (high.height - low.height), 0, 1);
  const uniforms = shadePass.uniforms;
  const mixed = (name, color) => color.setRGB(...low[name].map((value, i) => value + (high[name][i] - value) * t));
  mixed('horizon', uniforms.uHorizon.value);
  mixed('zenith', uniforms.uZenith.value);
  mixed('glow', uniforms.uGlow.value);
  mixed('ambient', uniforms.uAmbient.value);
  mixed('key', uniforms.uKey.value);
  uniforms.uDisc.value = low.disc + (high.disc - low.disc) * t;
  uniforms.uNight.value = low.night + (high.night - low.night) * t;
  uniforms.uSun.value.copy(sun);
  // What shows behind the points in the raw rendering.
  renderer.setClearColor(uniforms.uHorizon.value.clone().lerp(uniforms.uZenith.value, 0.5));
  skyHour.value = hour;
  const whole = Math.floor(hour);
  skyTime.textContent = `${whole} h ${String(Math.round((hour - whole) * 60)).padStart(2, '0')}${skyLive ? ' (maintenant)' : ', en été'}`;
  skyNow.setAttribute('aria-pressed', String(skyLive));
  dirty = true;
}

function setupSky() {
  skyHour.addEventListener('input', () => {
    skyLive = false;
    showSky();
  });
  skyNow.addEventListener('click', () => {
    skyLive = true;
    showSky();
  });
  skyHour.value = SUMMER_HOUR;
  setInterval(() => { if (skyLive) showSky(); }, SKY_REFRESH);
  showSky();
}

// Where one can go to, in the abbey one is in: that of today, or the rebuilt one. Never both at once.
function listPlaces() {
  const select = document.getElementById('zone');
  const group = (label, options) => {
    const made = document.createElement('optgroup');
    made.label = label;
    made.append(...options);
    return made;
  };
  const state = stateOf(rebuilt);
  if (state !== 'today') {
    select.replaceChildren(new Option('Vue d’ensemble', `${REBUILT_PREFIX}${WHOLES[state].id}`), group(state === 'projet' ? 'Dans le Projet 2030' : 'Dans l’abbaye reconstruite',
      MAP_PLACES[state].map((place) => new Option(nameOnMap(place), `${REBUILT_PLACE_PREFIX}${linkOf(place)}`))));
    return;
  }
  select.replaceChildren(new Option('Vue d’ensemble', ''),
    group('Lieux de la visite', tourPlan.places.map(({ id }) => new Option(placeTexts.places[id].title, `${PLACE_PREFIX}${id}`))),
    group('Zones du relevé', abbeyZones.map(({ id, label }) => new Option(label, id))));
}

// A rebuilt part, or the whole, from where it is seen best.
function visitRebuilt(choice) {
  stopTour();
  forgetTour();
  chooseRebuilt(choice);
  standIn(null);
  const [x, y, z] = choice.to.map((value, axis) => value - choice.from[axis]);
  showZone(null, true);
  setSpeed(FREE_SPEED);
  goTo(choice.from, 1.6, { yaw: Math.atan2(y, x), pitch: Math.atan2(z, Math.hypot(x, y)) });
  setCurrentPlace(choice.place);
  if (!colorWanted) setColor(true);
}

function buildUi(abbey, startZone, overview) {
  const select = document.getElementById('zone');
  const list = document.getElementById('stations');
  showZone = (zone, keepChoice = false) => {
    if (!keepChoice) select.value = zone?.id ?? '';
    document.getElementById('stations-row').hidden = !zone || Boolean(tour);
    list.replaceChildren(...viewpointsOf(zone).map((station) => {
      const button = document.createElement('button');
      button.textContent = station.label;
      button.title = `Position du scanner ${station.name.match(/(\d+)$/)?.[1] ?? station.name}`;
      button.addEventListener('click', () => { stopTour(); goTo(station.position); });
      return button;
    }));
  };
  listPlaces();
  select.value = startZone?.id ?? '';
  select.addEventListener('change', () => {
    const { value } = select;
    if (value.startsWith(REBUILT_PLACE_PREFIX)) {
      goToOnMap(MAP_PLACES[stateOf(rebuilt)].find((place) => `${REBUILT_PLACE_PREFIX}${linkOf(place)}` === value), stateOf(rebuilt));
      return;
    }
    if (value.startsWith(REBUILT_PREFIX)) {
      visitRebuilt(REBUILT.find(({ id }) => `${REBUILT_PREFIX}${id}` === value));
      return;
    }
    stopTour();
    forgetTour();
    chooseRebuilt(null);
    if (select.value.startsWith(PLACE_PREFIX)) {
      const place = tourPlan.places.find((p) => `${PLACE_PREFIX}${p.id}` === select.value);
      const [x, y, z, yaw, pitch] = groundKeys(place)[place.from];
      showZone(null, true);
      goTo([x, y, z], 1.6, { yaw, pitch });
      setCurrentPlace(place.id);
      return;
    }
    const zone = abbey.zones.find((z) => z.id === select.value);
    showZone(zone);
    if (zone) {
      goTo(zone.stations[0].position, 1.6, viewInto(zone));
    } else {
      setSpeed(FREE_SPEED);
      goTo(overview.position, 1.6, overview);
    }
  });
  // From the map: a place of today, as in the list, or one of the rebuilt abbey, which then stands whole.
  goToOnMap = (chosen, state) => {
    const { id, title, view } = chosen;
    const stand = ([u, v, z, bearing, tilt]) => goTo([...fromAxes(u, v), z], 1.6, { yaw: THREE.MathUtils.degToRad(bearing) + mapProjection.axis, pitch: THREE.MathUtils.degToRad(tilt) });
    if (state === 'today') {
      // The list only names the places of the abbey one is in.
      chooseRebuilt(null);
      select.value = `${PLACE_PREFIX}${id}`;
      select.dispatchEvent(new Event('change'));
      if (view) stand(view);
      showMapOf('today');
      return;
    }
    stopTour();
    forgetTour();
    // The version of the project one is in stays.
    if (stateOf(rebuilt) !== state) chooseRebuilt(WHOLES[state]);
    select.value = `${REBUILT_PLACE_PREFIX}${linkOf(chosen)}`;
    standIn(chosen);
    showZone(null, true);
    if (view) {
      stand(view);
    } else {
      const place = tourPlan.places.find((p) => p.id === id);
      const [x, y, z, yaw, pitch] = groundKeys(place)[place.from];
      goTo([x, y, z], 1.6, { yaw, pitch });
    }
    setCurrentPlace(id);
    showStory();
    showPlaceTitle({ title: title ?? placeTexts.places[id].title, role: state === 'projet' ? 'Dans le Projet 2030 : une interprétation' : 'Dans l’abbaye reconstruite : une interprétation' });
    if (!colorWanted) setColor(true);
  };
  showZone(startZone);
  const intensity = document.getElementById('mode-intensity');
  const height = document.getElementById('mode-height');
  const setMode = (mode) => {
    cloud.material.uniforms.uMode.value = mode;
    intensity.setAttribute('aria-pressed', String(mode === 0));
    height.setAttribute('aria-pressed', String(mode === 1));
    dirty = true;
  };
  intensity.addEventListener('click', () => setMode(0));
  height.addEventListener('click', () => setMode(1));
  document.getElementById('size').addEventListener('input', (event) => {
    cloud.material.uniforms.uSize.value = Number(event.target.value);
    dirty = true;
  });
  const detail = document.getElementById('detail');
  detail.max = DETAIL_MAX;
  detail.value = cloud.pointBudget / 1e6;
  detail.addEventListener('input', () => {
    detailChanged = true;
    cloud.pointBudget = Number(detail.value) * 1e6;
    dirty = true;
  });
  document.getElementById('edl').addEventListener('input', (event) => {
    edl.uniforms.uStrength.value = Number(event.target.value);
    shadePass.uniforms.uStrength.value = Number(event.target.value);
    dirty = true;
  });
  const improvedButton = document.getElementById('render-improved');
  const rawButton = document.getElementById('render-raw');
  const setImproved = (value) => {
    improved = value;
    if (!value) cloud.occlusion = null;
    improvedButton.setAttribute('aria-pressed', String(value));
    rawButton.setAttribute('aria-pressed', String(!value));
    // With the gaps filled afterwards, points can stay small and keep their detail.
    cloud.material.uniforms.uMinSize.value = value ? 2.6 : 2.8;
    cloud.material.uniforms.uMaxSize.value = value ? 7 : 14;
    cloud.material.uniforms.uMinTone.value = value ? 0.08 : 0;
    dirty = true;
  };
  improvedButton.addEventListener('click', () => setImproved(true));
  rawButton.addEventListener('click', () => setImproved(false));
  improvedButton.disabled = !canImprove;
  setImproved(canImprove);
  setupProfiles(detail);
  const hideTraces = document.getElementById('hide-traces');
  hideTraces.hidden = !abbey.peopleMask;
  hideTraces.addEventListener('click', () => {
    const hidden = hideTraces.getAttribute('aria-pressed') !== 'true';
    hideTraces.setAttribute('aria-pressed', String(hidden));
    cloud.hideTraces(hidden);
  });
}

// A few sets of values for the sliders. Moving a slider by hand means no profile applies any more.
const PROFILES = {
  fluide: { detail: 8, size: 1.1, edl: 0.9 },
  equilibre: { detail: 16, size: 1, edl: 1 },
  detaille: { detail: 28, size: 0.9, edl: 1.2 },
};
function setupProfiles(detail) {
  const buttons = [...document.querySelectorAll('#profiles button')];
  const press = (name) => {
    for (const button of buttons) button.setAttribute('aria-pressed', String(button.dataset.profile === name));
  };
  const sliders = { detail, size: document.getElementById('size'), edl: document.getElementById('edl') };
  for (const slider of Object.values(sliders)) slider.addEventListener('input', () => press(null));
  for (const button of buttons) {
    button.addEventListener('click', () => {
      for (const [name, slider] of Object.entries(sliders)) {
        slider.value = Math.min(PROFILES[button.dataset.profile][name], Number(slider.max));
        slider.dispatchEvent(new Event('input'));
      }
      press(button.dataset.profile);
      // Only the richest one is a demand for detail at the cost of smoothness.
      detailChanged = button.dataset.profile === 'detaille';
    });
  }
  press(cloud.pointBudget === PROFILES.equilibre.detail * 1e6 ? 'equilibre' : null);
}

// Contemplative tour, planned ahead from the points (see pipeline/plan_tour.py): one key position per
// second at walking speed, along paths avoiding walls and furniture, sweeping the gaze over open spaces.
// Places in one chain of keys follow each other on foot. Between chains, a fade avoids flying through
// walls: to black while points come over the network, or a dissolve when they are already on disk.
const TOUR_SPEED = 0.6;
const TOUR_FADE = 0.9;
const TOUR_MAX_WAIT = 6;
const DISSOLVE_MAX_WAIT = 1.2;
const WARM_LEAD = 15;
// The voice is made to fit the walk; should it be late (slow network), the tour waits for it, but not for ever.
const VOICE_MAX_WAIT = 12;
const TOUR_WIDTH = 115;
const TOUR_MAX_FOV = 100;
const NORMAL_FOV = 70;
const fadeLayer = document.getElementById('fade');
const freezeLayer = document.getElementById('freeze');
const tourProgress = document.getElementById('tour-progress');
const tourTrack = document.getElementById('tour-track');
const tourFill = document.getElementById('tour-fill');
const tourThumb = document.getElementById('tour-thumb');
const tourPlace = document.getElementById('tour-place');
const tourLeft = document.getElementById('tour-left');
const tourPrevious = document.getElementById('tour-previous');
const tourNext = document.getElementById('tour-next');
const tourPreviousName = document.getElementById('tour-previous-name');
const tourNextName = document.getElementById('tour-next-name');
let tour = null;
let abbeyZones = [];
let fovGoal = NORMAL_FOV;

// As wide as the view allows, without stretching too much on an upright phone.
function tourFov() {
  const half = THREE.MathUtils.degToRad(TOUR_WIDTH) / 2;
  const fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(half) / camera.aspect));
  return THREE.MathUtils.clamp(fov, NORMAL_FOV, TOUR_MAX_FOV);
}

const tourMinutes = Math.round(tourPlan.places.reduce((sum, place) => sum + place.to - place.from, 0) / 60);

function tourStops() {
  return tourPlan.places.filter((place) => !chosenPlaces || chosenPlaces.includes(place.id))
    .map((place) => {
      const chain = headsetOn() ? place.ground ?? place.chain : place.chain;
      return { ...place, chain, keys: tourPlan.chains[chain] };
    });
}

// The tour opens with a flight. In a headset, on the map or when going there directly, the same place is seen on foot.
const groundKeys = (place) => tourPlan.chains[place.ground ?? place.chain];

// Where a stopped tour would pick up again, to the very instant.
let tourLeftAt = null;

// Whoever took the controls or left the tour gets a button to come back.
const tourResume = document.getElementById('tour-resume');
const tourPause = document.getElementById('tour-pause');
const tourHint = document.getElementById('tour-hint');
const TOUR_HINT_TIME = 7000;
let tourHintTimer = 0;
let tourHintSeen = false;

function showTourButton() {
  const away = tour ? tour.free : Boolean(tourLeftAt);
  tourResume.hidden = !away;
  // During the tour the bar holds its progress, otherwise where to go.
  document.body.classList.toggle('touring', Boolean(tour));
  const paused = Boolean(tour?.held);
  tourPause.classList.toggle('paused', paused);
  document.getElementById('tour-pause-text').textContent = paused ? 'Reprendre' : 'Pause';
  tourPause.title = paused ? 'Reprendre (barre d’espace)' : 'Mettre en pause (barre d’espace)';
  tourPause.setAttribute('aria-label', paused ? 'Reprendre la visite' : 'Mettre la visite en pause');
  tourResume.textContent = tour?.ended ? '▶ Reprendre la visite au lieu suivant' : '▶ Reprendre la visite';
}

// Everything but the few controls of the present visit is in the menu, the same on a computer and on a phone: a panel
// above its button, or a sheet at the bottom of a phone.
const foot = document.getElementById('foot');
const menu = document.getElementById('menu');
const menuButtons = ['menu-toggle', 'drone-menu', 'monk-menu'].map((id) => document.getElementById(id));
const visitButtons = [...document.querySelectorAll('#visits button')];

function showMenu(open) {
  if (menu.hidden === !open) return;
  if (open) {
    const present = drone ? LAPS_HERE[drone.lap].button : monk ? 'monk-open' : tour ? 'tour' : { today: 'free-open', rebuilt: 'visit-whole', projet: 'visit-projet' }[stateOf(rebuilt)];
    for (const button of visitButtons) button.setAttribute('aria-current', String(button.id === present));
    const left = !tour && tourLeftAt && tourStops()[tourLeftAt.index];
    document.getElementById('tour-note').textContent = left ? `Reprendre : ${placeTexts.places[left.id].title}` : `${tourMinutes} minutes, commentée`;
  }
  menu.hidden = !open;
  for (const button of menuButtons) button.setAttribute('aria-expanded', String(open));
  if (open) {
    menu.scrollTop = 0;
    document.getElementById('menu-close').focus({ preventScroll: true });
  } else if (menu.contains(document.activeElement) || document.activeElement === document.body) {
    menuButtons.find((button) => button.getClientRects().length)?.focus();
  }
}

for (const button of menuButtons) button.addEventListener('click', () => showMenu(menu.hidden));
document.getElementById('menu-close').addEventListener('click', () => showMenu(false));
canvas.addEventListener('pointerdown', () => showMenu(false));
// Escape closes a window opened over the page, and only it: the browser does it by itself.
addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && document.querySelector('dialog[open]')) event.stopImmediatePropagation();
}, { capture: true });
// Before the drone and the monk, who also leave with Escape.
addEventListener('keydown', (event) => {
  if (event.key !== 'Escape' || menu.hidden) return;
  event.stopImmediatePropagation();
  showMenu(false);
}, { capture: true });

// From one visit to another, wherever one is.
function goFree() {
  closeEnding();
  leaveDrone();
  leaveMonk();
  stopTour();
  chooseRebuilt(null);
}

// When a visit ends, what to see next: first of all the same thing in the other abbey.
const ending = document.getElementById('ending');
const endingChoices = document.getElementById('ending-choices');
const NEXT = {
  guided: { title: 'Visite guidée', note: 'L’abbaye d’aujourd’hui, commentée', go: () => { goFree(); fromTheTop(); voice.unlock(); startTour(); } },
  droneToday: { title: 'Vol en drone', note: 'Le même trajet de pilote, aujourd’hui', go: () => startDrone('today') },
  droneRebuilt: { title: 'Vol en drone', note: 'Dans l’abbaye reconstruite', ofRebuilt: true, go: () => startDrone('rebuilt') },
  monk: { title: 'Dans la peau d’un moine', note: 'Dans l’abbaye reconstruite', ofRebuilt: true, go: () => startMonk() },
  projectGuided: { title: 'Visite du Projet 2030', note: 'Une interprétation du projet, commentée', ofProject: true, go: () => startDrone('projet-visite') },
  projectFlight: { title: 'Vol en drone', note: 'Dans le Projet 2030', ofProject: true, go: () => startDrone('projet') },
};
const again = (go) => ({ title: 'Revoir', note: 'Depuis le début', go });

function showEnding(title, text, choices, { more = false } = {}) {
  showMenu(false);
  document.getElementById('ending-more').hidden = !more;
  document.getElementById('ending-title').textContent = title;
  document.getElementById('ending-text').textContent = text;
  // Without the colours there is no other abbey to show.
  endingChoices.replaceChildren(...choices.filter(({ ofRebuilt, ofProject }) => !(ofRebuilt || ofProject) || !document.getElementById('monk-open').hidden).map(({ title: name, note, ofRebuilt, ofProject, go }) => {
    const button = document.createElement('button');
    button.className = ofProject ? 'choice of-project' : ofRebuilt ? 'choice of-rebuilt' : 'choice';
    const [strong, span] = [document.createElement('strong'), document.createElement('span')];
    strong.textContent = name;
    span.textContent = note;
    button.append(strong, span);
    button.addEventListener('click', () => {
      closeEnding();
      canvas.focus();
      go();
    });
    return button;
  }));
  document.exitPointerLock?.();
  // After a flight, at the foot of the picture: the whole abbey stays in sight.
  ending.classList.toggle('low', Boolean(drone));
  ending.hidden = false;
  endingChoices.firstElementChild.focus();
}

function closeEnding() {
  ending.hidden = true;
}

function endTour() {
  showEnding('La visite guidée est terminée', 'Envie de voir l’abbaye telle qu’elle a pu être, avant sa ruine ?', [
    NEXT.monk, NEXT.droneRebuilt, NEXT.projectGuided, again(NEXT.guided.go), { title: 'Me promener ici', note: 'Exploration libre, aujourd’hui', go: goFree }]);
}

function endFlight() {
  const stay = { title: 'Me promener ici', note: `Exploration libre, ${{ today: 'aujourd’hui', rebuilt: 'abbaye reconstruite', projet: 'Projet 2030' }[LAPS_HERE[drone.lap].state]}`, go: leaveDrone };
  if (LAPS_HERE[drone.lap].state === 'projet') {
    const walked = LAPS_HERE[drone.lap].walk;
    const other = walked ? NEXT.projectFlight : NEXT.projectGuided;
    showEnding(walked ? 'La visite du Projet 2030 est terminée' : 'Fin du vol', 'C’était une interprétation d’un projet à l’étude, non soumise à la validation de ses architectes. Voulez-vous revoir l’abbaye telle qu’elle est ?', [
      { ...stay, ofProject: true }, { ...other, note: walked ? 'Le même projet, vu du ciel' : 'Le même projet, expliqué' }, { ...NEXT.droneToday, title: 'Survoler l’abbaye d’aujourd’hui', note: 'Les vestiges, sans le projet' }, again(() => chooseLap(drone.lap))], { more: walked });
    return;
  }
  if (drone.lap === 'today') {
    showEnding('Fin du vol', 'C’était l’abbaye d’aujourd’hui. Voulez-vous la survoler telle qu’elle a pu être ?', [
      { ...NEXT.droneRebuilt, title: 'Survoler l’abbaye reconstruite', note: 'L’église, les galeries et le réfectoire disparus' }, { ...NEXT.guided, note: 'Pour en savoir plus' }, again(() => chooseLap('today')), stay]);
  } else {
    showEnding('Fin du vol', 'C’était l’abbaye reconstruite, une interprétation. Voulez-vous voir ce qu’il en reste ?', [
      { ...NEXT.droneToday, title: 'Survoler l’abbaye d’aujourd’hui', note: 'Le même genre de vol, dans les vestiges' }, { ...NEXT.monk, note: 'À pied, parmi les habitants' }, again(() => chooseLap('rebuilt')), stay]);
  }
}

function endWalk() {
  showEnding('Quitter la peau du moine', 'Voulez-vous voir ce que l’abbaye est devenue ?', [
    NEXT.guided, { ...NEXT.droneToday, note: 'Dans l’abbaye d’aujourd’hui' }, { title: 'Rester ici', note: 'Exploration libre, abbaye reconstruite', go: leaveMonk }, { title: 'Reprendre la marche', note: 'Toujours en moine', go: () => {} }]);
}

document.getElementById('ending-close').addEventListener('click', () => {
  closeEnding();
  canvas.focus();
});
addEventListener('keydown', (event) => {
  if (event.key !== 'Escape' || ending.hidden) return;
  event.stopImmediatePropagation();
  closeEnding();
  canvas.focus();
}, { capture: true });

function setupVisits() {
  const choose = (id, go) => document.getElementById(id).addEventListener('click', () => {
    showMenu(false);
    canvas.focus();
    go();
  });
  choose('tour', () => {
    leaveDrone();
    leaveMonk();
    voice.unlock();
    if (!tour || tour.free || tour.held) toggleTour();
  });
  choose('free-open', goFree);
  choose('visit-whole', () => {
    closeEnding();
    leaveDrone();
    leaveMonk();
    showWhole(WHOLE);
  });
  choose('drone', () => startDrone('today'));
  choose('drone-rebuilt', () => startDrone('rebuilt'));
  choose('monk-open', startMonk);
  choose('projet-visite', () => startDrone('projet-visite'));
  choose('drone-projet', () => startDrone('projet'));
  choose('visit-projet', () => {
    closeEnding();
    leaveDrone();
    leaveMonk();
    showWhole(PROJECT);
  });
}

// The browser's own bars can cover the bottom of the page: only the visual viewport is visible.
function fitFoot() {
  const view = visualViewport;
  document.body.style.setProperty('--hidden-below', `${view ? Math.max(0, innerHeight - view.offsetTop - view.height) : 0}px`);
}
visualViewport?.addEventListener('resize', fitFoot);
visualViewport?.addEventListener('scroll', fitFoot);
addEventListener('resize', fitFoot);
fitFoot();

let tourNotedAt = 0;
function noteTour(now) {
  const stop = tour?.phase === 'walking' && tour.stops[tour.index];
  if (!stop || now - tourNotedAt < TOUR_NOTE_EVERY) return;
  tourNotedAt = now;
  try {
    sessionStorage.setItem(TOUR_NOTE, JSON.stringify({ place: stop.id, seconds: tour.time - stop.from, when: Date.now() }));
  } catch { /* private mode */ }
}

// A shared address opens at the place it names: straight there when it was copied while exploring freely, through the
// welcome screen otherwise, for the voice of the guided visit needs a click.
const linkedRebuilt = REBUILT.find(({ id }) => id === options.get('reconstitution'));
const linkedPlace = linkedRebuilt?.place ?? tourPlan.places.find(({ id }) => id === options.get('lieu'))?.id;
const linkedState = stateOf(linkedRebuilt);
const linkedInWhole = linkedState !== 'today' ? MAP_PLACES[linkedState].find((place) => linkOf(place) === options.get('lieu')) : null;
const straightThere = !options.has('nettoyage') && Boolean(linkedRebuilt ? colorAvailable : linkedPlace && options.get('visite') === 'libre');
const startAt = cutShort ?? (linkedPlace && { place: linkedPlace, seconds: 0 });

// Makes the tour start there. Nowhere is where the camera was: it comes through the usual fade.
function startElsewhere() {
  const stops = tourStops();
  const index = stops.findIndex(({ id }) => id === startAt?.place);
  if (index < 0) return;
  tourLeftAt = { index, time: stops[index].from + startAt.seconds, position: new THREE.Vector3(Infinity, 0, 0), yaw: 0, pitch: 0, pace: TOUR_SPEED };
}

// The tour from its first place, whatever the menus say.
function fromTheTop() {
  const [first] = tourStops();
  tourLeftAt = first ? { index: 0, time: first.from, position: new THREE.Vector3(Infinity, 0, 0), yaw: 0, pitch: 0, pace: TOUR_SPEED } : null;
}

function forgetTour() {
  tourLeftAt = null;
  showTourButton();
}

function startTour() {
  closeEnding();
  const stops = tourStops();
  if (!stops.length) return;
  flight = null;
  keys.clear();
  velocity.set(0, 0, 0);
  document.getElementById('help').hidden = true;
  if (tourLeftAt) {
    const { index, time, position, yaw, pitch, pace } = tourLeftAt;
    const unmoved = camera.position.distanceTo(position) < 0.01 && Math.abs(look.yaw - yaw) < 0.001 && Math.abs(look.pitch - pitch) < 0.001;
    // Having walked away, come back through the usual fade; otherwise simply carry on.
    tour = unmoved
      ? { stops, index, phase: 'walking', clock: 0, time }
      : { stops, index, target: index, resumeAt: time, phase: 'next', clock: 0, time };
    setSpeed(pace);
    tourLeftAt = null;
  } else {
    const choice = rebuilt ? `${PLACE_PREFIX}${rebuilt.place}` : document.getElementById('zone').value;
    const startPlace = choice.startsWith(PLACE_PREFIX) ? choice.slice(PLACE_PREFIX.length) : choice && placeAt(camera.position);
    const here = stops.findIndex((stop) => stop.id === startPlace);
    tour = { stops, index: -1, target: here >= 0 ? here : undefined, phase: 'next', clock: 0, time: 0 };
    setSpeed(TOUR_SPEED);
  }
  chooseRebuilt(null);
  fovGoal = tourFov();
  showTourButton();
  drawRoute();
  document.getElementById('stations-row').hidden = true;
  tourProgress.hidden = false;
  showTourHint();
  showTourProgress();
  showPlaceInAddress(currentPlace);
}

// Once, for a few seconds, unless the visitor closes it first.
function showTourHint() {
  if (tourHintSeen) return;
  tourHint.hidden = false;
  clearTimeout(tourHintTimer);
  tourHintTimer = setTimeout(closeTourHint, TOUR_HINT_TIME);
}

function closeTourHint() {
  tourHintSeen = true;
  tourHint.hidden = true;
}

function stopTour() {
  if (!tour) return;
  wipeTourNote();
  closeTourHint();
  const index = tour.target ?? tour.index;
  if (index >= 0) {
    tourLeftAt = {
      index,
      time: tour.target === undefined ? tour.time : tour.resumeAt ?? tour.stops[index].from,
      position: camera.position.clone(),
      yaw: look.yaw,
      pitch: look.pitch,
      pace: speed,
    };
  }
  leaveSituate(false);
  tour = null;
  showCaptions();
  fadeLayer.classList.remove('dark');
  freezeLayer.classList.remove('held');
  closeDetail();
  setSpeed(FREE_SPEED);
  fovGoal = NORMAL_FOV;
  showTourButton();
  tourProgress.hidden = true;
  showZone(abbeyZones.find((z) => z.id === document.getElementById('zone').value), true);
}

// The visitor takes the camera: the voice goes on telling the place, and the tour keeps count of where the guide is.
function takeOver() {
  if (!tour || tour.free || tour.phase === 'next' || tour.phase === 'darkening') return;
  if (tour.phase === 'loading') {
    fadeLayer.classList.remove('dark');
    freezeLayer.classList.remove('held');
    tour.phase = 'walking';
  }
  closeTourHint();
  leaveSituate();
  tour.free = true;
  tour.ended = false;
  tour.glide = null;
  tour.view = undefined;
  tour.pace = speed;
  velocity.set(0, 0, 0);
  setSpeed(WALKING_SPEED);
  showTourButton();
  showTourProgress();
}

// The guide takes the camera back. Returns whether it had been let go.
function giveBack() {
  if (!tour?.free) return false;
  tour.free = false;
  tour.held = false;
  keys.clear();
  velocity.set(0, 0, 0);
  setSpeed(tour.pace);
  fovGoal = tourFov();
  showTourButton();
  return true;
}

// Back to where the guide is by now: a few steps away the camera glides there, otherwise it goes through the fade.
const GLIDE_REACH = 3;
// Nothing stands in the way up in the sky.
const GLIDE_REACH_FLYING = 80;
const GLIDE_TIME = 1.6;
function resumeTour() {
  const { ended } = tour;
  giveBack();
  if (ended) {
    jumpTour(1);
    return;
  }
  const from = { position: camera.position.clone(), yaw: look.yaw, pitch: look.pitch, clock: 0 };
  placeOnTour();
  const near = !headsetOn() && from.position.distanceTo(camera.position) < (Math.min(from.position.z, camera.position.z) > OVERVIEW_HEIGHT ? GLIDE_REACH_FLYING : GLIDE_REACH);
  if (near) {
    tour.glide = from;
    setCurrentPlace(tour.stops[tour.index].id);
  } else {
    // The last picture held during the change must be the one the visitor was looking at.
    camera.position.copy(from.position);
    look.yaw = from.yaw;
    look.pitch = from.pitch;
    tour.target = tour.index;
    tour.resumeAt = tour.time;
    tour.phase = 'next';
  }
  applyLook();
  if (near) placeOnTour();
  showTourProgress();
}

function toggleTour() {
  if (!cloud) return;
  if (tour?.free) resumeTour();
  else if (tour) tour.held = !tour.held;
  else startTour();
  showTourButton();
  if (tour) showTourProgress();
}

// Pauses the story, whoever holds the camera.
function pauseTour() {
  if (!tour) return;
  tour.held = !tour.held;
  showTourButton();
  showTourProgress();
}

// Leave for another place of the tour, through the same fade. Several presses add up.
function jumpTour(delta) {
  if (!tour) return;
  closeEnding();
  if (tour.over) tour.held = false;
  giveBack();
  const count = tour.stops.length;
  const from = tour.target ?? Math.max(tour.index, 0);
  tour.target = (from + delta + count) % count;
  tour.resumeAt = undefined;
  closeDetail();
  if (tour.phase !== 'darkening') tour.phase = 'next';
  showTourProgress();
}

function formatDuration(seconds) {
  const whole = Math.ceil(seconds);
  if (whole < 60) return `${whole} s`;
  const rest = whole % 60;
  return `${Math.floor(whole / 60)} min${rest ? ` ${String(rest).padStart(2, '0')}` : ''}`;
}

// These run during the walk: touching the page only when something changed keeps it from costing frames.
function setText(element, text) {
  if (element.textContent !== text) element.textContent = text;
}

function towards(button, nameBox, stop) {
  const title = placeTexts.places[stop.id].title;
  const label = `Vers ${title[0].toLowerCase()}${title.slice(1)}`.replace('Vers retour au', 'Vers le');
  setText(nameBox, label);
  if (button.title !== label) {
    button.title = label;
    button.setAttribute('aria-label', label);
  }
}

// The bar covers the place being told, not the whole visit: a small gesture is enough to hear a sentence again.
const shownStop = () => Math.max(tour.target ?? tour.index, 0);
const stopLength = (index) => tour.stops[index].to - tour.stops[index].from;

// Seconds into the place, at the pace it was planned for.
function tourClock() {
  const index = shownStop();
  const time = tour.target !== undefined ? tour.resumeAt ?? tour.stops[index].from : tour.time;
  return THREE.MathUtils.clamp(time - tour.stops[index].from, 0, stopLength(index));
}

const formatClock = (seconds) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;

function showTourPosition(seconds, index) {
  const share = seconds / stopLength(index);
  tourFill.style.transform = `scaleX(${share})`;
  tourThumb.style.left = `${share * 100}%`;
  tourTrack.setAttribute('aria-valuenow', String(Math.round(share * 100)));
  tourTrack.setAttribute('aria-valuetext', formatClock(seconds));
}

function showTourProgress() {
  const stop = tour.stops[tour.index];
  const count = tour.stops.length;
  const shown = tour.target ?? Math.max(tour.index, 0);
  towards(tourPrevious, tourPreviousName, tour.stops[(shown - 1 + count) % count]);
  towards(tourNext, tourNextName, tour.stops[(shown + 1) % count]);
  const clock = `${formatClock(tourClock())} / ${formatClock(stopLength(shown))}`;
  if (!seeking) showTourPosition(tourClock(), shown);
  if (tour.target !== undefined || !stop) {
    setText(tourPlace, tour.target !== undefined
      ? `Lieu ${tour.target + 1} sur ${count} : ${placeTexts.places[tour.stops[tour.target].id].title}`
      : 'Préparation de la visite…');
    setText(tourLeft, tour.target !== undefined ? clock : '');
    return;
  }
  setText(tourPlace, `Lieu ${tour.index + 1} sur ${count} : ${placeTexts.places[stop.id].title}`);
  setText(tourLeft, tour.free ? `${tour.ended ? 'lieu terminé' : tour.held ? 'en pause' : 'vous avez la main'} · ${clock}` : tour.held || tour.reading ? `en pause · ${clock}`
    : tour.phase === 'walking' ? clock : 'chargement…');
}

// Go to any moment of the place, as in a video.
const SEEK_KEEP_PLACE = 6;
const SEEK_KEY_STEP = 10;
// The very end would already be the next place.
const SEEK_END = 0.5;
// The place whose bar is being dragged, and how far: the tour may reach the next one in the meantime.
let seeking = null;
function seekTour(index, seconds) {
  const stop = tour.stops[index];
  const time = stop.from + THREE.MathUtils.clamp(seconds, 0, stopLength(index) - SEEK_END);
  closeDetail();
  const wasFree = giveBack();
  const near = Math.abs(time - tour.time) < SEEK_KEEP_PLACE;
  if (!wasFree && tour.phase === 'walking' && tour.target === undefined && tour.index === index && (near || colorShown)) {
    // In colour, nothing is left to load: a dissolve is enough.
    if (!near) {
      holdLastPicture();
      colorDissolveAt = performance.now();
    }
    tour.time = time;
    tour.warmed = false;
    leaveSituate(false);
    placeOnTour();
    cueVoice();
    dirty = true;
  } else {
    tour.target = index;
    tour.resumeAt = time;
    if (tour.phase !== 'darkening') tour.phase = 'next';
  }
  showTourProgress();
}

document.getElementById('tour-hint-close').addEventListener('click', closeTourHint);

function setupSeek() {
  const tip = document.getElementById('tour-tip');
  const secondsAt = (event, index) => {
    const box = tourTrack.getBoundingClientRect();
    return THREE.MathUtils.clamp((event.clientX - box.left) / box.width, 0, 1) * stopLength(index);
  };
  const showTip = (seconds, index) => {
    const box = tourTrack.getBoundingClientRect();
    tip.textContent = formatClock(seconds);
    tip.hidden = false;
    tip.style.left = `${(seconds / stopLength(index)) * box.width}px`;
  };
  const drag = (event, index) => {
    seeking = { index, seconds: secondsAt(event, index) };
    showTourPosition(seeking.seconds, index);
    showTip(seeking.seconds, index);
  };
  tourTrack.addEventListener('pointerdown', (event) => {
    if (!tour) return;
    tourTrack.setPointerCapture(event.pointerId);
    drag(event, shownStop());
  });
  tourTrack.addEventListener('pointermove', (event) => {
    if (!tour) return;
    if (seeking) drag(event, seeking.index);
    else showTip(secondsAt(event, shownStop()), shownStop());
  });
  tourTrack.addEventListener('pointerup', () => {
    if (!tour || !seeking) return;
    const { index, seconds } = seeking;
    seeking = null;
    tip.hidden = true;
    seekTour(index, seconds);
  });
  tourTrack.addEventListener('pointercancel', () => {
    seeking = null;
    tip.hidden = true;
  });
  tourTrack.addEventListener('pointerleave', () => { if (!seeking) tip.hidden = true; });
  tourTrack.addEventListener('keydown', (event) => {
    if (!tour || (event.code !== 'ArrowLeft' && event.code !== 'ArrowRight')) return;
    event.preventDefault();
    seekTour(shownStop(), tourClock() + (event.code === 'ArrowLeft' ? -SEEK_KEY_STEP : SEEK_KEY_STEP));
  });
}

const catmullRom = (a, b, c, d, t) => 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t);

// While the voice tells of something else, other views of the abbey are cut into the walk (see VIEWS in aim_tour.py).
// Not in a headset: nobody should be thrown up in the air with their eyes covered.
function viewAt(stop, time) {
  const cut = headsetOn() ? undefined : stop.views?.findLast(({ from }) => time >= stop.from + from);
  return cut?.keys || cut?.church ? cut : null;
}

function placeOnTour() {
  const stop = tour.stops[tour.index];
  const view = viewAt(stop, tour.time);
  if (view !== tour.view) {
    if (tour.view !== undefined && tour.phase === 'walking') {
      holdLastPicture();
      colorDissolveAt = performance.now();
      cloud.occlusion = null;
      tour.glide = null;
    }
    tour.view = view;
    freezeLayer.classList.toggle('slow', Boolean(view?.slow));
  }
  // The church can also rise around the walk itself.
  const keyList = view?.keys ?? stop.keys;
  const last = keyList.length - 1;
  const time = Math.min(view?.keys ? tour.time - stop.from - view.from : tour.time, last);
  const i = Math.floor(time);
  const key = (n) => keyList[THREE.MathUtils.clamp(n, 0, last)];
  const value = (field) => catmullRom(key(i - 1)[field], key(i)[field], key(i + 1)[field], key(i + 2)[field], time - i);
  camera.position.set(value(0), value(1), value(2));
  look.yaw = value(3);
  look.pitch = value(4);
  if (tour.glide) glideBack(tour.glide);
  applyLook();
}

// Blends from where the visitor had gone to where the guide is, by the shorter turn.
function glideBack({ position, yaw, pitch, clock }) {
  const share = Math.min(clock / GLIDE_TIME, 1);
  const k = share * share * (3 - 2 * share);
  const turn = Math.atan2(Math.sin(look.yaw - yaw), Math.cos(look.yaw - yaw));
  camera.position.lerpVectors(position, camera.position, k);
  look.pitch = pitch + (look.pitch - pitch) * k;
  look.yaw -= turn * (1 - k);
  if (share === 1) tour.glide = null;
}

// Preloaded tour: every node the tour will ask for is computed from its key positions without loading
// anything, then kept on disk by the browser, so that the walk no longer waits for the network.
const PRELOAD_STORE = 'grainetiere-points-1';
// Walls hide part of each view, which leaves room for finer detail nearby than this count foresees.
const PRELOAD_MARGIN = 1.5;
const PRELOAD_KEY_STEP = 2;
const PRELOAD_PARALLEL = 12;
const PRELOAD_RETRIES = 4;
const PRELOAD_CHECKS = 64;
const gigabytes = (bytes) => `${(bytes / 1e9).toFixed(bytes < 1e10 ? 2 : 1).replace('.', ',')} Go`;

async function tourNodes() {
  const view = camera.clone();
  view.fov = tourFov();
  view.updateProjectionMatrix();
  const nodes = new Set();
  const dir = new THREE.Vector3();
  for (const stop of tourStops()) {
    const poses = [stop.keys.slice(stop.from, stop.to + 1), ...(stop.views ?? []).map((cut) => cut.keys ?? [])]
      .flatMap((list) => list.filter((_, i) => i % PRELOAD_KEY_STEP === 0));
    for (const [x, y, z, yaw, pitch] of poses) {
      view.position.set(x, y, z);
      dir.set(Math.cos(pitch) * Math.cos(yaw), Math.cos(pitch) * Math.sin(yaw), Math.sin(pitch));
      view.lookAt(dir.add(view.position));
      view.updateMatrixWorld();
      cloud.collectNodes(view, target.height, cloud.pointBudget * PRELOAD_MARGIN, nodes);
    }
    await new Promise((resolve) => setTimeout(resolve));
  }
  return [...nodes];
}

let onEnter = () => {};
async function setupPreload() {
  const box = document.getElementById('prepare');
  const text = document.getElementById('prepare-text');
  const track = document.getElementById('prepare-track');
  const fill = document.getElementById('prepare-fill');
  const startButton = document.getElementById('prepare-start');
  const clearButton = document.getElementById('prepare-clear');
  box.hidden = false;
  if (!('caches' in window)) {
    text.textContent = 'Ce navigateur ne permet pas de garder la visite sur cet appareil.';
    return;
  }
  const detail = `${Math.round(cloud.pointBudget / 1e6)} millions de points`;
  text.textContent = 'Calcul des données nécessaires à la visite…';
  const nodes = await tourNodes();
  let stopped = false;

  // The browser's store can refuse to open or to list (private window, damaged or full store): the visit
  // itself does not need it and goes on over the network.
  const showStoreFailure = (error) => {
    console.error(error);
    cloud.store = null;
    track.hidden = true;
    startButton.hidden = true;
    clearButton.hidden = false;
    text.textContent = `Ce navigateur n'arrive pas à utiliser son espace de stockage (${error.name}). La visite reste possible, chargée au fil de l'eau. Effacer la visite gardée peut résoudre le problème ; sinon, essayez hors navigation privée ou dans un autre navigateur.`;
  };
  onEnter = () => { stopped = true; };

  const showReady = (failed) => {
    track.hidden = true;
    startButton.hidden = !failed;
    clearButton.hidden = false;
    text.textContent = failed
      ? `${failed} éléments n'ont pas pu être téléchargés : la visite les chargera au passage, ou réessayez.`
      : `La visite est prête, au détail de ${detail}.`;
    onEnter = () => {};
  };

  // One node at a time: Chromium refuses to list a whole store of this size ("Operation too large").
  const missingNodes = async () => {
    const store = await caches.open(PRELOAD_STORE);
    const kept = new Uint8Array(nodes.length);
    let next = 0;
    const checker = async () => {
      while (next < nodes.length) {
        const index = next++;
        if (await store.match(cloud.storeKey(nodes[index]))) kept[index] = 1;
      }
    };
    await Promise.all(Array.from({ length: PRELOAD_CHECKS }, checker));
    return { store, missing: nodes.filter((_node, index) => !kept[index]) };
  };

  const offer = async () => {
    const { store, missing } = await missingNodes();
    cloud.store = store;
    if (!missing.length) {
      showReady(0);
      return;
    }
    const bytes = missing.reduce((sum, node) => sum + node.length, 0);
    const room = await navigator.storage?.estimate?.().catch(() => null);
    const free = room?.quota ? room.quota - room.usage : Infinity;
    const enough = free >= bytes;
    clearButton.hidden = missing.length === nodes.length;
    text.textContent = `${chosenPlaces ? 'Visite des lieux choisis' : 'Visite complète'} au détail de ${detail}. `
      + `Espace disque nécessaire : ${gigabytes(bytes)}, gardés dans ce navigateur jusqu'à ce que vous les effaciez.`
      + (Number.isFinite(free) ? ` Espace disponible pour le navigateur : ${gigabytes(free)}.` : '')
      + (enough ? '' : ' Ce n\'est pas suffisant : libérez de la place ou choisissez un détail plus faible.');
    startButton.textContent = `⬇ Télécharger ${gigabytes(bytes)} puis visiter`;
    startButton.disabled = !enough;
    startButton.hidden = false;
  };

  const download = async () => {
    const { store, missing } = await missingNodes();
    await navigator.storage?.persist?.().catch(() => {});
    const total = missing.reduce((sum, node) => sum + node.length, 0);
    const began = performance.now();
    let done = 0, failed = 0, next = 0, full = false;
    startButton.hidden = true;
    clearButton.hidden = true;
    track.hidden = false;
    const show = () => {
      const share = total ? done / total : 1;
      fill.style.transform = `scaleX(${share})`;
      const rest = share > 0.005 ? ((performance.now() - began) / 1000) * (1 - share) / share : null;
      text.textContent = `Téléchargement : ${gigabytes(done)} sur ${gigabytes(total)}${rest === null ? '' : `, encore ${formatDuration(rest)}`}. Gardez cet onglet ouvert.`;
    };
    show();
    const worker = async () => {
      while (next < missing.length && !stopped && !full) {
        const node = missing[next++];
        for (let attempt = 1; ; attempt++) {
          try {
            const data = await cloud.fetchNode(node);
            await store.put(cloud.storeKey(node), new Response(data));
            done += node.length;
            break;
          } catch (error) {
            if (error.name === 'QuotaExceededError') full = true;
            if (full || attempt === PRELOAD_RETRIES) {
              failed += 1;
              break;
            }
          }
        }
        show();
      }
    };
    await Promise.all(Array.from({ length: PRELOAD_PARALLEL }, worker));
    if (stopped) return;
    if (full) {
      track.hidden = true;
      clearButton.hidden = false;
      text.textContent = "L'espace accordé par le navigateur est plein : choisissez un détail plus faible (paramètre detail de l'adresse).";
      return;
    }
    showReady(failed);
  };

  startButton.addEventListener('click', () => download().catch(showStoreFailure));
  clearButton.addEventListener('click', async () => {
    cloud.store = null;
    onEnter = () => { stopped = true; };
    clearButton.hidden = true;
    try {
      await caches.delete(PRELOAD_STORE);
      await offer();
    } catch (error) {
      showStoreFailure(error);
    }
  });
  await offer().catch(showStoreFailure);
}

// Hand the next place's first view to the loader ahead of time, so that the cut finds it ready.
function warmNextPlace() {
  const next = tour.stops[tour.target ?? (tour.index + 1) % tour.stops.length];
  if (colorScene?.ready && colorWanted && (COLOR_PLACES.has(next.id) || colorScene.hasOpenRoom(next.id) || colorScene.rooms.has(next.id))) return;
  warmView(next.keys[next.from]);
}

// The same for the next view cut into this place.
function warmNextView(stop) {
  const next = stop.views?.find(({ from }) => stop.from + from > tour.time);
  if (!next || next === tour.viewWarmed || headsetOn() || colorHere() || stop.from + next.from - tour.time > WARM_LEAD / 2) return;
  tour.viewWarmed = next;
  warmView(next.keys?.[0] ?? stop.keys[Math.round(stop.from + next.from)]);
}

function warmView([x, y, z, yaw, pitch]) {
  const view = camera.clone();
  view.position.set(x, y, z);
  view.lookAt(x + Math.cos(pitch) * Math.cos(yaw), y + Math.cos(pitch) * Math.sin(yaw), z + Math.sin(pitch));
  view.updateMatrixWorld();
  const nodes = new Set();
  cloud.collectNodes(view, target.height, cloud.pointBudget, nodes);
  cloud.warm(nodes);
}

function arriveAtNextPlace() {
  tour.index = tour.target ?? (tour.index + 1) % tour.stops.length;
  tour.target = undefined;
  const stop = tour.stops[tour.index];
  tour.time = tour.resumeAt ?? stop.from;
  tour.resumeAt = undefined;
  tour.warmed = false;
  tour.ended = false;
  tour.over = false;
  tour.glide = null;
  tour.view = undefined;
  // What hid things from the last view says nothing about this one.
  cloud.occlusion = null;
  cloud.warm([]);
  setCurrentPlace(stop.id);
  drawRoute();
  placeOnTour();
  if (!situate(stop)) cueVoice();
  tour.phase = 'loading';
  tour.clock = 0;
}

// Before each place begins, the plan, large, with the dot on it: the voice only starts once one knows where one is. Not for the
// first, seen from the sky, nor when coming back to the middle of a place. A click goes on at once.
const SITUATE_TIME = 3.6;
const situateLayer = document.getElementById('situate');
function situate(stop) {
  if (headsetOn() || tour.index === 0 || tour.time > stop.from + 1) return false;
  const [x, y, z] = groundKeys(stop)[stop.from];
  const yaw = groundKeys(stop)[stop.from][3];
  const at = (turn, reach) => onMap(x + Math.cos(yaw + turn) * reach, y + Math.sin(yaw + turn) * reach, z).map((n) => n.toFixed(1)).join(',');
  document.getElementById('situate-map').src = mapTodayUrl;
  document.getElementById('situate-place').setAttribute('d', drawPlaces(MAP_PLACES.today).find(({ place }) => place.id === stop.id)?.path ?? '');
  document.getElementById('situate-look').setAttribute('points', `${at(0, 0)} ${at(-MAP_LOOK_SPREAD, MAP_LOOK_REACH)} ${at(MAP_LOOK_SPREAD, MAP_LOOK_REACH)}`);
  const [px, py] = at(0, 0).split(',');
  for (const dot of situateLayer.querySelectorAll('circle')) {
    dot.setAttribute('cx', px);
    dot.setAttribute('cy', py);
  }
  setText(document.getElementById('situate-count'), `Lieu ${tour.index + 1} sur ${tour.stops.length}`);
  setText(document.getElementById('situate-name'), placeTexts.places[stop.id].title);
  situateLayer.classList.add('shown');
  tour.situate = SITUATE_TIME;
  return true;
}
function leaveSituate(speak = true) {
  situateLayer.classList.remove('shown');
  if (!tour?.situate) return;
  tour.situate = 0;
  if (speak) cueVoice();
}
situateLayer.addEventListener('click', () => leaveSituate());

function cueVoice() {
  const stop = tour.stops[tour.index];
  tour.waited = 0;
  voice.cue(stop.id, tour.time - stop.from);
}

// Once the visitor has the camera, the speed is theirs: the story keeps the pace it had.
const tourPace = () => (tour?.free ? tour.pace : speed);

function followVoice() {
  // The visit of the project leads the voice itself (followGuide): two masters would stop and start it at every picture, which crackles.
  if (LAPS_HERE[drone?.lap]?.walk) return;
  voice.follow(tour?.phase === 'walking' && !tour.situate && tour.target === undefined && !tour.held && !tour.reading, tourPace() / TOUR_SPEED);
}

function holdLastPicture() {
  draw();
  freezeLayer.width = canvas.width;
  freezeLayer.height = canvas.height;
  freezeLayer.getContext('2d').drawImage(canvas, 0, 0);
  freezeLayer.classList.add('held');
}

// A device that struggles draws late while the sound goes on. The walk then hurries, so that the camera shows what
// is being said. Slower or faster than the voice can follow, the two part by design.
const CATCH_UP = 2;
function catchUpWithVoice(dt, pace) {
  const stop = tour.stops[tour.index];
  const rate = pace / TOUR_SPEED;
  if (!voice.speaking || voice.place !== stop.id || rate < 0.99 || rate > MAX_RATE) return;
  const late = stop.from + voice.audio.currentTime - tour.time;
  if (late > 0.25) tour.time = Math.min(tour.time + Math.min(late * dt, CATCH_UP * dt), stop.to);
}

const TOUR_SHOW_EVERY = 250;
let tourShownAt = 0;
function stepTour(dt) {
  tour.clock += dt;
  if (tour.situate && !tour.held) {
    tour.situate = Math.max(tour.situate - dt, 0.001);
    if (tour.situate <= 0.001 && tour.phase === 'walking') leaveSituate();
  }
  if (tour.phase === 'next') {
    leaveSituate(false);
    if (cloud.store && !headsetOn()) {
      holdLastPicture();
      arriveAtNextPlace();
    } else {
      fadeLayer.classList.add('dark');
      tour.phase = 'darkening';
      tour.clock = 0;
    }
  } else if (tour.phase === 'darkening' && tour.clock > TOUR_FADE) {
    arriveAtNextPlace();
  } else if (tour.phase === 'loading') {
    // In colour, nothing is left to load on the way, save a room on a phone.
    const settled = (colorHere() && colorScene.isSettledAt(currentPlace)) || (!colorHere() && !cloud.loading && !cloud.pending);
    if (cloud.store ? settled || tour.clock > DISSOLVE_MAX_WAIT : (settled && tour.clock > 0.5) || tour.clock > TOUR_MAX_WAIT) {
      fadeLayer.classList.remove('dark');
      freezeLayer.classList.remove('held');
      tour.phase = 'walking';
    }
  } else if (tour.phase === 'walking' && !tour.held && !tour.reading && !tour.situate) {
    const pace = tourPace();
    tour.time += dt * pace / TOUR_SPEED;
    catchUpWithVoice(dt, pace);
    if (tour.glide) tour.glide.clock += dt;
    if (!tour.free) placeOnTour();
    const stop = tour.stops[tour.index];
    if (!tour.free) warmNextView(stop);
    const next = tour.stops[tour.index + 1];
    const onFoot = next && next.chain === stop.chain && next.from === stop.to;
    if (!onFoot && !tour.warmed && !tour.free && stop.to - tour.time < WARM_LEAD) {
      tour.warmed = true;
      warmNextPlace();
    }
    if (tour.time >= stop.to && voice.speaking && tour.waited < VOICE_MAX_WAIT && pace <= TOUR_SPEED * MAX_RATE) {
      tour.waited = (tour.waited ?? 0) + dt;
      tour.time = stop.to;
    } else if (tour.time >= stop.to && tour.free) {
      // The visitor is not in the next place: its story waits until they come back to the tour.
      tour.time = stop.to;
      if (!tour.ended) {
        tour.ended = true;
        showTourButton();
        if (!next) endTour();
      }
    } else if (tour.time >= stop.to) {
      if (onFoot) {
        tour.index += 1;
        setCurrentPlace(next.id);
        if (!situate(next)) cueVoice();
      } else if (!next && !tour.over && !headsetOn()) {
        // The last place: it stays there. Taken up again, the tour starts over.
        tour.over = true;
        tour.held = true;
        tour.time = stop.to;
        showTourButton();
        endTour();
      } else {
        tour.phase = 'next';
      }
    }
  }
  const now = performance.now();
  if (now - tourShownAt > TOUR_SHOW_EVERY) {
    tourShownAt = now;
    showTourProgress();
  }
}

// Where we are, for the title, the texts and the map: the place of the nearest point of the tour, or of the
// nearest scanner position in rooms the tour leaves out. Heights count double: floors are close together.
const PLACE_CHECK_EVERY = 500;
const OVERVIEW_HEIGHT = 14;
const PLACE_REACH = 30;
const OFF_TOUR_ZONES = { chambres: 'chambres', chambres_n1: 'chambres', chambres_n1_esc: 'chambres', chambres_n1_sdb: 'chambres', buanderie: 'buanderie', buanderie_jc: 'buanderie', buanderie_n1: 'buanderie' };
let placeMarks = [];
let currentPlace = null;
let placeSeen = null;
let placeCheckAt = 0;
function buildPlaceMarks(abbey) {
  placeMarks = tourPlan.places.flatMap((place) => {
    const keys = groundKeys(place).slice(place.from, place.to + 1);
    return keys.filter((_, i) => i % 3 === 0).map(([x, y, z]) => ({ x, y, z, id: place.id }));
  });
  for (const zone of abbey.zones) {
    if (!OFF_TOUR_ZONES[zone.id]) continue;
    for (const { position: [x, y, z] } of zone.stations) placeMarks.push({ x, y, z, id: OFF_TOUR_ZONES[zone.id] });
  }
}

function placeAt({ x, y, z }) {
  if (z > OVERVIEW_HEIGHT) return null;
  let nearest = null;
  let best = PLACE_REACH * PLACE_REACH;
  for (const mark of placeMarks) {
    const d = (mark.x - x) ** 2 + (mark.y - y) ** 2 + 4 * (mark.z - z) ** 2;
    if (d < best) {
      best = d;
      nearest = mark.id;
    }
  }
  return nearest;
}

function watchPlace(now) {
  if (drone || monk || (tour && !tour.free) || flight || now - placeCheckAt < PLACE_CHECK_EVERY || !document.getElementById('welcome').hidden) return;
  placeCheckAt = now;
  if (inRebuilt()) {
    if (stateOf(rebuilt) !== 'today') followInWhole();
    return;
  }
  const here = placeAt(camera.position);
  // Twice in a row, so that walking along a wall does not make the title flicker.
  if (here !== currentPlace && here === placeSeen) setCurrentPlace(here);
  placeSeen = here;
}

// The same in the whole abbey rebuilt, for the address only. A place may open from next door, to be seen better: it
// keeps its name until one walks away from there.
const STAYING = 3;
let placeInWhole = null;
let arrivedAt = null;
function standIn(place) {
  placeInWhole = place;
  arrivedAt = null;
  showPlaceInAddress(currentPlace);
}

function followInWhole() {
  arrivedAt ??= camera.position.clone();
  if (camera.position.distanceTo(arrivedAt) < STAYING) return;
  const here = placeIn(stateOf(rebuilt), camera.position) ?? (camera.position.z > OVERVIEW_HEIGHT ? null : placeInWhole);
  if (here === placeInWhole) return;
  placeInWhole = here;
  showStory();
  showPlaceInAddress(currentPlace);
}

// In the middle of the screen at first, then aside in the top corner, and gone.
const placeTitle = document.getElementById('place-title');
const PLACE_TITLE_CENTERED = 5000;
const PLACE_TITLE_ASIDE = 5000;
let placeTitleTimers = [];
function showPlaceTitle(text) {
  document.getElementById('place-name').textContent = text.title;
  document.getElementById('place-role').textContent = text.role;
  placeTitleTimers.forEach(clearTimeout);
  placeTitle.style.transition = 'none';
  placeTitle.style.transform = 'none';
  placeTitle.classList.add('centered');
  const box = placeTitle.getBoundingClientRect();
  placeTitle.style.transform = `translate(${innerWidth / 2 - box.left - box.width / 2}px, ${innerHeight / 2 - box.top - box.height / 2}px)`;
  placeTitle.getBoundingClientRect();
  placeTitle.style.transition = '';
  placeTitle.classList.add('shown');
  placeTitleTimers = [
    setTimeout(() => {
      placeTitle.classList.remove('centered');
      placeTitle.style.transform = 'none';
    }, PLACE_TITLE_CENTERED),
    setTimeout(() => placeTitle.classList.remove('shown'), PLACE_TITLE_CENTERED + PLACE_TITLE_ASIDE),
  ];
}

// The address always names the place being visited: copied as it is, it opens there (see linkedPlace).
function showPlaceInAddress(id) {
  if (cleanup) return;
  const address = new URL(location.href);
  for (const name of ['drone', 'moine', 'lieu', 'reconstitution', 'visite', 'zone', 'station', 'yaw', 'pitch', 'vue']) address.searchParams.delete(name);
  if (drone) address.searchParams.set(...LAPS_HERE[drone.lap].address);
  if (monk) address.searchParams.set('moine', '1');
  else if (rebuilt) {
    address.searchParams.set('reconstitution', rebuilt.id);
    if (placeInWhole) address.searchParams.set('lieu', linkOf(placeInWhole));
  } else if (id) {
    address.searchParams.set('lieu', id);
    if (!tour && !drone && document.getElementById('welcome').hidden) address.searchParams.set('visite', 'libre');
  }
  // Safari refuses too many changes in a row: the next place will do.
  try { history.replaceState(history.state, '', address); } catch { /* see above */ }
}

// The whole abbey, rebuilt, to walk or fly about in. Seen in colour, one stays where one is, to compare the two; otherwise
// the view starts from the sky.
const wholeButton = document.getElementById('whole');
const todayButton = document.getElementById('whole-off');
const projectButton = document.getElementById('whole-projet');
function showWhole(choice) {
  if (stateOf(rebuilt) === stateOf(choice)) return;
  if (colorShown === 'outside' && !flight) {
    stopTour();
    forgetTour();
    showZone(null, true);
    chooseRebuilt(choice);
  } else {
    visitRebuilt(choice);
  }
}

// The nave alone, or with the transept and the choir: without moving.
const versionButtons = [...document.querySelectorAll('#project-version button')];

function chooseRebuilt(choice) {
  const zone = document.getElementById('zone');
  zone.classList.toggle('rebuilt', Boolean(choice));
  if (choice === rebuilt) return;
  const state = stateOf(choice);
  const otherList = state !== stateOf(rebuilt);
  rebuilt = choice;
  if (otherList) {
    placeInWhole = null;
    listPlaces();
  }
  if (otherList || state === 'projet') showStory();
  if (state !== 'projet') placeInWhole = null;
  arrivedAt = null;
  wholeButton.setAttribute('aria-pressed', String(state === 'rebuilt'));
  projectButton.setAttribute('aria-pressed', String(state === 'projet'));
  todayButton.setAttribute('aria-pressed', String(!choice));
  for (const button of versionButtons) button.setAttribute('aria-pressed', String(button.dataset.version === choice?.part));
  document.body.classList.toggle('whole', state !== 'today');
  document.body.classList.toggle('projet', state === 'projet');
  showMapOf(state);
  dirty = true;
  showPlaceInAddress(currentPlace);
}

// A rebuilt part stays up wherever one goes, until something else is chosen: the rooms and the ruins of today are out of
// the way. This must depend on the choice alone, never on what is standing or shown, which follow from it: the page
// would change its mind at every picture.
const inRebuilt = () => Boolean(rebuilt);

function setCurrentPlace(id) {
  placeSeen = id;
  if (id === currentPlace) return;
  currentPlace = id;
  showPlaceInAddress(id);
  showStory();
  drawRoute();
  if (tour && id) document.getElementById('zone').value = `${PLACE_PREFIX}${id}`;
  if (!id) return;
  // What is told of a rebuilt part takes the title's place.
  if (!rebuilt) showPlaceTitle(placeTexts.places[id]);
}

// Texts of the guided visit: a few lines for each place, and the longer extract on demand. The tour waits
// while it is being read, otherwise the text would change under the reader's eyes.
const story = document.getElementById('story');
const storyToggle = document.getElementById('story-toggle');
const storyTitle = document.getElementById('story-title');
const storyShort = document.getElementById('story-short');
const storyDetail = document.getElementById('story-detail');
const storyMore = document.getElementById('story-more');

function closeDetail() {
  storyDetail.hidden = true;
  if (tour) tour.reading = false;
  showStoryMore();
}

function showStoryMore() {
  const open = !storyDetail.hidden;
  storyMore.textContent = open ? (tour ? 'Réduire et reprendre la visite' : 'Réduire') : 'Lire le texte détaillé';
  storyMore.setAttribute('aria-expanded', String(open));
}

// What is told of the rooms of the rebuilt abbey that are not as today's, by the name each has in the address.
const THEN = {
  salle_saint_benoit: {
    title: 'La salle commune',
    short: 'Une salle chauffée, où l’on se retrouve autour du feu. Aujourd’hui, c’est la salle Saint-Benoît, salle de réunion de la communauté.',
    detail: ['Les murs et les portes suivent la salle actuelle. Le reste est supposé : on ne sait pas à quoi servait cette salle, et aucun document n’en montre l’intérieur.'],
  },
  salle_capitulaire: {
    title: 'La salle capitulaire',
    short: 'Un carré de dix mètres de côté. Les moines s’y réunissent chaque jour, assis sur les bancs de pierre, autour de l’abbé.',
    detail: ['Les murs, les colonnes et les voûtes suivent les vrais. Les bancs, le siège de l’abbé, le pupitre et le carrelage sont supposés, d’après la disposition habituelle de ces salles.'],
  },
  sacristie: {
    title: 'La sacristie',
    short: 'Les vêtements et les vases de la messe s’y rangent, à côté de l’église. Un escalier de pierre monte au dortoir : la nuit, les moines descendent par là pour prier.',
    detail: ['L’emplacement est celui des autres abbayes de ce type. La voûte, la porte de l’église, l’escalier et le mobilier sont supposés.'],
  },
  'salle-de-jour': {
    title: 'La salle de jour des moines',
    short: 'On y travaille et on y lit, sous des voûtes portées par des colonnes. Aujourd’hui, les moines y prennent leurs repas.',
    detail: ['La longueur et la largeur suivent le relevé. Les voûtes, les colonnes, les fenêtres et le mobilier sont supposés.'],
  },
  dortoir: {
    title: 'Le dortoir des moines',
    short: 'Il occupe tout l’étage de l’aile est. Les lits sont séparés par des cloisons basses, sous une grande charpente.',
    detail: ['Un dortoir au-dessus de la salle capitulaire est la règle dans ces abbayes. Ici, rien n’en reste : la charpente, les fenêtres, les cloisons et les lits sont supposés.'],
  },
  bibliotheque: {
    title: 'La bibliothèque',
    short: 'À l’étage, au-dessus de la salle commune : des livres, des pupitres, de grandes fenêtres pour lire.',
    detail: ['Cette pièce est imaginée. Aucun document connu ne dit où l’abbaye gardait ses livres.'],
  },
  galerie_etage: {
    title: 'L’étage de la galerie ouest',
    short: 'Une galerie de bois au-dessus des arcades. Elle dessert les pièces de l’étage et regarde le jardin du cloître.',
    detail: ['La pente du toit et la largeur suivent le relevé. Les poteaux, la balustrade, le plancher et l’escalier sont supposés.'],
  },
  tour_garde: {
    title: 'Le bas de la tour de l’abbé',
    short: 'Une salle ronde, aux murs épais, percée de fentes étroites. Un escalier en colimaçon monte aux étages.',
    detail: ['Le mur rond, les niveaux et la porte du bas suivent le relevé. Les marches de l’escalier et le mobilier sont supposés.'],
  },
  tour_abbe: {
    title: 'Le cabinet de l’abbé',
    short: 'Au premier étage de la tour, l’abbé lit, écrit et reçoit. L’escalier en colimaçon y arrive depuis la cuisine et depuis sa chambre.',
    detail: ['Le mur rond et les niveaux suivent le relevé. L’usage de la pièce, les livres et les meubles sont supposés.'],
  },
  tour_sommet: {
    title: 'La salle haute de la tour',
    short: 'Au deuxième étage, sous la charpente en cône. On y arrive par le haut de l’escalier en colimaçon.',
    detail: ['Les niveaux suivent le relevé. Le couronnement, le toit pointu et le mobilier sont supposés.'],
  },
  cuisine: {
    title: 'La cuisine de l’abbé',
    short: 'Une grande cheminée, un fourneau de pierre sous la fenêtre, et une porte vers l’escalier de la tour.',
    detail: ['Le plan suit les murs encore en place. Le plafond, le fourneau, les fenêtres et le mobilier sont supposés.'],
  },
  'chambre-abbe': {
    title: 'La chambre de l’abbé',
    short: 'À l’étage, au-dessus de la cuisine. Une porte mène à la tour, une autre à la grande salle.',
    detail: ['L’étage de l’aile ouest a disparu. Cette pièce, son lit et ses meubles sont supposés, d’après le plan du dessous.'],
  },
  'grande-salle': {
    title: 'La grande salle de l’abbé',
    short: 'L’abbé y reçoit ses hôtes, devant une haute cheminée, sous une charpente apparente.',
    detail: ['L’étage de l’aile ouest a disparu. Cette salle, sa cheminée et ses meubles sont supposés.'],
  },
  'chambre-hotes': {
    title: 'La chambre des hôtes',
    short: 'Les voyageurs de passage y dorment. Elle ouvre sur la galerie de l’étage.',
    detail: ['L’étage de l’aile ouest a disparu. Cette chambre et ses lits sont supposés.'],
  },
  grenier: {
    title: 'Le grenier',
    short: 'Le grain de l’abbaye, gardé au sec, au-dessus du cellier.',
    detail: ['L’étage de l’aile ouest a disparu. Ce grenier est supposé : on en trouve souvent un à cette place.'],
  },
};

function showStory() {
  const state = stateOf(rebuilt);
  const spot = placeInWhole ? linkOf(placeInWhole) : currentPlace;
  const project = state === 'projet' && (rebuilt === PROJECT_WIDE && (!placeInWhole || spot === 'choeur') ? PROJECT_WIDE_TEXT : placeInWhole && PROJECT_PLACES[spot] || PROJECT_TEXT);
  const then = project || (state === 'rebuilt' ? THEN[spot] : null);
  const text = then ?? placeTexts.places[currentPlace ?? 'abords'];
  document.getElementById('story-credit').textContent = project ? PROJECT_TEXT.credit : then ? 'Texte écrit pour l’abbaye reconstruite.' : placeTexts.credit;
  storyTitle.textContent = project || currentPlace ? text.title : "L'abbaye de la Grainetière";
  storyShort.textContent = text.short;
  storyDetail.replaceChildren(...text.detail.map((paragraph) => {
    const p = document.createElement('p');
    p.textContent = paragraph;
    return p;
  }), ...(text.links ?? []).map(({ text: words, url }) => {
    const link = document.createElement('a');
    Object.assign(link, { textContent: words, href: url, target: '_blank', rel: 'noopener noreferrer' });
    return link;
  }));
  storyMore.hidden = !text.detail.length;
  closeDetail();
}

function setStoryOpen(open) {
  story.hidden = !open;
  document.body.classList.toggle('story-open', open);
  storyToggle.setAttribute('aria-pressed', String(open));
  if (!open) closeDetail();
  try { localStorage.setItem('storyOpen', open ? '1' : ''); } catch { /* private mode */ }
}

function setupStory() {
  storyToggle.addEventListener('click', () => {
    setStoryOpen(story.hidden);
    // The menu would hide what has just been asked for.
    if (!story.hidden) showMenu(false);
  });
  document.getElementById('story-close').addEventListener('click', () => setStoryOpen(false));
  storyMore.addEventListener('click', () => {
    storyDetail.hidden = !storyDetail.hidden;
    if (tour) tour.reading = !storyDetail.hidden;
    showStoryMore();
    story.scrollTop = 0;
  });
  showStory();
  let remembered = false;
  try { remembered = localStorage.getItem('storyOpen') === '1'; } catch { /* private mode */ }
  setStoryOpen(remembered);
}

// Small model of the abbey (see pipeline/minimap_color.mjs), with the route, the visitor and where they look. Outside the
// tour, it also leads to the place pointed at, which lights up with its name first (see map-places.js).
const SVG_NS = 'http://www.w3.org/2000/svg';
const MAP_EVERY = 100;
const MAP_LOOK_REACH = 7;
const MAP_LOOK_SPREAD = 0.6;
const ROUTE_KEY_STEP = 4;
const MAP_PICTURES = { today: mapTodayUrl, rebuilt: mapRebuiltUrl, projet: mapProjectUrl };
const map = document.getElementById('minimap');
const mapPlaces = document.getElementById('map-places');
const mapRoute = document.getElementById('map-route');
const mapHere = document.getElementById('map-here');
const mapMarker = document.getElementById('map-marker');
const mapLook = document.getElementById('map-look');
const mapTag = document.getElementById('map-tag');
const mapGo = document.getElementById('map-go');
const mapConfirm = document.getElementById('map-confirm');
const mapSwitches = [...document.querySelectorAll('#map-switch button')];
const mapDialog = document.getElementById('map-dialog');
let mapDrawnAt = 0;
let mapState = null;
let mapDrawings = [];
let mapChosen = null;
let mapReady = null;

// Which abbey the map shows. The view itself only changes once a place is chosen.
function showMapOf(state) {
  if (state === mapState) return;
  mapState = state;
  for (const button of mapSwitches) button.setAttribute('aria-pressed', String(button.dataset.state === state));
  map.classList.toggle('map-shows-rebuilt', state === 'rebuilt');
  map.classList.toggle('map-shows-project', state === 'projet');
  document.getElementById('map-image').src = MAP_PICTURES[state];
  mapDrawings = drawPlaces(MAP_PLACES[state]);
  mapPlaces.replaceChildren(...mapDrawings.map((drawing) => {
    const path = document.createElementNS(SVG_NS, 'path');
    path.setAttribute('d', drawing.path);
    drawing.element = path;
    return path;
  }));
  chooseOnMap(null);
}

const nameOnMap = ({ id, title }) => title ?? placeTexts.places[id].title;

// Lights a place up and names it.
function chooseOnMap(drawing) {
  if (mapChosen === drawing && drawing) return;
  mapChosen?.element.classList.remove('chosen');
  mapChosen = drawing;
  drawing?.element.classList.add('chosen');
  mapTag.hidden = !drawing;
  mapConfirm.hidden = true;
  if (drawing) {
    mapTag.textContent = nameOnMap(drawing.place);
    // Kept inside the picture, by its sides and by its top.
    const width = map.querySelector('.map-view').clientWidth;
    const half = mapTag.offsetWidth / 2;
    mapTag.style.left = `${Math.min(Math.max((drawing.middle / mapProjection.width) * width, half), width - half)}px`;
    mapTag.style.top = `${Math.max((drawing.top / mapProjection.height) * 100, 7)}%`;
  }
  tellOnMap();
}

function tellOnMap() {
  const place = mapChosen?.place;
  setText(document.getElementById('map-name'), place ? nameOnMap(place) : '');
  setText(document.getElementById('map-hint'), place ? (mapConfirm.hidden ? 'Cliquez pour y aller.' : '')
    : tour ? 'Pendant la visite guidée, le parcours s’y dessine.'
      : isTouch ? 'Touchez un lieu pour voir son nom.' : 'Survolez un lieu, puis cliquez pour y aller.');
}

function goToChosen() {
  const { place } = mapChosen;
  chooseOnMap(null);
  if (mapDialog.open) mapDialog.close();
  canvas.focus();
  goToOnMap(place, mapState);
}

function setupMap() {
  const svg = document.getElementById('map-svg');
  svg.setAttribute('viewBox', `0 0 ${mapProjection.width} ${mapProjection.height}`);
  const flights = tourPlan.places.filter((place) => place.ground !== undefined).map((place) => place.chain);
  for (const [chain, keys] of tourPlan.chains.entries()) {
    if (flights.includes(chain)) continue;
    const line = document.createElementNS(SVG_NS, 'polyline');
    line.setAttribute('points', keys.filter((_, i) => i % ROUTE_KEY_STEP === 0).map(([x, y, z]) => onMap(x, y, z).map((n) => n.toFixed(1)).join(',')).join(' '));
    mapRoute.append(line);
  }
  showMapOf(stateOf(rebuilt));
  document.getElementById('map-switch').hidden = !colorAvailable || options.has('nettoyage');
  for (const button of mapSwitches) button.addEventListener('click', () => showMapOf(button.dataset.state));

  const under = (event) => (mapReady ? mapDrawings.find(({ element }) => element === event.target) ?? null : null);
  // Safari does not say what a click was made with: the press before it does.
  let pressedWith = isTouch ? 'touch' : 'mouse';
  svg.addEventListener('pointerdown', (event) => { pressedWith = event.pointerType; });
  svg.addEventListener('pointermove', (event) => { if (event.pointerType !== 'touch') chooseOnMap(under(event)); });
  svg.addEventListener('pointerleave', (event) => { if (event.pointerType !== 'touch') chooseOnMap(null); });
  svg.addEventListener('click', (event) => {
    const drawing = under(event);
    chooseOnMap(drawing);
    if (!drawing) return;
    if (pressedWith === 'mouse') {
      goToChosen();
      return;
    }
    // A finger hides what it points at: the name first, then a button.
    mapConfirm.hidden = false;
    tellOnMap();
  });
  mapGo.addEventListener('click', goToChosen);
  document.getElementById('map-cancel').addEventListener('click', () => chooseOnMap(null));

  // Larger, over the page; then back where it was.
  const home = document.createComment('minimap');
  map.before(home);
  const larger = document.getElementById('map-larger');
  const open = () => {
    chooseOnMap(null);
    mapDialog.append(map);
    map.classList.add('large');
    larger.title = 'Refermer le plan';
    larger.setAttribute('aria-label', larger.title);
    mapDialog.showModal();
  };
  mapDialog.addEventListener('close', () => {
    chooseOnMap(null);
    showMapOf(stateOf(rebuilt));
    home.after(map);
    map.classList.remove('large');
    larger.title = 'Agrandir le plan';
    larger.setAttribute('aria-label', larger.title);
  });
  mapDialog.addEventListener('click', (event) => { if (event.target === mapDialog) mapDialog.close(); });
  larger.addEventListener('click', () => (mapDialog.open ? mapDialog.close() : open()));
  document.getElementById('map-open').addEventListener('click', open);
}

function drawRoute() {
  const place = tourPlan.places.find((p) => p.id === currentPlace);
  if (!tour || !place) {
    mapHere.setAttribute('points', '');
    return;
  }
  const keys = groundKeys(place).slice(place.from, place.to + 1);
  mapHere.setAttribute('points', keys.filter((_, i) => i % ROUTE_KEY_STEP === 0).map(([x, y, z]) => onMap(x, y, z).map((n) => n.toFixed(1)).join(',')).join(' '));
}

function drawMap(now) {
  if (now - mapDrawnAt < MAP_EVERY) return;
  mapDrawnAt = now;
  const { x, y, z } = camera.position;
  const [px, py] = onMap(x, y, z);
  mapMarker.setAttribute('cx', px.toFixed(1));
  mapMarker.setAttribute('cy', py.toFixed(1));
  const side = (turn) => onMap(x + Math.cos(look.yaw + turn) * MAP_LOOK_REACH, y + Math.sin(look.yaw + turn) * MAP_LOOK_REACH, z).map((n) => n.toFixed(1)).join(',');
  mapLook.setAttribute('points', `${px.toFixed(1)},${py.toFixed(1)} ${side(-MAP_LOOK_SPREAD)} ${side(MAP_LOOK_SPREAD)}`);
  mapRoute.classList.toggle('shown', Boolean(tour));
  // A click astray must not end the tour: the map only leads somewhere outside of it.
  if (mapReady !== !tour) {
    mapReady = !tour;
    map.classList.toggle('map-ready', mapReady);
    chooseOnMap(null);
  }
}

const movement = new THREE.Vector3();
const forward = new THREE.Vector3();
const right = new THREE.Vector3();
function step(dt) {
  followVoice();
  if (Math.abs(camera.fov - fovGoal) > 0.01) {
    camera.fov += (fovGoal - camera.fov) * (1 - Math.exp(-dt * 1.5));
    camera.updateProjectionMatrix();
    dirty = true;
  }
  if (drone) {
    stepDrone(dt);
    return;
  }
  if (monk) {
    stepMonk(dt);
    return;
  }
  if (tour) {
    stepTour(dt);
    showCaptions();
    if (!tour.free) return;
  }
  if (flight) {
    flight.t = Math.min(flight.t + dt / flight.duration, 1);
    const k = flight.t * flight.t * (3 - 2 * flight.t);
    camera.position.lerpVectors(flight.from, flight.to, k);
    if (flight.look) {
      look.yaw = flight.look.yaw + flight.look.turn * k;
      look.pitch = flight.look.pitch + flight.look.rise * k;
      applyLook();
    }
    camera.updateMatrixWorld();
    dirty = true;
    if (flight.t === 1) flight = null;
    return;
  }
  movement.set(0, 0, 0);
  camera.getWorldDirection(forward);
  right.crossVectors(forward, camera.up).normalize();
  for (const code of keys) {
    const move = KEY_MOVES[code];
    if (move) {
      movement.addScaledVector(forward, move[0]);
      movement.addScaledVector(right, move[1]);
    }
    if (VERTICAL[code]) movement.z += VERTICAL[code];
  }
  if (movement.lengthSq() > 0) movement.normalize();
  const boost = keys.has('ShiftLeft') || keys.has('ShiftRight') ? 4 : 1;
  movement.multiplyScalar(speed * boost);
  velocity.lerp(movement, 1 - Math.exp(-dt * 10));
  if (velocity.lengthSq() > 1e-5) {
    camera.position.addScaledVector(velocity, dt);
    camera.updateMatrixWorld();
    dirty = true;
  } else {
    velocity.set(0, 0, 0);
  }
}

// Phones differ too much for one setting: follow the frame rate actually reached while moving.
// Under the colours, the points only fill what these leave out: fewer of them, and hardly any on the way while the colours
// are being loaded.
const TOUCH_UNDER_COLOUR = { loading: 1_500_000, min: 1_500_000, max: 3_000_000 };
const TOUCH_BUDGET = cutShort || colourTrouble ? { start: 3_000_000, min: 2_000_000, max: 4_000_000 } : { start: 5_000_000, min: 2_000_000, max: 8_000_000 };
let adaptFrames = 0;
let adaptStart = 0;
let adaptLast = 0;
function adaptBudget(now) {
  if (!isTouch || chosenDetail) return;
  // A pause between two pictures means the view was at rest, not that the phone is slow.
  if (now - adaptLast > 250) {
    adaptStart = now;
    adaptFrames = 0;
  }
  adaptLast = now;
  adaptFrames += 1;
  if (now - adaptStart < 1500 || adaptFrames < 10) return;
  const rate = (adaptFrames * 1000) / (now - adaptStart);
  const { min, max } = colorWanted ? TOUCH_UNDER_COLOUR : TOUCH_BUDGET;
  if (rate < 22) cloud.pointBudget = Math.max(min, cloud.pointBudget * 0.8);
  else if (rate > 40 && !(colorWanted && !colorScene?.ready)) cloud.pointBudget = Math.min(max, cloud.pointBudget * 1.15);
  adaptStart = now;
  adaptFrames = 0;
  dirty = true;
}

// Moving slowly, the eye sees every picture that misses its turn at the screen, even at 50 i/s on average:
// on a 60 Hz screen, that is ten jolts a second. So pictures come at a steady pace, every other refresh on the
// fastest screens, and when too many are late during the tour, the load is lowered for good until they stop.
const PACE_SAMPLES = 60;
const LATE_SHARE = 0.04;
const LATE_WINDOW = 180;
const DESKTOP_MIN_BUDGET = 12_000_000;
const MIN_PIXEL_RATIO = 1;
const LOAD_STEP = 0.85;
const RATIO_STEP = 0.25;
const paceIntervals = [];
let refreshTime = 1000 / 60;
let refreshEvery = 1;
let refreshCount = 0;
let lastRefresh = 0;
let lastPicture = 0;
let picturesSeen = 0;
let picturesLate = 0;
let lateShare = 0;
let detailChanged = options.has('detail');

// True when this screen refresh should show nothing.
function skipRefresh(now) {
  const gap = now - lastRefresh;
  lastRefresh = now;
  if (gap < 250) paceIntervals.push(gap);
  if (paceIntervals.length >= PACE_SAMPLES) {
    refreshTime = paceIntervals.sort((a, b) => a - b)[Math.floor(PACE_SAMPLES / 10)];
    refreshEvery = refreshTime < 12 ? 2 : 1;
    paceIntervals.length = 0;
  }
  refreshCount += 1;
  return refreshCount % refreshEvery !== 0;
}

function lightenLoad() {
  if (cloud.pointBudget > DESKTOP_MIN_BUDGET) {
    cloud.pointBudget = Math.max(DESKTOP_MIN_BUDGET, cloud.pointBudget * LOAD_STEP);
    document.getElementById('detail').value = cloud.pointBudget / 1e6;
    stale = true;
  } else if (pixelRatio > MIN_PIXEL_RATIO) {
    pixelRatio = Math.max(MIN_PIXEL_RATIO, pixelRatio - RATIO_STEP);
    resize();
  }
}

function watchPace(now) {
  const gap = now - lastPicture;
  lastPicture = now;
  if (isTouch || tour?.phase !== 'walking' || tour.free || tour.held || tour.reading || gap > 250) return;
  picturesSeen += 1;
  if (gap > 1.5 * refreshTime * refreshEvery) picturesLate += 1;
  if (picturesSeen < LATE_WINDOW) return;
  lateShare = picturesLate / picturesSeen;
  if (lateShare > LATE_SHARE && !detailChanged) lightenLoad();
  picturesSeen = picturesLate = 0;
}

function runPass(material, output) {
  quad.material = material;
  renderer.setRenderTarget(output);
  renderer.render(quadScene, quadCamera);
}

function draw() {
  if (colorShown) {
    if (colorScene.draw(camera, target.width, target.height, (material) => runPass(material, null), colorShown)) dirty = true;
    lastLively = performance.now();
    return;
  }
  renderer.setRenderTarget(target);
  renderer.clear();
  renderer.render(scene, camera);
  if (!improved) {
    runPass(edl, null);
    return;
  }
  runPass(seedPass, fillA);
  for (const radius of FILL_RADII) {
    fillPass.uniforms.tPrev.value = fillA.texture;
    fillPass.uniforms.uRadius.value = radius;
    runPass(fillPass, fillB);
    [fillA, fillB] = [fillB, fillA];
  }
  const tan = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2);
  shadePass.uniforms.tFill.value = fillA.texture;
  shadePass.uniforms.uTan.value.set(tan * camera.aspect, tan);
  shadePass.uniforms.uViewToWorld.value.setFromMatrix4(camera.matrixWorld);
  runPass(shadePass, null);
  refreshOcclusion();
}

function refreshOcclusion() {
  const now = performance.now();
  if (occlusionBusy || now - occlusionAt < 400) return;
  occlusionBusy = true;
  occlusionAt = now;
  reducePass.uniforms.tPrev.value = fillA.texture;
  reducePass.uniforms.uTexel.value.set(1 / fillA.width, 1 / fillA.height);
  runPass(reducePass, reduceA);
  reducePass.uniforms.tPrev.value = reduceA.texture;
  reducePass.uniforms.uTexel.value.set(1 / reduceA.width, 1 / reduceA.height);
  runPass(reducePass, reduceB);
  renderer.setRenderTarget(null);
  const { width, height } = reduceB;
  const pixels = new Float32Array(width * height * 4);
  const seen = {
    width,
    height,
    view: camera.matrixWorldInverse.clone(),
    projection: camera.projectionMatrix.clone(),
  };
  renderer.readRenderTargetPixelsAsync(reduceB, 0, 0, width, height, pixels).then(() => {
    occlusionBusy = false;
    if (!improved || !cloud || headsetOn()) return;
    seen.distance = new Float32Array(width * height);
    let moved = 0;
    const before = cloud.occlusion?.distance;
    for (let i = 0; i < seen.distance.length; i++) {
      seen.distance[i] = pixels[i * 4 + 3];
      if (!before || before.length !== seen.distance.length || Math.abs(before[i] - seen.distance[i]) > 0.5) moved += 1;
    }
    cloud.occlusion = seen;
    // Only ask for a new selection if the picture really changed, so that the loop settles.
    if (moved > seen.distance.length * 0.01) stale = true;
  }).catch(() => { occlusionBusy = false; });
}

const SETTLE_TIME = 4;
let previous = performance.now();
let lastUpdate = 0;
let frames = 0;
let lastFps = previous;
// The people of the rebuilt abbey move even when nothing else does: thirty pictures a second are enough for them.
const LIVELY_PACE = 30;
let lastLively = 0;
let fps = 0;
function frame(now) {
  requestAnimationFrame(frame);
  if (headsetOn() || skipRefresh(now)) return;
  const dt = Math.min((now - previous) / 1000, 0.1);
  previous = now;
  step(dt);
  if (!cloud) return;
  cloud.settle(SETTLE_TIME);
  noteTour(now);
  watchPlace(now);
  drawMap(now);
  // A change seen between two selection passes must still trigger the next one.
  if (dirty) stale = true;
  watchColor(now);
  if (!colorShown && now - lastUpdate > 120 && (stale || cloud.loading || cloud.pending)) {
    cloud.update(camera, target.height);
    lastUpdate = now;
    stale = false;
    dirty = true;
  }
  const forThem = !dirty && Boolean(colorShown) && colorScene.alive && now - lastLively > LIVELY_PACE;
  if (!dirty && !forThem) return;
  dirty = false;
  if (colorScene) {
    colorScene.idle = forThem;
    colorScene.steady = steady.matches;
  }
  draw();
  cleanup?.drawOver();
  if (colorShown) return;
  frames += 1;
  watchPace(now);
  adaptBudget(now);
  if (now - lastFps > 500) {
    fps = Math.round((frames * 1000) / (now - lastFps));
    frames = 0;
    lastFps = now;
    const million = (cloud.visiblePoints / 1e6).toFixed(1);
    const late = lateShare > 0 ? ` · ${Math.round(lateShare * 100)} % en retard` : '';
    stats.textContent = `${million} M points · ${fps} i/s${late}${cloud.loading ? ' · chargement…' : ''}`;
  }
}

function setupCredits() {
  const credits = document.getElementById('credits-dialog');
  for (const id of ['credits-open', 'welcome-credits']) document.getElementById(id).addEventListener('click', () => credits.showModal());
  document.getElementById('credits-close').addEventListener('click', () => credits.close());
  credits.addEventListener('click', (event) => { if (event.target === credits) credits.close(); });
}

// What there is to read, see and hear on the project, in the menu and at the end of its visit; and what this site made up.
function setupProjectWindows() {
  for (const list of document.querySelectorAll('.project-links')) {
    list.replaceChildren(...PROJECT_LINKS.map(({ text, from, url }) => {
      const [item, link, source] = ['li', 'a', 'span'].map((tag) => document.createElement(tag));
      Object.assign(link, { textContent: text, href: url, target: '_blank', rel: 'noopener noreferrer' });
      source.textContent = from;
      item.append(link, source);
      return item;
    }));
  }
  document.getElementById('project-invented-list').replaceChildren(...PROJECT_INVENTED.flatMap(([name, what]) => {
    const [dt, dd] = [document.createElement('dt'), document.createElement('dd')];
    dt.textContent = name;
    dd.textContent = what;
    return [dt, dd];
  }));
  for (const name of ['project-more', 'project-invented']) {
    const box = document.getElementById(name);
    for (const button of document.querySelectorAll(`[data-opens="${name}"]`)) button.addEventListener('click', () => { box.showModal(); box.scrollTop = 0; });
    box.querySelector('.close').addEventListener('click', () => box.close());
    box.addEventListener('click', (event) => { if (event.target === box) box.close(); });
  }
}

// The visit in colour, when the visitor asks for it: another model takes the place of the points around the
// buildings and in two rooms (see color.js). In the other rooms and in a headset, the points stay.
// In the menu, and at hand in the bar while today's abbey is shown.
const colorButton = document.getElementById('color');
const colorButtons = [colorButton, document.getElementById('color-direct')];
const colorNote = document.getElementById('color-note');
const churchNote = document.getElementById('church-note');
// What is told of the rebuilt parts for as long as they stand, by the part the voice describes (see VIEWS in aim_tour.py).
const REBUILT_NOTES = {
  church: ['Église reconstruite : une interprétation', 'Ce n’est pas la vraie église. Voûtes, toits, façade, vitraux et mobilier sont supposés.'],
  galleries: ['Galeries reconstruites : interprétation', 'Ce ne sont pas les vraies galeries. Elles sont imaginées d’après celle de l’ouest.'],
  west: ['Aile ouest reconstruite : interprétation', 'Ce n’est pas la vraie aile ouest. Les pièces suivent le plan des parties détruites ; hauteurs, toit et meubles sont supposés.'],
  all: ['Abbaye reconstruite : interprétation', 'Ce n’est pas la vraie abbaye. Elle est redessinée en entier d’après les mesures du bâtiment actuel ; ce qui a disparu, les étages, les toits et l’usage des salles sont supposés. Meubles et habitants sont inventés.'],
  projet: ['Projet 2030 : une interprétation, non soumise à ARCHI TRAV', 'L’abbaye n’est pas ainsi. Volumes et matériaux d’après les esquisses des architectes ; mobilier et détails supposés.'],
  projet2: ['Projet 2030 : une interprétation, non soumise à ARCHI TRAV', 'L’abbaye n’est pas ainsi. Ici, l’étude couvre aussi le transept et le chœur ; le dossier soumis début 2025 préfère la nef seule.'],
  refectory: ['Réfectoire reconstruit : interprétation', 'Ce n’est pas le vrai réfectoire. Voûtes, toit, vitraux et mobilier sont supposés.'],
};
const COLOR_NOTE_TIME = 7000;
const COLOR_DISSOLVE_WAIT = 1200;
const COLOR_NOTES = {
  waiting: 'La visite commence dans un instant, le temps de charger les couleurs.',
  tower: 'La tour de l’abbé : murs, cheminées et charpente relevés au laser. Meubles retirés ; couleurs et matières interprétées.',
  shown: 'Couleurs, végétation et une partie des toitures sont interprétées, à partir du relevé laser.',
  inside: 'Salle habillée avec des photos de l’abbaye. Ce qu’elles ne montrent pas est reconstitué.',
  chapter: 'La salle capitulaire, habillée avec des photos de l’abbaye. Le mobilier est à sa place de 2019, aux formes simplifiées.',
  dining: 'La salle à manger des moines, redessinée : murs et place des meubles d’après le laser, matières d’après des photos de 2009. Vaisselle et détails imaginés.',
  passage: 'Le passage aux champs, tel que le laser l’a vu : ses tableaux et ses panneaux sont en sépia, faute de photos en couleurs.',
  bedroom: 'La tour de l’abbé, avec ses meubles de 2019, d’après le laser et des photos à 360°. Formes simplifiées ; ce que rien ne montre est reconstitué.',
  room: 'Cette salle n’est pas prête en couleurs : la voici dans le relevé laser.',
  churchColour: 'L’abbaye reconstruite ne se voit que dans la visite en couleurs.',
  churchLate: 'L’abbaye reconstruite est encore en chargement.',
  projectColour: 'Le Projet 2030 ne se voit que dans la visite en couleurs.',
  projectLate: 'Le Projet 2030 est encore en chargement.',
  tooSlow: 'La qualité haute est trop lourde pour cet appareil : retour au réglage automatique.',
  failed: 'La version en couleurs n’a pas pu être chargée. La visite continue dans le relevé laser.',
};
const OPEN_ROOM_NOTES = { boutique: 'inside', salle_saint_benoit: 'inside', salle_capitulaire: 'chapter', refectoire_moines: 'dining', passage_champs: 'passage', tour_garde: 'tower', tour_abbe: 'bedroom', tour_sommet: 'bedroom' };
const colorNotesSeen = new Set();
let colorNoteTimer = 0;
let colorDissolveAt = 0;
const POINTS_AT_REST = { touch: 500_000, desktop: 4_000_000 };

function colorHere() {
  if (!colorWanted || !colorScene?.ready || headsetOn() || cleanup) return null;
  if (drone) {
    // The shop has a model of its own; until it is there, the drone sees the dark inside of the other one.
    const room = drone.roomAt(drone.lap, drone.time);
    return colorScene.rooms.has(room) ? room : 'outside';
  }
  if (!currentPlace || COLOR_PLACES.has(currentPlace) || colorScene.hasOpenRoom(currentPlace) || inRebuilt()) return 'outside';
  return colorScene.isInRoom(currentPlace, camera.position) ? currentPlace : null;
}

function tellColor(name) {
  if (colorNotesSeen.has(name)) return;
  if (name !== 'failed') colorNotesSeen.add(name);
  colorNote.textContent = COLOR_NOTES[name];
  colorNote.hidden = false;
  clearTimeout(colorNoteTimer);
  colorNoteTimer = setTimeout(() => { colorNote.hidden = true; }, COLOR_NOTE_TIME);
}

function showColorButton() {
  const loading = colorWanted && !colorScene?.ready;
  for (const button of colorButtons) {
    button.setAttribute('aria-pressed', String(colorWanted));
    button.textContent = loading ? `Couleurs : ${Math.floor((colorScene?.progress ?? 0) * 99)} %` : 'En couleurs';
    button.title = colorWanted ? 'Revenir au relevé laser, en niveaux de gris' : 'Voir l’abbaye en couleurs';
  }
}

// Called at every picture: goes from one rendering to the other, under the fade of the tour if there is one,
// otherwise with a dissolve of its own.
function watchColor(now) {
  if (colorDissolveAt && (colorShown || (!cloud.loading && !cloud.pending) || now - colorDissolveAt > COLOR_DISSOLVE_WAIT) && now - colorDissolveAt > 200) {
    colorDissolveAt = 0;
    if (tour?.phase !== 'loading') freezeLayer.classList.remove('held');
  }
  const here = colorHere();
  if (here === 'outside') {
    const next = tour?.warmed && tour.stops[tour.target ?? (tour.index + 1) % tour.stops.length];
    const [x, y, z] = next ? next.keys[next.from] : [];
    colorScene.follow(camera.position, next ? { x, y, z } : null);
  }
  watchChurch(now, here);
  const note = here === 'outside' && !inRebuilt() && colorScene.openRooms.has(currentPlace) ? OPEN_ROOM_NOTES[currentPlace] : null;
  if (note && !drone) tellColor(note);
  if (here === colorShown) return;
  // The drone goes through a door at full speed: nothing to soften.
  if (tour?.phase !== 'loading' && document.getElementById('welcome').hidden && !(drone && here && colorShown)) {
    holdLastPicture();
    colorDissolveAt = now;
  }
  colorShown = here;
  document.body.classList.toggle('coloured', Boolean(here));
  // What hid things before says nothing about the points to load now.
  cloud.occlusion = null;
  stale = dirty = true;
  if (renderer.getPixelRatio() !== ratioNow()) resize();
  // Never both worlds in memory: the points and their pictures leave when the colours come, and the other way round.
  if (here) {
    cloud.rest(isTouch ? POINTS_AT_REST.touch : POINTS_AT_REST.desktop);
    for (const picture of [target, fillA, fillB]) picture.dispose();
  } else {
    colorScene?.target.dispose();
  }
  if (here && !drone && !note) tellColor(here === 'outside' ? 'shown' : 'inside');
  else if (colorWanted && !headsetOn() && !COLOR_ROOMS[currentPlace]) tellColor('room');
}

// The church, the galleries and the refectory as they may have stood, raised while the voice describes them, whoever
// holds the camera, or when the visitor goes to one. Never without the words that say it is only a hypothesis.
function watchChurch(now, here) {
  // No place yet while the tour is about to start.
  const stop = tour?.phase === 'loading' ? undefined : tour?.stops[tour.index];
  const told = drone ? drone.partAt(drone.lap, drone.time) : tour ? stop && viewAt(stop, tour.time)?.church : rebuilt?.part;
  const project = isProject(told);
  if (here && project) colorScene.wantProject();
  else if (here && (told || rebuiltSoon())) colorScene.wantChurch(told === 'all');
  const standing = told && here === 'outside' && colorScene.holds(told) ? told : null;
  if (told && !standing && !drone && !headsetOn()) tellColor(project ? (colorWanted ? 'projectLate' : 'projectColour') : colorWanted ? 'churchLate' : 'churchColour');
  if (standing) {
    const [title, text] = REBUILT_NOTES[standing];
    setText(document.getElementById('church-note-title'), title);
    setText(document.getElementById('church-note-text'), text);
  }
  if (!colorScene) return;
  if (colorScene.church && colorScene.lose(...lossAt(standing === 'all' ? stop : null))) dirty = true;
  if (standing === colorScene.standing) return;
  // From one version of the project to the other, the scene blends them itself, while the view goes on moving.
  if (here && here === colorShown && !(isProject(standing) && isProject(colorScene.standing))) {
    holdLastPicture();
    colorDissolveAt = now;
  }
  colorScene.raiseChurch(standing);
  churchNote.hidden = !standing;
  churchNote.classList.toggle('of-project', isProject(standing));
  document.body.classList.toggle('church-standing', Boolean(standing));
  if (standing) colorNote.hidden = true;
  dirty = true;
}

// What the rebuilt abbey has lost at this moment of the story: how many of its parts, then the blow it has just had, and where
// (LOSSES and BLOWS in pipeline/aim_tour.py).
const BLOW_FADES = 1.3;
function lossAt(stop) {
  if (!stop?.losses) return [0];
  const now = tour.time - stop.from;
  const next = stop.losses.findIndex(([when]) => when > now);
  const [[t0, before], [t1, after]] = next > 0 ? stop.losses.slice(next - 1, next + 1) : [stop.losses.at(-1), stop.losses.at(-1)];
  const gone = t1 > t0 ? before + (after - before) * (now - t0) / (t1 - t0) : before;
  const blow = stop.blows?.findLast(([when]) => when <= now);
  const fresh = blow ? Math.max(0, 1 - (now - blow[0]) / BLOW_FADES) : 0;
  return [gone, [blow?.[1] ?? 0, fresh]];
}

// Names over the picture, on what the voice is listing (NAMES in pipeline/aim_tour.py).
const namesLayer = document.getElementById('tour-names');
const nameSpot = new THREE.Vector3();
let namesOf = null;
function showNames() {
  const stop = tour?.phase === 'walking' && !tour.free && colorScene?.standing === 'all' && !headsetOn() ? tour.stops[tour.index] : null;
  const names = stop?.names ?? null;
  if (names !== namesOf) {
    namesOf = names;
    namesLayer.replaceChildren(...(names ?? []).map(([, , text]) => Object.assign(document.createElement('span'), { textContent: text })));
  }
  if (!names) return;
  const now = tour.time - stop.from;
  names.forEach(([from, to, , [x, y, z]], i) => {
    const mark = namesLayer.children[i];
    nameSpot.set(x, y, z).project(camera);
    const seen = now >= from && now < to && nameSpot.z < 1 && Math.abs(nameSpot.x) < 0.96 && Math.abs(nameSpot.y) < 0.96;
    mark.classList.toggle('shown', seen);
    if (seen) mark.style.translate = `${((nameSpot.x + 1) / 2 * innerWidth).toFixed(1)}px ${((1 - nameSpot.y) / 2 * innerHeight).toFixed(1)}px`;
  });
}

// What the voice speaks of, ringed in the picture while a photograph shows it closer (MARKS in pipeline/aim_tour.py).
const marksLayer = document.getElementById('tour-marks');
let marksOf = null;
function showMarks() {
  const stop = tour?.phase === 'walking' && tour.target === undefined && !tour.free && !headsetOn() ? tour.stops[tour.index] : null;
  const marks = stop?.marks ?? null;
  if (marks !== marksOf) {
    marksOf = marks;
    marksLayer.replaceChildren(...(marks ?? []).map(() => document.createElementNS(SVG_NS, 'path')));
  }
  if (!marks) return;
  const now = tour.time - stop.from;
  marks.forEach(([from, to, points], i) => {
    const mark = marksLayer.children[i];
    let seen = now >= from && now < to;
    if (seen) {
      const drawn = points.map(([x, y, z]) => {
        nameSpot.set(x, y, z).project(camera);
        seen &&= nameSpot.z < 1;
        return `${((nameSpot.x + 1) / 2 * innerWidth).toFixed(1)} ${((1 - nameSpot.y) / 2 * innerHeight).toFixed(1)}`;
      });
      // A ring closes on itself, a line does not.
      if (seen) mark.setAttribute('d', `M${drawn.join('L')}${points.length % 2 ? '' : 'Z'}`);
      mark.classList.toggle('line', points.length % 2 === 1);
    }
    mark.classList.toggle('shown', seen);
  });
}

// The rooms of the abbot's tower: furnished as they are now, which could be taken for the past.
const TODAY_PLACES = new Set(['tour_garde', 'tour_abbe', 'tour_sommet']);
const todayNote = document.getElementById('today-note');
function showToday() {
  const wanted = TODAY_PLACES.has(currentPlace) && !drone && !monk && !headsetOn() && tour?.phase !== 'loading';
  if (todayNote.hidden !== !wanted) {
    todayNote.hidden = !wanted;
    document.body.classList.toggle('today-standing', wanted);
  }
}

// Whether the tour or the drone comes to the rebuilt parts before long: time enough to load them.
function rebuiltSoon() {
  if (drone) return LAPS_HERE[drone.lap].state !== 'projet' && drone.time > drone.lengthOf(drone.lap) / 2;
  return Boolean(tour) && [0, 1].some((ahead) => tour.stops[(tour.target ?? tour.index) + ahead]?.views?.some(({ church }) => church));
}

async function setColor(wanted) {
  colorWanted = wanted;
  if (isTouch && wanted && cloud && !colorScene?.ready) cloud.pointBudget = Math.min(cloud.pointBudget, TOUCH_UNDER_COLOUR.loading);
  showColorButton();
  dirty = true;
  if (!wanted || colorScene?.ready) return;
  try {
    const { ColorScene } = await import('./color.js');
    colorScene ??= new ColorScene(renderer, { sun: sunDirection(summerDay(SUMMER_HOUR)), lowSun: sunDirection(AUTUMN_LIGHT), light: isTouch || Boolean(cutShort), frugal: colourTrouble > 0, onChange: () => {
      showColorButton();
      if (colorScene?.ready) dirty = true;
    } });
    noteColours();
    colorScene.onTooSlow = () => {
      setColorQuality('auto');
      tellColor('tooSlow');
    };
    await colorScene.load();
    if (colorScene.ready && colorScene.detail !== colorQuality) colorScene.setDetail(colorQuality);
  } catch (error) {
    console.error('couleur', error);
  }
  if (!colorScene?.ready && colorWanted) {
    colorWanted = false;
    tellColor('failed');
  }
  showColorButton();
  showPeopleButton();
  noteColours();
  dirty = true;
}

// Who would rather see the rebuilt abbey empty, or still.
const peopleButton = document.getElementById('people');
peopleButton.addEventListener('click', () => {
  if (!colorScene) return;
  colorScene.peopled = !colorScene.peopled;
  showPeopleButton();
  dirty = true;
});
function showPeopleButton() {
  peopleButton.setAttribute('aria-pressed', String(colorScene?.peopled ?? true));
}

// How fine the coloured picture is: kept from one visit to the next. A phone adapts by itself.
function setColorQuality(quality) {
  colorQuality = quality;
  try { localStorage.setItem('colorQuality', quality); } catch { /* private mode */ }
  showColorQuality();
  if (colorScene?.ready) colorScene.setDetail(quality);
  if (renderer.getPixelRatio() !== ratioNow()) resize();
  dirty = true;
}
function showColorQuality() {
  for (const button of document.querySelectorAll('#color-quality button')) button.setAttribute('aria-pressed', String(button.dataset.quality === colorQuality));
}

function setupColor() {
  if (!colorAvailable || options.has('nettoyage')) return;
  for (const button of document.querySelectorAll('#color-quality button')) button.addEventListener('click', () => setColorQuality(button.dataset.quality));
  showColorQuality();
  for (const button of colorButtons) button.hidden = false;
  document.getElementById('color-credit').hidden = false;
  setupDrone();
  setupMonk();
  for (const id of ['epoch', 'visit-whole', 'visits-projet']) document.getElementById(id).hidden = false;
  wholeButton.addEventListener('click', () => showWhole(WHOLE));
  projectButton.addEventListener('click', () => showWhole(PROJECT));
  for (const button of versionButtons) button.addEventListener('click', () => chooseRebuilt(button.dataset.version === 'projet2' ? PROJECT_WIDE : PROJECT));
  todayButton.addEventListener('click', () => chooseRebuilt(null));
  for (const button of colorButtons) {
    button.addEventListener('click', () => {
      setColor(!colorWanted);
      try { localStorage.setItem('colorOff', colorWanted ? '' : '1'); } catch { /* private mode */ }
    });
  }
  showColorButton();
}

// The simulated flight of a racing drone, in colour: through the abbey as it stands, or through the rebuilt one, each on its
// own. Both begin and end at the same spot, facing the abbey (see drone.js and pipeline/fly_drone.py).
// The project has a flight too, and a guided visit led the same way, at the pace of a walk, with its text at the foot of the picture.
// address: what names it in a link.
const LAPS_HERE = {
  today: { state: 'today', button: 'drone', name: 'Aujourd’hui', title: 'Vol dans l’abbaye d’aujourd’hui', address: ['drone', '1'] },
  rebuilt: { state: 'rebuilt', button: 'drone-rebuilt', name: 'Reconstruite', title: 'Vol dans l’abbaye reconstruite', address: ['drone', 'reconstruite'] },
  projet: { state: 'projet', button: 'drone-projet', name: 'Projet 2030', title: 'Vol dans le Projet 2030', address: ['drone', 'projet'] },
  'projet-visite': { state: 'projet', button: 'projet-visite', name: 'Projet 2030', title: 'Visite guidée du Projet 2030', address: ['visite', 'projet'], walk: true },
};
// Seconds left to the whole abbey before the choices come.
const LOOK_AROUND = 3;
const DRONE_FOV = { wide: 82, tall: 98 };
const droneFov = () => (LAPS_HERE[drone?.lap]?.walk ? monkFov() : camera.aspect < 1 ? DRONE_FOV.tall : DRONE_FOV.wide);
const cockpit = document.getElementById('cockpit');
// The lean is the first thing to make one queasy.
const steady = matchMedia('(prefers-reduced-motion: reduce)');
let droneSound = true;
// Speed, height and horizon: only for who asks for them.
const DRONE_JUMP = 5;

async function startDrone(lap = 'today') {
  closeEnding();
  const { walk = false } = LAPS_HERE[lap];
  if (drone && walk === Boolean(LAPS_HERE[drone.lap].walk)) {
    chooseLap(lap);
    return;
  }
  // Led on foot, without motors nor their music.
  leaveDrone();
  leaveMonk();
  // From the click itself, or browsers would refuse the sound.
  if (walk) voice.unlock();
  const { LAPS, CLIMB, lengthOf, poseAt, climbAt, roomAt, nameAt, bellAt, partAt, saidAt, Motors, Score } = droneTools ?? await import('./drone.js');
  if (drone || headsetOn()) return;
  stopTour();
  forgetTour();
  chooseRebuilt(null);
  flight = null;
  keys.clear();
  pointers.clear();
  velocity.set(0, 0, 0);
  drone = { LAPS, CLIMB, lengthOf, poseAt, climbAt, roomAt, nameAt, bellAt, partAt, saidAt, motors: null, lap, time: 0, climb: 0, held: false, ended: false, moved: true, wasColour: colorWanted, seen: '' };
  if (!walk) {
    try {
      drone.motors = new Motors();
      drone.score = new Score(drone.motors.ctx, music.volume);
    } catch (error) { console.error('son du vol', error); }
    // The flight has a music of its own.
    drone.musicWas = music.playing;
    if (music.playing) music.pause();
  }
  document.getElementById('zone').value = '';
  showZone(null);
  setCurrentPlace(null);
  showPlaceInAddress(null);
  document.getElementById('help').hidden = true;
  document.body.classList.add('flying');
  cockpit.hidden = false;
  resize();
  showDroneButtons();
  stepDrone(0);
  const mine = drone;
  if (!colorScene?.ready || !colorWanted) await setColor(true);
  if (drone === mine && !colorScene?.ready) leaveDrone();
  // At this pace, the usual one would leave the rooms in the dark.
  else if (drone === mine) colorScene.adapting = 5;
  document.getElementById('drone-pause').focus();
}

function leaveDrone() {
  if (!drone) return;
  const { motors, score, musicWas, wasColour, lap } = drone;
  closeEnding();
  drone = null;
  voice.follow(false, 1);
  score?.close();
  motors?.close();
  if (musicWas) music.play();
  if (colorScene?.church) colorScene.church.bell.value = 0;
  if (colorScene) colorScene.adapting = 1.6;
  cockpit.hidden = true;
  document.body.classList.remove('flying');
  camera.fov = fovGoal = NORMAL_FOV;
  resize();
  // Level again, where the flight stopped.
  look.pitch = THREE.MathUtils.clamp(look.pitch, -0.8, 0.6);
  applyLook();
  setSpeed(FREE_SPEED);
  // One stays in the abbey one flew through.
  const { state } = LAPS_HERE[lap];
  if (state !== 'today') chooseRebuilt(WHOLES[state]);
  else if (!wasColour) setColor(false);
  showPlaceInAddress(null);
  canvas.focus();
}

function chooseLap(lap) {
  closeEnding();
  Object.assign(drone, { lap, time: 0, climb: 0, held: false, ended: false, moved: true });
  dirty = true;
  showDroneButtons();
  showPlaceInAddress(null);
}

function seekFlight(seconds) {
  closeEnding();
  Object.assign(drone, { time: THREE.MathUtils.clamp(seconds, 0, drone.lengthOf(drone.lap)), climb: 0, ended: false, moved: true });
  dirty = true;
  showDroneButtons();
}

function holdDrone() {
  if (drone.ended) {
    chooseLap(drone.lap);
    return;
  }
  drone.held = !drone.held;
  showDroneButtons();
}

function pilotKey(event) {
  if (event.code === 'Escape') leaveDrone();
  else if (event.code === 'ArrowLeft' || event.code === 'ArrowRight') {
    event.preventDefault();
    seekFlight(drone.time + (event.code === 'ArrowLeft' ? -DRONE_JUMP : DRONE_JUMP));
  }
  else if (event.code === 'Space' && !event.repeat && !event.target.closest?.('button')) {
    event.preventDefault();
    holdDrone();
  }
}

function showDroneButtons() {
  const { state, title, walk } = LAPS_HERE[drone.lap];
  document.getElementById('drone-pause').textContent = drone.ended ? (walk ? 'Revoir la visite' : 'Revoir le vol') : drone.held ? 'Reprendre' : 'Pause';
  cockpit.classList.toggle('of-rebuilt', state === 'rebuilt');
  cockpit.classList.toggle('of-project', state === 'projet');
  document.getElementById('drone-lap').textContent = title;
  document.body.classList.toggle('led', Boolean(walk));
  document.getElementById('drone-seek').max = String(drone.lengthOf(drone.lap));
  const sound = document.getElementById('drone-sound');
  sound.textContent = walk ? 'Voix' : 'Son';
  sound.setAttribute('aria-pressed', String(walk ? voice.enabled : droneSound));
}

function stepDrone(dt) {
  const { lap, lengthOf, poseAt } = drone;
  const flying = colorShown && !drone.held && !drone.ended && !drone.seeking && (colorScene.standing ?? null) === drone.partAt(lap, drone.time);
  if (flying) drone.time += dt;
  // The lap over, it climbs above the abbey and hovers there, while the visitor looks, then chooses what comes next.
  const beyond = drone.time - lengthOf(lap);
  if (beyond >= 0) {
    drone.time = lengthOf(lap);
    if (flying) drone.climb += dt;
  }
  if (drone.climb > drone.CLIMB + LOOK_AROUND && !drone.ended) {
    drone.ended = true;
    showDroneButtons();
    endFlight();
  }
  const [x, y, z, yaw, pitch, lean] = drone.climb > 0 ? drone.climbAt(lap, drone.climb) : poseAt(lap, drone.time);
  const gone = Math.hypot(x - camera.position.x, y - camera.position.y, z - camera.position.z);
  // A jump along the slider is no speed.
  const pace = flying && dt > 0 && !drone.moved ? Math.min(gone / dt, 20) : drone.moved ? drone.pace ?? 0 : 0;
  drone.score?.follow(lap, drone.time + drone.climb, droneSound && flying, drone.moved);
  if (LAPS_HERE[lap].walk) followGuide(flying, dt);
  drone.moved = false;
  drone.pace = (drone.pace ?? pace) + (pace - (drone.pace ?? pace)) * Math.min(6 * dt, 1);
  drone.motors?.follow(drone.pace, Math.min(Math.abs(lean) * 1.5 + Math.max(z - camera.position.z, 0) / (dt * 12 || 1), 1), droneSound && !drone.held && !drone.ended && !document.hidden);
  ringBell(x, y, z, flying);
  if (gone > 0 || dirty || !dt) {
    camera.position.set(x, y, z);
    look.yaw = yaw;
    // Upright, the choices cover the lower part: the abbey is kept above them.
    look.pitch = pitch - (camera.aspect < 1 ? 0.2 * THREE.MathUtils.smoothstep(drone.climb, 0, drone.CLIMB) : 0);
    applyLook();
    if (!steady.matches) camera.rotateZ(lean);
    camera.updateMatrixWorld();
  }
  showCockpit();
}

// One recording for the whole visit of the project: a second of sound is a second of the visit. A device that struggles hurries after it;
// a sound that had to wait for the network is set right.
function followGuide(flying, dt) {
  const { lap, time } = drone;
  if (drone.moved || voice.place !== lap) voice.cue(lap, time);
  // The first pictures are the slow ones: the voice waits for them.
  voice.follow(flying && !drone.climb && time > 0.3, 1);
  if (!voice.speaking || voice.audio.seeking || !flying) return;
  const late = voice.audio.currentTime - time;
  if (Math.abs(late) > 2) voice.cue(lap, time);
  else if (late > 0.25) drone.time = Math.min(time + Math.min(late, CATCH_UP) * dt, drone.lengthOf(lap));
  else if (late < -0.8 && voice.audio.readyState > 2) voice.cue(lap, time);
}

// The bell swings with the flight, stops with it, and is heard at each end of its swing.
function ringBell(x, y, z, flying) {
  const { lean, strokes } = drone.bellAt(drone.lap, drone.time);
  const bell = colorScene?.church?.bell;
  if (bell && bell.value !== lean) {
    bell.value = lean;
    dirty = true;
  }
  drone.motors?.hearBell(x, y, z, droneSound && flying && !document.hidden);
  if (flying && strokes === drone.strokes + 1) drone.motors?.strike(strokes < 2 ? 0.6 : 1);
  drone.strokes = strokes;
}

const droneSaid = document.getElementById('drone-said');
function showCockpit() {
  const { lap, time, lengthOf } = drone;
  const waiting = !colorScene?.ready ? `Chargement des couleurs : ${Math.floor((colorScene?.progress ?? 0) * 99)} %`
    : !colorScene.church && lap === 'rebuilt' ? 'Chargement de l’abbaye reconstruite…'
      : !colorScene.project && LAPS_HERE[lap].state === 'projet' ? 'Chargement du Projet 2030…' : '';
  setText(document.getElementById('cockpit-wait'), waiting);
  const seek = document.getElementById('drone-seek');
  if (!drone.seeking) seek.value = String(time);
  setText(document.getElementById('drone-clock'), `${formatClock(time)} / ${formatClock(lengthOf(lap))}`);
  const place = waiting ? '' : drone.nameAt(lap, time) ?? '';
  setText(document.getElementById('drone-place'), place);
  const said = waiting || drone.climb > 0 ? '' : drone.saidAt(lap, time) ?? '';
  setText(droneSaid.firstElementChild, said);
  droneSaid.hidden = !said;
  seek.setAttribute('aria-valuetext', `${place || LAPS_HERE[lap].name}, ${formatClock(time)}`);
}

let droneTools = null;
function setupDrone() {
  for (const id of ['drone', 'drone-rebuilt', 'drone-projet', 'projet-visite']) document.getElementById(id).hidden = false;
  import('./drone.js').then((tools) => { droneTools = tools; }).catch(() => { /* tried again on the click */ });
  document.getElementById('drone-pause').addEventListener('click', holdDrone);
  const seek = document.getElementById('drone-seek');
  seek.addEventListener('pointerdown', () => { drone.seeking = true; });
  seek.addEventListener('input', () => seekFlight(Number(seek.value)));
  // Wherever the finger is lifted, the flight goes on from there.
  for (const end of ['pointerup', 'pointercancel']) addEventListener(end, () => { if (drone) drone.seeking = false; });
  document.getElementById('drone-quit').addEventListener('click', leaveDrone);
  document.getElementById('drone-sound').addEventListener('click', () => {
    if (LAPS_HERE[drone.lap].walk) {
      setVoice(!voice.enabled);
      voice.cue(drone.lap, drone.time);
    } else droneSound = !droneSound;
    showDroneButtons();
  });
}

// At the height of a man in the rebuilt abbey, among those who live there.
const MONK_FOV = { wide: 74, tall: 88 };
const monkFov = () => (camera.aspect < 1 ? MONK_FOV.tall : MONK_FOV.wide);
const monkPanel = document.getElementById('monk');
const monkWait = document.getElementById('monk-wait');
let monkTools = null;
let monkComing = false;

async function startMonk() {
  closeEnding();
  if (monk || monkComing) return;
  monkComing = true;
  let tools;
  // Loaded ahead (see setupMonk), for the voices to be started from the click itself.
  try { tools = monkTools ?? await import('./monk.js'); } catch (error) { console.error('moine', error); }
  monkComing = false;
  if (!tools) {
    tellColor('failed');
    return;
  }
  if (headsetOn()) return;
  leaveDrone();
  stopTour();
  forgetTour();
  chooseRebuilt(null);
  flight = null;
  keys.clear();
  pointers.clear();
  velocity.set(0, 0, 0);
  const wasColour = colorWanted;
  const wasPeopled = colorScene?.peopled ?? true;
  const mine = new tools.Monk({
    camera,
    look,
    applyLook,
    crowd: () => (colorScene?.standing === 'all' && colorScene.peopled ? colorScene.people : null),
    steady: () => steady.matches,
    onSpeaking: () => { showVoice(); },
    isTouch,
  });
  Object.assign(mine, { wasColour, wasPeopled });
  mine.unlock();
  monk = mine;
  document.getElementById('zone').value = '';
  showZone(null);
  setCurrentPlace(null);
  document.getElementById('help').hidden = true;
  document.body.classList.add('flying', 'as-monk');
  monkPanel.hidden = false;
  chooseRebuilt(WHOLE);
  showPlaceInAddress(null);
  resize();
  try {
    await Promise.all([mine.load(), colorScene?.ready && colorWanted ? null : setColor(true)]);
  } catch (error) {
    console.error('moine', error);
  }
  if (monk !== mine) return;
  if (!mine.floor || !colorScene?.ready) {
    leaveMonk();
    tellColor('failed');
    return;
  }
  colorScene.peopled = true;
  dirty = true;
  canvas.focus();
}

function leaveMonk() {
  if (!monk) return;
  closeEnding();
  const mine = monk;
  mine.close();
  monk = null;
  showVoice();
  if (colorScene) colorScene.peopled = mine.wasPeopled;
  monkPanel.hidden = true;
  document.body.classList.remove('flying', 'as-monk');
  camera.fov = fovGoal = NORMAL_FOV;
  resize();
  look.pitch = THREE.MathUtils.clamp(look.pitch, -0.6, 0.6);
  applyLook();
  setSpeed(FREE_SPEED);
  if (!mine.wasColour) setColor(false);
  showPlaceInAddress(null);
  canvas.focus();
}

// Seconds the keys stay on screen, conversations apart.
const MONK_HINT = 40;
function stepMonk(dt) {
  const people = colorScene?.standing === 'all' ? colorScene.people : null;
  if (people && !people.embodied) people.embody(true);
  const there = Boolean(people) && colorShown === 'outside';
  setText(monkWait, there ? '' : `Vous revêtez la coule… ${colorScene?.ready ? '' : `${Math.floor((colorScene?.progress ?? 0) * 99)} %`}`);
  // Walls and floor first: he would walk on nothing.
  if (!there) return;
  if (!monk.talk) monk.hinted = (monk.hinted ?? 0) + dt;
  document.getElementById('monk-hint').hidden = monk.hinted > MONK_HINT || Boolean(monk.talk) || !document.getElementById('monk-hurry').hidden;
  if (monk.step(dt)) dirty = true;
  const { x, y, z } = camera.position;
  const here = rebuiltAt({ x, y, z });
  const name = here ? here.title ?? placeTexts.places[here.id]?.title ?? '' : 'Autour de l’abbaye';
  setText(document.getElementById('monk-place'), name);
}

function walkerKey(event) {
  if (event.target instanceof HTMLButtonElement && ['Enter', 'Space'].includes(event.code)) return;
  if (event.ctrlKey || event.metaKey || event.altKey) return;
  if (!monk.press(event)) return;
  event.preventDefault();
  dirty = true;
}

// A click on the image: with a mouse, it turns the head from then on, as in any walk of this kind, until Escape.
function walkerClick(event) {
  if (monk.talk) monk.walkOff();
  else if (monk.near) monk.speakTo();
  else if (event.pointerType === 'mouse' && !document.pointerLockElement) {
    // Refused right after Escape, and by some browsers: dragging still works.
    Promise.resolve(canvas.requestPointerLock?.()).catch(() => {});
  }
}

function setupMonk() {
  for (const id of ['monk-open', 'visits-rebuilt']) document.getElementById(id).hidden = false;
  import('./monk.js').then((tools) => { monkTools = tools; }).catch(() => { /* tried again on the click */ });
  document.getElementById('monk-quit').addEventListener('click', endWalk);
  addEventListener('mousemove', (event) => {
    if (!monk || !document.pointerLockElement) return;
    monk.lookAround(-event.movementX * 0.0022, -event.movementY * 0.0022);
  });
  document.addEventListener('pointerlockchange', () => document.body.classList.toggle('locked', Boolean(document.pointerLockElement)));
}

// In colour unless the visitor went back to the points last time.
function colorByDefault() {
  if (colorButton.hidden || colourTrouble >= TROUBLE_LIMIT) return false;
  try { return localStorage.getItem('colorOff') !== '1'; } catch { return true; }
}

// On by default in the guided tour, with a button to silence it. The music goes down while it speaks.
const voice = new Voice(showVoice);
const voiceButton = document.getElementById('voice');
function showVoice() {
  voiceButton.setAttribute('aria-pressed', String(voice.enabled));
  music?.duck(voice.speaking || Boolean(monk?.speaking));
}

function setVoice(enabled) {
  voice.unlock();
  voice.setEnabled(enabled);
  if (enabled && tour?.phase === 'walking') cueVoice();
  try { localStorage.setItem('voiceOff', enabled ? '' : '1'); } catch { /* private mode */ }
}

// Subtitles, photographs and figures, dated on the voice. The sound itself gives the time when it is playing.
const captions = new Captions();
const subtitlesButton = document.getElementById('subtitles-toggle');
function showCaptions() {
  const stop = tour?.phase === 'walking' && tour.target === undefined && !headsetOn() ? tour.stops[tour.index] : null;
  const heard = stop && voice.speaking && voice.place === stop.id && !voice.audio.seeking;
  captions.show(stop?.id ?? null, stop ? (heard ? voice.audio.currentTime : tour.time - stop.from) : 0);
  showNames();
  showMarks();
  showToday();
}

function setSubtitles(wanted) {
  captions.wanted = wanted;
  subtitlesButton.setAttribute('aria-pressed', String(wanted));
  document.body.classList.toggle('subtitled', wanted);
}

function setupCaptions() {
  let wanted = false;
  try { wanted = localStorage.getItem('subtitles') === '1'; } catch { /* private mode */ }
  setSubtitles(wanted);
  subtitlesButton.addEventListener('click', () => {
    setSubtitles(!captions.wanted);
    try { localStorage.setItem('subtitles', captions.wanted ? '1' : ''); } catch { /* private mode */ }
  });
  document.getElementById('photo-credits').replaceChildren(...photoCredits());
  // They stand just above the controls, whose height changes with the width and with what is shown.
  const measure = () => {
    const { top, height } = foot.getBoundingClientRect();
    if (height) document.body.style.setProperty('--foot', `${Math.round(innerHeight - top)}px`);
  };
  const watcher = new ResizeObserver(measure);
  [foot, document.body].forEach((element) => watcher.observe(element));
}

function setupVoice() {
  let off = false;
  try { off = localStorage.getItem('voiceOff') === '1'; } catch { /* private mode */ }
  voice.setEnabled(!off);
  voiceButton.addEventListener('click', () => setVoice(!voice.enabled));
  // A hidden tab no longer draws, so the tour stands still: the voice waits with it.
  document.addEventListener('visibilitychange', () => { if (document.hidden) voice.follow(false, 1); });
}

// The tour opens with the abbey seen from the sky, which is worth a short wait for the colours. Whoever starts
// moving about in the meantime is left alone.
const COLOR_HEAD_START = 10000;
async function openTour(colours) {
  await ready;
  if (!cloud || tour) return;
  const before = camera.position.clone();
  const { yaw, pitch } = look;
  if (colours && !colorScene?.ready) {
    tellColor('waiting');
    await Promise.race([colours, new Promise((resolve) => setTimeout(resolve, COLOR_HEAD_START))]);
  }
  if (!tour && !flight && camera.position.distanceTo(before) < 0.01 && look.yaw === yaw && look.pitch === pitch) startTour();
}

let music;
let ready;
// Back to the choices of the first screen, from anywhere (set in setupMusic, with that screen).
let openWelcome = () => {};
function setupMusic() {
  const mute = document.getElementById('mute');
  const tools = document.getElementById('music-tools');
  const list = document.getElementById('music-tracks');
  const volume = document.getElementById('music-volume');
  const welcome = document.getElementById('welcome');
  const show = () => {
    mute.setAttribute('aria-pressed', String(music.playing));
    // A phone has a single track, and its own buttons for the volume.
    tools.hidden = !music.playing || isTouch;
    for (const button of list.children) {
      button.setAttribute('aria-pressed', String(music.playing && button.track === music.current));
    }
  };
  // On a phone or a tablet, a single track: the others would only weigh on the visit.
  music = new Music(show, { single: isTouch });
  list.replaceChildren(...music.tracks.map((track) => {
    const button = document.createElement('button');
    button.textContent = track.name;
    button.track = track;
    button.addEventListener('click', () => {
      music.playing = true;
      music.choose(track);
    });
    return button;
  }));
  try {
    if (localStorage.getItem('musicVolume') !== null) volume.value = localStorage.getItem('musicVolume');
  } catch { /* private mode */ }
  music.volume = Number(volume.value);
  show();
  let hiddenWhilePlaying = false;
  mute.addEventListener('click', () => (music.playing ? music.pause() : music.play()));
  volume.addEventListener('input', () => {
    music.setVolume(Number(volume.value));
    try { localStorage.setItem('musicVolume', volume.value); } catch { /* private mode */ }
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && music.playing) {
      hiddenWhilePlaying = true;
      music.pause();
    } else if (!document.hidden && hiddenWhilePlaying) {
      hiddenWhilePlaying = false;
      music.play();
    }
  });
  const guidedNote = `Un parcours de ${tourMinutes} minutes, commenté à voix haute, du ciel jusqu'au cœur de l'abbaye.`;
  document.getElementById('guided-note').textContent = guidedNote;
  if (cutShort && placeTexts.places[cutShort.place]) {
    document.querySelector('#enter-guided strong').textContent = '▶ Reprendre la visite';
    document.getElementById('guided-note').textContent = `Elle s'est interrompue ici : ${placeTexts.places[cutShort.place].title}.`;
  } else if (linkedPlace) {
    document.getElementById('guided-note').textContent = `À partir de ce lieu : ${placeTexts.places[linkedPlace].title}.`;
  }
  document.getElementById('enter-beginning').hidden = !startAt || startAt.place === tourPlan.places[0].id;
  const flying = document.getElementById('enter-drone');
  const flyingRebuilt = document.getElementById('enter-drone-rebuilt');
  const whole = document.getElementById('enter-whole');
  const walking = document.getElementById('enter-monk');
  const coloured = colorAvailable && !options.has('nettoyage');
  flying.hidden = !coloured;
  document.getElementById('enter-rebuilt').hidden = !coloured;
  document.getElementById('enter-projet').hidden = !coloured;
  const projectGuided = document.getElementById('enter-projet-visite');
  const projectFlight = document.getElementById('enter-drone-projet');
  // The address of one of these leads to its button.
  const shared = coloured && ((options.has('moine') && walking) || (options.has('drone') && ({ reconstruite: flyingRebuilt, projet: projectFlight }[options.get('drone')] ?? flying)) || (options.get('visite') === 'projet' && projectGuided));
  if (shared) {
    document.getElementById('enter-guided').classList.remove('primary');
    shared.classList.add('primary');
  }
  let returned = false;
  openWelcome = () => {
    showMenu(false);
    goFree();
    flight = null;
    keys.clear();
    velocity.set(0, 0, 0);
    document.getElementById('help').hidden = true;
    // The address opened the visit once: from here on, the choices start where the visitor left.
    returned = true;
    const left = tourLeftAt && tourStops()[tourLeftAt.index];
    const title = left && placeTexts.places[left.id]?.title;
    document.querySelector('#enter-guided strong').textContent = title ? '▶ Reprendre la visite' : '▶ Visite guidée';
    document.getElementById('guided-note').textContent = title ? `Vous en étiez ici : ${title}.` : guidedNote;
    document.getElementById('enter-beginning').hidden = !title;
    welcome.hidden = false;
    showPlaceInAddress(currentPlace);
    [...welcome.querySelectorAll('.choice')].find((button) => button.getClientRects().length)?.focus();
  };
  document.getElementById('menu-open').addEventListener('click', () => openWelcome());
  // worn: what to see in the headset, as { abbey, led }.
  const enter = ({ guided, fromBeginning = false, inDrone = null, inWhole = null, asMonk = false, worn = null }) => {
    welcome.hidden = true;
    // Kept back until now: on a phone it would sit half under the welcome card.
    document.getElementById('help').hidden = guided || inDrone || asMonk;
    if (guided) {
      voice.unlock();
      if (returned) {
        if (fromBeginning || !tourLeftAt) fromTheTop();
      } else if (!fromBeginning) startElsewhere();
    }
    // In there, the abbey has models of its own: the page's can wait.
    const colours = !worn && colorByDefault() ? setColor(true) : null;
    canvas.focus();
    onEnter();
    if (worn) {
      enterWalk(worn);
      return;
    }
    if (guided) openTour(colours);
    if (inDrone) startDrone(inDrone);
    else if (asMonk) startMonk();
    else if (inWhole) ready.then(() => showWhole(inWhole));
    else if (!guided && linkedPlace && !returned) {
      ready.then(() => {
        if (linkedInWhole) {
          chooseRebuilt(linkedRebuilt);
          goToOnMap(linkedInWhole, linkedState);
          return;
        }
        if (linkedRebuilt) {
          visitRebuilt(linkedRebuilt);
          return;
        }
        const zone = document.getElementById('zone');
        zone.value = `${PLACE_PREFIX}${linkedPlace}`;
        zone.dispatchEvent(new Event('change'));
      });
    }
  };
  document.getElementById('enter-beginning').addEventListener('click', () => enter({ guided: true, fromBeginning: true }));
  document.getElementById('enter-guided').addEventListener('click', () => enter({ guided: true }));
  for (const button of document.querySelectorAll('#welcome .worn')) button.addEventListener('click', () => enter({ guided: false, worn: button.dataset }));
  flying.addEventListener('click', () => enter({ guided: false, inDrone: 'today' }));
  flyingRebuilt.addEventListener('click', () => enter({ guided: false, inDrone: 'rebuilt' }));
  whole.addEventListener('click', () => enter({ guided: false, inWhole: WHOLE }));
  projectGuided.addEventListener('click', () => enter({ guided: false, inDrone: 'projet-visite' }));
  projectFlight.addEventListener('click', () => enter({ guided: false, inDrone: 'projet' }));
  document.getElementById('enter-projet-libre').addEventListener('click', () => enter({ guided: false, inWhole: PROJECT }));
  walking.addEventListener('click', () => enter({ guided: false, asMonk: true }));
  document.getElementById('enter-free').addEventListener('click', () => enter({ guided: false }));
  (shared || document.getElementById('enter-guided')).focus();
}

// A tour of the interface itself: each pop-in points at one control and says what it is for. Only what is always on
// screen: the menu speaks for itself.
const GUIDE_STEPS = [
  { target: '#view', title: 'Se déplacer', text: isTouch
    ? 'Un doigt pour regarder autour de vous, deux doigts pour avancer (pincer) et vous déplacer (glisser).'
    : 'Glissez dans l’image pour regarder autour de vous. Les touches Z, Q, S, D ou les flèches font avancer, A et E font monter et descendre, Maj accélère.' },
  { target: '#tour-progress', title: 'La visite guidée', text: `Le bouton rond la met en pause${isTouch ? '' : ', comme la barre d’espace'}. Glissez le curseur pour réécouter un passage ; les flèches mènent au lieu précédent ou suivant. Si vous bougez dans l’image, la voix continue, et un bouton vous ramène au guide.` },
  { target: '#tour-resume', title: 'Reprendre la visite', text: 'Vous ramène là où en est le guide.' },
  { target: '#epoch', title: 'Quelle abbaye voir', text: 'Montre, sans bouger, celle d’aujourd’hui, celle d’autrefois (une interprétation) ou celle du Projet 2030 (une étude). La liste des lieux et le plan suivent.' },
  { target: '#goto', title: 'Se rendre à', text: 'Vous emmène directement dans un lieu de l’abbaye affichée.' },
  { target: '.minimap', title: 'Le plan', text: 'Le point orange indique où vous êtes, le triangle où vous regardez. En visite libre, cliquez sur un lieu pour y aller. Le bouton du coin agrandit le plan.' },
  { target: '#menu-toggle', title: 'Le menu', text: 'Tout le reste est ici : les visites de l’abbaye d’aujourd’hui, de l’abbaye reconstruite et du Projet 2030, la voix, les sous-titres, la musique, les explications, l’image et la vitesse.' },
];
const GUIDE_MARGIN = 8;
function setupGuide() {
  const box = document.getElementById('guide');
  const ring = document.getElementById('guide-ring');
  const card = document.getElementById('guide-card');
  const next = document.getElementById('guide-next');
  const previous = document.getElementById('guide-previous');
  let steps = [];
  let at = 0;
  let heldByGuide = false;
  const show = () => {
    const step = steps[at];
    document.getElementById('guide-title').textContent = step.title;
    document.getElementById('guide-text').textContent = step.text;
    document.getElementById('guide-count').textContent = `${at + 1} / ${steps.length}`;
    previous.disabled = at === 0;
    next.textContent = at === steps.length - 1 ? 'Terminer' : 'Suivant';
    const whole = step.target === '#view';
    const rect = document.querySelector(step.target).getBoundingClientRect();
    ring.style.display = '';
    ring.style.left = whole ? '0' : `${rect.left - 4}px`;
    ring.style.top = whole ? '0' : `${rect.top - 4}px`;
    ring.style.width = whole ? '100%' : `${rect.width + 8}px`;
    ring.style.height = whole ? '100%' : `${rect.height + 8}px`;
    const size = card.getBoundingClientRect();
    if (whole) {
      card.style.left = `${(innerWidth - size.width) / 2}px`;
      card.style.top = `${(innerHeight - size.height) / 2}px`;
      return;
    }
    // Beside the control for the tall ones on the right, otherwise above or below it.
    const fitsBeside = rect.height > innerHeight / 3 && rect.left > size.width + 2 * GUIDE_MARGIN;
    const left = fitsBeside ? rect.left - size.width - 2 * GUIDE_MARGIN : rect.left + rect.width / 2 - size.width / 2;
    const top = fitsBeside ? rect.top : rect.top > size.height + 3 * GUIDE_MARGIN ? rect.top - size.height - 2 * GUIDE_MARGIN : rect.bottom + 2 * GUIDE_MARGIN;
    card.style.left = `${THREE.MathUtils.clamp(left, GUIDE_MARGIN, innerWidth - size.width - GUIDE_MARGIN)}px`;
    card.style.top = `${THREE.MathUtils.clamp(top, GUIDE_MARGIN, innerHeight - size.height - GUIDE_MARGIN)}px`;
  };
  const close = () => {
    box.hidden = true;
    if (heldByGuide && tour) tour.held = false;
    heldByGuide = false;
    if (tour) {
      showTourButton();
      showTourProgress();
    }
    canvas.focus();
  };
  const go = (delta) => {
    at += delta;
    if (at >= steps.length) close();
    else show();
  };
  document.getElementById('guide-open').addEventListener('click', () => {
    showMenu(false);
    if (tour && !tour.held) {
      tour.held = true;
      heldByGuide = true;
      showTourButton();
      showTourProgress();
    }
    box.hidden = false;
    // What is not on screen right now (the map on a phone, the progress bar outside the tour) is left out.
    steps = GUIDE_STEPS.filter((step) => document.querySelector(step.target)?.getClientRects().length);
    at = 0;
    show();
    next.focus();
  });
  next.addEventListener('click', () => go(1));
  previous.addEventListener('click', () => go(-1));
  document.getElementById('guide-close').addEventListener('click', close);
  addEventListener('keydown', (event) => { if (event.key === 'Escape' && !box.hidden) close(); });
  addEventListener('resize', () => { if (!box.hidden) show(); });
}

// The browsers of headsets worn on their own: the page is seen there on a sheet in the air.
const WORN_BROWSER = /OculusBrowser|Quest|PicoBrowser|Wolvic/i;

// In a headset's own browser, or a computer with one connected: the visit can go on in there (see vr.js).
async function setupHeadset() {
  if (!await navigator.xr?.isSessionSupported('immersive-vr').catch(() => false)) return;
  const { Headset } = await import('./vr.js');
  headset = new Headset({
    renderer,
    scene,
    camera,
    look,
    applyLook,
    cloud,
    step,
    watchPlace,
    toggleTour,
    jumpTour,
    stopTour,
    takeOver,
    music,
    fadeLayer,
    skyShader: SKY_SHADER,
    skyUniforms: shadePass.uniforms,
    settleTime: SETTLE_TIME,
    baseUrl,
    tourPlan,
    get tour() { return tour; },
    get speed() { return speed; },
    get placeText() { return currentPlace && placeTexts.places[currentPlace]; },
    leftHeadset() {
      changeOpening();
      if (improved) cloud.occlusion = null;
      flight = null;
      if (!tour) setSpeed(FREE_SPEED);
      resize();
      stale = dirty = true;
    },
  });
  document.getElementById('vr-open').hidden = false;
  document.getElementById('vr-open').addEventListener('click', () => {
    showMenu(false);
    enterHeadset();
  });
  if (!colorAvailable) return;
  const [{ HeadsetWalk }, { findFilm }, { HeadsetMonk }] = await Promise.all([import('./vr-walk.js'), import('./vr-rides.js'), import('./vr-monk.js')]);
  headsetWalk = new HeadsetWalk({
    renderer,
    music,
    suns: { sun: sunDirection(summerDay(SUMMER_HOUR)), lowSun: sunDirection(AUTUMN_LIGHT) },
    voice,
    // Its title, what it was, then a few words.
    textOf: ({ id, title }) => { const place = placeTexts.places[id]; return [title ?? place.title, place.role, place.short]; },
    onLeave: leftWalk,
    films: FILM_BASE,
    HeadsetMonk,
  });
  for (const button of document.querySelectorAll('.worn')) {
    if (button.dataset.led !== 'drone') button.hidden = false;
    // A flight is a film, too heavy to come with the page: offered once it is known to be there.
    else findFilm(button.dataset.abbey, FILM_BASE).then((there) => { button.hidden = !there; });
  }
  for (const button of document.querySelectorAll('#menu .worn')) button.addEventListener('click', () => {
    showMenu(false);
    enterWalk(button.dataset);
  });
  if (!WORN_BROWSER.test(navigator.userAgent)) return;
  const others = document.querySelectorAll('.every-choice');
  const offer = (all) => {
    document.body.classList.toggle('worn-only', !all);
    for (const button of others) {
      button.hidden = false;
      button.textContent = all ? 'Revenir au menu du casque' : 'Menu complet : non prévu pour le casque, peut ralentir';
    }
  };
  for (const button of others) button.addEventListener('click', () => offer(document.body.classList.contains('worn-only')));
  offer(false);
}

// The flight that opens the tour is for the screen, the walk for the headset: both last as long.
function changeOpening() {
  if (!tour) return;
  const { chain } = tour.stops[tour.index] ?? {};
  tour.stops = tourStops();
  const stop = tour.stops[tour.index];
  if (!stop || stop.chain === chain || tour.free || tour.target !== undefined) return;
  tour.target = tour.index;
  tour.resumeAt = tour.time;
  if (tour.phase !== 'darkening') tour.phase = 'next';
}

function enterHeadset() {
  if (!headset || headsetOn()) return;
  leaveDrone();
  leaveMonk();
  flight = null;
  // High above the abbey is no place to find oneself in a headset: start on the ground, where the tour does.
  if (!tour && camera.position.z > OVERVIEW_HEIGHT) {
    const first = tourPlan.places[0];
    const [x, y, z, yaw, pitch] = groundKeys(first)[first.from];
    camera.position.set(x, y, z);
    look.yaw = yaw;
    look.pitch = pitch;
    applyLook();
  }
  if (!tour) setSpeed(WALKING_SPEED);
  cloud.occlusion = null;
  headset.enter().then(changeOpening).catch((error) => {
    console.error(error);
    showError("Le casque n'a pas pu démarrer. Réessayez depuis le navigateur du casque.");
  });
}

// One of the abbeys in the headset, on foot, as a monk, or led by a drone or a guide. The page behind draws nothing meanwhile, and lets go of most of its
// points.
function enterWalk({ abbey, led }) {
  if (!headsetWalk || headsetOn()) return;
  leaveDrone();
  leaveMonk();
  stopTour();
  forgetTour();
  flight = null;
  headsetWalk.enter(abbey, led).then(() => cloud.rest(POINTS_AT_REST.touch)).catch((error) => {
    console.error(error);
    showError("Le casque n'a pas pu démarrer. Réessayez depuis le navigateur du casque.");
    leftWalk(abbey, null);
  });
}

// Back on the page, in the same abbey and at the same spot; in a headset's own browser, back to the choices: the page's own abbey is too
// much for it.
function leftWalk(abbey, spot) {
  if (document.body.classList.contains('worn-only')) {
    openWelcome();
    return;
  }
  if (colorByDefault()) setColor(true);
  if (spot) {
    showZone(null, true);
    chooseRebuilt(abbey === 'rebuilt' ? WHOLE : null);
    camera.position.copy(spot.position);
    look.yaw = spot.yaw;
    look.pitch = 0;
    applyLook();
  } else if (abbey === 'rebuilt') showWhole(WHOLE);
  setSpeed(FREE_SPEED);
  resize();
  stale = dirty = true;
}

async function start() {
  const abbey = await loadAbbey(baseUrl, isAdmin ? PRIVATE_DATA : null);
  cloud = new PointCloud(abbey, baseUrl, {
    pointBudget: chosenDetail ? chosenDetail * 1e6 : isTouch ? TOUCH_BUDGET.start : 16_000_000,
    kept: isTouch ? 1.5 : 2,
    keepArrays: options.has('nettoyage'),
    onChange: () => { dirty = true; },
    onTrouble: showDataTrouble,
  });
  scene.add(cloud.group);

  const params = new URLSearchParams(location.search);
  const startZone = abbey.zones.find((z) => z.id === params.get('zone'));
  const overview = overviewOf(abbey);
  abbeyZones = abbey.zones;
  buildPlaceMarks(abbey);
  buildUi(abbey, startZone, overview);
  // A view shared from the cleaning tool (see cleanup.js): position, direction and zoom.
  const shared = params.get('vue')?.split(',').map(Number);
  if (shared?.length === 6 && shared.every(Number.isFinite)) {
    camera.position.set(shared[0], shared[1], shared[2]);
    look.yaw = shared[3];
    look.pitch = shared[4];
    camera.fov = fovGoal = THREE.MathUtils.clamp(shared[5], ZOOM_FOV.min, ZOOM_FOV.max);
  } else if (startZone) {
    const startStation = startZone.stations.find((s) => s.name.endsWith(params.get('station'))) ?? startZone.stations[0];
    camera.position.set(...startStation.position);
    const others = startZone.stations.reduce((sum, s) => sum.add(new THREE.Vector3(...s.position)), new THREE.Vector3())
      .divideScalar(startZone.stations.length)
      .sub(camera.position);
    look.yaw = Number(params.get('yaw') ?? Math.atan2(others.y, others.x));
    look.pitch = Number(params.get('pitch') ?? 0);
  } else {
    camera.position.set(...overview.position);
    look.yaw = overview.yaw;
    look.pitch = overview.pitch;
    setSpeed(FREE_SPEED);
  }
  resize();
  applyLook();
  if (options.has('nettoyage') && !isTouch && abbey.peopleMask) {
    const { setupCleanup } = await import('./cleanup.js');
    cleanup = setupCleanup({ canvas, camera, renderer, cloud, look });
    document.getElementById('enter-free').click();
  }
  await setupHeadset();
  if (preloadWanted) await setupPreload();
  else if (options.has('precharger')) {
    document.getElementById('prepare').hidden = false;
    document.getElementById('prepare-text').textContent = "Le téléchargement préalable de la visite n'est proposé que sur ordinateur.";
  }
}

// Safari ignores the viewport limits: a pinch on a panel would zoom the whole page.
for (const type of ['gesturestart', 'gesturechange', 'dblclick']) {
  document.addEventListener(type, (event) => event.preventDefault(), { passive: false });
}
setSpeed(speed);
setupMusic();
setupVoice();
setupCaptions();
setupColor();
setupCredits();setupProjectWindows();
setupStory();
setupMap();
setupSky();
setupSeek();
setupGuide();
setupVisits();
tourResume.addEventListener('click', toggleTour);
tourPause.addEventListener('click', pauseTour);
document.getElementById('tour-previous').addEventListener('click', () => jumpTour(-1));
document.getElementById('tour-next').addEventListener('click', () => jumpTour(1));
resize();
requestAnimationFrame(frame);
ready = start().catch((error) => {
  console.error(error);
  showError("Le nuage de points n'a pas pu être chargé. Réessayez dans un instant.");
});
// index.html already keeps the welcome screen out of sight for these addresses.
if (straightThere) document.getElementById('enter-free').click();
else document.getElementById('welcome').hidden = false;

// Read by automated checks and handy in the console.
window.__nuage = { camera, look, applyLook, draw, step, renderer, music, voice, setColor, get color() { return { wanted: colorWanted, shown: Boolean(colorShown), view: colorShown, scene: colorScene }; }, get cloud() { return cloud; }, get tour() { return tour; }, get drone() { return drone; }, get monk() { return monk; }, get walk() { return headsetWalk; }, tourPlan, showPlaceTitle, sunDirection };
