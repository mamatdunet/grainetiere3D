// Sorts the rebuilt abbey by building, so that the visit can raise only the one it tells of: the church, the galleries
// of the cloister, the great refectory. The model comes as one mesh of separate pieces, none shared by two buildings.
// In each building the windows stay last: they let the sun through.
// The floor of the galleries lies lower than today's ground, where the laser saw nothing. With the church away, a low wall
// is added between the two, along the edge of the ground that the galleries hide.
// Run once on the files as exported by the other project: node pipeline/split_church.mjs
import fs from 'node:fs';
import { createRequire } from 'node:module';

const root = new URL('../app/', import.meta.url);
const { MeshoptDecoder, MeshoptEncoder } = createRequire(root)('meshoptimizer');
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const file = (name) => new URL(`src/color/${name}`, root);

const VERTEX_BYTES = 16;
const [COS, SIN] = [0.94552, 0.32556];
const plan = JSON.parse(fs.readFileSync(file('eglise.json')));
if (plan.parts) throw new Error('already sorted');
const { LO, SP } = JSON.parse(fs.readFileSync(file('scene.json')));
const data = new Uint8Array(fs.readFileSync(file('eglise.bin')));
const [vertexBytes, indexBytes] = plan.t;
const vertices = new Uint8Array(plan.v * VERTEX_BYTES);
const indices = new Uint32Array(plan.i);
MeshoptDecoder.decodeVertexBuffer(vertices, plan.v, VERTEX_BYTES, data.subarray(0, vertexBytes));
MeshoptDecoder.decodeIndexBuffer(new Uint8Array(indices.buffer), plan.i, 4, data.subarray(vertexBytes, vertexBytes + indexBytes));
const words = new Uint16Array(vertices.buffer);

// Pieces: vertices joined by a triangle or standing at the same place.
const parent = Int32Array.from({ length: plan.v }, (_, i) => i);
const piece = (i) => {
  while (parent[i] !== i) i = parent[i] = parent[parent[i]];
  return i;
};
const places = new Map();
for (let i = 0; i < plan.v; i += 1) {
  const key = words.subarray(i * 8, i * 8 + 3).join();
  if (places.has(key)) parent[piece(i)] = piece(places.get(key));
  else places.set(key, i);
}
for (let i = 0; i < plan.i; i += 3) {
  parent[piece(indices[i])] = piece(indices[i + 1]);
  parent[piece(indices[i + 2])] = piece(indices[i + 1]);
}

// Extent of each piece along the abbey's own axes: u to the east, v to the north, z up.
const boxes = new Map();
for (let i = 0; i < plan.v; i += 1) {
  const [x, y, z] = [0, 1, 2].map((k) => LO[k] + (words[i * 8 + k] / 65535) * SP[k]);
  const at = [x * COS - y * SIN, x * SIN + y * COS, z];
  const id = piece(i);
  if (!boxes.has(id)) boxes.set(id, { low: [...at], high: [...at] });
  const { low, high } = boxes.get(id);
  at.forEach((value, k) => {
    low[k] = Math.min(low[k], value);
    high[k] = Math.max(high[k], value);
  });
}
function building({ low, high }) {
  if (low[1] > 29.5 || (low[1] > 19 && low[0] > 11.35) || high[1] > 30.5) return 'church';
  if (high[1] < -4.3 || low[1] < -10) return 'refectory';
  if (low[1] > -4.3 && high[1] < 30 && high[2] < 4.6) return 'galleries';
  throw new Error(`a piece of no known building: ${low} ${high}`);
}
const names = new Map([...boxes].map(([id, box]) => [id, building(box)]));

const sorted = { church: [[], []], galleries: [[], []], refectory: [[], []] };
for (let i = 0; i < plan.i; i += 3) sorted[names.get(piece(indices[i]))][Number(i >= plan.n)].push(...indices.subarray(i, i + 3));

// The grid of the mask, and today's ground, as color.js reads it.
const GRID = { width: 630, depth: 700, step: 0.1, west: -27.5, south: -16.5 };
const GROUND = { width: 500, depth: 475, x: -49.9, y: -39.9, step: 0.2, bytes: 9 };
const soil = fs.readFileSync(file('ground.bin'));
const ground = (u, v) => {
  const i = Math.round((u * COS + v * SIN - GROUND.x) / GROUND.step);
  const j = Math.round((-u * SIN + v * COS - GROUND.y) / GROUND.step);
  return (soil.readUInt16LE((j * GROUND.width + i) * GROUND.bytes) / 65535) * 16 - 8;
};

// The low wall. The same limits as in the shaders (see bat, in color-shaders.js).
const RUBBLE = 11;
const PAVING = 17;
const BOTTOM = -2.2;
const [west, south, columns, rows] = plan.g;
if (west !== GRID.west || south !== GRID.south) throw new Error('another grid');
const mask = data.subarray(vertexBytes + indexBytes + (2 * columns * rows) / 8 + GRID.width * GRID.depth);
const hidden = (x, y) => {
  const [u, v] = [GRID.west + (x + 0.5) * GRID.step, GRID.south + (y + 0.5) * GRID.step];
  const ours = !(v > 29.4 || (u > 11.4 && v > 20) || (v < -3.9 && u < 4.8));
  return ours && mask[2 * (y * GRID.width + x) + 1] > 127;
};
const inGarth = (x, y) => {
  const [u, v] = [GRID.west + x * GRID.step, GRID.south + y * GRID.step];
  return u > -15 && u < 8.6 && v > -0.6 && v < 26.4;
};
const paving = [];
for (let i = 0; i < plan.v; i += 1) if (vertices[i * VERTEX_BYTES + 9] === PAVING) paving.push(i);
const added = [];
const addVertex = (u, v, z, normal) => {
  const [x, y] = [u * COS + v * SIN, -u * SIN + v * COS];
  const place = [x, y, z].map((value, k) => Math.round(((value - LO[k]) / SP[k]) * 65535));
  const nearest = paving.reduce((best, i) => {
    const away = Math.hypot(words[i * 8] - place[0], words[i * 8 + 1] - place[1]);
    return away < best[0] ? [away, i] : best;
  }, [Infinity, 0])[1];
  const bytes = new Uint8Array(VERTEX_BYTES);
  const view = new DataView(bytes.buffer);
  place.forEach((value, k) => view.setUint16(k * 2, value, true));
  [normal[0] * COS + normal[1] * SIN, -normal[0] * SIN + normal[1] * COS, 0].forEach((value, k) => view.setInt8(6 + k, Math.round(value * 127)));
  bytes[9] = RUBBLE;
  bytes.set(vertices.subarray(nearest * VERTEX_BYTES + 10, nearest * VERTEX_BYTES + 16), 10);
  added.push(bytes);
  return plan.v + added.length - 1;
};
let metres = 0;
for (let y = 1; y < GRID.depth - 1; y += 1) {
  for (let x = 1; x < GRID.width - 1; x += 1) {
    if (!hidden(x, y)) continue;
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const [nx, ny] = [x + dx, y + dy];
      if (hidden(nx, ny) || inGarth(nx, ny)) continue;
      const height = ground(GRID.west + (nx + 0.5) * GRID.step, GRID.south + (ny + 0.5) * GRID.step);
      if (height < BOTTOM + 0.1) continue;
      const middle = [x + 0.5 + dx / 2, y + 0.5 + dy / 2];
      const ends = [-0.5, 0.5].map((side) => [GRID.west + (middle[0] + dy * side) * GRID.step, GRID.south + (middle[1] + dx * side) * GRID.step]);
      const [a, b] = ends.map(([u, v]) => addVertex(u, v, BOTTOM, [-dx, -dy]));
      const [c, d] = ends.map(([u, v]) => addVertex(u, v, height + 0.05, [-dx, -dy]));
      sorted.galleries[0].push(a, b, c, c, b, d);
      metres += GRID.step;
    }
  }
}
const allVertices = Buffer.concat([vertices, ...added]);
const count = plan.v + added.length;
const total = plan.i + (added.length / 4) * 6;

const parts = {};
let from = 0;
for (const [name, [walls, windows]] of Object.entries(sorted)) {
  parts[name] = [from, walls.length + windows.length, walls.length];
  from += walls.length + windows.length;
}
if (from !== total) throw new Error('triangles lost');
const packed = MeshoptEncoder.encodeIndexBuffer(new Uint8Array(Uint32Array.from(Object.values(sorted).flat(2)).buffer), total, 4);
const packedVertices = MeshoptEncoder.encodeVertexBuffer(allVertices, count, VERTEX_BYTES);
const rest = data.subarray(vertexBytes + indexBytes);
const out = Buffer.concat([packedVertices, packed, rest]);
fs.writeFileSync(file('eglise.bin'), out);
fs.writeFileSync(file('eglise.json'), JSON.stringify({ ...plan, v: count, i: total, t: [packedVertices.length, packed.length, rest.length], o: plan.o - data.length + out.length, parts }));
console.log(`${boxes.size} pieces, ${metres.toFixed(0)} m of low wall`, parts, `${data.length} -> ${out.length} bytes`);
