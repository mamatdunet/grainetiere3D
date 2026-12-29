// Films the flight of the drone all around, for headsets: they turn a film as the head turns, where drawing the abbey at this speed is too
// much for them. The model, its light, the way and its pace are those of the headset (app/src/headset-scene.js, app/src/vr-rides.js).
//   cd app && npx vite --port 5199 --strictPort
//   node pipeline/film_360.mjs http://localhost:5199 <folder> <today|rebuilt> [worker/workers] [frame,frame,…]
// Writes pieces of one second, skipping those already there; with frames, single pictures to look at. Then:
//   node pipeline/film_360.mjs join <folder> <today|rebuilt> <film.webm> [kilobits per second]
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';

const [, , site, folder, lap, share = '0/1', only] = process.argv;
// One face of the cube drawn around the drone, then the whole picture.
const FACE = 1024;
const [WIDTH, HEIGHT, FPS, PIECE] = [4 * FACE, 2 * FACE, 30, 30];

if (site === 'join') {
  const [film, rate = '7000'] = [share, only];
  const pieces = readdirSync(folder).filter((name) => name.startsWith(`${lap}-`) && name.endsWith('.mp4')).sort();
  pieces.forEach((name, i) => { if (name !== `${lap}-${String(i).padStart(3, '0')}.mp4`) throw new Error(`il manque un morceau avant ${name}`); });
  const run = (args) => new Promise((resolve, reject) => { spawn('ffmpeg', ['-loglevel', 'error', '-y', ...args], { stdio: 'inherit' }).on('close', (code) => (code ? reject(new Error('ffmpeg')) : resolve())); });
  // Lengths of ten seconds, four at once; those already made are kept. A key picture each second, to jump about in the film.
  const LENGTH = 10;
  const lengths = Array.from({ length: Math.ceil(pieces.length / LENGTH) }, (_, i) => ({ name: `${lap}-${rate}-${String(i).padStart(2, '0')}`, of: pieces.slice(i * LENGTH, (i + 1) * LENGTH) }));
  const left = lengths.filter(({ name }) => !existsSync(`${folder}/${name}.webm`));
  await Promise.all(Array.from({ length: 4 }, async () => {
    for (let next = left.shift(); next; next = left.shift()) {
      const base = `${folder}/${next.name}`;
      writeFileSync(`${base}.txt`, next.of.map((name) => `file '${name}'\n`).join(''));
      const args = ['-f', 'concat', '-i', `${base}.txt`, '-c:v', 'libvpx-vp9', '-b:v', `${rate}k`, '-maxrate', `${1.6 * rate}k`, '-g', String(FPS), '-tile-columns', '2', '-threads', '1',
        '-pix_fmt', 'yuv420p', '-passlogfile', base];
      // Twice through: this many bits only go where they show.
      await run([...args, '-pass', '1', '-cpu-used', '4', '-f', 'null', '/dev/null']);
      await run([...args, '-pass', '2', '-cpu-used', '4', `${base}.part.webm`]);
      renameSync(`${base}.part.webm`, `${base}.webm`);
      console.log(next.name);
    }
  }));
  writeFileSync(`${folder}/${lap}.txt`, lengths.map(({ name }) => `file '${name}.webm'\n`).join(''));
  await run(['-f', 'concat', '-i', `${folder}/${lap}.txt`, '-c', 'copy', film]);
  process.exit();
}

const { chromium } = createRequire('/opt/node22/lib/node_modules/')('playwright');
const [worker, workers] = share.split('/').map(Number);
mkdirSync(folder, { recursive: true });

// The page sees the site from here, and posts its raw pictures to the same place: nothing keeps them once they are filmed.
let film = null;
const server = createServer(async (request, response) => {
  if (request.url === '/image') {
    // 33 MB each: straight on to the film, or they would pile up here.
    for await (const part of request) if (!film.write(part)) await new Promise((resolve) => { film.once('drain', resolve); });
    response.end();
    return;
  }
  if (request.url === '/vide') {
    response.setHeader('Content-Type', 'text/html');
    response.end('<body></body>');
    return;
  }
  const answer = await fetch(site + request.url);
  response.writeHead(answer.status, { 'Content-Type': answer.headers.get('content-type') ?? 'application/octet-stream' });
  response.end(Buffer.from(await answer.arrayBuffer()));
}).listen(0, '127.0.0.1');
await new Promise((resolve) => { server.on('listening', resolve); });

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--js-flags=--expose-gc'] });
const page = await browser.newPage();
page.setDefaultTimeout(180_000);
page.on('pageerror', (error) => console.log('ERREUR', error.message.slice(0, 300)));
page.on('console', (message) => { if (message.type() === 'error') console.log(message.text().slice(0, 1500)); });
await page.goto(`http://127.0.0.1:${server.address().port}/vide`);
// The sun is where the page puts it.
const main = readFileSync(new URL('../app/src/main.js', import.meta.url), 'utf8');
const sun = [...['ABBEY_LONGITUDE', 'ABBEY_LATITUDE', 'SURVEY_NORTH'].map((name) => main.match(new RegExp(`const ${name} = .*`))[0]),
  main.slice(main.indexOf('function sunDirection'), main.indexOf('// The light the visit opens with'))].join('\n');
await page.addScriptTag({ type: 'module', content: `import * as THREE from '/@id/three';\n${sun}\nwindow.THREE = THREE; window.sunDirection = sunDirection;` });
await page.waitForFunction(() => window.sunDirection);

const total = await page.evaluate(async ({ rebuilt, FACE, WIDTH, HEIGHT, FPS }) => {
  const { THREE, sunDirection } = window;
  const { HeadsetScene } = await import('/src/headset-scene.js');
  const { filmOf } = await import('/src/vr-rides.js');
  const renderer = new THREE.WebGLRenderer({ antialias: false });
  const model = new HeadsetScene(renderer, { sun: sunDirection(new Date(Date.UTC(2026, 5, 21, 10, 30))), lowSun: sunDirection(new Date(Date.UTC(2026, 8, 28, 13))) }, rebuilt);
  // Time is no matter here: finer from further away, more rooms at once.
  model.roomsNear = { reach: 18, leave: 24, closer: 2, most: 4 };
  await model.load();
  if (model.failed) throw new Error('modèle');
  model.loadPeople();
  await model.peopling;
  // All around, nobody is out of sight.
  if (model.people) model.people.frustum = { setFromProjectionMatrix() {}, intersectsSphere: () => true };
  const face = new THREE.WebGLRenderTarget(FACE, FACE, { samples: 4 });
  const whole = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, { depthBuffer: false });
  // A little wider than its share, so that no seam shows.
  const eye = new THREE.PerspectiveCamera(90.6, 1, 0.05, 4000);
  const head = new THREE.PerspectiveCamera(90, 1, 0.05, 4000);
  head.up.set(0, 0, 1);
  const uniforms = { face: { value: face.texture }, ahead: { value: 0 }, seen: { value: new THREE.Matrix4() } };
  const sheet = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.RawShaderMaterial({
    glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, uniforms,
    vertexShader: 'in vec3 position;out vec2 at;void main(){at=position.xy;gl_Position=vec4(at,0.,1.);}',
    // Straight ahead is the middle of the picture.
    fragmentShader: `precision highp float;in vec2 at;uniform sampler2D face;uniform mat4 seen;uniform float ahead;out vec4 o;
void main(){float a=ahead-at.x*3.14159265,b=at.y*1.57079633;vec4 q=seen*vec4(cos(a)*cos(b),sin(a)*cos(b),sin(b),0.);if(q.w<=0.)discard;vec2 u=q.xy/q.w;if(max(abs(u.x),abs(u.y))>1.)discard;o=vec4(texture(face,u*.5+.5).rgb,1.);}`,
  }));
  sheet.frustumCulled = false;
  const flat = new THREE.Scene().add(sheet);
  const poses = filmOf(rebuilt ? 'rebuilt' : 'today', FPS);
  // The exposure follows the places, always the same whichever piece is filmed.
  let exposure = null;
  const exposures = poses.map(({ x, y, z }) => {
    const seen = model.wantedExposure({ x, y, z });
    const wanted = seen < 1.5 ? seen * 0.8 : seen;
    exposure = exposure === null ? wanted : exposure + (wanted - exposure) * (1 - Math.exp(-5 / FPS));
    return exposure;
  });
  // Always the same: one for each picture would fill the memory faster than it is tidied.
  const bytes = new Uint8Array(WIDTH * HEIGHT * 4);
  window.film = async (frame) => {
    const { x, y, z, yaw } = poses[frame];
    head.position.set(x, y, z);
    head.lookAt(x + Math.cos(yaw), y + Math.sin(yaw), z);
    head.updateMatrixWorld();
    const next = poses[Math.min(frame + 3 * FPS, poses.length - 1)];
    // Every room it needs must be there, one after the other.
    for (let quiet = 0; quiet < 5;) {
      model.settle((1000 * frame) / FPS, 1 / FPS, head, true, next);
      quiet = model.fetching ? 0 : quiet + 1;
      if (model.fetching) await new Promise((resolve) => { setTimeout(resolve, 10); });
    }
    model.uniforms.expo.value = exposures[frame];
    for (const [pieces, far] of [[model.pieces, 26], [model.lots, 45]]) {
      for (const { around, meshes: [close, simple] } of pieces) {
        close.visible = !simple || around.distanceToPoint(head.position) < far;
        if (simple) simple.visible = !close.visible;
      }
    }
    const [c, s] = [Math.cos(yaw), Math.sin(yaw)];
    uniforms.ahead.value = yaw;
    for (const [front, left, up] of [[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]) {
      eye.position.copy(head.position);
      if (up) eye.up.set(c, s, 0);
      else eye.up.set(0, 0, 1);
      eye.lookAt(x + front * c - left * s, y + front * s + left * c, z + up);
      eye.updateMatrixWorld();
      renderer.autoClear = true;
      renderer.setRenderTarget(face);
      renderer.render(model.scene, eye);
      uniforms.seen.value.copy(eye.matrixWorldInverse).setPosition(0, 0, 0).premultiply(eye.projectionMatrix);
      renderer.autoClear = false;
      renderer.setRenderTarget(whole);
      renderer.render(flat, head);
    }
    renderer.readRenderTargetPixels(whole, 0, 0, WIDTH, HEIGHT, bytes);
    if (frame % 5 === 0) window.gc();
    return bytes;
  };
  return poses.length;
}, { rebuilt: lap === 'rebuilt', FACE, WIDTH, HEIGHT, FPS });

// As a blob: Playwright would keep a copy of anything else that is posted.
const shoot = (frame) => page.evaluate(async (n) => { await fetch('/image', { method: 'POST', body: new Blob([await window.film(n)]) }); }, frame);
const raw = ['-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${WIDTH}x${HEIGHT}`, '-r', String(FPS), '-i', '-', '-vf', 'vflip'];
const encode = async (args, frames) => {
  const ffmpeg = spawn('ffmpeg', [...raw, ...args], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((resolve, reject) => { ffmpeg.on('close', (code) => (code ? reject(new Error(`ffmpeg ${code}`)) : resolve())); });
  film = ffmpeg.stdin;
  for (const frame of frames) await shoot(frame);
  ffmpeg.stdin.end();
  await done;
};
if (only) for (const frame of only.split(',').map(Number)) await encode(['-frames:v', '1', '-q:v', '2', `${folder}/${lap}-${frame}.jpg`], [frame]);
else {
  for (let piece = worker; piece * PIECE < total; piece += workers) {
    const name = `${folder}/${lap}-${String(piece).padStart(3, '0')}.mp4`;
    if (existsSync(name)) continue;
    const began = Date.now();
    const frames = Array.from({ length: Math.min(PIECE, total - piece * PIECE) }, (_, i) => piece * PIECE + i);
    await encode(['-c:v', 'libx264', '-preset', 'ultrafast', '-threads', '1', '-crf', '12', '-pix_fmt', 'yuv420p', `${name}.part.mp4`], frames);
    renameSync(`${name}.part.mp4`, name);
    console.log(lap, piece, 'sur', Math.ceil(total / PIECE), ((Date.now() - began) / 1000 / frames.length).toFixed(1), 's par image');
  }
}
await browser.close();
server.close();
