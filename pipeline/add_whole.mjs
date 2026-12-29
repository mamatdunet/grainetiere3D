// The abbey as a whole, drawn for itself rather than over the ruins (see whole/), for when all of it stands:
//   node pipeline/add_whole.mjs <folder>
// The folder comes from whole/light.py. Writes abbaye.bin and abbaye.json: the new pieces, the tiles one by one, the rooms. In eglise.bin, what
// those pieces take the place of comes first in each part, to be passed over, and what was only drawn with everything is taken out.
import fs from 'node:fs';
import { createRequire } from 'node:module';

const root = new URL('../app/', import.meta.url);
const { MeshoptDecoder, MeshoptEncoder } = createRequire(root)('meshoptimizer');
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const file = (name) => new URL(`src/color/${name}`, root);
const folder = process.argv[2];
const VERTEX_BYTES = 16;
const TILE_BYTES = 12;
const read = (name) => new Uint8Array(fs.readFileSync(`${folder}/${name}`));
const made = JSON.parse(fs.readFileSync(`${folder}/n.json`));
const pack = (vertices, stride) => MeshoptEncoder.encodeVertexBuffer(vertices, vertices.length / stride, stride);

const vertices = read('v.bin');
const indices = new Uint32Array(read('i.bin').buffer);
const tiles = read('tiles.bin');
const packed = [pack(vertices, VERTEX_BYTES), MeshoptEncoder.encodeIndexBuffer(new Uint8Array(indices.buffer), indices.length, 4), pack(tiles, TILE_BYTES)];
fs.writeFileSync(file('abbaye.bin'), Buffer.concat(packed));
const { parts, blocks, rooms, foot } = made;
fs.writeFileSync(file('abbaye.json'), JSON.stringify({ v: vertices.length / VERTEX_BYTES, i: indices.length, tiles: tiles.length / TILE_BYTES, t: packed.map(({ length }) => length), parts, blocks, rooms, foot }));

// eglise.bin
const plan = JSON.parse(fs.readFileSync(file('eglise.json')));
if (!plan.whole) {
  const data = new Uint8Array(fs.readFileSync(file('eglise.bin')));
  const [vertexBytes, indexBytes] = plan.t;
  const old = new Uint8Array(plan.v * VERTEX_BYTES);
  const order = new Uint32Array(plan.i);
  MeshoptDecoder.decodeVertexBuffer(old, plan.v, VERTEX_BYTES, data.subarray(0, vertexBytes));
  MeshoptDecoder.decodeIndexBuffer(new Uint8Array(order.buffer), plan.i, 4, data.subarray(vertexBytes, vertexBytes + indexBytes));
  const next = [];
  const kept = {};
  for (const [name, [from, count, opaque]] of Object.entries(plan.parts)) {
    if (['heights', 'south', 'rooms'].includes(name)) continue;
    const gone = new Set(made.gone[name] ?? []);
    if ([...gone].some((t) => t * 3 >= opaque)) throw new Error(`${name}: a window goes`);
    const start = next.length;
    const triangles = Array.from({ length: count / 3 }, (_, t) => t);
    for (const t of [...triangles.filter((t) => gone.has(t)), ...triangles.filter((t) => !gone.has(t))]) next.push(...order.subarray(from + t * 3, from + t * 3 + 3));
    kept[name] = [start, count, opaque, gone.size * 3];
  }
  const rank = new Map();
  const again = Uint32Array.from(next, (i) => { if (!rank.has(i)) rank.set(i, rank.size); return rank.get(i); });
  const fewer = new Uint8Array(rank.size * VERTEX_BYTES);
  for (const [from, to] of rank) fewer.set(old.subarray(from * VERTEX_BYTES, (from + 1) * VERTEX_BYTES), to * VERTEX_BYTES);
  const v = pack(fewer, VERTEX_BYTES);
  const i = MeshoptEncoder.encodeIndexBuffer(new Uint8Array(again.buffer), again.length, 4);
  const rest = data.subarray(vertexBytes + indexBytes);
  fs.writeFileSync(file('eglise.bin'), Buffer.concat([v, i, rest]));
  fs.writeFileSync(file('eglise.json'), JSON.stringify({ ...plan, v: rank.size, i: again.length, parts: kept, t: [v.length, i.length, plan.t[2]], o: v.length + i.length + rest.length, drawn: undefined, rest: undefined, whole: 1 }));
}
for (const name of ['abbaye.bin', 'eglise.bin']) console.log(name, fs.statSync(file(name)).size);
