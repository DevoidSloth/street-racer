import * as THREE from 'three';
// Live cube probe around the player; double buffered, a few faces per frame, box-filtered mips used as roughness levels.
export class Probe {
  constructor(size = 256) {
    const mk = () => new THREE.WebGLCubeRenderTarget(size, { type: THREE.HalfFloatType, generateMipmaps: false, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });
    this.a = mk(); this.b = mk(); this.face = 0; this.pos = new THREE.Vector3(); this.uniform = { value: this.a.texture }; this.size = size;
    const dirs = [[1,0,0,0,-1,0],[-1,0,0,0,-1,0],[0,1,0,0,0,1],[0,-1,0,0,0,-1],[0,0,1,0,-1,0],[0,0,-1,0,-1,0]];
    this.cams = dirs.map(d => { const c = new THREE.PerspectiveCamera(-90, 1, .3, 700); c.up.set(d[3], d[4], d[5]); c.lookAt(d[0], d[1], d[2]); c.layers.set(0); c.updateMatrixWorld(); return c; });
    // three flips cube cameras using WebGL coordinate system: same set-up as THREE.CubeCamera
    this.ref = new THREE.CubeCamera(.3, 700, this.a);
    this.ref.coordinateSystem = null;
  }
  update(renderer, scene, pos, faces = 2) {
    if (this.ref.coordinateSystem !== renderer.coordinateSystem) { this.ref.coordinateSystem = renderer.coordinateSystem; this.ref.updateCoordinateSystem(); this.ref.children.forEach(c => { c.layers.set(0); c.layers.enable(3); }); }
    const old = renderer.getRenderTarget(), xr = renderer.shadowMap.autoUpdate; renderer.shadowMap.autoUpdate = false;
    for (let i = 0; i < faces; i++) {
      if (this.face === 0) { this.pos.copy(pos); }
      this.ref.position.copy(this.pos); this.ref.updateMatrixWorld(true);
      const last = this.face === 5; this.b.texture.generateMipmaps = last;
      renderer.setRenderTarget(this.b, this.face); renderer.clear(); renderer.render(scene, this.ref.children[this.face]);
      if (last) { renderer.setRenderTarget(old); const t = this.a; this.a = this.b; this.b = t; this.uniform.value = this.a.texture; this.face = 0; } else this.face++;
    }
    renderer.setRenderTarget(old); renderer.shadowMap.autoUpdate = xr;
  }
}
