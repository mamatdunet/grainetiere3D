// Mouths that open: how much each point of a head follows the jaw, and how far inside the mouth it is.
//   node pipeline/life/mouths.mjs      after pack.mjs; rewrites app/src/color/gens.{bin,json}
//
// The lips are two surfaces with a small pocket behind them, open at its end: a sheet closes it, where the shader paints teeth and
// tongue. On the finest level of each head, and on its beard, bytes 18 and 19
// of a point receive the share of the jaw's turn it takes and whether it is inside. `mouth` in gens.json: height of the line
// between the lips, half its width, how far ahead the lips are, in metres, in the space of the head.
import fs from 'node:fs';
import { createRequire } from 'node:module';

const root = new URL('../../app/', import.meta.url);
const { MeshoptDecoder, MeshoptEncoder } = createRequire(root)('meshoptimizer');
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const BYTES = 20;
const SKIN = 1;
// What closes the mouth: columns and rows, metres above and under the line, behind the lips, and how round the jaw is.
const SHEET = { wide: 12, high: 8, up: 0.008, down: 0.016, behind: 0.0185, round: 22, mark: 254 };
// Where the middle of a head is (ORIGIN in heads.py).
const [, AHEAD, UP] = [0, 0.018, 0.165];
const files = ['gens.json', 'gens.bin'].map((name) => new URL(`src/color/${name}`, root));
const people = JSON.parse(fs.readFileSync(files[0]));
const data = fs.readFileSync(files[1]);
const smooth = (a, b, x) => {
  const t = Math.min(Math.max((x - a) / (b - a), 0), 1);
  return t * t * (3 - 2 * t);
};
const chunks = [];
let at = 0;
const take = (length) => data.subarray(at, (at += length));

function read(plan, sizes) {
  const [vertexCount, indexCount, vertexBytes, indexBytes] = sizes;
  let bytes = new Uint8Array(vertexCount * BYTES);
  MeshoptDecoder.decodeVertexBuffer(bytes, vertexCount, BYTES, take(vertexBytes));
  let index = new Uint32Array(indexCount);
  MeshoptDecoder.decodeIndexBuffer(new Uint8Array(index.buffer), indexCount, 4, take(indexBytes));
  // Without the sheet of an earlier run: it comes last.
  let count = vertexCount;
  while (bytes[count * BYTES - 1] === SHEET.mark) count--;
  bytes = bytes.slice(0, count * BYTES);
  index = index.filter((_, i) => Math.max(...index.subarray(i - (i % 3), i - (i % 3) + 3)) < count);
  const shorts = new Uint16Array(bytes.buffer);
  const points = Array.from({ length: count }, (_, i) => [0, 1, 2].map((k) => plan.lo[k] + (shorts[i * BYTES / 2 + k] / 65535) * plan.sp[k] - [0, AHEAD, UP][k]));
  return { bytes, index, points };
}

// The sheet, after the points of the head: its top stays, its bottom goes with the jaw.
function closed(plan, { bytes, index }, { line, half, ahead }) {
  const { wide, high } = SHEET;
  const count = bytes.length / BYTES;
  const more = new Uint8Array((count + (wide + 1) * (high + 1)) * BYTES);
  more.set(bytes);
  const shorts = new Uint16Array(more.buffer);
  const triangles = [];
  for (let j = 0; j <= high; j++) {
    for (let i = 0; i <= wide; i++) {
      const k = count + j * (wide + 1) + i;
      const x = (2 * i / wide - 1) * half * 0.98;
      const z = line - SHEET.down + (j / high) * (SHEET.up + SHEET.down);
      [x, ahead - SHEET.behind - SHEET.round * x * x + AHEAD, z + UP].forEach((value, axis) => {
        shorts[k * BYTES / 2 + axis] = Math.round(((value - plan.lo[axis]) / plan.sp[axis]) * 65535);
      });
      more.set([0, 127, 0, SKIN, 0, 0, 200], k * BYTES + 6);
      more.set([Math.round(255 * smooth(-0.001, -0.009, z - line)), SHEET.mark], k * BYTES + 18);
      // Seen from the front, x to the right of the person.
      if (i < wide && j < high) triangles.push(k, k + wide + 1, k + 1, k + 1, k + wide + 1, k + wide + 2);
    }
  }
  return { bytes: more, index: Uint32Array.from([...index, ...triangles]) };
}

// Whether something of the face is right ahead of a point.
function hidden([x, y, z], triangles) {
  return triangles.some(([a, b, c]) => {
    const den = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2]);
    if (Math.abs(den) < 1e-12) return false;
    const s = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / den;
    const t = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / den;
    if (s < 0 || t < 0 || s + t > 1) return false;
    return s * a[1] + t * b[1] + (1 - s - t) * c[1] > y + 0.0008;
  });
}

function mouthOf({ bytes, index, points }) {
  const skin = (i) => bytes[i * BYTES + 9] === SKIN;
  const front = [];
  for (let t = 0; t < index.length; t += 3) {
    const corners = [index[t], index[t + 1], index[t + 2]];
    if (corners.every((i) => skin(i) && Math.abs(points[i][0]) < 0.045 && points[i][1] > 0.03 && points[i][2] < -0.03 && points[i][2] > -0.12)) front.push(corners);
  }
  const triangles = front.map((corners) => corners.map((i) => points[i]));
  const near = [...new Set(front.flat())];
  const behind = new Set(near.filter((i) => points[i][2] < -0.05 && points[i][2] > -0.08 && hidden(points[i], triangles)));
  const middle = [...behind].filter((i) => Math.abs(points[i][0]) < 0.006 && points[i][1] > 0.055).map((i) => points[i][2]).sort((a, b) => a - b);
  // The nostrils hide some too, higher.
  const lowest = middle.filter((z) => z < middle[0] + 0.006);
  const line = lowest[lowest.length >> 1];
  const inside = new Set([...behind].filter((i) => Math.abs(points[i][2] - line) < 0.007));
  const sides = [...inside].map((i) => Math.abs(points[i][0])).sort((a, b) => a - b);
  const half = sides[Math.floor(sides.length * 0.97)] + 0.001;
  const ahead = Math.max(...near.filter((i) => Math.abs(points[i][0]) < 0.004 && Math.abs(points[i][2] - line) < 0.008).map((i) => points[i][1]));

  // Upper or lower: from which of the two lips one gets there first, along the skin. Points at the same place are one.
  const key = (i) => points[i].map((x) => Math.round(x * 2e4)).join();
  const links = new Map(near.map((i) => [key(i), new Map()]));
  for (const corners of front) for (const i of corners) for (const j of corners) if (i !== j) links.get(key(i)).set(key(j), Math.hypot(...points[i].map((x, k) => x - points[j][k])));
  const far = (seeds) => {
    const reached = new Map(seeds.map((i) => [key(i), 0]));
    const queue = [...reached.keys()];
    while (queue.length) {
      const from = queue.shift();
      for (const [to, step] of links.get(from)) {
        const there = reached.get(from) + step;
        if (there < (reached.get(to) ?? Infinity) - 1e-9) {
          reached.set(to, there);
          queue.push(to);
        }
      }
    }
    return reached;
  };
  const outside = near.filter((i) => !inside.has(i));
  const above = far(outside.filter((i) => points[i][2] > line + 0.0025));
  const below = far(outside.filter((i) => points[i][2] < line - 0.0025));
  const lower = new Map(near.map((i) => [i, (below.get(key(i)) ?? Infinity) < (above.get(key(i)) ?? Infinity)]));

  const share = points.map(([x, y, z], i) => {
    if (!skin(i)) return 0;
    const under = lower.get(i) ?? z < line;
    const cheek = smooth(0.012, -0.035, z - line);
    const wide = half + (under ? 0.9 * Math.max(line - z, 0) : 0);
    const open = Math.sqrt(Math.max(0, 1 - (x / wide) ** 2)) * (y > 0.03 ? 1 : 0);
    const follows = under ? cheek + (1 - cheek) * open : cheek * (1 - open);
    // The throat stays, and what is under the chin passes from one to the other.
    const throat = 1 - smooth(-0.036, -0.066, z - line) * smooth(0.075, 0.03, y);
    return follows * throat * smooth(-0.13, -0.115, z);
  });
  return { line, half, ahead, inside, share, points, skin };
}

for (const [name, plan] of Object.entries(people.figures)) {
  let mouth = null;
  for (const [mesh, isHair] of [[plan, false], ...(plan.hair ? [[plan.hair, true]] : [])]) {
    for (const [level, sizes] of mesh.l.entries()) {
      if (!name.startsWith('h_') || level > 0) {
        chunks.push(take(sizes[2] + sizes[3]));
        continue;
      }
      const head = read(mesh, sizes);
      const { bytes, points } = head;
      mouth ??= mouthOf(head);
      const count = points.length;
      const faces = isHair && mouth.points.map((_, i) => i).filter(mouth.skin);
      for (let i = 0; i < count; i++) {
        let from = i;
        if (isHair) {
          let best = Infinity;
          for (const j of faces) {
            const away = (points[i][0] - mouth.points[j][0]) ** 2 + (points[i][1] - mouth.points[j][1]) ** 2 + (points[i][2] - mouth.points[j][2]) ** 2;
            if (away < best) [best, from] = [away, j];
          }
        }
        bytes[i * BYTES + 18] = Math.round(mouth.share[from] * 255);
        bytes[i * BYTES + 19] = !isHair && mouth.inside.has(i) ? 255 : 0;
      }
      const whole = isHair ? head : closed(mesh, head, mouth);
      const total = whole.bytes.length / BYTES;
      const encoded = MeshoptEncoder.encodeVertexBuffer(whole.bytes, total, BYTES);
      const packed = MeshoptEncoder.encodeIndexBuffer(new Uint8Array(whole.index.buffer), whole.index.length, 4);
      sizes.splice(0, 4, total, whole.index.length, encoded.length, packed.length);
      chunks.push(encoded, packed);
    }
  }
  if (!mouth) continue;
  plan.mouth = [mouth.line + UP, mouth.half, mouth.ahead + AHEAD].map((x) => +x.toFixed(4));
  console.log(name, 'line', (mouth.line * 1000).toFixed(1), 'half', (mouth.half * 1000).toFixed(1), 'ahead', (mouth.ahead * 1000).toFixed(1), 'inside', mouth.inside.size);
}
// The places and their light, as they were.
people.places[0] = chunks.reduce((sum, { length }) => sum + length, 0);
chunks.push(data.subarray(at));
fs.writeFileSync(files[1], Buffer.concat(chunks));
fs.writeFileSync(files[0], JSON.stringify(people));
