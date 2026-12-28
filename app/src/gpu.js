// What the graphics card holds, without keeping a second copy in the page: a phone closes a page that takes too much.
import * as THREE from 'three';
import { MeshoptDecoder } from 'meshoptimizer/decoder';

const SHORT_INDEX = 65_536;

// Around positions from 0 to 1: once sent, they are no longer here to be measured.
export const UNIT_SPHERE = new THREE.Sphere(new THREE.Vector3(0.5, 0.5, 0.5), 1);

export function forgetAfterUpload(attribute) {
  return attribute.onUpload(function forget() { this.array = null; });
}

// Vertices made of several kinds of numbers, sent once: three.js, given one array for each kind, would send them all
// each time. Returns what makes an attribute: the kind of number, how many, and how far in the vertex, in that kind.
export function sendVertices(renderer, bytes, stride, { instanced = false } = {}) {
  const gl = renderer.getContext();
  const buffer = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ARRAY_BUFFER, bytes, gl.STATIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER, null);
  // times: how many copies in a row share the same values.
  const describe = (times) => {
    const kinds = {};
    for (const [name, type, Numbers] of [['u16', gl.UNSIGNED_SHORT, Uint16Array], ['u8', gl.UNSIGNED_BYTE, Uint8Array], ['i8', gl.BYTE, Int8Array]]) {
      const size = Numbers.BYTES_PER_ELEMENT;
      const seen = new THREE.GLBufferAttribute(buffer, type, stride / size, size, bytes.byteLength / stride);
      Object.assign(seen, { isInterleavedBuffer: true, stride: stride / size, array: new Numbers(0) });
      if (instanced) Object.assign(seen, { isInstancedInterleavedBuffer: true, meshPerAttribute: times });
      kinds[name] = seen;
    }
    return (kind, length, offset, normalized) => new THREE.InterleavedBufferAttribute(kinds[kind], length, offset, normalized);
  };
  return Object.assign(describe(1), { repeated: describe });
}

// Sent at once too: left to three.js, it would wait in the page for the first picture. On two bytes each where the
// vertices are few enough, instead of four.
export function sendIndex(renderer, indices, vertexCount) {
  const short = vertexCount < SHORT_INDEX;
  const values = short && indices.BYTES_PER_ELEMENT > 2 ? Uint16Array.from(indices) : indices;
  const gl = renderer.getContext();
  const buffer = gl.createBuffer();
  // Such a buffer, once bound, belongs to the shape being drawn: not to the one three.js was at.
  const shape = gl.getParameter(gl.VERTEX_ARRAY_BINDING);
  gl.bindVertexArray(null);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buffer);
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, values, gl.STATIC_DRAW);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, null);
  gl.bindVertexArray(shape);
  return new THREE.GLBufferAttribute(buffer, short ? gl.UNSIGNED_SHORT : gl.UNSIGNED_INT, 1, values.BYTES_PER_ELEMENT, values.length);
}

// Pieces are unpacked one after the other in the same place: a new one each time would pile up until the browser tidies.
const places = {};
function placeFor(name, bytes) {
  if (!(places[name]?.byteLength >= bytes)) places[name] = new ArrayBuffer(bytes);
  return new Uint8Array(places[name], 0, bytes);
}
export function unpackVertices(count, stride, packed) {
  const bytes = placeFor('vertices', count * stride);
  MeshoptDecoder.decodeVertexBuffer(bytes, count, stride, packed);
  return bytes;
}
export function unpackIndex(renderer, count, vertexCount, packed) {
  const size = vertexCount < SHORT_INDEX ? 2 : 4;
  const bytes = placeFor('indices', count * size);
  MeshoptDecoder.decodeIndexBuffer(bytes, count, size, packed);
  return sendIndex(renderer, new (size === 2 ? Uint16Array : Uint32Array)(bytes.buffer, 0, count), vertexCount);
}
export function forgetPlaces() {
  for (const name of Object.keys(places)) delete places[name];
}

// Pictures are decoded in the page's memory: send them at once, then let them go.
export function sendPicture(renderer, texture) {
  texture.needsUpdate = true;
  renderer.initTexture(texture);
  texture.image.close();
}

// What was sent this way is not known to three.js: a model that goes must take it along.
export function forgetScene(renderer, scene) {
  const gl = renderer.getContext();
  const buffers = new Set();
  const textures = new Set();
  scene.traverse(({ geometry, material }) => {
    for (const attribute of geometry ? [...Object.values(geometry.attributes), geometry.index] : []) {
      const sent = attribute?.isInterleavedBufferAttribute ? attribute.data : attribute;
      if (sent?.isGLBufferAttribute) buffers.add(sent.buffer);
    }
    geometry?.dispose();
    for (const { value } of Object.values(material?.uniforms ?? {})) if (value?.isTexture) textures.add(value);
    if (material?.map) textures.add(material.map);
    material?.dispose();
  });
  for (const texture of textures) texture.dispose();
  for (const buffer of buffers) gl.deleteBuffer(buffer);
}
