import * as THREE from 'three';
// One InstancedMesh per model part for the whole map. The visible set (distance + padded view cone) is
// rewritten only when the camera has moved or turned enough, so draws stay at one per model.
export class InstanceField {
  constructor(group) { this.group = group; this.sets = []; this.pos = new THREE.Vector3(1e9, 0, 0); this.dir = new THREE.Vector3(); this.c = 0; }
  add(name, geo, mw, mat, list, dist, layer) {
    const n = list.length, all = new Float32Array(n*16), col = new Float32Array(n*3), g = geo.clone(); g.applyMatrix4 && 0; const q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), m = new THREE.Matrix4(), c = new THREE.Color();
    // bake the quantisation transform into the instance matrix
    list.forEach((e, i) => { m.compose(p.set(e[0], e[1], e[2]), q.setFromAxisAngle(up, e[3]), s.setScalar(e[4])).multiply(mw); m.toArray(all, i*16); const h = e[5]; col[i*3] = (h>>16 & 255)/255; col[i*3+1] = (h>>8 & 255)/255; col[i*3+2] = (h & 255)/255; });
    const mesh = new THREE.InstancedMesh(g, mat, n); mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(n*3), 3); mesh.instanceColor.setUsage(THREE.DynamicDrawUsage); mesh.frustumCulled = false; mesh.layers.set(layer); mesh.count = 0; mesh.name = 'i-' + name; mesh.matrixAutoUpdate = false; this.group.add(mesh);
    const pos = new Float32Array(n*3); list.forEach((e, i) => { pos[i*3] = e[0]; pos[i*3+1] = e[1]; pos[i*3+2] = e[2]; }); geo.computeBoundingSphere(); const scale = mw.getMaxScaleOnAxis();
    this.sets.push({ mesh, all, col, pos, n, d: dist, r: geo.boundingSphere.radius*scale + 2 });
  }
  update(camera) {
    const e = camera.matrixWorld.elements, x = e[12], y = e[13], z = e[14]; const dx = -e[8], dy = -e[9], dz = -e[10], moved = (x-this.pos.x)**2 + (y-this.pos.y)**2 + (z-this.pos.z)**2, turn = dx*this.dir.x + dy*this.dir.y + dz*this.dir.z;
    if (moved < 9 && turn > .9962) return; this.pos.set(x, y, z); this.dir.set(dx, dy, dz);
    const l = Math.hypot(dx, dz) || 1, fx = dx/l, fz = dz/l, half = Math.atan(Math.tan((camera.fov ?? 60)*Math.PI/360)*(camera.aspect ?? 1.7)) + .16, wide = Math.abs(dy) > .75, cs = Math.cos(half), sn = Math.sin(half);
    for (const s of this.sets) { const M = s.mesh.instanceMatrix.array, C = s.mesh.instanceColor.array; let k = 0; const d2 = s.d*s.d, pad = s.r + 5;
      for (let i = 0; i < s.n; i++) { const px = s.pos[i*3]-x, pz = s.pos[i*3+2]-z, r2 = px*px + pz*pz; if (r2 > d2) continue; if (r2 > 1600 && !wide) { const f = px*fx + pz*fz, r = Math.abs(-px*fz + pz*fx); if (r*cs - f*sn > pad) continue; } const o = i*16, t = k*16; for (let j = 0; j < 16; j++) M[t+j] = s.all[o+j]; C[k*3] = s.col[i*3]; C[k*3+1] = s.col[i*3+1]; C[k*3+2] = s.col[i*3+2]; k++; }
      s.mesh.count = k; s.mesh.visible = k > 0; if (k) { const a = s.mesh.instanceMatrix, b = s.mesh.instanceColor; a.clearUpdateRanges(); a.addUpdateRange(0, k*16); a.needsUpdate = true; b.clearUpdateRanges(); b.addUpdateRange(0, k*3); b.needsUpdate = true; } }
  }
}
