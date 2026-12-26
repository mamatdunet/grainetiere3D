// The people of the rebuilt abbey, for the page: fewer triangles, near and far, packed with their places and their light.
//   node pipeline/life/pack.mjs <folder written by cast.py>      writes app/src/color/gens.{bin,json}
import fs from 'node:fs';
import { createRequire } from 'node:module';

const root = new URL('../../app/', import.meta.url);
const { MeshoptEncoder, MeshoptSimplifier } = createRequire(root)('meshoptimizer');
await Promise.all([MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const folder = process.argv[2];
const { cast, samples, lights } = JSON.parse(fs.readFileSync(`${folder}/cast.json`));
const FIELDS = 12; // position, normal, material, moving part, how much it moves (hair: its length), light left, place on the skins
const MATERIALS = 12;
const TRAITS = 3 + MATERIALS + 2;
const VERTEX_BYTES = 20;
const floats = (name) => new Float32Array(new Uint8Array(fs.readFileSync(name)).buffer);
const chunks = [];
let at = 0;
const keep = (bytes) => {
  chunks.push(bytes);
  at += bytes.length;
  return bytes.length;
};
const used = new Set(cast.flatMap(({ b, h }) => (h ? [b, h] : [b])));
const figures = {};
for (const name of [...used].sort()) {
  const isHead = name.startsWith('h_');
  const small = name === 'hen';
  const plan = { ...JSON.parse(fs.readFileSync(`${folder}/${name}.json`)) };
  plan.neck = plan.neck.map((x) => +x.toFixed(4));
  plan.lean = +plan.lean.toFixed(3);
  plan.shoulders = plan.shoulders.map((p) => p.map((x) => +x.toFixed(4)));
  Object.assign(plan, pack(`${name}.v`, `${name}.i`, isHead ? [8000, 900] : small ? [1500, 260] : [12000, 1500], isHead ? 0.5 : 0.25));
  if (fs.existsSync(`${folder}/${name}.hv`)) plan.hair = pack(`${name}.hv`, `${name}.hi`, [2600, 420], 0.1);
  figures[name] = plan;
  console.log(name, plan.l.map(([v, i]) => `${v}/${i / 3}`).join('  '), plan.hair?.l.map(([v, i]) => `${v}/${i / 3}`).join('  ') ?? '');
}

// One mesh, in as many levels as there are counts of triangles.
function pack(vertices, triangles, counts, hold) {
  const data = floats(`${folder}/${vertices}`);
  const indices = new Uint32Array(new Uint8Array(fs.readFileSync(`${folder}/${triangles}`)).buffer);
  const count = data.length / FIELDS;
  const positions = Float32Array.from({ length: count * 3 }, (_, i) => data[Math.floor(i / 3) * FIELDS + (i % 3)]);
  // Normals, materials and places on the skins hold edges and folds where they are.
  const traits = new Float32Array(count * TRAITS);
  for (let i = 0; i < count; i++) {
    for (let k = 0; k < 3; k++) traits[i * TRAITS + k] = data[i * FIELDS + 3 + k];
    traits[i * TRAITS + 3 + data[i * FIELDS + 6]] = 1;
    for (let k = 0; k < 2; k++) traits[i * TRAITS + 3 + MATERIALS + k] = data[i * FIELDS + 10 + k];
  }
  const levels = counts.map((most) => MeshoptSimplifier.simplifyWithAttributes(
    indices, positions, 3, traits, TRAITS, [0.35, 0.35, 0.35, ...Array(MATERIALS).fill(hold), 1, 1], null, Math.min(most * 3, indices.length), 0.2)[0]);
  const lo = [Infinity, Infinity, Infinity];
  const hi = lo.map((x) => -x);
  for (let i = 0; i < positions.length; i++) {
    lo[i % 3] = Math.min(lo[i % 3], positions[i]);
    hi[i % 3] = Math.max(hi[i % 3], positions[i]);
  }
  const sp = hi.map((x, k) => x - lo[k]);
  const plan = { lo: lo.map((x) => +x.toFixed(4)), sp: sp.map((x) => +x.toFixed(4)), l: [] };
  for (const kept of levels) {
    const [remap, unique] = MeshoptEncoder.reorderMesh(kept, true, true);
    const bytes = new Uint8Array(unique * VERTEX_BYTES);
    const shorts = new Uint16Array(bytes.buffer);
    const signed = new Int8Array(bytes.buffer);
    for (let i = 0; i < count; i++) {
      const j = remap[i];
      if (j === 0xffffffff) continue;
      const value = (k) => data[i * FIELDS + k];
      for (let k = 0; k < 3; k++) {
        shorts[(j * VERTEX_BYTES) / 2 + k] = Math.round(Math.min(Math.max((value(k) - plan.lo[k]) / plan.sp[k], 0), 1) * 65535);
        signed[j * VERTEX_BYTES + 6 + k] = Math.round(value(3 + k) * 127);
      }
      bytes[j * VERTEX_BYTES + 9] = value(6);
      bytes[j * VERTEX_BYTES + 10] = value(7);
      bytes[j * VERTEX_BYTES + 11] = Math.round(value(8) * 255);
      bytes[j * VERTEX_BYTES + 12] = Math.round(value(9) * 255);
      for (let k = 0; k < 2; k++) shorts[(j * VERTEX_BYTES) / 2 + 7 + k] = Math.round(Math.min(Math.max(value(10 + k), 0), 1) * 65535);
    }
    const v = keep(MeshoptEncoder.encodeVertexBuffer(bytes, unique, VERTEX_BYTES));
    const i = keep(MeshoptEncoder.encodeIndexBuffer(new Uint8Array(kept.buffer, kept.byteOffset, kept.byteLength), kept.length, 4));
    plan.l.push([unique, kept.length, v, i]);
  }
  return plan;
}
fs.copyFileSync(`${folder}/peaux.webp`, new URL('src/color/peaux.webp', root));
// Where each may stand: a place on four numbers, then the light from the six sides, on one byte each.
const tail = at;
at = 0;
keep(new Uint8Array(Float32Array.from(samples.flat()).buffer));
keep(Uint8Array.from(lights.flat(), (x) => Math.round(Math.sqrt(Math.min(x, 4) / 4) * 255)));
fs.writeFileSync(new URL('src/color/gens.bin', root), Buffer.concat(chunks));
fs.writeFileSync(new URL('src/color/gens.json', root), JSON.stringify({ figures, cast, places: [tail, samples.length] }));
console.log(cast.length, 'figures', tail + at, 'bytes');
