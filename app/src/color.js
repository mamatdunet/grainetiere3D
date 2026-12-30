// The abbey in colour: a second model, drawn in place of the points around the buildings. It was rebuilt from the
// same survey, in the same coordinates, so the tour, the voice and the map need no change. Colours, plants and part
// of the roofs are interpreted. Some rooms have a model of their own, dressed with photographs: closed ones are shown
// alone, open ones take their place in the rest. In the others, the visit goes back to the points.
import * as THREE from 'three';
import { MeshoptDecoder } from 'meshoptimizer/decoder';
import {
  COMMON, DEPTH_ONLY, FINE_LEAF_VERTEX, GLASS_FRAGMENT, GRASS_FRAGMENT, GRASS_VERTEX, GROWN_DEPTH, GROWN_FRAGMENT, GROWN_VERTEX, LEAF_FRAGMENT, LEAF_VERTEX, ROOM_FRAGMENT, ROOM_VERTEX, RUINS_DEPTH, SKY_FRAGMENT, SKY_VERTEX,
  SURFACE_FRAGMENT, SURFACE_VERTEX, TREE_FRAGMENT, TREE_VERTEX,
} from './color-shaders.js';
import { Church } from './church.js';
import { Lens } from './lens.js';
import { isProject, Project } from './projet.js';
import { COLOR_ROOMS, FILES } from './color-files.js';
import { forgetPlaces, sendIndex, sendPicture, sendVertices, UNIT_SPHERE, unpackIndex, unpackVertices } from './gpu.js';

const GROUND_FILE_BYTES = 2_256_250;

// Vertices are interleaved 16 bytes each: u16 position ×3, s8 normal ×3, u8 material, u8 colour ×3, u8 sky light ×3.
const VERTEX_BYTES = 16;
const LEAF_BYTES = 20;
// The ground: a height, a colour and a sky light every 20 cm, then a map of obstacles this viewer has no use for.
const GROUND = { width: 500, depth: 475, x: -49.9, y: -39.9, step: 0.2, bytes: 9 };
const GROUND_MATERIAL = 5;
const EXPOSURE_ABOVE = 0.66;
const ABOVE_GROUND = 6;
// Higher than this, in metres, the eye is out of the rebuilt rooms.
// Places under a vault or a roof that the ground's light knows nothing of, along the abbey's axes: a box and its exposure.
const DIM_PLACES = [
  { low: [13.4, 0.5, -3], high: [24.4, 3.6, 2.6], exposure: 2.2, name: 'passage_champs' }, // the passage to the fields
  { low: [11.8, 4.4, -3], high: [21.8, 13.6, 2.6], exposure: 3.4, name: 'salle_capitulaire' }, // the chapter house
  { low: [5, -13.5, -3], high: [13.5, -4.2, 1.2], exposure: 2.6, name: 'salle_saint_benoit' },
  { low: [-20.4, -13.7, -3], high: [-12.7, -5.3, 4.9], exposure: 2.6, name: 'boutique' },
  { low: [-34.9, -19.9, -3], high: [-27.1, -12.1, 1.32], exposure: 2.6, name: 'tour_garde' }, // the abbot's tower, floor by floor
  { low: [-34.9, -19.9, 1.32], high: [-27.1, -12.1, 5.4], exposure: 2.6, name: 'tour_abbe' },
  { low: [-34.9, -19.9, 5.4], high: [-27.1, -12.1, 9], exposure: 2.6, name: 'tour_sommet' },
];
const CHURCH_EXPOSURE = { dayroom: 9, choir: 9, nave: 9, galleries: 3.4, refectory: 17, corner: 1.8, store: 11, guests: 9, way: 4, kitchen: 9, belfry: 0.95 };
// The abbey's own axes, turned from those of the survey.
const ABBEY_TURN = -0.3316;
// The rooms: vertices of 12 bytes, u16 position ×3, padding, u16 place in the photographs ×2.
const ROOM_VERTEX_BYTES = 12;
const ROOM_NEAR = 0.05;
const ROOM_MARGIN = 0.3;
// What the windows and the gaps of a room open onto.
const ROOM_OUTSIDE = 0xccd6d1;
// As many as in the shaders.
const MAX_HOLES = 20;
const MAX_FACES = 32;
const LIGHT_PHOTOS = '-2048';
// A phone only holds the open rooms close to the eye. In metres: from where one is loaded, from where it is let go, and
// how much closer another must be to take its place.
const ROOMS_NEAR = { reach: 9, leave: 14, closer: 2, most: 2 };
const RETRY = 10_000;
const SHADOWS_OF_LOSS = 200; // milliseconds between two shadows while a part of the abbey goes
const JUMP = 3;
const BLEND = 2; // seconds from one version of the project to the other
// How far the tiles are drawn one by one, in metres.
const TILES_REACH = { light: 26, usual: 62 };
const NEAR = 0.12;
const FAR = 4000;
const QUALITY = { min: 0.5, step: 0.8, slow: 30, sample: 45, fast: 19, patience: 5, hopeless: 90, idle: 0.6 };
// Below this sharpness, no more soft shade nor sunbeams.
const SHADED_ABOVE = 0.6;
// What the visitor may ask for. sharp: pixels drawn for each of the screen's, across; most: the limit, in all.
const DETAILS = {
  fluide: { sharp: 0.7 },
  auto: { sharp: 1 },
  haute: { sharp: 1.5, most: 9e6, fine: true },
};
// Small leaves in place of each one, and blades of grass, for the finest picture.
const FINES = 3;
// How much of their leaves the trees keep on a phone.
const PHONE_LEAVES = 0.55;
const TREE_BYTES = 16;
const GRASS = { light: [26_000, 11], usual: [95_000, 17], fine: [230_000, 23] };
const pause = () => new Promise((resolve) => { setTimeout(resolve, 0); });

export class ColorScene {
  // sun: towards it. lowSun: the same for the rebuilt abbey, lower, so that it comes in by the great windows.
  constructor(renderer, { sun, lowSun = sun, light = false, frugal = false, onChange = () => {} }) {
    this.renderer = renderer;
    // Its shadows are only computed when it moves, or when something big rises.
    this.suns = [sun.clone(), lowSun.clone()];
    this.sun = sun.clone();
    // light: for a phone, which holds what is close and what is asked for, no more. frugal: the page has already been
    // closed for want of memory, so even less.
    this.light = light;
    this.frugal = frugal;
    this.roomsNear = ROOMS_NEAR;
    // Beyond the survey: how many trees, and leaves in each.
    this.woods = { trees: light ? 700 : 1600, leaves: 420, size: 2.7 };
    this.plans = null;
    this.fetching = false;
    this.retryAt = 0;
    this.onChange = onChange;
    this.progress = 0;
    this.ready = false;
    this.failed = false;
    this.quality = 1;
    // Not to be gone over again: this machine could not keep up.
    this.ceiling = 1;
    this.easy = this.raised = 0;
    this.detail = 'auto';
    this.onTooSlow = () => {};
    this.exposure = 0.8;
    // How fast the eye gets used to another light.
    this.adapting = 1.6;
    this.lastDraw = 0;
    this.lastPicture = 0;
    this.pictures = 0;
    this.elapsed = 0;
    this.scene = new THREE.Scene();
    this.rooms = new Map();
    // Those that take their place in the rest.
    this.openRooms = new Map();
    this.church = null;
    // What the Projet 2030 adds to today's abbey (see projet.js), once someone wants to see it.
    this.project = null;
    this.standing = null;
    // The people of the rebuilt abbey: whether they are wanted, whether they stay still, whether one in sight moves.
    this.peopled = !frugal;
    this.steady = false;
    this.alive = false;
    // Drawn for them alone, at a slower pace.
    this.idle = false;
    this.shadows = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera();
    // Several samples per pixel: the page's own canvas has none, the points having no use for them.
    // How far everything is, for what the lens adds (see lens.js); a phone does without.
    this.target = new THREE.WebGLRenderTarget(1, 1, { samples: 4, ...(light ? {} : { depthTexture: new THREE.DepthTexture(1, 1, THREE.UnsignedIntType) }) });
    this.lens = null;
    this.copy = new THREE.ShaderMaterial({
      depthTest: false,
      depthWrite: false,
      uniforms: { tColor: { value: this.target.texture } },
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
      fragmentShader: 'uniform sampler2D tColor; varying vec2 vUv; void main() { gl_FragColor = vec4(texture2D(tColor, vUv).rgb, 1.0); }',
    });
  }

  // Downloads and builds everything once; asked again after a failure, tries again.
  load() {
    this.loading ??= this.build().then(() => {
      this.ready = true;
      const failed = (error) => console.error('salles en couleurs', error);
      if (this.light) {
        this.readPlans().catch(failed);
        return;
      }
      // The rebuilt parts before the open rooms: the visit needs them sooner.
      this.loadRooms(false).catch(failed)
        .then(() => this.loadChurch()).catch((error) => console.error('église reconstituée', error))
        .then(() => this.loadRooms(true)).catch(failed);
    }, (error) => {
      console.error('couleur', error);
      this.failed = true;
      this.loading = null;
      forgetPlaces();
      this.scene.traverse(({ geometry }) => geometry?.dispose());
      this.scene.clear();
      this.shadows.clear();
    }).finally(() => this.onChange());
    this.failed = false;
    return this.loading;
  }

  async build() {
    const plan = await fetch(FILES['./color/scene.json']).then((response) => {
      if (!response.ok) throw new Error(`scene.json : ${response.status}`);
      return response.json();
    });
    // One piece of the model at a time, unpacked as it comes and let go at once: a phone closes a page that takes too much.
    const pieces = [...plan.parts.map((part) => ({ part, from: part.vb[0], to: part.ib[0] + part.ib[1] })), { from: plan.leafb[0], to: plan.leafb[0] + plan.leafb[1] }]
      .sort((one, other) => one.from - other.from);
    const whole = Math.max(...pieces.map(({ to }) => to)) + GROUND_FILE_BYTES;
    let received = 0;
    const count = (bytes) => {
      received += bytes;
      this.progress = Math.min(received / whole, 1);
      this.onChange();
    };
    const open = async (name) => {
      const response = await fetch(FILES[`./color/${name}`]);
      if (!response.ok) throw new Error(`${name} : ${response.status}`);
      return response;
    };
    const readPieces = async (response, unpack) => {
      const reader = response.body.getReader();
      let at = 0;
      let next = 0;
      let bytes = null;
      while (next < pieces.length) {
        const { done, value } = await reader.read();
        if (done) throw new Error('scene.bin : incomplet');
        for (; next < pieces.length && pieces[next].from < at + value.length; next++) {
          const { from, to } = pieces[next];
          bytes ??= new Uint8Array(to - from);
          const start = Math.max(from - at, 0);
          bytes.set(value.subarray(start, Math.min(to - at, value.length)), Math.max(at - from, 0));
          if (to > at + value.length) break;
          await unpack(pieces[next], bytes);
          bytes = null;
        }
        at += value.length;
        count(value.length);
      }
      reader.cancel().catch(() => {});
    };
    // The real stones, as the laser saw them: those of the straight walls, and a sample that repeats for the others.
    const picture = async (name, repeats) => {
      const response = await fetch(FILES[`./color/${name}`]);
      if (!response.ok) throw new Error(`${name} : ${response.status}`);
      const blob = await response.blob();
      const { size: [width, height] } = plan.murs;
      const smaller = this.light && !repeats ? { resizeWidth: width / 2, resizeHeight: height / 2, resizeQuality: 'high' } : {};
      const made = new THREE.Texture(await createImageBitmap(blob, smaller));
      if (repeats) made.wrapS = made.wrapT = THREE.RepeatWrapping;
      made.flipY = false;
      made.anisotropy = Math.min(this.light ? 8 : 16, this.renderer.capabilities.getMaxAnisotropy());
      sendPicture(this.renderer, made);
      return made;
    };
    this.picture = (name) => picture(name, true);
    const model = open('scene.bin');
    const trees = Promise.all([open('arbres.bin').then((response) => response.arrayBuffer()), ...['arbres.json', 'arbres-places.json'].map((name) => open(name).then((response) => response.json())),
      picture('feuilles.webp', true), picture('ecorce.jpg', true)]);
    trees.catch(() => {});
    // Refused while the rest is on its way: told below, where it is waited for.
    model.catch(() => {});
    let [ground, murs, pierre] = await Promise.all([
      open('ground.bin').then((response) => response.arrayBuffer()).then((buffer) => new Uint8Array(buffer)),
      picture('murs.jpg', false), picture('pierre.jpg', true), MeshoptDecoder.ready]);
    count(ground.length);

    const vector = (values) => new THREE.Vector3(...values);
    const { sun } = this;
    const size = Math.min(this.renderer.capabilities.maxTextureSize, this.frugal ? 2048 : this.light ? 4096 : 8192);
    const shadow = new THREE.WebGLRenderTarget(size, size, {
      minFilter: THREE.NearestFilter,
      magFilter: THREE.NearestFilter,
      // Only the depth is read, to 5 mm: nothing finer is needed, and it weighs a lot.
      format: THREE.RedFormat,
      depthTexture: new THREE.DepthTexture(size, size, THREE.UnsignedShortType),
    });
    const sunCamera = new THREE.OrthographicCamera(-75, 75, 75, -75, 1, 320);
    sunCamera.up.set(0, 0, 1);
    const sunView = new THREE.Matrix4();
    const aimSun = () => {
      sunCamera.position.set(0, 10, 0).addScaledVector(sun, 160);
      sunCamera.lookAt(0, 10, 0);
      sunCamera.updateMatrixWorld();
      sunView.multiplyMatrices(sunCamera.projectionMatrix, sunCamera.matrixWorldInverse);
    };
    const noMask = new THREE.DataTexture(new Uint8Array(4), 1, 1);
    noMask.needsUpdate = true;
    const noShade = new THREE.Data3DTexture(new Uint8Array(4), 1, 1, 1);
    noShade.needsUpdate = true;
    this.uniforms = {
      masque: { value: noMask },
      emprise: { value: noMask },
      ombrage: { value: noShade },
      restit: { value: 0 },
      perte: { value: 0 },
      coup: { value: new THREE.Vector2() },
      L: { value: sun },
      ombre: { value: shadow.depthTexture },
      matO: { value: sunView },
      pas: { value: 1 / size },
      expo: { value: this.exposure },
      cam: { value: this.camera.position },
      pas0: { value: 0.001 },
      creux: { value: Array.from({ length: MAX_HOLES }, () => new THREE.Matrix4()) },
      creuxN: { value: 0 },
      ombreG: { value: noMask },
      matG: { value: new THREE.Matrix4() },
      gens: { value: 0 },
      murs: { value: murs },
      pierre: { value: pierre },
      granit: { value: noMask },
      mursT: { value: new THREE.Vector2(...plan.murs.size) },
      faces: { value: Array.from({ length: MAX_FACES * 2 }, (_, k) => new THREE.Vector4(...(plan.murs.faces[k >> 1]?.slice((k & 1) * 4, (k & 1) * 4 + 4) ?? [0, 0, 0, 0]))) },
    };
    const material = (vertex, fragment, uniforms = {}, defines = {}, settings = {}) => new THREE.RawShaderMaterial({
      glslVersion: THREE.GLSL3,
      vertexShader: COMMON + vertex,
      fragmentShader: `${COMMON}uniform float pas0;\n${fragment}`,
      uniforms: { ...this.uniforms, ...uniforms },
      defines,
      side: THREE.DoubleSide,
      ...settings,
    });
    const nearBox = { lo: { value: vector(plan.LO) }, sp: { value: vector(plan.SP) } };
    const farBox = { lo: { value: vector(plan.R0) }, sp: { value: vector(plan.RS) } };
    const surface = material(SURFACE_VERTEX, SURFACE_FRAGMENT, nearBox, this.light ? {} : { FIN: 1 });
    const distant = material(SURFACE_VERTEX, SURFACE_FRAGMENT, farBox);
    const caster = material(SURFACE_VERTEX, RUINS_DEPTH, nearBox);
    const glass = material(SURFACE_VERTEX, GLASS_FRAGMENT, nearBox, {}, { transparent: true, depthWrite: false });
    this.churchParts = { material, box: nearBox };
    this.material = material;

    const surfaceGeometry = (bytes, index, low, high) => {
      const geometry = new THREE.BufferGeometry();
      const attribute = sendVertices(this.renderer, bytes, VERTEX_BYTES);
      geometry.setAttribute('pos', attribute('u16', 3, 0, true));
      geometry.setAttribute('nor', attribute('i8', 3, 6, true));
      geometry.setAttribute('mat', attribute('u8', 1, 9, false));
      geometry.setAttribute('alb', attribute('u8', 3, 10, true));
      geometry.setAttribute('amb', attribute('u8', 3, 13, true));
      geometry.setIndex(index);
      geometry.boundingBox = new THREE.Box3(vector(low), vector(high));
      geometry.boundingSphere = geometry.boundingBox.getBoundingSphere(new THREE.Sphere());
      return geometry;
    };
    const place = (geometry, drawn, shadowed, culled = true) => {
      for (const [scene, chosen] of [[this.scene, drawn], [this.shadows, shadowed]]) {
        if (!chosen) continue;
        const mesh = new THREE.Mesh(geometry, chosen);
        mesh.frustumCulled = culled;
        scene.add(mesh);
      }
    };

    await readPieces(await model, async ({ part, from }, bytes) => {
      if (part) {
        const slice = ([start, length]) => bytes.subarray(start - from, start - from + length);
        const isFar = part.n === 'far';
        const isGlass = part.n.startsWith('verre');
        const geometry = surfaceGeometry(unpackVertices(part.v, VERTEX_BYTES, slice(part.vb)), unpackIndex(this.renderer, part.i, part.v, slice(part.ib)), part.lo, part.hi);
        place(geometry, isFar ? distant : isGlass ? glass : surface, isFar || isGlass ? null : caster);
      } else {
        this.addLeaves(plan, bytes, place, material, nearBox);
      }
      // The tour may already be under way in the points: let it draw between two pieces.
      await pause();
    });
    this.addGround(plan, ground, place, surfaceGeometry, surface, caster, material);
    // What the functions made here can still reach would stay in memory.
    ground = null;
    if (this.light) forgetPlaces();
    await pause();
    await this.addTrees(await trees, place, material);
    await pause();
    this.addDistantTrees(place, material);
    place(new THREE.IcosahedronGeometry(10, 2), material(SKY_VERTEX, SKY_FRAGMENT, {}, {}, { depthWrite: false, depthFunc: THREE.LessEqualDepth }), null, false);
    this.scene.children.at(-1).renderOrder = 9;

    await this.renderer.compileAsync(this.scene, this.camera);
    // The shadows of the version that leaves are kept while it fades: a second picture, a heavy one, let go right after.
    let [cast, spare] = [shadow, null];
    this.keepShadows = () => {
      spare ??= shadow.clone();
      const kept = cast.depthTexture;
      [cast, spare] = [spare, cast];
      this.uniforms.ombre.value = cast.depthTexture;
      return kept;
    };
    this.dropShadows = () => spare?.dispose();
    this.castShadows = () => {
      aimSun();
      const before = this.renderer.getRenderTarget();
      this.renderer.setRenderTarget(cast);
      this.renderer.clear();
      this.renderer.render(this.shadows, sunCamera);
      this.renderer.setRenderTarget(before);
    };
    this.castShadows();
  }

  // On a phone, the rebuilt parts wait until someone is about to see them, and their people until all of it stands.
  wantChurch(all) {
    if (!this.light || !this.ready) return;
    const failed = (what, retry) => (error) => {
      console.error(what, error);
      setTimeout(retry, RETRY);
    };
    if (!this.church) this.churchLoading ??= this.loadChurch().catch(failed('église reconstituée', () => { this.churchLoading = null; }));
    else if (all && !this.church.whole) this.wholeLoading ??= this.loadWhole().catch(failed('abbaye entière', () => { this.wholeLoading = null; }));
    else if (all && this.peopled) this.peopleLoading ??= this.loadPeople().catch(failed('habitants', () => { this.peopleLoading = null; }));
  }

  // All that only stands together: the heaviest part.
  async loadWhole() {
    await this.church.loadWhole(this.light ? TILES_REACH.light : TILES_REACH.usual);
    this.uniforms.emprise.value = this.church.foot;
    this.church.choose('all');
    await this.renderer.compileAsync(this.church.drawn, this.camera, this.scene);
    this.church.choose(this.standing && !isProject(this.standing) ? this.standing : 'church');
    this.onChange();
  }

  async loadChurch() {
    if (!FILES['./color/eglise.json']) return;
    const church = await Church.load({ ...this.churchParts, renderer: this.renderer, anisotropy: Math.min(this.light ? 8 : 16, this.renderer.capabilities.getMaxAnisotropy()) });
    // Made ready now, so that nothing stops when it rises.
    await this.renderer.compileAsync(church.drawn, this.camera, this.scene);
    this.church = church;
    if (!this.light) await this.loadWhole();
    this.uniforms.masque.value = church.mask;
    this.uniforms.granit.value = church.granite;
    this.grindLens();
    this.onChange();
    if (!this.light) this.loadPeople().catch((error) => console.error('habitants', error));
  }

  grindLens() {
    if (this.lens) return;
    this.lens = new Lens(this.renderer, this.uniforms, !this.light);
    this.lens.compile();
  }

  // Loaded the first time it is asked for, on a computer as on a phone.
  wantProject() {
    if (!this.ready || !FILES['./color/projet.json']) return;
    this.projectLoading ??= this.loadProject().catch((error) => {
      console.error('projet 2030', error);
      setTimeout(() => { this.projectLoading = null; }, RETRY);
    });
  }

  async loadProject() {
    const [project, granite] = await Promise.all([Project.load({ ...this.churchParts, renderer: this.renderer }), this.church?.granite ?? this.picture('eglise-granit.jpg')]);
    if (!this.church) this.uniforms.granit.value = granite;
    project.choose('projet2');
    await this.renderer.compileAsync(project.drawn, this.camera, this.scene);
    this.grindLens();
    this.project = project;
    this.onChange();
  }

  // Who lives in the rebuilt abbey: without them, it is only empty.
  async loadPeople() {
    if (!FILES['./color/gens.json']) return;
    const { People } = await import('./people.js');
    const people = await People.load({ renderer: this.renderer, material: this.material, uniforms: this.uniforms, light: this.light, picture: this.picture });
    await this.renderer.compileAsync(people.group, this.camera, this.scene);
    this.people = people;
    this.alive = true;
    this.scene.add(people.group);
    this.onChange();
  }

  // Raises one of the rebuilt parts over its ruins, by its name, or gives the ruins back with null. The shadows are cast
  // again: these are big buildings.
  raiseChurch(standing) {
    if (standing === this.standing || (standing && !this.holds(standing))) return;
    const before = this.standing;
    this.standing = standing;
    this.sun.copy(this.suns[Number(standing === 'all')]);
    const project = isProject(standing);
    // From one version of the project to the other, both are drawn for a while, one over the other (see draw).
    this.leaving = project && isProject(before) ? { standing: before, exposure: this.exposure, shadows: this.keepShadows(), since: 0 } : null;
    if (!this.leaving) this.dropShadows();
    for (const model of [this.church, this.project]) if (model) { this.scene.remove(model.drawn); this.shadows.remove(model.caster); }
    if (project) this.chooseVersion(standing);
    else this.uniforms.restit.value = standing ? this.church.choose(standing) : 0;
    if (standing) {
      const model = project ? this.project : this.church;
      this.scene.add(model.drawn);
      this.shadows.add(model.caster);
    }
    this.clearWalls();
    this.dig();
    this.castShadows();
    this.lastDraw = 0;
  }

  chooseVersion(version) {
    const { restit, shade } = this.project.choose(version);
    this.uniforms.restit.value = restit;
    this.uniforms.ombrage.value = shade;
  }

  // Whether what is asked for is loaded.
  holds(standing) {
    if (isProject(standing)) return Boolean(this.lens && this.project);
    return Boolean(this.lens && this.church) && (standing !== 'all' || Boolean(this.church.foot));
  }

  // How much of the rebuilt abbey has been lost since, all standing: how many of its parts, the fraction being the one that goes, and
  // the blow it has just had (see etape in color-shaders.js). Returns whether the picture changes.
  lose(gone, [where, fresh] = [0, 0]) {
    const { perte, coup } = this.uniforms;
    if (gone === perte.value && fresh === coup.value.y) return false;
    coup.value.set(where, fresh);
    if (gone !== perte.value) {
      perte.value = gone;
      // The shadows follow a few times a second, and are right once it is over.
      const now = performance.now();
      if (Number.isInteger(gone) || now - (this.lastLoss ?? 0) > SHADOWS_OF_LOSS) {
        this.lastLoss = now;
        this.castShadows();
      }
    }
    return true;
  }

  // The rooms come once the rest is there: the visit does not wait for them.
  async loadRooms(open) {
    await this.readPlans();
    // One after the other; one that fails leaves its place to the points.
    for (const place of this.plans.keys()) {
      if (Boolean(this.plans.get(place).creux) !== open) continue;
      await this.loadRoom(place).catch((error) => console.error(place, error));
    }
  }

  async readPlans() {
    if (this.plans) return;
    const every = FILES['./color/salles.json'] ? await this.read('salles.json', 'json') : [];
    this.furniture = every.filter(({ avec, f }) => avec && FILES[`./color/${f}.bin`]);
    this.plans = new Map(Object.entries(COLOR_ROOMS)
      .map(([place, file]) => [place, every.find(({ f }) => f === file)])
      .filter(([, plan]) => plan && FILES[`./color/${plan.f}.bin`]));
    this.dig();
  }

  // Whether a room is only of today: in the rebuilt abbey, another stands in its place (see pipeline/walls/rooms_then.py).
  isOfToday(place) {
    return this.standing === 'all' && Boolean(this.plans?.get(place)?.aujourdhui);
  }

  async read(name, as) {
    const response = await fetch(FILES[`./color/${name}`]);
    if (!response.ok) throw new Error(`${name} : ${response.status}`);
    return response[as]();
  }

  async loadRoom(place) {
    const plan = this.plans.get(place);
    const load = async (name) => {
      const [data, photos] = await Promise.all([this.read(`${name}.bin`, 'arrayBuffer'), this.read(`${name}${this.light ? LIGHT_PHOTOS : ''}.jpg`, 'blob')]);
      return [new Uint8Array(data), await createImageBitmap(photos)];
    };
    this.addRoom(place, plan, ...await load(plan.f));
    this.onChange();
    // Its furniture and its door, models of their own: without them the room is only bare.
    await Promise.all(this.furniture.filter(({ avec }) => avec === plan.f).map(async (furniture) => {
      const made = this.roomMesh(furniture, ...await load(furniture.f), plan.expo);
      (plan.creux ? this.openRooms.get(place).group : this.rooms.get(place).scene).add(made);
      this.onChange();
    }));
  }

  // Whether a place has a room open on the rest: there, or, on a phone, soon to be.
  hasOpenRoom(place) {
    if (this.isOfToday(place)) return false;
    return this.openRooms.has(place) || (this.light && Boolean(this.plans?.get(place)?.creux));
  }

  // Whether nothing is missing where one stands.
  isSettledAt(place) {
    return !this.hasOpenRoom(place) || this.openRooms.has(place) || this.retryAt > performance.now();
  }

  // On a phone: loads the open rooms closest to the eye, or to where the visit goes next, and lets the others go.
  follow(eye, next = null) {
    if (!this.light || !this.ready || !this.plans || this.fetching) return;
    const now = performance.now();
    const away = ({ lo, sp }, { x, y, z }) => {
      const at = [x * Math.cos(ABBEY_TURN) + y * Math.sin(ABBEY_TURN), y * Math.cos(ABBEY_TURN) - x * Math.sin(ABBEY_TURN), z];
      return Math.hypot(...at.map((value, k) => Math.max(lo[k] - value, 0, value - lo[k] - sp[k])));
    };
    const { reach, leave, closer, most } = this.roomsNear;
    const near = [];
    for (const [place, plan] of this.plans) {
      if (!plan.creux || this.isOfToday(place)) continue;
      const there = this.openRooms.has(place);
      const distance = away(plan, eye);
      const wanted = Math.min(distance, next ? away(plan, next) + 0.1 : Infinity);
      if (wanted > (there ? leave : reach)) continue;
      // Inside comes first; then those already there, unless another is clearly closer.
      near.push({ place, there, rank: distance === 0 ? -2 * closer : wanted - (there ? closer : 0) });
    }
    near.sort((one, other) => one.rank - other.rank);
    const kept = near.slice(0, this.frugal ? 1 : most);
    for (const place of [...this.openRooms.keys()]) {
      if (!kept.some((one) => one.place === place)) this.closeRoom(place);
    }
    const missing = kept.find(({ there }) => !there);
    if (!missing || now < this.retryAt) return;
    this.fetching = true;
    this.loadRoom(missing.place).catch((error) => {
      console.error(missing.place, error);
      this.retryAt = performance.now() + RETRY;
    }).finally(() => { this.fetching = false; });
  }

  closeRoom(place) {
    const { group } = this.openRooms.get(place);
    this.openRooms.delete(place);
    this.scene.remove(group);
    // Its material stays: thrown away, the shaders would have to be made again for the next room.
    group.traverse(({ geometry, userData }) => {
      geometry?.dispose();
      userData.photos?.dispose();
    });
    this.dig();
    this.onChange();
  }

  // A room, or its furniture. expo: how bright the place is, for one that stands among the rest. plan.sombre: how
  // light its panes are painted: whatever is lighter looks dark from outside, as an opening does by day.
  roomMesh(plan, data, photos, expo) {
    const [vertexBytes, indexBytes] = plan.t;
    const attribute = sendVertices(this.renderer, unpackVertices(plan.v, ROOM_VERTEX_BYTES, data.subarray(0, vertexBytes)), ROOM_VERTEX_BYTES);
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', attribute('u16', 3, 0, true));
    geometry.setAttribute('uv', attribute('u16', 2, 4, true));
    geometry.setIndex(unpackIndex(this.renderer, plan.i, plan.v, data.subarray(vertexBytes, vertexBytes + indexBytes)));
    geometry.boundingSphere = UNIT_SPHERE;
    const map = new THREE.Texture(photos);
    map.flipY = false;
    map.anisotropy = Math.min(this.light ? 8 : 16, this.renderer.capabilities.getMaxAnisotropy());
    sendPicture(this.renderer, map);
    // The photographs already hold the light of the room.
    const mesh = new THREE.Mesh(geometry, expo
      ? this.material(ROOM_VERTEX, ROOM_FRAGMENT, { photos: { value: map }, expoP: { value: expo }, sombre: { value: plan.sombre ?? 9 }, ...(plan.nu && { nu: { value: plan.nu.flat() } }) }, plan.nu && { NU: plan.nu.length })
      : new THREE.MeshBasicMaterial({ map, side: THREE.DoubleSide, toneMapped: false }));
    mesh.position.set(...plan.lo);
    mesh.scale.set(...plan.sp);
    mesh.frustumCulled = false;
    mesh.userData.photos = map;
    mesh.userData.today = Boolean(plan.aujourdhui);
    return mesh;
  }

  addRoom(place, plan, data, photos) {
    const mesh = this.roomMesh(plan, data, photos, plan.creux && plan.expo);
    if (plan.creux) {
      this.openRoom(place, plan, mesh);
      return;
    }
    const scene = new THREE.Scene();
    scene.background = new THREE.Color().setHex(ROOM_OUTSIDE, THREE.LinearSRGBColorSpace);
    scene.rotation.z = ABBEY_TURN;
    scene.add(mesh);
    this.rooms.set(place, { scene, plan });
  }

  // plan.creux: boxes given by their middle, half
  // their size, and how much u and v lean on each other, along the abbey's axes; or round, by its radius.
  hollowsOf(boxes) {
    const back = new THREE.Matrix4().makeRotationZ(-ABBEY_TURN);
    return boxes.map(({ at: [u, v, z], half: [a, b, h], lean: [k, l] = [0, 0], round = false }) => new THREE.Matrix4().set(
      1 / a, -k / a, 0, (k * v - u) / a,
      -l / b, 1 / b, 0, (l * u - v) / b,
      0, 0, 1 / h, -z / h,
      0, 0, 0, round ? 1 : 0,
    ).multiply(back));
  }

  // Put in its place among the rest, less what the big model has there.
  openRoom(place, plan, mesh) {
    const turned = new THREE.Group();
    turned.rotation.z = ABBEY_TURN;
    turned.add(mesh);
    this.scene.add(turned);
    this.openRooms.set(place, { ...plan, group: turned, hollows: this.hollowsOf(plan.creux) });
    this.dig();
  }

  // Takes out of the big model what the rooms there now replace.
  dig() {
    const { creux, creuxN } = this.uniforms;
    creuxN.value = 0;
    const take = (hollows) => { for (const hollow of hollows) creux.value[creuxN.value++].copy(hollow); };
    for (const [place, { hollows }] of this.openRooms) if (!this.isOfToday(place)) take(hollows);
    // What the laser saw in a room of today goes as well when an older one stands there, loaded or not.
    for (const [place, { creuxAncien }] of this.plans ?? []) if (creuxAncien && this.isOfToday(place)) take(this.hollowsOf(creuxAncien));
  }

  // Shown alone, a room makes no sense from outside its walls.
  isInRoom(place, { x, y }) {
    const room = this.rooms.get(place);
    if (!room) return false;
    const { lo, sp } = room.plan;
    const u = x * Math.cos(ABBEY_TURN) + y * Math.sin(ABBEY_TURN) - lo[0];
    const v = -x * Math.sin(ABBEY_TURN) + y * Math.cos(ABBEY_TURN) - lo[1];
    return u > -ROOM_MARGIN && v > -ROOM_MARGIN && u < sp[0] + ROOM_MARGIN && v < sp[1] + ROOM_MARGIN;
  }

  // One triangle for each leaf.
  // Whole trees, each kind drawn as many times as it stands (see pipeline/trees).
  async addTrees([data, kinds, places, feuilles, ecorce], place, material) {
    this.leafPictures = { feuilles: { value: feuilles }, ecorce: { value: ecorce } };
    this.climbing = places.grimpe;
    for (const [name, plan] of Object.entries(kinds)) {
      const mine = places.arbres[name];
      if (!mine) continue;
      const slice = ([start, length]) => new Uint8Array(data, start, length);
      const attribute = sendVertices(this.renderer, unpackVertices(plan.v, TREE_BYTES, slice(plan.vb)), TREE_BYTES);
      const geometry = new THREE.InstancedBufferGeometry();
      geometry.setAttribute('pos', attribute('u16', 3, 0, true));
      geometry.setAttribute('uv', attribute('u16', 2, 3, true));
      geometry.setAttribute('nor', attribute('i8', 3, 10, true));
      geometry.setAttribute('vu', attribute('u8', 2, 13, false));
      const each = (size, values) => new THREE.InstancedBufferAttribute(new Float32Array(mine.flatMap(values)), size);
      geometry.setAttribute('pied', each(4, ([x, y, z, , , , , , turn]) => [x, y, z, turn]));
      geometry.setAttribute('pied2', each(4, ([, , , x, y, z, wide]) => [x, y, z, wide]));
      geometry.setAttribute('taille', each(1, ([, , , , , , , tall]) => [tall]));
      geometry.instanceCount = mine.length;
      geometry.setIndex(unpackIndex(this.renderer, plan.i, plan.v, slice(plan.ib)));
      // The leaves come after the wood, in no order: fewer of them still make a whole crown.
      if (this.light) geometry.setDrawRange(0, plan.wood + Math.floor(((plan.i - plan.wood) / 6) * PHONE_LEAVES) * 6);
      const own = { ...this.leafPictures, feuille: { value: plan.leaf }, lo: { value: new THREE.Vector3(...plan.lo) }, sp: { value: new THREE.Vector3(...plan.sp) } };
      place(geometry, material(GROWN_VERTEX, GROWN_FRAGMENT, own), material(GROWN_VERTEX, GROWN_DEPTH, own), false);
      await pause();
    }
  }

  // The rebuilt abbey is kept up: nothing grows on its walls.
  clearWalls() {
    const bare = this.standing === 'all' ? this.climbing ?? 0 : 0;
    for (const { geometry, total, copies } of this.leafy) geometry.instanceCount = total - bare * copies;
  }

  addLeaves(plan, packed, place, material, box) {
    const count = plan.leaves;
    this.leafy = [];
    const sent = sendVertices(this.renderer, unpackVertices(count, LEAF_BYTES, packed), LEAF_BYTES, { instanced: true });
    const foliage = (attribute, instances) => {
      const geometry = new THREE.InstancedBufferGeometry();
      geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1.15, 0, 0, 0.7, 0.72, 0, 0.7, -0.72, 0]), 3));
      geometry.setAttribute('ce', attribute('u16', 3, 0, true));
      geometry.setAttribute('ax', attribute('i8', 3, 6, true));
      geometry.setAttribute('bx', attribute('i8', 3, 9, true));
      geometry.setAttribute('ta', attribute('u8', 1, 12, true));
      geometry.setAttribute('alb', attribute('u8', 3, 13, true));
      geometry.setAttribute('amb', attribute('u8', 3, 16, true));
      geometry.instanceCount = instances;
      this.leafy.push({ geometry, total: instances, copies: instances / count });
      return geometry;
    };
    place(foliage(sent, count), material(LEAF_VERTEX, LEAF_FRAGMENT, box), material(LEAF_VERTEX, DEPTH_ONLY, box, { OMBRE: 1 }), false);
    if (this.light) return;
    // The same leaves, already on the graphics card, seen as sprays: nothing more to load.
    const usual = this.scene.children.at(-1);
    let sprays = null;
    this.showFine = (fine) => {
      if (fine && !sprays) {
        sprays = new THREE.Mesh(foliage(sent.repeated(FINES), count * FINES), material(FINE_LEAF_VERTEX, LEAF_FRAGMENT, box, { FINES }));
        sprays.frustumCulled = false;
        this.scene.add(sprays);
        this.clearWalls();
      }
      usual.visible = !fine;
      if (sprays) sprays.visible = fine;
      const [blades, reach] = fine ? GRASS.fine : GRASS.usual;
      this.grass.geometry.instanceCount = blades;
      this.grass.material.uniforms.R.value = reach;
    };
  }

  addGround(plan, bytes, place, surfaceGeometry, surface, caster, material) {
    const { width, depth, x: x0, y: y0, step } = GROUND;
    const view = new DataView(bytes.buffer, bytes.byteOffset);
    const heights = new Float32Array(width * depth);
    const tint = new Uint8Array(width * depth * 4);
    const vertices = new Uint8Array(width * depth * VERTEX_BYTES);
    const shorts = new Uint16Array(vertices.buffer);
    const normals = new Int8Array(vertices.buffer);
    const cos = Math.cos(ABBEY_TURN);
    const sin = Math.sin(ABBEY_TURN);
    for (let j = 0, k = 0; j < depth; j++) {
      for (let i = 0; i < width; i++, k++) {
        const at = k * GROUND.bytes;
        heights[k] = (view.getUint16(at, true) / 65535) * 16 - 8;
        for (let c = 0; c < 3; c++) {
          vertices[k * VERTEX_BYTES + 10 + c] = bytes[at + 2 + c];
          vertices[k * VERTEX_BYTES + 13 + c] = tint[k * 4 + c] = bytes[at + 5 + c];
        }
        const x = x0 + i * step;
        const y = y0 + j * step;
        const u = x * cos + y * sin;
        const v = -x * sin + y * cos;
        // Grass only grows in the garth and around the buildings.
        const lawn = (u > -15.4 && u < 11 && v > -13.5 && v < 29) || u > 26 || v > 31.5 || u < -24 || v < -16.5;
        tint[k * 4 + 3] = lawn ? bytes[at + 8] : 255;
        vertices[k * VERTEX_BYTES + 9] = GROUND_MATERIAL;
      }
    }
    for (let j = 0, k = 0; j < depth; j++) {
      for (let i = 0; i < width; i++, k++) {
        const position = [x0 + i * step, y0 + j * step, heights[k]];
        for (let c = 0; c < 3; c++) shorts[k * 8 + c] = ((position[c] - plan.LO[c]) / plan.SP[c]) * 65535;
        const dx = (heights[k + (i < width - 1 ? 1 : 0)] - heights[k - (i > 0 ? 1 : 0)]) / (2 * step);
        const dy = (heights[j < depth - 1 ? k + width : k] - heights[j > 0 ? k - width : k]) / (2 * step);
        const length = 127 / Math.hypot(dx, dy, 1);
        normals[k * VERTEX_BYTES + 6] = -dx * length;
        normals[k * VERTEX_BYTES + 7] = -dy * length;
        normals[k * VERTEX_BYTES + 8] = length;
      }
    }
    const indices = new Uint32Array((width - 1) * (depth - 1) * 6);
    let next = 0;
    for (let j = 0; j < depth - 1; j++) {
      for (let i = 0; i < width - 1; i++) {
        const a = j * width + i;
        indices.set([a, a + 1, a + width + 1, a, a + width + 1, a + width], next);
        next += 6;
      }
    }
    place(surfaceGeometry(vertices, sendIndex(this.renderer, indices, width * depth), [-50, -40, -8], [50, 55, 8]), surface, caster);
    this.heights = heights;
    this.tint = tint;

    const texture = (values, format, type) => {
      const made = new THREE.DataTexture(values, width, depth, format, type);
      made.minFilter = made.magFilter = THREE.LinearFilter;
      made.needsUpdate = true;
      return made;
    };
    const [blades, reach] = this.light ? GRASS.light : GRASS.usual;
    const room = this.light ? blades : GRASS.fine[0];
    const grass = new THREE.InstancedBufferGeometry();
    grass.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 0, 0, 1]), 3));
    grass.setAttribute('r', new THREE.InstancedBufferAttribute(new Float32Array(room * 4).map(() => Math.random()), 4));
    grass.instanceCount = blades;
    place(grass, material(GRASS_VERTEX, GRASS_FRAGMENT, {
      sol: { value: texture(Uint16Array.from(heights, THREE.DataUtils.toHalfFloat), THREE.RedFormat, THREE.HalfFloatType) },
      teinte: { value: texture(tint, THREE.RGBAFormat, THREE.UnsignedByteType) },
      R: { value: reach },
    }), null, false);
    this.grass = this.scene.children.at(-1);
  }

  // Beyond the survey: made up, always the same way, in hedges and woods.
  addDistantTrees(place, material) {
    let seed = 7;
    const random = () => {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      return seed / 4294967296;
    };
    const modulo = (a, b) => ((a % b) + b) % b;
    const trees = [];
    for (let k = 0; k < 40_000 && trees.length < this.woods.trees; k++) {
      const x = random() * 1500 - 750;
      const y = random() * 1500 - 750;
      const far = Math.hypot(x, y);
      if (far < 115) continue;
      const wood = Math.sin(x * 0.011 + 1) + Math.sin(y * 0.013 + 2.2) + Math.sin((x + y) * 0.007);
      const hedge = Math.min(modulo(x * 0.9 + y * 0.4, 130), modulo(y * 0.9 - x * 0.4, 110)) < 3.5;
      if ((far > 330 && wood > 0.1) || far > 560 || (hedge && random() < 0.8)) trees.push([x, y, -3.2, 0.65 + random() * 0.5, random() * 6.28]);
    }
    const shapes = 3;
    const triangles = this.woods.leaves;
    const crowded = material(TREE_VERTEX, TREE_FRAGMENT, { feuilles: this.leafPictures.feuilles });
    for (let shape = 0; shape < shapes; shape++) {
      const clumps = Array.from({ length: 24 }, () => {
        const angle = random() * 6.28;
        const z = (0.24 + random() * 0.7) * 14;
        const radius = 4.6 * Math.sqrt(Math.max(0.1, 1 - ((z / 14 - 0.62) / 0.42) ** 2)) * (0.3 + random() * 0.7);
        return [Math.cos(angle) * radius, Math.sin(angle) * radius, z, 1.6 + random() * 1.1];
      });
      const positions = new Float32Array(triangles * 9);
      const direction = () => new THREE.Vector3(random() - 0.5, random() - 0.5, random() - 0.5).normalize();
      for (let i = 0; i < triangles; i++) {
        const clump = clumps[Math.floor(random() * clumps.length)];
        const away = direction().multiplyScalar(clump[3] * (0.6 + random() * 0.4));
        const along = direction();
        const across = new THREE.Vector3().crossVectors(along, direction()).normalize();
        const size = this.woods.size * (0.7 + random() * 0.6);
        const center = new THREE.Vector3(clump[0] + away.x, clump[1] + away.y, clump[2] + away.z * 0.8);
        [[-1, 0], [0.7, 0.8], [0.7, -0.8]].forEach(([a, b], corner) => {
          center.clone().addScaledVector(along, a * size).addScaledVector(across, b * size).toArray(positions, i * 9 + corner * 3);
        });
      }
      const mine = trees.filter((_, i) => i % shapes === shape);
      const geometry = new THREE.InstancedBufferGeometry();
      geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
      geometry.setAttribute('pl', new THREE.InstancedBufferAttribute(new Float32Array(mine.flatMap((tree) => tree.slice(0, 4))), 4));
      geometry.setAttribute('an', new THREE.InstancedBufferAttribute(new Float32Array(mine.map((tree) => tree[4])), 1));
      geometry.instanceCount = mine.length;
      place(geometry, crowded, null, false);
    }
  }

  // A value of the ground grid at any point, from its four neighbours.
  onGround(values, size, offset, x, y) {
    const { width, depth, x: x0, y: y0, step } = GROUND;
    const i = THREE.MathUtils.clamp((x - x0) / step, 0, width - 2);
    const j = THREE.MathUtils.clamp((y - y0) / step, 0, depth - 2);
    const [a, b] = [Math.floor(i), Math.floor(j)];
    const at = (p, q) => values[(q * width + p) * size + offset];
    const { lerp } = THREE.MathUtils;
    return lerp(lerp(at(a, b), at(a + 1, b), i - a), lerp(at(a, b + 1), at(a + 1, b + 1), i - a), j - b);
  }

  // As the eye does, the exposure follows the light of the place: brighter under a roof than in the garth.
  wantedExposure({ x, y, z }) {
    const project = isProject(this.standing);
    const under = project && this.project.exposureAt({ x, y, z });
    if (under) return under;
    // Under the vaults, darker and darker away from the windows of the choir.
    const room = this.standing && !project ? this.church.roomAt({ x, y, z }) : null;
    if (room?.expo) return room.expo;
    if (room?.name === 'church') return CHURCH_EXPOSURE.choir + CHURCH_EXPOSURE.nave * THREE.MathUtils.clamp((13 - room.u) / 12, 0, 1);
    if (room) return CHURCH_EXPOSURE[room.name];
    const spot = [x * Math.cos(ABBEY_TURN) + y * Math.sin(ABBEY_TURN), y * Math.cos(ABBEY_TURN) - x * Math.sin(ABBEY_TURN), z];
    const dim = this.standing !== 'all' && DIM_PLACES.find(({ low, high }) => spot.every((at, k) => at > low[k] && at < high[k]));
    if (dim) return this.openRooms.get(dim.name)?.expo ?? dim.exposure;
    if (z - this.onGround(this.heights, 1, 0, x, y) > ABOVE_GROUND) return EXPOSURE_ABOVE;
    const light = 2 * (this.onGround(this.tint, 4, 1, x, y) / 255) ** 2;
    // The pale stone of the project would dazzle an eye opened for the shade of a hedge.
    return THREE.MathUtils.clamp(0.57 * (0.75 / Math.max(light, 0.03)) ** 0.42, 0.52, project ? 0.85 : 1.5);
  }

  // Draws the view into the page: one room if its place is given, otherwise everything around the buildings.
  // Returns whether another picture is needed for the exposure to settle.
  draw(view, width, height, copyToPage, place = null) {
    const now = performance.now();
    this.followPace(now);
    const { sharp, most = Infinity } = DETAILS[this.detail];
    const scale = Math.min(sharp, Math.max(1, Math.sqrt(most / (width * height)))) * this.quality;
    const w = Math.round(width * scale);
    const h = Math.round(height * scale);
    if (this.target.width !== w || this.target.height !== h) this.target.setSize(w, h);
    const { camera, uniforms } = this;
    // Just arrived from elsewhere: no eye needs time to get used to a place it was already in.
    const arrived = now - this.lastDraw > 1000 || camera.position.distanceTo(view.position) > JUMP;
    camera.position.copy(view.position);
    camera.quaternion.copy(view.quaternion);
    camera.fov = view.fov;
    camera.aspect = view.aspect;
    const room = this.rooms.get(place);
    camera.near = room ? ROOM_NEAR : NEAR;
    camera.far = FAR;
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    if (room) {
      this.lastDraw = 0;
      this.renderer.setRenderTarget(this.target);
      this.renderer.clear();
      this.renderer.render(room.scene, camera);
      copyToPage(this.copy);
      return false;
    }
    // The rebuilt refectory stands where the shop is.
    const shop = this.openRooms.get('boutique');
    // And when everything stands, no room of today does.
    for (const { group } of this.openRooms.values()) group.visible = this.standing !== 'all';
    if (shop) shop.group.visible = this.standing !== 'refectory' && this.standing !== 'all';
    if (this.standing === 'all') this.church.tiles.follow(camera.position);
    uniforms.pas0.value = (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2)) / h;
    // Under the lower sun, that strikes the walls full in the face, a little less light outside.
    const seen = this.wantedExposure(camera.position);
    const wanted = this.standing === 'all' && seen < 1.5 ? seen * 0.8 : seen;
    const elapsed = Math.min((now - this.lastDraw) / 1000, 0.1);
    this.lastDraw = now;
    this.exposure = arrived ? wanted : this.exposure + (wanted - this.exposure) * (1 - Math.exp(-elapsed * this.adapting));
    uniforms.expo.value = this.exposure;
    this.alive = Boolean(this.people?.update(this.steady ? 0 : now / 1000, camera, this.peopled && this.standing === 'all' && uniforms.perte.value === 0)) && !this.steady;
    const paint = (over = 1) => {
      this.renderer.setRenderTarget(this.target);
      this.renderer.clear();
      this.renderer.render(this.scene, camera);
      if (this.standing) {
        // What costs most goes first when the machine cannot keep up.
        const developed = this.lens.apply(this.target, camera, uniforms.expo.value, !this.light && this.detail !== 'fluide' && this.quality > SHADED_ABOVE);
        developed.blendAlpha = over;
        copyToPage(developed);
      } else copyToPage(this.copy);
    };
    const { leaving } = this;
    if (leaving) {
      leaving.since += elapsed;
      if (leaving.since >= BLEND) {
        this.leaving = null;
        this.dropShadows();
      } else {
        const shadows = uniforms.ombre.value;
        this.chooseVersion(leaving.standing);
        uniforms.ombre.value = leaving.shadows;
        uniforms.expo.value = leaving.exposure;
        paint();
        this.chooseVersion(this.standing);
        uniforms.ombre.value = shadows;
        uniforms.expo.value = this.exposure;
      }
    }
    paint(this.leaving ? THREE.MathUtils.smoothstep(leaving.since, 0, BLEND) : 1);
    return Boolean(this.leaving) || Math.abs(wanted - this.exposure) > 0.005;
  }

  // Sharpness and richness, at the visitor's choice: 'fluide', 'auto' or 'haute'.
  setDetail(detail) {
    this.detail = detail;
    this.quality = this.ceiling = 1;
    this.easy = this.raised = this.pictures = this.elapsed = this.lastDraw = 0;
    const fine = Boolean(DETAILS[detail].fine) && !this.light;
    this.showFine?.(fine);
  }

  // Too slow for this machine: fewer pixels, until it has been at ease for a while.
  followPace(now) {
    const gap = (now - this.lastPicture) * (this.idle ? QUALITY.idle : 1);
    this.lastPicture = now;
    // A pause between two pictures means the view was at rest. Two versions drawn at once say nothing of the machine.
    if (gap > 250 || this.leaving) return;
    this.elapsed += gap;
    this.pictures += 1;
    if (this.pictures < QUALITY.sample) return;
    const pace = this.elapsed / this.pictures;
    this.pictures = this.elapsed = 0;
    this.raised -= 1;
    if (DETAILS[this.detail].fine) {
      // Asked for: only what cannot be used at all is given up.
      if (pace > QUALITY.hopeless) this.onTooSlow();
    } else if (pace > QUALITY.slow) {
      // Raised a moment ago: too much for this machine, not again.
      if (this.raised > 0) this.ceiling = this.quality * QUALITY.step;
      this.quality = Math.max(QUALITY.min, this.quality * QUALITY.step);
      this.easy = this.raised = 0;
    } else if (pace < QUALITY.fast && this.quality < this.ceiling) {
      this.easy += 1;
      if (this.easy < QUALITY.patience) return;
      this.quality = Math.min(this.ceiling, this.quality / QUALITY.step);
      this.easy = 0;
      this.raised = QUALITY.patience;
    } else {
      this.easy = 0;
    }
  }
}
