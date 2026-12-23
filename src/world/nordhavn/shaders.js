import * as THREE from 'three';
// Shading for the frozen town. Warm light comes from a Cycles bake (per vertex on the town, a light volume for props),
// cold light is sky visibility times a slowly moving aurora.
export const COMMON = /* glsl */`
precision highp sampler3D;precision highp sampler2DArray;
uniform sampler3D uLVE,uLVD;uniform float uTime,uCitySize,uFogDensity,uKE;uniform vec3 uFogColor,uAur,uSkyC;uniform vec4 uVox;
uniform int uCarN;uniform vec4 uCarA[8];uniform vec4 uCarB[8];
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
vec3 srgb(vec3 c){return pow(c,vec3(2.2));}
vec3 lvUv(vec3 p){return vec3(p.x/uCitySize+.5,(p.y-uVox.x)/uVox.y,p.z/uCitySize+.5);}
vec4 lvE(vec3 p){vec3 u=lvUv(p);vec4 e=textureLod(uLVE,u,0.);e.rgb*=smoothstep(1.35,.9,u.y)*uKE;e.a=mix(e.a,1.,smoothstep(.85,1.3,u.y));return e;}
vec3 lvD(vec3 p){return textureLod(uLVD,lvUv(p),0.).rgb*2.-1.;}
vec3 skyE(vec3 n){return uSkyC*(.62+.38*n.y)+uAur*(.55+.45*n.y);}
vec3 skyR(vec3 r){float y=max(r.y,0.);return mix(vec3(.050,.105,.19),vec3(.012,.026,.070),pow(y,.6))+uAur*1.1*smoothstep(.0,.5,y);}
vec3 headlights(vec3 p,vec3 n){vec3 s=vec3(0.);for(int i=0;i<min(uCarN,4);i++){vec4 a=uCarA[i];float on=uCarB[i].w;vec2 f=vec2(a.z,-a.w);vec3 d0=p-vec3(a.x,.5,a.y);float l0=length(d0);if(l0>62.)continue;
 vec3 d=p-vec3(a.x+f.x*1.8,.62,a.y+f.y*1.8);float l=length(d);d/=l;float c=dot(d,normalize(vec3(f.x,-.02,f.y)));float k=smoothstep(.84,.985,c)*.75+smoothstep(.62,.95,c)*.18;s+=vec3(1.,.95,.86)*k*on*max(dot(n,-d)*.8+.2,0.)*44./(l*l*.16+6.)*smoothstep(60.,30.,l);
 vec3 b=p-vec3(a.x-f.x*2.2,.7,a.y-f.y*2.2);float lb=length(b);s+=vec3(1.,.03,.02)*(.05+uCarB[i].z*.75)*max(dot(n,-b/lb)*.7+.3,0.)*smoothstep(-.2,.5,dot(b/lb,-vec3(f.x,0.,f.y)))/(lb*lb*.35+.5);}return s;}
vec3 fogC(vec3 d){return mix(uFogColor*1.35,uFogColor*.8,smoothstep(.0,.35,d.y))+uAur*.10*smoothstep(-.02,.3,d.y);}
vec3 applyFog(vec3 c,vec3 p,float amt){vec3 V=p-cameraPosition;float d=length(V);float x=d*uFogDensity*mix(1.,.55,smoothstep(6.,60.,p.y));float f=1.-exp(-x*x);vec3 m=cameraPosition+V*(min(d,46.)/d)*.6;m.y=max(m.y,1.5);vec3 hz=lvE(m).rgb;return clamp(mix(c,fogC(V/d)+hz*.035,f*amt)+hz*(1.-exp(-d*.012))*.030,0.,60.);}
`;
const SURF = /* glsl */`
uniform sampler2DArray uAlb,uNrm;
const float TS[16]=float[16](3.4,3.4,1.9,1.7,2.6,2.3,2.4,1.7,2.2,2.2,1.6,1.3,.8,1.5,1.0,.8);
// p: world pos, uv: surface coordinates in metres, E: warm irradiance, sk: sky visibility, D: dominant direction of the warm light
void tex2(vec2 q,float L,out vec3 a,out vec3 m){float k=vn(q*.45+L*7.)*8.,i=floor(k),f=k-i;vec2 oa=sin(vec2(3.,7.)*i+L),ob=sin(vec2(3.,7.)*(i+1.)+L);vec2 dx=dFdx(q),dy=dFdy(q);vec3 a1=textureGrad(uAlb,vec3(q+oa,L),dx,dy).rgb,a2=textureGrad(uAlb,vec3(q+ob,L),dx,dy).rgb;float w=smoothstep(.2,.8,f-.1*dot(a1-a2,vec3(1.)));a=mix(a1,a2,w);m=mix(textureGrad(uNrm,vec3(q+oa,L),dx,dy).rgb,textureGrad(uNrm,vec3(q+ob,L),dx,dy).rgb,w);}
vec3 surface(vec3 p,vec3 N,vec3 T,vec3 B,vec2 uv,int L,vec3 tint,float rough,vec3 E,float sk,vec3 D,float dist,float gloss){
 vec3 V=normalize(cameraPosition-p),Ng=N,alb=tint*.80;float px=max(length(dFdx(uv)),length(dFdy(uv)));
 if(L<16){vec2 q=uv/TS[L];q.y=-q.y;vec3 a,m;if(L<2||L==6||L==9||L==10||L==12||L==14)tex2(q,float(L),a,m);else{if(L==2||L==13||L==7){float c=floor(q.x*8.);q.y+=h11(c+floor(dot(p.xz,vec2(.13,.17)))*7.)*3.;}a=texture(uAlb,vec3(q,float(L))).rgb;m=texture(uNrm,vec3(q,float(L))).rgb;}float big=vn(uv*.23+7.)*.6+vn(uv*.9)*.4;
  if(L==0){vec3 a2=texture(uAlb,vec3(mat2(.8,.6,-.6,.8)*uv*.13,0.)).rgb;alb=tint*mix(a,a2,.5)*(.90+.12*big);}else alb=tint*a*(.74+.5*big);
  vec2 nn=(m.rg*2.-1.)*smoothstep(.05,.004,px)*(L==0?.75:1.);rough=mix(m.b,rough,.35);N=normalize(N+T*nn.x+B*nn.y);}
 else alb*=.86+.26*vn(uv*1.3)*vn(uv*5.+3.)*2.*.5+.0;
 bool snow=L==0;float dl=length(D)+1e-4;vec3 Dn=D/dl;float k=min(dl*1.4,1.);
 float w0=dot(Ng,Dn),w1=dot(N,Dn);vec3 e=E*max(1.+k*(w1-w0)*1.7,.1);vec3 hl=headlights(p,N);
 vec3 S=skyE(N)*sk;vec3 col=alb*(e+S+hl);
 if(snow){ // light leaks through the crust: warm core, blue shade; grains glint
  float back=pow(clamp(1.-abs(dot(N,V)),0.,1.),3.);col+=alb*(E*.16+S*.35)*back;col*=mix(vec3(.93,.97,1.06),vec3(1.03,1.,.96),clamp(max(E.r,.0)*2.,0.,1.));
  float nr=smoothstep(16.,1.5,dist);if(nr>.0){vec3 c=floor(p*130.);float r=h31(c);vec3 gd=normalize(vec3(h31(c+3.),h31(c+7.),h31(c+11.))-.5);vec3 H=normalize(V+mix(vec3(0,1,0),Dn,k));float gl=smoothstep(.965,.995,abs(dot(gd,H)))*step(.62,r)*smoothstep(.02,.004,px);col+=(E*1.6+uAur*2.5*sk+hl*1.2+S*.6)*gl*nr*2.2;}}
 float nv=clamp(dot(N,V),.02,1.),F=.04+.96*pow(1.-nv,5.)*(1.-rough*.75);F*=snow?.35:1.;vec3 R=reflect(-V,N);float g=1.-rough;
 vec3 env=mix(skyR(normalize(mix(R,N,rough*.6)))*sk,lvE(p+R*4.+Ng).rgb*.9,.35);if(gloss>.0){vec4 fa=lvE(p+R*9.+Ng);env=mix(env,fa.rgb*1.2+skyR(R)*fa.a,.6*gloss);}
 col+=env*F*(.3+1.5*g*g);
 vec3 H=normalize(Dn+V);float a2=max(rough*rough,.01);a2*=a2;float nh=max(dot(N,H),0.),dn=nh*nh*(a2-1.)+1.;col+=E*k*max(w1,0.)*min(a2/(3.14*dn*dn),12.)*.06;
 return col;}
`;
const VS_TOWN = /* glsl */`in vec4 aP;in vec4 aN;in vec4 aL;in vec4 aC;uniform vec3 uO;uniform float uS;out vec3 vW,vN,vE;out vec4 vC;out float vS;flat out ivec2 vM;
void main(){vec3 w=uO+aP.xyz*uS;vW=w;vN=aN.xyz;vS=aN.w;vE=aL.rgb;vC=aC;int m=int(floor(aP.w*32767.+.5));vM=ivec2(m/256,m&255);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`;
const FS_TOWN = COMMON + SURF + /* glsl */`in vec3 vW,vN,vE;in vec4 vC;in float vS;flat in ivec2 vM;out vec4 o;uniform float uME;
void main(){vec3 N=normalize(vN);if(!gl_FrontFacing)N=-N;vec3 tint=srgb(vC.rgb);float dist=distance(cameraPosition,vW);
 if(vC.a>.004){float e=vC.a*15.94;float tw=.86+.14*sin(uTime*(1.+3.*h31(floor(vW*3.)))+40.*h31(floor(vW*3.)+2.));float mx=max(tint.r,max(tint.g,tint.b));vec3 c=mix(tint/max(mx,.02),vec3(1.,.93,.8),.12*smoothstep(4.,10.,e))*mx*e*tw;o=vec4(applyFog(c,vW,.75),1.);return;}
 int L=vM.x;float wall=step(abs(N.y),.6);vec3 T=normalize(vec3(N.z,0.,-N.x)+vec3(1e-4,0.,0.)),B=vec3(0,1,0);vec2 uv;
 if(wall>.5)uv=vec2(dot(vW,T),vW.y);else if(L==0){T=vec3(1,0,0);B=vec3(0,0,-1);uv=vec2(vW.x,-vW.z);}else{vec2 g=normalize(N.xz+1e-4);T=vec3(g.y,0.,-g.x);B=normalize(cross(N,T));uv=vec2(dot(vW,T),dot(vW,B));}
 vec3 E=vE*vE*uME*uKE;vec3 D=lvD(vW+N*1.2);
 if(wall>.5&&L!=0){float st=vn(vec2(dot(vW,T)*1.9,vW.y*.22)),fr=smoothstep(1.7,.0,vW.y-.5*vn(vec2(dot(vW,T)*.8,3.)));tint*=.80+.34*st;tint=mix(tint,vec3(.80,.85,.92),fr*.34*vn(vec2(dot(vW,T)*3.,vW.y*4.)));} // splashed and drifted snow at the foot of walls
 o=vec4(applyFog(surface(vW,N,T,B,uv,L,tint,float(vM.y)/255.,E,vS,D,dist,0.),vW,1.),1.);}`;
const VS_KIT = /* glsl */`in vec4 _m;in vec4 iA,iB;uniform float uWarp,uTone;
vec3 bend(vec3 p,float s){vec3 q=p*vec3(.55,.42,.55)+s*vec3(37.,11.,53.);vec3 w=sin(q.yzx*2.1+s*40.)+.5*sin(q.zxy*4.3+s*91.);float k=smoothstep(0.,1.6,p.y)*.75+.25*step(.02,p.y);p.xz+=w.xz*uWarp*k*(.35+.09*p.y);p.y*=1.+w.y*uWarp*.12;float r=1.+uWarp*.55*sin(atan(p.z,p.x)*2.+s*50.)*k;p.xz*=r;p.xz+=vec2(cos(s*77.),sin(s*77.))*p.y*uWarp*.07;return p;}out vec3 vW,vN,vP,vA;out vec4 vC;flat out vec4 vM;
void main(){vec3 P0=uWarp>0.?bend(position,iB.a):position;vec4 p=instanceMatrix*vec4(P0,1.);vec3 n=mat3(instanceMatrix)*(normal/vec3(dot(instanceMatrix[0].xyz,instanceMatrix[0].xyz),dot(instanceMatrix[1].xyz,instanceMatrix[1].xyz),dot(instanceMatrix[2].xyz,instanceMatrix[2].xyz)));vec4 w=modelMatrix*p;vW=w.xyz;vN=normalize(mat3(modelMatrix)*n);vP=position*vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz));
 vec3 c=color.rgb;if(_m.z>1.5)c*=iB.rgb;else if(_m.z>.5)c*=iA.rgb;else if(_m.x>.5&&color.a<.004)c*=mix(vec3(1.),iA.rgb,uTone)*(1.+(iB.a-.5)*.22);vC=vec4(c,color.a);vM=_m;vA=vec3(_m.w/255.,iB.a,iA.a);gl_Position=projectionMatrix*viewMatrix*w;}`;
const FS_KIT = COMMON + SURF + /* glsl */`uniform float uFill;in vec3 vW,vN,vP,vA;in vec4 vC;flat in vec4 vM;out vec4 o;
void main(){vec3 N=normalize(vN);if(!gl_FrontFacing)N=-N;vec3 tint=srgb(vC.rgb);float dist=distance(cameraPosition,vW);
 if(vC.a>.004){float e=vC.a*15.94;float s=h31(floor(vW*3.));float tw=.84+.16*sin(uTime*(1.2+3.5*s)+40.*s);vec3 V=normalize(cameraPosition-vW);float mx=max(tint.r,max(tint.g,tint.b));vec3 c=mix(tint/max(mx,.02),vec3(1.,.94,.82),.16*smoothstep(4.,10.,e))*mx*e*tw*(.62+.5*abs(dot(N,V)));o=vec4(applyFog(c,vW,.75),1.);return;}
 int L=int(vM.x+.5);float wall=step(abs(N.y),.6);vec3 T=normalize(vec3(N.z,0.,-N.x)+vec3(1e-4,0.,0.)),B=wall>.5?vec3(0,1,0):normalize(cross(N,T));vec2 uv=wall>.5?vec2(dot(vP.xz,vec2(.8,.6))+dot(vP.xz,vec2(-.6,.8))*.3,vP.y):vP.xz*vec2(1.,-1.);
 vec3 q=vW+N*.9;vec4 e4=lvE(q);vec3 D=lvD(q);float ao=vA.x;float dl=dot(N,D);vec3 E=e4.rgb*max(1.+dl*1.35,.12)*ao;if(uFill>.0){vec3 ln=normalize(cross(dFdx(vP),dFdy(vP))),l0=vec3(clamp(vP.x,-1.1,1.1),1.95,2.25)-vP;float l=length(l0);if(!gl_FrontFacing)ln=-ln;E+=vec3(1.,.50,.18)*uFill*(.25+max(dot(ln,l0/l),0.))/(1.+l*l*.55)*(vP.z>.9||vP.y>1.?1.:.25);}float sk=e4.a*2.*(.55+.45*N.y)*ao;
 o=vec4(applyFog(surface(vW,N,T,B,uv,L,tint,vM.y/255.,E,min(sk,1.),D,dist,L==16?.5:0.),vW,1.),1.);}`;
const VS_GLASS = /* glsl */`in vec4 _w;in vec4 iA,iB;out vec3 vW,vN,vT;out vec2 vU;flat out vec4 vQ;flat out vec4 vI;
void main(){vec4 w=modelMatrix*instanceMatrix*vec4(position,1.);vW=w.xyz;float sx=length(instanceMatrix[0].xyz),sy=length(instanceMatrix[1].xyz);vU=uv*vec2(sx,sy);vQ=vec4(_w.xy*vec2(sx,sy),_w.zw);vN=normalize(mat3(modelMatrix)*mat3(instanceMatrix)*normal);vT=vec3(vN.z,0.,-vN.x);vI=vec4(iB.a,iA.a,iB.rg);gl_Position=projectionMatrix*viewMatrix*w;}`;
// interior mapping into Blender rooms, plus curtains, a paper star and candle arches hanging just behind the pane
const FS_GLASS = COMMON + /* glsl */`in vec3 vW,vN,vT;in vec2 vU;flat in vec4 vQ;flat in vec4 vI;out vec4 o;uniform sampler2D uRooms;
vec3 room(int i,vec3 p,vec3 v,vec3 S,float lod){vec3 iv=1./(abs(v)+1e-5)*sign(v+1e-9);vec3 t=(step(0.,v)*S-p)*iv;float k=min(t.x,min(t.y,t.z));vec3 h=clamp((p+v*k)/S,0.,1.);float s=1./(1.+h.z);vec2 q=clamp(.5+(h.xy-.5)*s,.006,.994);return textureLod(uRooms,(vec2(float(i&3),float(i>>2))+vec2(q.x,1.-q.y))/vec2(4.,2.),lod).rgb;}
float star(vec2 p,float r){float a=atan(p.y,p.x)+1.5708,n=8.;float s=6.2832/n;a=abs(mod(a+s*.5,s)-s*.5);float l=length(p);float d=l*cos(a)+l*sin(a)*2.1;return smoothstep(r,r*.86,d);}
void main(){vec3 N=normalize(vN),V=vW-cameraPosition;float dist=length(V);V/=dist;vec2 cs=vQ.xy;int st=int(vQ.z+.5);float seed=vI.x*97.+vQ.w,lit=vI.y;vec2 f=vU/cs;vec3 v=vec3(dot(V,vT),V.y,max(-dot(V,N),.03));float px=max(fwidth(vU.x),fwidth(vU.y));vec3 em;
 float h=h11(seed*1.31+floor(vW.y*.35)),h2=h11(seed*3.7+2.),h3=h11(seed*7.1+5.);
 if(st==4){ // tram: warm benches and passengers
  float iz=1./max(v.z,.12);vec2 q=vU+v.xy*2.05*iz;float w=fract(q.x/1.45),win=smoothstep(.07,.09,w)*smoothstep(.93,.91,w)*smoothstep(.10,.12,q.y)*smoothstep(1.02,1.0,q.y);
  em=vec3(.50,.25,.10)*(.45+.5*smoothstep(-.6,1.2,q.y))*(.85+.15*sin(q.x*31.));em=mix(em,vec3(.05,.09,.16)+vec3(.35,.20,.08)*pow(vn(q*vec2(3.,2.)+seed),3.),win);if(q.y>1.08)em=vec3(.95,.70,.42)*(.55+.45*smoothstep(1.7,1.08,q.y));
  vec2 b=vU+v.xy*1.45*iz;float bs=fract(b.x/1.1);float back=smoothstep(.36,.33,b.y+.10*pow(abs(bs-.5)*2.,6.))*step(.06,bs)*step(bs,.94);em=mix(em,vec3(.42,.06,.035)*(.55+.45*smoothstep(-.3,.36,b.y)),back);
  for(int k=0;k<2;k++){float dz=k==0?1.25:.55;vec2 c=vU+v.xy*dz*iz;float sl=k==0?.74:.92,id=floor(c.x/sl)+float(k)*31.+floor(seed*7.),r=h11(id*1.7+3.),r2=h11(id*3.1+7.);if(r<(k==0?.42:.55))continue;vec2 g=vec2((fract(c.x/sl)-.5)*sl+(r2-.5)*.16,c.y-.34-.12*r2);
   float hd=smoothstep(.115,.105,length(g*vec2(1.12,.92))),bd=smoothstep(.02,.0,length(max(abs(g+vec2(0.,.52))-vec2(.12,.26),0.))-.11),hat=step(.35,r2)*smoothstep(.118,.108,length((g-vec2(0.,.045))*vec2(1.,.95)))*step(.035,g.y),sc=smoothstep(.10,.09,length((g+vec2(0.,.15))*vec2(.85,1.9)));
   vec3 coat=mix(vec3(.05,.07,.11),mix(vec3(.24,.06,.04),vec3(.08,.13,.09),step(.5,fract(r*17.))),step(.5,r2)),kn=.5+.5*cos(6.28*(fract(r*37.)*.4+vec3(0.,.28,.5)));float rim=.55+.75*smoothstep(-.15,.12,g.y);em=mix(em,coat*rim,bd);em=mix(em,vec3(.55,.30,.17)*rim*.8,hd);em=mix(em,kn*vec3(.55,.28,.16)*rim,max(hat,sc));}
  vec2 lp=vU+v.xy*1.0*iz;lp=vec2((fract(lp.x/1.6)-.5)*1.6,lp.y-1.0);float l=length(lp*vec2(1.,1.35));em=mix(em,vec3(1.,.78,.48)*3.2,smoothstep(.095,.075,l));em+=vec3(1.,.55,.22)*exp(-l*5.)*.35;}
 else{
  vec3 S=st==1?vec3(cs.x,cs.y+.3,3.):vec3(max(cs.x*1.9,1.9),max(cs.y*1.35,2.),3.6);vec3 p=vec3(vU.x+(S.x-cs.x)*.5,vU.y+(S.y-cs.y)*.45,0.);int R=st==1?4+int(h2*3.99):int(h2*3.99);float lod=clamp(log2(px*512./S.x),0.,6.);
  S.z*=.8+.5*h11(seed*5.3);if(h11(seed*8.7)>.5){p.x=S.x-p.x;v.x=-v.x;}vec3 rm=room(R,p,v,S,lod);v=vec3(dot(V,vT),V.y,max(-dot(V,N),.03));rm=mix(vec3(dot(rm,vec3(.4,.45,.15))),rm,(st==1?.45:.6)+.45*h11(seed*2.9))*mix(vec3(1.06,.96,.9),vec3(.94,1.03,1.06),h11(seed*6.1));vec3 tn=mix(vec3(1.,.80,.56),vec3(1.,.90,.74),h3);float gain=st==1?2.0:st==3?1.5:(.75+1.15*h);em=rm*rm*tn*gain*2.2+rm*tn*gain*.45;
  if(st!=1){ // curtains
   float open=h3<.35?.24:h3<.75?.33:.42;float x=abs(f.x-.5);float edge=open+.05*(1.-f.y)*(1.-f.y);float cov=smoothstep(edge-.012,edge+.012,x);float fold=.66+.34*sin(vU.x*46.+sin(f.y*4.+h*20.)*1.4);vec3 cc=mix(vec3(1.,.78,.55),mix(vec3(.85,.25,.16),vec3(.9,.9,.85),step(.4,h)),h2);em=mix(em,cc*fold*vec3(1.,.72,.44)*(.55+.5*smoothstep(1.,.2,f.y))*.8*gain,cov*.95);float val=smoothstep(.80,.82,f.y+.02*sin(vU.x*30.));em=mix(em,cc*fold*vec3(1.,.72,.44)*.6*gain,val);
   vec2 q=vU+v.xy*(.12/v.z)-vec2(cs.x*.5,0.);
   if(h<.45){vec2 c=q-vec2(0.,cs.y*.60);float r=.21;float s=star(c,r);float l=length(c);em=mix(em,vec3(1.,.62,.26)*(4.6-9.*l),s);em+=vec3(1.,.50,.18)*exp(-l*7.)*.9;em=mix(em,vec3(.02),smoothstep(.006,.003,abs(c.x))*step(r*.9,c.y)*.8);} // paper star
   else if(h<.86){float e=0.,b=0.,g=0.;for(int i=-3;i<=3;i++){float X=float(i)*.082,H=.30-.055*abs(float(i));vec2 c=q-vec2(X,.10);b=max(b,step(abs(c.x),.010)*step(0.,c.y)*step(c.y,H));float fl=.88+.12*sin(uTime*(7.+float(i))+h*30.+float(i)*2.);vec2 d=(c-vec2(0.,H+.028))*vec2(1.9,1.);float l=length(d);e+=smoothstep(.026,.012,l)*fl;g+=exp(-l*22.)*fl;}float bar=step(abs(q.x),.30)*step(.08,q.y)*step(q.y,.11);float tri=step(abs(abs(q.x)*.62+q.y-.36),.012)*step(.1,q.y);em=mix(em,vec3(.16,.05,.02),max(max(b*.8,bar),tri));em+=vec3(1.,.66,.28)*e*9.+vec3(1.,.48,.15)*g*.9;}}
  else{vec2 q=vU+v.xy*(.35/v.z);for(int i=0;i<7;i++){vec2 c=q-vec2((float(i)+.5)/7.*cs.x,cs.y*(.62+.12*sin(float(i)*2.4+seed)));em=mix(em,vec3(1.,.64,.28)*4.,star(c,.10));em+=vec3(1.,.5,.2)*exp(-length(c)*14.)*.35;}float sh=step(q.y,.16+.10*h11(floor(q.x*7.)+seed));vec3 g=.5+.5*cos(6.28*(h11(floor(q.x*7.)+seed*1.7)+vec3(0.,.33,.67)));em=mix(em,mix(vec3(.6,.25,.1),g*vec3(.7,.3,.2),.6)*.9,sh);}
  em=mix(vec3(.004,.007,.014)+rm*vec3(.008,.010,.018),em,step(.5,lit));em*=.90+.10*sin(uTime*.7+seed*9.);}
 // frost creeping in from the corners
 vec2 e2=min(f,1.-f)*cs;float ed=min(e2.x,e2.y),cn=length(e2);float fn=vn(vU*14.+seed*3.)*.6+vn(vU*41.)*.4;float fr=smoothstep(.20,.02,min(ed*1.6,cn*.7)-(fn-.5)*.16)*(st==4?.4:.85)*(1.-smoothstep(.01,.05,px)*.5);
 vec3 Ng=normalize(N+vT*(h11(seed+floor(f.x*2.)*3.+floor(f.y*3.)*5.)-.5)*.05+vec3(0,1,0)*(h11(seed*2.+floor(f.x*2.)+floor(f.y*3.)*7.)-.5)*.05);vec3 R=reflect(V,Ng);float nv=clamp(dot(-V,Ng),.02,1.),F=.05+.95*pow(1.-nv,5.);vec4 a=lvE(vW+R*7.+N),b=lvE(vW+R*18.+N);vec3 rf=(a.rgb+b.rgb)*.55+skyR(R)*max(a.a,b.a);
 vec4 e4=lvE(vW+N);vec3 frost=vec3(.75,.84,.92)*(e4.rgb+skyE(N)*e4.a)+em*.42;vec3 col=mix(em*(1.-F)+rf*F*1.2,frost,fr*.8);o=vec4(applyFog(col+headlights(vW,N)*.03,vW,.9),1.);}`;
export const AURORA = /* glsl */`
uniform sampler2D uNz;uniform float uTime;
vec3 stars(vec3 d){vec3 s=vec3(0.);for(int k=0;k<2;k++){float n=k==0?90.:170.;vec3 a=abs(d);vec2 q;float f;if(a.x>a.y&&a.x>a.z){q=d.yz/a.x;f=sign(d.x);}else if(a.y>a.z){q=d.xz/a.y;f=3.*sign(d.y);}else{q=d.xy/a.z;f=5.*sign(d.z);}q=q*n+f*17.;vec2 i=floor(q),g=fract(q)-.5;vec3 r=fract(sin(vec3(dot(i,vec2(127.1,311.7)),dot(i,vec2(269.5,183.3)),dot(i,vec2(419.2,371.9))))*43758.5453);if(r.z<.90)continue;vec2 c=g-(r.xy-.5)*.7;float m=pow((r.z-.90)*10.,4.)*1.3+.05;float tw=.75+.25*sin(uTime*(1.5+r.x*4.)+r.y*40.);s+=mix(vec3(.65,.8,1.),vec3(1.,.86,.7),r.x)*exp(-dot(c,c)*(k==0?120.:90.))*m*tw;}return s;}
vec3 base(vec3 d){float y=max(d.y,0.);float az=atan(d.z,d.x);vec3 hz=mix(vec3(.060,.125,.215),vec3(.030,.085,.165),smoothstep(-1.,1.,sin(az*1.+2.)));hz=mix(hz,vec3(.30,.17,.12),pow(max(cos(az-2.35),0.),6.)*.55);vec3 c=mix(hz,vec3(.026,.060,.135),smoothstep(0.,.32,y));c=mix(c,vec3(.008,.018,.052),smoothstep(.18,.95,y));return c;}
// curtains: a warped ridge line drawn on a horizontal sheet, extruded upwards and integrated along the view ray
vec3 aurora(vec3 d,float jit,int N){if(d.y<.03)return vec3(0.);float iy=1./(d.y+.03);float t=uTime;vec3 S=vec3(0.);float fn=float(N);
 for(int i=0;i<N;i++){float s=(float(i)+jit)/fn;s=s*s;float h=1.+s*1.9;vec2 p=d.xz*h*iy;float L=length(p);
  vec4 n0=textureLod(uNz,p*.034+vec2(t*.0016,t*.0006),0.),n1=textureLod(uNz,p*.13+vec2(-t*.0042,t*.0021)+n0.rg*.5,0.);vec2 q=p+(n0.rg-.5)*7.+(n1.gb-.5)*1.7;
  float a=q.y*.62+q.x*.18+.8*sin(q.x*.33+t*.021)+.6;float k=a*.5,c0=floor(k),b=(k-c0-.5)*2.;   // a family of parallel arcs, each with its own life
  float life=.35+.65*smoothstep(.2,.8,.5+.5*sin(c0*2.4+t*.05+n0.b*4.));float line=exp(-b*b*46.)+.16*exp(-b*b*5.)*step(-.2,b);
  if(line*life<.012)continue;
  float gate=.10+.90*smoothstep(.34,.60,textureLod(uNz,p*.047+vec2(t*.0026,.31-t*.0011),0.).r);
  float ray=textureLod(uNz,vec2(q.x*.23+n1.r*.35+t*.006,c0*.37+q.y*.02+t*.002),0.).a,ray2=textureLod(uNz,vec2(q.x*.71-t*.011,c0*.21+q.y*.05),0.).b;ray=smoothstep(.28,.74,ray)*(.45+1.1*ray2);
  float lo=smoothstep(0.,.022,s-.030*ray2),up=exp(-s*(4.2-2.7*ray));
  vec3 c=mix(vec3(.12,1.,.40),vec3(.06,.78,.66),smoothstep(.04,.26,s));c=mix(c,vec3(.30,.26,.92),smoothstep(.20,.55,s));c=mix(c,vec3(.82,.16,.62),smoothstep(.50,.95,s)*.8);c+=vec3(1.1,.10,.50)*exp(-pow((s-.012)*60.,2.))*ray*.8;
  S+=c*line*(.12+1.7*ray)*gate*life*up*lo*(sqrt(s)+.10)*exp(-L*.055);}
 return S*(9.5/fn)*smoothstep(.03,.20,d.y);}
`;
export const SKY_FS = AURORA + /* glsl */`in vec3 vD;out vec4 o;uniform float uK,uQ;uniform vec3 uMoon;
void main(){vec3 d=normalize(vD);float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));vec3 c=base(d);vec3 a=aurora(d,j,int(uQ));float l=dot(a,vec3(.3,.6,.1));c+=stars(d)*smoothstep(.02,.3,d.y)*exp(-l*2.2)*1.3;
 vec2 q=d.xz/(d.y+.12);float n=texture(uNz,q*.045+uTime*.0004).r*.6+texture(uNz,q*.13-uTime*.0006).g*.4;float cl=smoothstep(.50,.72,n)*smoothstep(.0,.10,d.y)*smoothstep(.62,.12,d.y);c=mix(c,base(vec3(d.x,.12,d.z))*.75+a*.12,cl*.6);
 c+=a*uK*(1.-cl*.55);float m=dot(d,uMoon);vec3 mx=normalize(cross(uMoon,vec3(0,1,0))),my=cross(mx,uMoon);vec2 mp=vec2(dot(d,mx),dot(d,my))/.018;float disc=smoothstep(1.,.93,length(mp))*step(0.,m);float cres=smoothstep(.0,.16,length(mp-vec2(.42,.22))-.86);c+=vec3(1.,.93,.80)*disc*(cres*5.+.05)+vec3(.35,.42,.55)*(pow(max(m,0.),900.)*.30+pow(max(m,0.),60.)*.05);
 o=vec4(max(c,0.),1.);}`;
export function makeMaterials(U, tex, art) {
  const D = v => ({ value: v }), base = { uTime: U.uTime, uCitySize: U.uCitySize, uFogColor: U.uFogColor, uFogDensity: U.uFogDensity, uCarN: U.uCarN, uCarA: U.uCarA, uCarB: U.uCarB, uLVE: D(tex.lve), uLVD: D(tex.lvd), uVox: D(new THREE.Vector4(art.vox.y0-art.vox.cy/2, art.vox.cy*art.vox.ny, 0, 0)), uKE: D(2.2), uAur: D(new THREE.Vector3(.02, .1, .06)), uSkyC: D(new THREE.Vector3(.060, .115, .235)) };
  const all = [], mk = (name, vs, fs, u, o = {}) => { const m = new THREE.ShaderMaterial({ name, glslVersion: THREE.GLSL3, vertexShader: vs, fragmentShader: fs, uniforms: { ...base, ...u }, ...o }); all.push(m); return m; };
  const S = { uAlb: D(tex.alb), uNrm: D(tex.nrm) };
  return { base, all, mk, town: (o, s) => mk('nh-town', VS_TOWN, FS_TOWN, { ...S, uO: D(new THREE.Vector3(...o)), uS: D(s), uME: D(art.maxE) }), kit: mk('nh-kit', VS_KIT, FS_KIT, { ...S, uWarp: D(0), uTone: D(0), uFill: D(0) }, { vertexColors: true }), stall: mk('nh-stall', VS_KIT, FS_KIT, { ...S, uWarp: D(0), uTone: D(0), uFill: D(1.6) }, { vertexColors: true }), prop: mk('nh-prop', VS_KIT, FS_KIT, { ...S, uWarp: D(0), uTone: D(1), uFill: D(0) }, { vertexColors: true }), tree: mk('nh-tree', VS_KIT, FS_KIT, { ...S, uWarp: D(.55), uTone: D(1), uFill: D(0) }, { vertexColors: true }), pile: mk('nh-pile', VS_KIT, FS_KIT, { ...S, uWarp: D(1.), uTone: D(1), uFill: D(0) }, { vertexColors: true }), glass: mk('nh-glass', VS_GLASS, FS_GLASS, { uRooms: D(tex.rooms) }) };
}

export const VS_SIGN = /* glsl */`in vec4 a,b;in vec4 c;out vec3 vW,vN;out vec2 vU;out vec4 vC;void main(){float s=sin(a.w),k=cos(a.w);vec3 r=vec3(k,0.,-s);vN=vec3(s,0.,k);vW=a.xyz+r*position.x*b.x+vec3(0.,position.y*b.y,0.);float i=b.z;vU=vec2((mod(i,8.)+position.x+.5)/8.,(floor(i/8.)+.5-position.y)/32.);vC=c;gl_Position=projectionMatrix*viewMatrix*vec4(vW,1.);}`;
export const FS_SIGN = COMMON + /* glsl */`in vec3 vW,vN;in vec2 vU;in vec4 vC;out vec4 o;uniform sampler2D uT;void main(){float m=texture(uT,vU,-.6).r;m=smoothstep(.25,.7,m);if(m<.02)discard;vec4 e=lvE(vW+vN*.7);vec3 V=normalize(cameraPosition-vW);float g=pow(max(dot(reflect(-V,vN),normalize(lvD(vW+vN)+vN)),0.),6.);vec3 c=srgb(vC.rgb)*(e.rgb*1.35+skyE(vN)*e.a+headlights(vW,vN)+vec3(.30,.18,.08))+e.rgb*g*.6*step(.5,vC.r);o=vec4(applyFog(c,vW,1.),m);}`;
