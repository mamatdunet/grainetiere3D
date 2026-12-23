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
  // The rebuilt parts too, for fly_drone.py. They are never closed again from here.
  const rebuilt = JSON.parse(readFileSync(`${model}/eglise.json`));
  const lost = new Uint8Array(readFileSync(`${model}/eglise.bin`));
  const [vertexBytes, indexBytes] = rebuilt.t;
  const [, , columns, rows] = rebuilt.g;
  for (const [name, count, stride, at, length, decode] of [
    ['church.v', rebuilt.v, 16, 0, vertexBytes, 'decodeVertexBuffer'], ['church.i', rebuilt.i, 4, vertexBytes, indexBytes, 'decodeIndexBuffer']]) {
    const out = new Uint8Array(count * stride);
    MeshoptDecoder[decode](out, count, stride, lost.subarray(at, at + length));
    writeFileSync(`${folder}/${name}`, out);
  }
  // And the shop, which the flight goes through.
  const shop = JSON.parse(readFileSync(`${model}/salles.json`)).find(({ f }) => f === 'boutique');
  const shelves = new Uint8Array(readFileSync(`${model}/boutique.bin`));
  const [cornerBytes, faceBytes] = shop.t;
  const corners = new Uint8Array(shop.v * 12);
  const faces = new Uint8Array(shop.i * 4);
  MeshoptDecoder.decodeVertexBuffer(corners, shop.v, 12, shelves.subarray(0, cornerBytes));
  MeshoptDecoder.decodeIndexBuffer(faces, shop.i, 4, shelves.subarray(cornerBytes, cornerBytes + faceBytes));
  writeFileSync(`${folder}/boutique.v`, corners);
  writeFileSync(`${folder}/boutique.i`, faces);
  writeFileSync(`${folder}/boutique.json`, JSON.stringify(shop));
  writeFileSync(`${folder}/church.grids`, lost.subarray(vertexBytes + indexBytes + (2 * columns * rows) / 8));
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
