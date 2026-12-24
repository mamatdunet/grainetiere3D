// Adds the west range to the rebuilt abbey, after the church, the galleries and the refectory (see split_church.mjs):
//   node pipeline/add_west.mjs <folder>
// The folder holds v.bin (the 16 bytes of each vertex, as in eglise.bin) and i.bin (u32, windows last), and n.json: how
// many of these indices come before the windows. Run again, it replaces the range.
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

// What was there before the range.
const count = plan.west?.v ?? plan.v;
const start = plan.parts.west?.[0] ?? plan.i;
const added = new Uint8Array(fs.readFileSync(`${folder}/v.bin`));
const walls = new Uint32Array(new Uint8Array(fs.readFileSync(`${folder}/i.bin`)).buffer);
const opaque = JSON.parse(fs.readFileSync(`${folder}/n.json`));
const allVertices = Buffer.concat([vertices.subarray(0, count * VERTEX_BYTES), added]);
const allIndices = Uint32Array.from([...indices.subarray(0, start), ...walls.map((i) => i + count)]);

const total = allVertices.length / VERTEX_BYTES;
const v = MeshoptEncoder.encodeVertexBuffer(new Uint8Array(allVertices), total, VERTEX_BYTES);
const i = MeshoptEncoder.encodeIndexBuffer(new Uint8Array(allIndices.buffer), allIndices.length, 4);
const rest = data.subarray(vertexBytes + indexBytes);
fs.writeFileSync(file('eglise.bin'), Buffer.concat([v, i, rest]));
plan.parts.west = [start, walls.length, opaque];
Object.assign(plan, { v: total, i: allIndices.length, n: undefined, t: [v.length, i.length, plan.t[2]], o: v.length + i.length + rest.length, west: { v: count } });
fs.writeFileSync(file('eglise.json'), JSON.stringify(plan));
console.log(total, 'vertices', allIndices.length / 3, 'triangles', plan.o, 'bytes');
