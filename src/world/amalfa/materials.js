import * as THREE from 'three';
import { COMMON } from './glsl.js';
export const SHADOW_V = `#include <common>
#include <shadowmap_pars_vertex>
`;
const VS = /* glsl */`${SHADOW_V}
in vec4 gi;uniform float uTime;out vec3 vW,vN;out vec2 vU;flat out float vS;out vec3 vC,vG;flat out float vL;out float vE;flat out vec3 vI;
#ifdef INST
in vec4 iGi;in vec4 iPos;in float aH;
float hs(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
vec3 pal(float h){return h<.22?vec3(.95,.93,.88):h<.36?vec3(.82,.84,.80):h<.46?vec3(.44,.60,.70):h<.55?vec3(.74,.28,.22):h<.64?vec3(.92,.78,.42):h<.72?vec3(.30,.44,.46):h<.80?vec3(.88,.68,.62):h<.87?vec3(.20,.26,.36):h<.94?vec3(.50,.58,.38):vec3(.78,.66,.80);}
float iScale(){return iPos.w;}vec3 iBase(float z){return iPos.xyz;}
#ifdef LEAF
vec3 grow(vec3 q,float s){vec3 k=vec3(hs(s*91.),hs(s*47.),hs(s*133.))*6.283;float r=length(q);vec3 f=q*(3.1/(1.2+r*.62));return q+(sin(f.yzx*1.3+k)*.62+sin(f.zxy*2.3+k.yzx*2.)*.38)*min(length(q.xz)*1.15+.22*min(r,3.),6.)*vec3(.17,.10,.17)*smoothstep(0.,2.2,length(q.xz)*2.+q.y*.5);}
#endif
#endif
void main(){vec4 p=vec4(position,1.);vec3 n=normal;vC=color.rgb;vL=color.a*255.;vE=gi.a;vG=gi.rgb*gi.rgb*4.;vI=vec3(0.);vS=0.;
#ifdef INST
 vS=iGi.w;
 #ifdef BOB
 {float h=vS*6.283;float a=sin(uTime*1.1+h)*.028,b=sin(uTime*.83+h*2.)*.016;p=instanceMatrix*p;vec3 l=p.xyz-instanceMatrix[3].xyz;p.y+=dot(l,normalize(instanceMatrix[2].xyz))*a+dot(l,normalize(instanceMatrix[0].xyz))*b+sin(uTime*.9+h)*.05;
 if(gi.a<.5){if(vL>9.5&&vL<10.5)vC*=mix(vec3(1.),pal(hs(vS*37.)),vC.r>.9&&vC.b>.7?.9:.0)*(.72+.4*hs(vS*71.));if(vL>13.5&&vL<14.5)vC=mix(vC,pal(hs(vS*53.)),.8);}else if(gi.a>.5)vC*=.88+.2*hs(vS*19.);}
 #elif defined(LEAF)
 {vec3 q=(instanceMatrix*p).xyz-iBase(0.);q=grow(q,vS);p=vec4(iBase(0.)+q,1.);float g=sin(uTime*.7+p.x*.05+p.z*.04)*.5+.5;float k=clamp(length(q)*.06,0.,.6);p.xz+=vec2(sin(uTime*1.6+p.x*.9+p.y*.7),cos(uTime*1.3+p.z*.8+p.y))*k*(.05+.09*g);
 float h=hs(vS*211.);vC*=mix(vec3(.80,.88,.78),vec3(1.16,1.06,.86),h)*(.86+.28*hs(vS*17.));}
 #else
 float hg=aH*4.;p=instanceMatrix*vec4(position,1.);
 if(hg!=0.){if(vL>14.5&&vL<15.5){float b=max(hs(instanceColor.r*31.+instanceColor.b*77.+.3)*1.5-.6,0.);p.xyz+=normalize(instanceMatrix[2].xyz)*b*.30*pow(max(sin(clamp(hg,0.,1.)*3.1416),0.),1.6)*(1.-clamp(hg,0.,1.)*.5);}
  else if(vL>13.5&&vL<14.5){float id=floor((gi.a-.51)/.035+.3)+1.;float h=hs(vS*97.+id*3.17);p.y+=hg*(h<(id>8.5?.74:.24)?-1.:mix(-.42,.30,hs(vS*31.+id*7.3)));vC=pal(hs(vS*61.+id*5.9))*(.9+.12*h);}
  else if(vL<16.){float sd=sign(hg);float m=hs(vS*113.),j=hs(vS*(sd>0.?59.:83.));float t=m<.44?j*.16:m<.70?.25+j*1.5:m<.80?(sd>0.?j*.1:3.10):m<.90?(sd<0.?.4+j*.7:3.10):3.10-j*.14*step(.6,j);vec3 X=normalize(instanceMatrix[0].xyz),Z=normalize(instanceMatrix[2].xyz);float hw=hg*length(X)*iScale();p.xyz+=X*hw*(cos(t)-1.)+Z*abs(hw)*sin(t);float c=cos(t),s2=-sd*sin(t);n=vec3(c*n.x-s2*n.z,n.y,s2*n.x+c*n.z);
   vC*=.86+.24*hs(vS*29.);}}
 else if(gi.a<.5&&vL>13.5&&vL<14.5){float h=hs(vS*71.);vC*=h>.62?instanceColor*(h>.8?.86:1.05):h>.45?vec3(.93,.82,.62):vec3(1.);}
 else if(gi.a<.5&&vL>17.5&&vL<18.5&&vC.r>.86){float h=hs(instanceColor.r*37.+instanceColor.g*91.+instanceColor.b*13.);vC*=h<.35?vec3(1.):h<.6?vec3(.90,.84,.72):h<.8?vec3(.80,.80,.78):vec3(1.,.93,.84);}
 #endif
 n=mat3(instanceMatrix)*n;vG*=.5*iGi.rgb*iGi.rgb*4.;vI=instanceMatrix[3].xyz;if(gi.a>.99&&(vL<16.5||vL>17.5))vC*=instanceColor;if(gi.a>.5&&vL>15.5&&vL<16.5){vec3 q=mod(floor(instanceColor*255.+.5),vec3(4.,8.,4.));vI=vec3(q.x+4.*q.y+32.*q.z,-vI.y-1.,color.b<.75?1.:0.);}
#ifdef LEAF
vC*=mix(vec3(1.),instanceColor,step(19.5,vL)*step(vL,20.5));vI=vec3(hs(vS*311.),hs(vS*173.),0.);
#endif
#endif
 vec4 worldPosition=modelMatrix*p;vW=worldPosition.xyz;vN=normalize(mat3(modelMatrix)*n);vU=uv*.005;vec3 transformedNormal=normalize(mat3(viewMatrix)*vN);
 #include <shadowmap_vertex>
 gl_Position=projectionMatrix*viewMatrix*worldPosition;}`;
export const LIT = /* glsl */`
#include <common>
#include <packing>
#include <lights_pars_begin>
#include <shadowmap_pars_fragment>
#include <shadowmask_pars_fragment>
` + COMMON + /* glsl */`
uniform sampler2DArray uAlb,uNrm;uniform sampler2D uGndH;uniform int uCarN;uniform vec4 uCarA[8];uniform vec4 uCarB[8];
vec3 lin(vec3 c){return pow(c,vec3(2.2));}
float sunAt(vec3 w,vec3 n,float nl){float s=sunMap(w+n*(.05+.16*(1.-nl))+uSunDir*.05,2.2);
#ifdef USE_SHADOWMAP
 s=min(s,getShadowMask());
#endif
 return s;}
float ggx(float nh,float a2){float d=nh*nh*(a2-1.)+1.;return a2/(3.14159*d*d);}
// no visible tiling: two patches of the sheet, each shifted by a whole number of courses, change over along a noise line
void sto(vec2 q,float l,vec2 g,out vec4 A,out vec4 M){float k=vn(q*.37+l*3.1)*7.;float i=floor(k),f=smoothstep(.36,.64,k-i);vec2 a=h21(vec2(i,l))*vec2(17.,31.),b=h21(vec2(i+1.,l))*vec2(17.,31.);if(g.x>0.)a.x=floor(a.x*g.x)/g.x,b.x=floor(b.x*g.x)/g.x;if(g.y>0.)a.y=floor(a.y*g.y)/g.y,b.y=floor(b.y*g.y)/g.y;vec2 dx=dFdx(q),dy=dFdy(q);A=textureGrad(uAlb,vec3(q+a,l),dx,dy);M=textureGrad(uNrm,vec3(q+a,l),dx,dy);if(f>.001){A=mix(A,textureGrad(uAlb,vec3(q+b,l),dx,dy),f);M=mix(M,textureGrad(uNrm,vec3(q+b,l),dx,dy),f);}}
vec3 lampL(vec3 p,vec3 n){return texture(uLightMap,p.xz/uCitySize+.5).rgb;}
vec3 bumped(vec3 N,vec3 p,vec2 uv,vec2 nn){vec3 dp=dFdx(p),dq=dFdy(p);vec2 du=dFdx(uv),dv=dFdy(uv);vec3 a=cross(dq,N),b=cross(N,dp);vec3 T=a*du.x+b*dv.x,B=a*du.y+b*dv.y;float k=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-16));return normalize(N+(T*nn.x+B*nn.y)*k);}
vec3 shade(vec3 alb,vec3 N,vec3 Ng,vec3 V,vec3 w,vec3 G,float rough,float ao,float f0,float trans){
 float nl=dot(N,uSunDir),ng=dot(Ng,uSunDir);float k=max(nl,0.)*smoothstep(-.05,.12,ng);float tr=trans*max(-ng,0.);float s=(k+tr)>0.?sunAt(w,Ng*(ng<0.?-1.:1.),abs(ng)):0.;
 vec3 E=G*ao*(.78+.22*dot(N,normalize(vec3(uSunDir.x*.5,.7,uSunDir.z*.5))))+uSunCol*s*(k+tr)+lampL(w,N)*exp(-max(w.y-LAMPY(w),0.)*.20)*.55*ao;vec3 c=alb*E;
 vec3 H=normalize(V+uSunDir);float nv=clamp(dot(N,V),.03,1.);float a=max(rough*rough,.03);float F=f0+(1.-f0)*pow(1.-max(dot(V,H),0.),5.);c+=uSunCol*s*k*F*min(ggx(max(dot(N,H),0.),a*a)*.25/mix(1.,nv+.1,.6),30.);
 float Fv=f0+(max(1.-rough,f0)-f0)*pow(1.-nv,5.);vec3 R=reflect(-V,N);float occ=clamp(dot(G,vec3(.6)),0.,1.)*ao;c+=skyL(vec3(R.x,abs(R.y),R.z),rough*7.5)*Fv*occ*smoothstep(-.35,.25,R.y);return c;}
`.replace('LAMPY(w)', 'texture(uGndH,w.xz/uCitySize+.5).r');
const FS = LIT + /* glsl */`
uniform sampler2D uSign,uShop,uShopZ;in vec3 vW,vN;in vec2 vU;in vec3 vC,vG;flat in float vL;in float vE;flat in vec3 vI;out vec4 o;
const float TS[16]=float[16](3.2,3.4,1.65,2.6,2.4,3.0,2.0,8.,4.,2.4,1.0,.62,1.2,3.2,.55,1.1);
vec3 room(vec2 q,float seed,float lit,vec3 V,vec3 N){ // shallow parallax interior: curtains, a lamp, back wall
 vec3 T=normalize(cross(vec3(0,1,0),N));vec2 par=vec2(dot(V,T),V.y)/max(dot(V,N),.25)*-.55;vec2 b=q+par;float cur=smoothstep(.30,.24,abs(fract(q.x*1.02+.5)-.5)*0.+.5*0.)*0.;float c1=.18+.22*h11(seed*7.);float fx=fract(q.x);float cv=smoothstep(c1+.02,c1-.02,min(q.x,1.-q.x));float fold=.65+.35*sin(q.x*90.+sin(q.y*6.)*2.);
 vec3 wall=mix(vec3(.55,.36,.22),vec3(.62,.50,.36),h11(seed*3.))*(.35+.65*smoothstep(1.3,.2,length(b-vec2(.5,.75))));wall*=.6+.4*step(.18,fract(b.y*1.3+.2));float pic=step(abs(b.x-.35-.3*h11(seed)),.12)*step(abs(b.y-.55),.10);wall=mix(wall,vec3(.12,.10,.09),pic*.7);vec3 cu=mix(vec3(.95,.86,.70),vec3(.80,.52,.36),step(.6,h11(seed*11.)))*fold;return mix(wall,cu*.75,cv)*lit;}
vec3 shopRoom(vec2 p,float id,float fl,vec3 V,vec3 N){ // a modelled room behind the glass: march the view ray through its stored depth
 vec3 T=normalize(cross(vec3(0,1,0),N));vec3 d=vec3(-dot(V,T),-V.y,max(dot(V,N),.22));d.xy/=d.z;vec2 cell=vec2(mod(id,10.),floor(id*.1+.001));const float D=3.2;const vec2 c=vec2(0.,1.05);
 vec2 gx=dFdx(p),gy=dFdy(p);float z=0.,z0=0.,e0=0.;vec2 u=vec2(.5);
 for(int i=0;i<18;i++){z=5.*pow((float(i)+.5)/18.,1.5);vec2 q=c+(p+d.xy*z-c)*D/(D+z);u=clamp(vec2(q.x*fl/2.5+.5,1.-q.y/2.1),vec2(.004),vec2(.996));float g=textureLod(uShopZ,(cell+u)/vec2(10.,8.),0.).r*5.-z;if(g<=.02){float k=e0/max(e0-g,1e-3);z=mix(z0,z,clamp(k,0.,1.));q=c+(p+d.xy*z-c)*D/(D+z);u=clamp(vec2(q.x*fl/2.5+.5,1.-q.y/2.1),vec2(.004),vec2(.996));break;}z0=z;e0=g;}
 vec2 s=vec2(1./25.,-1./16.8)*D/(D+z);return textureGrad(uShop,(cell+u)/vec2(10.,8.),gx*s,gy*s).rgb;}
void main(){vec3 Ng=normalize(vN);if(!gl_FrontFacing)Ng=-Ng;vec3 V=cameraPosition-vW;float dist=length(V);V/=dist;int L=int(vL+.5);vec3 tint=lin(vC),c;
 if(L==17){float e=vE*16.;float fl=1.;c=tint*e*(.7+.5*max(dot(Ng,V),0.))*fl;o=vec4(fogged(c,vW),1.);return;}
 if(L==16){ // glass
  float sd=h31(floor(abs(vI)*3.1)+.7);bool shop=vI.y<-.5;float lit=shop?1.9:(sd<LITW?1.5+1.2*h11(sd*91.):.045);vec2 q=vU/vec2(shop?2.5:1.,shop?2.1:1.46);float ph=h11(sd*17.);vec3 N=normalize(Ng+vec3(ph-.5,(h11(sd*5.)-.5)*.6,.5-ph)*.035+vec3(0.,(vn(vW.xz*2.+vW.y*1.7)-.5)*.02,0.));
  vec3 inn=room(q,sd*50.,lit,V,Ng);if(!shop&&lit>.2)inn*=vec3(1.,.74,.42);else if(shop){float hh=h11(floor(vW.x*.3+.5)*3.7+vI.x);inn=shopRoom(vec2(vU.x-(vI.z>.5?1.:1.25),vU.y),vI.x,fract(hh*7.)<.5?1.:-1.,V,Ng);inn*=(2.1+1.1*h11(vI.x*3.1+1.))*vec3(1.08,.97,.86)*(1.+2.2*smoothstep(.75,1.,inn.g));}else inn=inn*vec3(.7,.8,.9)*.6+vec3(.010,.013,.018);
  float nv=clamp(dot(N,V),0.,1.),F=.05+.95*pow(1.-nv,5.);vec3 R=reflect(-V,N);vec3 rf=skyL(vec3(R.x,abs(R.y)*.9+.03,R.z),1.5);rf=mix(rf*.35*vec3(1.,.8,.62),rf,smoothstep(-.08,.10,R.y));float s=sunMap(vW+Ng*.3,2.);float gl=pow(max(dot(R,uSunDir),0.),1400.)*s;c=inn*(1.-F)+rf*max(F,.10)+uSunCol*gl*18.*(.3+F);o=vec4(fogged(c,vW),1.);return;}
 float rough=.75,ao=1.,f0=.035,tr=0.;vec3 N=Ng,alb=tint;
 if(L<16){float s=TS[L];vec2 uv=vU/s;vec2 q=vec2(uv.x,-uv.y);vec4 A,M;if(L==9||L==10||L==11||L>13){A=texture(uAlb,vec3(q,vL));M=texture(uNrm,vec3(q,vL));}else sto(q,vL,L==2?vec2(8.,5.):L==4||L==5?vec2(0.,8.):L==13?vec2(0.,4.):L==12?vec2(4.,4.):vec2(0.),A,M);
  alb*=A.rgb;rough=M.b;float fade=smoothstep(120.,10.,dist);N=bumped(Ng,vW,q,(M.rg*2.-1.)*mix(.35,1.,fade)*vec2(1.,-1.)*(L==2?1.35:1.));
  if(L<2){ // stucco ages: sun-bleached tops, rain streaks, rising damp
   float y=vE*12.;float st=fb(vec2(vU.x*1.7,vU.y*.10))*.6+fb(vec2(vU.x*5.,vU.y*.22+9.))*.4;float big=fb(vU*.16);float damp=smoothstep(1.7,.0,y+big*1.8-.7);alb*=mix(1.,.66+.5*st,.55);alb=mix(alb,alb*vec3(.60,.55,.48),damp*.75);alb=mix(alb,alb*vec3(1.04,1.0,.93),smoothstep(.45,.7,big));alb*=.93+.14*vn(vU*.05+17.);}
  if(L==3||L==13||L==4){float g=fb(vW.xz*.35+vW.y*.4);alb*=.80+.42*g;}
  if(L==13){float wl=smoothstep(1.3,.1,vW.y+.4*vn(vW.xz*.8));alb=mix(alb,alb*vec3(.30,.36,.26),wl);rough=mix(rough,.3,wl);}
  if(L==12){f0=.06;}
  if(L==14){tr=.55;rough=.95;}
  if(L==2){float a1=fb(vW.xz*.4),a2=fb(vW.xz*1.7+5.);alb*=.80+.38*a1;alb=mix(alb,vec3(.23,.21,.14)*(.6+.7*a2),smoothstep(.56,.74,a2*.6+a1*.45)*.45);alb*=mix(vec3(1.),vec3(1.12,.96,.86),smoothstep(.5,.3,a1));}
  if(L==15)f0=.12;}
 else if(L==19){alb=tint;if(vE>.5){rough=.10;f0=.07;}}
 else if(L==22){alb=texture(uSign,vU/100.).rgb;rough=.55;}
 else if(L==21){vec2 q=vec2(vU.x,-vU.y)/2.4;vec4 A,M;sto(q,4.,vec2(0.,8.),A,M);float k=fract(vU.y/1.2);float w=max(fwidth(vU.y/1.2),.004);float dk=smoothstep(.0,w,k)*smoothstep(.42+w,.42,k);alb=mix(tint*A.rgb*1.12,lin(vec3(.40,.37,.34))*A.rgb*1.1,dk*.92);alb*=.86+.26*fb(vU*.4);rough=M.b;N=bumped(Ng,vW,q,(M.rg*2.-1.)*vec2(1.,-1.));}
 else{alb*=.90+.16*vn(vU*9.)*vn(vU*2.);rough=.7;}
 c=shade(alb,N,Ng,V,vW,vG,rough,1.,f0,tr);o=vec4(fogged(c,vW),1.);}`;
const VST = /* glsl */`${SHADOW_V}
in vec4 gi;out vec3 vW,vN;out vec3 vC,vG;void main(){vC=color.rgb;vG=gi.rgb*gi.rgb*4.;vec4 worldPosition=modelMatrix*vec4(position,1.);vW=worldPosition.xyz;vN=normalize(mat3(modelMatrix)*normal);vec3 transformedNormal=normalize(mat3(viewMatrix)*vN);
 #include <shadowmap_vertex>
 gl_Position=projectionMatrix*viewMatrix*worldPosition;}`;
const FST = LIT + /* glsl */`
in vec3 vW,vN;in vec3 vC,vG;out vec4 o;
vec2 so(vec2 q,float l,out float f,out vec2 b){float k=vn(q*.31+l)*7.;float i=floor(k);f=smoothstep(.3,.7,k-i);b=h21(vec2(i+1.,l))*vec2(17.,31.);return h21(vec2(i,l))*vec2(17.,31.);}
vec4 A(vec2 u,float l){float f;vec2 b,a=so(u,l,f,b),x=dFdx(u),y=dFdy(u);return mix(textureGrad(uAlb,vec3(u+a,l),x,y),textureGrad(uAlb,vec3(u+b,l),x,y),f);}vec4 M(vec2 u,float l){float f;vec2 b,a=so(u,l,f,b),x=dFdx(u),y=dFdy(u);return mix(textureGrad(uNrm,vec3(u+a,l),x,y),textureGrad(uNrm,vec3(u+b,l),x,y),f);}
void tri(vec3 w,vec3 n,float s,float l,out vec3 a,out vec3 N,out float r){vec3 b=pow(abs(n),vec3(5.));b/=b.x+b.y+b.z;vec2 x=vec2(w.z,-w.y)/s,z=vec2(w.x,-w.y)/s,y=w.xz/s;a=A(x,l).rgb*b.x+A(z,l).rgb*b.z+A(y,l).rgb*b.y;vec3 mx=M(x,l).rgb,mz=M(z,l).rgb,my=M(y,l).rgb;vec2 qx=mx.rg*2.-1.,qz=mz.rg*2.-1.,qy=my.rg*2.-1.;N=normalize(n+vec3(0.,qx.y,qx.x)*b.x+vec3(qz.x,qz.y,0.)*b.z+vec3(qy.x,0.,-qy.y)*b.y);r=mx.b*b.x+mz.b*b.z+my.b*b.y;}
void main(){vec3 Ng=normalize(vN);vec3 V=cameraPosition-vW;float dist=length(V);V/=dist;float pave=smoothstep(.4,.6,vC.r),farm=smoothstep(.45,.7,vC.g);float nz=fb(vW.xz*.11),n2=fb(vW.xz*.7+4.);
 float st=1.-Ng.y;float rk=smoothstep(.24,.40,st+(nz-.5)*.22);vec3 a,b,N,N2;float r,r2;
 float g=smoothstep(.38,.62,nz*.75+n2*.35+farm*.10);vec2 u=vW.xz;vec3 sa=A(u/4.,8.).rgb,ga=A(u/2.4,9.).rgb*mix(vec3(1.),vec3(1.12,1.0,.72),n2);vec3 q1=M(u/4.,8.).rgb,q2=M(u/2.4,9.).rgb;a=mix(sa,ga,g);vec2 nn=mix(q1.rg,q2.rg,g)*2.-1.;r=.93;
 if(pave>.01){vec3 pa=A(u/3.,5.).rgb*vec3(1.18,1.08,.92);vec3 pq=M(u/3.,5.).rgb;float k=pave*smoothstep(.62,.45,n2*.6+nz*.4+.02);a=mix(a,pa,k);nn=mix(nn,pq.rg*2.-1.,k);r=mix(r,.7,k);}
 N=normalize(Ng+vec3(nn.x,0.,-nn.y)*smoothstep(140.,15.,dist));
 if(rk>.01){float wall=max(pave,farm);vec3 rA,rN;float rr;if(wall>.5){vec3 r1;tri(vW,Ng,2.8,20.,rA,rN,rr);rA*=.8+.5*nz;}
  else{vec3 w2=vW+vec3(vn(vW.yz*.13),vn(vW.zx*.12+4.),vn(vW.xy*.14+9.))*3.;vec3 r3,n3;float q;tri(w2,Ng,7.,16.,rA,rN,rr);tri(vec3(w2.z,w2.y,-w2.x)*.93+31.,vec3(Ng.z,Ng.y,-Ng.x),17.,17.,r3,n3,q);n3=vec3(-n3.z,n3.y,n3.x);float m=smoothstep(.35,.65,fb(vec2(vW.x+vW.z*.6,vW.y*1.4+vW.z*.5)*.055));
   rA=mix(rA,r3*1.05,m*.75);rA*=mix(.72,1.28,smoothstep(.12,.55,dot(r3,vec3(.4))));rN=normalize(rN+(n3-Ng)*1.1);float bed=vW.y*.37+vn(vW.xz*.05)*2.2+.3*vn(vW.xz*.4);float bl=abs(fract(bed)-.5);rA*=.80+.26*smoothstep(.02,.16,bl);rA=mix(rA,rA*vec3(1.16,.90,.68),smoothstep(.55,.75,fb(vec2(vW.x-vW.z,vW.y*.35)*.12+3.))*.7);
   float far=smoothstep(45.,190.,dist);if(far>.01){vec3 R4,N4,R5,N5;float q4;tri(w2*vec3(1.,1.25,1.)+7.,Ng,46.,17.,R4,N4,q4);tri(vec3(w2.z,w2.y,-w2.x)*.9+13.,vec3(Ng.z,Ng.y,-Ng.x),23.,16.,R5,N5,q4);N5=vec3(-N5.z,N5.y,N5.x);float L4=dot(R4,vec3(.33)),L5=dot(R5,vec3(.33));vec3 mean=mix(vec3(dot(rA,vec3(.33))),rA,.65);
    vec3 bigc=mix(R4,R5,.4)*(.55+1.5*smoothstep(.10,.50,L4*.65+L5*.35));rA=mix(rA,mix(mean,bigc*.80,.72),far*.85);rN=normalize(mix(rN,normalize(Ng+(N4-Ng)*1.5+(N5-Ng)*1.),far*.85));}
   float str=smoothstep(.62,.80,fb(vec2((vW.x+vW.z)*.9,vW.y*.12)));rA*=1.-.42*str*smoothstep(.45,.8,st);float lich=smoothstep(.58,.7,fb(vW.xz*.9+vW.y*.7));rA=mix(rA,rA*vec3(.86,.92,.74),lich*.5);rA=mix(rA,ga*.9,smoothstep(.50,.68,nz+n2*.3-.12)*smoothstep(.70,.32,st)*.85);}a=mix(a,rA,rk);N=normalize(mix(N,rN,rk));r=mix(r,rr,rk);}
 // wet rock and sand at the waterline
 float wl=smoothstep(1.5,.15,vW.y+.5*n2);if(vW.y<6.){float sand=(1.-rk)*smoothstep(3.4,2.2,vW.y+n2);vec3 pb=A(u/2.,6.).rgb*1.05;a=mix(a,pb,sand);N=normalize(mix(N,normalize(Ng+vec3((M(u/2.,6.).rg*2.-1.)*vec2(1.,-1.),0.).xzy*.9),sand));}a*=1.-.55*wl;r=mix(r,.25,wl);
 a*=.82+.36*fb(vW.xz*.035+2.);vec3 c=shade(a,N,Ng,V,vW,vG,r,1.,.035,0.);o=vec4(fogged(c,vW),1.);}`;
const FSP = LIT + /* glsl */`
in vec3 vW,vN;in vec3 vC,vG;out vec4 o;
void main(){vec3 Ng=normalize(vN);vec3 V=cameraPosition-vW;float dist=length(V);V/=dist;vec2 u=vW.xz;bool duomo=vW.y>20.;
 // laid pattern: square of rays round the fountain up in town, long herringbone courses down at the port
 vec2 q=u;float ring=1.;if(duomo){vec2 d=u-vec2(-50.,-128.);float r=length(d);ring=smoothstep(.10,.16,abs(fract(r/7.)-.5)*1.4+.02);float a=atan(d.y,d.x);float ray=abs(fract(a*8./6.28318)-.5)*r*6.28318/8.;ring=min(ring,smoothstep(.22,.30,abs(ray-0.)));if(r<6.2)ring=min(ring,smoothstep(.1,.2,abs(r-5.6)));}
 else q=mat2(.7071,.7071,-.7071,.7071)*u;vec4 A,M,S,S2;sto(q/3.,5.,vec2(0.,8.),A,M);sto(q.yx/2.4,4.,vec2(0.,8.),S,S2);float big=fb(u*.09),mid=fb(u*.8);vec3 a=A.rgb*(duomo?vec3(1.32,1.22,1.05):vec3(1.12,1.05,.95));a=mix(S.rgb*1.12,a,ring);a*=.70+.55*big;a*=.85+.3*mid;
 float px=max(length(dFdx(u)),length(dFdy(u)));vec3 N=normalize(Ng+vec3(M.r*2.-1.,0.,-(M.g*2.-1.))*mix(.25,.75,smoothstep(.05,.004,px)));float rough=mix(M.b*.80,.34,smoothstep(.45,.7,big)*.6);
 float occ=1.;for(int i=0;i<uCarN;i++){vec4 P=uCarA[i],B=uCarB[i];vec2 d=u-P.xy;if(dot(d,d)>60.||abs(vW.y)>1e4)continue;vec2 l=vec2(d.x*P.z-d.y*P.w,d.x*P.w+d.y*P.z);vec2 z=abs(l)-(B.xy-vec2(.28,.18));float sd=length(max(z,0.))+min(max(z.x,z.y),0.);occ*=mix(1.,smoothstep(-.22,.62,sd),.9);}
 vec3 G=degi(texture(uAmbMap,u/uCitySize+.5).rgb);vec3 c=shade(a,N,Ng,V,vW,G*occ,rough,1.,.045,0.);o=vec4(fogged(c,vW),1.);}`;
const FSL = LIT + /* glsl */`
in vec3 vW,vN;in vec2 vU;in vec3 vC,vG;flat in float vL;in float vE;flat in vec3 vI;out vec4 o;uniform sampler2D uLeaf,uLeafN;
void main(){vec3 V=cameraPosition-vW;float dist=length(V);V/=dist;vec3 Ng=normalize(vN),alb,N=Ng;vec3 tint=lin(vC);
 if(vL>19.5&&vL<20.5){vec2 uv=vU/100.;vec4 t=texture(uLeaf,uv,-.6);float a=t.a;vec2 sz=vec2(textureSize(uLeaf,0));vec2 d1=dFdx(uv*sz),d2=dFdy(uv*sz);float mip=max(0.,.5*log2(max(dot(d1,d1),dot(d2,d2))));a*=1.+mip*.28;a=(a-.42)/max(fwidth(a),.0001)+.5;if(a<.02)discard;alb=t.rgb;
  float mg=smoothstep(.04,.16,min(t.r,t.b)-t.g);if(mg>0.){float h=vI.x;float l=dot(t.rgb,vec3(.4,.2,.4));vec3 k=h<.30?vec3(1.30,.42,1.55):h<.46?t.rgb/max(l,.01)*vec3(1.,1.3,1.35):h<.58?vec3(1.75,.55,.75):h<.72?vec3(1.75,.95,.42):h<.86?vec3(1.5,1.38,1.25):vec3(.95,.45,1.95);alb=mix(alb,vec3(.95,1.05,1.45)*k*l*mix(1.,1.5,step(.74,h)*step(h,.86)),mg);}
  alb*=tint;vec3 ln=texture(uLeafN,uv).rgb*2.-1.;vec3 dx=normalize(dFdx(vW)),up=normalize(cross(Ng,dx)+1e-4);N=normalize(Ng+(dx*ln.x+up*ln.y)*.55);
  float s=sunAt(vW+uSunDir*.12,Ng,.5);float nl=dot(N,uSunDir);float wrap=max(nl*.72+.28,0.);float back=pow(max(dot(-V,uSunDir),0.),3.);float cav=clamp(dot(vG,vec3(.9)),0.,1.);vec3 E=vG+uSunCol*s*wrap*wrap*.9*(.35+.65*cav);vec3 c=alb*E+alb*alb*vec3(2.4,2.2,.7)*uSunCol*s*(.10+back*1.1)*.75;vec3 H=normalize(V+uSunDir);c+=uSunCol*s*pow(max(dot(N,H),0.),22.)*.030;o=vec4(fogged(c,vW),clamp(a,0.,1.));return;}
 if(!gl_FrontFacing)Ng=-Ng;alb=tint;vec3 Nb=Ng;if(vL>22.5){vec2 q=vec2(vU.x,-vU.y)*(vL<23.5?.9:1.3)+vI.xy*7.;float l=vL-5.;alb*=texture(uAlb,vec3(q,l)).rgb*(.8+.45*vn(vU*1.3+vI.x*9.));Nb=bumped(Ng,vW,q,(texture(uNrm,vec3(q,l)).rg*2.-1.)*vec2(1.,-1.)*1.2);}else if(vL<17.5&&vL>9.5)alb*=texture(uAlb,vec3(vU.x,-vU.y,vL)).rgb;o=vec4(fogged(shade(alb,Nb,Ng,V,vW,vG,.85,1.,.04,0.),vW),1.);}`;
export function makeMaterials(U, D = {}) {
  const lit = THREE.UniformsUtils.clone(THREE.UniformsLib.lights), un = { ...lit, ...U }, defines = { LITW: '.30', AMB_GAIN: '1.', ...D };
  const mk = (name, vs, fs, o = {}, d = {}) => new THREE.ShaderMaterial({ name, glslVersion: THREE.GLSL3, lights: true, vertexColors: true, vertexShader: vs, fragmentShader: fs, uniforms: un, defines: { ...defines, ...d }, ...o });
  return { un, defines, mk, solid: mk('am-solid', VS, FS), inst: mk('am-inst', VS, FS, {}, { INST: 1 }), boat: mk('am-boat', VS, FS, {}, { INST: 1, BOB: 1 }), leaf: mk('am-leaf', VS, FSL, { side: THREE.DoubleSide, alphaToCoverage: true }, { INST: 1, LEAF: 1 }),
    leafDepth: new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: un, vertexColors: true, vertexShader: `out vec2 vU;flat out float vL;void main(){vU=uv*.005;vL=color.a*255.;gl_Position=projectionMatrix*viewMatrix*modelMatrix*instanceMatrix*vec4(position,1.);}`, fragmentShader: `in vec2 vU;flat in float vL;uniform sampler2D uLeaf;out vec4 o;void main(){if(vL>19.5&&vL<20.5&&texture(uLeaf,vU/100.).a<.45)discard;o=vec4(1.);}` }), terrain: Object.assign(mk('am-terrain', VST, FST), { side: THREE.DoubleSide, shadowSide: THREE.BackSide }), plaza: mk('am-plaza', VST, FSP) };
}
