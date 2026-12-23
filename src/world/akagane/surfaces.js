import { GROW } from './common.js';
import { FETCH } from './batch.js';
// Terrain and solid (walls, rails, buildings, trunks) shading
export const PALETTE = /* glsl */`
vec3 fallCol(float hue,float gold){vec3 r=mix(vec3(.26,.020,.012),vec3(.62,.14,.022),hue);vec3 g=mix(vec3(.50,.21,.022),vec3(.66,.40,.055),hue);return mix(r,g,gold);}
`;
const TEX = /* glsl */`
uniform mediump sampler2DArray uSurfC,uSurfN;uniform samplerCube uProbe;
const float SZ[22]=float[22](2.,1.5,4.,2.4,3.,1.6,1.,1.2,2.,1.,1.4,1.8,1.,1.6,1.6,1.,2.3,4.,1.8,1.6,1.4,3.);
// how many pattern cells a tile holds: offsets snap to them so courses and joints stay continuous
const vec2 QU[22]=vec2[22](vec2(64.),vec2(64.),vec2(64.),vec2(5.),vec2(64.),vec2(8.,64.),vec2(64.),vec2(64.),vec2(64.),vec2(64.),vec2(64.),vec2(3.),vec2(64.),vec2(64.),vec2(64.,12.),vec2(64.),vec2(64.),vec2(2.,5.),vec2(64.),vec2(4.),vec2(64.),vec2(64.));
vec2 qo(float i,int L){return floor(fract(vec2(i*.6180,i*.7548)+.13)*QU[L])/QU[L];}
// two differently shifted copies, crossfaded by a slow noise: no visible tile at any distance
void smp(vec2 uv,int L,vec2 m,out vec4 c,out vec4 n){vec2 a=dFdx(uv),b=dFdy(uv);float k=vn2(m*.31+float(L)*7.)*9.+vn2(m*1.7)*.35,i=floor(k),f=smoothstep(.38,.62,k-i);vec3 p=vec3(uv+qo(i,L),float(L)),q=vec3(uv+qo(i+1.,L),float(L));
 if(f<.01){c=textureGrad(uSurfC,p,a,b);n=textureGrad(uSurfN,p,a,b);}else if(f>.99){c=textureGrad(uSurfC,q,a,b);n=textureGrad(uSurfN,q,a,b);}else{c=mix(textureGrad(uSurfC,p,a,b),textureGrad(uSurfC,q,a,b),f);n=mix(textureGrad(uSurfN,p,a,b),textureGrad(uSurfN,q,a,b),f);}}
vec3 probe(vec3 r,float ro){return min(textureLod(uProbe,vec3(-r.x,r.y,r.z),log2(1.+330.*ro*ro)).rgb,vec3(12.));}
mat3 frame(vec3 N,vec3 p,vec2 uv){vec3 a=dFdx(p),b=dFdy(p);vec2 c=dFdx(uv),d=dFdy(uv);vec3 q=cross(b,N),r=cross(N,a);vec3 T=q*c.x+r*d.x,B=q*c.y+r*d.y;float m=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-12));return mat3(T*m,B*m,N);}
vec3 dec(vec4 t,float k){vec3 n=vec3((t.r*2.-1.)*k,-(t.g*2.-1.)*k,1.);return normalize(n);}
`;
export const PLAIN_VS = /* glsl */`in vec4 color;out vec3 vN;out vec4 vC;void main(){vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vN=normal;vC=color;shadowCoords(w,normal);gl_Position=projectionMatrix*viewMatrix*w;}`;
export const TERRAIN_FS = `precision mediump sampler2DArray;` + TEX + PALETTE + /* glsl */`
in vec3 vN;in vec4 vC;uniform sampler2D uLitC,uLitN;
void main(){
  vec3 N=normalize(vN),V=normalize(cameraPosition-vW);float dist=length(cameraPosition-vW);vec2 p=vW.xz;vec4 sm=sunMap(p);float inmap=step(max(abs(p.x),abs(p.y)),594.);
  float cov=mix(.7,sm.y,inmap),gold=mix(vn2(p*.02),sm.w,inmap);float n1=fbm2(p*.07),n2=fbm2(p*.41+5.),n3=vn2(p*2.3);
  // soil -> moss -> rock on the steeps
  vec4 s0,s0n,s1,s1n;smp(p/2.,0,p,s0,s0n);smp(p/1.5,1,p,s1,s1n);
  vec4 s2,s2n;smp(p/3.,21,p+31.,s2,s2n);float fl=smoothstep(.42,.60,n1*.7+n3*.3);s0=mix(s0,s2,fl);s0n=mix(s0n,s2n,fl);
  float mossy=smoothstep(.40,.62,n1*.55+n2*.45+(vC.r-.35)*.45+(s1.a-.5)*.22);
  vec3 al=mix(s0.rgb,s1.rgb,mossy);vec4 nt=mix(s0n,s1n,mossy);vec3 dn=vec3((nt.r*2.-1.),0.,(nt.g*2.-1.));float ao=nt.b,ro=.9;
  float steep=1.-N.y;float rk=smoothstep(.20,.34,steep+(n2-.5)*.22+(n1-.5)*.12);
  if(rk>.01){vec2 u=abs(N.x)>abs(N.z)?vW.zy:vW.xy;vec4 r,rn;smp(u/4.,2,u,r,rn);vec4 r2=texture(uSurfC,vec3(u.yx/11.3+.3,2.));float mo=smoothstep(.45,.75,N.y+n2*.5-.15);vec3 rc=mix(r.rgb*(.55+.9*r2.a),s1.rgb,mo*.8);al=mix(al,rc,rk);dn=mix(dn,abs(N.x)>abs(N.z)?vec3(0.,-(rn.g*2.-1.),(rn.r*2.-1.)):vec3((rn.r*2.-1.),-(rn.g*2.-1.),0.),rk);ao=mix(ao,rn.b*(.6+.5*r2.a),rk);}
  // fallen leaves, two scales so the tile never shows
  float amt=smoothstep(.16,.62,cov*.72+n1*.62+(n2-.5)*.5-.12)*(1.-rk*.75)*(1.-vC.b);float far=smoothstep(30.,110.,dist);
  vec2 lu=vec2(p.x,p.y)/1.6;vec4 A=texture(uLitC,vec2(fract(lu.x)*.5*.998+.001,fract(lu.y)),0.);
  vec2 g1=dFdx(lu)*vec2(.5,1.),g2=dFdy(lu)*vec2(.5,1.);vec4 a0=textureGrad(uLitC,vec2(fract(lu.x)*.496+.002,fract(lu.y)),g1,g2),a0n=textureGrad(uLitN,vec2(fract(lu.x)*.496+.002,fract(lu.y)),g1,g2);
  vec2 lv=mat2(.8,.6,-.6,.8)*lu*.83+.37;vec4 b0=textureGrad(uLitC,vec2(fract(lv.x)*.496+.502,fract(lv.y)),g1,g2),b0n=textureGrad(uLitN,vec2(fract(lv.x)*.496+.502,fract(lv.y)),g1,g2);
  float dense=smoothstep(.45,.75,amt+(n3-.5)*.2);float m=clamp(a0.a*dense,0.,1.),mb=clamp(b0.a*smoothstep(.02,.3,amt+.12)*(1.-rk*.6)*(1.-vC.b*.8),0.,1.)*(1.-m);
  vec3 lc=mix(fallCol(a0.g,gold),vec3(.105,.052,.026),.34+.34*n2)*(a0.r*1.05);vec3 lb=fallCol(b0.g,gold)*b0.r*1.1;
  al=mix(al,lc,m);al=mix(al,lb,mb);vec3 ln=vec3((a0n.r*2.-1.),0.,(a0n.g*2.-1.))*m+vec3((b0n.r*2.-1.),0.,(b0n.g*2.-1.))*mb;dn=dn*(1.-m-mb)+ln*.9;ao=mix(ao,a0n.a,m*.85);
  if(vC.b>.02){vec4 g,gn;smp(p/1.8,11,p,g,gn);float k=vC.b*(1.-mb*.9);al=mix(al,g.rgb*.8,k);dn=mix(dn,vec3(gn.r*2.-1.,0.,gn.g*2.-1.),k);ao=mix(ao,gn.b,k);ro=mix(ro,.5,k);}
  if(vC.g>.02){vec4 g,gn;smp(p/1.8,18,p,g,gn);al=mix(al,g.rgb*.5,vC.g);dn=mix(dn,vec3(gn.r*2.-1.,0.,gn.g*2.-1.),vC.g);}
  // from afar the ground is seen through a million leaves
  float fz=smoothstep(140.,420.,dist);al=mix(al,mix(fallCol(.4+.4*n1,gold)*.55,vec3(.022,.030,.014),smoothstep(.45,.6,n1)*.6),fz);
  dn*=mix(1.,.0,smoothstep(20.,140.,dist));N=normalize(N+dn*1.25);
  float sh=sunAt(vW),nl=max(dot(N,uSunDir),0.);float occ=ao*mix(1.,.40,cov)*mix(.55,1.,vC.a);
  vec3 c=al*(uSunCol*nl*sh+skyAt(N)*occ*1.45+lampAt(vW)*1.3+uSunCol*vec3(1.,.75,.5)*(.035+.02*cov)*occ);
  float F=.03+.5*pow(1.-max(dot(N,V),0.),5.);c+=probe(reflect(-V,N),.62)*F*occ*.55*(1.-far);c+=uSunCol*sh*ggx(N,V,uSunDir,.45)*nl*.05;
  o=vec4(atmo(c,vW),1.);}`;
export const SOLID_VS = GROW + '\n#ifdef INST\n' + FETCH + '#endif\n' + /* glsl */`in vec4 color,aM;out vec3 vN;out vec4 vC;out vec2 vUv;flat out float vL;out vec3 vM;
void main(){vec3 q=position,n=normal;
#ifdef INST
 fetchInst();float c=cos(iB.x),s=sin(iB.x);mat3 R=mat3(c,0.,-s,0.,1.,0.,s,0.,c);
 #ifndef FIXED
 if(lod!=4)q=grow(q,iA);
 #endif
 q=R*q*iA.w;n=R*n;float b=aM.w/255.;q.xz+=vec2(sin(uTime*.7+iA.x*.13),cos(uTime*.55+iA.z*.11))*b*b*.16;q+=iA.xyz;
#endif
 vec4 w=modelMatrix*vec4(q,1.);vW=w.xyz;vN=n;vC=color;vUv=uv;vL=aM.x;vM=vec3(aM.y/255.,aM.z/255.,aM.w/255.);shadowCoords(w,n);gl_Position=projectionMatrix*viewMatrix*w;}`;
export const SOLID_FS = `precision mediump sampler2DArray;` + TEX + PALETTE + /* glsl */`
in vec3 vN;in vec4 vC;in vec2 vUv;flat in float vL;in vec3 vM;uniform sampler2D uLitC;
#ifndef INST
uniform sampler2D uSigns;uniform vec3 uGlow;
#endif
void main(){
  int L=int(vL+.5);vec3 N0=normalize(vN),V=normalize(cameraPosition-vW);if(dot(N0,V)<-.25)N0=-N0;float dist=length(cameraPosition-vW);vec4 t,n;vec3 dt=vec3(0.,0.,1.);float tao=1.;
  #ifndef INST
  bool sg=L>=30;if(sg){t=L==30?texture(uSigns,vUv):vec4(.8);t.rgb=L==30?pow(t.rgb,vec3(2.2)):t.rgb;t.a=.5;n=vec4(.5,.5,1.,.5);}else
  #endif
  {
  #ifdef INST
  t=texture(uSurfC,vec3(vUv/SZ[L],float(L)));n=texture(uSurfN,vec3(vUv/SZ[L],float(L)));
  #else
  smp(vUv/SZ[L],L,vUv+floor(N0.xz*2.)*17.,t,n);
  #endif
  dt=dec(n,mix(1.,.25,smoothstep(12.,70.,dist)));}
  vec3 al=t.rgb*pow(vC.rgb,vec3(1.6));float ro=clamp(n.a*mix(.6,1.25,vM.x),.06,1.);
  if(L==9){ // pantiles: rolling S profile, lapped courses, every tile fired a little differently
   vec2 q=vUv/vec2(.29,.25);float fd=1.-smoothstep(.25,.6,max(fwidth(q.x),fwidth(q.y)));vec2 id=floor(q),f=fract(q);float h=h21(id+floor(vW.xz*.02)*3.);al*=2.51*mix(1.,.72+.56*h,.35+.65*fd);al*=mix(vec3(1.),vec3(1.12,.96,.86),step(.86,h)*.6);
   dt=normalize(dt+vec3(-cos(6.2832*f.x)*.62,-.28+.5*smoothstep(.12,.0,f.y),0.)*fd);tao=mix(.8,mix(.42,1.,smoothstep(0.,.16,f.y))*(.72+.28*sin(6.2832*f.x)),fd);ro=clamp(ro*mix(.8,1.2,h),.2,1.);}
  float ao=n.b*vC.a*tao;vec3 N=normalize(frame(N0,vW,vUv)*dt);
  #ifdef INST
  if(L==8){if(vC.r>vC.g*.97){vec2 b=vec2(vUv.x*9.,vUv.y*7.);vec2 i=floor(b);float k=h21(i+floor(vW.xz*.2));float w=smoothstep(.5,.12,abs(fract(b.y)-.5))*step(.52,k)*smoothstep(.0,.25,fract(b.x)*step(.3,k)+.1);float sc=smoothstep(.62,.80,vn2(vUv*vec2(4.,1.7)+vW.xz*.1));al=mix(al*vec3(.96,.93,.88),vec3(.045,.036,.030),max(w*.85,sc*.9));al*=mix(.55,1.,smoothstep(0.,2.2,vM.z*18.));}else{float y=fract(vUv.y/.42);al*=.75+.5*vn2(vUv*vec2(3.,.8)+vW.xz);al=mix(al,vec3(.42,.44,.32),smoothstep(.06,.02,y)*.8);al*=mix(1.,.45,smoothstep(.12,.08,y)*smoothstep(.05,.07,y));ro=.35;}}
  #endif
  #ifndef INST
  if(L<30&&vM.z<.05)al*=mix(vec3(1.),mix(vec3(.60,.57,.50),vec3(1.12,1.10,1.06),vn2(vec2(vW.x+vW.z,vW.y*.35)*.9)),.55);
  #endif
  // moss creeps over anything old, damp and facing up; grime washes down
  float nn=fbm2(vW.xz*.9+vW.y*.7);
  #ifndef GLOWMAT
  float mo=smoothstep(.56,.92,vM.y*.92+max(N0.y,0.)*.26*step(.05,vM.y)+(nn-.5)*.95+(t.a-.5)*.3)*.92;
  if(mo>.01){vec2 mu=abs(N0.y)>.6?vW.xz:vec2(vW.x+vW.z,vW.y);vec4 q=texture(uSurfC,vec3(mu/1.1,1.)),qn=texture(uSurfN,vec3(mu/1.1,1.));al=mix(al,q.rgb*.85,mo);ro=mix(ro,.95,mo);ao*=mix(1.,qn.b,mo);N=normalize(mix(N,N0+vec3(qn.r-.5,0.,qn.g-.5)*.8,mo));}
  if(N0.y>.55&&vM.y>.02){vec2 lu=vW.xz/1.6;vec4 b=texture(uLitC,vec2(fract(lu.x)*.496+.502,fract(lu.y)));float k=b.a*smoothstep(.45,.62,fbm2(vW.xz*.31)+vM.y*.35);al=mix(al,fallCol(b.g,sunMap(vW.xz).w)*b.r*1.1,k);}
  #endif
  float sh=sunAt(vW),nl=max(dot(N,uSunDir),0.);vec4 sm=sunMap(vW.xz);float cov=smoothstep(14.,2.,vW.y-0.)*0.+sm.y*.5;vec3 sky=skyAt(N)*mix(1.,.5,cov);
  vec3 c=al*(uSunCol*nl*sh+sky*ao*(1.2+1.5*sm.y)+lampAt(vW)*1.5*(.55+.45*ao)+uSunCol*vec3(1.,.75,.5)*(.03+.03*sm.y)*ao);
  float F=.04+(1.-ro)*.9*pow(1.-max(dot(N,V),0.),5.);if(L==9||L==11||L==12)F*=1.5;c+=min(probe(reflect(-V,N),ro),vec3(L==31?12.:L==11||L==12&&dot(al,vec3(.33))>.3?3.5:1.1))*F*ao;c+=uSunCol*sh*nl*min(ggx(N,V,uSunDir,ro),L==9||L==12?6.:1.6)*(.04+.05*float(L==12||L==9));
  #ifndef INST
  c+=al*vM.z*vM.z*uGlow;if(L==31)c=probe(reflect(-V,N0),.0)*.92;
  #endif
  #ifdef BAKE
  oN=vec4(N*.5+.5,vC.a);o=vec4(dot(t.rgb*pow(vC.rgb,vec3(1.6)),vec3(.33))*2.4,.5,1.,1.);
  #else
  o=vec4(atmo(c,vW),1.);
  #endif
}`;
