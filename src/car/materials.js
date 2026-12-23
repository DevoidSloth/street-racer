import * as THREE from 'three';
import { NOISE } from '../render/glsl.js';
import { liveryTexture } from './livery.js';

const HEAD = /* glsl */`
uniform mat3 normalMatrix;
varying vec3 vP;varying vec3 vNo;varying float vAO;
uniform samplerCube uProbe;uniform sampler2D uLightMap;uniform float uTime,uCitySize,uFogDensity,uDirt,uWetCar,uSpeed,uDetail,uWB,uRad,uStripe,uFinish,uProbeMix;uniform vec3 uFogColor,uDirtTint,uPearl;uniform vec4 uGlow;uniform float uReal,uSnow,uLivOn,uSpin,uLamps;uniform vec4 uSig;uniform vec4 uBox;uniform sampler2D uLiv;varying vec3 vWp;
` + NOISE + /* glsl */`
// ---- 3D cellular specks: every fleck is a little sphere cut by the bodywork, so there are no UV seams
vec3 specks(vec3 p,float s,float dens){vec3 q=p*s,i=floor(q-.5);float h=0.,id=0.,best=9.;for(int z=0;z<2;z++)for(int y=0;y<2;y++)for(int x=0;x<2;x++){vec3 c=i+vec3(x,y,z);vec3 k=h33(c);if(h31(c+17.)>dens)continue;vec3 d=q-(c+.25+k*.5);float r=.10+.34*k.x*k.x;float v=1.-dot(d,d)/(r*r);if(v>h){h=v;id=k.y;}}return vec3(h,id,0.);}
// droplet field; returns gradient xyz and coverage
vec4 beads(vec3 p,vec3 n,float s,float dens,float t){vec3 q=p*s,i=floor(q-.5);vec4 o=vec4(0.);for(int z=0;z<2;z++)for(int y=0;y<2;y++)for(int x=0;x<2;x++){vec3 c=i+vec3(x,y,z);vec3 k=h33(c+3.);float life=fract(t*(.05+.09*k.z)+k.x*7.);if(k.y>dens)continue;vec3 d=q-(c+.28+k*.44);float r=(.16+.26*k.z)*smoothstep(0.,.12,life)*smoothstep(1.,.86,life);float l=dot(d,d)/(r*r+1e-4);if(l<1.){d-=n*dot(d,n);o=vec4(d/(r+1e-3)*sqrt(l)*1.0,1.-l);}}return o;}
vec4 rivulet(vec3 p,vec3 n,float t){vec2 u=abs(n.y)>.6?p.zx:vec2(p.x,p.y);bool side=abs(n.y)<=.6;float sc=side?26.:22.;float col=floor(u.x*sc);float r=h11(col+(side?3.:91.));if(r<.72)return vec4(0.);float x=fract(u.x*sc)-.5+(vn2(vec2(col,u.y*14.))-.5)*.5;float y=u.y*(side?1.:1.)*2.2+t*(.18+.3*r)*(side?1.:uSpeed*2.+.05);float head=fract(y+r*9.);float w=.16*smoothstep(0.,.9,head);float m=smoothstep(w,w*.2,abs(x))*smoothstep(.0,.6,head)*step(head,.93);return vec4(side?vec3(x/w,0.,0.):vec3(0.,0.,x/w),m);}
struct Surf{float snow;float dirt;float dust;float wet;vec3 col;float h;vec3 bump;};
float splashMask(){
  float m=0.;for(int s=-1;s<=1;s+=2){float ax=float(s)*uWB*.5;float dx=ax-vP.x,dy=vP.y-uRad*.7;float back=smoothstep(-.32,.16,dx)*exp(-max(dx,0.)*1.9);float up=exp(-max(dy,0.)*(2.7+max(dx,0.)*1.4));m=max(m,back*up);}
  float low=exp(-max(vP.y-.13,0.)*4.2);float tail=smoothstep(-.35,-.95,vNo.x)*exp(-max(vP.y-.3,0.)*1.5)*.9;float nose=smoothstep(.3,.9,vNo.x)*exp(-max(vP.y-.15,0.)*2.7)*.75;return clamp(max(max(m*1.15,low*.85),max(tail,nose)),0.,1.);}
Surf dirtSurf(float px){
  Surf s;s.snow=0.;float mask=splashMask();float n1=fbm3(vP*3.1),n2=fbm3(vP*17.+4.);float D=uDirt;
  // fine film: dust bound to the panel, heavier low down, in creases and on the tail
  float crease=1.-vAO;float film=clamp(D*(.22+mask*1.05+crease*.75+.15*max(vNo.y,0.))*(.35+n1*1.25)*(.7+.6*n2),0.,1.);
  // run-off streaks washed down the doors
  float st=vn2(vec2(vP.x*46.,vP.y*2.6))*.6+vn2(vec2(vP.x*140.,vP.y*5.))*.4;film*=mix(1.,.45+st*1.1,smoothstep(.5,.0,abs(vNo.y)));
  // directional splatter: cells stretched along the airflow
  float dens=clamp(D*(mask*1.35+.10)*(.35+1.3*n1),0.,.93);
  vec3 wv=vec3(vn3(vP*120.),vn3(vP*120.+31.),vn3(vP*120.+57.))-.5;vec3 sp=vec3(vP.x*.70+vP.y*.18,vP.y,vP.z)+wv*.011+(vec3(vn3(vP*420.),vn3(vP*420.+9.),0.)-.5)*.0028;float h=0.,k=0.;vec3 q;
  float f1=smoothstep(.012,.004,px),f2=smoothstep(.0050,.0016,px),f3=smoothstep(.0022,.0007,px);
  if(D>.005){float cl=smoothstep(.45,.8,vn3(vP*vec3(5.,9.,9.)+2.))*mask*mask;q=specks(sp+1.7,44.,dens*.30*cl);h=max(h,q.x*.8);k=max(k,smoothstep(0.,.30,q.x)*.8);
   if(f1>.0){q=specks(sp,120.,dens*(.12+.6*cl));h=max(h,q.x*.45*f1);k=max(k,smoothstep(0.,.30,q.x)*f1*.7);}
   if(f2>.0&&uDetail>.4){q=specks(sp*1.03,230.,clamp(dens*(.25+.7*cl)+D*.03,0.,.9));h=max(h,q.x*.32*f2);k=max(k,smoothstep(0.,.35,q.x)*f2*.85);}
   if(f3>.0&&uDetail>.8){q=specks(vP,560.,clamp(dens*.6+D*.08,0.,.9));h=max(h,q.x*.18*f3);k=max(k,smoothstep(0.,.4,q.x)*f3*.6);}
   float cake=smoothstep(.50,.72,mask*D*1.1+(n2-.5)*.55+(n1-.5)*.3);float clod=vn3(vP*vec3(210.,240.,210.));h=max(h,cake*(1.0+1.3*n2*clod+.9*smoothstep(.45,.8,vn3(vP*70.))));k=max(k,cake);
   float ledge=uSnow*smoothstep(.45,.85,vNo.y)*(1.-.75*uSpeed)+uSnow*mask*.35;float sn=smoothstep(.42,.62,ledge*(.55+.75*n1)+(n2-.5)*.34);s.snow=sn;h=max(h,sn*(1.4+.8*n2+.3*clod));k=max(k,sn);
   k=max(k,dens*.12*(1.-f2)*(1.-k));}
  s.dirt=clamp(k,0.,1.);s.dust=film*film*.60;s.h=h;s.col=uDirtTint*mix(.60,1.40,clamp(n2*.7+(1.-s.dirt)*.35,0.,1.));s.col*=mix(1.,.58,uWetCar*smoothstep(.3,.9,s.dirt)*mask);s.col=mix(s.col,vec3(.80,.84,.90),s.snow);s.wet=uWetCar;s.bump=vec3(0.);return s;}
vec3 bumpN(vec3 N,vec3 pos,float h){vec3 dx=dFdx(pos),dy=dFdy(pos);vec3 r1=cross(dy,N),r2=cross(N,dx);float det=dot(dx,r1);vec3 g=sign(det)*(dFdx(h)*r1+dFdy(h)*r2);return normalize(abs(det)*N-g);}
`;
const ENV = /* glsl */`
#ifdef USE_ENVMAP
float rl(float r){return log2(1.+330.*r*r);}
vec3 getIBLIrradiance(const in vec3 normal){vec3 w=inverseTransformDirection(normal,viewMatrix);vec3 c=textureLod(uProbe,vec3(-w.x,w.y,w.z),6.5).rgb;vec3 e=texture(uLightMap,vWp.xz/uCitySize+.5).rgb;return PI*(vec3(.016,.019,.027)*(.6+.4*w.y)+c*.50+e*(.045+.05*max(-w.y,0.)))+uGlow.rgb*uGlow.a*max(-w.y,0.)*1.2;}
vec3 getIBLRadiance(const in vec3 viewDir,const in vec3 normal,const in float roughness){vec3 r=reflect(-viewDir,normal);r=normalize(mix(r,normal,pow4(roughness)));r=inverseTransformDirection(r,viewMatrix);vec3 c=min(textureLod(uProbe,vec3(-r.x,r.y,r.z),rl(roughness)).rgb,vec3(40.));float hor=smoothstep(-.9,-.0,r.y);return c*mix(.55,1.,hor);}
#endif
`;
let blankEnv = null;
export function carEnv(renderer) { if (!blankEnv) { const p = new THREE.PMREMGenerator(renderer), s = new THREE.Scene(); s.background = new THREE.Color(.02, .02, .03); blankEnv = p.fromScene(s).texture; } return blankEnv; }

const FOG = `float fD=length(vWp-cameraPosition);gl_FragColor.rgb=mix(gl_FragColor.rgb,uFogColor+texture(uLightMap,vWp.xz/uCitySize+.5).rgb*.10,1.-exp(-pow(fD*uFogDensity,2.)));`;

function patch(mat, kind, u) {
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nvarying vec3 vP;varying vec3 vNo;varying float vAO;varying vec3 vWp;varying vec3 vVo;\n${kind.ao ? 'attribute vec4 aAO;uniform vec4 uPop;' : ''}${kind.t === 'blur' ? 'attribute float cov;varying float vCov;' : ''}${kind.v ? 'attribute vec4 aCol,aMat;varying vec4 vCol,vMat;' : ''}${kind.t === 'tyre' ? 'uniform float uRad;' : ''}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${kind.ao ? 'if(aAO.w>.5&&uPop.w>.0){float a_=-uPop.z*uPop.w,c_=cos(a_),s_=sin(a_);vec2 q_=position.xy-uPop.xy;transformed.xy=uPop.xy+vec2(c_*q_.x-s_*q_.y,s_*q_.x+c_*q_.y)-vec2(.0,.11*uPop.w*uPop.w);}' : ''}vP=position;vNo=normal;${kind.t === 'tyre' ? `{vec3 c_=modelMatrix[3].xyz,d_=mat3(modelMatrix)*transformed;float g_=-(uRad-.007);float lo_=smoothstep(-.55*uRad,-uRad,d_.y);vec3 a_=normalize(mat3(modelMatrix)*vec3(0.,0.,1.));float s_=sign(dot(d_,a_));float m_=length(position.xy)/uRad;vec3 k_=a_*s_*.0075*lo_*smoothstep(.70,.82,m_)*smoothstep(1.,.92,m_)*step(.05,abs(position.z));if(d_.y<g_)k_.y+=g_-d_.y;transformed+=k_*mat3(modelMatrix);}` : ''}vAO=${kind.ao ? 'aAO.r' : '1.'};vWp=(modelMatrix*vec4(position,1.)).xyz;${kind.t === 'lamp' ? 'vVo=(inverse(modelMatrix)*vec4(cameraPosition,1.)).xyz-position;' : ''}${kind.t === 'blur' ? 'vCov=cov;' : ''}${kind.v ? 'vCol=vec4(aCol.rgb*aCol.rgb,aCol.a);vMat=aMat;' : ''}`);
    let f = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vVo;' + (kind.t === 'blur' ? 'varying float vCov;' : '') + (kind.v ? 'varying vec4 vCol,vMat;uniform vec3 uRimC;uniform float uHeat;\n#define FL (vMat.w*31.875)\n#define IS(n) (abs(FL-float(n))<.5)\n' : '') + '\n' + HEAD).replace('#include <envmap_physical_pars_fragment>', ENV);
    const px = `float pxs=length(fwidth(vP));`;
    if (kind.t === 'paint') f = f
      .replace('#include <color_fragment>', `${px}Surf S=dirtSurf(pxs);
        float vinyl=0.;vec3 vdir=normalize(vViewPosition);float ndv=saturate(dot(normalize(vNormal),vdir));
        if(uFinish>3.5&&uFinish<4.5){float dp=1./max(ndv,.22);diffuseColor.rgb=pow(max(diffuseColor.rgb,vec3(.0015)),vec3(.62+.34*dp))*1.35;}
        if(uFinish>4.5&&uFinish<5.5){vec2 w=(abs(vNo.y)>.6?vP.xz:abs(vNo.x)>.7?vP.zy:vP.xy)*190.;vec2 q=floor(w);float tw=mod(q.x+q.y,4.);float warp=step(tw,1.5);vec2 f=fract(w)-.5;float ff=smoothstep(.0045,.0012,pxs);float g=warp>.5?1.-abs(f.x)*1.3:1.-abs(f.y)*1.3;diffuseColor.rgb=mix(vec3(.026),vec3(.010)+mix(vec3(.050),vec3(.018),warp)*g*g,ff)+diffuseColor.rgb*.03;}
        if(uStripe>.5&&uLivOn<.5){float az=abs(vP.z);float k=smoothstep(.09,.0925,az)*smoothstep(.27,.2675,az)*step(.35,vNo.y+.25*step(.6,abs(vNo.x)));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.012),k);vinyl=k;}
        if(uLivOn>.5){vec3 an=abs(vNo);float u_=clamp((vP.x-uBox.x)/uBox.y,0.,1.);float v_=clamp(vP.y/uBox.z,0.,1.);bool top=an.y>an.z*1.05;vec2 q=top?vec2(u_,.5*clamp((vP.z+uBox.w)/(2.*uBox.w),0.,1.)):vP.z>0.?vec2(u_,.5+.25*v_):vec2(u_,.75+.25*v_);vec4 L=textureGrad(uLiv,q,vec2(dFdx(u_),top?.5*dFdx(vP.z)/(2.*uBox.w):.25*dFdx(v_)),vec2(dFdy(u_),top?.5*dFdy(vP.z)/(2.*uBox.w):.25*dFdy(v_)));float fm=smoothstep(.93,.80,an.x);L.a*=fm;diffuseColor.rgb=mix(diffuseColor.rgb,L.rgb/max(L.a/max(fm,.001),.004),L.a);vinyl=max(vinyl,L.a);}
        vec3 base0=diffuseColor.rgb;float clean=1.-max(S.dirt,S.dust*.9);
        float nose=smoothstep(.35,.85,vNo.x)*smoothstep(1.05,.45,vP.y)*(.4+.6*clean);vec3 chp=uDetail>.4?specks(vP+5.,110.,.10*nose):vec3(0.);float chip=smoothstep(.45,.62,chp.x)*smoothstep(.0030,.0010,pxs);diffuseColor.rgb=mix(diffuseColor.rgb,chp.y>.6?vec3(.36,.36,.34):vec3(.018),chip);clean*=1.-chip;
        diffuseColor.rgb=mix(diffuseColor.rgb,S.col*1.05,S.dust);diffuseColor.rgb=mix(diffuseColor.rgb,S.col,S.dirt);`)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor=mix(roughness,.93,max(S.dirt,S.dust*.8));`)
      .replace('#include <metalnessmap_fragment>', `float metalnessFactor=metalness*clean*clean*(1.-.85*vinyl);`)
      .replace('#include <normal_fragment_maps>', `
        vec3 baseN=normal;
        if(((uFinish>.5&&uFinish<1.5)||(uFinish>3.5&&uFinish<4.5)||uFinish>5.5)&&uDetail>.4){float ff=smoothstep(.0030,.0005,pxs);vec3 fk=mix(h33(floor(vP*3600.)),h33(floor(vP.yzx*5200.)),smoothstep(.0006,.0002,pxs))-.5;normal=normalize(normal+fk*(1.-vinyl)*mix(uFinish>3.5?.24:.13,.06,smoothstep(.0004,.00012,pxs))*ff*clean);roughnessFactor=mix(roughnessFactor,roughnessFactor*.75,ff);}
        normal=bumpN(normal,-vViewPosition,S.h*.0017*(1.-smoothstep(.0045,.009,pxs)));`)
      .replace('#include <clearcoat_normal_fragment_begin>', `vec3 clearcoatNormal=baseN;
        {float op=smoothstep(.004,.0010,pxs);vec3 o=vec3(vn3(vP*85.),vn3(vP*85.+9.),vn3(vP*85.+21.))-.5;clearcoatNormal=normalize(clearcoatNormal+o*.0022*op);
        if(uDetail>.8){float sf=smoothstep(.0009,.0003,pxs)*.8*clean;if(sf>.01){vec3 q=vP*9.;vec3 ic=floor(q),r3=h33(ic)-.5;vec3 d3=q-ic-.5-r3*.6;float ring=length(d3)*150.;float arc_=h11(floor(ring)+ic.x*7.+ic.y*3.);float ln=smoothstep(.5,.0,abs(fract(ring)-.5))*step(.72,arc_);clearcoatNormal=normalize(clearcoatNormal+normalMatrix*normalize(d3+1e-4)*ln*.012*sf);}}}
        if(uWetCar>.01){float bf=smoothstep(.0045,.0012,pxs);vec3 oN=normalize(vNo);vec4 b=vec4(0.);if(bf>0.){b=beads(vP,oN,85.,.62*uWetCar,uTime);vec4 b2=beads(vP+3.,oN,170.,.55*uWetCar,uTime*.7);if(b2.w>b.w)b=b2;}vec4 rv=rivulet(vP,oN,uTime);vec3 g=b.xyz*bf*1.1*step(.01,b.w)+rv.xyz*rv.w*.55*smoothstep(.012,.003,pxs);clearcoatNormal=normalize(clearcoatNormal+normalMatrix*g*.9);diffuseColor.rgb*=1.-.35*max(b.w*bf,rv.w*.6)*S.dust;}`)
      .replace('#include <clearcoat_normal_fragment_maps>', '')
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>\nmaterial.clearcoat*=clean*(uFinish>1.5&&uFinish<2.5?1.:mix(1.,.8,vinyl));material.clearcoatRoughness=clamp(material.clearcoatRoughness+S.dust*.45,.012,1.);
        if(uFinish>5.5){float c=pow(1.-saturate(dot(normal,normalize(vViewPosition))),1.15);material.specularColor=mix(material.specularColor,material.specularColor*.35+uPearl*(.25+.75*c),clean*smoothstep(.05,.9,c));material.diffuseColor=mix(material.diffuseColor,uPearl*.35,clean*c*.5);}
        else if(uFinish>2.5&&uFinish<3.5){float c=pow(1.-saturate(dot(normal,normalize(vViewPosition))),1.4);material.specularColor*=mix(vec3(1.),.6+.4*cos(6.283*(c*1.1+vec3(0.,.33,.67))),.8*clean);}`);
    else if (kind.t === 'glass') f = f
      .replace('#include <color_fragment>', `diffuseColor=vec4(vCol.rgb,vMat.z);${px}Surf S=dirtSurf(pxs);float wipe=1.;if(vNo.x>.2){float a=smoothstep(.95,.80,length(vec2((vP.y-.86)*1.25,vP.z+.36)));float b=smoothstep(.80,.68,length(vec2((vP.y-.86)*1.25,vP.z-.22)));wipe=1.-max(a,b)*.9;}float gd=clamp(max(S.dirt*.9,S.dust*.8)*wipe,0.,1.);diffuseColor.rgb=mix(diffuseColor.rgb,S.col,gd);diffuseColor.a=mix(diffuseColor.a,1.,gd*.85);`)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor=mix(vMat.x,.9,gd);`)
      .replace('#include <normal_fragment_maps>', `if(IS(21)){vec2 g=fract(vP.zy*260.)-.5;normal=normalize(normal+normalMatrix*vec3(0.,g.y,g.x)*.5*smoothstep(.003,.0008,pxs));}if(uWetCar>.01){float bf=smoothstep(.006,.0015,pxs);vec3 oN=normalize(vNo);vec4 b=beads(vP,oN,75.,.7*uWetCar,uTime);vec4 b2=beads(vP+3.,oN,150.,.6*uWetCar,uTime*.7);if(b2.w>b.w)b=b2;vec4 rv=rivulet(vP,oN,uTime);normal=normalize(normal+normalMatrix*(b.xyz*bf*1.2*step(.01,b.w)+rv.xyz*rv.w*.6*smoothstep(.012,.003,pxs)));}`);
    if (kind.t === 'glass') f = f.replace('#include <emissivemap_fragment>', `totalEmissiveRadiance=IS(22)?vec3(1.,.012,.02)*(uLamps*.05+uSig.x*.9):IS(23)?vec3(1.,.26,.01)*(vP.x>0.?uLamps*.05:0.)+vec3(1.,.26,.01)*mix(uSig.z,uSig.w,vP.z>0.?1.:0.)*.9:vec3(0.);`);
    if (kind.t === 'tyre') f = f
      .replace('#include <color_fragment>', `${px}float r_=length(vP.xy)/uRad;float n_=fbm3(vP*26.);float mud=uDirt*smoothstep(.45,.75,n_+uDirt*.35)*.85;float side=smoothstep(.6,.9,abs(vNo.z));float an_=atan(vP.y,vP.x);float ribs=side*(smoothstep(.35,.5,abs(fract(r_*46.)-.5))*.35)*smoothstep(.006,.002,pxs)*step(r_,.955)*step(.90,r_);float scuff=(1.-side)*smoothstep(.3,.7,vn2(vec2(an_*60.,vP.z*30.)))*.5+smoothstep(.93,.99,r_)*side*.5*vn2(vec2(an_*90.,r_*40.));diffuseColor.rgb*=1.+scuff*1.6-ribs;diffuseColor.rgb=mix(diffuseColor.rgb*(1.+.5*n_),mix(uDirtTint*.42,vec3(.62,.66,.72),uSnow*.55),mud*(r_>.9?.75:.55));`)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor=mix(mix(mix(roughness,.62,side*.8),.36,uWetCar*.75*(.6+.4*n_)),.95,mud);`);
    else if (kind.t === 'whl') f = f
      .replace('#include <color_fragment>', `diffuseColor.rgb=vCol.rgb*((IS(2)||IS(3))?uRimC:vec3(1.));${px}float n_=fbm3(vP*30.);vec3 q_=specks(vP,150.,uDirt*.7);float bd=clamp(uDirt*(.35+n_)*(1.2-length(vP.xy)*2.2)+q_.x*uDirt*.8,0.,.92)*vMat.z;diffuseColor.rgb=mix(diffuseColor.rgb,mix(uDirtTint*.20,vec3(.012,.011,.011),.65),bd);
        if(IS(3)&&uSpin>.001){float dith=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));diffuseColor.a=clamp((1.-uSpin*.80)*1.35-.175+(dith-.5)*.35*step(.02,uSpin),0.,1.);if(diffuseColor.a<.02)discard;}`)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor=mix(vMat.x,.9,bd);if(IS(4)){float gr=vn2(vec2(length(vP.xy)*2600.,3.));roughnessFactor+=(gr-.5)*.16;}`)
      .replace('#include <metalnessmap_fragment>', `float metalnessFactor=vMat.y*(1.-bd);`)
      .replace('#include <emissivemap_fragment>', `totalEmissiveRadiance=IS(4)?vec3(1.,.22,.03)*uHeat:vec3(0.);`)
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>\nmaterial.clearcoat*=vCol.a*(1.-bd);`);
    else if (kind.t === 'multi') f = f
      .replace('#include <color_fragment>', `diffuseColor.rgb=vCol.rgb;${px}Surf S=dirtSurf(pxs);float gd=max(S.dirt,S.dust)*vMat.z;
        if(IS(6)){float d=vP.x-uBox.x;vec3 h=mix(vec3(.95,.72,.38),vec3(.62,.30,.52),smoothstep(-.01,.022,d));h=mix(h,vec3(.24,.36,.78),smoothstep(.018,.050,d));h=mix(h,vec3(1.),smoothstep(.055,.13,d));diffuseColor.rgb*=h;}
        if(IS(1)){vec2 w=(abs(vNo.y)>.6?vP.xz:abs(vNo.x)>.7?vP.zy:vP.xy)*190.;vec2 q=floor(w);float warp=step(mod(q.x+q.y,4.),1.5);vec2 fw=fract(w)-.5;float g=warp>.5?1.-abs(fw.x)*1.3:1.-abs(fw.y)*1.3;diffuseColor.rgb*=mix(1.,mix(2.4,.7,warp)*g*g,smoothstep(.0045,.0012,pxs));}
        diffuseColor.rgb=mix(diffuseColor.rgb,S.col,gd);`)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor=mix(vMat.x,.95,gd);`)
      .replace('#include <metalnessmap_fragment>', `float metalnessFactor=vMat.y*(1.-gd);`)
      .replace('#include <normal_fragment_maps>', `normal=bumpN(normal,-vViewPosition,S.h*.0014*step(.01,vMat.z)*(1.-smoothstep(.0045,.009,pxs)));`)
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>\nmaterial.clearcoat*=vCol.a*(1.-gd);if(IS(7))material.specularColor*=.55;`);
    else if (kind.t === 'lamp') f = f   // fluted lens over reflector cups and LEDs; the cups sit behind the skin by parallax.  uReal: the car brings modelled internals
      .replace('#include <color_fragment>', `diffuseColor.rgb=vCol.rgb;${px}Surf S=dirtSurf(pxs);float gd=max(S.dirt*.9,S.dust*.55);vec3 vo=normalize(vVo);vec3 an=abs(vNo);bool sd=an.z>an.x*1.3;vec2 s0=sd?vP.xy:vP.zy;vec2 vd=sd?vo.xy/max(abs(vo.z),.35):vo.zy/max(abs(vo.x),.35);vec2 deep=s0-vd*.016;float ndv=saturate(dot(normalize(vNormal),normalize(vViewPosition)));
        vec2 cell=vec2(IS(9)?70.:IS(12)?90.:46.);vec2 cg=fract(deep*cell)-.5;float cup=dot(cg,cg);vec2 lg=fract(deep*cell*2.)-.5;float led=exp(-dot(lg,lg)*34.);float aa=smoothstep(.010,.003,pxs);float flute=.5+.5*sin(s0.x*820.);float fa=smoothstep(.0016,.0005,pxs);
        vec2 pg=abs(fract(deep*vec2(210.))-.5);float prism=mix(.55+.9*max(pg.x,pg.y),1.,smoothstep(.0006,.0022,pxs));
        float bowl=mix(.62,.28+.95*smoothstep(.36,.02,cup),aa);float glow=mix(bowl,(.10+1.5*pow(ndv,3.))*prism,uReal);diffuseColor.rgb*=mix(bowl*mix(1.,.8+.4*flute,fa),.35+.8*prism*ndv,uReal);diffuseColor.rgb=mix(diffuseColor.rgb,S.col,gd);led*=mix(1.,.55*aa,uReal);bowl=glow;`)
      .replace('#include <normal_fragment_maps>', `normal=normalize(normal+normalMatrix*vec3(0.,0.,cos(s0.x*820.))*.10*fa*(1.-uReal)*(1.-gd));`)
      .replace('#include <emissivemap_fragment>', `{float sideS=vP.z>0.?1.:0.;vec3 e=IS(10)?vec3(1.,.30,.01):IS(11)?vec3(1.,.97,.92):vec3(1.,.012,.02);float run=IS(8)?uLamps*(.42*bowl+led*1.5)+uSig.x*(5.*bowl+led*9.):IS(9)?uSig.x*(6.*bowl+led*12.)+uLamps*.05*bowl:IS(11)?uSig.y*(5.*bowl+led*6.):IS(12)?0.:(vP.x>0.?uLamps*.30*bowl:0.)+mix(uSig.z,uSig.w,sideS)*(4.5*bowl+led*7.);totalEmissiveRadiance=e*run*(1.-gd*.75);}`)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor=mix(vMat.x,.9,gd);`).replace('#include <metalnessmap_fragment>', `float metalnessFactor=vMat.y*uReal*(1.-gd);`);
    else if (kind.t === 'glow') f = f.replace('#include <color_fragment>', `diffuseColor.rgb=vCol.rgb;`).replace('#include <roughnessmap_fragment>', `float roughnessFactor=vMat.x;`).replace('#include <metalnessmap_fragment>', `float metalnessFactor=vMat.y;`)
      .replace('#include <emissivemap_fragment>', `{float c=pow(saturate(dot(normalize(vNormal),normalize(vViewPosition))),1.5);vec3 e=IS(16)?vec3(.80,.91,1.)*7.:IS(14)?vec3(1.,.95,.86)*20.:IS(15)?vec3(1.,.93,.82)*2.:IS(17)?vec3(.12,.55,1.)*2.2:vec3(1.,.95,.86)*5.;totalEmissiveRadiance=IS(17)?e:e*(uLamps*(.35+1.5*c)+.02);}`);
    else if (kind.t === 'blur') f = f.replace('#include <color_fragment>', `diffuseColor.a*=(1.-pow(1.-clamp(vCov,0.,1.),1.8))*smoothstep(.1,.75,uSpin)*.94;`);
    f = f.replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\n#ifdef USE_CLEARCOAT\nclearcoatRadiance*=1.25;\n#endif');
    if (kind.t === 'glass') f = f.replace('#include <opaque_fragment>', `{vec3 sp=totalSpecular*1.15;float m=max(sp.r,max(sp.g,sp.b));float a=clamp(diffuseColor.a+m*(1.-diffuseColor.a),0.,1.);outgoingLight=(totalDiffuse*diffuseColor.a+sp)/max(a,.02);diffuseColor.a=a;}\n#include <opaque_fragment>`);
    f = f.replace('#include <opaque_fragment>', `outgoingLight*=mix(1.,vAO*vAO*.8+.2,${kind.ao ? '1.' : '0.'});${['plain', 'lamp', 'glow'].includes(kind.t) ? '' : '{float mL=max(outgoingLight.r,max(outgoingLight.g,outgoingLight.b));outgoingLight*=mL>1.5?(1.5+(mL-1.5)/(1.+(mL-1.5)*.22))/mL:1.;}'}\n#include <opaque_fragment>\n${FOG}`).replace('#include <fog_fragment>', '');
    s.fragmentShader = f;
  };
  const key = JSON.stringify(kind); mat.customProgramCacheKey = () => key; return mat;
}
function plateTex(txt) { const c = document.createElement('canvas'); c.width = 512; c.height = 208; const g = c.getContext('2d'); g.fillStyle = '#dfe3dc'; g.fillRect(0, 0, 512, 208); g.strokeStyle = '#0c3b2e'; g.lineWidth = 7; g.strokeRect(10, 10, 492, 188); g.fillStyle = '#0c3b2e'; g.textAlign = 'center'; g.font = '600 46px "Hiragino Sans",sans-serif'; g.fillText(txt[0], 256, 66); g.font = '700 112px "DIN Alternate","Helvetica Neue",sans-serif'; g.fillText(txt[1], 270, 172); g.font = '600 46px "Hiragino Sans"'; g.fillText('ね', 52, 150); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }

export const FINISHES = ['gloss', 'metallic', 'matte', 'chrome', 'candy', 'carbon', 'pearl'];
//                 metal rough coat coatRough
const FIN = [[.0, .55, 1, .014], [.90, .30, 1, .010], [.12, .60, .10, .5], [1, .11, 1, .02], [.92, .26, 1, .018], [.0, .38, 1, .03], [.38, .36, 1, .02]];
export function carMaterials(renderer, U, meta, look, plate = meta.plate ?? ['NEO 330', '86-27']) {
  const env = carEnv(renderer), L = meta.xF-meta.xR, V4 = (x, y, z, w) => ({ value: new THREE.Vector4(x, y, z, w) });
  const u = { uProbe: U.uProbe, uLightMap: U.uLightMap, uTime: U.uTime, uCitySize: U.uCitySize, uFogColor: U.uFogColor, uFogDensity: U.uFogDensity, uDirt: { value: .4 }, uWetCar: U.uWetCar, uSpeed: { value: 0 }, uDetail: { value: 1 }, uWB: { value: meta.wb }, uRad: { value: meta.R }, uStripe: { value: meta.stripe ? 1 : 0 }, uFinish: { value: 1 }, uProbeMix: { value: 1 }, uGlow: V4(0, 0, 0, 0),
    uSnow: U.uSnow ?? { value: 0 }, uDirtTint: U.uDirtTint ?? { value: new THREE.Color(.240, .195, .147) }, uPearl: { value: new THREE.Color(.3, .5, 1) }, uLamps: { value: 1 }, uSig: V4(0, 0, 0, 0) /* brake, reverse, left, right */, uReal: { value: meta.hero ? 1 : 0 }, uPop: V4(...(meta.pop ?? [0, 0, 0]), 0), uRimC: { value: new THREE.Color() }, uHeat: { value: 0 }, uLivOn: { value: 0 }, uLiv: { value: null }, uBox: V4(meta.xR, L, meta.h, meta.halfW) };
  const uf = { ...u, uSpin: { value: 0 } }, ur = { ...u, uSpin: { value: 0 }, uRad: { value: meta.Rr ?? meta.R } }; uf.uRad = u.uRad;
  const P = (o, k, uu = u) => patch(new THREE.MeshPhysicalMaterial({ envMap: env, ...o }), k, uu), C = (r, g, b) => new THREE.Color(r, g, b), H = (k, d) => meta.col?.[k] ? new THREE.Color(meta.col[k]) : d;
  const v = 1, ao = 1, whl = uu => P({ side: THREE.DoubleSide, clearcoat: 1, clearcoatRoughness: .08, alphaToCoverage: true }, { t: 'whl', v }, uu), tyre = uu => P({ color: C(.016, .016, .017), roughness: .88 }, { t: 'tyre' }, uu), blur = uu => P({ roughness: .5, metalness: .8, transparent: true, depthWrite: false, side: THREE.DoubleSide }, { t: 'blur' }, uu);
  const M = {
    paint: P({ clearcoat: 1, clearcoatRoughness: .01 }, { t: 'paint', ao }), multi: P({ clearcoat: 1, clearcoatRoughness: .045 }, { t: 'multi', ao, v }), lamp: P({ clearcoat: 1, clearcoatRoughness: .02 }, { t: 'lamp', ao, v }), glow: P({}, { t: 'glow', ao, v }),
    alpha: P({ transparent: true, ior: 1.55, depthWrite: false }, { t: 'glass', ao, v }), plate: P({ map: plateTex(Array.isArray(plate) ? plate : ['NEO 330', plate]), roughness: .4 }, { t: 'plain', ao }), whl: whl(uf), tyre: tyre(uf), blur: blur(uf),
  };
  const R = { whl: whl(ur), tyre: tyre(ur), blur: blur(ur) };   // rear wheels spin at their own rate
  let liv = null, key = '';
  const api = { M, R, u, spin: [uf.uSpin, ur.uSpin], setLook(l) {
    const p = M.paint; p.color.set(l.paint).multiplyScalar(l.finish === 0 ? .78 : l.finish === 1 ? .72 : 1); p.color.g += Math.max(0, p.color.b-p.color.r-p.color.g)*.12; u.uFinish.value = l.finish; if (meta.panda && l.paint === meta.paint) p.color.setRGB(.80, .80, .78);
    [p.metalness, p.roughness, p.clearcoat, p.clearcoatRoughness] = FIN[l.finish] ?? FIN[1];
    { const h = {}; p.color.getHSL(h); u.uPearl.value.setHSL((h.h+(h.s < .15 ? .58 : .30)) % 1, .9, .55); }
    u.uRimC.value.set(l.rim).multiplyScalar(1.1); for (const m of [M.blur, R.blur]) m.color.copy(u.uRimC.value); u.uDirt.value = l.dirt ?? .4;
    if (l.glow) { const c = new THREE.Color(l.glow); u.uGlow.value.set(c.r, c.g, c.b, .9); } else u.uGlow.value.set(0, 0, 0, 0);
    const n = l.livery | 0, k = n ? n+l.paint : ''; if (k !== key) { key = k; liv?.dispose(); liv = n ? liveryTexture(n, meta, l.paint, renderer) : null; u.uLiv.value = liv; u.uLivOn.value = liv ? 1 : 0; }
  }, dispose() { liv?.dispose(); for (const m of [...Object.values(M), ...Object.values(R)]) { m.map?.dispose(); m.dispose(); } } };
  api.setLook(look); return api;
}
