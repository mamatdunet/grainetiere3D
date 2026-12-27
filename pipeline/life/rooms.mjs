// Unpacks the shapes of the rooms that have a model of their own, for walk.py: node rooms.mjs <out.f32>
// Nine numbers for each triangle, along the abbey's axes. Not the shop: the refectory takes its place;
// nor what is only of today (aujourdhui): walls/rooms_then.py draws what stands there instead.
import fs from 'node:fs';
import { createRequire } from 'node:module';

const root = new URL('../../app/', import.meta.url);
const { MeshoptDecoder } = createRequire(root)('meshoptimizer');
await MeshoptDecoder.ready;
const file = (name) => new URL(`src/color/${name}`, root);
const BYTES = 12;
const all = [];
for (const { f, avec, aujourdhui, lo, sp, v, i, t: [vertexBytes, indexBytes] } of JSON.parse(fs.readFileSync(file('salles.json')))) {
  if (aujourdhui || [f, avec].includes('boutique')) continue;
  const data = new Uint8Array(fs.readFileSync(file(`${f}.bin`)));
  const vertices = new Uint8Array(v * BYTES);
  const indices = new Uint32Array(i);
  MeshoptDecoder.decodeVertexBuffer(vertices, v, BYTES, data.subarray(0, vertexBytes));
  MeshoptDecoder.decodeIndexBuffer(new Uint8Array(indices.buffer), i, 4, data.subarray(vertexBytes, vertexBytes + indexBytes));
  const words = new Uint16Array(vertices.buffer);
  const out = new Float32Array(i * 3);
  indices.forEach((k, at) => { for (let axis = 0; axis < 3; axis++) out[at * 3 + axis] = lo[axis] + (words[k * BYTES / 2 + axis] / 65535) * sp[axis]; });
  all.push(Buffer.from(out.buffer));
}
fs.writeFileSync(process.argv[2], Buffer.concat(all));
