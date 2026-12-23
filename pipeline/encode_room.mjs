// Packs the model of a room for the page: node pipeline/encode_room.mjs <folder> <file> <plan.json>
// The folder holds v.bin (u16 position ×3, padding, u16 place in the picture ×2, 12 bytes each) and i.bin (u32).
import { readFileSync, writeFileSync } from 'node:fs';
import { MeshoptEncoder } from '../app/node_modules/meshoptimizer/meshopt_encoder.js';

const VERTEX_BYTES = 12;
const [folder, file, planFile] = process.argv.slice(2);
const model = new URL('../app/src/color/', import.meta.url).pathname;
await MeshoptEncoder.ready;
const old = new Uint8Array(readFileSync(`${folder}/v.bin`));
const indices = new Uint32Array(new Uint8Array(readFileSync(`${folder}/i.bin`)).buffer);
// In the order the graphics card likes, which also packs better.
const [remap, count] = MeshoptEncoder.reorderMesh(indices, true, true);
const vertices = new Uint8Array(count * VERTEX_BYTES);
for (let i = 0; i < old.length / VERTEX_BYTES; i++) {
  if (remap[i] !== 0xffffffff) vertices.set(old.subarray(i * VERTEX_BYTES, (i + 1) * VERTEX_BYTES), remap[i] * VERTEX_BYTES);
}
const v = MeshoptEncoder.encodeVertexBuffer(vertices, count, VERTEX_BYTES);
const i = MeshoptEncoder.encodeIndexBuffer(new Uint8Array(indices.buffer), indices.length, 4);
writeFileSync(`${model}${file}.bin`, Buffer.concat([v, i]));
const plan = { ...JSON.parse(readFileSync(planFile)), f: file, v: count, i: indices.length, t: [v.length, i.length] };
const index = JSON.parse(readFileSync(`${model}salles.json`)).filter(({ f }) => f !== file);
writeFileSync(`${model}salles.json`, `${JSON.stringify([...index, plan])}`);
console.log(file, count, 'vertices', indices.length / 3, 'triangles', v.length + i.length, 'bytes');
