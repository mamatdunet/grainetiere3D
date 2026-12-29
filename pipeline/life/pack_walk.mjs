// Packs what walk.py made for the site: node pack_walk.mjs <walk.bin> (walk.json next to it) -> app/src/color/marche.*
import fs from 'node:fs';
import { createRequire } from 'node:module';

const root = new URL('../../app/', import.meta.url);
const { MeshoptEncoder } = createRequire(root)('meshoptimizer');
await MeshoptEncoder.ready;
const cells = new Uint8Array(fs.readFileSync(process.argv[2]));
const plan = JSON.parse(fs.readFileSync(process.argv[2].replace(/bin$/, 'json')));
// The heights of each floor, from the lowest up, then what is underfoot on each.
const size = plan.wide * plan.deep;
const maps = Array.from({ length: cells.length / size }, (_, k) => MeshoptEncoder.encodeVertexBuffer(cells.slice(k * size, (k + 1) * size), size / 4, 4));
const packed = Buffer.concat(maps);
plan.packed = maps.map((map) => map.length);
fs.writeFileSync(new URL('src/color/marche.bin', root), packed);
fs.writeFileSync(new URL('src/color/marche.json', root), `${JSON.stringify(plan)}\n`);
console.log(`${Math.round(packed.length / 1024)} KB`);
