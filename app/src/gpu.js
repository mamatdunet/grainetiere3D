// What the graphics card holds, without keeping a second copy in the page: a phone closes a page that takes too much.
import * as THREE from 'three';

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

// On two bytes each where the vertices are few enough, instead of four.
export function makeIndex(indices, vertexCount) {
  return forgetAfterUpload(new THREE.BufferAttribute(vertexCount < SHORT_INDEX ? Uint16Array.from(indices) : indices, 1));
}

// Pictures are decoded in the page's memory: send them at once, then let them go.
export function sendPicture(renderer, texture) {
  texture.needsUpdate = true;
  renderer.initTexture(texture);
  texture.image.close();
}
