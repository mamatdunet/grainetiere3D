// Films the flight of the drone, picture by picture, with what a page has no time for: motion blur, sunbeams, contact
// shadows, the glow of the windows, denser grass, a lens. The coloured model and its light are those of the site.
//   node film_drone.mjs <address of the built site> <folder> <today|rebuilt> [worker/workers] [second,second,…]
// Writes pieces of two seconds, skipping those already there; with seconds, single pictures to look at.
import { spawn } from 'node:child_process';
import { existsSync, mkdirSync, renameSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';

const { chromium } = createRequire('/opt/node22/lib/node_modules/')('playwright');
const [, , site, folder, lap, share = '0/1', only] = process.argv;
const [WIDTH, HEIGHT, FPS, PIECE] = [1920, 1080, 25, 50];
// So many leaves for each of the model, and their size.
const [LEAVES, LEAF_SIZE] = [4, 0.62];
const [worker, workers] = share.split('/').map(Number);
mkdirSync(folder, { recursive: true });

// The page posts raw pictures here.
let take = null;
const server = createServer((request, response) => {
  response.setHeader('Access-Control-Allow-Origin', '*');
  const parts = [];
  request.on('data', (part) => parts.push(part)).on('end', () => { take?.(Buffer.concat(parts)); response.end(); });
}).listen(0, '127.0.0.1');
await new Promise((resolve) => { server.on('listening', resolve); });

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 640, height: 360 } });
page.setDefaultTimeout(180_000);
page.on('pageerror', (error) => console.log('ERREUR', error.message.slice(0, 300)));
page.on('console', (message) => { if (message.type() === 'error' || message.text().startsWith('film')) console.log(message.text().slice(0, 1500)); });
// Light as it is, squeezed only so that the edges stay smooth: the camera's curve comes last, after the blur and the glow.
await page.route('**/assets/color-*.js', async (route) => {
  const answer = await route.fetch();
  let code = await answer.text();
  const change = (from, to) => {
    if (!from.test(code)) throw new Error(`plus rien à changer : ${from}`);
    code = code.replace(from, to);
  };
  change(/vec3 ton\(vec3 c\)\{[^}]*\}/, 'vec3 ton(vec3 c){c=max(c*expo,0.);return c/(1.+max(c.r,max(c.g,c.b)));}');
  change(/95e3/, '3e5');
  change(/R:\{value:([^}]*)17\}/, 'R:{value:$1 24}');
  // Each big leaf becomes a spray of small ones, no two alike.
  change(/vec3 c=lo\+ce\*sp;if\(cache\(c\)/, `vec3 c=lo+ce*sp;ivec3 g=ivec3(ce*65535.+.5)+gl_InstanceID%${LEAVES}*ivec3(101,57,23);vec3 e=vec3(h1(g),h1(g.yzx+7),h1(g.zxy+31))-.5;if(cache(c)`);
  change(/float s=ta\*1\.2\*mix\(\.42,1\.,smoothstep\(1\.5,16\.,distance\(c,cam\)\)\);/, `float s=ta*${LEAF_SIZE}*(1.+.5*e.x)*mix(.6,1.,smoothstep(1.5,30.,distance(c,cam)));c+=e*ta*2.1;`);
  change(/vec3 t=normalize\(ax\),b=normalize\(bx\);/, 'vec3 t=normalize(normalize(ax)+e.yzx*1.7),b=normalize(bx+e.zxy*1.2);b=normalize(b-t*dot(b,t));');
  change(/C=alb\*alb\*\(max/, 'C=alb*alb*vec3(1.02+.35*e.z,.9,.95-.3*e.z)*(1.+.5*e.y)*(max');
  // So many of them that each has to be quick: nothing for those out of the picture, one look at the shadows for the others.
  change(/vec2 enUV\(vec2 p\)/, 'float ombre1(vec3 p){vec4 q=matO*vec4(p,1.);vec3 s=q.xyz*.5+.5;return step(s.z,textureLod(ombre,s.xy,0.).r);}\nvec2 enUV(vec2 p)');
  change(/vec3 n=normalize\(cross\(t,b\)\);/, 'vec4 f=projectionMatrix*viewMatrix*vec4(P,1.);if(f.w<-1.||max(abs(f.x),abs(f.y))>abs(f.w)*1.1+1.){gl_Position=vec4(2.,2.,2.,1.);return;}vec3 n=normalize(cross(t,b));');
  change(/ombreA\(c\+L\*\.12\)/, 'ombre1(c+L*.12)');
  change(/ombreA\(P\+L\*\.06\)\);gl/, 'ombre1(P+L*.06));gl');
  change(/distance\(P,cam\)<14\./, 'distance(P,cam)<45.');
  await route.fulfill({ response: answer, body: code });
});
await page.route('**/assets/gpu-*.js', async (route) => {
  const answer = await route.fetch();
  const code = await answer.text();
  const once = /(assign\([\w$]+\()1(\),\{repeated)/;
  if (!once.test(code)) throw new Error('plus de feuilles à multiplier');
  await route.fulfill({ response: answer, body: code.replace(once, `$1${LEAVES}$2`) });
});
await page.addInitScript(() => {
  localStorage.setItem('guideSeen', '1');
  const wait = setInterval(() => {
    const scene = window.__nuage?.color.scene;
    if (!scene) return;
    clearInterval(wait);
    // The page itself has nothing to draw any more.
    scene.draw = () => false;
  }, 20);
});
await page.goto(`${site}/?detail=1&drone=1`);
await page.waitForFunction(() => window.__nuage?.cloud);
await page.click('#enter-drone');
await page.setViewportSize({ width: 200, height: 120 });
await page.waitForFunction(() => __nuage.color.scene?.church && __nuage.color.scene.openRooms.size > 3
  && [...__nuage.color.scene.openRooms.values()].every(({ group }) => group.children.length > 0));

const length = await page.evaluate(async ({ lap, WIDTH, HEIGHT, FPS, LEAVES }) => {
  const { renderer, drone, color: { scene: model } } = window.__nuage;
  drone.held = true;
  drone.lap = lap;
  await new Promise((resolve) => { setTimeout(resolve, 300); });
  model.scene.traverse((object) => { if (object.geometry?.attributes.ta) object.geometry.instanceCount *= LEAVES; });
  // Raised then taken away, so that the shadows of all these leaves are cast.
  model.raiseChurch('all');
  if (lap === 'today') model.raiseChurch(null);
  // The rebuilt refectory stands where the shop is: the page hides it at each picture it draws, and draws none here.
  const shop = model.openRooms.get('boutique');
  if (shop) shop.group.visible = lap === 'today';
  const Target = model.target.constructor;
  const Shader = model.copy.constructor;
  const Camera = model.camera.constructor;
  const { Mesh, Matrix4, Vector3, Scene } = (() => {
    const found = {};
    model.scene.traverse((object) => { if (object.isMesh) found.Mesh ??= object.constructor; });
    found.Matrix4 = model.camera.matrixWorld.constructor;
    found.Vector3 = model.camera.position.constructor;
    found.Scene = model.scene.constructor;
    return found;
  })();
  // A full-screen triangle, from the geometry of the grass: any attribute will do, the corners come from gl_VertexID.
  let blade = null;
  model.scene.traverse((object) => { if (object.geometry?.isInstancedBufferGeometry && object.geometry.attributes.r) blade = object.geometry; });
  const Geometry = Object.getPrototypeOf(blade.constructor);
  const triangle = new Geometry();
  triangle.setAttribute('position', blade.attributes.position.clone());
  const HALF = 1016; const LINEAR = 1006; const NEAREST = 1003;
  const target = (w, h, more = {}) => new Target(w, h, { type: HALF, minFilter: LINEAR, magFilter: LINEAR, depthBuffer: false, ...more });
  const depth = new (model.uniforms.ombre.value.constructor)(WIDTH, HEIGHT, 1014);
  depth.minFilter = depth.magFilter = NEAREST;
  const shot = target(WIDTH, HEIGHT, { samples: 4, depthBuffer: true, depthTexture: depth });
  const small = [WIDTH / 2, HEIGHT / 2];
  const [shade, shadeSoft, beams, beamsSoft] = [0, 1, 2, 3].map(() => target(...small));
  const lit = target(WIDTH, HEIGHT);
  const glows = [4, 16].map((k) => [target(Math.ceil(WIDTH / k), Math.ceil(HEIGHT / k)), target(Math.ceil(WIDTH / k), Math.ceil(HEIGHT / k))]);
  const last = new Target(WIDTH, HEIGHT, { depthBuffer: false });
  const shared = {
    tShot: { value: shot.texture }, tDepth: { value: depth }, tShade: { value: shade.texture }, tBeams: { value: beams.texture },
    tFrom: { value: null }, tLit: { value: lit.texture }, tNear: { value: glows[0][0].texture }, tWide: { value: glows[1][0].texture },
    back: { value: new Matrix4() }, before: { value: new Matrix4() }, after: { value: new Matrix4() }, eye: { value: new Vector3() },
    ombre: model.uniforms.ombre, matO: model.uniforms.matO, L: model.uniforms.L, expo: model.uniforms.expo,
    frame: { value: 0 }, room: { value: 0 }, dust: { value: 0 }, step: { value: [0, 0] }, size: { value: [WIDTH, HEIGHT] }, reach: { value: 1 },
  };
  const pass = (body) => new Shader({
    depthTest: false, depthWrite: false, uniforms: shared, glslVersion: '300 es',
    vertexShader: 'out vec2 uvs;void main(){uvs=vec2(gl_VertexID==1?2.:0.,gl_VertexID==2?2.:0.);gl_Position=vec4(uvs*2.-1.,0.,1.);}',
    fragmentShader: `precision highp float;precision highp sampler2D;in vec2 uvs;out vec4 o;
uniform sampler2D tShot,tDepth,tShade,tBeams,tFrom,tLit,tNear,tWide,ombre;uniform mat4 back,before,after,matO;uniform vec3 eye,L;uniform float expo,frame,room,dust,reach;uniform vec2 step_,size;
float grain(vec2 p,float k){return fract(52.9829189*fract(dot(p+5.588238*k,vec2(.06711056,.00583715))));}
float hash(vec2 p,float k){vec3 q=fract(vec3(p.xyx)*.1031+k*.0173);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec3 place(vec2 u){vec4 q=back*vec4(vec3(u,textureLod(tDepth,u,0.).r)*2.-1.,1.);return q.xyz/q.w;}
vec3 light(vec2 u){vec3 c=textureLod(tShot,u,0.).rgb;if(room>.5)return pow(c,vec3(2.2));return c/max(1.-max(c.r,max(c.g,c.b)),.004);}
void main(){${body}}`.replaceAll('step_', 'stepBy'),
  });
  shared.stepBy = shared.step;
  const passes = {
    // How much of the half-space above each point is taken by what stands within 60 cm.
    shade: pass(`vec3 p=place(uvs);float far=length(p-eye);if(far>60.){o=vec4(1.);return;}
vec2 e=1.5/size;vec3 a=place(uvs+vec2(e.x,0.))-p,b=p-place(uvs-vec2(e.x,0.)),c=place(uvs+vec2(0.,e.y))-p,d=p-place(uvs-vec2(0.,e.y));
vec3 n=normalize(cross(dot(a,a)<dot(b,b)?a:b,dot(c,c)<dot(d,d)?c:d));if(dot(n,eye-p)<0.)n=-n;
float r=min(.6*reach/far,.16),sum=0.,turn=grain(gl_FragCoord.xy,0.)*6.283;const int N=14;
for(int i=0;i<N;i++){float k=(float(i)+.5)/float(N),t=turn+float(i)*2.39996;vec2 u=uvs+vec2(cos(t)*size.y/size.x,sin(t))*r*k;if(u.x<0.||u.y<0.||u.x>1.||u.y>1.)continue;
vec3 v=place(u)-p;float l=length(v);sum+=max(dot(v,n)/l-.12,0.)*smoothstep(1.,.35,l/.8);}
o=vec4(vec3(mix(clamp(1.-2.1*sum/float(N),0.,1.),1.,smoothstep(35.,60.,far))),1.);`),
    // Sunlight caught by the dust on the way to each point.
    beams: pass(`vec3 p=place(uvs),d=p-eye;float l=min(length(d),38.);d=normalize(d);float s=0.;const int N=28;float j=grain(gl_FragCoord.xy,0.);
for(int i=0;i<N;i++){vec4 q=matO*vec4(eye+d*l*(float(i)+j)/float(N),1.);vec3 t=q.xyz*.5+.5;s+=step(t.z,texture(ombre,t.xy).r+.0003);}
float m=dot(d,L),g=.55,h=(1.-g*g)/pow(1.+g*g-2.*g*m,1.5)*.25+.18;o=vec4(vec3(s/float(N)*l*h),1.);`),
    soft: pass(`vec2 u=uvs;float here=length(place(u)-eye),w=0.;vec3 c=vec3(0.);for(int i=-4;i<=4;i++){vec2 v=u+stepBy*float(i);float k=exp(-float(i*i)*.12)*exp(-abs(length(place(v)-eye)-here)*3./(1.+here*.12));c+=textureLod(tFrom,v,0.).rgb*k;w+=k;}o=vec4(c/w,1.);`),
    light: pass(`vec3 c=light(uvs);if(room<.5){float a=texture(tShade,uvs).r;c*=mix(vec3(1.),pow(vec3(a),vec3(1.05,1.,.95)),.8);c+=texture(tBeams,uvs).r*dust*expo*vec3(1.,.86,.64);}o=vec4(min(c,vec3(24.)),textureLod(tDepth,uvs,0.).r<1.?1.:0.);`),
    // The shutter stays open for a third of the time between two pictures: each point is smeared along its path on the screen.
    blur: pass(`float z=textureLod(tDepth,uvs,0.).r;vec4 q=back*vec4(vec3(uvs,z)*2.-1.,1.);q/=q.w;vec4 a=before*q,b=after*q;vec2 u=a.xy/max(a.w,.02)*.5+.5,v=b.xy/max(b.w,.02)*.5+.5;
vec2 m=v-u;float l=length(m*size);m*=min(1.,150./max(l,1.));if(l<1.){o=textureLod(tLit,uvs,0.);return;}
int n=int(clamp(l/3.,4.,18.));float j=hash(gl_FragCoord.xy,frame);vec4 c=vec4(0.);float w=0.;for(int i=0;i<n;i++){vec2 t=uvs+m*((float(i)+j)/float(n)-.5);if(t.x<0.||t.y<0.||t.x>1.||t.y>1.)continue;c+=textureLod(tLit,t,0.);w+=1.;}
o=w>0.?c/w:textureLod(tLit,uvs,0.);`),
    glow: pass(`vec3 c=vec3(0.);for(int y=-1;y<=2;y++)for(int x=-1;x<=2;x++){vec3 t=textureLod(tFrom,uvs+(vec2(x,y)-.5)*stepBy,0.).rgb;c+=t*(reach>1.5?1.:smoothstep(.8,2.6,max(t.r,max(t.g,t.b))));}o=vec4(c/16.,1.);`),
    spread: pass(`vec3 c=vec3(0.);float w=0.;for(int i=-7;i<=7;i++){float k=exp(-float(i*i)*.05);c+=textureLod(tFrom,uvs+stepBy*float(i),0.).rgb*k;w+=k;}o=vec4(c/w,1.);`),
    // A wide lens and a small sensor.
    camera: pass(`vec2 p=(uvs-.5)*vec2(size.x/size.y,1.);float r=dot(p,p);vec2 f=(1.+.115*r)/(1.+.115*1.04)*vec2(1.);vec2 u=.5+p*f*vec2(size.y/size.x,1.),e=(u-.5)*r*.0011;
vec3 c=vec3(textureLod(tFrom,u+e,0.).r,textureLod(tFrom,u,0.).g,textureLod(tFrom,u-e,0.).b);vec2 x=1./size;
vec3 s=(textureLod(tFrom,u+vec2(x.x,0.),0.).rgb+textureLod(tFrom,u-vec2(x.x,0.),0.).rgb+textureLod(tFrom,u+vec2(0.,x.y),0.).rgb+textureLod(tFrom,u-vec2(0.,x.y),0.).rgb)*.25;c=max(c+(c-s)*.22,0.);
c+=texture(tNear,u).rgb*.10+texture(tWide,u).rgb*.13;c*=1.-.30*smoothstep(.12,1.05,r);
if(room<.5){c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);c=pow(clamp(c,0.,1.),vec3(1./2.2));float g=dot(c,vec3(.299,.587,.114));c=mix(vec3(g),c,.9);float v=clamp((c.g-max(c.r,c.b))*4.5,0.,1.);c=mix(c,mix(vec3(g),c,.68)*vec3(1.05,.965,1.),v);c=mix(c,c*c*(3.-2.*c),.2);c*=mix(vec3(.985,1.,1.02),vec3(1.015,1.,.975),g);}else c=pow(clamp(c,0.,1.),vec3(1./2.2));
float g=dot(c,vec3(.333)),k=hash(gl_FragCoord.xy,frame)+hash(gl_FragCoord.yx+31.,frame)-1.;c+=k*.022*(1.-.6*g);o=vec4(c,textureLod(tFrom,u,0.).a);`),
  };
  // Only the leaves in view are sent, picture by picture: most of them are behind.
  let leaves = null;
  model.scene.traverse((object) => { if (object.geometry?.attributes.ta) leaves = object; });
  const gl = renderer.getContext();
  const { buffer } = leaves.geometry.attributes.ce.data;
  const count = leaves.geometry.instanceCount / LEAVES;
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  const all = new Uint8Array(gl.getBufferParameter(gl.ARRAY_BUFFER, gl.BUFFER_SIZE));
  gl.getBufferSubData(gl.ARRAY_BUFFER, 0, all);
  gl.bindBuffer(gl.ARRAY_BUFFER, null);
  const stride = all.length / count;
  const packed = new DataView(all.buffer);
  const kept = new Uint8Array(all.length);
  const { lo, sp } = leaves.material.uniforms;
  const places = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) {
    ['x', 'y', 'z'].forEach((axis, k) => { places[3 * i + k] = lo.value[axis] + (packed.getUint16(i * stride + 2 * k, true) / 65535) * sp.value[axis]; });
  }
  const sendLeaves = (view) => {
    const m = view.elements;
    // The four sides of what is seen, two metres wider.
    const sides = [[0, 1], [0, -1], [1, 1], [1, -1]].map(([row, sign]) => {
      const side = [0, 1, 2, 3].map((k) => m[4 * k + 3] + sign * m[4 * k + row]);
      const size = Math.hypot(side[0], side[1], side[2]);
      return side.map((value) => value / size);
    });
    let n = 0;
    for (let i = 0; i < count; i++) {
      const [x, y, z] = [places[3 * i], places[3 * i + 1], places[3 * i + 2]];
      if (sides.some(([a, b, c, d]) => a * x + b * y + c * z + d < -2)) continue;
      kept.set(all.subarray(i * stride, (i + 1) * stride), n * stride);
      n++;
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, kept, 0, n * stride);
    gl.bindBuffer(gl.ARRAY_BUFFER, null);
    leaves.geometry.instanceCount = n * LEAVES;
    leaves.visible = n > 0;
  };
  const mesh = new Mesh(triangle, passes.shade);
  mesh.frustumCulled = false;
  const stage = new Scene();
  stage.add(mesh);
  const flat = new Camera();
  const run = (name, output, from = null, step = [0, 0], reach = 1) => {
    mesh.material = passes[name];
    shared.tFrom.value = from?.texture ?? null;
    shared.step.value = step;
    shared.reach.value = reach;
    renderer.setRenderTarget(output);
    renderer.render(stage, flat);
  };

  const { poseAt, lengthOf, roomAt } = drone;
  const eye = new Camera(72, WIDTH / HEIGHT, 0.12, 4000);
  eye.up.set(0, 0, 1);
  const aim = (seconds) => {
    // Straight on before the first picture and after the last.
    const [x, y, z, yaw, pitch, lean] = poseAt(lap, seconds);
    eye.position.set(x, y, z);
    eye.lookAt(x + Math.cos(yaw) * Math.cos(pitch), y + Math.sin(yaw) * Math.cos(pitch), z + Math.sin(pitch));
    eye.rotateZ(lean);
    eye.updateMatrixWorld();
  };
  // Half the time the shutter stays open, in pictures.
  const OPEN = 0.17;
  const seen = () => new Matrix4().multiplyMatrices(eye.projectionMatrix, eye.matrixWorldInverse);
  // The exposure follows the light of the places, as a camera does, always the same whichever piece is filmed.
  const exposures = [];
  let exposure = null;
  for (let i = 0; i <= lengthOf(lap) * FPS + 1; i++) {
    aim(i / FPS);
    // A little ahead: it is what is in front that counts.
    const wanted = model.wantedExposure(eye.position) * (model.standing && model.church.roomAt(eye.position) && eye.position.z < 9 ? 1.2 : 1);
    exposure = exposure === null ? wanted : exposure * (wanted / exposure) ** (1 - Math.exp(-3.2 / FPS));
    exposures.push(exposure);
  }
  const picture = (seconds, place, frame) => {
    const { uniforms } = model;
    const room = model.rooms.get(place);
    eye.near = room ? 0.05 : 0.1;
    eye.fov = 72;
    eye.updateProjectionMatrix();
    aim(Math.max(seconds - OPEN / FPS, 0));
    shared.before.value = seen();
    aim(seconds + OPEN / FPS);
    shared.after.value = seen();
    aim(seconds);
    shared.back.value = seen().invert();
    shared.eye.value.copy(eye.position);
    model.camera.position.copy(eye.position);
    model.camera.quaternion.copy(eye.quaternion);
    uniforms.expo.value = exposures[Math.min(frame, exposures.length - 1)];
    uniforms.pas0.value = (2 * Math.tan((72 * Math.PI) / 360)) / HEIGHT;
    shared.frame.value = frame % 997;
    shared.room.value = room ? 1 : 0;
    // More dust to be seen under the vaults than in the open.
    const inside = model.standing && model.church.roomAt(eye.position);
    shared.dust.value = eye.position.z > 9 ? 0.0012 : inside ? 0.02 : 0.004;
    if (!room) sendLeaves(seen());
    renderer.setRenderTarget(shot);
    renderer.clear();
    renderer.render(room ? room.scene : model.scene, eye);
    if (!room) {
      const [w, h] = small;
      run('shade', shade);
      run('soft', shadeSoft, shade, [1 / w, 0]);
      run('soft', shade, shadeSoft, [0, 1 / h]);
      run('beams', beams);
      run('soft', beamsSoft, beams, [1.5 / w, 0]);
      run('soft', beams, beamsSoft, [0, 1.5 / h]);
    }
    run('light', lit);
    run('blur', shot2);
    let from = shot2;
    glows.forEach(([a, b], i) => {
      run('glow', a, from, [1 / from.width, 1 / from.height], i + 1);
      for (let k = 0; k < 2; k++) {
        run('spread', b, a, [1 / a.width, 0]);
        run('spread', a, b, [0, 1 / a.height]);
      }
      from = a;
    });
    run('camera', last, shot2);
    const bytes = new Uint8Array(WIDTH * HEIGHT * 4);
    renderer.readRenderTargetPixels(last, 0, 0, WIDTH, HEIGHT, bytes);
    return bytes;
  };
  const shot2 = target(WIDTH, HEIGHT);
  // Going through the door of a room with a model of its own, one picture melts into the other.
  const MELT = 5;
  // A room's own model has holes, and nothing behind its door: the abbey around shows through them.
  const whole = (seconds, place, frame) => {
    const bytes = picture(seconds, place, frame);
    if (!model.rooms.get(place)) return bytes;
    const around = picture(seconds, undefined, frame);
    for (let i = 0; i < bytes.length; i += 4) {
      const part = bytes[i + 3] / 255;
      if (part < 1) for (let k = i; k < i + 3; k++) bytes[k] = bytes[k] * part + around[k] * (1 - part);
    }
    return bytes;
  };
  window.film = (frame) => {
    const seconds = frame / FPS;
    const place = roomAt(lap, seconds);
    const bytes = whole(seconds, place, frame);
    for (let k = 1; k <= MELT; k++) {
      const was = roomAt(lap, Math.max(seconds - k / FPS, 0));
      if (was === place) continue;
      const other = whole(seconds, was, frame);
      const part = k / (MELT + 1);
      for (let i = 0; i < bytes.length; i++) bytes[i] = bytes[i] * part + other[i] * (1 - part);
      break;
    }
    return bytes;
  };
  return lengthOf(lap);
}, { lap, WIDTH, HEIGHT, FPS, LEAVES });

const { port } = server.address();
const shoot = (frame) => {
  const got = new Promise((resolve) => { take = resolve; });
  return page.evaluate(([n, url]) => fetch(url, { method: 'POST', body: window.film(n) }).then(() => {}), [frame, `http://127.0.0.1:${port}/`]).then(() => got);
};
const raw = ['-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${WIDTH}x${HEIGHT}`, '-r', String(FPS), '-i', '-', '-vf', 'vflip'];
const encode = async (args, frames) => {
  const ffmpeg = spawn('ffmpeg', [...raw, ...args], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((resolve, reject) => { ffmpeg.on('close', (code) => (code ? reject(new Error(`ffmpeg ${code}`)) : resolve())); });
  for (const frame of frames) if (!ffmpeg.stdin.write(await shoot(frame))) await new Promise((resolve) => { ffmpeg.stdin.once('drain', resolve); });
  ffmpeg.stdin.end();
  await done;
};
const began = Date.now();
if (only) {
  for (const second of only.split(',')) {
    const start = Date.now();
    await encode(['-frames:v', '1', '-q:v', '2', `${folder}/${lap}-${second}.jpg`], [Math.round(second * FPS)]);
    console.log(second, ((Date.now() - start) / 1000).toFixed(1));
  }
  // The first one also pays for the shaders.
  console.log(`${lap} : ${((Date.now() - began) / 1000 / only.split(',').length).toFixed(1)} s par image`);
} else {
  const total = Math.floor(length * FPS);
  for (let start = worker * PIECE; start < total; start += PIECE * workers) {
    const name = `${folder}/${lap}-${String(start / PIECE).padStart(3, '0')}.mp4`;
    if (existsSync(name)) continue;
    const frames = Array.from({ length: Math.min(PIECE, total - start) }, (_, i) => start + i);
    await encode(['-c:v', 'libx264', '-preset', 'fast', '-crf', '12', '-pix_fmt', 'yuv420p', `${name}.part.mp4`], frames);
    renameSync(`${name}.part.mp4`, name);
  }
  writeFileSync(`${folder}/${lap}-${worker}.fini`, '');
}
await browser.close();
server.close();
