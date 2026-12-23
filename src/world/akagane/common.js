import * as THREE from 'three';
import { NOISE } from '../../render/glsl.js';
// Shared lighting + atmosphere for everything that is not road or car.
// every plant is bent, stretched and lopsided in its own way, so no two crowns share an outline
export const GROW = /* glsl */`vec4 gh(vec2 p){vec4 q=fract(p.xyxy*vec4(.1031,.1130,.1797,.0973));q+=dot(q,q.wzxy+33.33);return fract((q.xxyz+q.yzzw)*q.zywx);}
vec3 grow(vec3 q,vec4 A){vec4 s=gh(A.xz);float h=max(q.y,0.),t=h/(h+3.);q.xz*=1.+(s.x-.5)*.36*t;q.y*=1.+(s.y-.5)*.30;q.xz+=(s.zw-.5)*.055*h/(1.+h*.06);q+=vec3(sin(q.y*.40+s.x*40.+q.z*.4),sin(q.x*.7+s.y*40.)*.7,sin(q.y*.36+s.z*40.+q.x*.45))*t*.46*smoothstep(1.2,5.,h)*(1.-.86*smoothstep(9.,16.,h));return q;}`;
export const LIT_VS = /* glsl */`
#include <common>
#include <shadowmap_pars_vertex>
uniform float uTime;out vec3 vW;
void shadowCoords(vec4 worldPosition,vec3 wn){vec3 transformedNormal=normalize(mat3(viewMatrix)*wn);
#include <shadowmap_vertex>
}`;
export const ATMO = /* glsl */`
uniform vec3 uFogColor,uSunDir,uSunCol,uAmb;uniform float uFogDensity,uTime,uCitySize;uniform vec3 uSkyA,uSkyB,uInsc;uniform sampler2D uSunMap;uniform vec3 uEye;
const float SUNW=1200.;
// x: height above which a point sees the sun, y: canopy overhead, z: same as x but hills only, w: gold (1) or red (0) woods
vec4 sunMap(vec2 p){return textureLod(uSunMap,p/SUNW+.5,0.);}
float sunVis(vec3 p,float soft){vec2 q=abs(p.xz)/SUNW;if(max(q.x,q.y)>.495)return 1.;return smoothstep(-soft,soft,p.y-sunMap(p.xz).x);}
// inside the shadow-map box only the far hills are taken from the map, outside it the whole canopy is
float sunFar(vec3 p,vec2 me,float soft){vec2 q=abs(p.xz)/SUNW;if(max(q.x,q.y)>.495)return 1.;vec4 s=sunMap(p.xz);vec2 d=abs(p.xz-me);float k=smoothstep(40.,56.,length(d));return smoothstep(-soft,soft,p.y-mix(s.z,s.x,k));}
vec3 atmo(vec3 c,vec3 w){vec3 r=w-cameraPosition;float d=length(r);vec3 v=r/d;float f=1.-exp(-pow(d*uFogDensity,2.));
 // sea of cloud: density grows quickly below the rim of the valley
 float a=cameraPosition.y,b=w.y,H=16.,y0=-14.;float ea=exp(-max(a-y0,-30.)/H),eb=exp(-max(b-y0,-30.)/H);float dy=b-a;float I=abs(dy)>.5?(ea-eb)*H/dy:ea;f=1.-(1.-f)*exp(-d*.010*max(I,0.));
 float s=max(dot(v,uSunDir),0.);vec3 g=uFogColor+uInsc*(pow(s,6.)*.42+pow(s,40.)*1.0);return mix(c,g,clamp(f,0.,1.));}
`;
export const LIT_FS = /* glsl */`
#include <common>
#include <packing>
#include <lights_pars_begin>
#include <shadowmap_pars_fragment>
#include <shadowmask_pars_fragment>
in vec3 vW;layout(location=0) out vec4 o;uniform sampler2D uLightMap;
` + ATMO + NOISE + /* glsl */`
vec3 lampAt(vec3 p){return textureLod(uLightMap,p.xz/uCitySize+.5,1.).rgb;}
uniform vec4 uCarA[8];float sunAt(vec3 p){return getShadowMask()*sunFar(p,uCarA[0].xy,1.4);}
vec3 skyAt(vec3 n){return mix(uSkyB,uSkyA,n.y*.5+.5);}
float ggx(vec3 N,vec3 V,vec3 L,float r){vec3 H=normalize(V+L);float a=max(r*r,.002);float h=max(dot(N,H),0.);float d=h*h*(a*a-1.)+1.;float k=a*.5+.001;float nl=max(dot(N,L),0.),nv=max(dot(N,V),.05);return min(a*a/(3.1416*d*d),14.)*.25/((nl*(1.-k)+k)*(nv*(1.-k)+k));}
`;
export class Mats {
  constructor(U, env) {
    const col = (c, k = 1) => new THREE.Color(...c).multiplyScalar(k); this.list = [];
    this.shared = { uTime: U.uTime, uLightMap: U.uLightMap, uCitySize: U.uCitySize, uFogColor: U.uFogColor, uFogDensity: U.uFogDensity, uSunDir: U.uSunDir, uSunCol: U.uSunCol, uAmb: U.uAmb, uProbe: U.uProbe, uCarN: U.uCarN, uCarA: U.uCarA, uCarB: U.uCarB, uCarG: U.uCarG,
      uSunMap: { value: null }, uEye: { value: new THREE.Vector3() }, uSkyA: { value: col(env.look.skyA) }, uSkyB: { value: col(env.look.skyB) }, uInsc: { value: col(env.look.insc) } };
  }
  make(vs, fs, uniforms = {}, opt = {}, lit = true) {
    const u = lit ? THREE.UniformsUtils.clone(THREE.UniformsLib.lights) : {}; Object.assign(u, this.shared, uniforms);
    const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, lights: lit, uniforms: u, vertexShader: (lit ? LIT_VS : '') + vs, fragmentShader: (lit ? LIT_FS : 'out vec4 o;' + ATMO + NOISE) + fs, ...opt }); this.list.push(m); return m;
  }
  dispose() { for (const m of this.list) m.dispose(); }
}
