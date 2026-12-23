import * as THREE from 'three';
/** A mesh made of many ranges of one geometry, drawn in one call (WEBGL_multi_draw). */
export class MultiMesh extends THREE.Mesh {
  constructor(geometry, material, cap) { super(geometry, material); this.isBatchedMesh = true; this._multiDrawStarts = new Int32Array(cap); this._multiDrawCounts = new Int32Array(cap); this._multiDrawCount = 0; this._colorsTexture = null; this._matricesTexture = null; this._indirectTexture = null; this._multiDrawInstances = null; this.frustumCulled = false; this.matrixAutoUpdate = false; this.cap = cap; }
  begin() { this._multiDrawCount = 0; }
  push(first, count) { const i = this._multiDrawCount; if (i >= this.cap) return -1; this._multiDrawStarts[i] = first*4; this._multiDrawCounts[i] = count; this._multiDrawCount = i+1; return i; }
  raycast() {} computeBoundingBox() {} computeBoundingSphere() {}
}
/** Lets one mesh cast its shadow from a second, simpler list of ranges. */
export function shadowList(mesh, cap) { const S = { s: new Int32Array(cap), c: new Int32Array(cap), n: 0 }; let s, c, n; mesh.onBeforeShadow = () => { s = mesh._multiDrawStarts; c = mesh._multiDrawCounts; n = mesh._multiDrawCount; mesh._multiDrawStarts = S.s; mesh._multiDrawCounts = S.c; mesh._multiDrawCount = S.n; }; mesh.onAfterShadow = () => { mesh._multiDrawStarts = s; mesh._multiDrawCounts = c; mesh._multiDrawCount = n; }; return S; }
