// Grows the trees with EZ-Tree (Daniel Greenheck, MIT licence): trunk, branches, and leaves that all hold to a twig.
//   node grow.mjs <folder of the npm package @dgreenheck/ez-tree 1.1.0>
// Writes app/src/color/arbres.bin and arbres.json. The pictures of the bark and of the leaves come from pictures.py.
import fs from 'node:fs';
import { createRequire, registerHooks } from 'node:module';
import { pathToFileURL } from 'node:url';

const root = new URL('../../app/', import.meta.url);
const require = createRequire(root);
const three = pathToFileURL(require.resolve('three').replace('three.cjs', 'three.module.js')).href;
// Its pictures need a browser: only the shapes are wanted here.
registerHooks({
  resolve(name, context, next) {
    if (name === './textures') return { url: 'data:text/javascript,export const getBarkTexture=()=>null,getLeafTexture=()=>null', shortCircuit: true };
    if (name === 'three') return { url: three, shortCircuit: true };
    return next(name.startsWith('.') && !/\.(js|mjs|json)$/.test(name) ? `${name}.js` : name, context);
  },
  load: (url, context, next) => (url.endsWith('.json') ? next(url, { ...context, format: 'json', importAttributes: { type: 'json' } }) : next(url, context)),
});
const { Tree } = await import(pathToFileURL(`${process.argv[2]}/src/lib/tree.js`).href);
const { MeshoptEncoder } = require('meshoptimizer');
await MeshoptEncoder.ready;
console.warn = () => {};

// preset; more or fewer twigs of leaves, and their size; which picture of leaves (see pictures.py).
const KINDS = {
  chene: { preset: 'Oak Large', seed: 21, count: 21, size: 5, leaf: 0 },
  chene2: { preset: 'Oak Large', seed: 5, count: 21, size: 5, leaf: 0 },
  frene: { preset: 'Ash Medium', seed: 3, count: 15, size: 5, leaf: 1 },
  frene2: { preset: 'Oak Medium', seed: 11, count: 16, size: 5, leaf: 0 },
  tremble: { preset: 'Aspen Large', seed: 9, count: 60, size: 5, leaf: 2 },
  buisson: { preset: 'Bush 1', seed: 4, count: 16, size: 3.4, leaf: 1 },
  // One bush of a hedge, light enough for hundreds of them.
  haie: { preset: 'Bush 1', seed: 8, count: 6, size: 6.6, leaf: 1, branch: { children: { 0: 8, 1: 4, 2: 0 }, levels: 2, sections: { 0: 2, 1: 4, 2: 3, 3: 2 }, segments: { 0: 4, 1: 3, 2: 3, 3: 3 }, start: { 1: 0.05, 2: 0.15, 3: 0 }, angle: { 1: 42, 2: 58, 3: 60 } } },
};
const BYTES = 16;
const pieces = [];
let at = 0;
const add = (bytes) => {
  const place = [at, bytes.length];
  pieces.push(bytes);
  at += bytes.length;
  return place;
};
const plan = {};
for (const [name, { preset, seed, count, size, leaf, branch }] of Object.entries(KINDS)) {
  const tree = new Tree();
  tree.loadPreset(preset);
  Object.assign(tree.options, { seed });
  Object.assign(tree.options.leaves, { count, size });
  Object.assign(tree.options.branch, branch);
  tree.generate();
  const { branches, leaves } = tree;
  const [wood, quads] = [branches.verts.length / 3, leaves.verts.length / 12];
  // Upright along z, one high and one in half width: each tree is then given its own size.
  const all = [...branches.verts, ...leaves.verts];
  const total = all.length / 3;
  const top = Math.max(...Array.from({ length: total }, (_, i) => all[i * 3 + 1]));
  const spread = Array.from({ length: quads }, (_, q) => Math.hypot(leaves.verts[q * 12], leaves.verts[q * 12 + 2])).sort((a, b) => a - b)[Math.floor(quads * 0.97)];
  const points = Array.from({ length: total }, (_, i) => [all[i * 3] / spread, -all[i * 3 + 2] / spread, all[i * 3 + 1] / top]);
  const lo = [0, 1, 2].map((k) => Math.min(...points.map((p) => p[k])));
  const sp = [0, 1, 2].map((k) => Math.max(...points.map((p) => p[k])) - lo[k]);

  // How deep in the crown each leaf is: what the leaves around let through, towards the sky.
  const GRID = 28;
  const cell = (p) => p.map((n, k) => Math.min(Math.max(Math.floor(((n - lo[k]) / sp[k]) * GRID), 0), GRID - 1));
  const crowd = new Float32Array(GRID ** 3);
  const rank = ([i, j, k]) => (k * GRID + j) * GRID + i;
  const middle = (q) => [0, 1, 2].map((k) => [0, 1, 2, 3].reduce((sum, c) => sum + points[wood + q * 4 + c][k], 0) / 4);
  for (let q = 0; q < quads; q++) crowd[rank(cell(middle(q)))] += 1;
  const usual = quads / crowd.filter((n) => n > 0).length;
  const ways = Array.from({ length: 24 }, (_, k) => {
    const [z, turn] = [(k + 0.5) / 24, k * 2.39996];
    return [Math.sqrt(1 - z * z) * Math.cos(turn), Math.sqrt(1 - z * z) * Math.sin(turn), z];
  });
  const light = (p) => ways.reduce((sum, way) => {
    let through = 0;
    for (let d = 1.5; d < GRID; d += 1) {
      const next = p.map((n, k) => ((n - lo[k]) / sp[k]) * GRID + way[k] * d);
      if (next.some((n) => n < 0 || n >= GRID)) break;
      through += crowd[rank(next.map(Math.floor))];
    }
    return sum + Math.exp((-0.16 * through) / usual);
  }, 0) / ways.length;

  const bytes = new Uint8Array(total * BYTES);
  const view = new DataView(bytes.buffer);
  const centre = [0, 1].map((k) => points.slice(wood).reduce((sum, p) => sum + p[k], 0) / (quads * 4));
  const bottom = points.slice(wood).map((p) => p[2]).sort((a, b) => a - b)[Math.floor(quads * 0.1)];
  const write = (i, normal, uv, seen, kind) => {
    points[i].forEach((n, k) => view.setUint16(i * BYTES + k * 2, Math.round(((n - lo[k]) / sp[k]) * 65535), true));
    uv.forEach((n, k) => view.setUint16(i * BYTES + 6 + k * 2, Math.round(Math.min(Math.max(n, 0), 1) * 65535), true));
    const length = Math.hypot(...normal) || 1;
    normal.forEach((n, k) => view.setInt8(i * BYTES + 10 + k, Math.round((n / length) * 127)));
    view.setUint8(i * BYTES + 13, Math.round(Math.min(seen, 1) * 255));
    view.setUint8(i * BYTES + 14, kind);
  };
  for (let i = 0; i < wood; i++) {
    const n = branches.normals.slice(i * 3, i * 3 + 3);
    write(i, [n[0], -n[2], n[1]], [branches.uvs[i * 2], branches.uvs[i * 2 + 1]], light(points[i]) * 0.8 + 0.1, 0);
  }
  for (let q = 0; q < quads; q++) {
    const p = middle(q);
    const seen = light(p);
    // As a whole crown takes the light, rather than each leaf by itself.
    const out = [p[0] - centre[0], p[1] - centre[1], ((p[2] - bottom) / (1 - bottom) - 0.35) * 1.6];
    for (let c = 0; c < 4; c++) write(wood + q * 4 + c, out, leaves.uvs.slice((q * 4 + c) * 2, (q * 4 + c) * 2 + 2), seen, 1);
  }
  // Any first part of the leaves is spread over the whole crown: a phone draws fewer.
  const shuffled = Array.from({ length: quads }, (_, q) => q).sort((a, b) => Math.sin(a * 91.7) - Math.sin(b * 91.7));
  const indices = Uint32Array.from([...branches.indices, ...shuffled.flatMap((q) => leaves.indices.slice(q * 6, q * 6 + 6).map((i) => i + wood))]);
  const v = add(MeshoptEncoder.encodeVertexBuffer(bytes, total, BYTES));
  const i = add(MeshoptEncoder.encodeIndexBuffer(new Uint8Array(indices.buffer), indices.length, 4));
  plan[name] = { v: total, i: indices.length, wood: branches.indices.length, vb: v, ib: i, lo, sp, leaf };
  console.log(name, quads, 'twigs', indices.length / 3, 'triangles', v[1] + i[1], 'bytes; height over half width', (top / spread).toFixed(2));
}
fs.writeFileSync(new URL('src/color/arbres.bin', root), Buffer.concat(pieces));
fs.writeFileSync(new URL('src/color/arbres.json', root), `${JSON.stringify(plan)}\n`);
