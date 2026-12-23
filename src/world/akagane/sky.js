import * as THREE from 'three';
export function makeSky(mats, tex) {
  const m = mats.make(`out vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position*100.,1.);gl_Position=p.xyww;gl_Position.z*=.99999;}`, `in vec3 vD;uniform sampler2D uSky;
  void main(){vec3 d=normalize(vD);float e=asin(clamp(d.y,-1.,1.)),v=pow(clamp((e+.3)/1.87,0.,1.),1./1.8);float a=atan(d.z,d.x)/6.2831853+.5;float a2=fract(a+.5)-.5;vec2 gx=vec2(abs(dFdx(a))<abs(dFdx(a2))?dFdx(a):dFdx(a2),dFdx(v)),gy=vec2(abs(dFdy(a))<abs(dFdy(a2))?dFdy(a):dFdy(a2),dFdy(v));
   vec3 c=textureGrad(uSky,vec2(a,1.-v),gx,gy).rgb;c=(exp2(c*8.2)-1.)/8.;float s=dot(d,uSunDir);c+=uSunCol*(smoothstep(.99992,.99996,s)*34.+pow(max(s,0.),2600.)*3.);
   // valley haze takes over below the horizon
   c=mix(c,uFogColor+uInsc*pow(max(s,0.),6.)*.5,smoothstep(-.05,-.22,d.y));o=vec4(c,1.);}`, { uSky: { value: tex } }, { side: THREE.BackSide, depthWrite: false, depthTest: true }, false);
  const q = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), m); q.frustumCulled = false; q.renderOrder = -10; q.name = 'sky'; return q;
}
