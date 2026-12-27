// Puts the leaves plant.py kept back into the coloured model: node leaves.mjs <unpacked scene>
import fs from 'node:fs';
import { createRequire } from 'node:module';

const root = new URL('../../app/', import.meta.url);
const { MeshoptEncoder } = createRequire(root)('meshoptimizer');
await MeshoptEncoder.ready;
const file = (name) => new URL(`src/color/${name}`, root);
const plan = JSON.parse(fs.readFileSync(file('scene.json')));
const leaves = new Uint8Array(fs.readFileSync(`${process.argv[2]}/leaves.kept`));
// They are the last piece of the file.
const [start] = plan.leafb;
if (plan.parts.some(({ ib: [from] }) => from > start)) throw new Error('the leaves are not last');
const packed = MeshoptEncoder.encodeVertexBuffer(leaves, leaves.length / 20, 20);
const model = fs.readFileSync(file('scene.bin')).subarray(0, start);
fs.writeFileSync(file('scene.bin'), Buffer.concat([model, packed]));
plan.leaves = leaves.length / 20;
plan.leafb = [start, packed.length];
fs.writeFileSync(file('scene.json'), JSON.stringify(plan));
console.log(plan.leaves, 'leaves', packed.length, 'bytes');
