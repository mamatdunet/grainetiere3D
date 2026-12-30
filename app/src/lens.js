// What turns the coloured picture into something closer to a photograph, once it is drawn and before it reaches the page:
// the soft shade of corners and of whatever touches the ground, the sunbeams in the dust of the great rooms, the glow around
// what dazzles, and a little of what a lens and a film do. Only for the rebuilt abbey (see color.js).
import * as THREE from 'three';

const TRIANGLE = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
const VERTEX = 'in vec3 position; out vec2 uv; void main() { uv = position.xy * 0.5 + 0.5; gl_Position = vec4(position.xy, 0.0, 1.0); }';
const HEAD = 'precision highp float; precision highp sampler2D; in vec2 uv; out vec4 o;\n';

// Rooms with dust in their air, along the abbey's axes: the nave, the crossing with its arms, the choir, the refectory.
// From, to, and how thick the air is.
const AIR = [
  [[-22.4, 30.5, -0.5], [11.6, 40.8, 12.5], 1],
  [[11.6, 20.8, -0.5], [22, 50.5, 13], 1],
  [[22, 30.5, -0.5], [33, 40.8, 12], 1],
  [[-20.6, -14, -2.4], [3.8, -5.2, 7.5], 1.5],
];

// Half the size of the picture. r: how open the place is, g: sunlight met on the way, ba: how far, to blur within one surface.
const SHADE = /* glsl */ `
uniform sampler2D depth, ombre; uniform vec2 texel, lens; uniform float near, far, pas, beams; uniform mat4 toWorld, matO; uniform vec3 L;
uniform vec3 airLow[${AIR.length}], airHigh[${AIR.length}]; uniform float airThick[${AIR.length}];
const int LOOKS = 12, STEPS = 28;
float away(vec2 p) { float z = textureLod(depth, p, 0.).r; return near * far / (far - z * (far - near)); }
vec3 at(vec2 p) { float d = away(p); return vec3((p * 2. - 1.) * lens * d, -d); }
void main() {
  // At the middle of a point of the full picture: between two, either could be read.
  vec2 uv = (floor(gl_FragCoord.xy) * 2. + .5) * texel; vec3 p = at(uv);
  // Sixteen patterns, that the blur puts back together.
  ivec2 c = ivec2(gl_FragCoord.xy) & 3; float turn = float((c.x * 5 + c.y * 7 + (c.x ^ c.y) * 3) & 15) / 16.;
  float open = 1.;
  if (-p.z < 70.) {
    vec3 r = at(uv + vec2(texel.x, 0.)), l = at(uv - vec2(texel.x, 0.)), t = at(uv + vec2(0., texel.y)), b = at(uv - vec2(0., texel.y));
    vec3 dx = abs(r.z - p.z) < abs(l.z - p.z) ? r - p : p - l, dy = abs(t.z - p.z) < abs(b.z - p.z) ? t - p : p - b;
    vec3 n = normalize(cross(dx, dy)); float reach = 1.1, sum = 0.;
    vec2 wide = min(vec2(reach / -p.z) / lens * .5, vec2(.22));
    for (int i = 0; i < LOOKS; i++) {
      float k = (float(i) + .5 + turn * .5) / float(LOOKS), a = (float(i) * 2.399963 + turn * 6.2831853);
      vec3 v = at(uv + vec2(cos(a), sin(a)) * wide * k * k) - p; float d = length(v);
      sum += clamp(dot(v, n) / (d + .004) - .08 - .004 * -p.z / (d + .01), 0., 1.) * (1. - smoothstep(reach * .35, reach * 1.2, d));
    }
    open = mix(pow(clamp(1. - 2.1 * sum / float(LOOKS), 0., 1.), 1.4), 1., smoothstep(30., 70., -p.z));
  }
  float lit = 0.;
  if (beams > 0.) {
    vec3 eye = toWorld[3].xyz, ray = (toWorld * vec4(p, 1.)).xyz - eye; float far_ = length(ray), end = min(far_, 45.); ray /= far_;
    float turnA = .32556, c0 = .94552, gone = 0.; float step_ = end / float(STEPS);
    vec3 from = vec3(eye.x * c0 - eye.y * turnA, eye.x * turnA + eye.y * c0, eye.z), way = vec3(ray.x * c0 - ray.y * turnA, ray.x * turnA + ray.y * c0, ray.z);
    for (int i = 0; i < STEPS; i++) {
      float s = (float(i) + turn) * step_; vec3 q = from + way * s; float thick = 0.;
      for (int k = 0; k < ${AIR.length}; k++) if (all(greaterThan(q, airLow[k])) && all(lessThan(q, airHigh[k]))) thick = airThick[k];
      if (thick == 0.) continue;
      vec3 m = (matO * vec4(eye + ray * s, 1.)).xyz * .5 + .5;
      lit += thick * step(m.z, textureLod(ombre, m.xy, 0.).r) * step_;
    }
    lit *= beams * (.6 + .8 * pow(max(dot(ray, L), 0.), 4.));
  }
  float d = clamp(-p.z / 120., 0., 1.) * 255.; o = vec4(open, 1. - exp(-lit), floor(d) / 255., fract(d));
}`;

const BLUR = /* glsl */ `
uniform sampler2D from; uniform vec2 texel;
void main() {
  vec4 m = textureLod(from, uv, 0.); float z = m.b + m.a / 255., w = 0.; vec2 s = vec2(0.);
  for (int y = -2; y < 2; y++) for (int x = -2; x < 2; x++) {
    vec4 t = textureLod(from, uv + vec2(x, y) * texel, 0.); float k = exp(-abs(t.b + t.a / 255. - z) / (.0012 + z * .03)) + 1e-4; s += t.rg * k; w += k;
  }
  o = vec4(s / w, m.ba);
}`;

// What dazzles, smaller and smaller, then back up.
const GLOW = /* glsl */ `
uniform sampler2D from; uniform vec2 texel; uniform float first;
void main() {
  vec3 s = vec3(0.); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec3 c = textureLod(from, uv + vec2(x, y) * texel * 1.35, 0.).rgb; if (first > .5) { float m = max(c.r, max(c.g, c.b)); c *= smoothstep(.80, 1., m); }
    s += c * (2. - abs(float(x))) * (2. - abs(float(y))); }
  o = vec4(s / 16., 1.);
}`;

const DEVELOP = /* glsl */ `
uniform sampler2D picture, shade, glow, wide; uniform float shaded, shine; uniform vec2 texel; uniform vec3 dust; uniform sampler2D depth; uniform float near, far, shape, mend;
float away(ivec2 p) { float z = texelFetch(depth, clamp(p, ivec2(0), textureSize(depth, 0) - 1), 0).r; return near * far / (far - z * (far - near)); }
void main() {
  vec3 c = textureLod(picture, uv, 0.).rgb;
  // Indoors, daylight shows as dots through the hair's breadth between two pieces of the model: what lies on both sides covers it.
  if (mend > .5) {
    // The picture is larger or smaller than the page, depending on the quality: a point of one is not the same point of the other.
    ivec2 p = ivec2(uv * vec2(textureSize(depth, 0))); float most = 0.; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) most = max(most, away(p + ivec2(x, y)));
    int r = max(2, int(floor(float(textureSize(depth, 0).y) / 450. + .5)));
    for (int k = 0; k < 8; k++) {
      int m = k & 3, e = k < 4 ? r : 2 * r; ivec2 s = (m == 0 ? ivec2(0, 1) : m == 1 ? ivec2(1, 0) : m == 2 ? ivec2(1, 1) : ivec2(1, -1)) * e; float a = away(p + s), b = away(p - s), least = min(a, b), gap = abs(a - b);
      // Seen far beyond, or a mere spark on one same surface.
      bool through = most > max(a, b) + 20. && gap < .2 * least, spark = k < 4 && gap < .05 * least;
      if (through || spark) c = min(c, max(texelFetch(picture, clamp(p + s, ivec2(0), textureSize(picture, 0) - 1), 0).rgb, texelFetch(picture, clamp(p - s, ivec2(0), textureSize(picture, 0) - 1), 0).rgb) + (through ? 0. : .05)); }
  }
  if (shaded > .5) {
    // From the four nearest of the smaller picture, those of the same surface.
    float z = textureLod(depth, uv, 0.).r; z = clamp(near * far / (far - z * (far - near)) / 120., 0., 1.); vec2 q = uv / texel - .5, i = floor(q), f = q - i, s = vec2(0.); float w = 0.;
    for (int y = 0; y < 2; y++) for (int x = 0; x < 2; x++) {
      vec4 t = texelFetch(shade, clamp(ivec2(i) + ivec2(x, y), ivec2(0), textureSize(shade, 0) - 1), 0);
      float k = ((x == 0 ? 1. - f.x : f.x) * (y == 0 ? 1. - f.y : f.y) + .02) * (exp(-abs(t.b + t.a / 255. - z) / (.0008 + z * .02)) + 1e-4); s += t.rg * k; w += k; }
    s /= w; float light = dot(c, vec3(.3, .59, .11));
    // Shade takes less from what the sun strikes, and keeps a little of the colour of the place.
    float a = mix(s.x, 1., .45 * smoothstep(.55, .95, light)); c *= mix(vec3(a), vec3(1.), .18 * (1. - a) * vec3(1.3, 1., .7));
    c = 1. - (1. - c) * (1. - s.y * dust);
  }
  c = 1. - (1. - c) * (1. - min(shine * (textureLod(glow, uv, 0.).rgb * .55 + textureLod(wide, uv, 0.).rgb * .75), .9));
  // Cooler in the shade, warmer in the light, darker towards the corners, and a grain too fine to see that spares the sky its bands.
  float g = dot(c, vec3(.3, .59, .11)); c += (vec3(.012, .002, -.014) * smoothstep(.35, .9, g) + vec3(-.006, 0., .009) * (1. - smoothstep(0., .4, g))) * smoothstep(0., .08, g);
  vec2 e = (uv - .5) * vec2(min(shape, 1.4), 1.); c *= 1. - .13 * smoothstep(.3, 1.1, length(e) * 1.25);
  c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - .5) / 170.;
  o = vec4(c, 1.);
}`;

const small = (type = THREE.LinearFilter) => new THREE.WebGLRenderTarget(1, 1, { depthBuffer: false, minFilter: type, magFilter: type });

export class Lens {
  // shaded: with the shade and the beams, which need to know how far everything is; not on a phone.
  constructor(renderer, scene, shaded) {
    this.renderer = renderer;
    this.shaded = shaded;
    this.quad = new THREE.Mesh(TRIANGLE);
    this.quad.frustumCulled = false;
    this.stage = new THREE.Scene();
    this.stage.add(this.quad);
    this.eye = new THREE.Camera();
    const pass = (fragment, uniforms) => new THREE.RawShaderMaterial({
      glslVersion: THREE.GLSL3, vertexShader: VERTEX, fragmentShader: HEAD + fragment, depthTest: false, depthWrite: false,
      uniforms: Object.fromEntries(Object.entries(uniforms).map(([name, value]) => [name, { value }])),
    });
    const vectors = (k) => AIR.map((room) => new THREE.Vector3(...room[k]));
    const texel = () => new THREE.Vector2();
    // Halves of halves.
    this.glows = [small(), small(), small(), small()];
    this.glow = pass(GLOW, { from: null, texel: texel(), first: 0 });
    this.develop = pass(DEVELOP, {
      picture: null, shade: null, depth: null, glow: this.glows[1].texture, wide: this.glows[3].texture, shaded: Number(shaded), shine: 0.5, texel: texel(), dust: new THREE.Vector3(1, 0.93, 0.8), near: 0.1, far: 1000, shape: 1, mend: 0,
    });
    // Over what the page already shows, as much as blendAlpha says (see draw in color.js).
    Object.assign(this.develop, { blending: THREE.CustomBlending, blendSrc: THREE.ConstantAlphaFactor, blendDst: THREE.OneMinusConstantAlphaFactor, blendAlpha: 1 });
    if (!shaded) return;
    this.rough = small(THREE.NearestFilter);
    this.smooth = small(THREE.NearestFilter);
    this.shade = pass(SHADE, {
      depth: null, texel: texel(), lens: texel(), near: 0.1, far: 1000, beams: 0, toWorld: null, airLow: vectors(0), airHigh: vectors(1), airThick: AIR.map(([, , thick]) => thick),
    });
    for (const name of ['ombre', 'matO', 'pas', 'L']) this.shade.uniforms[name] = scene[name];
    this.blur = pass(BLUR, { from: this.rough.texture, texel: texel() });
  }

  // Made ready ahead, so that nothing stops when it is first used.
  compile() {
    for (const material of [this.shade, this.blur, this.glow, this.develop]) {
      if (!material) continue;
      this.quad.material = material;
      this.renderer.compile(this.stage, this.eye);
    }
  }

  run(material, target) {
    this.quad.material = material;
    this.renderer.setRenderTarget(target);
    this.renderer.render(this.stage, this.eye);
  }

  // Works from the picture just drawn; returns the material that shows the result. exposure: how far the eye is open.
  apply(target, camera, exposure, shaded = this.shaded) {
    const { width, height } = target;
    const size = (one, by) => {
      const [w, h] = [Math.max(1, Math.ceil(width / by)), Math.max(1, Math.ceil(height / by))];
      if (one.width !== w || one.height !== h) one.setSize(w, h);
      return one;
    };
    const { develop, glow, glows } = this;
    develop.uniforms.picture.value = target.texture;
    develop.uniforms.shaded.value = Number(shaded);
    develop.uniforms.shape.value = camera.aspect;
    develop.uniforms.mend.value = Number(shaded && exposure > 2.5);
    if (shaded) {
      const lens = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2);
      const rough = size(this.rough, 2);
      const { uniforms } = this.shade;
      uniforms.depth.value = develop.uniforms.depth.value = target.depthTexture;
      uniforms.texel.value.set(1 / width, 1 / height);
      uniforms.lens.value.set(lens * camera.aspect, lens);
      uniforms.near.value = develop.uniforms.near.value = camera.near;
      uniforms.far.value = develop.uniforms.far.value = camera.far;
      uniforms.toWorld.value = camera.matrixWorld;
      // Dust only shows to an eye used to the dark.
      uniforms.beams.value = 0.17 * THREE.MathUtils.smoothstep(exposure, 1.5, 9);
      this.run(this.shade, rough);
      this.blur.uniforms.texel.value.set(1 / rough.width, 1 / rough.height);
      this.run(this.blur, size(this.smooth, 2));
      develop.uniforms.shade.value = this.smooth.texture;
      develop.uniforms.texel.value.copy(this.blur.uniforms.texel.value);
    }
    let from = target;
    for (const [k, one] of glows.entries()) {
      glow.uniforms.from.value = from.texture;
      glow.uniforms.first.value = Number(k === 0);
      size(one, 4 * 2 ** k);
      glow.uniforms.texel.value.set(1 / one.width, 1 / one.height).multiplyScalar(k ? 0.75 : 0.6);
      this.run(glow, one);
      from = one;
    }
    return develop;
  }
}
