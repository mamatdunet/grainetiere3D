// Adds to the rebuilt abbey what this project draws (see walls/west.py and walls/links.py), after the church, the galleries and
// the refectory (see split_church.mjs):
//   node pipeline/add_rebuilt.mjs <folder>
// The two rooms of walls/rooms_then.py come after, on their own, and stay out when the rest is done again.
// The folder comes from walls/lightbake.py: v.bin (the 16 bytes of each vertex, as in eglise.bin), i.bin (u32, windows last
// in each part), and n.json: for each part, its first index, how many, and how many before the windows. Run again, it
// replaces them all.
import fs from 'node:fs';
import { createRequire } from 'node:module';

const root = new URL('../app/', import.meta.url);
const { MeshoptDecoder, MeshoptEncoder } = createRequire(root)('meshoptimizer');
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const file = (name) => new URL(`src/color/${name}`, root);
const VERTEX_BYTES = 16;
const folder = process.argv[2];

const plan = JSON.parse(fs.readFileSync(file('eglise.json')));
const data = new Uint8Array(fs.readFileSync(file('eglise.bin')));
const [vertexBytes, indexBytes] = plan.t;
const vertices = new Uint8Array(plan.v * VERTEX_BYTES);
const indices = new Uint32Array(plan.i);
MeshoptDecoder.decodeVertexBuffer(vertices, plan.v, VERTEX_BYTES, data.subarray(0, vertexBytes));
MeshoptDecoder.decodeIndexBuffer(new Uint8Array(indices.buffer), plan.i, 4, data.subarray(vertexBytes, vertexBytes + indexBytes));

const parts = JSON.parse(fs.readFileSync(`${folder}/n.json`));
// What was there before. The rooms (walls/rooms_then.py) are drawn once all the rest is there, and go after it.
const alone = Object.keys(parts).join() === 'rooms';
const count = alone ? plan.rest ?? plan.v : plan.drawn ?? plan.west?.v ?? plan.v;
const last = alone ? Object.keys(plan.parts).filter((name) => name !== 'rooms').at(-1) : 'refectory';
const start = plan.parts[last][0] + plan.parts[last][1];
const added = new Uint8Array(fs.readFileSync(`${folder}/v.bin`));
const walls = new Uint32Array(new Uint8Array(fs.readFileSync(`${folder}/i.bin`)).buffer);
// The low wall at the west end of the north gallery, where today's floor began (see split_church.mjs): the gallery goes on now.
const { LO, SP } = JSON.parse(fs.readFileSync(file('scene.json')));
const [COS, SIN] = [0.94552, 0.32556];
const words = new Uint16Array(vertices.buffer);
const along = (i) => {
  const [x, y, z] = [0, 1, 2].map((k) => LO[k] + (words[i * 8 + k] / 65535) * SP[k]);
  return [x * COS - y * SIN, x * SIN + y * COS, z];
};
const inWay = ([u, v, z]) => u > -15.3 && u < -14.95 && v > 25.65 && v < 29.6 && z < -0.9;
let taken = 0;
for (let i = plan.parts.galleries[0]; i < plan.parts.galleries[0] + plan.parts.galleries[1]; i += 3) {
  if (vertices[indices[i] * VERTEX_BYTES + 9] === 17) continue;
  if ([0, 1, 2].every((k) => inWay(along(indices[i + k])))) {
    indices[i + 1] = indices[i + 2] = indices[i];
    taken += 1;
  }
}
// The hatch to the kitchen, through the west wall of the refectory: walls/chaire.py makes both faces again round it (same choice as walls/hatch.py).
const HATCH = [[-21.3, -21.1, -9.62, -8.19], [-20.2, -20.1, -9.47, -8.1]];
for (let i = plan.parts.refectory[0]; i < plan.parts.refectory[0] + plan.parts.refectory[1]; i += 3) {
  const corners = [0, 1, 2].map((k) => along(indices[i + k]));
  if (HATCH.some(([u0, u1, v0, v1]) => corners.every(([u, v, z]) => u > u0 && u < u1 && v > v0 && v < v1 && z < -0.24))) {
    indices[i + 1] = indices[i + 2] = indices[i];
    taken += 1;
  }
}
console.log(taken, 'triangles taken out');
const allVertices = Buffer.concat([vertices.subarray(0, count * VERTEX_BYTES), added]);
const allIndices = Uint32Array.from([...indices.subarray(0, start), ...walls.map((i) => i + count)]);

const total = allVertices.length / VERTEX_BYTES;
const v = MeshoptEncoder.encodeVertexBuffer(new Uint8Array(allVertices), total, VERTEX_BYTES);
const i = MeshoptEncoder.encodeIndexBuffer(new Uint8Array(allIndices.buffer), allIndices.length, 4);
const rest = data.subarray(vertexBytes + indexBytes);
fs.writeFileSync(file('eglise.bin'), Buffer.concat([v, i, rest]));
const { church, galleries, refectory } = plan.parts;
if (!alone) plan.parts = { church, galleries, refectory };
for (const [name, [first, length, opaque]] of Object.entries(parts)) plan.parts[name] = [start + first, length, opaque];
Object.assign(plan, { v: total, i: allIndices.length, n: undefined, t: [v.length, i.length, plan.t[2]], o: v.length + i.length + rest.length, west: undefined, drawn: alone ? plan.drawn : count, rest: alone ? count : undefined });
fs.writeFileSync(file('eglise.json'), JSON.stringify(plan));
console.log(total, 'vertices', allIndices.length / 3, 'triangles', plan.o, 'bytes');
