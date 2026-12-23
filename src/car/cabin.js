import { ROOT_URL } from '../base.js';
import * as THREE from 'three';
// Car cabins. Light from outside is stored per vertex for six directions (Cycles, blender/cabin_bake.py), so the live reflection probe
// lights the dash, seats and doors through the real window openings; lamps and reflections are tested against the glass outlines.
const V3 = THREE.Vector3, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), sstep = x => x*x*(3-2*x), damp = (k, dt) => 1-Math.exp(-k*dt), NW = 4, NE = 10, NM = 32;
const shared = {}, cache = new Map();
function sharedTex(renderer) {
  if (shared.p) return shared.p;
  const T = new THREE.TextureLoader();
  return shared.p = Promise.all([T.loadAsync(`${ROOT_URL}assets/cars/cabin/detail.webp`), T.loadAsync(`${ROOT_URL}assets/cars/cabin/labels.png`)]).then(([d, l]) => {
    const w = d.image.width, n = d.image.height/w, c = document.createElement('canvas'); c.width = w; c.height = d.image.height; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(d.image, 0, 0); const px = g.getImageData(0, 0, w, c.height).data, out = new Uint8Array(px.length), row = w*4;
    for (let k = 0; k < n; k++) for (let y = 0; y < w; y++) out.set(px.subarray((k*w+w-1-y)*row, (k*w+w-y)*row), (k*w+y)*row);   // rows bottom up, like the uv
    const a = new THREE.DataArrayTexture(out, w, w, n); a.format = THREE.RGBAFormat; a.wrapS = a.wrapT = THREE.RepeatWrapping; a.minFilter = THREE.LinearMipmapLinearFilter; a.magFilter = THREE.LinearFilter; a.generateMipmaps = true; a.anisotropy = 8; a.needsUpdate = true; d.dispose();
    l.anisotropy = 8; l.generateMipmaps = true; l.minFilter = THREE.LinearMipmapLinearFilter; return { detail: a, labels: l };
  });
}
export function loadCabin(loader, id) {
  if (!cache.has(id)) cache.set(id, Promise.all([loader.loadAsync(`${ROOT_URL}assets/cars/cabin/${id}.glb`), fetch(`${ROOT_URL}assets/cars/cabin/${id}.json`).then(r => r.json()), new THREE.TextureLoader().loadAsync(`${ROOT_URL}assets/cars/cabin/${id}_dials.webp`)]).then(([g, meta, dials]) => {
    dials.colorSpace = THREE.SRGBColorSpace; dials.anisotropy = 16; dials.premultiplyAlpha = false; const geo = {}; g.scene.updateMatrixWorld(true); g.scene.traverse(o => { if (o.isMesh) geo[o.name] = { g: o.geometry, p: o.position.clone(), s: o.scale.x }; }); return { geo, meta, dials };
  }).catch(e => { cache.delete(id); throw e; }));
  return cache.get(id);
}
// the driver bends in the vertex shader, so his parts need plain metres
const plain = q => { const P = q.g.attributes.position, n = P.count, a = new Float32Array(n*3); for (let i = 0; i < n; i++) { a[i*3] = P.getX(i)*q.s+q.p.x; a[i*3+1] = P.getY(i)*q.s+q.p.y; a[i*3+2] = P.getZ(i)*q.s+q.p.z; } q.g.setAttribute('position', new THREE.BufferAttribute(a, 3)); q.g.boundingBox = q.g.boundingSphere = null; return q.g; };
export function loadDriver(loader) { return shared.d ??= Promise.all([loader.loadAsync(`${ROOT_URL}assets/cars/cabin/driver.glb`), fetch(`${ROOT_URL}assets/cars/cabin/driver.json`).then(r => r.json())]).then(([g, meta]) => { const geo = {}; g.scene.updateMatrixWorld(true); g.scene.traverse(o => { if (o.isMesh) geo[o.name] = plain({ g: o.geometry, p: o.position, s: o.scale.x }); }); return { geo, meta }; }); }
const COMMON = /* glsl */`
uniform mat4 uW2B;
#define uEye ((uW2B*vec4(cameraPosition,1.)).xyz)
uniform samplerCube uProbe;uniform mat4 uB2W;uniform vec4 uWP[${NW}];uniform vec4 uWE[${NW*NE}];uniform vec3 uWX[${NW}],uWY[${NW}];
float rl(float r){return log2(1.+330.*r*r);}
vec3 probe(vec3 w,float l){return textureLod(uProbe,vec3(-w.x,w.y,w.z),l).rgb;}
// how much of a ray (car space) leaves through glass; k softens the edge for rough surfaces
float win(vec3 p,vec3 d,float k){float o=0.;for(int i=0;i<${NW};i++){float dn=dot(d,uWP[i].xyz);if(dn<.02)continue;float t=(uWP[i].w-dot(p,uWP[i].xyz))/dn;if(t<0.)continue;vec3 h=p+d*t;vec2 q=vec2(dot(h,uWX[i]),dot(h,uWY[i]));float s=9.;for(int j=0;j<${NE};j++){vec4 e=uWE[i*${NE}+j];s=min(s,e.z-dot(q,e.xy));}float w=.006+k*t;o=max(o,smoothstep(-w,w,s));}return o;}
`;
const VS = /* glsl */`
in vec4 _tint,_bakea,_bakeb,_bakec;
uniform mat4 uNode,uNode2,uB2W;uniform vec2 uBend;uniform float uDyn;uniform sampler2D uLobes;uniform vec3 uLobeDir[6];
out vec3 vP,vN,vCol,vIrr,vDir;out vec2 vUv;out vec4 vG;flat out int vM;flat out vec3 vRoom;
void main(){vRoom=texelFetch(uLobes,ivec2(6,0),0).rgb*.034;vec4 p=uNode*vec4(position,1.);vP=p.xyz;vec3 nn=mat3(uNode)*normal;if(uBend.y>0.){float w=smoothstep(uBend.x-uBend.y,uBend.x+uBend.y,position.x);vP=mix(vP,(uNode2*vec4(position,1.)).xyz,w);nn=mix(nn,mat3(uNode2)*normal,w);}vN=normalize(nn);vUv=uv*4.;vCol=_tint.rgb/255.;vCol*=vCol;vM=int(_tint.a+.5);
 vec3 a=_bakea.rgb*_bakea.rgb,b=_bakeb.rgb*_bakeb.rgb;float w[6]=float[6](a.x,a.y,a.z,b.x,b.y,b.z);vIrr=vec3(0.);vDir=vN*1e-3;vec4 g=vec4(_bakea.a*_bakea.a*.5,_bakec.x*_bakec.x*.5,_bakeb.a,0.);
 if(uDyn>0.){float h=mix(.10,1.,smoothstep(.42,1.02,vP.y));for(int i=0;i<6;i++){float k=.5+.5*dot(vN,uLobeDir[i]);w[i]=.30*k*k*k*h;}g=vec4(.010*max(vN.x*.8+vN.y*.3+.2,0.)*smoothstep(1.2,.7,vP.y)*smoothstep(-.7,.2,vP.x),.05*max(vN.y,0.),mix(.45,1.,h),0.);}
 for(int i=0;i<6;i++){vec3 l=texelFetch(uLobes,ivec2(i,0),0).rgb*w[i];vIrr+=l;vDir+=uLobeDir[i]*dot(l,vec3(.33));}
 vG=g;gl_Position=projectionMatrix*viewMatrix*(uB2W*vec4(vP,1.));}`;
const FS = /* glsl */`
precision highp float;precision highp sampler2DArray;
in vec3 vP,vN,vCol,vIrr,vDir;in vec2 vUv;in vec4 vG;flat in int vM;flat in vec3 vRoom;
layout(location=0) out highp vec4 outC;
uniform sampler2DArray uDet;uniform sampler2D uLabels,uDials,uScreen;uniform vec4 uMA[${NM}],uMB[${NM}];uniform vec3 uLit;uniform vec3 uFoot;uniform vec4 uFP;uniform float uDash,uDome,uFull,uWarn[12],uScr,uDust,uTime;uniform vec4 uLP[3];uniform vec3 uLC[3];uniform vec3 uSun,uSunC;uniform vec3 uInt;
#define SOFT 0
#define PRINT 16
#define DIAL 17
#define NEEDLE 18
#define SCREEN 19
#define WARN 20
#define VOID 21
#define MIRROR 27
` + COMMON + /* glsl */`
float ggx(vec3 n,vec3 v,vec3 l,float r){vec3 h=normalize(v+l);float a=r*r,a2=a*a,nh=max(dot(n,h),0.),nl=max(dot(n,l),0.),nv=max(dot(n,v),.05);float d=nh*nh*(a2-1.)+1.;float k=(r+1.)*(r+1.)/8.;return a2/(3.1416*d*d)*.25/((nv*(1.-k)+k)*(nl*(1.-k)+k));}
void main(){
 vec4 A=uMA[vM],B=uMB[vM];vec3 V=normalize(uEye-vP),N0=normalize(vN);if(dot(N0,V)<0.&&vM!=MIRROR)N0=normalize(N0-V*dot(N0,V)*1.02);vec3 N=N0;float dist=length(uEye-vP);
 vec3 alb=vCol,em=vec3(0.);float rough=A.w,cav=1.,al=1.;float ao=vG.z;
 vec3 px=dFdx(vP),py=dFdy(vP);vec2 ux=dFdx(vUv),uy=dFdy(vUv);
 if(vM==VOID){outC=vec4(vCol*vIrr*.5,1.);return;}
 if(vM<PRINT||vM>VOID){
  vec2 q=vUv/A.y;vec3 d=textureGrad(uDet,vec3(q,A.x),ux/A.y,uy/A.y).rgb;cav=1.+(d.b*1.3-1.)*B.z;alb*=max(cav,0.);
  float det=ux.x*uy.y-ux.y*uy.x;if(A.z>0.&&abs(det)>1e-16){vec3 T=(px*uy.y-py*ux.y)/det,Bt=(py*ux.x-px*uy.x)/det;T=normalize(T-N0*dot(T,N0)+1e-6);Bt=normalize(Bt-N0*dot(Bt,N0)+1e-6);vec2 g=(d.rg*2.-1.)*A.z*1.15;N=normalize(N0+T*g.x+Bt*g.y);float l=length(d.rg*2.-1.);rough=clamp(rough+l*A.z*.10,0.,1.);}
  // use: broad gloss variation, finger marks on hard and shiny parts, dust lying on top and in the creases
  vec3 sm=texture(uDet,vec3(vP.xz*2.7+vP.y*1.9,11.)).rgb;vec3 sf=texture(uDet,vec3(vP.zy*5.1+vP.x*3.3,11.)).rgb;float w=sm.b*1.3,f=sf.b*1.3;
  rough=clamp(rough+(w-.33)*(rough<.2?.16:-.22),.02,1.);if(rough<.35&&B.x<.5)alb+=vec3(.010)*smoothstep(.35,.9,f);
  float dust=(smoothstep(.55,1.,N0.y)*.35+smoothstep(.75,.25,ao)*.55)*smoothstep(.12,.55,w)*uDust*(1.-B.x*.6);alb=mix(alb,vec3(.105,.095,.082),dust*.16);rough=mix(rough,1.,dust*.4);
 }else if(vM==DIAL){vec4 t=texture(uDials,vUv);float e=length(t.rgb);alb=t.rgb*mix(1.,.8,t.a);em=t.rgb*mix(uLit,vec3(1.),smoothstep(.3,.9,(t.r-t.g)/(t.r+.01)))*t.a*uDash;float r=length(fract(vUv*vec2(2.,2.))-.5);alb+=vec3(.004);}
 else if(vM==WARN){if(!gl_FrontFacing)discard;vec4 t=texture(uDials,vUv);int c=int(clamp(vUv.x*12.,0.,11.));float o=vUv.y<.5?1.:uWarn[c];alb=t.rgb*.06+.004;em=vUv.y<.5?vCol*.16*uDash:t.rgb*t.a*(o*2.6+.004);}
 else if(vM==PRINT){float t=texture(uLabels,vUv).a;al=t;alb=vec3(.55);em=mix(uLit,vec3(1.),.35)*uDash*.42;}
 else if(vM==NEEDLE){alb=vCol*.7;em=vCol*uDash*1.15;}
 else if(vM==SCREEN){vec3 t=texture(uScreen,vUv).rgb;alb=vec3(.004);em=t*uScr;rough=.12;}
 vec3 F0=mix(vec3(B.w),vCol*max(cav,.4),B.x);float nv=max(dot(N,V),0.);
 // diffuse: baked transfer x live lobes, detail normals lean on the dominant direction
 vec3 dd=normalize(vDir);float sh=clamp(1.+(dot(N,dd)-dot(N0,dd))*1.6,.15,2.2);vec3 irr=vIrr*sh;vec3 gl=uLit*vG.x*uDash*9.+vec3(1.,.82,.6)*vG.y*uDome;vec3 E=irr+gl+uInt*(.4+.6*ao)*.25;
 // lamps under the dash and light bounced off floor and sills, so that the wells keep their shape at night
 vec3 fl=vec3(0.);for(int i=0;i<2;i++){vec3 q=vec3(uFP.x,uFP.y,i==0?uFP.z:-uFP.z)-vP;float d2=dot(q,q);q*=inversesqrt(d2+1e-5);fl+=uFoot*(.35+.65*max(dot(N,q),0.))*max(dot(N0,q)*.8+.2,0.)*smoothstep(-.25,.35,q.y)/(1.+d2*uFP.w);}
 E+=fl*mix(.35,1.,ao)+vRoom*mix(.25,1.,ao)*(.65+.35*N.y)*smoothstep(1.02,.55,vP.y);
 vec3 dif=alb*(1.-B.x)*E,spe=vec3(0.);
 {vec3 a=dFdx(N0),b=dFdy(N0);float k=min(2.*(dot(a,a)+dot(b,b)),.20);rough=sqrt(clamp(rough*rough+k,0.,1.));}
 // real lamps passing by and the sun, let in by the windows only
 for(int i=0;i<4;i++){vec3 L,C;if(i<3){L=uLP[i].xyz-vP;float d2=dot(L,L);if(uLP[i].w<=0.)continue;L*=inversesqrt(d2);C=uLC[i]/d2;}else{if(uSunC.r+uSunC.g<=.001)continue;L=uSun;C=uSunC;}
  float nl=dot(N,L);if(nl<=0.||dot(N0,L)<=0.)continue;float w=win(vP+N0*.004,L,i<3?.030:.006)*ao;if(w<=0.)continue;dif+=alb*(1.-B.x)*C*nl*w*.318*.8;spe+=(F0+(1.-F0)*pow(1.-max(dot(V,normalize(V+L)),0.),5.))*C*nl*w*min(ggx(N,V,L,max(rough,.10)),12.)*.8;}
 // reflections: outside through the glass, otherwise the dim room itself
 vec3 R=reflect(-V,N);vec3 F=F0+(max(vec3(1.-rough),F0)-F0)*pow(1.-nv,5.);float so=clamp(ao*1.3-.1,0.,1.);float wn=win(vP,R,.02+rough*rough*.55);vec3 room=(vIrr*.17+gl*.35+uInt*.12+fl*.5+vRoom*.2);
 vec3 rf=mix(room,probe(mat3(uB2W)*R,rl(rough))*.78,wn);spe+=rf*F*so*(1.-.45*rough);
 if(B.y>0.)dif+=mix(alb,vec3(.5),.12)*E*B.y*pow(1.-nv,4.)*.9;
 outC=vec4(dif+spe+em,al);}`;
const GLASS_FS = /* glsl */`
precision highp float;precision highp sampler2DArray;in vec3 vP,vN,vCol,vIrr,vDir;in vec2 vUv;in vec4 vG;flat in int vM;layout(location=0) out highp vec4 outC;uniform sampler2DArray uDet;uniform vec3 uLit;uniform float uDash;
` + COMMON + `void main(){vec3 V=normalize(uEye-vP),N=normalize(vN);if(dot(N,V)<0.)N=-N;vec3 R=reflect(-V,N);float f=.04+.96*pow(1.-clamp(dot(N,V),0.,1.),5.);vec3 s=texture(uDet,vec3(vUv*4.2,11.)).rgb;float m=smoothstep(.30,.95,s.b*1.3);vec3 c=probe(mat3(uB2W)*R,rl(.03+m*.35))*win(vP,R,.01+m*.1)*f*.8+vIrr*(.012*m+.002)+uLit*uDash*m*.006;outC=vec4(c,clamp(f*.35+m*.05,0.,1.));}`;
const MIRROR_FS = /* glsl */`
precision highp float;in vec3 vP,vN,vCol,vIrr,vDir;in vec2 vUv;in vec4 vG;flat in int vM;layout(location=0) out highp vec4 outC;uniform vec3 uInt,uLit;uniform float uDash,uCity,uGy;uniform sampler2D uLobes,uLightMap;
` + COMMON + `void main(){vec3 V=normalize(uEye-vP),N=normalize(vN);if(dot(N,V)<0.)N=-N;vec3 R=reflect(-V,N);vec2 e=vUv;float w=win(vP,R,.004);
 vec3 h=vP+R*((-.62-vP.x)/min(R.x,-.01));float seat=0.;for(int s=0;s<2;s++){vec2 q=(vec2(h.z,h.y)-vec2(s==0?-.365:.365,.90))/vec2(.17+.09*smoothstep(1.1,.8,h.y),.27);seat=max(seat,smoothstep(1.04,.96,length(pow(abs(q),vec2(2.6)))));}
 vec3 rear=texelFetch(uLobes,ivec2(5,0),0).rgb;vec3 room=vec3(.02)*(.35+.65*smoothstep(.6,1.2,h.y))*(rear*.35+texelFetch(uLobes,ivec2(6,0),0).rgb*.3)+vec3(.0006);room=mix(room,room*.45,seat);
 vec3 D=mat3(uB2W)*R,P=(uB2W*vec4(vP,1.)).xyz,sx=normalize(cross(D,vec3(0,1,0)))*.0042,sy=normalize(cross(D,sx))*.0042,o=(probe(D,0.)*2.+probe(D+sx+sy*.4,0.)+probe(D-sx-sy*.4,0.)+probe(D+sy-sx*.4,0.)+probe(D-sy+sx*.4,0.))/6.;
 // road behind the car: lit by the city's light map, with the lights above it mirrored in the wet asphalt
 if(D.y<-.004){float t=P.y>uGy?(P.y-uGy)/-D.y:0.;vec2 g=P.xz+D.xz*t;vec3 L=textureLod(uLightMap,g/uCity+.5,0.).rgb;float n=fract(sin(dot(floor(g*3.),vec2(12.9898,78.233)))*43758.5453);vec3 rd=L*(.05+.03*n)+probe(normalize(vec3(D.x,abs(D.y)*2.2+.01+n*.02,D.z)),1.5)*.45;o=mix(rd,o,smoothstep(25.,110.,t));}
 o*=.8;o=mix(room,o,w*(1.-seat));outC=vec4(o*.86+vec3(.0008),1.);}`;
const SHIELD_FS = /* glsl */`
precision highp float;in vec3 vP;layout(location=0) out highp vec4 outC;uniform mat4 uW2B;
#define uEye ((uW2B*vec4(cameraPosition,1.)).xyz)
uniform vec3 uLit;uniform float uDash,uDashY,uSide;uniform vec2 uDashX;uniform vec3 uGN;uniform sampler2D uLobes;
void main(){vec3 V=normalize(uEye-vP),N=uGN;if(dot(N,V)<0.)N=-N;vec3 R=reflect(-V,N);float f=.04+.96*pow(1.-clamp(dot(N,V),0.,1.),5.);if(R.y>-.02)discard;vec3 h=vP+R*((uDashY-vP.y)/R.y);
 float m=smoothstep(uDashX.x-.05,uDashX.x+.05,h.x)*smoothstep(uDashX.y+.02,uDashX.y-.06,h.x)*smoothstep(.80,.66,abs(h.z));vec3 L=texelFetch(uLobes,ivec2(0,0),0).rgb*.5+texelFetch(uLobes,ivec2(1,0),0).rgb*.12+texelFetch(uLobes,ivec2(2,0),0).rgb*.12;
 vec3 a=vec3(.030);float vent=smoothstep(.012,.006,abs(h.x-(uDashX.y-.075-h.z*h.z*.18)))*step(abs(h.z),.56);a*=1.-.85*vent;float hood=smoothstep(.02,.0,abs(length(vec2((h.x-uDashX.x+.02)*1.4,h.z-uSide))-.20));a*=1.+.5*hood;
 vec3 g=uLit*uDash*.010*exp(-min(dot(h.xz-vec2(uDashX.x-.05,uSide),h.xz-vec2(uDashX.x-.05,uSide))*30.,60.));outC=vec4((a*L*m+g)*f*1.6,f*.25*m);}`;
const LOBE_FS = /* glsl */`
precision highp float;layout(location=0) out vec4 o;uniform samplerCube uProbe;uniform sampler2D uPrev,uLightMap;uniform mat4 uB2W;uniform vec3 uLobeDir[6];uniform float uK,uCity,uGain;uniform vec3 uPos;
vec3 P(vec3 w,float l){return textureLod(uProbe,vec3(-w.x,w.y,w.z),l).rgb;}
void main(){int i=int(gl_FragCoord.x);vec3 s=vec3(0.);mat3 M=mat3(uB2W);
 if(i<6){vec3 d=M*uLobeDir[i];vec3 u=normalize(cross(d,abs(d.y)<.9?vec3(0.,1.,0.):vec3(1.,0.,0.))),v=cross(d,u);float W=0.;for(int k=0;k<12;k++){float r=sqrt((float(k)+.5)/12.)*.80,a=float(k)*2.39996;vec3 q=normalize(d+(u*cos(a)+v*sin(a))*r);float w=1.-r*.6;s+=min(P(q,4.),vec3(24.))*w;W+=w;}s/=W;}
 else if(i==6){for(int k=0;k<6;k++)s+=P(M*uLobeDir[k],5.);s/=6.;}
 else s=textureLod(uLightMap,uPos.xz/uCity+.5,2.).rgb;
 if(any(isnan(s))||any(isinf(s)))s=vec3(0.);s*=uGain;vec3 pv=texelFetch(uPrev,ivec2(i,0),0).rgb;if(any(isnan(pv))||any(isinf(pv)))pv=s;o=vec4(mix(pv,s,uK),1.);}`;
const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); const cam0 = new THREE.Camera();
const GEARX = [0, -1, -1, 0, 0, 1, 1, 2];

/** cars whose cabin is built (public/assets/cars/cabin/<id>.glb) */
export const CABINS = new Set(['seiryu', 'toro', 'corsa', 'kage', 'toge', 'bavar', 'hayate', 'stutt', 'rota', 'isar', 'hakone', 'brawler', 'stallion', 'hane', 'bosozoku', 'raijin', 'keitora', 'boxa', 'tourer', 'shiden']);
export class Cabin {
  /** shared by every cabin, set once by main.js: { lights: () => data.lights, sun: DirectionalLight, camera, full: true lets rivals use the full cabin too (replay, trailer) } */
  static env = {};
  /** car: Car. opts: { loader, renderer, U, driver: true } ; hidden until loaded, `await cabin.ready` if needed; detail follows the camera distance unless setDetail(0|1|2) is called */
  constructor(car, opts) {
    this.car = car; this.o = opts; this.group = new THREE.Group(); this.group.name = 'cabin'; car.body.add(this.group); this.level = -1; this.dead = false; this.t = 0; this.v = {}; this.mats = []; this.eye = new V3(-.36, 1.08, .365); this.inv = new THREE.Matrix4(); this.near = []; this.nt = 0; this.follow = true; this.warn = new Float32Array(12);
    this.ready = Promise.all([loadCabin(opts.loader, car.id), sharedTex(opts.renderer), opts.driver === false ? null : loadDriver(opts.loader).catch(() => null)]).then(([a, s, d]) => { if (!this.dead) { this.build(a, s); if (d) this.seat(d); } return this; }).catch(e => { console.warn('cabin', car.id, e.message ?? e); return this; });
  }
  build({ geo, meta, dials }, sh) {
    const U = this.o.U, u = v => ({ value: v }); this.meta = meta; this.eye.fromArray(meta.eye); const M4 = () => new THREE.Matrix4();
    const mk = () => new THREE.WebGLRenderTarget(8, 1, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }); this.ra = mk(); this.rb = mk();
    // window polygons as half planes in their own plane
    const WP = [], WX = [], WY = [], WE = Array.from({ length: NW*NE }, () => new THREE.Vector4(0, 0, 9, 0)), ce = new V3(0, 1.0, 0), dirs = meta.lobes.map(l => new V3(...l));
    for (let i = 0; i < NW; i++) { const w = meta.windows[i]; if (!w) { WP.push(new THREE.Vector4(0, 0, 0, -1)); WX.push(new V3()); WY.push(new V3()); continue; }
      const P = w.p.map(p => new V3(...p)), c = P.reduce((a, b) => a.add(b), new V3()).divideScalar(P.length), n = new V3(); P.forEach((p, k) => { const q = P[(k+1) % P.length]; n.add(p.clone().sub(c).cross(q.clone().sub(c))); }); n.normalize(); if (n.dot(c.clone().sub(ce)) < 0) n.negate(); const x = P[1].clone().sub(P[0]); x.addScaledVector(n, -x.dot(n)).normalize(); const y = n.clone().cross(x); WP.push(new THREE.Vector4(n.x, n.y, n.z, n.dot(c))); WX.push(x); WY.push(y); w.n = n; w.c = c; const c2 = [c.dot(x), c.dot(y)];
      P.forEach((p, k) => { const q = P[(k+1) % P.length], a = [p.dot(x), p.dot(y)], b = [q.dot(x), q.dot(y)]; let ex = b[1]-a[1], ey = a[0]-b[0]; const l = Math.hypot(ex, ey) || 1; ex /= l; ey /= l; let d = ex*a[0]+ey*a[1]; if (ex*c2[0]+ey*c2[1] > d) { ex = -ex; ey = -ey; d = -d; } if (k < NE) WE[i*NE+k].set(ex, ey, d, 0); }); }
    const MA = [], MB = []; for (let i = 0; i < NM; i++) { const p = meta.phys[meta.mats[i]] ?? ['plastic', .05, 0, 1, 0, 0, 0, 0]; MA.push(new THREE.Vector4(meta.layers.indexOf(p[0]), p[1], p[2], p[3])); MB.push(new THREE.Vector4(p[4], p[5], p[6], p[7])); }
    this.cv = document.createElement('canvas'); this.cv.width = this.cv.height = 1024; this.cx = this.cv.getContext('2d'); this.scr = new THREE.CanvasTexture(this.cv); this.scr.colorSpace = THREE.SRGBColorSpace; this.scr.anisotropy = 8; this.hist = new Float32Array(120);
    const lit = meta.meta?.lit ?? [1, .55, .26]; this.dashK = meta.meta?.glow ?? 1;
    this.u = { uProbe: U.uProbe, uLightMap: U.uLightMap, uCity: U.uCitySize, uGy: u(0), uB2W: u(M4()), uWP: u(WP), uWX: u(WX), uWY: u(WY), uWE: u(WE), uLobes: u(this.ra.texture), uLobeDir: u(dirs), uDet: u(sh.detail), uLabels: u(sh.labels), uDials: u(dials), uScreen: u(this.scr), uMA: u(MA), uMB: u(MB), uW2B: u(M4()), uLit: u(new V3(...lit)), uDash: u(1), uDome: u(0), uFull: u(1), uWarn: u(this.warn), uScr: u(1), uDust: u(1), uTime: U.uTime, uLP: u([0, 1, 2].map(() => new THREE.Vector4())), uLC: u([0, 1, 2].map(() => new V3())), uSun: u(new V3(0, 1, 0)), uSunC: u(new V3()), uInt: u(new V3(.002, .0022, .0028)), uFoot: u(new V3(...(meta.meta?.foot ?? [.085, .052, .028]))), uFP: u(new THREE.Vector4(...(meta.meta?.footAt ?? [.60, .56, .37, 14]))) };
    const S = this.mk = (fs, node, o = {}) => { const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: fs, uniforms: { ...this.u, uNode: u(node), uNode2: u(M4()), uBend: u(new THREE.Vector2()), uDyn: u(0), ...o.u }, ...o.m }); m.onBeforeCompile = () => {}; this.mats.push(m); return m; };
    this.full = new THREE.Group(); this.lite = new THREE.Group(); this.group.add(this.full, this.lite); this.nodes = {};
    for (const [n, q] of Object.entries(geo)) { const pv = meta.pivots[n], node = M4(), g = new THREE.Group(), kind = n === 'glass' ? GLASS_FS : n === 'mirror' ? MIRROR_FS : FS;
      const mat = S(kind, node, { m: n === 'glass' ? { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, side: THREE.DoubleSide } : { side: THREE.DoubleSide, alphaToCoverage: n !== 'mirror' } }), m = new THREE.Mesh(q.g, mat); m.layers.set(2); m.frustumCulled = false; if (n === 'glass') m.renderOrder = 6;
      const o = pv ? new V3(...pv.o) : new V3(); m.position.copy(q.p).sub(o); m.scale.setScalar(q.s); g.position.copy(o); g.add(m); (n === 'light' ? this.lite : this.full).add(g); this.nodes[n] = { g, m, node, pv, ax: pv ? new V3(...pv.axis) : null, up: pv ? new V3(...pv.up) : null, dirty: true }; }
    // dash seen in the windscreen
    const ws = meta.windows.find(w => w.k === 'ws'); if (ws) { const P = ws.p.map(p => new V3(...p)), g = new THREE.BufferGeometry(), pos = [], ix = []; P.forEach(p => pos.push(...p.lerp(ws.c, .015).addScaledVector(ws.n, -.012).toArray())); for (let i = 1; i < P.length-1; i++) ix.push(0, i, i+1); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(ix); const d = meta.meta?.dash ?? [.40, .90, .915];
      const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, vertexShader: 'out vec3 vP;void main(){vP=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: SHIELD_FS, uniforms: { ...this.u, uDashX: u(new THREE.Vector2(d[0], d[1])), uDashY: u(d[2]), uSide: u(meta.eye[2]), uGN: u(ws.n) } }); const s = new THREE.Mesh(g, m); s.layers.set(2); s.renderOrder = 5; this.full.add(s); this.mats.push(m); this.shield = s; }
    this.lm = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: 'void main(){gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: LOBE_FS, depthTest: false, depthWrite: false, uniforms: { uProbe: U.uProbe, uLightMap: U.uLightMap, uPrev: u(null), uB2W: this.u.uB2W, uLobeDir: this.u.uLobeDir, uGain: u(this.o.gain ?? 5.6), uK: u(1), uCity: U.uCitySize, uPos: u(new V3()) } }); const q = new THREE.Mesh(tri, this.lm); q.frustumCulled = false; this.ls = new THREE.Scene(); this.ls.add(q); this.mats.push(this.lm); this.first = 3;
    for (const [n, q] of Object.entries(this.nodes)) this.turn(n, q.pv?.a0 ?? 0); this.setLevel(this.want ?? 1); this.built = true;
  }
  // ---- driver: torso and head follow the g forces, two-bone arms reach the live wheel, shifter and handbrake, feet stand on the live pedals
  seat({ geo, meta }) {
    const D = this.D = { m: meta, g: new THREE.Group(), n: {} }; this.group.add(D.g); const M4 = () => new THREE.Matrix4(); for (const [n, g] of Object.entries(geo)) { const node = M4(), bend = /^(arm|leg)/.test(n), mat = this.mk(FS, node, { m: { side: THREE.DoubleSide }, u: { uDyn: { value: 1 }, uBend: { value: new THREE.Vector2(n[0] === 'a' ? meta.up : meta.thigh, bend ? .085 : 0) } } }), m = new THREE.Mesh(g, mat); m.layers.set(2); m.frustumCulled = false; D.g.add(m); D.n[n] = { m, a: node, b: mat.uniforms.uNode2.value }; }
    const e = this.eye, L = this.meta.meta?.lean ?? .20, c = Math.cos(L), s = Math.sin(L); D.lean = L; D.hip = new V3(e.x+.088+s*meta.eye, e.y-c*meta.eye-.004, e.z); D.side = e.z >= 0 ? 'L' : 'R'; D.k = 0; D.k2 = 0;
    const pad = n => { const q = this.nodes[n]; if (!q) return null; const c = q.m.position.clone().add(q.g.position), h = q.m.scale.x; return new V3(c.x-.030, c.y-h*.66, c.z); }; D.pad = { clutch: pad('clutch'), brake: pad('brake'), throttle: pad('throttle') }; const f = D.pad.clutch ?? new V3(.6, .34, e.z-.1); D.rest = new V3(f.x+.03, f.y+.01, f.z-.105); D.fx = .5; for (const k in D.n) if (!k.endsWith('_lo') && D.n[k+'_lo']) { D.n[k].lo = D.n[k+'_lo'].m.geometry; D.n[k].hi = D.n[k].m.geometry; D.g.remove(D.n[k+'_lo'].m); delete D.n[k+'_lo']; } this.showDriver(this.driverMode ?? 'full');
  }
  /** 'full' | 'arms' (no head or torso, for the driver's own eye) | 'none' ; true and false mean full and none. view() switches to 'arms' */
  showDriver(m) { m = m === true ? 'full' : m === false ? 'none' : m; this.driverMode = m; const D = this.D; if (!D) return; D.g.visible = m !== 'none'; D.n.head.m.visible = D.n.torso.m.visible = m === 'full'; }
  drive(v, dt) {
    const D = this.D; if (!D || !D.g.visible) return; const T = D.t ??= { a: new V3(), b: new V3(), c: new V3(), d: new V3(), e: new V3(), x: new V3(), y: new V3(), z: new V3(), p: new V3(), q: new V3(), m: new THREE.Matrix4(), m2: new THREE.Matrix4(), qa: new THREE.Quaternion(), qb: new THREE.Quaternion(), pa: new V3(), pb: new V3(), s1: new V3(1, 1, 1), eu: new THREE.Euler() }, s = this.v, M = D.m, ease = (k, x, r) => s[k] = s[k] === undefined ? x : s[k]+(x-s[k])*damp(r, dt);
    const lat = ease('lat', clamp(v.latG ?? 0, -1.4, 1.4), 5), lon = ease('lon', clamp(v.longG ?? 0, -1.2, 1), 5), yaw = ease('look', clamp(-(v.steerAngle ?? 0)*.75, -.75, .75), 5), hbk = s.hb ?? 0;
    // torso, then the head on its neck, eyes level and into the corner
    T.eu.set(lat*.045, 0, D.lean-lon*.03, 'YXZ'); T.qa.setFromEuler(T.eu); D.n.torso.a.compose(D.hip, T.qa, T.s1); const nk = T.a.set(-.072, M.neck, 0).applyMatrix4(D.n.torso.a); T.eu.set(lat*.12+Math.sin(this.t*21)*.004*Math.min(1, Math.abs(v.speed ?? 0)/30), yaw, -.02-lon*.05, 'YXZ'); T.qb.setFromEuler(T.eu); T.p.set(.072, M.eye-M.neck, 0).applyQuaternion(T.qb).add(nk); D.n.head.a.compose(T.p, T.qb, T.s1);
    const seg = (n, S, E, a, b, pole) => { // two bones from S to E
      const d = T.d.copy(E).sub(S); let l = d.length(); d.divideScalar(l); l = Math.min(l, a+b-.004); const ca = clamp((a*a+l*l-b*b)/(2*a*l), -1, 1), sa = Math.sqrt(1-ca*ca), up = T.y.copy(pole).addScaledVector(d, -pole.dot(d)).normalize(), K = T.e.copy(S).addScaledVector(d, a*ca).addScaledVector(up, a*sa), q = D.n[n]; const bas = (m, P, Q, o) => { T.x.copy(Q).sub(P).normalize(); T.q.copy(up).addScaledVector(T.x, -up.dot(T.x)).normalize(); T.z.crossVectors(T.x, T.q); m.makeBasis(T.x, T.q, T.z).setPosition(T.pb.copy(P).addScaledVector(T.x, -o)); }; bas(q.a, S, K, 0); T.c.copy(S).addScaledVector(d, l); bas(q.b, K, T.c, a); };
    const W = this.nodes.wheel?.pv, inner = D.side; if (W) { const o = this.wo ??= new V3(...W.o), n = this.wn ??= new V3(...W.axis), up = this.wu ??= new V3(...W.up), rt = this.wr ??= new V3().crossVectors(up, n).normalize(); if (rt.z < 0) rt.negate();
      const shift = (this.sh ?? 1) < 1 && !(v.auto) && this.nodes.shift ? 1 : 0; D.hold = shift ? .22 : Math.max(0, (D.hold ?? 0)-dt); D.k += ((D.hold > 0 && hbk < .5 ? 1 : 0)-D.k)*damp(15, dt); D.k2 += ((hbk > .3 ? 1 : 0)-D.k2)*damp(17, dt);
      for (const h of ['L', 'R']) { const sg = h === 'L' ? -1 : 1, mx = this.driverMode === 'arms' ? .5 : 1.9, w = clamp(this.wheel ?? 0, -mx, mx), ph = (h === 'L' ? Math.PI : 0)+sg*.14+w; // seen by the driver, counter clockwise
        const r = T.a.copy(rt).multiplyScalar(Math.cos(ph)).addScaledVector(up, Math.sin(ph)); T.x.crossVectors(r, n).normalize(); T.z.copy(r).negate(); T.m.makeBasis(T.x, n, T.z); T.pa.copy(o).addScaledVector(r, W.R ?? .175); T.qa.setFromRotationMatrix(T.m);
        if (h === inner && D.k+D.k2 > .01) { const k2 = D.k2 > D.k, S = this.nodes[k2 ? 'hand' : 'shift'], side = D.side === 'L' ? -1 : 1; if (S) { if (k2) { T.pb.copy(S.q0 ??= new V3(S.m.scale.x*.62, S.m.scale.x*.30, 0).add(S.m.position)).applyQuaternion(S.g.quaternion).add(S.g.position); T.x.set(side, .3*side, 0).normalize(); T.y.set(-.3, 1, 0).normalize(); } else { T.pb.copy(S.q0 ??= S.up.clone().multiplyScalar(S.m.scale.x*.86).add(S.m.position)).applyQuaternion(S.g.quaternion).add(S.g.position); T.x.set(0, 0, -1); T.y.set(-.35, .93, 0).normalize(); } T.y.addScaledVector(T.x, -T.y.dot(T.x)).normalize(); T.z.crossVectors(T.x, T.y); T.m.makeBasis(T.x, T.y, T.z); T.qb.setFromRotationMatrix(T.m); const k = sstep(clamp(Math.max(D.k, D.k2))); T.pa.lerp(T.pb, k); T.pa.y += Math.sin(k*Math.PI)*.03; T.qa.slerp(T.qb, k); } }
        const G = D.n['glove'+h]; G.a.compose(T.pa, T.qa, T.s1); const wr = T.pa.set(0, .080, -.086).applyMatrix4(G.a), sh = T.p.set(M.shoulder[0], M.shoulder[2], sg*M.shoulder[1]).applyMatrix4(D.n.torso.a); T.b.set(-.25, -1, sg*.62); seg('arm'+h, T.a.copy(sh), wr, M.up, M.fore, T.b); } }
    // feet: right one between brake and throttle, left one on the clutch or its rest
    const P = D.pad; if (P.brake) { const b = s.br ?? 0, th = s.th ?? 0; D.fx += ((b > .06 ? 0 : 1)-D.fx)*damp(14, dt); for (const h of ['L', 'R']) { const sg = h === 'L' ? -1 : 1, t = T.pa; if (h === 'R') t.lerpVectors(P.brake, P.throttle, sstep(D.fx)).add(T.pb.set(.05*(b*(1-D.fx)+th*D.fx), -.012, 0)); else t.lerpVectors(D.rest, P.clutch, sstep(clamp((s.cl ?? 0)*1.6))).x += .06*(s.cl ?? 0); T.x.set(.66, .75, sg*.10).normalize(); T.y.set(-.75, .66, 0).addScaledVector(T.x, 0); T.y.addScaledVector(T.x, -T.y.dot(T.x)).normalize(); T.z.crossVectors(T.x, T.y); const an = T.b.copy(t).addScaledVector(T.x, -.115).addScaledVector(T.y, .092); D.n['boot'+h].a.makeBasis(T.x, T.y, T.z).setPosition(an); const hp = T.p.set(M.hip[0], M.hip[2], sg*M.hip[1]).applyMatrix4(D.n.torso.a); T.a.copy(hp); an.addScaledVector(T.y, .05); T.c.set(.25, 1, sg*.60); seg('leg'+h, T.a, T.pa.copy(an), M.thigh, M.shin, T.q.copy(T.c).clone()); } }
  }
  turn(n, a, a2 = 0, ax2 = null, off = null) { const q = this.nodes[n]; if (!q) return; const g = q.g; if (q.ax) { g.quaternion.setFromAxisAngle(q.ax, a); if (a2) g.quaternion.premultiply((this.q2 ??= new THREE.Quaternion()).setFromAxisAngle(ax2, a2)); } g.updateMatrix(); q.m.updateMatrix(); q.node.multiplyMatrices(g.matrix, q.m.matrix); }
  // cloth gaiter: the collar follows the lever, the frame stays put
  shear(n, side, fore) { const q = this.nodes[n]; if (!q) return; const M = q.g.matrix, p = q.g.position; q.g.matrixAutoUpdate = false; M.set(1, fore*-1, 0, p.x, 0, 1, 0, p.y, 0, side, 1, p.z, 0, 0, 0, 1); q.g.matrixWorldNeedsUpdate = true; q.m.updateMatrix(); q.node.multiplyMatrices(M, q.m.matrix); }
  /** 0 hidden, 1 light version (~8k), 2 full, 'auto' by camera distance */
  setDetail(l) { this.follow = l === 'auto'; this.setLevel(this.follow ? 1 : l); }
  setLevel(l) { this.want = l; if (!this.full || l === this.level) return; this.level = l; this.full.visible = l === 2; this.lite.visible = l === 1; }
  /** choose the level from the camera distance to the car */
  auto(camera) { const d = (this.p ??= new V3()).setFromMatrixPosition(this.car.body.matrixWorld).distanceTo(camera.position); const near = this.o.hero === false && !Cabin.env.full ? 0 : this.level === 2 ? 8.6 : 8; this.setLevel(d < near ? 2 : d < 45 ? 1 : 0); return d; }
  /** the driver's view sits this far ahead of and above the real eye point, so that visors and roof stay out of the way */
  static lean = [.11, -.015];
  static glow = .42;
  /** puts the camera at the driver's eye, rigid with the body, looking a little into the corner; call after car.pose() */
  view(camera, v, back = false) {
    const b = this.car.body, a = this.va ??= new V3(), t = this.vt ??= new V3(), y = clamp((v.steerAngle ?? 0)*.35, -.22, .22), k = back ? -1 : 1; b.updateWorldMatrix(true, false);
    const e = this.eye; a.set(e.x+Cabin.lean[0]+clamp(v.longG ?? 0, -1, 1)*-.012, e.y+Cabin.lean[1], e.z).applyMatrix4(b.matrixWorld); t.set(e.x+Cabin.lean[0]+k*Math.cos(y), e.y+Cabin.lean[1]-.13, e.z*.9+Math.sin(y)*k).applyMatrix4(b.matrixWorld);
    camera.position.copy(a); camera.up.set(0, 1, 0).transformDirection(b.matrixWorld); camera.lookAt(t); camera.up.set(0, 1, 0); camera.updateMatrixWorld(); if (this.driverMode !== 'arms') this.showDriver('arms');
  }
  update(v, dt) {
    if (!this.built) return; const s = this.v, U = this.u, o = this.o, cam = o.camera ?? Cabin.env.camera; if (cam && this.follow) this.auto(cam); if (!this.level) return; this.t += dt; const body = this.car.body; body.updateWorldMatrix(true, false); U.uB2W.value.copy(body.matrixWorld); U.uGy.value = this.car.root.position.y; this.inv.copy(body.matrixWorld).invert(); U.uW2B.value.copy(this.inv);
    this.lamps(dt);
    // outside light, eased so that the probe's steps never show
    const r = o.renderer, old = r.getRenderTarget(), L = this.lm.uniforms; L.uPrev.value = this.ra.texture; L.uK.value = this.first > 0 ? 1 : damp(11, dt); this.first--; L.uPos.value.setFromMatrixPosition(body.matrixWorld); r.setRenderTarget(this.rb); r.render(this.ls, cam0); r.setRenderTarget(old); [this.ra, this.rb] = [this.rb, this.ra]; U.uLobes.value = this.ra.texture;
    const m = this.meta.meta ?? {}, ease = (k, x, sp) => s[k] = s[k] === undefined ? x : s[k]+(x-s[k])*damp(sp, dt); const on = v.lights ?? 1; ease('on', on > .05 ? 1 : .55, 6);
    // start-up: needles sweep once
    const boot = this.boot === undefined ? (this.boot = 0) : (this.boot = Math.min(9, this.boot+dt)), sweep = boot < 1.5 && o.sweep ? Math.sin(boot/1.5*Math.PI) : 0;
    const rpm = v.rpm ?? 900, red = v.spec?.redline ?? v.redline ?? 8000, kmh = Math.abs(v.speed ?? 0)*3.6, turbo = (v.spec?.turbo ?? .5) > 0, bar = turbo ? -.72+(v.boost ?? 0)*(1.9+.2*Math.sin(this.t*31)*.05)+(v.throttle ?? 0)*.25 : 0;
    const N = (n, f, k) => { const q = this.nodes[n]; if (!q) return; f = clamp(Math.max(ease(n, f, k), sweep), -.02, 1.02); this.turn(n, q.pv.a0+(q.pv.a1-q.pv.a0)*f); }, b = m.boost ?? [-1, 2];
    N('n_rpm', rpm/(m.rpm ?? 9000)+Math.sin(this.t*47)*.0012, 26); N('n_speed', kmh/(m.speed ?? 260), 12); N('n_boost', (bar-b[0])/(b[1]-b[0]), 16); N('n_temp', .52+.02*Math.sin(this.t*.05), 1); N('n_fuel', .72-.1*Math.min(1, this.t/1800), .6); N('n_oil', .45+.2*clamp(rpm/red), .3); N('n_volt', .62, 2); N('n_clock', (this.t/60)%1, 60);
    const wheel = ease('wheel', clamp(-(v.steerAngle ?? 0)*(m.ratio ?? 7.5), -7.2, 7.2), 22); this.wheel = wheel; this.turn('wheel', wheel);
    const br = ease('br', clamp(v.brake ?? 0), 20), th = ease('th', clamp(v.throttle ?? 0), 20), hb = ease('hb', (v.hb ?? v.handbrake) ? 1 : 0, 18), g = v.gear ?? 1;
    if (g !== this.gear) { this.gear0 = this.gear ?? g; this.gear = g; this.sh = 0; } this.sh = Math.min(1, (this.sh ?? 1)+dt/.26); const cl = ease('cl', this.sh < .85 ? 1 : 0, 24); this.turn('clutch', cl*.30); this.turn('brake', br*.17); this.turn('throttle', th*.22); this.turn('hand', -hb*.34);
    { const q = this.nodes.shift; if (q) { const pos = k => k < 0 ? [1.6, -1] : k === 0 ? [0, 0] : [GEARX[Math.min(k, 7)], k % 2 ? 1 : -1], A = pos(this.gear0), B = pos(this.gear), t = this.sh; let x, y; if (t < .33) { x = A[0]; y = A[1]*(1-sstep(t*3)); } else if (t < .66) { x = A[0]+(B[0]-A[0])*sstep((t-.33)*3); y = 0; } else { x = B[0]; y = B[1]*sstep((t-.66)*3); } const j = Math.sin(this.t*38)*.003*clamp(rpm/red); this.turn('shift', y*.13+j, x*.085, this.fx ??= new V3(1, 0, 0)); this.shear('gaiter', x*.085, y*.13); } }
    this.live = { rpm, red, kmh, bar, g, th, br, bar, v };
    // lamps on the dash
    const W = this.warn, bl = performance.now()/360 & 1, st = this.t < 1.2 && o.sweep ? 1 : 0, set = (i, x) => W[i] += (Math.max(+x, st)-W[i])*damp(30, dt); set(0, hb > .3); set(1, 0); set(2, 0); set(3, rpm < 400); set(4, 0); set(5, 0); set(6, 0); set(7, on > .9 && !o.low); set(8, v.spec?.drive === 'awd' && (v.skid?.[2] ?? Math.abs(v.slip ?? 0)*1.5) > .35); set(9, (v.left || v.hazard) && bl); set(10, (v.right || v.hazard) && bl); const f = rpm/red; W[11] = f > .985 ? (performance.now()/45 & 1 ? 5 : .4) : f > .93 ? 3.2 : 0;
    U.uDash.value = this.dashK*s.on*(m.dash_ ?? .55); U.uScr.value = .75*s.on; U.uDome.value = ease('dome', o.dome ? .6 : this.driverMode === 'arms' && (o.sun ?? Cabin.env.sun)?.intensity < .8 ? Cabin.glow : 0, 5);   // a faint glow for the driver's own view at night
    const sun = o.sun ?? Cabin.env.sun; if (sun) { const D = sun, S = (this.sd ??= new V3()).copy(D.position).sub(D.target.position).normalize(); U.uSun.value.copy(S).transformDirection(this.inv); const k = D.intensity > .8 ? D.intensity : 0; U.uSunC.value.set(D.color.r*k, D.color.g*k, D.color.b*k); }
    if (this.D) { const lo = this.level === 1; if (this.D.lo !== lo) { this.D.lo = lo; for (const q of Object.values(this.D.n)) if (q.lo) q.m.geometry = lo ? q.lo : q.hi; } this.drive(v, dt); }
    if (this.level === 2) { this.st = (this.st ?? 0)+dt; if (this.st > 1/14) { this.st = 0; this.screen(); } }
  }
  // three strongest street lamps near the car, faded in and out so that a change never pops
  lamps(dt) {
    const o = this.o, src = o.lights ?? Cabin.env.lights, all = typeof src === 'function' ? src() : src, p = (this.p ??= new V3()).setFromMatrixPosition(this.car.body.matrixWorld); this.nt -= dt;
    if (all?.length && (this.nt <= 0 || this.src !== all)) { this.nt = .10; this.src = all; if (!all._n) { const n = new Map(); all.forEach(l => { const k = Math.floor(l.x/24)+','+Math.floor(l.z/24); (n.get(k) ?? n.set(k, []).get(k)).push(l); }); all._n = n; } const c = [], X = Math.floor(p.x/24), Z = Math.floor(p.z/24); for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (const l of all._n.get((X+a)+','+(Z+b)) ?? []) { const y = Math.max(l.y, 2)-p.y, d2 = (l.x-p.x)**2+(l.z-p.z)**2+y*y; c.push([l.intensity*y*y/d2/d2*(l.kind === 'lamp' ? 1.7 : 1), l]); } c.sort((a, b) => b[0]-a[0]); this.pick = c.slice(0, 3).map(q => q[1]); }
    const P = this.pick ?? []; for (let i = 0; i < 3; i++) { let s = this.near[i] ??= { l: null, k: 0 }; if (s.l && !P.includes(s.l)) { s.k -= dt*7; if (s.k <= 0) s.l = null; } else if (s.l) s.k = Math.min(1, s.k+dt*7); if (!s.l) { const l = P.find(l => !this.near.some(q => q?.l === l)); if (l) { s.l = l; s.k = 0; } } }
    const LP = this.u.uLP.value, LC = this.u.uLC.value, c = this.col ??= new THREE.Color(), KK = { lamp: 2.6, neon: 1.5, screen: 1.9, shop: 1.3 }; for (let i = 0; i < 3; i++) { const { l, k } = this.near[i]; if (!l) { LP[i].w = 0; continue; } const y = Math.max(l.y, 2), h = clamp(y, 1.5, 9), R = (l.range ?? 14)*1.25, f = clamp(1-((l.x-p.x)**2+(l.z-p.z)**2)/(R*R)); const q = (this.pv ??= new V3()).set(l.x, l.y, l.z).applyMatrix4(this.inv); LP[i].set(q.x, q.y, q.z, 1); c.set(l.color); const e = l.intensity*(KK[l.kind] ?? 1.5)*.09*h*h*f*k*(this.o.lampK ?? 3.2); LC[i].set(c.r*e, c.g*e, c.b*e); }
  }
  screen() {
    const g = this.cx, L = this.live, W = 1024, m = this.meta.meta ?? {}, fnt = (s, w = 700) => g.font = `${w} ${s}px "DIN Alternate","DIN Condensed","Barlow",sans-serif`, bar = L.bar; this.hist.copyWithin(0, 1); this.hist[119] = bar; g.fillStyle = '#010204'; g.fillRect(0, 512, 1024, 512); g.fillStyle = '#02050c'; g.fillRect(0, 512, 512, 512); g.textBaseline = 'middle'; g.lineCap = 'butt';
    const B = '#5ab4ff', O = '#ff8a30', T = '#e6efff', D = '#7f93b0'; if (m.screen === 'multi') {
      const Q = [['BOOST', bar.toFixed(2), clamp((bar+1)/3)], ['THROTTLE', Math.round(L.th*100)+'', L.th], ['LAT G', Math.abs(L.v.latG ?? 0).toFixed(2), clamp(Math.abs(L.v.latG ?? 0)/1.5)]]; Q.forEach(([n, v, f], i) => { const x = 90+i*166, y = 660, r = 68; g.lineWidth = 12; g.strokeStyle = '#132238'; g.beginPath(); g.arc(x, y, r, Math.PI*.75, Math.PI*2.25); g.stroke(); g.strokeStyle = f > .8 ? O : B; g.beginPath(); g.arc(x, y, r, Math.PI*.75, Math.PI*(.75+1.5*f)+.001); g.stroke(); g.textAlign = 'center'; g.fillStyle = T; fnt(40); g.fillText(v, x, y); g.fillStyle = D; fnt(17); g.fillText(n, x, y+62); });
      g.strokeStyle = '#1c2c46'; g.lineWidth = 2; g.beginPath(); for (const y of [770, 850, 930]) { g.moveTo(16, y); g.lineTo(496, y); } g.stroke(); g.strokeStyle = O; g.lineWidth = 4; g.beginPath(); this.hist.forEach((v, i) => g.lineTo(16+i*4.03, 940-(v+.8)*70)); g.stroke(); g.textAlign = 'left'; g.fillStyle = D; fnt(20); g.fillText('BOOST', 20, 792); g.fillStyle = B; fnt(24); g.fillText('MULTI DISPLAY', 20, 542); g.textAlign = 'right'; g.fillStyle = T; const d = new Date(); g.fillText(String(d.getHours()).padStart(2, '0')+':'+String(d.getMinutes()).padStart(2, '0'), 492, 542); }
    if (m.screen === 'tft') this.tft(g, L, m, fnt); else if (m.screen === 'nav') this.nav(g, L, m, fnt); else if (m.screen === 'lcd') this.lcd(g, L, m, fnt);
    const ca = m.clim ?? '#78ffbe', cb = m.radio ?? '#ffaa46';
    g.textAlign = 'left'; g.fillStyle = ca; fnt(58); g.fillText('24.5', 540, W-60); fnt(34); g.fillText('AUTO', 760, W-60); g.fillText('FAN 3', 900, W-60); g.textAlign = 'center'; g.fillStyle = cb; fnt(58); g.fillText(m.fm ?? 'FM 80.7', 760, W-157); g.fillStyle = m.gearc ?? '#ff7828'; fnt(124); g.fillText(L.g < 0 ? 'R' : L.g === 0 ? 'N' : String(L.g), 640, W-293); this.scr.needsUpdate = true;
  }
  /** virtual instruments in the 512 px square at the lower left of the atlas (y 512..1024): one big rev counter, speed and gear inside it */
  tft(g, L, m, fnt) {
    const c = m.accent ?? '#ff7a18', x = 256, y = 768, R = 232, n = m.rpm/1000, a = f => Math.PI*(.75+1.5*f), f = clamp(L.rpm/m.rpm), rf = L.red/m.rpm; g.fillStyle = '#04050a'; g.fillRect(0, 512, 512, 512); const gr = g.createRadialGradient(x, y, 60, x, y, R); gr.addColorStop(0, '#0a0d14'); gr.addColorStop(.8, '#11161f'); gr.addColorStop(1, '#05070b'); g.fillStyle = gr; g.beginPath(); g.arc(x, y, R, 0, 7); g.fill();
    g.lineWidth = 26; g.strokeStyle = '#1b222e'; g.beginPath(); g.arc(x, y, R-16, a(0), a(rf)); g.stroke(); g.strokeStyle = '#5c0f08'; g.beginPath(); g.arc(x, y, R-16, a(rf), a(1)); g.stroke(); g.strokeStyle = f > rf*.96 ? '#ff2a12' : c; g.beginPath(); g.arc(x, y, R-16, a(0), a(f)+.001); g.stroke();
    g.textAlign = 'center'; for (let i = 0; i <= n; i++) { const q = a(i/n), k = Math.cos(q), s = Math.sin(q); g.strokeStyle = '#e8eef8'; g.lineWidth = 4; g.beginPath(); g.moveTo(x+k*(R-34), y+s*(R-34)); g.lineTo(x+k*(R-3), y+s*(R-3)); g.stroke(); g.fillStyle = i/n >= rf-.01 ? '#ff4a30' : '#dfe7f4'; fnt(38); g.fillText(i, x+k*(R-62), y+s*(R-62)); }
    const q = a(f), k = Math.cos(q), s = Math.sin(q); g.strokeStyle = '#fff'; g.lineWidth = 6; g.beginPath(); g.moveTo(x+k*112, y+s*112); g.lineTo(x+k*(R-6), y+s*(R-6)); g.stroke(); g.fillStyle = '#fff'; fnt(118); g.fillText(L.g < 0 ? 'R' : L.g === 0 ? 'N' : L.g, x, y-18); fnt(56); g.fillText(Math.round(L.kmh), x, y+72); g.fillStyle = '#8a97ad'; fnt(22); g.fillText('km/h', x, y+112); g.fillStyle = c; fnt(24); g.fillText(m.mode ?? 'SPORT', x, y+186);
  }
  nav(g, L, m, fnt) {
    const c = m.accent ?? '#4aa8ff', T = this.t; g.fillStyle = '#0a0f16'; g.fillRect(0, 512, 512, 512); g.save(); g.beginPath(); g.rect(0, 560, 512, 400); g.clip(); g.translate(256, 830); g.rotate(-(this.navh = (this.navh ?? 0)+(L.v.yawRate ?? 0)*.02)); const o = (this.navd = (this.navd ?? 0)+L.kmh*.004) % 90; g.strokeStyle = '#263342'; g.lineWidth = 12; for (let i = -8; i < 9; i++) { g.beginPath(); g.moveTo(i*90, -600); g.lineTo(i*90, 600); g.moveTo(-700, i*90+o); g.lineTo(700, i*90+o); g.stroke(); } g.fillStyle = '#141d27'; for (let i = -7; i < 8; i++) for (let j = -7; j < 8; j++) if ((i*7+j*13) & 3) g.fillRect(i*90+12, j*90+o+12, 66, 66); g.strokeStyle = c; g.lineWidth = 16; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, -270+o); g.lineTo(180, -270+o); g.stroke(); g.restore(); g.fillStyle = '#fff'; g.beginPath(); g.moveTo(256, 800); g.lineTo(278, 850); g.lineTo(256, 838); g.lineTo(234, 850); g.fill();
    g.fillStyle = '#05080c'; g.fillRect(0, 512, 512, 52); g.fillRect(0, 950, 512, 74); g.fillStyle = '#dfe7f4'; fnt(26); g.textAlign = 'left'; g.fillText(m.navt ?? 'BAY LINE 2.4 km', 18, 539); g.textAlign = 'right'; const d = new Date(); g.fillText(String(d.getHours()).padStart(2, '0')+':'+String(d.getMinutes()).padStart(2, '0'), 494, 539); g.fillStyle = c; g.textAlign = 'center'; fnt(28); ['NAV', 'MEDIA', 'CAR'].forEach((s, i) => { g.globalAlpha = i ? .5 : 1; g.fillText(s, 90+i*166, 988); }); g.globalAlpha = 1;
  }
  /** early liquid-crystal panel: bar rev counter and segment speed */
  lcd(g, L, m, fnt) {
    const c = m.accent ?? '#7dff9a', n = 40, f = clamp(L.rpm/m.rpm), rf = L.red/m.rpm; g.fillStyle = '#050a08'; g.fillRect(0, 512, 512, 512); for (let i = 0; i < n; i++) { const q = (i+.5)/n, h = 40+90*q**1.4, on = q < f; g.fillStyle = q > rf ? (on ? '#ff3418' : '#2a0c08') : on ? c : '#0f2a1a'; g.fillRect(16+i*12.1, 720-h, 9, h); } g.fillStyle = c; fnt(22); g.textAlign = 'center'; for (let i = 0; i <= m.rpm/1000; i++) g.fillText(i, 16+i*484/(m.rpm/1000), 742); fnt(150); g.textAlign = 'right'; g.fillText(Math.round(L.kmh), 330, 850); fnt(34); g.textAlign = 'left'; g.fillText('km/h', 346, 890); fnt(26); g.fillText('x1000 r/min', 18, 545); for (let i = 0; i < 16; i++) { g.fillStyle = i < 11 ? c : '#0f2a1a'; g.fillRect(20+i*14, 965, 10, 26); g.fillStyle = i < 8 ? c : '#0f2a1a'; g.fillRect(280+i*14, 965, 10, 26); } g.fillStyle = c; fnt(20); g.fillText('FUEL', 20, 948); g.fillText('TEMP', 280, 948);
  }
  dispose() { this.dead = true; this.group.removeFromParent(); this.mats.forEach(m => m.dispose()); this.shield?.geometry.dispose(); this.ra?.dispose(); this.rb?.dispose(); this.scr?.dispose(); }
}
