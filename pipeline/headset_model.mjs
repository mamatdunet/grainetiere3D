// The whole abbey rebuilt, made light enough for a headset (see app/src/headset-scene.js): one model instead of the coloured
// scene and the rebuilt parts, less what the masks hide, with fewer triangles, and with the light of each place and the way
// its stone is laid worked out here instead of at every picture. Made from the files of app/src/color, in the same folder:
//   node pipeline/headset_model.mjs
//   node pipeline/headset_model.mjs aujourdhui
// The second one does the same for the abbey as it stands, and works out where one can walk there.
// The rules of what shows and how it is lit are those of app/src/color-shaders.js for restit = 5, or 0 today: change both together.
import { readFileSync, writeFileSync } from 'node:fs';
import { MeshoptDecoder } from '../app/node_modules/meshoptimizer/meshopt_decoder.mjs';
import { MeshoptEncoder } from '../app/node_modules/meshoptimizer/meshopt_encoder.js';
import { MeshoptSimplifier } from '../app/node_modules/meshoptimizer/meshopt_simplifier.js';

await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
// Whether it is the abbey of today, its ruins as the laser saw them.
const TODAY = process.argv[2] === 'aujourdhui';
const NAME = TODAY ? 'casque-aujourdhui' : 'casque';
const folder = new URL('../app/src/color/', import.meta.url);
const bytes = (name) => new Uint8Array(readFileSync(new URL(name, folder)));
const json = (name) => JSON.parse(readFileSync(new URL(name, folder)));

// Triangles kept, in all, and how far, in metres, a surface may move for it.
// care: how much its colours and its light count beside that, the way it faces counting for the rest.
const NEAR = { triangles: (TODAY ? 390_000 : 480_000), error: 0.05 };
// The same places seen from some way off.
const COARSE = { triangles: 0, error: 0.15, care: 0.3 };
const FAR = { triangles: 14_000, error: 12 };
const ROOM = { triangles: 26_000, error: 0.03 };
// Pieces the size of a room: what is behind the eye is not drawn.
const CELL = 13;
// A triangle half hidden is cut into smaller ones, down to this many metres.
const FINEST = 0.16;
// The ways a surface is laid, in the order of the pictures made by headset-scene.js.
const LAYER = { rubble: 0, ashlar: 1, slabs: 2, tiles: 3, plaster: 4, roof: 5, oak: 6, panes: 7, grain: 8, cloth: 9, vault: 10, survey: 11, paving: 12 };
// How the sun lights it: not at all, as outside, held back as inside a room, or a flame, that shines by itself.
const SUN = { none: 0, full: 1, inside: 2, flame: 3 };
const TOP_LIGHT = 8;
const VERTEX = 20;

const [COS, SIN] = [0.94552, 0.32556];
const enUV = (x, y) => [x * COS - y * SIN, x * SIN + y * COS];
const smooth = (a, b, x) => { const t = Math.min(Math.max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a + (b - a) * t;

// ---- What is hidden, as in the shaders.
const church = json('eglise.json');
const churchData = bytes('eglise.bin');
const GRID = { width: 630, depth: 700, west: -27.5, south: -16.5, step: 0.1 };
const grids = churchData.subarray(church.t[0] + church.t[1] + (2 * church.g[2] * church.g[3]) / 8);
const cells = GRID.width * GRID.depth;
const floorMap = grids.slice(0, cells);
const mask = grids.slice(cells, 3 * cells);
function maskAt(u, v) {
  const x = (u - GRID.west) / GRID.step - 0.5;
  const y = (v - GRID.south) / GRID.step - 0.5;
  if (x < -0.5 || y < -0.5 || x > GRID.width - 0.5 || y > GRID.depth - 0.5) return [0, 0];
  const cap = (value, most) => Math.min(Math.max(value, 0), most);
  const [i, j] = [Math.floor(x), Math.floor(y)];
  const [f, g] = [x - i, y - j];
  return [0, 1].map((c) => {
    const at = (p, q) => mask[(cap(j + q, GRID.depth - 1) * GRID.width + cap(i + p, GRID.width - 1)) * 2 + c] / 255;
    return mix(mix(at(0, 0), at(1, 0), f), mix(at(0, 1), at(1, 1), f), g);
  });
}
const ouest = (u, v, z) => z > -2.6 && v > -15 && v < 29.35 && u < (v > 28.4 ? -24.8 : v > -2.4 ? -22.05 - 0.0235 * (v + 1.5) : -21.3 - 0.0235 * (v + 4))
  && u > (v > -6 && v < 0 ? -32.4 : -30.6 - 0.0235 * (v + 11)) && Math.hypot(u + 31.4, v + 16.5) > (z > 7.2 ? 6.6 : 4.95) && !(u < -28.6 && v < -10.7);
const angle = (u, v, z) => v > 22.3 && v < 31.5 && ((v > 22.95 && v < 29.9 && u > -21.47 && u < -14.4 && z > -2.6) || (z > 3.9 && v > 22.33 && u > -23.4 && u < -14)
  || (u > -15.9 && u < -14.4 && v < 29.9 && z > -1.75) || (v > 25 && v < 31.2 && u > -21.4 && u < 11.3 && z > -2.6));
const combles = (u, v, z) => u > 3 && v < -2.6 && (u < 13.1 ? v > -15 && z > 4.85 : (v > -13.6 || u < 15.4) && u < 17.66 && v > -14.8 && v < -2.65 && z > 0.4178 * u + 0.029 * v - 0.4 && z < 7.75);
function haut(u, v, z) {
  if (z > 4.72 && u > 12 && u < 15.4 && v > -15 && v < -13.5) return true;
  const a = Math.hypot(u + 31.4, v + 16.5);
  return (a < 6.4 && z > (a > 4.3 ? 7.3 : 8.2)) || (z > 4.35 && (u > 22.4 || v < -13.1) && Math.hypot(u - 25.6, v + 13.3) < 5)
    || (z > 4.4 && ((u > -21.4 && u < 12.5 && v > -3.95 && v < -1.5) || (u > 9.5 && u < 13 && v > -3.95 && v < 20.4)))
    || (u > 10.9 && u < 26.4 && v > -15 && v < 20.4 && z > Math.max(4.4, Math.min(0.4178 * u + 0.029 * v + 0.2424, 7.97 - 0.44 * (u - 18.3)) - 0.35));
}
function masq(x, y, z) {
  if (TODAY || z < -3) return [0, 0];
  const [u, v] = enUV(x, y);
  if (angle(u, v, z)) return [u > -16.6 && v < 25 ? 0.6 : 1, 0];
  if (combles(u, v, z) || haut(u, v, z)) return [1, 0];
  if (ouest(u, v, z)) return [u > -30.05 - 0.0235 * (v + 11) ? 1 : 0.5, 0];
  return maskAt(u, v);
}
const debris = (x, y, z) => { const [u, v] = enUV(x, y); return !TODAY && z > 1.5 && u > -21.4 && u < 4.3 && v > -20 && v < -15; };
// The rooms that have a model of their own: those shown with the rebuilt abbey, and what the laser saw where another stands.
const rooms = json('salles.json');
const OPEN = ['passage', 'tour-0', 'tour-1', 'tour-2', 'salle-capitulaire', ...(TODAY ? ['boutique', 'saint-benoit', 'refectoire-moines'] : [])];
const holes = [...rooms.filter(({ f }) => OPEN.includes(f)).flatMap(({ creux }) => creux), ...(TODAY ? [] : rooms.flatMap(({ creuxAncien = [] }) => creuxAncien))];
const vide = (x, y, z) => {
  const [u, v] = enUV(x, y);
  return holes.some(({ at, half, lean: [k, l] = [0, 0], round }) => {
    const a = (u - at[0] - k * (v - at[1])) / half[0];
    const b = (v - at[1] - l * (u - at[0])) / half[1];
    return Math.abs((z - at[2]) / half[2]) < 1 && (round ? a * a + b * b < 1 : Math.max(Math.abs(a), Math.abs(b)) < 1);
  });
};
const cache = (x, y, z) => { const m = masq(x, y, z); return m[0] > 0.24 || (m[1] > 0.5 && z < 1.6); };
const preau = (u, v) => !TODAY && u > -15.6 && u < 8.4 && v > 0.2 && v < 26.3;
function recule([x, y, z]) {
  if (TODAY) return [x, y, z];
  const [u, v] = enUV(x, y);
  if (preau(u, v) && (Math.hypot(u + 10.8, v - 10.5) < 4.8 || Math.hypot(u + 0.8, v - 15.8) < 2)) return null;
  if ((u > -25 && u < 6 && v < -20 && v > -50 && z > 1) || (u > 25.4 && u < 30 && v > -1.2 && v < 3.2 && z < 1)) return null;
  return u < (z > 2 ? -25.5 : -27.2) && u > -58 && v > (u < -39 ? -22 : u < -36.5 ? -13 : -7) && v < 37 ? [x - 35.93, y + 12.37, z] : [x, y, z];
}

// ---- What each point is made of, and the light it gets, as in the shaders.
const [CIEL, FOND] = [1.55, [0.115, 0.108, 0.095]];
function underRoof(u, v, z) {
  if (z > 4.3 || u < -15.3 || v < -4.3 || v > 30.2 || u > 12.7) return 1;
  const d = Math.min(Math.max(11.3 - 0.0396 * (v - 24) - u, -0.3), Math.max(29.4 - v, -0.3), Math.max(v + 4, -0.3));
  return d > 4.4 || z > 4.25 - 0.56 * Math.max(d, 0) ? 1 : mix(0.3, 0.75, smooth(1.5, 4.4, d));
}
const ground = [0.96, 1, 1.13];
// Set for the hidden corner of a triangle that shows: it still needs a colour and a light.
let anyway = false;
// Returns null for what does not show, otherwise [layer, sun, colour ×3, light ×3].
function ofScene(M, K, x, y, z, nz, A, B) {
  const m = masq(x, y, z);
  if (!anyway && M === 6 && z < 3) return null;
  if (!anyway && ((M !== 3 && K === 0 && vide(x, y, z)) || debris(x, y, z) || m[0] > (M === 5 ? 0.75 : 0.24) || (m[1] > 0.5 && M > 3))) return null;
  if (TODAY) {
    // The paved ways are the only grey ground.
    const grey = M === 5 && (Math.max(...A) - Math.min(...A)) / Math.max(...A, 1e-3) < 0.195;
    return [M <= 0 ? LAYER.survey : grey ? LAYER.paving : LAYER.grain, SUN.full, ...A, ...B.map((b, k) => b * CIEL + FOND[k])];
  }
  const [u, v] = enUV(x, y);
  const laid = M <= 0 || M === 2;
  const gallery = u > -21.9 && u < -14.8 && v > -4 && v < 24 && z < 4.3;
  let [layer, a] = [LAYER.grain, A];
  if (M === 5 && preau(u, v)) {
    const t = Math.max(smooth(0.045, 0.07, A[2]), 1 - smooth(0.015, 0.04, A[1] - A[0]));
    a = [0.128, 0.185, 0.04].map((c, k) => mix(A[k], c, t));
  }
  if (gallery && u < -16.3 && u > -21.6 && z < -0.9 && (M === 5 || (M !== 1 && nz > 0.3))) [layer, a] = [LAYER.slabs, [1, 1, 1]];
  else if (laid) {
    layer = M === 2 || (u > -17 && u < -14.8 && v > -3 && v < 24 && z < 1) ? LAYER.ashlar : LAYER.rubble;
    a = z < 4.3 && u > -21.6 && u < 11.9 && v > -4.9 && v < 30.3 ? ground : [1, 1, 1];
  }
  const day = gallery && u < -15.6 ? B.map((b) => b * 2.1 + 0.06) : laid && u > 17.2 && v > -14 && v < 21 ? B.map((b) => b * 1.9 + 0.03) : B;
  const roof = underRoof(u, v, z);
  return [layer, SUN.full, ...a, ...day.map((b, k) => (b * CIEL + FOND[k]) * roof)];
}
const CLOTHS = {
  18: [0.62, 0.58, 0.49], 19: [0.3, 0.045, 0.035], 20: [0.42, 0.3, 0.13], 21: [0.37, 0.2, 0.08], 22: [0.125, 0.195, 0.055], 23: [0.1, 0.062, 0.038],
  24: [0.62, 0.53, 0.36], 26: [0.42, 0.29, 0.1], 27: [0.075, 0.12, 0.22], 28: [0.35, 0.28, 0.19],
};
const FRUITS = [[0.36, 0.07, 0.03], [0.42, 0.22, 0.07], [0.34, 0.33, 0.08]];
const CHURCH_LAYERS = { 3: LAYER.roof, 10: LAYER.plaster, 11: LAYER.rubble, 12: LAYER.ashlar, 13: LAYER.tiles, 14: LAYER.panes, 15: LAYER.oak, 17: LAYER.slabs };
function ofChurch(M, x, y, z, nz, B) {
  const [u, v] = enUV(x, y);
  if (!anyway && M === 11 && z < 0 && u > -15.05 && u < 11.3 && v > 26 && v < 29.68) return null;
  if (M === 14) return [LAYER.panes, SUN.none, 1, 1, 1, 0.15, 0.15, 0.15];
  if (M === 25) return [LAYER.cloth, SUN.flame, 1, 0.55, 0.2, 2.2, 2.2, 2.2];
  if (M === 16 && z > 22.2 && z < 23.9 && (u - 16.8) ** 2 + (v - 35.62) ** 2 < 0.42) M = 26;
  let layer = CHURCH_LAYERS[M] ?? LAYER.cloth;
  if (layer === LAYER.plaster && Math.abs(nz) > 0.4) layer = LAYER.vault;
  let a = layer !== LAYER.cloth ? [1, 1, 1] : CLOTHS[M] ?? (M === 29 ? FRUITS[Math.abs(Math.floor(u * 9) * 7 + Math.floor(v * 9) * 3 + Math.floor(z * 9)) % 3] : M > 17 ? [0.15, 0.075, 0.038] : [0.02, 0.02, 0.02]);
  const inside = M === 10 || M === 13 || ((M === 12 || M === 15) && B[1] < (v < 20 ? 0.03 : 0.13)) || (M > 17 && B[1] < 0.3);
  const sheltered = (M === 11 || M === 12) && z < 4.3 && ((v > 29.3 && v < 30.3 && u < 11.8) || (u > 11.25 && u < 11.9 && v > 20) || (v > 27 && v < 28.6 && u > 8.5 && u < 11.4 && z < -0.2));
  const dayroom = u > 5 && u < 13.5 && v > -12.8 && v < -4.3 && z < 1.6;
  const chapter = u > 12.3 && u < 23.5 && v > 4 && v < 14.7 && z < 2;
  const grey = (light) => light[0] * 0.33 + light[1] * 0.45 + light[2] * 0.22;
  let I = B;
  if (chapter) {
    I = [3.4, 3.6, 4.1].map((c) => grey(B) * c + 0.03);
    a = a.map((c, k) => c * [0.92, 1, 1.16][k]);
  }
  const room = dayroom || (z < 1.47 && v > -13.8 && v < 28.5 && u > -29.1 - 0.0235 * (v + 11) && u < -21.2);
  const corner = u > -21.6 && u < -15 && v > 22.3 && v < 29.44 && z < 6;
  const bells = z > 20.4 && z < 25.6 && Math.hypot(u - 16.8, v - 35.62) < 5;
  if ((M === 11 || M === 12) && !room && !corner && z < 4.3 && u > -15.5 && u < 11.9 && v > -4.9 && v < 30.3) a = a.map((c, k) => c * ground[k]);
  const sun = dayroom && z > 1.1 ? SUN.none : SUN.full;
  if (room) return [layer, sun, ...a, ...I.map((c, k) => (c * CIEL + FOND[k] * 0.12) * [1.08, 1, 0.88][k])];
  if (corner) return [layer, sun, ...a, ...I.map((c, k) => c * CIEL + FOND[k])];
  if (bells) return [layer, sun, ...a, ...I.map((c, k) => (c * 1.5 + 0.12) * [1.5, 1.4, 1.25][k])];
  if (sheltered) return [layer, sun, ...a, ...I.map((c, k) => (mix(c, grey(I) * [0.97, 1.02, 0.93][k], 0.85) * CIEL + FOND[k]) * underRoof(u, v, z))];
  if (inside) return [layer, SUN.inside, ...a, ...I.map((c, k) => c * [1.09, 1.01, 0.89][k])];
  return [layer, sun, ...a, ...I.map((c, k) => c * CIEL + FOND[k])];
}

// ---- Gathering. A vertex: x, y, z, normal ×3, material (100 more for the rebuilt parts), kept on ×1, colour ×3, light ×3.
const RAW = 14;
class Soup {
  constructor(judge) {
    this.judge = judge;
    this.vertices = new Float32Array(1 << 24);
    this.count = 0;
    this.known = new Uint8Array(1 << 20);
    this.indices = [];
  }

  add(vertex) {
    if ((this.count + 1) * RAW > this.vertices.length) {
      const wider = new Float32Array(this.vertices.length * 2);
      wider.set(this.vertices);
      this.vertices = wider;
    }
    this.vertices.set(vertex, this.count * RAW);
    return this.count++;
  }

  get(i) {
    return this.vertices.subarray(i * RAW, (i + 1) * RAW);
  }

  // The point between two others, made once.
  middle(i, j) {
    const key = i < j ? i * 2 ** 26 + j : j * 2 ** 26 + i;
    let found = this.middles.get(key);
    if (found === undefined) {
      const [a, b] = [Float32Array.from(this.get(i)), this.get(j)];
      for (let k = 0; k < RAW; k++) if (k < 6 || k > 7) a[k] = (a[k] + b[k]) / 2;
      found = this.add(a);
      this.middles.set(key, found);
    }
    return found;
  }

  shows(i, like) {
    const p = this.get(i);
    const [material, stays] = [this.vertices[like * RAW + 6], this.vertices[like * RAW + 7]];
    return this.judge(material, stays, p) !== null;
  }

  // Cuts away what is hidden, down to small triangles along the edge.
  cut(triangles) {
    this.middles = new Map();
    const visit = (a, b, c) => {
      const [p, q, r] = [a, b, c].map((i) => Float64Array.from(this.get(i).subarray(0, 3)));
      const side = (s, t) => Math.hypot(s[0] - t[0], s[1] - t[1], s[2] - t[2]);
      const longest = Math.max(side(p, q), side(q, r), side(r, p));
      const seen = [a, b, c].map((i) => this.shows(i, c));
      const all = seen.every(Boolean);
      if (longest < FINEST) {
        if (seen.filter(Boolean).length > 1) this.indices.push(a, b, c);
        return;
      }
      // A big triangle may have a hole in its middle: it is looked at every metre or so.
      if (longest < 1.2 && (all || !seen.some(Boolean))) {
        if (all) this.indices.push(a, b, c);
        return;
      }
      const [d, e, f] = [this.middle(a, b), this.middle(b, c), this.middle(c, a)];
      const inner = [d, e, f].map((i) => this.shows(i, c));
      if (longest < 2.4 && all && inner.every(Boolean)) {
        this.indices.push(a, b, c);
        return;
      }
      if (longest < 2.4 && !seen.some(Boolean) && !inner.some(Boolean)) return;
      visit(a, d, f);
      visit(d, b, e);
      visit(f, e, c);
      visit(d, e, f);
    };
    for (let i = 0; i < triangles.length; i += 3) visit(triangles[i], triangles[i + 1], triangles[i + 2]);
  }
}

function decode(data, count, stride, [start, length], way = 'decodeVertexBuffer') {
  const out = new Uint8Array(count * stride);
  MeshoptDecoder[way](out, count, stride, data.subarray(start, start + length));
  return out;
}
const scene = json('scene.json');
const sceneData = bytes('scene.bin');
function readScene(soup, part, low, size) {
  const raw = decode(sceneData, part.v, 16, part.vb);
  const shorts = new Uint16Array(raw.buffer);
  const signed = new Int8Array(raw.buffer);
  const first = soup.count;
  for (let i = 0; i < part.v; i++) {
    let M = raw[i * 16 + 9];
    const stays = Number(M === 8 || M === 9);
    if (stays) M -= 7;
    if (M > 9) M = 0;
    soup.add([
      ...[0, 1, 2].map((k) => low[k] + (shorts[i * 8 + k] / 65535) * size[k]), ...[6, 7, 8].map((k) => signed[i * 16 + k] / 127), M, stays,
      ...[10, 11, 12].map((k) => (raw[i * 16 + k] / 255) ** 2), ...[13, 14, 15].map((k) => 2 * (raw[i * 16 + k] / 255) ** 2),
    ]);
  }
  return new Uint32Array(decode(sceneData, part.i, 4, part.ib, 'decodeIndexBuffer').buffer).map((i) => i + first);
}
const judge = (material, stays, p) => (material >= 100 ? ofChurch(material - 100, p[0], p[1], p[2], p[5], p.subarray(11, 14))
  : ofScene(material, stays, p[0], p[1], p[2], p[5], p.subarray(8, 11), p.subarray(11, 14)));

const soup = new Soup(judge);
// The survey comes in slabs that meet edge to edge. Where two of them do, nothing may move: a crack would open between them.
const spotOf = (p) => [0, 1, 2].map((k) => Math.round(p[k] * 1000)).join();
const seams = new Set();
{
  const MEET = 0.04;
  const edges = new Map();
  const square = (p) => [0, 1, 2].map((k) => Math.floor(p[k] / MEET));
  scene.parts.forEach((part, slab) => {
    if (part.n === 'far' || part.n.startsWith('verre')) return;
    const from = soup.indices.length;
    soup.cut(readScene(soup, part, scene.LO, scene.SP));
    if (!TODAY) return;
    const sides = new Map();
    const names = new Map();
    const at = [];
    const name = (i) => {
      const spot = spotOf(soup.get(i));
      if (!names.has(spot)) { names.set(spot, at.length); at.push([...soup.get(i).subarray(0, 3)]); }
      return names.get(spot);
    };
    for (let i = from; i < soup.indices.length; i += 3) {
      const corners = [0, 1, 2].map((k) => name(soup.indices[i + k]));
      corners.forEach((a, k) => {
        const b = corners[(k + 1) % 3];
        const side = a < b ? a * 2 ** 26 + b : b * 2 ** 26 + a;
        sides.set(side, (sides.get(side) ?? 0) + 1);
      });
    }
    const open = new Set();
    for (const [side, times] of sides) if (times === 1) open.add(Math.floor(side / 2 ** 26)).add(side % 2 ** 26);
    for (const i of open) {
      const key = square(at[i]).join();
      if (!edges.has(key)) edges.set(key, []);
      edges.get(key).push([slab, at[i]]);
    }
  });
  for (const list of edges.values()) for (const [slab, p] of list) {
    const [x, y, z] = square(p);
    search: for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let c = -1; c < 2; c++) {
      for (const [other, q] of edges.get([x + a, y + b, z + c].join()) ?? []) {
        if (other === slab || Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]) > MEET) continue;
        seams.add(spotOf(p));
        break search;
      }
    }
  }
  console.log('seams', seams.size);
}

// Today's ground, as color.js builds it.
const GROUND = { width: 500, depth: 475, x: -49.9, y: -39.9, step: 0.2, bytes: 9 };
const soil = bytes('ground.bin');
const soilView = new DataView(soil.buffer, soil.byteOffset);
const heights = Float32Array.from({ length: GROUND.width * GROUND.depth }, (_, k) => (soilView.getUint16(k * GROUND.bytes, true) / 65535) * 16 - 8);
{
  const first = soup.count;
  for (let j = 0, k = 0; j < GROUND.depth; j++) {
    for (let i = 0; i < GROUND.width; i++, k++) {
      const dx = (heights[k + (i < GROUND.width - 1 ? 1 : 0)] - heights[k - (i > 0 ? 1 : 0)]) / (2 * GROUND.step);
      const dy = (heights[j < GROUND.depth - 1 ? k + GROUND.width : k] - heights[j > 0 ? k - GROUND.width : k]) / (2 * GROUND.step);
      const length = Math.hypot(dx, dy, 1);
      const at = (c) => soil[k * GROUND.bytes + 2 + c] / 255;
      soup.add([GROUND.x + i * GROUND.step, GROUND.y + j * GROUND.step, heights[k], -dx / length, -dy / length, 1 / length, 5, 0, at(0) ** 2, at(1) ** 2, at(2) ** 2, 2 * at(3) ** 2, 2 * at(4) ** 2, 2 * at(5) ** 2]);
    }
  }
  const indices = [];
  for (let j = 0; j < GROUND.depth - 1; j++) for (let i = 0; i < GROUND.width - 1; i++) {
    const a = first + j * GROUND.width + i;
    indices.push(a, a + 1, a + GROUND.width + 1, a, a + GROUND.width + 1, a + GROUND.width);
  }
  soup.cut(indices);
}

// The rebuilt parts, all of them.
if (!TODAY) {
  const raw = decode(churchData, church.v, 16, [0, church.t[0]]);
  const shorts = new Uint16Array(raw.buffer);
  const signed = new Int8Array(raw.buffer);
  const first = soup.count;
  for (let i = 0; i < church.v; i++) {
    soup.add([...[0, 1, 2].map((k) => scene.LO[k] + (shorts[i * 8 + k] / 65535) * scene.SP[k]), ...[6, 7, 8].map((k) => signed[i * 16 + k] / 127), 100 + raw[i * 16 + 9], 0,
      0, 0, 0, ...[5, 6, 7].map((k) => 2 * (shorts[i * 8 + k] / 65535) ** 2)]);
  }
  const indices = new Uint32Array(decode(churchData, church.i, 4, [church.t[0], church.t[1]], 'decodeIndexBuffer').buffer).map((i) => i + first);
  soup.cut(indices);
}
console.log('gathered', soup.indices.length / 3);

// ---- Fewer triangles.
// A vertex, done: x, y, z, normal ×3, layer, sun, colour ×3, light ×3.
function finish(raw, indices, judged) {
  const used = new Map();
  const out = [];
  const list = new Uint32Array(indices.length);
  // The last corner of a triangle says what it is made of, as on the graphics card.
  for (let i = 0; i < indices.length; i += 3) {
    const like = indices[i + 2];
    for (let k = 0; k < 3; k++) {
      const at = indices[i + k];
      const material = raw[like * RAW + 6];
      const key = at * 256 + material;
      let found = used.get(key);
      if (found === undefined) {
        const p = raw.subarray(at * RAW, (at + 1) * RAW);
        anyway = true;
        const made = judged(material, raw[like * RAW + 7], p);
        anyway = false;
        found = out.length / RAW;
        out.push(p[0], p[1], p[2], p[3], p[4], p[5], ...made);
        used.set(key, found);
      }
      list[i + k] = found;
    }
  }
  return { vertices: Float32Array.from(out), indices: list };
}
// The same place told twice is one place: a surface can then be followed across the pieces it was cut in.
function weld({ vertices, indices }) {
  const seen = new Map();
  const kept = [];
  const names = new Uint32Array(vertices.length / RAW);
  for (let i = 0; i < names.length; i++) {
    const p = vertices.subarray(i * RAW, (i + 1) * RAW);
    const key = Array.from(p, (value, k) => Math.round(value * (k < 3 ? 1000 : k < 6 ? 12 : k < 8 ? 1 : 24))).join();
    let found = seen.get(key);
    if (found === undefined) {
      found = kept.length;
      kept.push(i);
      seen.set(key, found);
    }
    names[i] = found;
  }
  const out = new Float32Array(kept.length * RAW);
  kept.forEach((i, k) => out.set(vertices.subarray(i * RAW, (i + 1) * RAW), k * RAW));
  const list = [];
  for (let i = 0; i < indices.length; i += 3) {
    const [a, b, c] = [0, 1, 2].map((k) => names[indices[i + k]]);
    if (a !== b && b !== c && c !== a) list.push(a, b, c);
  }
  return { vertices: out, indices: Uint32Array.from(list) };
}
function simplify({ vertices, indices }, { triangles, error, care = 1 }, still = null, fixed = null) {
  const count = vertices.length / RAW;
  const positions = new Float32Array(count * 3);
  // What must not be smeared: the way it faces, what it is made of, its colour and its light.
  const looks = new Float32Array(count * 10);
  for (let i = 0; i < count; i++) {
    const p = vertices.subarray(i * RAW, (i + 1) * RAW);
    positions.set(p.subarray(0, 3), i * 3);
    looks.set([p[3], p[4], p[5], p[6], p[7], ...[8, 9, 10].map((k) => Math.sqrt(p[k])), Math.cbrt(p[12]), Math.cbrt(p[13])], i * 10);
  }
  // What lies almost flat on something else, the ways on the ground first, would sink into it.
  const kept = still ? Uint8Array.from({ length: count }, (_, i) => Number(still(i) || (vertices[i * RAW + 5] > 0.7 && vertices[i * RAW + 2] < 2 && [LAYER.grain, LAYER.paving].includes(vertices[i * RAW + 6])))) : fixed && Uint8Array.from({ length: count }, (_, i) => Number(fixed(vertices.subarray(i * RAW, i * RAW + 3))));
  const [list, moved] = MeshoptSimplifier.simplifyWithAttributes(indices, positions, 3, looks, 10, [0.12, 0.12, 0.12, 1, 1, 0.5, 0.5, 0.5, 0.35, 0.15].map((weight, k) => weight * (k < 3 ? 2 - care : care)), kept, triangles * 3, error, ['ErrorAbsolute', 'Prune']);
  if (!still) console.log('simplified', indices.length / 3, '->', list.length / 3, 'moved', moved);
  return { vertices, indices: list };
}

// ---- Packing.
const packed = [];
let at = 0;
function store(data) {
  const place = [at, data.length];
  const padded = new Uint8Array(Math.ceil(data.length / 4) * 4);
  padded.set(data);
  packed.push(padded);
  at += padded.length;
  return place;
}
function storeMesh(raw, stride, indices) {
  const count = raw.length / stride;
  const list = Uint32Array.from(indices);
  const [remap, unique] = MeshoptEncoder.reorderMesh(list, true, true);
  const ordered = new Uint8Array(unique * stride);
  for (let i = 0; i < count; i++) if (remap[i] !== 0xffffffff) ordered.set(raw.subarray(i * stride, (i + 1) * stride), remap[i] * stride);
  return { v: unique, i: list.length, vb: store(MeshoptEncoder.encodeVertexBuffer(ordered, unique, stride)), ib: store(MeshoptEncoder.encodeIndexBuffer(new Uint8Array(list.buffer), list.length, 4)) };
}
// Each triangle is given the plane its stones are laid along: facing east, facing north, or lying flat.
function cellOf(cell, a, b, c) {
  const [u, v] = enUV((a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3);
  return `${Math.floor(u / cell)},${Math.floor(v / cell)}`;
}
// Each cell on its own, what it shares with the next one left alone: a cell seen from afar stands next to one seen from close by,
// and holes would open between the two.
function simplifyCells({ vertices, indices }, cell, wanted) {
  const at = (i) => vertices.subarray(i * RAW, i * RAW + 3);
  const spot = (i) => Array.from(at(i), (x) => Math.round(x * 1000)).join();
  const pieces = new Map();
  const owners = new Map();
  for (let i = 0; i < indices.length; i += 3) {
    const corners = [...indices.subarray(i, i + 3)];
    const name = cellOf(cell, ...corners.map(at));
    if (!pieces.has(name)) pieces.set(name, []);
    pieces.get(name).push(...corners);
    for (const corner of corners) {
      const key = spot(corner);
      owners.set(key, (owners.get(key) ?? name) === name ? name : null);
    }
  }
  const all = [];
  const cells = [];
  for (const [name, list] of pieces) {
    const names = [...new Set(list)];
    const place = new Map(names.map((i, k) => [i, k]));
    const own = new Float32Array(names.length * RAW);
    names.forEach((i, k) => own.set(vertices.subarray(i * RAW, (i + 1) * RAW), k * RAW));
    const shared = names.map((i) => owners.get(spot(i)) === null);
    const made = simplify({ vertices: own, indices: Uint32Array.from(list, (i) => place.get(i)) }, wanted, (k) => shared[k]);
    for (const k of made.indices) all.push(names[k]);
    for (let k = 0; k < made.indices.length; k += 3) cells.push(name);
  }
  return { vertices, indices: Uint32Array.from(all), cells };
}
// cells: the cell of each triangle, where it is known already.
function pack({ vertices, indices, cells }, low, size, cell) {
  const groups = new Map();
  for (let i = 0; i < indices.length; i += 3) {
    const [a, b, c] = [0, 1, 2].map((k) => vertices.subarray(indices[i + k] * RAW, (indices[i + k] + 1) * RAW));
    const [d, e] = [b, c].map((p) => [p[0] - a[0], p[1] - a[1], p[2] - a[2]]);
    const n = [d[1] * e[2] - d[2] * e[1], d[2] * e[0] - d[0] * e[2], d[0] * e[1] - d[1] * e[0]];
    const [nu, nv] = enUV(n[0], n[1]).map(Math.abs);
    const flat = Math.abs(n[2]);
    const layer = c[6];
    const plane = flat > (layer === LAYER.roof ? 8 : 1) * Math.max(nu, nv) ? 2 : nu > nv ? 0 : 1;
    const name = cells?.[i / 3] ?? (cell ? cellOf(cell, a, b, c) : 'all');
    if (!groups.has(name)) groups.set(name, { solid: [], panes: [] });
    groups.get(name)[layer === LAYER.panes ? 'panes' : 'solid'].push([[0, 1, 2].map((k) => indices[i + k]), plane, layer, c[7]]);
  }
  const byte = (value) => Math.min(Math.max(Math.round(value), 0), 255);
  return [...groups].map(([name, { solid, panes }]) => {
    const made = new Map();
    const rows = [];
    const list = [...solid, ...panes].flatMap(([corners, plane, layer, sun]) => corners.map((i) => {
      const key = `${i},${plane},${layer},${sun}`;
      if (!made.has(key)) {
        made.set(key, rows.length);
        rows.push([i, plane, layer, sun]);
      }
      return made.get(key);
    }));
    const raw = new Uint8Array(rows.length * VERTEX);
    const view = new DataView(raw.buffer);
    const box = { lo: [1e9, 1e9, 1e9], hi: [-1e9, -1e9, -1e9] };
    rows.forEach(([i, plane, layer, sun], k) => {
      const p = vertices.subarray(i * RAW, (i + 1) * RAW);
      for (let c = 0; c < 3; c++) {
        view.setUint16(k * VERTEX + c * 2, Math.min(Math.max(Math.round(((p[c] - low[c]) / size[c]) * 65535), 0), 65535), true);
        view.setUint16(k * VERTEX + 6 + c * 2, Math.round(Math.sqrt(Math.min(p[11 + c] / TOP_LIGHT, 1)) * 65535), true);
        view.setInt8(k * VERTEX + 12 + c, Math.round(p[3 + c] * 127));
        raw[k * VERTEX + 16 + c] = byte(Math.sqrt(p[8 + c] / 2) * 255);
        box.lo[c] = Math.min(box.lo[c], p[c]);
        box.hi[c] = Math.max(box.hi[c], p[c]);
      }
      raw[k * VERTEX + 15] = layer;
      raw[k * VERTEX + 19] = plane * 4 + sun;
    });
    // The panes last: they let the sun through.
    const solidCount = solid.length * 3;
    return { ...storeOrdered(raw, list.slice(0, solidCount), list.slice(solidCount)), n: name, solid: solidCount, lo: box.lo.map((x) => +x.toFixed(2)), hi: box.hi.map((x) => +x.toFixed(2)) };
  });
}
// Indices kept in two runs, vertices in the order they are met.
function storeOrdered(raw, ...runs) {
  const order = new Map();
  const list = Uint32Array.from(runs.flat(), (i) => {
    if (!order.has(i)) order.set(i, order.size);
    return order.get(i);
  });
  const ordered = new Uint8Array(order.size * VERTEX);
  for (const [i, k] of order) ordered.set(raw.subarray(i * VERTEX, (i + 1) * VERTEX), k * VERTEX);
  return { v: order.size, i: list.length, vb: store(MeshoptEncoder.encodeVertexBuffer(ordered, order.size, VERTEX)), ib: store(MeshoptEncoder.encodeIndexBuffer(new Uint8Array(list.buffer), list.length, 4)) };
}

const near = simplify(weld(finish(soup.vertices, soup.indices, judge)), NEAR, null, TODAY ? (p) => seams.has(spotOf(p)) : null);
const parts = pack(near, scene.LO, scene.SP, CELL);
const coarse = pack(simplifyCells(near, CELL, COARSE), scene.LO, scene.SP, CELL);

const distant = new Soup(() => []);
const farIndices = readScene(distant, scene.parts.find(({ n }) => n === 'far'), scene.R0, scene.RS);
const plain = (material, stays, p) => [LAYER.grain, SUN.full, p[8], p[9], p[10], ...[11, 12, 13].map((k, c) => p[k] * CIEL + FOND[c])];
const far = pack(simplify(finish(distant.vertices, farIndices, plain), FAR), scene.R0, scene.RS, 0);

// ---- Leaves on the walls and in the bushes: those still there once all stands, put in their place.
const places = json('arbres-places.json');
const leafBytes = decode(sceneData, scene.leaves, 20, scene.leafb);
const leafShorts = new Uint16Array(leafBytes.buffer);
const leaves = [];
for (let i = 0; i < scene.leaves - (places.grimpe ?? 0); i++) {
  const spot = recule([0, 1, 2].map((k) => scene.LO[k] + (leafShorts[i * 10 + k] / 65535) * scene.SP[k]));
  if (!spot || cache(...spot) || vide(...spot)) continue;
  const one = leafBytes.slice(i * 20, (i + 1) * 20);
  const moved = spot.map((x, k) => ((x - scene.LO[k]) / scene.SP[k]) * 65535);
  if (moved.some((x) => x < 0 || x > 65535)) continue;
  new Uint16Array(one.buffer).set(moved.map(Math.round));
  leaves.push(one);
}
const leafPack = new Uint8Array(leaves.length * 20);
leaves.forEach((one, i) => leafPack.set(one, i * 20));
console.log('leaves', leaves.length);

// ---- Trees: near, then far, with fewer and larger leaves.
const TREES = [{ wood: 0.14, leaves: 0.34, larger: 1.55 }, { wood: 0.03, leaves: 0.09, larger: 2.7 }];
const kinds = json('arbres.json');
const treeData = bytes('arbres.bin');
const trees = {};
for (const [name, plan] of Object.entries(kinds)) {
  const stands = (places.arbres[name] ?? []).map(([x, y, z, ...then]) => (TODAY ? [x, y, z, ...then.slice(3)] : then)).filter(([x, y, z]) => z > -50 && !cache(x, y, z + 0.5)).map(([x, y, z, wide, tall, turn]) => [x, y, z, turn, wide, tall]);
  if (!stands.length) continue;
  const raw = decode(treeData, plan.v, 16, plan.vb);
  const index = new Uint32Array(decode(treeData, plan.i, 4, plan.ib, 'decodeIndexBuffer').buffer);
  const shorts = new Uint16Array(raw.buffer);
  const positions = Float32Array.from({ length: plan.v * 3 }, (_, i) => shorts[Math.floor(i / 3) * 8 + (i % 3)] / 65535);
  const levels = TREES.map(({ wood, leaves: share, larger }) => {
    const [trunk] = MeshoptSimplifier.simplifySloppy(index.slice(0, plan.wood), positions, 3, null, Math.floor((plan.wood * wood) / 3) * 3, 0.2);
    const rows = [];
    const list = [];
    const total = (plan.i - plan.wood) / 6;
    const kept = Math.ceil(total * share);
    for (let k = 0; k < kept; k++) {
      const leaf = [...new Set(index.subarray(plan.wood + k * 6, plan.wood + k * 6 + 6))].sort((a, b) => a - b);
      const middle = [0, 1, 2].map((c) => leaf.reduce((sum, i) => sum + shorts[i * 8 + c], 0) / leaf.length);
      const first = rows.length;
      for (const i of leaf) {
        const one = raw.slice(i * 16, (i + 1) * 16);
        const spot = new Uint16Array(one.buffer);
        for (let c = 0; c < 3; c++) spot[c] = Math.min(Math.max(middle[c] + (spot[c] - middle[c]) * larger, 0), 65535);
        rows.push(one);
      }
      for (let q = 0; q < 6; q++) list.push(first + leaf.indexOf(index[plan.wood + k * 6 + q]));
    }
    const names = new Map();
    for (const i of trunk) {
      if (!names.has(i)) {
        names.set(i, rows.length);
        rows.push(raw.slice(i * 16, (i + 1) * 16));
      }
      list.push(names.get(i));
    }
    const all = new Uint8Array(rows.length * 16);
    rows.forEach((one, i) => all.set(one, i * 16));
    const indices = Uint32Array.from(list);
    return { v: rows.length, i: indices.length, vb: store(MeshoptEncoder.encodeVertexBuffer(all, rows.length, 16)), ib: store(MeshoptEncoder.encodeIndexBuffer(new Uint8Array(indices.buffer), indices.length, 4)) };
  });
  console.log(name, stands.length, levels.map(({ i }) => i / 3));
  trees[name] = { lo: plan.lo, sp: plan.sp, leaf: plan.leaf, levels, stands: stands.map((one) => one.map((x) => +x.toFixed(3))) };
}

// ---- The rooms dressed with photographs, with fewer triangles.
const openRooms = rooms.filter(({ f, avec, aujourdhui }) => OPEN.includes(f) || (OPEN.includes(avec) && (TODAY || !aujourdhui))).map((plan) => {
  const data = bytes(`${plan.f}.bin`);
  const raw = decode(data, plan.v, 12, [0, plan.t[0]]);
  const index = new Uint32Array(decode(data, plan.i, 4, [plan.t[0], plan.t[1]], 'decodeIndexBuffer').buffer);
  const shorts = new Uint16Array(raw.buffer);
  const positions = Float32Array.from({ length: plan.v * 3 }, (_, i) => (shorts[Math.floor(i / 3) * 6 + (i % 3)] / 65535) * plan.sp[i % 3]);
  const looks = Float32Array.from({ length: plan.v * 2 }, (_, i) => shorts[Math.floor(i / 2) * 6 + 4 + (i % 2)] / 65535);
  const [list] = MeshoptSimplifier.simplifyWithAttributes(index, positions, 3, looks, 2, [1.5, 1.5], null, Math.min(ROOM.triangles * 3, plan.i), ROOM.error, ['ErrorAbsolute']);
  console.log(plan.f, index.length / 3, '->', list.length / 3);
  const { t, v, i, ...rest } = plan;
  return { ...rest, ...storeMesh(raw, 12, list) };
});

// ---- The ground, for the grass and the light: its height, then the light of the sky and what grows on it, or not.
const soilMap = new Uint8Array(GROUND.width * GROUND.depth * 4);
const heightMap = new Uint8Array(GROUND.width * GROUND.depth * 4);
for (let j = 0, k = 0; j < GROUND.depth; j++) {
  for (let i = 0; i < GROUND.width; i++, k++) {
    const [x, y] = [GROUND.x + i * GROUND.step, GROUND.y + j * GROUND.step];
    const [u, v] = enUV(x, y);
    const lawn = (u > -15.4 && u < 11 && v > -13.5 && v < 29) || u > 26 || v > 31.5 || u < -24 || v < -16.5;
    const hidden = cache(x, y, 0) || vide(x, y, -1.9);
    soilMap.set([...soil.subarray(k * GROUND.bytes + 5, k * GROUND.bytes + 8), hidden ? 255 : lawn ? Math.min(soil[k * GROUND.bytes + 8], 250) : 250], k * 4);
    heightMap.set(soil.subarray(k * GROUND.bytes, k * GROUND.bytes + 2), k * 4);
  }
}
const grid = (map) => store(MeshoptEncoder.encodeVertexBuffer(map, map.length / 4, 4));

// ---- Where one can walk today, as pipeline/life/walk.py does for the rebuilt abbey: from the garth, step by step, on whatever lies
// about flat, as long as nothing stands in the way of the body.
const WALK = { west: -50, south: -45, step: 0.1, wide: 940, deep: 960, low: -3.5, scale: 0.05 };
// How high a step may be, what of the body meets a wall, and how wide it is, in metres.
const BODY = { step: 0.32, from: 0.45, to: 1.75, round: 0.2 };
const GRASS_UNDER = 4;
const STONE_UNDER = 0;
const STOREYS = [['garth', 'refectoire_moines', 'tour_garde'], ['galerie_etage', 'tour_abbe'], ['tour_sommet']];
function walkMap() {
  const { west, south, step, wide, deep, low, scale } = WALK;
  const levels = 256;
  const solid = new Uint8Array((wide * deep * levels) / 8);
  const flat = new Uint8Array((wide * deep * levels) / 8);
  const mark = (map, bit) => { map[bit >> 3] |= 1 << (bit & 7); };
  const has = (map, bit) => (map[bit >> 3] >> (bit & 7)) & 1;
  // Triangles given along the abbey's axes, looked at every 6 cm.
  const lay = (a, b, c) => {
    const [d, e] = [b, c].map((p) => p.map((x, k) => x - a[k]));
    const n = [d[1] * e[2] - d[2] * e[1], d[2] * e[0] - d[0] * e[2], d[0] * e[1] - d[1] * e[0]];
    const lies = Math.abs(n[2]) > 0.7 * Math.hypot(...n);
    const count = Math.max(1, Math.ceil(Math.max(Math.hypot(...d), Math.hypot(...e), Math.hypot(...d.map((x, k) => x - e[k]))) / 0.06));
    for (let p = 0; p <= count; p++) for (let q = 0; q <= count - p; q++) {
      const [u, v, z] = a.map((x, k) => x + (d[k] * p + e[k] * q) / count);
      const [i, j, h] = [Math.floor((u - west) / step), Math.floor((v - south) / step), Math.round((z - low) / scale)];
      if (i < 0 || j < 0 || h < 0 || i >= wide || j >= deep || h >= levels) continue;
      const bit = (j * wide + i) * levels + h;
      mark(solid, bit);
      if (lies) mark(flat, bit);
    }
  };
  const corner = (i) => { const p = soup.get(i); return [...enUV(p[0], p[1]), p[2]]; };
  for (let i = 0; i < soup.indices.length; i += 3) lay(...soup.indices.slice(i, i + 3).map(corner));
  for (const room of rooms.filter(({ f, avec }) => OPEN.includes(f) || OPEN.includes(avec))) {
    const data = bytes(`${room.f}.bin`);
    const shorts = new Uint16Array(decode(data, room.v, 12, [0, room.t[0]]).buffer);
    const index = new Uint32Array(decode(data, room.i, 4, [room.t[0], room.t[1]], 'decodeIndexBuffer').buffer);
    const spot = (i) => [0, 1, 2].map((k) => room.lo[k] + (shorts[i * 6 + k] / 65535) * room.sp[k]);
    for (let i = 0; i < index.length; i += 3) lay(spot(index[i]), spot(index[i + 1]), spot(index[i + 2]));
  }
  // The level of the floor where one can stand coming from another level, or -1.
  const [up, from, to] = [BODY.step, BODY.from, BODY.to].map((x) => Math.round(x / scale));
  const stand = (cell, level) => {
    for (let h = Math.min(level + up, levels - 1); h >= Math.max(level - up, 0); h--) {
      if (!has(flat, cell * levels + h)) continue;
      for (let k = h + from; k <= Math.min(h + to, levels - 1); k++) if (has(solid, cell * levels + k)) return -1;
      return h;
    }
    return -1;
  };
  const cellAt = (u, v) => Math.floor((v - south) / step) * wide + Math.floor((u - west) / step);
  const reach = Math.round(BODY.round / step);
  const indoors = rooms.filter(({ f }) => OPEN.includes(f)).map(({ lo, sp }) => [lo[0], lo[1], lo[0] + sp[0], lo[1] + sp[1]]);
  const { places, chains } = JSON.parse(readFileSync(new URL('../tour.json', folder)));
  // From the garth, and from where the tour stands in what no way leads to: a closed room, or upstairs.
  const storeys = STOREYS.map((starts) => {
    const reached = new Int16Array(wide * deep).fill(-1);
    for (const name of starts) {
      const place = places.find(({ id }) => id === name);
      const [x, y, eye] = place ? chains[place.ground ?? place.chain][place.from] : [];
      const start = place ? cellAt(...enUV(x, y)) : cellAt(-1.2, 9.4);
      const level = Math.round(((place ? eye - 1.6 : -1.7) - low) / scale);
      const found = [0, 4, -4, 8, -8, 12, -12].map((more) => stand(start, level + more)).find((h) => h >= 0);
      if (found === undefined) throw new Error(`nowhere to stand: ${name}`);
      if (reached[start] >= 0) continue;
      reached[start] = found;
      for (let next = [start]; next.length;) {
        const then = [];
        for (const cell of next) {
          const i = cell % wide;
          for (const [near, there] of [[cell - 1, i > 0], [cell + 1, i < wide - 1], [cell - wide, cell >= wide], [cell + wide, cell < wide * (deep - 1)]]) {
            if (!there || reached[near] >= 0) continue;
            const height = stand(near, reached[cell]);
            if (height < 0) continue;
            reached[near] = height;
            then.push(near);
          }
        }
        next = then;
      }
    }
    // Room for the shoulders.
    const cells = new Uint8Array(wide * deep);
    const under = new Uint8Array(wide * deep);
    let free = 0;
    for (let j = reach; j < deep - reach; j++) for (let i = reach; i < wide - reach; i++) {
      const cell = j * wide + i;
      let clear = reached[cell] >= 0;
      for (let q = -reach; clear && q <= reach; q++) for (let p = -reach; p <= reach; p++) if (p * p + q * q <= reach * reach && reached[cell + q * wide + p] < 0) clear = false;
      if (!clear) continue;
      free += 1;
      cells[cell] = 1 + reached[cell];
      const [u, v] = [west + (i + 0.5) * step, south + (j + 0.5) * step];
      const inside = indoors.some(([a, b, c, d]) => u > a && v > b && u < c && v < d);
      const lawn = (u > -15.4 && u < 11 && v > -13.5 && v < 29) || u > 26 || v > 31.5 || u < -24 || v < -16.5;
      // The ranks of steps.js: what is underfoot, and whether walls send the sound back.
      under[cell] = 1 + (inside ? STONE_UNDER + 8 : lawn ? GRASS_UNDER : STONE_UNDER);
    }
    console.log('walk', starts.join(' '), Math.round(free * step * step), 'm2');
    return [grid(cells), grid(under)];
  });
  return { ...WALK, sight: [], storeys };
}

const plan = {
  lo: scene.LO, sp: scene.SP, farLo: scene.R0, farSp: scene.RS, parts, coarse, far, trees, rooms: openRooms,
  leaves: leaves.length, leafb: store(MeshoptEncoder.encodeVertexBuffer(leafPack, leaves.length, 20)),
  soil: grid(soilMap), heights: grid(heightMap), ...(TODAY ? { walk: walkMap() } : { corner: church.g.slice(0, 2), floor: grid(floorMap) }),
};
writeFileSync(new URL(`${NAME}.bin`, folder), Buffer.concat(packed));
writeFileSync(new URL(`${NAME}.json`, folder), JSON.stringify(plan));
console.log(NAME, at, 'parts', parts.length, 'triangles', parts.reduce((sum, { i }) => sum + i / 3, 0), 'coarse', coarse.length, coarse.reduce((sum, { i }) => sum + i / 3, 0));
