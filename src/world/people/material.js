import * as THREE from 'three';
import { COMMON as NH } from '../nordhavn/shaders.js';
import { NOISE } from '../../render/glsl.js';
// One uber-material for skin, hair, cloth, shoes and small things, lit by whatever light its map provides.
const HASH = `float ph21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}float pvn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(ph21(i),ph21(i+vec2(1,0)),f.x),mix(ph21(i+vec2(0,1)),ph21(i+vec2(1,1)),f.x),f.y);}\n`;
const HEAD = `vec3 headL(vec3 p,vec3 n){vec3 s=vec3(0.);for(int i=0;i<min(uCarN,3);i++){vec4 a=uCarA[i];float on=uCarB[i].w;if(on<.02)continue;vec2 f=vec2(a.z,-a.w);vec3 d=p-vec3(a.x+f.x*1.8,p.y-.4,a.y+f.y*1.8);float l=length(d);if(l>60.)continue;d/=l;float c=dot(d.xz,f);float k=smoothstep(.86,.985,c)*.75+smoothstep(.62,.95,c)*.18;s+=vec3(1.,.95,.86)*k*on*max(dot(n,-d)*.8+.2,0.)*42./(l*l*.16+6.)*smoothstep(60.,30.,l);}return s;}\n`;
const CARU = 'uniform int uCarN;uniform vec4 uCarA[8];uniform vec4 uCarB[8];\n';
const SHADOW = `#include <common>\n#include <packing>\n#include <lights_pars_begin>\n#include <shadowmap_pars_fragment>\n#include <shadowmask_pars_fragment>\n`;
// each model: E = light on a surface facing N, B = light from behind it (for thin cloth and skin), S = sun radiance reaching it, sky(r, rough) = what it mirrors, haze(c, p)
const LIGHT = {
  city: { shadow: false, glsl: h => h + `void light(vec3 p,vec3 N,out vec3 E,out vec3 S,out vec3 L){vec4 ld;E=lightAt(p,N,ld)*.92+headlights(p,N)*.55;L=ld.xyz;S=irr(p+N*1.2)*ld.w*.9;}vec3 sky(vec3 p,vec3 r,float k){return glossy(p,r,k);}vec3 haze(vec3 c,vec3 p){return applyFog(c,p,1.);}` },
  snow: { shadow: false, glsl: () => NH + `void light(vec3 p,vec3 N,out vec3 E,out vec3 S,out vec3 L){vec3 q=p+N*.7;vec4 e=lvE(q);L=lvD(q);float l=length(L);E=e.rgb*max(1.+dot(N,L)*1.25,.12)+skyE(N)*e.a*1.15+headlights(p,N)*.6;S=e.rgb*l*.9;L/=max(l,.05);}vec3 sky(vec3 p,vec3 r,float k){vec4 e=lvE(p+r*3.5);return e.rgb*.5+skyR(r)*e.a;}vec3 haze(vec3 c,vec3 p){return applyFog(c,p,1.);}` },
  day: { shadow: true, glsl: (h, id) => SHADOW + CARU + 'uniform vec3 uSunDir,uSunCol,uAmb,uFogColor;uniform sampler2D uLightMap;uniform float uTime,uCitySize,uFogDensity;precision highp sampler2DArray;\n' + NOISE + h.replace(/precision highp sampler2DArray;/g, '') + HEAD + `
  void light(vec3 p,vec3 N,out vec3 E,out vec3 S,out vec3 L){vec3 a=mapAmb(p);float s=min(getShadowMask(),mapSun(p));S=uSunCol*s;L=uSunDir;float nl=dot(N,uSunDir);
   E=a*(.72+.38*N.y)+(a*.10+uSunCol*uSunDir.y*.07)*(.6-.4*N.y)*vec3(1.08,.98,.84);E+=uSunCol*max(nl,0.)*s;E+=texture(uLightMap,p.xz/uCitySize+.5).rgb*.5*(.6-.4*N.y)+headL(p,N)*.4;}
  vec3 haze(vec3 c,vec3 p){${id === 'akagane' ? 'return atmo(c,p);' : 'vec3 V=p-cameraPosition;float d=length(V);float x=d*uFogDensity;return mix(c,mapFog(V/d),1.-exp(-pow(x,1.45)));'}}
  vec3 sky(vec3 p,vec3 r,float k){return ${id === 'akagane' ? 'mix(uSkyB,uSkyA,r.y*.5+.5)' : 'mix(mapAmb(p)*.5,skyL(vec3(r.x,max(r.y,.02),r.z),3.+k*3.),smoothstep(-.1,.2,r.y))'};}` },
};
const VS = shadow => /* glsl */`${shadow ? '#include <common>\n#include <shadowmap_pars_vertex>\n' : ''}
in vec4 aP,aN,aB,aW;in vec2 aUv;uniform sampler2D uPal,uDraw;uniform int uBase;out vec3 vW,vN,vP;out vec2 vU;out float vA;flat out vec3 vT;flat out vec4 vK;flat out vec4 vX;
void main(){int d=gl_DrawID+uBase;vec4 a=texelFetch(uDraw,ivec2(0,d),0),b=texelFetch(uDraw,ivec2(1,d),0),gt=texelFetch(uDraw,ivec2(2,d),0);int s=int(a.x);vec3 p=aP.xyz/4096.*b.w+b.xyz;ivec4 q=ivec4(aB*3.+.5);if(a.w>=0.)q=ivec4(int(a.w)*3);float hat=texelFetch(uPal,ivec2(118,s),0).a;if(hat!=0.&&a.z>.5&&a.z<1.5&&aP.w>.5&&aP.w<1.5){float y=p.y-b.y-hat,k=smoothstep(-.03,.03,y);p.y-=max(y-.02,0.)*.75;p.xz=b.xz+vec2(0.,.0)+(p.xz-b.xz)*mix(1.,.80,k);}if(hat!=0.&&a.z>.5&&a.z<1.5&&aP.w<.5){float k=smoothstep(.0,.022,p.y-b.y-hat);p.xz=b.xz+vec2(0.,-.004)+(p.xz-b.xz-vec2(0.,-.004))*(1.-.10*k);p.y-=k*.012;}if(a.z>.5&&a.z<1.5&&aP.w<.5){float k=smoothstep(-.015,-.055,p.y-b.y)*smoothstep(.034,.058,abs(p.x));p-=normalize(aN.xyz)*.016*k;}
 vec4 r0=vec4(0.),r1=r0,r2=r0;for(int i=0;i<4;i++){float w=aW[i];if(w<.003)continue;r0+=w*texelFetch(uPal,ivec2(q[i],s),0);r1+=w*texelFetch(uPal,ivec2(q[i]+1,s),0);r2+=w*texelFetch(uPal,ivec2(q[i]+2,s),0);}
 vec4 h=vec4(p,1.);vW=vec3(dot(r0,h),dot(r1,h),dot(r2,h));vN=vec3(dot(r0.xyz,aN.xyz),dot(r1.xyz,aN.xyz),dot(r2.xyz,aN.xyz));vP=p;vU=aUv*4.;vA=aN.w;float part=aP.w;int k=int(part+.5);
 vec4 x=texelFetch(uPal,ivec2(119,s),0);vX=x;int ti=k<7?k:7;vT=texelFetch(uPal,ivec2(111+ti,s),0).rgb;if(a.z>1.5){vT=gt.rgb;if(k==7||k==10){vec2 u=floor(aUv*65535.+.5);vec3 q=vec3(floor(u.x/256.),mod(u.x,256.),floor(u.y/256.))/255.;vT=q*q*(q*.3+.7);vA=mod(u.y,256.)/255.;}}vK=vec4(part,a.y,a.z,a.x);
 #ifdef HAT
 #endif
 ${shadow ? 'vec4 worldPosition=vec4(vW,1.);vec3 transformedNormal=normalize(mat3(viewMatrix)*vN);\n#include <shadowmap_vertex>\n' : ''}
 gl_Position=projectionMatrix*viewMatrix*vec4(vW,1.);}`;
const FS = (light, wetMap) => 'precision highp sampler2DArray;precision highp sampler3D;\n' + light + '\n' + HASH + /* glsl */`
uniform sampler2DArray uWA,uWN,uHA;uniform sampler2D uHair;uniform float uRainP,uSnowP;uniform vec2 uCol;
in vec3 vW,vN,vP;in vec2 vU;in float vA;flat in vec3 vT;flat in vec4 vK;flat in vec4 vX;${''}
#ifndef NOUT
layout(location=0) out vec4 o;
#endif
void main(){vec3 V=cameraPosition-vW;float dist=length(V);V/=dist;vec3 N=normalize(vN);bool back=!gl_FrontFacing;int part=int(vK.x+.5);float kind=vK.z;
 vec3 alb=vT,M=vec3(.5,.5,1.);float ro=.7,f0=.04,ao=vA,al=1.,sheen=0.,sss=0.,glow=0.;vec2 px=fwidth(vU);
 vec3 dx=dFdx(vW),dy=dFdy(vW);vec2 du=dFdx(vU),dv=dFdy(vU);vec3 q=cross(dy,N),r=cross(N,dx);vec3 T=q*du.x+r*dv.x,B=q*du.y+r*dv.y;float mm=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-20));T*=mm;B*=mm;
 if(part==1){ // hair
  vec2 u=vU;u.x-=2.;vec4 h=vec4(vec3(.62),1.);if(kind<1.5&&u.x>-.01&&u.x<1.001&&abs(u.x-.02)>.0001){h=texture(uHair,u);vec2 z=fwidth(u)*vec2(512.,256.);float mip=max(0.,.5*log2(max(dot(z.xx,z.xx),dot(z.yy,z.yy))));h.a*=1.+mip*.45;al=smoothstep(.34,.34+max(fwidth(h.a),.12),h.a);if(al<.03)discard;}
  if(back)N=-N;N=normalize(N);float g=h.r*1.5;alb=vT*mix(.18,.92,g*g)*(.62+.38*vA);ro=.5;f0=.04;sss=.05;ao*=ao;
 }else if(part==8){ // eye
  vec2 e=(vU-.5)*2.;e-=vX.yz;float d=length(e);vec3 iris=mix(vec3(.10,.045,.018),vec3(.12,.16,.17),step(.8,vX.w));iris*=.6+.8*pvn(vec2(atan(e.y,e.x)*9.,d*6.));float w=max(fwidth(d),.02);alb=mix(iris,vec3(.62,.57,.54),smoothstep(.50-w,.50+w,d));alb=mix(alb*.35,alb,smoothstep(.48,.40,d)+smoothstep(.49,.60,d));alb=mix(vec3(.004),alb,smoothstep(.20-w,.20+w,d));ro=.08;f0=.04;alb*=mix(.45,1.,smoothstep(.75,.15,abs(e.y-.05)))*mix(1.,.45,smoothstep(.05,.45,e.y));ao=.75;
 }else if(kind<.5&&part==0||kind>.5&&kind<1.5){ // head skin (absolute colour) or outfit
  if(kind>.5){vec4 a=textureGrad(uHA,vec3(vU,vK.y),dFdx(vU),dFdy(vU));alb=a.rgb*vX.x;alb*=mix(vec3(.80,.74,.72),vec3(1.02,.98,.96),smoothstep(.15,.75,dot(a.rgb,vec3(.33))));float zn=pvn(vU*34.);ro=.50+.16*zn;f0=.026;sss=.62;
   float f=smoothstep(3.5,1.2,dist);if(f>0.){vec2 g=vU*vec2(620.,620.);float a0=pvn(g),a1=pvn(g+vec2(.6,0.)),a2=pvn(g+vec2(0.,.6));N=normalize(N+(T*(a0-a1)+B*(a0-a2))*.22*f);}}
  else {vec4 a=texture(uWA,vec3(vU,vK.y)),n=texture(uWN,vec3(vU,vK.y));alb*=a.rgb;ao*=mix(1.,n.b,.5);vec2 t=n.rg*2.-1.;N=normalize(N*sqrt(max(1.-dot(t,t),.1))+T*t.x+B*t.y);alb*=.93+.10*pvn(vU*60.);ro=.60;f0=.026;sss=.62;}
 }else if(kind<.5){ // cloth
  vec4 a=texture(uWA,vec3(vU,vK.y)),n=texture(uWN,vec3(vU,vK.y));alb*=a.rgb;ao=n.b*.62+.38;vec2 t=(n.rg*2.-1.)*1.35;if(dot(t,t)>.0001)N=normalize(N*sqrt(max(1.-dot(t,t),.1))+T*t.x+B*t.y);ro=part==5||part==7?.45:.86;sheen=part==5||part==7?0.:.55;sss=part==5?0.:.22;
  float f=smoothstep(3.6,1.2,dist)*(part==5?.3:1.);if(f>0.){vec2 g=vU*1150.;vec2 th=abs(fract(g)-.5);float ov=step(.5,fract((floor(g.x)+floor(g.y))*.5)),w=mix(th.x,th.y,ov);float fz=pvn(g*.35)*.55+pvn(g*1.7)*.45,fl=pvn(vU*vec2(40.,14.));f*=1.-smoothstep(.35,.9,max(fwidth(g.x),fwidth(g.y)));alb*=1.+f*((.22-w)*.42+(fz-.5)*.24)+(fl-.5)*.10;N=normalize(N+(T*(fract(g.x)-.5)*ov+B*(fract(g.y)-.5)*(1.-ov))*.14*f);}
 }else{ // things people carry and wear on the head
  ro=part==7?vA:.7;if(part==7)ao=1.;if(part==10){glow=1.;}if(part==4){sheen=.0;ro=.35;sss=.5;float rib=abs(fract(vU.x*8.)-.5);alb*=.86+.14*smoothstep(.49,.42,rib);}else if(part==6){float w=sin(vU.x*900.)*sin(vU.y*900.);alb*=1.+.10*w*smoothstep(3.,1.,dist);sheen=.3;}}
 if(back&&part!=1){N=-N;ao*=.62;}
 ${wetMap ? `{float up=smoothstep(.1,.9,N.y),w=uRainP*(kind<.5||part==1?mix(.25,1.,up)*vX.w*.0+.12:.4);if(part!=0&&part!=8){alb*=1.-.35*w;ro=mix(ro,.32,w*.8);}else ro=mix(ro,.36,uRainP*.5);}` : ''}
 vec3 E,S,L;light(vW,N,E,S,L);E*=ao;float nv=max(dot(N,V),.04),nl=dot(N,L);
 vec3 c=alb*E*.96;
 if(sss>0.){vec3 th=part==0?vec3(1.,.36,.22):alb;float w=clamp((nl+.45)/1.45,0.,1.),k=max(nl,0.);c+=alb*S*max(w*w-k,0.)*th*sss*.85*ao;c+=alb*S*pow(max(dot(-V,L),0.),3.)*(1.-abs(nl)*.5)*(part==1?.8:part==0?.25*(1.-vA):.5)*sss*ao;}
 vec3 R=reflect(-V,N);float Fr=f0+(1.-f0)*pow(1.-nv,5.)*(1.-ro*.75);float so=clamp(ao*1.3-.15,0.,1.);
 if(part==1){vec3 Tn=normalize(B);vec3 H=normalize(L+V);float th=dot(Tn,H);float s1=pow(max(1.-th*th,0.),60.),th2=dot(normalize(Tn+N*.12),H);float s2=pow(max(1.-th2*th2,0.),18.);c+=S*(s1*.026+s2*vT*.30)*smoothstep(-.1,.5,nl)*ao*ao;c+=sky(vW,normalize(R+vec3(0.,.3,0.)),.8)*(.010+.022*pow(1.-nv,3.))*so*ao;}
 else{vec3 H=normalize(L+V);float a=ro*ro,h=max(dot(N,H),0.),d=h*h*(a*a-1.)+1.;float sp=min(a*a/(3.1416*d*d),24.)*.25/max(.25,nv+max(nl,0.));c+=S*max(nl,0.)*sp*(f0+(1.-f0)*pow(1.-max(dot(V,H),0.),5.))*so*3.1416;
  if(part==0){float a2=.09,d2=h*h*(a2*a2-1.)+1.;c+=S*max(nl,0.)*min(a2*a2/(3.1416*d2*d2),20.)*.012*so;}c+=sky(vW,R,ro)*Fr*so*(part==8?1.6:1.);if(part==8)c+=S*smoothstep(.985,.997,dot(R,L))*4.;
  if(sheen>0.)c+=alb*(E*.5+S*.12)*pow(1.-nv,3.)*sheen;}
 if(glow>0.)c=vT*glow*3.;
 #ifdef CLEAR
 {float e=pow(1.-nv,2.5);float rib=smoothstep(.485,.497,abs(fract(vU.x*8.)-.5));float drop=smoothstep(.80,.86,pvn(vU*vec2(260.,120.)))*uRainP;c=sky(vW,R,.12)*(.06+e*.9)+E*(.05+e*.10+drop*.25)+vec3(.02)*rib;al=clamp(.07+e*.34+rib*.5+drop*.22,0.,.9);if(part==7){al=1.;c=alb*E*.5;}}
 #endif
 o=vec4(haze(c,vW),al);}`;
export function makeMaterials(mapId, city, U, tex) {
  const kind = mapId === 'nordhavn' && city.mats?.base ? 'snow' : city.lightVolume ? 'city' : city.groundHook ? 'day' : null, uni = { ...(kind === 'day' ? THREE.UniformsUtils.clone(THREE.UniformsLib.lights) : {}) };
  for (const k of ['uTime', 'uLightMap', 'uCitySize', 'uWet', 'uFogColor', 'uFogDensity', 'uCarN', 'uCarA', 'uCarB', 'uSunDir', 'uSunCol', 'uAmb']) uni[k] = U[k];
  let src; if (kind === 'city') { const m = Object.values(city.mats ?? {}).find(m => m?.uniforms?.uLV), V = city.lightVolume; uni.uLV = m?.uniforms.uLV ?? { value: V.map }; uni.uLD = m?.uniforms.uLD ?? { value: V.dir }; uni.uLVH = m?.uniforms.uLVH ?? { value: V.height }; src = LIGHT.city.glsl(V.glsl); }
  else if (kind === 'snow') { Object.assign(uni, city.mats.base); src = LIGHT.snow.glsl(); } else if (kind === 'day') { Object.assign(uni, city.groundHook.uniforms); src = LIGHT.day.glsl(city.groundHook.glsl, mapId); }
  else throw new Error(`people: no light model for map ${mapId}`);
  const sh = LIGHT[kind].shadow; Object.assign(uni, { uPal: { value: tex.pal }, uDraw: { value: tex.draw }, uWA: { value: tex.wa }, uWN: { value: tex.wn }, uHA: { value: tex.ha }, uHair: { value: tex.hair }, uRainP: U.uRain ?? { value: 0 }, uSnowP: U.uSnow ?? { value: 0 } });
  const mk = (name, base, o = {}, d = {}) => new THREE.ShaderMaterial({ name, glslVersion: THREE.GLSL3, lights: sh, side: THREE.DoubleSide, vertexShader: VS(sh), fragmentShader: FS(src, kind === 'city'), uniforms: { ...uni, uBase: { value: base } }, defines: { NOUT: 1, ...d }, ...o });
  const three = m => { m.fragmentShader = m.fragmentShader.replace('#ifndef NOUT\nlayout(location=0) out vec4 o;\n#endif', 'layout(location=0) out vec4 o;'); if (/out vec4 o;/.test(src)) m.fragmentShader = m.fragmentShader.replace('layout(location=0) out vec4 o;', ''); return m; };
  const main = three(mk('people', 0, { alphaToCoverage: true })), refl = three(mk('people-reflection', tex.cap)), clear = three(mk('people-clear', tex.cap*2, { transparent: true, depthWrite: false }, { CLEAR: 1 }));
  const depth = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: { uPal: uni.uPal, uDraw: uni.uDraw, uBase: { value: tex.cap*3 } }, vertexShader: `in vec4 aP,aB,aW;uniform sampler2D uPal,uDraw;uniform int uBase;void main(){int d=gl_DrawID+uBase;vec4 a=texelFetch(uDraw,ivec2(0,d),0),b=texelFetch(uDraw,ivec2(1,d),0);int s=int(a.x);vec4 h=vec4(aP.xyz/4096.*b.w+b.xyz,1.);ivec4 q=ivec4(aB*3.+.5);if(a.w>=0.)q=ivec4(int(a.w)*3);vec4 r0=vec4(0.),r1=r0,r2=r0;for(int i=0;i<4;i++){float w=aW[i];if(w<.003)continue;r0+=w*texelFetch(uPal,ivec2(q[i],s),0);r1+=w*texelFetch(uPal,ivec2(q[i]+1,s),0);r2+=w*texelFetch(uPal,ivec2(q[i]+2,s),0);}gl_Position=projectionMatrix*viewMatrix*vec4(dot(r0,h),dot(r1,h),dot(r2,h),1.);}`, fragmentShader: 'out vec4 o;void main(){o=vec4(1.);}' });
  // soft dark pool under the feet
  const blob = new THREE.ShaderMaterial({ name: 'people-contact', glslVersion: THREE.GLSL3, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: { uK: { value: kind === 'day' ? .55 : .62 } }, vertexShader: `in vec4 iA,iB;in vec2 iC;out vec2 u;out float k;void main(){u=position.xz*2.;float c=cos(iB.x),s=sin(iB.x);vec2 p=position.xz*vec2(iB.y,iB.z);p=vec2(c*p.x+s*p.y,-s*p.x+c*p.y);k=iA.w;gl_Position=projectionMatrix*viewMatrix*vec4(iA.x+p.x,iA.y+dot(p,iC),iA.z+p.y,1.);}`, fragmentShader: `in vec2 u;in float k;uniform float uK;out vec4 o;void main(){float d=length(u);float a=smoothstep(1.,.0,d);o=vec4(0.,0.,0.,a*a*k*uK);}` });
  return { kind, main, refl, clear, depth, blob, shadow: sh, all: [main, refl, clear, depth, blob] };
}
