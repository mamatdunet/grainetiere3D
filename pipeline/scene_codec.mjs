// Opens the coloured model for clean_color.py, and closes it again: node scene_codec.mjs unpack|pack <model> <folder>.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { MeshoptDecoder } from '../app/node_modules/meshoptimizer/meshopt_decoder.mjs';
import { MeshoptEncoder } from '../app/node_modules/meshoptimizer/meshopt_encoder.js';

const [, , way, model, folder] = process.argv;
const plan = JSON.parse(readFileSync(`${way === 'pack' ? folder : model}/scene.json`));
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const bytesOf = (name) => new Uint8Array(readFileSync(`${folder}/${name}`));

if (way === 'unpack') {
  mkdirSync(folder, { recursive: true });
  const packed = new Uint8Array(readFileSync(`${model}/scene.bin`));
  const open = (name, count, stride, [start, length], decode) => {
    const out = new Uint8Array(count * stride);
    MeshoptDecoder[decode](out, count, stride, packed.subarray(start, start + length));
    writeFileSync(`${folder}/${name}`, out);
  };
  for (const part of plan.parts) {
    open(`${part.n}.v`, part.v, 16, part.vb, 'decodeVertexBuffer');
    open(`${part.n}.i`, part.i, 4, part.ib, 'decodeIndexBuffer');
  }
  open('leaves', plan.leaves, 20, plan.leafb, 'decodeVertexBuffer');
  writeFileSync(`${folder}/scene.json`, JSON.stringify(plan));
} else {
  const pieces = [];
  let at = 0;
  const add = (bytes) => {
    const place = [at, bytes.length];
    const padded = new Uint8Array(Math.ceil(bytes.length / 4) * 4);
    padded.set(bytes);
    pieces.push(padded);
    at += padded.length;
    return place;
  };
  for (const part of plan.parts) {
    part.vb = add(MeshoptEncoder.encodeVertexBuffer(bytesOf(`${part.n}.v`), part.v, 16));
    part.ib = add(MeshoptEncoder.encodeIndexBuffer(bytesOf(`${part.n}.i`), part.i, 4));
  }
  plan.leafb = add(MeshoptEncoder.encodeVertexBuffer(bytesOf('leaves'), plan.leaves, 20));
  writeFileSync(`${model}/scene.bin`, Buffer.concat(pieces));
  writeFileSync(`${model}/scene.json`, JSON.stringify(plan));
}
