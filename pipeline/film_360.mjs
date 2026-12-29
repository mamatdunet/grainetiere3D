// Films the flight of the drone all around, for headsets: they turn a film as the head turns, where drawing the abbey at this speed is too
// much for them. It is the flight of the page itself: its model, its light and its people at their finest, along the way and at the pace of
// app/src/vr-rides.js, only drawn six times instead of once.
//   cd app && npx vite --port 5199 --strictPort
//   node pipeline/film_360.mjs http://localhost:5199 <folder> <today|rebuilt> [worker/workers] [frame,frame,…]
// Writes pieces of one second, skipping those already there; with frames, single pictures to look at. Then:
// On a computer with a graphics card, far quicker: ANGLE=metal on a Mac, and PLAYWRIGHT=<node_modules/ that holds it>.
//   node pipeline/film_360.mjs join <folder> <today|rebuilt> <film.mp4> [kilobits per second] [width]
// Without a graphics card, most of the time would go into what cannot be seen: six times a second, a first look finds out which
// pieces of the model show, and only those are drawn.
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';

const [, , site, folder, lap, share = '0/1', only, wide] = process.argv;
// As sharp as a page seen on a large screen, and close to what the glass of a Quest 2 can show.
const WIDTH = Number(process.env.WIDTH ?? 5760);
const [HEIGHT, FPS, PIECE] = [WIDTH / 2, 30, 30];

if (site === 'join') {
  const [film, rate = '40000'] = [share, only];
  const pieces = readdirSync(folder).filter((name) => new RegExp(`^${lap}-\\d{3}\\.mp4$`).test(name)).sort();
  pieces.forEach((name, i) => { if (name !== `${lap}-${String(i).padStart(3, '0')}.mp4`) throw new Error(`il manque un morceau avant ${name}`); });
  const run = (args) => new Promise((resolve, reject) => { spawn('ffmpeg', ['-loglevel', 'error', '-y', ...args], { stdio: 'inherit' }).on('close', (code) => (code ? reject(new Error('ffmpeg')) : resolve())); });
  // Lengths of ten seconds; those already made are kept. A key picture each second, to jump about in the film.
  const LENGTH = 10;
  const lengths = Array.from({ length: Math.ceil(pieces.length / LENGTH) }, (_, i) => ({ name: `${lap}-${wide ?? 'full'}-${rate}-${String(i).padStart(2, '0')}`, of: pieces.slice(i * LENGTH, (i + 1) * LENGTH) }));
  for (const { name, of } of lengths) {
    const base = `${folder}/${name}`;
    if (existsSync(`${base}.mp4`)) continue;
    writeFileSync(`${base}.txt`, of.map((piece) => `file '${piece}'\n`).join(''));
    await run(['-f', 'concat', '-i', `${base}.txt`, ...(wide ? ['-vf', `scale=${wide}:-2:flags=lanczos`] : []), '-c:v', 'libx265', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-tag:v', 'hvc1',
      '-x265-params', `log-level=error:keyint=${FPS}:min-keyint=${FPS}:scenecut=0:open-gop=0:repeat-headers=1:vbv-maxrate=${rate}:vbv-bufsize=${rate}`, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', `${base}.part.mp4`]);
    renameSync(`${base}.part.mp4`, `${base}.mp4`);
    console.log(name);
  }
  writeFileSync(`${folder}/${lap}.txt`, lengths.map(({ name }) => `file '${name}.mp4'\n`).join(''));
  await run(['-f', 'concat', '-i', `${folder}/${lap}.txt`, '-c', 'copy', '-tag:v', 'hvc1', '-movflags', '+faststart', film]);
  process.exit();
}

const { chromium } = createRequire(process.env.PLAYWRIGHT ?? '/opt/node22/lib/node_modules/')('playwright');
const [worker, workers] = share.split('/').map(Number);
mkdirSync(folder, { recursive: true });

// The page sees the site from here, and posts its raw pictures to the same place: nothing keeps them once they are filmed.
let film = null;
const server = createServer(async (request, response) => {
  if (request.url === '/image') {
    // Tens of megabytes each: straight on to the film, or they would pile up here.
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

const browser = await chromium.launch({ args: ['--use-gl=angle', `--use-angle=${process.env.ANGLE ?? 'swiftshader'}`, '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--js-flags=--expose-gc'] });
const page = await browser.newPage();
page.setDefaultTimeout(300_000);
page.on('pageerror', (error) => console.log('ERREUR', error.message.slice(0, 300)));
page.on('console', (message) => { if (message.type() === 'error') console.log(message.text().slice(0, 1500)); });
await page.goto(`http://127.0.0.1:${server.address().port}/vide`);
// The sun is where the page puts it.
const main = readFileSync(new URL('../app/src/main.js', import.meta.url), 'utf8');
const sun = [...['ABBEY_LONGITUDE', 'ABBEY_LATITUDE', 'SURVEY_NORTH'].map((name) => main.match(new RegExp(`const ${name} = .*`))[0]),
  main.slice(main.indexOf('function sunDirection'), main.indexOf('// The light the visit opens with'))].join('\n');
await page.addScriptTag({ type: 'module', content: `import * as THREE from '/@id/three';\n${sun}\nwindow.THREE = THREE; window.sunDirection = sunDirection;` });
await page.waitForFunction(() => window.sunDirection);
const clock = () => { const from = Date.now(); return () => ((Date.now() - from) / 1000).toFixed(1); };
const ready = clock();
const total = await page.evaluate(async ({ lap, WIDTH, HEIGHT, FPS }) => {
  const { THREE, sunDirection } = window;
  const { ColorScene } = await import('/src/color.js');
  const { filmOf } = await import('/src/vr-rides.js');
  const renderer = new THREE.WebGLRenderer({ antialias: false });
  const m = new ColorScene(renderer, { sun: sunDirection(new Date(Date.UTC(2026, 5, 21, 10, 30))), lowSun: sunDirection(new Date(Date.UTC(2026, 8, 28, 13))) });
  // It loads the rest by itself, the furnished rooms last. Asked for again, all would be there twice.
  const furnished = new Promise((resolve) => { const { loadRooms } = m; m.loadRooms = async (open) => { await loadRooms.call(m, open); if (open) resolve(); }; });
  await m.load();
  if (m.failed) throw new Error('modèle');
  await furnished;
  await new Promise((resolve) => { const wait = setInterval(() => { if (m.people) { clearInterval(wait); resolve(); } }, 50); });
  const rebuilt = lap === 'rebuilt';
  const gl = renderer.getContext();
  m.raiseChurch(rebuilt ? 'all' : null);
  m.setDetail('haute');
  const FOV = 94;
  const half = Math.tan(THREE.MathUtils.degToRad(FOV / 2));
  // At the middle of a face, where it is at its coarsest, one point for each of the film's.
  const FACE = Math.ceil((WIDTH / Math.PI) * half / 16) * 16;
  const LOOK = 1024;
  const eye = m.camera;
  eye.fov = FOV;
  eye.aspect = 1;
  eye.near = 0.1;
  eye.far = 4000;
  eye.updateProjectionMatrix();
  const poses = filmOf(lap, FPS);
  // The exposure follows the places, always the same whichever piece is filmed.
  let exposure = null;
  const exposures = poses.map(({ x, y, z }) => {
    const seen = m.wantedExposure({ x, y, z });
    const wanted = rebuilt && seen < 1.5 ? seen * 0.8 : seen;
    exposure = exposure === null ? wanted : exposure + (wanted - exposure) * (1 - Math.exp(-m.adapting / FPS));
    return exposure;
  });

  // The model again, in small lots of triangles that lie together: each is drawn or not.
  const LOT = 4096;
  const CLUMP = 24;
  const read = (buffer, bytes, target = gl.ARRAY_BUFFER) => {
    gl.bindVertexArray(null);
    gl.bindBuffer(target, buffer);
    gl.getBufferSubData(target, 0, bytes);
    gl.bindBuffer(target, null);
    renderer.resetState();
    return bytes;
  };
  // Drawn here one after the other, copies cost far more than as many triangles of a single shape: all of them are laid out side by side.
  const held = new Map();
  const valuesOf = (attribute) => {
    if (!attribute.isInterleavedBufferAttribute) return { values: attribute.array, stride: attribute.itemSize, from: 0 };
    const { data, offset } = attribute;
    const Type = data.array.constructor;
    if (!held.has(data.buffer)) held.set(data.buffer, read(data.buffer, new Uint8Array(data.count * data.stride * Type.BYTES_PER_ELEMENT)));
    return { values: new Type(held.get(data.buffer).buffer), stride: data.stride, from: offset };
  };
  const laidOut = (geometry) => {
    const { attributes, index, instanceCount: copies } = geometry;
    const count = attributes.position.count;
    const made = new THREE.BufferGeometry();
    for (const [name, attribute] of Object.entries(attributes)) {
      const { values, stride, from } = valuesOf(attribute);
      const size = attribute.itemSize;
      const each = attribute.isInstancedBufferAttribute || attribute.data?.isInstancedInterleavedBuffer ? (attribute.meshPerAttribute ?? attribute.data.meshPerAttribute) : 0;
      const all = new values.constructor(copies * count * size);
      for (let copy = 0, at = 0; copy < copies; copy++) {
        for (let k = 0; k < count; k++) {
          const start = from + (each ? Math.floor(copy / each) : k) * stride;
          for (let c = 0; c < size; c++) all[at++] = values[start + c];
        }
      }
      made.setAttribute(name, new THREE.BufferAttribute(all, size, attribute.normalized));
    }
    if (index) {
      const all = new Uint32Array(copies * index.count);
      for (let copy = 0; copy < copies; copy++) for (let k = 0; k < index.count; k++) all[copy * index.count + k] = index.array[k] + copy * count;
      made.setIndex(new THREE.BufferAttribute(all, 1));
    }
    made.boundingSphere = geometry.boundingSphere;
    return made;
  };
  // Blades of grass are sown at random: the same ones in every piece of the film.
  {
    let seed = 11;
    const { r } = m.grass.geometry.attributes;
    for (let i = 0; i < r.array.length; i++) { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; r.array[i] = seed / 4294967296; }
  }
  for (const object of m.scene.children) {
    if (!object.isMesh || !object.visible || !object.geometry.isInstancedBufferGeometry || object.geometry.index) continue;
    const { count } = object.geometry.attributes.position;
    object.geometry = laidOut(object.geometry);
    object.material.vertexShader = object.material.vertexShader.replaceAll('gl_InstanceID', `(gl_VertexID/${count})`).replace('int t=gl_VertexID/3', `int t=(gl_VertexID%${count})/3`);
    object.material.needsUpdate = true;
  }
  // Seen aslant, four looks at a stone are as good as sixteen on film, and take far less time.
  {
    const { TEXTURE_MAX_ANISOTROPY_EXT: most } = gl.getExtension('EXT_texture_filter_anisotropic');
    const pictures = new Set();
    m.scene.traverse(({ material }) => { for (const { value } of Object.values((Array.isArray(material) ? material[0] : material)?.uniforms ?? {})) if (value?.isTexture && value.anisotropy > 4) pictures.add(value); });
    for (const picture of pictures) {
      const { __webglTexture: sent } = renderer.properties.get(picture);
      if (!sent) continue;
      gl.bindTexture(gl.TEXTURE_2D, sent);
      gl.texParameterf(gl.TEXTURE_2D, most, 4);
    }
    renderer.resetState();
  }
  // The tiles by blocks, the closest ones when they are needed.
  const layTiles = () => {
    for (const block of m.church.tiles.blocks) {
      const way = block.mesh.geometry === block.close ? 'close' : 'far';
      if (block.mesh.visible && block[way].isInstancedBufferGeometry) block.mesh.geometry = block[way] = laidOut(block[way]);
    }
  };
  // What shows at each point: which model, which of its vertices.
  const teller = (material, rank) => {
    const made = material.clone();
    made.uniforms = { ...material.uniforms, rang: { value: rank } };
    if (!/out vec4 o;/.test(made.fragmentShader) || !/void main\(\)/.test(made.vertexShader)) throw new Error('matière inconnue');
    made.vertexShader = `${made.vertexShader.replace('void main()', 'flat out uint sommet;void main0()')}\nvoid main(){main0();sommet=uint(gl_VertexID);}`;
    made.fragmentShader = `${made.fragmentShader.replace('out vec4 o;', 'vec4 o;flat in uint sommet;uniform uint rang;layout(location=0) out uvec4 dit;').replace('void main()', 'void main0()')}\nvoid main(){main0();dit=uvec4(rang,sommet,0u,1u);}`;
    return made;
  };
  const sources = [];
  const hiddenForLook = [];
  const visit = (object, shown) => {
    const visible = shown && object.visible;
    if (object === m.people?.group) { hiddenForLook.push(object); return; }
    if (object.isMesh && visible) {
      const { geometry, material } = object;
      const one = Array.isArray(material) ? material[0] : material;
      // The rest is little: always drawn, and taken away while looking, as if one could see through it.
      if (geometry.index?.isGLBufferAttribute && geometry.attributes.pos && !one.transparent) sources.push(object);
      else hiddenForLook.push(object);
    }
    for (const child of object.children) visit(child, visible);
  };
  // The rooms of today, furnished as they are: not in the rebuilt abbey. Decided here, as what is laid out below leaves its group.
  for (const { group } of m.openRooms.values()) group.visible = !rebuilt;
  for (const child of [...m.scene.children]) visit(child, true);
  const models = sources.map((mesh, k) => {
    const { geometry } = mesh;
    const { index } = geometry;
    const Type = index.elementSize === 2 ? Uint16Array : Uint32Array;
    const every = read(index.buffer, new Type(index.count), gl.ELEMENT_ARRAY_BUFFER);
    // Only what the page draws of it.
    const ranges = Array.isArray(mesh.material) ? geometry.groups.map(({ start, count }) => [start, count]) : [[0, Math.min(index.count, geometry.drawRange.count)]];
    const whole = new Type(ranges.reduce((sum, [, count]) => sum + count, 0));
    let at = 0;
    for (const [start, count] of ranges) { whole.set(every.subarray(start, start + count), at); at += count; }
    const { pos } = geometry.attributes;
    const stride = pos.data.stride;
    const places = read(pos.data.buffer, new Uint16Array(pos.data.count * stride));
    const material = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material;
    const { lo, sp } = material.uniforms;
    const buffer = gl.createBuffer();
    gl.bindVertexArray(null);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, whole, gl.DYNAMIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, null);
    renderer.resetState();
    const sent = new THREE.GLBufferAttribute(buffer, index.type, 1, index.elementSize, whole.length);
    const many = Boolean(geometry.isInstancedBufferGeometry);
    const tell = teller(material, k + 1);
    // One shape for all its lots: each picture lists those that are in it.
    const own = many ? new THREE.InstancedBufferGeometry() : new THREE.BufferGeometry();
    Object.assign(own.attributes, geometry.attributes);
    if (many) own.instanceCount = geometry.instanceCount;
    own.setIndex(sent);
    own.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e4);
    const lots = [];
    for (let from = 0; from < whole.length; from += many ? whole.length : LOT * 3) {
      const count = many ? whole.length : Math.min(LOT * 3, whole.length - from);
      const box = new THREE.Box3();
      const p = new THREE.Vector3();
      if (!many) {
        for (let i = from; i < from + count; i++) box.expandByPoint(p.set(...[0, 1, 2].map((c) => places[whole[i] * stride + pos.offset + c] / 65535)));
        box.min.multiply(sp.value).add(lo.value);
        box.max.multiply(sp.value).add(lo.value);
      }
      lots.push({ from, many: count, count, start: from, left: count, materialIndex: 0, around: many ? null : box.getBoundingSphere(new THREE.Sphere()) });
    }
    const lotted = new THREE.Mesh(own, [material]);
    lotted.frustumCulled = false;
    m.scene.add(lotted);
    mesh.removeFromParent();
    return { whole, buffer, lots, mesh: lotted, material, tell, marks: new Uint8Array(pos.data.count), fresh: new Type(whole.length) };
  });
  // The nearest first: what they hide is not worked out.
  renderer.setOpaqueSort((a, b) => {
    const near = ({ group }) => (group?.around ? Math.max(0, group.around.center.distanceTo(eye.position) - group.around.radius) : 5000);
    return a.groupOrder - b.groupOrder || a.renderOrder - b.renderOrder || near(a) - near(b) || a.id - b.id;
  });
  const upload = (model, values) => {
    gl.bindVertexArray(null);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, model.buffer);
    gl.bufferSubData(gl.ELEMENT_ARRAY_BUFFER, 0, values);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, null);
  };
  const SIDES = [[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
  const frustum = new THREE.Frustum();
  const folk = m.people?.everyone ?? [];
  const gather = (frame) => {
    m.people.update(frame / FPS, eye, rebuilt);
    for (const one of folk) {
      const { x, y, z } = one.shared.lieu.value;
      one.around = new THREE.Sphere(new THREE.Vector3(x, y, z + one.height), one.h ? 1.25 : 1.1);
      one.stain.shows = one.stain.visible;
    }
  };
  const view = new THREE.Matrix4();
  const aim = ({ x, y, z, yaw }, [front, left, up]) => {
    const [c, s] = [Math.cos(yaw), Math.sin(yaw)];
    eye.position.set(x, y, z);
    if (up) eye.up.set(c, s, 0);
    else eye.up.set(0, 0, 1);
    eye.lookAt(x + front * c - left * s, y + front * s + left * c, z + up);
    eye.updateMatrixWorld();
    frustum.setFromProjectionMatrix(view.multiplyMatrices(eye.projectionMatrix, eye.matrixWorldInverse));
    for (const { meshes, stain, around } of folk) {
      const here = stain.shows && frustum.intersectsSphere(around);
      stain.visible = here;
      for (const { mesh } of meshes) mesh.visible = here;
    }
    for (const { mesh, lots } of models) {
      mesh.geometry.groups = lots.filter(({ left, around }) => left && (!around || frustum.intersectsSphere(around)));
      for (const group of mesh.geometry.groups) group.count = group.left;
      mesh.visible = mesh.geometry.groups.length > 0;
    }
  };
  const told = new THREE.WebGLRenderTarget(LOOK, LOOK, { format: THREE.RGBAIntegerFormat, type: THREE.UnsignedIntType, internalFormat: 'RGBA32UI', minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  const said = new Uint32Array(LOOK * LOOK * 4);
  const seenAt = new Map();
  // Which vertices show from there.
  const lookFrom = (frame) => {
    if (seenAt.has(frame)) return seenAt.get(frame);
    const pose = poses[frame];
    const lists = models.map(() => new Set());
    m.uniforms.pas0.value = (2 * half) / LOOK;
    for (const side of SIDES) {
      aim(pose, side);
      renderer.setRenderTarget(told);
      renderer.clear();
      renderer.render(m.scene, eye);
      renderer.readRenderTargetPixels(told, 0, 0, LOOK, LOOK, said);
      let [a, b] = [0, 0];
      for (let i = 0; i < said.length; i += 4) {
        if (said[i] === a && said[i + 1] === b) continue;
        [a, b] = [said[i], said[i + 1]];
        if (a) lists[a - 1].add(b);
      }
    }
    const found = lists.map((list) => Uint32Array.from(list));
    seenAt.set(frame, found);
    return found;
  };
  // Keeps, for the pictures between two of these, only what shows from one of them, and what touches it.
  window.keep = (frames) => {
    for (const frame of seenAt.keys()) if (!frames.includes(frame)) seenAt.delete(frame);
    const missing = frames.some((frame) => !seenAt.has(frame));
    if (missing) {
      const clear = [renderer.getClearColor(new THREE.Color()), renderer.getClearAlpha()];
      renderer.setClearColor(0, 0);
      const were = hiddenForLook.map((object) => object.visible);
      for (const object of hiddenForLook) object.visible = false;
      for (const model of models) {
        upload(model, model.whole);
        model.mesh.material = [model.tell];
        for (const lot of model.lots) lot.left = lot.many;
      }
      renderer.resetState();
      for (const frame of frames) lookFrom(frame);
      hiddenForLook.forEach((object, i) => { object.visible = were[i]; });
      renderer.setClearColor(...clear);
    }
    let left = 0;
    models.forEach((model, k) => {
      const { whole, fresh, marks } = model;
      marks.fill(0);
      for (const frame of frames) for (const vertex of seenAt.get(frame)[k]) marks[vertex] = 1;
      model.mesh.material = [model.material];
      for (const lot of model.lots) {
        const { from, many: count } = lot;
        let to = from;
        for (let i = from; i < from + count; i += CLUMP * 3) {
          const end = Math.min(i + CLUMP * 3, from + count);
          let shows = false;
          for (let j = i; j < end && !shows; j++) shows = marks[whole[j]] === 1;
          if (!shows) continue;
          fresh.set(whole.subarray(i, end), to);
          to += end - i;
        }
        lot.left = to - from;
        left += (to - from) / 3;
      }
      upload(model, fresh);
    });
    renderer.resetState();
    return left;
  };
  // Everything, to compare.
  window.keepAll = () => {
    for (const model of models) {
      upload(model, model.whole);
      for (const lot of model.lots) lot.left = lot.many;
    }
    renderer.resetState();
  };

  const face = new THREE.WebGLRenderTarget(FACE, FACE, { depthBuffer: false });
  const whole = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, { depthBuffer: false, type: THREE.UnsignedByteType });
  const { develop } = m.lens;
  // A lens darkens its corners: here they would show as the corners of a box.
  const plain = develop.fragmentShader.replace(/c \*= 1\. - \.13 \* smoothstep\([^;]*;/, '');
  if (plain === develop.fragmentShader) throw new Error('coins');
  develop.fragmentShader = plain;
  develop.needsUpdate = true;
  const uniforms = { face: { value: null }, ahead: { value: 0 }, seen: { value: new THREE.Matrix4() }, side: { value: new THREE.Vector3() }, half_: { value: half } };
  const sheet = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.RawShaderMaterial({
    glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, uniforms, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
    vertexShader: 'in vec3 position;out vec2 at;void main(){at=position.xy;gl_Position=vec4(at,0.,1.);}',
    // Straight ahead is the middle of the picture. The faces melt into one another over the little they share.
    fragmentShader: `precision highp float;in vec2 at;uniform sampler2D face;uniform mat4 seen;uniform vec3 side;uniform float ahead,half_;out vec4 o;
float part(vec3 v,vec3 n){float f=dot(v,n);if(f<=0.)return 0.;vec3 r=abs(v-n*f)/f;return clamp((half_-max(r.x,max(r.y,r.z)))/(half_-1./half_),0.,1.);}
void main(){float t=-at.x*3.14159265,b=at.y*1.57079633,a=ahead+t;vec3 v=vec3(cos(t)*cos(b),sin(t)*cos(b),sin(b)),s=vec3(greaterThan(v,vec3(0.)))*2.-1.;
float mine=part(v,side);if(mine<=0.)discard;mine/=part(v,vec3(s.x,0.,0.))+part(v,vec3(0.,s.y,0.))+part(v,vec3(0.,0.,s.z));
vec4 q=seen*vec4(cos(a)*cos(b),sin(a)*cos(b),sin(b),0.);o=vec4(textureLod(face,q.xy/q.w*.5+.5,0.).rgb*mine,mine);}`,
  }));
  sheet.frustumCulled = false;
  const flat = new THREE.Scene().add(sheet);
  const bytes = new Uint8Array(WIDTH * HEIGHT * 4);
  m.target.dispose();
  m.target.samples = 4;
  m.target.setSize(FACE, FACE);
  // All around, nobody is out of sight.
  if (m.people) m.people.frustum = { setFromProjectionMatrix() {}, intersectsSphere: () => true };
  window.film = (frame) => {
    const pose = poses[frame];
    m.uniforms.expo.value = exposures[frame];
    m.uniforms.pas0.value = (2 * half) / FACE;
    aim(pose, SIDES[0]);
    if (rebuilt) { m.church.tiles.follow(eye.position); layTiles(); }
    gather(frame);
    uniforms.ahead.value = pose.yaw;
    const clear = renderer.getClearColor(new THREE.Color());
    renderer.setClearColor(0, 0);
    renderer.setRenderTarget(whole);
    renderer.clear();
    renderer.setClearColor(clear, 1);
    for (const side of SIDES) {
      aim(pose, side);
      renderer.setRenderTarget(m.target);
      renderer.clear();
      renderer.render(m.scene, eye);
      if (rebuilt) {
        m.lens.run(m.lens.apply(m.target, eye, exposures[frame], true), face);
        uniforms.face.value = face.texture;
      } else uniforms.face.value = m.target.texture;
      uniforms.side.value.set(...side);
      uniforms.seen.value.copy(eye.matrixWorldInverse).setPosition(0, 0, 0).premultiply(eye.projectionMatrix);
      renderer.autoClear = false;
      // Only where that face may be: a quarter of the width, or one of the poles.
      const [front, left, up] = side;
      const middle = front < 0 ? 0 : 0.5 - left / 4;
      const [broad, high] = [WIDTH * 0.262, HEIGHT * 0.524];
      const parts = up ? [[0, up > 0 ? HEIGHT * 0.68 : 0, WIDTH, HEIGHT * 0.32]] : [middle, ...(front < 0 ? [1] : [])].map((at) => [at * WIDTH - broad / 2, (HEIGHT - high) / 2, broad, high]);
      for (const [x, y, w, h] of parts) {
        whole.scissor.set(...[x, y, w, h].map(Math.round));
        whole.scissorTest = true;
        renderer.setRenderTarget(whole);
        renderer.render(flat, eye);
      }
      whole.scissorTest = false;
      renderer.autoClear = true;
    }
    renderer.readRenderTargetPixels(whole, 0, 0, WIDTH, HEIGHT, bytes);
    if (frame % 5 === 0) window.gc();
    return bytes;
  };
  // Short of memory, the system stops what draws; the browser starts it again by itself, without the walls.
  let lost = false;
  renderer.domElement.addEventListener('webglcontextlost', () => { lost = true; });
  window.trouble = () => lost || gl.isContextLost();
  window.modelsOf = () => models.reduce((sum, { whole: w }) => sum + w.length / 3, 0);
  return poses.length;
}, { lap, WIDTH, HEIGHT, FPS });

console.log('prêt', ready());
// How often it is looked at what shows: every fifth picture.
const GAP = 5;
const around = (frame, last) => { const list = []; for (let k = Math.floor(frame / GAP) * GAP; k < last + GAP; k += GAP) list.push(Math.min(k, total - 1)); return [...new Set(list)]; };
const keep = (first, last) => page.evaluate((frames) => window.keep(frames), around(first, last));
const shoot = (frame) => page.evaluate(async (n) => { await fetch('/image', { method: 'POST', body: new Blob([window.film(n)]) }); }, frame);
const raw = ['-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${WIDTH}x${HEIGHT}`, '-r', String(FPS), '-i', 'pipe:0', '-vf'];
const encode = async (args, frames) => {
  const ffmpeg = spawn('ffmpeg', [...raw, ...args], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((resolve, reject) => { ffmpeg.on('close', (code) => (code ? reject(new Error(`ffmpeg ${code}`)) : resolve())); });
  film = ffmpeg.stdin;
  for (const frame of frames) await shoot(frame);
  ffmpeg.stdin.end();
  await done;
};
if (only) {
  for (const frame of only.split(',').map(Number)) {
    let time = clock();
    const left = await keep(frame, frame);
    const looked = time();
    time = clock();
    await encode(['vflip', '-frames:v', '1', `${folder}/${lap}-${frame}.png`], [frame]);
    console.log(frame, 'triangles', Math.round(left), 'sur', await page.evaluate(() => window.modelsOf()), 'regard', looked, 'image', time());
    if (process.env.ALL) { await page.evaluate(() => window.keepAll()); time = clock(); await encode(['vflip', '-frames:v', '1', `${folder}/${lap}-${frame}-all.png`], [frame]); console.log('tout', time()); }
  }
} else {
  for (let k = worker; k * PIECE < total; k += workers) {
    const base = `${folder}/${lap}-${String(k).padStart(3, '0')}`;
    if (existsSync(`${base}.mp4`)) continue;
    const time = clock();
    const frames = Array.from({ length: Math.min(PIECE, total - k * PIECE) }, (_, i) => k * PIECE + i);
    const left = await keep(frames[0], frames.at(-1));
    const looked = time();
    await encode(['vflip,scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-threads', '1', '-preset', 'ultrafast', '-crf', '12', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', `${base}.part.mp4`], frames);
    const trouble = await page.evaluate(() => window.trouble());
    if (trouble || !left) throw new Error(`${base} : le dessin a été interrompu, sans doute faute de mémoire. À relancer.`);
    renameSync(`${base}.part.mp4`, `${base}.mp4`);
    console.log(k, Math.round(left), looked, time());
  }
}
await browser.close();
server.close();
