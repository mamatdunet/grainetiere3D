// The whole abbey, rebuilt or as it stands, for a headset: two eyes to draw 72 times a second on the chip of a phone. The coloured model and
// the rebuilt parts would be far too much: these are made from them (see pipeline/headset_model.mjs), already sorted, with
// the light of each place in it. How stone, plaster or tiles are laid, which the other shaders work out at every picture,
// is painted once on arrival, by the same functions, and repeats. The people, the grass and the leaves are the same.
import * as THREE from 'three';
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import { Church } from './church.js';
import { COLOR_ROOMS, FILES } from './color-files.js';
import { ColorScene } from './color.js';
import {
  COMMON, DEPTH_ONLY, GRASS_FRAGMENT, GRASS_VERTEX, GROWN_DEPTH, GROWN_FRAGMENT, GROWN_VERTEX, headsetCommon, RELIEF, SKY_FRAGMENT, SKY_VERTEX, STONES,
} from './color-shaders.js';
import { Floor } from './floor.js';
import { forgetPlaces, forgetScene, sendPicture, sendVertices, unpackIndex, unpackVertices } from './gpu.js';
import { Tiles } from './tiles.js';

const VERTEX_BYTES = 20;
const TREE_BYTES = 16;
const TILE_BYTES = 12;
const ROOM_VERTEX_BYTES = 12;
const GROUND = { width: 500, depth: 475 };
// The map of the rooms: a value every 10 cm.
const FLOOR_CELLS = 630 * 700;
const SHADOWS = 4096;
const SKY_SIZE = 1024;
const PAINTED = 1024;
// What repeats, in the order of LAYER in headset_model.mjs: after how many metres, across and up. Whole numbers of courses.
const REPEATS = [[4.4, 4.4], [4.4, 4.32], [4.1, 4.4], [4.08, 4.08], [3.9, 4.08], [4.2, 4.32], [2, 2], [5, 5], [3, 3], [2, 2], [4.4, 4.4], [4.4, 4.4], [4.2, 4.14], [6.2, 4.2]];
// Trees stand in lots of this many metres; nearer than this, they have all their leaves.
const LOT = 30;
const TREES_NEAR = 26;
// Farther than this from a piece of the abbey, a simpler one takes its place.
const FINE_NEAR = 13;
// How far roofs are laid tile by tile, and how near these have all their thickness; the others are painted.
const TILES = { reach: { value: 17 }, close: 3 };
const GRASS = { blades: 14_000, reach: 9 };
const WOODS = { trees: 300, leaves: 80, size: 5.6 };
const ROOMS_NEAR = { reach: 14, leave: 20, closer: 2, most: 3 };
// Wide enough for both eyes and a quick turn of the head.
const VIEW = 125;
// Given up one after the other when the headset cannot keep up.
const SPARED = ['grass', 'leaves', 'trees', 'detail', 'people'];

const REPEAT_SIZES = `const vec2 S[${REPEATS.length}]=vec2[](${REPEATS.map((size) => `vec2(${size.map((x) => x.toFixed(3)).join()})`).join()});`;

// amb: the light of the place, the root of an eighth; sun: 4 × the plane stones are laid along + how the sun comes (see the model).
const WORLD_VERTEX = /* glsl */ `in vec3 pos,nor,alb,amb;in float mat,sun;uniform vec3 lo,sp;uniform mat4 viewMatrix,projectionMatrix;
${REPEAT_SIZES}
out vec3 U,A,I,D,O;out vec4 F;
void main(){vec3 P=lo+pos*sp,n=normalize(nor),q=vec3(enUV(P.xy),P.z);int m=int(mat+.5),f=int(sun+.5),plane=f/4,s=f-plane*4;
 // The two sides of a cloth, a little apart (see CHURCH_VERTEX).
 if(m==9)P+=n*.003;
 vec2 g=plane==0?q.yz:plane==1?q.xz:q.xy;if(m==5&&plane<2)g.y*=1.35;U=vec3(g/S[m],float(m));
 A=alb*alb*2.;I=amb*amb*8.;if(s==3)I/=expo;
 float nl=dot(n,L);D=nl*(s==1?SOL:s==2?SOL*vec3(.62,.54,.42)*retenu():vec3(0.));
 O=(matO*vec4(P+L*.06+n*(nl>0.?.05:0.),1.)).xyz*.5+.5;
 vec3 d=P-cam;float l=length(d);d/=l;float h=1.-exp(-max(l-45.,0.)*.00095),t=clamp(dot(d,L),0.,1.);F=vec4((vec3(.62,.70,.80)+vec3(.55,.36,.12)*t*t*t)*.85*h,1.-h);
 gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
`;
const WORLD_FRAGMENT = /* glsl */ `in vec3 U,A,I,D,O;in vec4 F;uniform sampler2DArray matieres;out vec4 o;
void main(){vec3 t=texture(matieres,U).rgb;t*=t*2.;
 // Seen from afar, what repeats must not show: the same picture, much larger, lightens and darkens it.
 float w=texture(matieres,vec3(U.xy*.137+.31,8.)).g;t*=.55+.64*w;
#ifdef LOIN
 vec3 c=A*t*(I+max(D,0.));
#else
 vec3 c=A*t*(I+(D.r>0.?D*texture(ombre,O):vec3(0.)));
#endif
 o=vec4(ton(c*F.a+F.rgb),1.);}
`;
const CASTER_VERTEX = /* glsl */ `in vec3 pos;uniform vec3 lo,sp;uniform mat4 viewMatrix,projectionMatrix;void main(){gl_Position=projectionMatrix*viewMatrix*vec4(lo+pos*sp,1.);}`;

const WHOLE_VERTEX = 'out vec2 uvs;void main(){uvs=vec2(gl_VertexID==1?2.:0.,gl_VertexID==2?2.:0.);gl_Position=vec4(uvs*2.-1.,0.,1.);}';
// One way of laying stone at a time, seen flat, as an even light from above left would show its relief. Its edges are blended into
// those of the next one.
const PAINT_FRAGMENT = /* glsl */ `in vec2 uvs;out vec4 o;uniform int k;uniform sampler2D pierre,granit,enduit;vec3 P;
${REPEAT_SIZES}
${RELIEF}${STONES}
float fb(vec3 p,float s){float r=0.,a=.55;for(int i=0;i<4;i++){r+=a*(vn(p*s)-.5);s*=2.13;a*=.6;}return r*2.;}
void lay(vec2 p,out vec3 a,out float H,out vec3 pente,out vec3 n){bool sol=k==2||k==3||(k>7&&k!=11);float poli;pente=vec3(0.);H=0.;
 vec3 q=sol?vec3(p+vec2(40.8,44.),3.):vec3(p.x+31.2,7.,p.y+(k==1||k==5?43.2:k==4?40.8:44.)),m=sol?vec3(0.,0.,1.):vec3(0.,-1.,0.),w=abs(m);const float fp=.004,net=1.,fin=.4;n=m;
 if(k==0)moellon(q,w,fp,net,fin,a,H,pente);
 else if(k==1)taille(q,w,m,fp,net,fin,a,H);
 else if(k==2){q.x=p.x;dalles(q,w,fp,net,fin,a,H,n,poli);}
 else if(k==3){vec2 t=q.xy/.17;ivec2 c=ivec2(floor(t));float id=h1(ivec3(c,2)),j=max(trait(t.x,.028,fp/.17),trait(t.y,.028,fp/.17));vec3 e=((c.x+c.y)&1)==0?vec3(.40,.175,.095):vec3(.29,.135,.08);if(id>.93)e=vec3(.16,.10,.075);a=e*(.78+.44*id)*mix(vec3(1.),tri(enduit,q,w,1.1),.6);a=mix(a,vec3(.30,.25,.19),j*.7);a*=.85+.3*vn(q*1.1);H=.006*vn(q*3.)-.002*j;n=normalize(n+vec3(h1(ivec3(c,5))-.5,h1(ivec3(c,6))-.5,0.)*.05);}
 else if(k==4||k==10){vec3 en=tri(enduit,q,w,.42);a=vec3(.66,.60,.50)*mix(vec3(1.),en,.38);H=.022*vn(q*2.1)+.007*vn(q*6.3)+fin*.0016*vn(q*38.);a*=1.+.16*(vn(q*.55)+.5*vn(q*1.7)-.75);
  if(k==4){float z=(p.y+.22)/.34,r=floor(z),j=max(trait(z,.013,fp/.34),trait(p.x/.78+.5*mod(r,2.),.006,fp/.78)*step(.02,fract(z)));a=mix(a,vec3(.40,.17,.095),j*.42*smoothstep(.2,.7,vn(q*1.3)+.35));}}
 else if(k==5){float t=p.x/.21,l=p.y/.36,id=h1(ivec3(int(floor(t)),int(floor(l)),1)),x=fract(t)-.5;a=vec3(.36,.17,.09)*(.72+.6*id)*mix(vec3(1.),vec3(1.05,.92,.8),h1(ivec3(int(floor(t)),int(floor(l)),5)));a*=(.62+.5*cos(x*6.28))*(.75+.25*smoothstep(0.,.18,fract(l)));H=.012*id+.010*smoothstep(0.,.14,fract(l));a*=.8+.4*vn(q*.8);}
 else if(k==6){float ve=vn(q*vec3(26.,26.,2.5)),fi=vn(q*vec3(4.,4.,60.));a=vec3(.115,.062,.032)*(1.+.8*(ve-.5))*(1.+.4*(fi-.5));H=.0035*ve;}
 else if(k==7){vec2 c=mat2(1.,1.,-1.,1.)*vec2(p.x*1.5,p.y)*5.6;float pl=max(trait(c.x,.05,fp*8.),trait(c.y,.05,fp*8.)),h=h1(ivec3(floor(c),3)),bd=trait(p.y*1.6,.02,fp*1.6);a=mix(vec3(.9,.94,.86),h<.12?vec3(.55,.75,1.):h>.9?vec3(1.,.82,.45):vec3(.84,.95,.9),.75)*(.75+.4*h1(ivec3(floor(c),9)))*(1.-.86*max(pl,bd));}
 // What the laser saw keeps its own colour: only its stones are laid here, then the uneven slabs of today's ways.
 else if(k==11){float t=texture(pierre,vec2(p.x,-p.y)/4.4).r;H=.024*t;a=vec3((1.+1.15*clamp((t*255.-128.)/210.,-.5,.45))*(1.+.14*fb(q,30.)));}
 else if(k==12){vec2 g=p+.03*vec2(vn(q*5.),vn(q*5.+7.));float r=floor(g.y/.46),x=g.x+h1(ivec3(int(r),3,1))*.9,s=.62+.22*h1(ivec3(int(r),5,2)),c=floor(x/s);vec2 e=vec2(x-c*s,g.y-r*.46);e=min(e,vec2(s,.46)-e);
  float id=h1(ivec3(int(c),int(r),9)),j=smoothstep(.004,.022,min(e.x,e.y)+.012*vn(q*23.)-.004);a=vec3(1.10,1.,.80)*(.78+.36*id)*mix(.68,1.,j)*mix(vec3(.88,.97,.76),vec3(1.),j);H=.010*j+.008*id*j+.004*vn(q*11.);}
 else if(k==8)a=vec3(1.+.6*fb(q,7.));
 else if(k==13){float b=floor(p.y/.21),l=p.x/3.1+h1(ivec3(int(b),4,1)),id=h1(ivec3(int(b),int(floor(l)),2)),j=max(trait(p.y/.21,.012,fp/.21),trait(l,.0012,fp/3.1)),ve=vn(q*vec3(3.,34.,8.)+id*9.);a=vec3(.17,.098,.054)*(.68+.6*id)*(1.+.7*(ve-.5))*(1.-.75*j);H=.0025*ve+.004*id-.006*j;}
 else a=vec3(1.+.3*(vn(q*7.)-.5)+.4*(vn(q*70.)-.5));}
void main(){vec2 s=S[k],p=uvs*s,b=smoothstep(.88,1.,uvs);vec3 a=vec3(0.),pente=vec3(0.),n=vec3(0.);float H=0.;
 for(int y=0;y<2;y++)for(int x=0;x<2;x++){float f=(x==0?1.-b.x:b.x)*(y==0?1.-b.y:b.y);if(f<=0.)continue;vec3 c,e,m;float h;lay(p-vec2(x,y)*s,c,h,e,m);a+=c*f;H+=h*f;pente+=e*f;n+=m*f;}
 bool sol=k==2||k==3||(k>7&&k!=11);vec3 n0=sol?vec3(0.,0.,1.):vec3(0.,-1.,0.);P=sol?vec3(p,0.):vec3(p.x,0.,p.y);n=normalize(n);n=relief(n,H);n=normalize(n-pente+dot(pente,n0)*n0);
 a*=clamp(1.+1.2*dot(n-n0,normalize(sol?vec3(-.4,.4,.8):vec3(-.4,-.75,.55))),.5,1.5);o=vec4(sqrt(clamp(a*.5,0.,1.)),1.);}
`;

const SKY_LIGHT = SKY_FRAGMENT.replace('ton(c)', 'c');
if (SKY_LIGHT === SKY_FRAGMENT) throw new Error('sky');
// The picture of a sky is seen from inside: left and right change sides.
const PAINTED_SKY_FRAGMENT = 'in vec3 P;uniform samplerCube ciel;out vec4 o;void main(){o=vec4(ton(texture(ciel,vec3(-P.x,P.yz)).rgb),1.);}';
// The grass keeps off what is hidden, told apart by the ground's own map.
const LAWN_VERTEX = GRASS_VERTEX.replace('if(preau(enUV(g)))e.a=min(e.a,.04);', 'if(e.a<.99&&preau(enUV(g)))e.a=min(e.a,.04);');
if (LAWN_VERTEX === GRASS_VERTEX) throw new Error('lawn');

const pause = () => new Promise((resolve) => { setTimeout(resolve, 0); });
const vector = (values) => new THREE.Vector3(...values);

export class HeadsetScene extends ColorScene {
  // rebuilt: whether it is the abbey of the past, or the one of today.
  constructor(renderer, suns, rebuilt = true) {
    super(renderer, { ...suns, light: true });
    this.sun.copy(this.suns[Number(rebuilt)]);
    this.standing = rebuilt ? 'all' : null;
    this.file = rebuilt ? 'casque' : 'casque-aujourdhui';
    // Pictures drawn once, given back with the rest.
    this.targets = [];
    this.roomsNear = ROOMS_NEAR;
    this.woods = WOODS;
    this.spared = 0;
    // Its own pictures, drawn aside while the headset is on.
    this.camera.fov = VIEW;
    this.camera.near = 0.05;
    this.camera.far = 4000;
    this.camera.updateProjectionMatrix();
  }

  // Off the headset: three.js would otherwise put its eyes in place of ours.
  aside(paint) {
    const { renderer } = this;
    const [worn, before, clears] = [renderer.xr.enabled, renderer.getRenderTarget(), renderer.autoClear];
    const face = renderer.getActiveCubeFace();
    renderer.xr.enabled = false;
    renderer.autoClear = true;
    paint(renderer);
    renderer.setRenderTarget(before, face);
    renderer.autoClear = clears;
    renderer.xr.enabled = worn;
  }

  async build() {
    const plan = await this.read(`${this.file}.json`, 'json');
    const response = await fetch(FILES[`./color/${this.file}.bin`]);
    if (!response.ok) throw new Error(`${this.file}.bin : ${response.status}`);
    const data = new Uint8Array((([start, length]) => start + length + 3)(plan.floor ?? plan.walk.storeys.at(-1)[1]));
    let got = 0;
    for (const reader = response.body.getReader(); ;) {
      const { done, value } = await reader.read();
      if (done) break;
      data.set(value, got);
      got += value.length;
      this.progress = 0.9 * Math.min(got / data.length, 1);
    }
    await MeshoptDecoder.ready;
    const slice = ([start, length]) => data.subarray(start, start + length);
    const anisotropy = Math.min(4, this.renderer.capabilities.getMaxAnisotropy());
    this.picture = async (name) => {
      const made = new THREE.Texture(await createImageBitmap(await this.read(name, 'blob')));
      made.wrapS = made.wrapT = THREE.RepeatWrapping;
      made.flipY = false;
      made.anisotropy = anisotropy;
      sendPicture(this.renderer, made);
      return made;
    };
    const [pierre, granit, enduit, feuilles, ecorce] = await Promise.all(['pierre.jpg', 'eglise-granit.jpg', 'eglise-enduit.jpg', 'feuilles.webp', 'ecorce.jpg'].map(this.picture));

    // The sun does not move here: its shadows are cast once, softened by the graphics card when it reads them.
    const depth = new THREE.DepthTexture(SHADOWS, SHADOWS, THREE.UnsignedShortType);
    depth.compareFunction = THREE.LessEqualCompare;
    depth.minFilter = depth.magFilter = THREE.LinearFilter;
    const shadow = new THREE.WebGLRenderTarget(SHADOWS, SHADOWS, { format: THREE.RedFormat, depthTexture: depth });
    this.targets.push(shadow);
    const sunCamera = new THREE.OrthographicCamera(-75, 75, 75, -75, 1, 320);
    sunCamera.up.set(0, 0, 1);
    sunCamera.position.set(0, 10, 0).addScaledVector(this.sun, 160);
    sunCamera.lookAt(0, 10, 0);
    sunCamera.updateMatrixWorld();
    this.uniforms = {
      L: { value: this.sun },
      cam: { value: this.camera.position },
      ombre: { value: depth },
      matO: { value: new THREE.Matrix4().multiplyMatrices(sunCamera.projectionMatrix, sunCamera.matrixWorldInverse) },
      expo: { value: this.exposure },
      pas0: { value: 0.0012 },
      pierre: { value: pierre },
      // The people look for these; they cast no moving shadow here.
      ombreG: { value: null },
      matG: { value: new THREE.Matrix4() },
      gens: { value: 0 },
    };
    const common = headsetCommon(this.standing);
    const material = (vertex, fragment, uniforms = {}, defines = {}, settings = {}) => new THREE.RawShaderMaterial({
      glslVersion: THREE.GLSL3,
      vertexShader: common + vertex,
      fragmentShader: `${common}uniform float pas0;\n${fragment}`,
      uniforms: { ...this.uniforms, ...uniforms },
      defines,
      side: THREE.DoubleSide,
      ...settings,
    });
    this.material = material;
    const matieres = await this.paint({ pierre: { value: pierre }, granit: { value: granit }, enduit: { value: enduit } }, anisotropy);
    granit.dispose();
    enduit.dispose();
    this.leafPictures = { feuilles: { value: feuilles }, ecorce: { value: ecorce } };

    const place = (geometry, drawn, shadowed, culled = true) => {
      for (const [scene, chosen] of [[this.scene, drawn], [this.shadows, shadowed]]) {
        if (!chosen) continue;
        const mesh = new THREE.Mesh(geometry, chosen);
        mesh.frustumCulled = culled;
        scene.add(mesh);
      }
      return this.scene.children.at(-1);
    };
    const near = { lo: { value: vector(plan.lo) }, sp: { value: vector(plan.sp) } };
    const far = { lo: { value: vector(plan.farLo) }, sp: { value: vector(plan.farSp) } };
    const world = material(WORLD_VERTEX, WORLD_FRAGMENT, { ...near, matieres });
    const distant = material(WORLD_VERTEX, WORLD_FRAGMENT, { ...far, matieres }, { LOIN: 1 });
    const caster = material(CASTER_VERTEX, DEPTH_ONLY, near);
    const pieces = new Map(plan.parts.map(({ n, lo: low, hi: high }) => [n, { around: new THREE.Box3(vector(low), vector(high)), meshes: [] }]));
    for (const [parts, drawn, shadowed] of [[plan.parts, world, caster], [plan.coarse, world, null], [plan.far, distant, null]]) {
      for (const part of parts) {
        const attribute = sendVertices(this.renderer, unpackVertices(part.v, VERTEX_BYTES, slice(part.vb)), VERTEX_BYTES);
        const index = unpackIndex(this.renderer, part.i, part.v, slice(part.ib));
        const geometry = (count) => {
          const made = new THREE.BufferGeometry();
          made.setAttribute('pos', attribute('u16', 3, 0, true));
          made.setAttribute('amb', attribute('u16', 3, 3, true));
          made.setAttribute('nor', attribute('i8', 3, 12, true));
          made.setAttribute('mat', attribute('u8', 1, 15, false));
          made.setAttribute('alb', attribute('u8', 3, 16, true));
          made.setAttribute('sun', attribute('u8', 1, 19, false));
          made.setIndex(index);
          made.setDrawRange(0, count);
          made.boundingSphere = new THREE.Box3(vector(part.lo), vector(part.hi)).getBoundingSphere(new THREE.Sphere());
          return made;
        };
        const mesh = place(geometry(part.i), drawn, null);
        if (drawn === world) pieces.get(part.n).meshes.push(mesh);
        // The panes let the sun through.
        if (shadowed) place(geometry(part.solid), null, shadowed, false);
      }
      await pause();
    }

    this.pieces = [...pieces.values()];
    if (plan.tiles) {
      const { v, at, blocks } = plan.tiles;
      this.tiles = new Tiles(this.renderer, { blocks }, unpackVertices(v, TILE_BYTES, slice(at)), material, near);
      Object.assign(this.tiles, TILES);
      this.scene.add(this.tiles.group);
    }

    this.addLeaves({ leaves: plan.leaves }, slice(plan.leafb), place, material, near);
    this.leaves = this.scene.children.at(-1);
    this.plant(plan.trees, slice, place, material);
    this.addDistantTrees(place, material);
    await pause();
    this.readGround(plan, slice, place, material);
    if (this.standing) this.church = Object.assign(Object.create(Church.prototype), { part: 'all', corner: plan.corner, floor: this.grid(slice(plan.floor), FLOOR_CELLS), rooms: plan.roomsThen });
    // From the ground up: one floor for each storey.
    this.floors = this.standing ? [await Floor.load()]
      : plan.walk.storeys.map((maps) => new Floor(plan.walk, ...maps.map((packed) => this.grid(slice(packed), plan.walk.wide * plan.walk.deep))));
    this.addSky(material);

    // Their photographs are only fetched when one comes near.
    this.models = new Map(plan.rooms.map((room) => {
      const [vertices, indices] = [slice(room.vb), slice(room.ib)];
      const both = new Uint8Array(vertices.length + indices.length);
      both.set(vertices);
      both.set(indices, vertices.length);
      return [room.f, { plan: { ...room, t: [vertices.length, indices.length] }, data: both }];
    }));
    this.nameRooms();
    forgetPlaces();

    this.progress = 0.94;
    this.aside((renderer) => {
      renderer.setRenderTarget(shadow);
      renderer.render(this.shadows, sunCamera);
    });
    // Cast once and for all: what cast them is not needed any more.
    this.cast = this.shadows.children.splice(0).map(({ geometry }) => geometry);
    await this.renderer.compileAsync(this.scene, this.camera);
    this.progress = 1;
  }

  // Which of the rooms have a model here (see ColorScene.follow, that opens and closes them).
  nameRooms() {
    this.furniture = [...this.models.values()].map(({ plan }) => plan).filter(({ avec }) => avec);
    this.plans = new Map(Object.entries(COLOR_ROOMS).filter(([, name]) => this.models.has(name)).map(([place, name]) => [place, this.models.get(name).plan]));
    // Today's calefactory gives way to another: its light is that of the rebuilt one.
    if (this.standing) this.plans.set('salle_saint_benoit', { aujourdhui: true });
  }

  async readPlans() { /* read with the rest */ }

  dig() { /* the model already leaves room for them */ }

  async loadRoom(place) {
    const { f, expo } = this.plans.get(place);
    const load = async (name) => {
      const photos = await createImageBitmap(await this.read(`${name}-2048.jpg`, 'blob'));
      const { plan, data } = this.models.get(name);
      return [plan, data, photos];
    };
    this.addRoom(place, ...await load(f));
    await Promise.all(this.furniture.filter(({ avec }) => avec === f).map(async ({ f: name }) => {
      const [plan, data, photos] = await load(name);
      this.openRooms.get(place)?.group.add(this.roomMesh(plan, data, photos, expo));
    }));
  }

  paint(pictures, anisotropy) {
    const target = new THREE.WebGLArrayRenderTarget(PAINTED, PAINTED, REPEATS.length, {
      depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy,
    });
    this.targets.push(target);
    const which = { value: 0 };
    const [scene, sheet] = this.sheet(this.painter(PAINT_FRAGMENT, { ...pictures, k: which }));
    this.aside((renderer) => {
      for (which.value = 0; which.value < REPEATS.length; which.value++) {
        renderer.setRenderTarget(target, which.value);
        renderer.render(scene, this.camera);
      }
    });
    sheet.material.dispose();
    return { value: target.texture };
  }

  painter(fragment, uniforms) {
    return new THREE.RawShaderMaterial({
      glslVersion: THREE.GLSL3, vertexShader: WHOLE_VERTEX, fragmentShader: COMMON + fragment, uniforms: { L: { value: this.sun }, ...uniforms }, depthTest: false, depthWrite: false,
    });
  }

  // A single triangle that covers the picture.
  sheet(material) {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3));
    const mesh = new THREE.Mesh(geometry, material);
    mesh.frustumCulled = false;
    const scene = new THREE.Scene();
    scene.add(mesh);
    return [scene, mesh];
  }

  addSky(material) {
    const ball = new THREE.IcosahedronGeometry(10, 3);
    const target = new THREE.WebGLCubeRenderTarget(SKY_SIZE, { type: THREE.HalfFloatType, generateMipmaps: false, minFilter: THREE.LinearFilter });
    this.targets.push(target);
    const scene = new THREE.Scene();
    // Drawn as three.js draws its cubes, with left and right swapped.
    scene.add(new THREE.Mesh(ball, material(SKY_VERTEX, SKY_LIGHT)));
    this.aside((renderer) => new THREE.CubeCamera(0.1, 100, target).update(renderer, scene));
    const sky = new THREE.Mesh(ball, material(SKY_VERTEX, PAINTED_SKY_FRAGMENT, { ciel: { value: target.texture } }, {}, { depthWrite: false, depthFunc: THREE.LessEqualDepth }));
    sky.frustumCulled = false;
    sky.renderOrder = 9;
    this.scene.add(sky);
    this.sky = sky;
  }

  // Each kind of tree in lots, that can be left out when they are out of sight, and thinned out when they are far.
  plant(kinds, slice, place, material) {
    this.lots = [];
    for (const { lo, sp, leaf, levels, stands } of Object.values(kinds)) {
      const own = { ...this.leafPictures, feuille: { value: leaf }, lo: { value: vector(lo) }, sp: { value: vector(sp) } };
      const [drawn, shadowed] = [material(GROWN_VERTEX, GROWN_FRAGMENT, own), material(GROWN_VERTEX, GROWN_DEPTH, own)];
      const shapes = levels.map((level) => ({
        attribute: sendVertices(this.renderer, unpackVertices(level.v, TREE_BYTES, slice(level.vb)), TREE_BYTES),
        index: unpackIndex(this.renderer, level.i, level.v, slice(level.ib)),
      }));
      const lots = new Map();
      for (const stand of stands) {
        const name = `${Math.floor(stand[0] / LOT)},${Math.floor(stand[1] / LOT)}`;
        lots.set(name, [...(lots.get(name) ?? []), stand]);
      }
      for (const lot of lots.values()) {
        const each = (size, values) => new THREE.InstancedBufferAttribute(new Float32Array(lot.flatMap(values)), size);
        const [where, wide, tall] = [each(4, ([x, y, z, turn]) => [x, y, z, turn]), each(4, ([x, y, z, , width]) => [x, y, z, width]), each(1, ([, , , , , height]) => [height])];
        const around = new THREE.Box3();
        for (const [x, y, z, , width, height] of lot) around.expandByPoint(vector([x - width * 1.5, y - width * 1.5, z])).expandByPoint(vector([x + width * 1.5, y + width * 1.5, z + height * 1.1]));
        const meshes = shapes.map(({ attribute, index }, rank) => {
          const geometry = new THREE.InstancedBufferGeometry();
          geometry.setAttribute('pos', attribute('u16', 3, 0, true));
          geometry.setAttribute('uv', attribute('u16', 2, 3, true));
          geometry.setAttribute('nor', attribute('i8', 3, 10, true));
          geometry.setAttribute('vu', attribute('u8', 2, 13, false));
          geometry.setAttribute('pied', where);
          geometry.setAttribute('pied2', wide);
          geometry.setAttribute('taille', tall);
          geometry.instanceCount = lot.length;
          geometry.setIndex(index);
          geometry.boundingSphere = around.getBoundingSphere(new THREE.Sphere());
          return place(geometry, drawn, rank ? null : shadowed);
        });
        this.lots.push({ around, meshes });
      }
    }
  }

  grid(packed, size) {
    const cells = new Uint8Array(size);
    MeshoptDecoder.decodeVertexBuffer(cells, size / 4, 4, packed);
    return cells;
  }

  readGround({ soil, heights }, slice, place, material) {
    const { width, depth } = GROUND;
    this.tint = this.grid(slice(soil), GROUND.width * GROUND.depth * 4);
    const raw = this.grid(slice(heights), GROUND.width * GROUND.depth * 4);
    this.heights = Float32Array.from({ length: width * depth }, (_, k) => ((raw[k * 4] + raw[k * 4 + 1] * 256) / 65535) * 16 - 8);
    const texture = (values, format, type) => {
      const made = new THREE.DataTexture(values, width, depth, format, type);
      made.minFilter = made.magFilter = THREE.LinearFilter;
      made.needsUpdate = true;
      return { value: made };
    };
    const geometry = new THREE.InstancedBufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 0, 0, 1]), 3));
    geometry.setAttribute('r', new THREE.InstancedBufferAttribute(new Float32Array(GRASS.blades * 4).map(() => Math.random()), 4));
    geometry.instanceCount = GRASS.blades;
    this.grass = place(geometry, material(LAWN_VERTEX, GRASS_FRAGMENT, {
      sol: texture(Uint16Array.from(this.heights, THREE.DataUtils.toHalfFloat), THREE.RedFormat, THREE.HalfFloatType),
      teinte: texture(this.tint, THREE.RGBAFormat, THREE.UnsignedByteType),
      R: { value: GRASS.reach },
    }), null, false);
  }

  loadPeople() {
    this.peopling ??= this.standing ? this.bringPeople().catch((error) => console.error('habitants', error)) : Promise.resolve();
  }

  async bringPeople() {
    const { People } = await import('./people.js');
    const people = await People.load({ renderer: this.renderer, material: this.material, uniforms: this.uniforms, light: true, sparing: true, picture: this.picture });
    await this.renderer.compileAsync(people.group, this.camera, this.scene);
    this.people = people;
    this.scene.add(people.group);
  }

  // Everything as it is to be seen from there. head: a camera, in the coordinates of the survey. next: where it is about to go, if
  // that is known.
  settle(now, dt, head, arrived = false, next = null) {
    const { camera, uniforms } = this;
    camera.position.setFromMatrixPosition(head.matrixWorld);
    camera.quaternion.setFromRotationMatrix(head.matrixWorld);
    camera.updateMatrixWorld();
    const seen = this.wantedExposure(camera.position);
    const wanted = seen < 1.5 ? seen * 0.8 : seen;
    this.exposure = arrived ? wanted : this.exposure + (wanted - this.exposure) * (1 - Math.exp(-dt * this.adapting));
    uniforms.expo.value = this.exposure;
    for (const { around, meshes } of this.lots) {
      const close = !this.isSpared('trees') && around.distanceToPoint(camera.position) < TREES_NEAR;
      meshes[0].visible = close;
      meshes[1].visible = !close;
    }
    const fine = this.isSpared('detail') ? FINE_NEAR / 2 : FINE_NEAR;
    if (this.tiles) {
      this.tiles.group.visible = !this.isSpared('detail');
      this.tiles.follow(camera.position);
    }
    for (const { around, meshes: [close, simple] } of this.pieces) {
      close.visible = !simple || around.distanceToPoint(camera.position) < fine;
      if (simple) simple.visible = !close.visible;
    }
    this.grass.visible = !this.isSpared('grass');
    this.leaves.visible = !this.isSpared('leaves');
    this.people?.update(now / 1000, camera, !this.isSpared('people'));
    this.follow(camera.position, next);
  }

  isSpared(what) {
    return SPARED.indexOf(what) < this.spared;
  }

  // Too slow: one thing less. Returns whether there was still something to give up.
  spare() {
    if (this.spared >= SPARED.length) return false;
    this.spared += 1;
    return true;
  }

  // Two of these would be too much for a headset: one goes before the other comes. What was on its way must first be there.
  async free() {
    await this.loading;
    await this.peopling;
    while (this.fetching) await new Promise((resolve) => { setTimeout(resolve, 100); });
    for (const place of [...this.openRooms.keys()]) this.closeRoom(place);
    forgetScene(this.renderer, this.scene);
    for (const geometry of this.cast ?? []) geometry.dispose();
    this.scene.clear();
    for (const target of this.targets) {
      target.depthTexture?.dispose();
      target.dispose();
    }
    this.target.dispose();
  }
}
