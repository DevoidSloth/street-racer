import * as THREE from 'three';
// Splat every emitter in the city into one top-down irradiance map. Everything in the world samples it.
export function bakeLightMap(renderer, lights, size, res = 2048) {
  const rt = new THREE.WebGLRenderTarget(res, res, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter });
  const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1,-1,0, 1,-1,0, 1,1,0, -1,1,0]), 3)); g.setIndex([0,1,2,0,2,3]);
  const n = lights.length, a = new Float32Array(n*4), c = new Float32Array(n*4), col = new THREE.Color();
  lights.forEach((l, i) => {
    col.set(l.color); a.set([l.x, l.z, l.range*1.25, Math.max(1.2, l.y)], i*4);
    const k = { lamp: 2.6, neon: 1.5, screen: 1.9, shop: 1.3 }[l.kind] ?? 1.5;
    c.set([col.r*l.intensity*k, col.g*l.intensity*k, col.b*l.intensity*k, 1], i*4);
  });
  g.setAttribute('a', new THREE.InstancedBufferAttribute(a, 4)); g.setAttribute('c', new THREE.InstancedBufferAttribute(c, 4)); g.instanceCount = n;
  const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true, side: THREE.DoubleSide,
    uniforms: { s: { value: size } },
    vertexShader: `in vec4 a;in vec4 c;uniform float s;out vec2 p;out vec3 k;flat out vec2 q;void main(){p=position.xy;k=c.rgb;q=a.zw;gl_Position=vec4((a.xy+position.xy*a.z)/s*2.,0.,1.);}`,
    fragmentShader: `in vec2 p;in vec3 k;flat in vec2 q;out vec4 o;void main(){float r=length(p);if(r>1.)discard;float d=r*q.x,h=clamp(q.y,1.5,9.);float w=1.-r*r;o=vec4(k*w*w*h*h/(h*h+d*d)*.09,1.);}` });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; const sc = new THREE.Scene(); sc.add(mesh);
  const cam = new THREE.Camera(), old = renderer.getRenderTarget();
  renderer.setRenderTarget(rt); renderer.setClearColor(0, 1); renderer.clear(); renderer.render(sc, cam); renderer.setRenderTarget(old);
  g.dispose(); m.dispose();
  const T = rt.texture; T.addEventListener('dispose', function f() { T.removeEventListener('dispose', f); rt.dispose(); }); return T;
}
