// The Projet 2030, drawn after the sketches of its architects (see projet/):
//   node pipeline/add_projet.mjs <folder>
// The folder comes from projet/light.py. Writes projet.bin and projet.json: the new buildings, then how much of its light each place of
// today's abbey keeps under their roofs.
import fs from 'node:fs';
import { createRequire } from 'node:module';

const root = new URL('../app/', import.meta.url);
const { MeshoptEncoder } = createRequire(root)('meshoptimizer');
await MeshoptEncoder.ready;
const VERTEX_BYTES = 16;
const SHADE_BYTES = 4;
// How wide the eye opens in a place, from how bright it is there.
const exposureOf = (light) => Math.round(Math.min(Math.max(0.24 / light ** 0.6, 0.8), 6) * 100) / 100;
const folder = process.argv[2];
const file = (name) => new URL(`src/color/${name}`, root);
const read = (name) => new Uint8Array(fs.readFileSync(`${folder}/${name}`));
const { parts, light, shade } = JSON.parse(fs.readFileSync(`${folder}/n.json`));
const pack = (bytes, stride) => MeshoptEncoder.encodeVertexBuffer(bytes, bytes.length / stride, stride);

const vertices = read('v.bin');
const indices = new Uint32Array(read('i.bin').buffer);
const packed = [pack(vertices, VERTEX_BYTES), MeshoptEncoder.encodeIndexBuffer(new Uint8Array(indices.buffer), indices.length, 4), pack(read('shade.bin'), SHADE_BYTES)];
fs.writeFileSync(file('projet.bin'), Buffer.concat(packed));
fs.writeFileSync(file('projet.json'), JSON.stringify({
  v: vertices.length / VERTEX_BYTES, i: indices.length, t: packed.map(({ length }) => length), parts, shade,
  expo: Object.fromEntries(Object.entries(light).map(([name, value]) => [name, exposureOf(value)])),
}));
console.log('projet.bin', fs.statSync(file('projet.bin')).size);
