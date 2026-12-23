import * as THREE from 'three';
import { NOISE, FSQ_VS } from '../../render/glsl.js';
import { COMMON } from './glsl.js';
// The whole sky (single scattering, ray-marched cumulus, cirrus) is painted once into an HDR panorama at load; everything that needs sky light reads it.
const FS = NOISE + /* glsl */`
in vec2 vUv;out vec4 o;uniform vec3 sun;const float PI=3.14159265;
const vec3 bR=vec3(5.8,13.5,33.1)*1e-6,bO=vec3(.65,1.88,.085)*1e-6;const float bM=5.5e-6,RE=6360e3,RA=6440e3;
float sph(vec3 o,vec3 d,float r){float b=dot(o,d),c=dot(o,o)-r*r,h=b*b-c;return h<0.?-1.:-b+sqrt(h);}
vec3 dens(float h){return vec3(exp(-h/8000.),exp(-h/1400.),max(0.,1.-abs(h-25000.)/15000.));}
vec3 ext(vec3 d){return bR*d.x+bM*1.11*d.y+bO*d.z;}
vec3 trans(vec3 p,vec3 l){float t=sph(p,l,RA)/10.;vec3 a=vec3(0.);for(int i=0;i<10;i++)a+=dens(max(length(p+l*t*(float(i)+.5))-RE,0.))*t;return exp(-ext(a));}
vec3 atmo(vec3 d,vec3 l){vec3 p=vec3(0.,RE+30.,0.);float T=sph(p,d,RA),x=0.;vec3 od=vec3(0.),s=vec3(0.);float mu=dot(d,l);float pr=.0597*(1.+mu*mu),g=.78,pm=.1194*(1.-g*g)*(1.+mu*mu)/((2.+g*g)*pow(1.+g*g-2.*g*mu,1.5));
 for(int i=0;i<40;i++){float a=pow(float(i)/40.,2.)*T,b=pow(float(i+1)/40.,2.)*T,dt=b-a;vec3 q=p+d*(a+b)*.5;float h=length(q)-RE;vec3 de=dens(h)*dt;od+=de*.5;vec3 tr=exp(-ext(od))*trans(q,l);od+=de*.5;s+=tr*(bR*de.x*(pr+.035)+bM*de.y*(pm+.02));}return s*20.;}
float fbm5(vec3 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn3(p);p=p*2.11+vec3(3.1,1.7,5.3);a*=.5;}return s;}
const float C0=900.,C1=2700.;
float cloud(vec3 p,bool hi){float h=(length(p)-RE-C0)/(C1-C0);if(h<0.||h>1.)return 0.;vec3 q=p*.00034;float az=vn3(vec3(p.xz*.00006,3.));float cov=vn3(vec3(q.x*.42,1.3,q.z*.42)+7.)*.62+az*.5;float b=fbm5(q*vec3(1.,1.5,1.)+vec3(11.,0.,4.));float prof=smoothstep(0.,.09,h)*mix(1.,.28,smoothstep(.12,1.,h));float d=b*prof+cov*.62-.845+.05*prof;if(d<=0.)return 0.;if(hi)d-=(1.-abs(2.*vn3(p*.0031)-1.))*.045+vn3(p*.0083)*.028;return clamp(d*9.,0.,1.);}
void main(){float az=(vUv.x-.5)*2.*PI,y=vUv.y*vUv.y;float c=sqrt(max(0.,1.-y*y));vec3 d=vec3(cos(az)*c,max(y,.0005),sin(az)*c);
 vec3 L=normalize(vec3(sun.x,.105,sun.z));vec3 s=atmo(d,L);float mu=dot(d,normalize(sun));
 s=mix(s,s*vec3(1.02,.93,1.10),.6);s+=vec3(.05,.085,.15)*(.35+.65*y);// multiple scattering
 s+=vec3(.20,.085,.075)*exp(-y*7.)*(.55-.45*dot(normalize(d.xz),normalize(sun.xz))); // dusk belt opposite the sun
 vec3 p0=vec3(0.,RE+60.,0.);vec3 sc=trans(vec3(0.,RE+1800.,0.),normalize(vec3(sun.x,.10,sun.z)))*vec3(1.05,.92,.80)*17.;
 // cirrus
 {float t=sph(p0,d,RE+8200.);vec3 q=p0+d*t;vec2 u=q.xz*.00004;u=mat2(.86,.5,-.5,.86)*u;float w=fbm2(u*1.3+3.);float f=fbm2(vec2(u.x*1.1,u.y*7.)+w*2.4);float g=fbm2(vec2(u.x*5.,u.y*26.)+w*5.);float a=smoothstep(.42,.86,f*.72+g*.34)*smoothstep(.34,.66,fbm2(u*.8+9.))*.60*smoothstep(.01,.12,y);float ph=.20+.9*pow(max(mu,0.),5.);s=mix(s,s*.6+sc*vec3(1.,.86,.78)*ph*.42,a);}
 // cumulus
 float ta=sph(p0,d,RE+C0),tb=sph(p0,d,RE+C1);float N=72.;tb=min(tb,ta+26000.);if(ta<90000.){float dt=(tb-ta)/N,T=1.,j=h21(gl_FragCoord.xy);vec3 acc=vec3(0.);float dw=0.;for(float i=0.;i<N;i++){float t=ta+(i+j)*dt;vec3 q=p0+d*t;float e=cloud(q,true);if(e>.003){float ld=0.;float st=70.;vec3 lp=q;for(int k=0;k<6;k++){lp+=normalize(vec3(sun.x,.16,sun.z))*st;ld+=cloud(lp,k<2)*st;st*=1.62;}
   float sg=e*.021;float h=(length(q)-RE-C0)/(C1-C0);float be=exp(-ld*.0125)+.28*exp(-ld*.0032);float hg=mix(.40,2.8*pow(max(mu*.5+.5,0.),9.),.55);vec3 li=sc*be*(hg*.30+.07)*(1.-.55*exp(-ld*.03-e*2.2))+mix(vec3(.30,.245,.31),vec3(.27,.36,.56),h)*.60;float ex=exp(-sg*dt);acc+=T*(1.-ex)*li;dw+=T*(1.-ex)*t;T*=ex;if(T<.01)break;}}
  float D=dw/max(1.-T,.001);float fa=exp(-D/42000.);s=s*T+mix(s*(1.-T),acc,fa);}
 s+=sc*.55*exp(-(1.-mu)*900.)*.6+sc*.05*exp(-(1.-mu)*60.);o=vec4(max(s,0.)*.9,1.);}`;
export function bakeSky(renderer, sunDir, w = 4096, h = 1024) {
  const rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: false, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping });
  const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, depthWrite: false, uniforms: { sun: { value: sunDir } }, vertexShader: FSQ_VS, fragmentShader: FS }), q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m), sc = new THREE.Scene(); q.frustumCulled = false; sc.add(q);
  const old = renderer.getRenderTarget(), ac = renderer.autoClear; renderer.autoClear = false; rt.scissorTest = true; // small tiles keep the GPU responsive
  for (let y = 0; y < 4; y++) for (let x = 0; x < 8; x++) { rt.scissor.set(x*w/8, y*h/4, w/8, h/4); rt.texture.generateMipmaps = x === 7 && y === 3; renderer.setRenderTarget(rt); renderer.render(sc, new THREE.Camera()); }
  rt.scissorTest = false; renderer.setRenderTarget(old); renderer.autoClear = ac; m.dispose(); q.geometry.dispose(); return rt;
}
export function skyDome(U) {
  const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.BackSide, depthWrite: false, uniforms: U, vertexShader: `out vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.);gl_Position=p.xyww;gl_Position.z=p.w*.999999;}`,
    fragmentShader: COMMON + `in vec3 vD;out vec4 o;void main(){vec3 d=normalize(vD);vec3 c=skyL(d,0.);if(d.y<.0)c=mix(c,hazeCol(d)*.9,smoothstep(0.,-.02,d.y));c=mix(hazeCol(d),c,smoothstep(-.005,.055,d.y));float m=dot(d,normalize(uSunDir));float disc=smoothstep(.99984,.99991,m);c+=vec3(1.,.70,.36)*disc*95.;o=vec4(c,1.);}` });
  const q = new THREE.Mesh(new THREE.SphereGeometry(500, 48, 24), m); q.frustumCulled = false; q.renderOrder = -10; q.name = 'sky'; return q;
}
