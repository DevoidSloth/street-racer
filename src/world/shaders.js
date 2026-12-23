import * as THREE from 'three';
// Shared shading for everything the city owns: a baked, occluded 3D light volume carries all neon spill,
// glossy reflection and lit haze; the lead's ground light map adds the bounce from the wet road.
export const COMMON = /* glsl */`
precision highp sampler3D;precision highp sampler2DArray;
uniform sampler2D uLightMap;uniform sampler3D uLV,uLD;uniform float uTime,uCitySize,uWet,uFogDensity,uLVH;uniform vec3 uFogColor;
uniform int uCarN;uniform vec4 uCarA[8];uniform vec4 uCarB[8];
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
vec3 lvUv(vec3 p){return vec3(p.x/uCitySize+.5,p.y/uLVH,p.z/uCitySize+.5);}
vec3 irr(vec3 p){vec3 u=lvUv(p);vec3 e=texture(uLV,u).rgb*.30;e/=1.+.16*max(e.r,max(e.g,e.b));return e*smoothstep(1.12,.9,u.y)*step(abs(u.x-.5),.5)*step(abs(u.z-.5),.5);}
vec4 ldir(vec3 p){vec3 d=texture(uLD,lvUv(p)).rgb*2.-1.;float l=length(d)+1e-4;return vec4(d/max(l,.05),clamp(l,0.,1.));}
const vec3 SKY=vec3(.020,.026,.052);
vec3 skyGlow(vec3 d){return mix(vec3(.085,.050,.085),vec3(.016,.021,.040),smoothstep(-.05,.55,d.y));}
// blurred view of the street along a direction: what a rough or wet surface reflects
vec3 glossy(vec3 p,vec3 r,float rough){float k=mix(1.,1.7,rough);vec3 a=irr(p+r*4.5*k),b=irr(p+r*13.*k),c=irr(p+r*27.*k);vec3 s=a*.42+b*.62+c*.50;return s*.42+skyGlow(r)*.55;}
vec3 lightAt(vec3 p,vec3 n,out vec4 ld){vec3 q=p+n*1.7;vec3 E=irr(q);ld=ldir(q);float w=dot(n,ld.xyz)*.5+.5;E*=mix(.55,w*w*1.55,ld.w);
 vec3 L=texture(uLightMap,p.xz/uCitySize+.5).rgb*exp(-max(p.y,0.)*.22)*(.10+.08*max(-n.y,0.)+.05*max(n.y,0.));return E*.62+L+SKY*(.55+.45*n.y)*.9;}
vec3 headlights(vec3 p,vec3 n){vec3 s=vec3(0.);for(int i=0;i<min(uCarN,3);i++){vec4 a=uCarA[i];float on=uCarB[i].w;if(on<.05)continue;vec2 f=vec2(a.z,-a.w);vec3 o=vec3(a.x+f.x*1.8,.62,a.y+f.y*1.8);vec3 d=p-o;float l=length(d);if(l>60.)continue;d/=l;float c=dot(d,normalize(vec3(f.x,-.035,f.y)));float k=smoothstep(.86,.985,c)*.75+smoothstep(.62,.95,c)*.18;s+=vec3(1.,.95,.86)*k*on*max(dot(n,-d),0.)*42./(l*l*.16+6.)*smoothstep(60.,30.,l);}return s;}
vec3 applyFog(vec3 c,vec3 p,float amt){vec3 V=p-cameraPosition;float d=length(V);float h=mix(1.,.62,smoothstep(8.,90.,p.y));float x=d*uFogDensity*h;float f=1.-exp(-x*x);
 vec3 mid=cameraPosition+V*(min(d,70.)/d)*.55;mid.y=max(mid.y,2.);vec3 hz=irr(mid);float gd=length(texture(uLightMap,p.xz/uCitySize+.5).rgb);
 vec3 fc=uFogColor*1.15+hz*.020+vec3(.010,.006,.012);return clamp(mix(c,fc,f*amt)+hz*(1.-exp(-d*.012))*.012,0.,40.);}
float flick(float mode,float s){if(mode<2.5)return 1.;if(mode<3.5)return .55+.45*sin(uTime*2.2+s*40.);if(mode<4.5){float t=uTime*1.3+s*91.;float a=h11(floor(t*11.));float b=vn(vec2(t*.45,s*7.));return b<.36?(a>.55?1.:.10):1.;}return .16+.84*step(.5,fract(uTime*.9+s));}
vec3 srgb(vec3 c){return pow(c,vec3(2.2));}
`;
const VS_SOLID = /* glsl */`
in vec4 _m;out vec3 vW,vN,vP;out vec4 vC;flat out vec4 vM;out float vAo;
void main(){vec4 p=vec4(position,1.);vec3 n=normal;vec3 c=color.rgb;
#ifdef USE_INSTANCING
 p=instanceMatrix*p;n=mat3(instanceMatrix)*n;
 #ifdef USE_INSTANCING_COLOR
 if(_m.z>.5)c*=instanceColor;
 #endif
#endif
 vec4 w=modelMatrix*p;vW=w.xyz;vN=normalize(mat3(modelMatrix)*n);vP=position;
#ifdef USE_INSTANCING
 vP*=vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz)); // back to metres
#endif
 vC=vec4(c,color.a);vM=_m;vAo=_m.w/255.;gl_Position=projectionMatrix*viewMatrix*w;}`;
const FS_SOLID = COMMON + /* glsl */`
in vec3 vW,vN,vP;in vec4 vC;flat in vec4 vM;in float vAo;out vec4 o;uniform sampler2DArray uAlb,uNrm;
// one course pattern, never the same patch twice: the sheet is shifted by whole bricks / tiles / boards from region to region, so joints stay true while stains and tones differ
const vec2 PT[16]=vec2[16](vec2(1.,10.),vec2(64.),vec2(20.,20.),vec2(8.,13.),vec2(22.,2.),vec2(64.,26.),vec2(2.,2.),vec2(2.,1.),vec2(4.),vec2(10.,10.),vec2(64.),vec2(64.),vec2(16.),vec2(12.,64.),vec2(2.),vec2(64.));
void tex2(int L,vec2 q,out vec3 a,out vec3 m){vec2 r=q*.62;float k=vn(r+float(L)*7.)*8.,i=floor(k),f=k-i;vec2 g=PT[L],s=g;if(L==2||L==3||L==7)s.y=g.y;
 vec2 oa=floor(vec2(h11(i+3.1),h11(i+17.7))*32.)/s,ob=floor(vec2(h11(i+4.1),h11(i+18.7))*32.)/s;vec2 dx=dFdx(q),dy=dFdy(q);float w=mix(smoothstep(.35,.65,f),step(.5,f),step(70.,distance(cameraPosition,vW)));
 vec2 o0=w>.996?ob:oa;bool fr=distance(cameraPosition,vW)>90.;vec3 A=textureGrad(uAlb,vec3(q+o0,float(L)),dx,dy).rgb,M=fr?vec3(.5,.5,.62):textureGrad(uNrm,vec3(q+o0,float(L)),dx,dy).rgb;
 if(w>.004&&w<.996){A=mix(A,textureGrad(uAlb,vec3(q+ob,float(L)),dx,dy).rgb,w);M=mix(M,textureGrad(uNrm,vec3(q+ob,float(L)),dx,dy).rgb,w);}
 a=A;m=M;}
const float TS[16]=float[16](3.6,3.2,2.0,2.1,3.0,2.6,3.0,2.6,6.,3.0,1.4,3.,.9,2.2,.62,1.3);
void main(){vec3 N=normalize(vN);if(!gl_FrontFacing)N=-N;vec3 V=cameraPosition-vW;float dist=length(V);V/=dist;vec3 tint=srgb(vC.rgb);
 if(vC.a>.004){ // tubes, strips, lamps
  #ifdef INST
  float fl=1.;
  #else
  float fl=flick(vM.z,h31(floor(vW*.5)+.5));if(vM.z>4.5)fl=.12+.88*step(.45,fract(uTime*.8-(vW.x+vW.z+vW.y*.6)*.11));
  #endif
  float e=vC.a*15.94;float c=clamp(dot(N,V),0.,1.);float mx=max(tint.r,max(tint.g,tint.b));vec3 hue=tint/max(mx,.02);float hot=smoothstep(4.5,9.,e)*pow(c,1.6);
  vec3 col=mix(hue,vec3(1.),.10+.42*hot)*mx*e*(.55+.75*c)*fl;o=vec4(applyFog(col*1.15,vW,.8),1.);return;}
 int L=int(vM.x+.5);vec3 alb=tint*.62,Ng=N;float rough=vM.y/255.;float wall=step(abs(N.y),.55);
 vec3 T=normalize(vec3(N.z,0.,-N.x)+vec3(1e-4,0.,0.));
 #ifdef INST
 vec3 sp=vP;vec3 an=abs(N);vec2 uv=wall>.5?vec2(dot(vP,vec3(.8,0.,.6)),vP.y):vP.xz;
 #else
 vec2 uv=wall>.5?vec2(dot(vW,T),vW.y):vW.xz;
 #endif
 if(L<16){float s=TS[L];vec2 q=uv/s;q.y=-q.y;vec3 a,m;
 #ifdef INST
 a=texture(uAlb,vec3(q,float(L))).rgb;m=texture(uNrm,vec3(q,float(L))).rgb;
 #else
 tex2(L,q,a,m);
 #endif
 alb*=a;vec2 nn=(m.rg*2.-1.)*smoothstep(90.,12.,dist);rough=m.b*mix(1.,rough*2.,.35);
  if(wall>.5)N=normalize(N+T*nn.x+vec3(0,1,0)*nn.y);else N=normalize(N+vec3(nn.x,0.,-nn.y)*sign(N.y));}
 else{float g=texture(uAlb,vec3(uv*.23+vn(uv*.31)*.9,1.)).g;alb*=.72+.5*g;}
 float gr=1.;
 #ifndef INST
 if(wall>.5){float big=vn(vec2(dot(vW,T)*.21,vW.y*.09)),st=texture(uAlb,vec3(dot(vW,T)*.17,-vW.y*.021,1.)).g;gr=mix(1.,smoothstep(.16,.58,st)*.75+.35,.85)*(.62+.55*big);gr*=mix(.55,1.,smoothstep(0.,2.4,vW.y));alb=mix(alb*vec3(.80,.76,.70),alb,clamp(gr,0.,1.))*clamp(gr,.25,1.15);float wet=uWet*smoothstep(.55,.2,st)*.8;rough=mix(rough,.16,wet);alb*=1.-.3*wet;
  float hx=dot(vW,T);vec2 c=floor(vec2(hx/5.3,vW.y/4.1)),cf=fract(vec2(hx/5.3,vW.y/4.1));float hc=h21(c+floor(vW.xz*.004)*3.);
  if(hc>.80&&dist<120.){vec2 z=abs(cf-.5-vec2(h11(hc*91.)-.5,h11(hc*37.)-.5)*.4);float ed=vn(vec2(hx,vW.y)*2.3)*.05;float pt=smoothstep(.012,-.012,max(z.x-.09-.12*h11(hc*11.),z.y-.08-.10*h11(hc*23.))+ed-.03);alb=mix(alb,alb*(hc>.9?vec3(1.5,1.46,1.4):vec3(.55,.56,.6))+(hc>.9?.03:0.),pt*.65);}
  if(dist<130.){float run=vn(vec2(hx*1.9,3.))*vn(vec2(hx*7.,vW.y*.12+9.));alb*=1.-.55*smoothstep(.34,.75,run)*smoothstep(0.,6.,vW.y);}}
 else if(N.y>.5&&vW.y<.3){vec2 p=vW.xz;float r=vn(p*.17+40.),r2=vn(p*.9+7.);vec2 c=floor(p/3.4),f=fract(p/3.4);float h=h21(c);alb*=.62+.72*r;alb=mix(alb,alb*vec3(1.12,1.0,.86),smoothstep(.45,.7,vn(p*.05)));
  if(h>.72){vec2 z=abs(f-.5-(vec2(h11(h*77.),h11(h*31.))-.5)*.3);float e=smoothstep(.01,-.01,max(z.x-.10-.2*h11(h*13.),z.y-.08-.16*h11(h*19.)));vec3 ta=vec3(.055,.056,.06)*(.7+.6*vn(p*9.));alb=mix(alb,h>.88?ta:alb*.66+.012,e*.9);rough=mix(rough,.8,e*.4);}
  if(dist<40.){float gum=0.;for(int k=0;k<2;k++){vec2 q=p*(1.7+float(k))+float(k)*5.;vec2 i=floor(q);vec2 o2=vec2(h21(i),h21(i+9.));gum=max(gum,step(.55,h21(i+3.))*smoothstep(.055,.03,length(fract(q)-.15-.7*o2)));}alb*=1.-.55*gum*smoothstep(25.,8.,dist);
  float cr=abs(vn(p*.7+vn(p*2.7)*.8)-.5);alb*=1.-.55*smoothstep(.012,.0,cr)*smoothstep(.5,.62,r2)*smoothstep(40.,12.,dist);}alb*=1.-.4*smoothstep(.55,.8,vn(p*.33+91.));}
 #endif
 if(N.y>.5){float pud=vn(vW.xz*.35)*.6+vn(vW.xz*1.7)*.4;float w=uWet*(.45+.55*smoothstep(.40,.62,pud));rough=mix(rough,.09,w*.85);alb*=1.-.45*w;N=normalize(mix(N,Ng,w*.8));}
 float ao=mix(vAo*vAo,1.,.12);vec4 ld;vec3 E=lightAt(vW,mix(N,Ng,.3),ld)*ao;E+=headlights(vW,N);
 vec3 col=alb*E;float nv=clamp(dot(N,V),.02,1.);float F=.04+.96*pow(1.-nv,5.)*(1.-rough*.72);vec3 R=reflect(-V,N);
 float g=1.-rough;col+=glossy(vW+Ng*.6,normalize(mix(R,Ng,rough*.55)),rough)*F*(.35+1.5*g*g)*ao;
 if(dist<140.){vec3 H=normalize(ld.xyz+V*1.001+1e-4);float a2=max(rough*rough,.012);a2*=a2;float nh=max(dot(N,H),0.),dn=nh*nh*(a2-1.)+1.;col+=irr(vW+Ng*1.7)*ld.w*max(dot(N,ld.xyz),0.)*min(a2/(3.14*dn*dn),14.)*.045*ao;}
 o=vec4(applyFog(col,vW,1.),1.);}`;
const VS_WIN = /* glsl */`in vec4 _w;in vec4 _m;out vec3 vW;out vec2 vU;flat out vec4 vQ;flat out vec3 vN;flat out vec4 vM;
void main(){vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vU=uv;vQ=_w;vM=_m/255.;vN=normalize(normal);gl_Position=projectionMatrix*viewMatrix*w;}`;
// interior mapping into pre-projected Blender rooms; back wall sits at half size in the picture
const FS_WIN = COMMON + /* glsl */`
in vec3 vW;in vec2 vU;flat in vec4 vQ,vM;flat in vec3 vN;out vec4 o;uniform sampler2D uRooms;
vec3 room(int i,vec3 p,vec3 v,vec3 S,float lod,float mir){if(mir>.5){p.x=S.x-p.x;v.x=-v.x;}vec3 iv=1./(abs(v)+1e-5)*sign(v+1e-9);vec3 t=(step(0.,v)*S-p)*iv;float k=min(t.x,min(t.y,t.z));vec3 h=(p+v*k)/S;h=clamp(h,0.,1.);float s=1./(1.+h.z);vec2 q=.5+(h.xy-.5)*s;q=clamp(q,.006,.994);return textureLod(uRooms,(vec2(float(i&3),float(i>>2))+vec2(q.x,1.-q.y))/vec2(4.,8.),lod).rgb;}
void main(){vec3 N=vN,V=vW-cameraPosition;float dist=length(V);V/=dist;vec3 T=normalize(vec3(N.z,0.,-N.x));vec2 cs=vQ.xy;float st=vQ.z,seed=floor(vQ.w),lit=fract(vQ.w)/.99;int style=int(st+.001);
 vec2 fw=fwidth(vU);float px=max(fw.x,fw.y);vec2 c=floor(vU),f=fract(vU);vec3 v=vec3(dot(V,T),V.y,max(-dot(V,N),.02));
 vec3 em=vec3(0.);float glass=1.;vec3 solid=vec3(-1.);
 if(style==5){ // skyline: every tower has its own window rhythm, light temperature, dark floors, lit crown and facade lighting
  float kd=floor(vM.x*255.+.5),cr=vM.y,ac=vM.z,h0=vM.w;vec2 g=c,gf=f;if(kd==1.){g.x=floor(vU.x*.5);gf.x=fract(vU.x*.5);}else if(kd==2.){g.y=floor(vU.y*.5);}else if(kd==3.){float s=h21(vec2(g.y,seed));g.x=floor(vU.x/(2.+floor(s*3.)));gf.x=fract(vU.x/(2.+floor(s*3.)));}
  float r=h21(g+seed*3.7),r2=h21(vec2(floor(g.x/(2.+floor(h0*6.)))+seed,floor(g.y/(1.+floor(cr*3.))))),r3=h21(vec2(g.y+seed*1.7,3.));float cl=vn(vec2(g.x*.21+seed,g.y*.13));
  float on=step(1.-lit*.85,r*.45+r2*.3+cl*.35);if(r3>.93)on=1.;if(r3<.06)on=0.;float ht=vU.y/vQ.y;
  vec3 k0=mix(vec3(1.,.62,.30),vec3(1.,.84,.62),h0),k1=mix(vec3(.55,.78,1.),vec3(.80,1.,.92),fract(h0*7.));vec3 k=mix(k0,k1,step(.35+.5*cr,h21(vec2(seed,floor(g.y/(2.+floor(ac*7.)))))));k=mix(k,vec3(1.,.35,.7),step(.985,r));
  vec2 aw=max(fw*.75,.03);float x0=mix(.06,.24,fract(h0*13.)),y0=mix(.12,.34,fract(ac*11.));if(kd==1.||kd==4.){y0=.02;}if(kd==3.||kd==5.){x0=.0;y0=.34;}
  float m=smoothstep(x0-aw.x,x0+aw.x,gf.x)*smoothstep(1.-x0+aw.x,1.-x0-aw.x,gf.x)*smoothstep(y0-aw.y,y0+aw.y,f.y)*smoothstep(.9+aw.y,.9-aw.y,f.y);if(x0<.01)m=smoothstep(y0-aw.y,y0+aw.y,f.y)*smoothstep(.9+aw.y,.9-aw.y,f.y);m=mix(m,.42,smoothstep(.12,.45,px));on=mix(on,lit*(.25+.6*cl),smoothstep(.45,1.3,px));
  em=k*on*m*(.35+1.3*h21(g+9.)*h21(g+2.))*1.1;vec3 b=mix(vec3(.010,.012,.020),vec3(.020,.018,.024),h0)+skyGlow(vec3(0,.1,0))*.10;
  vec3 hu=.5+.5*cos(6.2832*(ac+vec3(0.,.33,.67)));hu=hu*hu*1.2;float top=smoothstep(vQ.y-3.-9.*cr,vQ.y,vU.y);
  if(kd==6.){float ln=smoothstep(.10+fw.x,.02,abs(f.x-.5));em=em*.35+hu*mix(ln,.12,smoothstep(.2,.6,px))*(.35+.65*smoothstep(.2,1.,fract(ht*1.3-uTime*.05-h0)))*1.6;} // LED fins breathing upwards
  if(kd==7.){float w=.5+.5*sin(vU.x*.55+vU.y*.32+uTime*.6+h0*30.);w*=.5+.5*sin(vU.y*.21-uTime*.4);em=em*.25+mix(hu,hu.zxy,w)*w*m*1.3;} // media facade
  if(cr>.45)em+=mix(hu,vec3(1.),.25)*top*top*(cr>.8?1.9:.9)*(.35+.65*m);
  float d=dist*uFogDensity*.30;float fo=1.-exp(-d*d);o=vec4(mix(b+em,uFogColor*1.5+vec3(.022,.012,.026),clamp(fo+.18*(1.-smoothstep(0.,60.,vW.y)),0.,.93)),1.);return;}
 float kv=vM.x,fv=vM.y,pv=vM.z;float k=style==0?max(1.,floor(mix(3.4,8.,kv)/cs.x+.5)):style==4?1.:max(1.,floor(3.2/cs.x+.3));if(style==3||style==6)k=1.;
 float ru=vU.x/k;vec2 rc=vec2(floor(ru),c.y);vec2 rf=vec2(fract(ru),f.y);vec3 S=vec3(cs.x*k,cs.y,style==3?4.4:style==6?3.:4.6);
 float h=h21(rc+seed*1.31),h2=h21(rc*1.7+seed+7.),h3=h21(rc*2.3+seed+17.),fl=h21(vec2(c.y*3.1,seed));
 float cl=vn(rc*vec2(.37,.29)+seed*3.1);float on=style==3?1.:step(1.-lit,mix(mix(h,fl,style==0?.15+.5*pv:.12*pv),cl,.30));if(style!=3&&h21(vec2(seed*2.3,rc.y))>.95)on=style==0?1.:on;int R;float gain;vec3 tn=vec3(1.);
 if(style==3){R=int(fract(st)*100.+.5);gain=1.3+.9*kv;tn=mix(vec3(1.1,.92,.76),vec3(.88,1.,1.08),pv);}
 else if(style==0){int a[8]=int[8](0,0,5,1,6,7,24,25);R=a[int(h2*7.99)];if(h2<.35&&fl>.3)R=0;gain=.55+1.0*h3;tn=mix(vec3(1.,.82,.60),vec3(.76,.93,1.),smoothstep(.25,.6,fl*.6+kv*.5));}
 else if(style==1||style==6){int a[10]=int[10](2,3,26,4,14,27,28,2,29,3);R=a[int(h2*9.99)];gain=.5+1.2*h3;float th=fract(h3*7.3+kv);tn=th<.36?vec3(1.,.76,.48):th<.6?vec3(1.,.92,.78):th<.78?vec3(.84,1.,.90):th<.9?vec3(.80,.90,1.15):mix(vec3(1.2,.45,.75),vec3(.45,.7,1.3),step(.5,h2));}
 else{int a[14]=int[14](7,11,10,14,5,30,12,8,16,20,21,31,18,28);R=a[int(h2*13.99)];gain=.8+1.4*h3;tn=mix(vec3(1.),vec3(1.1,.85,.7),h*pv);}
 float lod=clamp(log2(dist*.55/max(min(S.x,S.y),1.)),0.,6.);
 vec3 rm=room(R,vec3(rf.x*S.x,rf.y*S.y,0.),v,S,lod,step(.5,h21(rc+seed*5.1+2.)));rm=mix(rm,rm*rm*1.6+rm*.25,.45);
 em=rm*tn*gain*on+vec3(.003,.004,.006)*(1.-on);
 // curtains, blinds, posters stuck on the pane
 if(style==1){float cu=h21(rc+seed*2.7+3.);if(cu<.62){float open=cu<.24?0.:cu<.5?.28:.44;float x=abs(rf.x-.5);float cov=smoothstep(open-.02,open+.02,x);float fold=.72+.28*sin(rf.x*S.x*26.+sin(rf.y*5.+h*20.)*1.1);float ch=h21(rc*3.1+seed+5.);vec3 cc=ch<.34?vec3(1.,.74,.46):ch<.5?vec3(.95,.48,.42):ch<.62?vec3(.55,.80,.98):ch<.74?vec3(.62,.92,.60):ch<.84?vec3(.98,.86,.62):ch<.92?vec3(.82,.60,.95):vec3(1.,.95,.88);if(ch>.6)fold=mix(fold,step(.5,fract(rf.x*S.x*3.+ (ch>.8?rf.y*S.y*3.:0.))),.22);vec3 lt=cc*tn*fold*(.35+.65*smoothstep(1.1,.2,rf.y))*.42*gain*on;em=mix(em,lt+vec3(.004),cov*.94);}
  float tv=h21(rc+seed*9.7);if(tv>.93&&on>.5)em*=mix(vec3(.35,.6,1.2),vec3(.8,.5,1.1),vn(vec2(uTime*2.3,tv*90.)))*(.55+.7*vn(vec2(uTime*5.,tv*50.)));
  if(tv<.10&&on>.5&&dist<90.){vec2 q=vec2((rf.x-.24-.5*h2)*S.x,(f.y-.17)*cs.y);if(tv<.05)q.x=-q.x;float bd=length(vec2(q.x*1.15,q.y-.10)*vec2(1.,.8))-.12,hd=length(q-vec2(.09,.28))-.075;float er=max(abs(q.x-.09-.035*sign(q.x-.09))-.018,abs(q.y-.35)-.045);float tl=max(abs(q.x+.16+.05*sin(q.y*14.))-.018,abs(q.y-.08)-.12);em=mix(em,vec3(.004,.004,.005),smoothstep(.012,-.008,min(min(bd,hd),min(er,tl))));}}
 else if(style==0&&h2>.25){float b=.15+.65*h21(rc+seed+31.);float cov=smoothstep(1.-b-.01,1.-b+.01,rf.y);float sl=mix(.55+.45*step(.35,fract(vU.y*cs.y*16.)),.8,smoothstep(.02,.10,px));em=mix(em,vec3(.85,.86,.82)*tn*sl*.24*gain*on,cov*.88);}
 if(style==4){float s=smoothstep(.1,.16,f.y)*smoothstep(.95,.88,f.y);em=vec3(.80,1.,.86)*(.55+.35*f.y)*s*(.5+.5*h3)*on;}
 // frames
 vec2 e=vec2(f.x*cs.x,f.y*cs.y),ei=cs-e;float fr=0.;float aa=max(fw.x*cs.x,.004);
 #define LN(x,w) (1.-smoothstep(w,w+aa,x))
 if(style==1||style==2){fr=max(LN(min(e.x,ei.x),.05),LN(min(e.y,ei.y),.06));float q=floor(fv*6.);if(q<2.)fr=max(fr,LN(abs(e.x-cs.x*.5),.028));else if(q<3.)fr=max(fr,max(LN(abs(e.x-cs.x*.33),.022),LN(abs(e.y-cs.y*.72),.022)));else if(q<4.)fr=max(fr,max(LN(abs(e.x-cs.x*.5),.02),max(LN(abs(e.y-cs.y*.38),.02),LN(abs(e.y-cs.y*.66),.02))));else if(q<5.)fr=max(fr,LN(abs(e.y-cs.y*.5),.03));}
 else if(style==0)fr=max(LN(min(e.x,ei.x),.03),max(LN(min(e.y,ei.y),.05),LN(abs(e.y-cs.y*mix(.3,.8,fv)),.02)));
 else if(style==4)fr=LN(min(e.x,ei.x),.07);
 fr*=1.-smoothstep(.2,.7,px)*.6;
 vec3 Nw=vec3(0.);if(style==6){float r=length((f-.5)*vec2(cs.x/cs.y,1.));fr=smoothstep(.40,.41,r);solid=vec3(.50,.49,.46)*(.8+.2*smoothstep(.47,.42,r));em*=smoothstep(.41,.38,r);}
 // glass: every pane sits at a slightly different angle, so reflections break up
 float ph=h21(c*1.9+seed);vec3 Ng=normalize(N+T*(ph-.5)*.05+vec3(0,1,0)*(h21(c+seed+3.)-.5)*.045+T*(vn(vU*3.1+seed)-.5)*.018);float drip=vn(vec2(vU.x*cs.x*18.,vW.y*1.3+uTime*.25))*vn(vec2(vU.x*cs.x*7.,vW.y*.7));Ng=normalize(Ng+T*(drip-.25)*.05*uWet);
 vec3 Rf=reflect(V,Ng);float nv=clamp(dot(-V,Ng),.02,1.),F=.055+.945*pow(1.-nv,5.);vec3 rf3=glossy(vW+N*.8,Rf,.0)*1.35;float ed=smoothstep(0.,.35,min(e.y,ei.y))*.35+.65;
 vec3 col=em*(1.-F)*mix(1.,.88,drip*uWet)*(.75+.25*ed)+rf3*F*1.25*ed;
 vec4 ld;vec3 E=lightAt(vW,N,ld);vec3 fc=solid.x>=0.?solid:vec3(.045,.05,.055);col=mix(col,fc*E+rf3*.05,fr);
 col+=headlights(vW,N)*.03;
 o=vec4(applyFog(col,vW,1.),1.);}`;
const VS_SIGN = /* glsl */`in vec4 _m;in vec4 _w;out vec3 vW,vN;out vec2 vU;out vec4 vC;flat out vec4 vM,vR;
void main(){vec4 p=vec4(position,1.);vec3 n=normal;
#ifdef USE_INSTANCING
 p=instanceMatrix*p;n=mat3(instanceMatrix)*n;
#endif
 vec4 w=modelMatrix*p;vW=w.xyz;vN=normalize(n);vU=uv;vC=color;vM=_m;vR=_w;gl_Position=projectionMatrix*viewMatrix*w;}`;
const FS_SIGN = COMMON + /* glsl */`
in vec3 vW,vN;in vec2 vU;in vec4 vC;flat in vec4 vM;flat in vec4 vR;out vec4 o;uniform sampler2D uBoards;
vec3 art(vec2 q){q=clamp(q,.003,.997);return textureGrad(uBoards,vR.xy+q*vR.zw,dFdx(q)*vR.zw,dFdy(q)*vR.zw).rgb;}
vec3 hue(float h){vec3 c=.5+.5*cos(6.2832*(h+vec3(0.,.33,.67)));return c*c;}
vec3 gen(float s,vec2 q,float asp){float t=uTime;vec2 p=(q-.5)*vec2(asp,1.);float a=h11(s*17.3),b=h11(s*41.9);int k=int(h11(s*97.1)*8.);vec3 A=hue(a),B=hue(a+.25+.3*b),c=vec3(0.);
 if(k==0){float x=q.x*24.*max(asp,.6),i=floor(x);float h=.12+.8*vn(vec2(i*1.7+s*9.,t*2.6))*vn(vec2(i*.3,t*.7+3.));float y=1.-q.y;c=mix(A,B,y)*step(y,h)*step(.18,fract(x))*step(.25,fract(y*26.));}
 else if(k==1){float d=length(p-vec2(sin(t*.3+s),cos(t*.23))*.2);c=mix(A,B,.5+.5*sin(t*.4))*smoothstep(.72,.9,sin(d*(16.+20.*b)-t*2.2))+B*.05;}
 else if(k==2){float v=vn(p*3.+t*.25+s*50.)+.5*vn(p*7.-t*.4);c=mix(A,B,smoothstep(.4,1.1,v))*smoothstep(.35,1.2,v)*1.2;}
 else if(k==3){for(int i=0;i<5;i++){float f=float(i);vec2 o2=vec2(sin(t*.31*(1.+f*.2)+f*2.+s*9.)*asp*.42,cos(t*.27*(1.+f*.13)+f*4.)*.4);float d=length(p-o2)-.05-.06*h11(f+s);c+=mix(A,B,f*.25)*(smoothstep(.01,-.01,d)*.8+.012/(abs(d)+.02));}}
 else if(k==4){float g=smoothstep(.0,.04,abs(fract((p.x+p.y)*5.*(1.+b)-t*.35)-.5)-.22);c=mix(A*.8,B*.12,g);}
 else if(k==5){vec2 z=p*rotate2(t*.1+s);float g=max(abs(z.x),abs(z.y));c=mix(A,B,fract(g*3.-t*.2))*smoothstep(.4,.5,fract(g*6.-t*.8));}
 else if(k==6){float y=q.y*9.,i=floor(y);float x=q.x*asp*7.+t*(.6+1.4*h11(i+s*7.))*(h11(i*3.+s)>.5?1.:-1.);float w=step(.42,h21(vec2(floor(x*2.6),i+s*30.)))*step(.2,fract(y));c=mix(A,B,h11(i+s*70.))*w*.9;}
 else{float h=.32+.10*vn(vec2(p.x*3.+t*.12,s))+.18*vn(vec2(p.x*1.1+t*.05,s+4.));float y=.5-q.y+.35;c=mix(B*.9,A*.35,smoothstep(0.,1.,1.-q.y));float d=length(p-vec2(.2*asp*(b-.5),-.12));c=mix(c,vec3(1.,.9,.75),smoothstep(.16,.155,d)*step(.0,fract(q.y*30.+.0)-smoothstep(-.15,.05,p.y+.12)*.8));c*=mix(.10,1.,smoothstep(-.005,.005,.86-q.y-h*.6));}
 return c;}
void main(){vec3 N=normalize(vN),V=cameraPosition-vW;float dist=length(V);V/=dist;float e=vC.a*8.;int mode=int(vM.x+.5);vec3 col;float gl=1.;vec4 ld;vec2 q=(vU-vR.xy)/vR.zw;
 if(vM.y>.5){ // LED wall
  float asp=max(vC.r*8.,.2),ph=vM.z/255.*7.13+vM.w/255.;
  float cyc=9.+7.*h11(ph*3.),T=uTime/cyc+ph*9.,s=floor(T),t=fract(T);bool one=mod(s,2.)<.5;float gA=one?0.:1.;
  float w=smoothstep(.93,1.,t);float ty=h11(s+ph*50.);vec2 qa=q,qb=q;float m;if(ty<.3)m=step(q.x+.06*sin(q.y*30.),w*1.1-.03);else if(ty<.6)m=step(h21(floor(q*vec2(16.,16./asp))+s),w);else if(ty<.8){m=step(1.-w,q.y);qa.y=q.y+w;qb.y=q.y-(1.-w);}else m=step(length((q-.5)*vec2(asp,1.)),w*max(asp,1.)*.75);
  float gz=step(.988,h11(floor(uTime*7.)+ph*31.));qa.x+=gz*(h11(floor(q.y*24.)+floor(uTime*20.))-.5)*.08;qa=(qa-.5)*(1.-.035*t)+.5;
  float R=vC.g*640.;vec2 res=asp>1.?vec2(R,floor(R/asp)):vec2(floor(R*asp),R);vec2 pc=q*res;float lod=max(fwidth(pc.x),fwidth(pc.y));vec2 sn=(floor(pc)+.5)/res;float sh=1.-smoothstep(.35,.8,lod);
  vec2 ua=mix(qa,qa+sn-q,sh),ub=mix(qb,qb+sn-q,sh);bool nA=vR.z<1e-4;float sg=ph*3.7+floor(s*.5)*.618;vec3 A=(one&&!nA)?art(ua):gen(sg+(nA?gA*.31:0.),ua,asp),B=(one||nA)?gen(sg+(nA?.31*(1.-gA)+gA*.618:0.),ub,asp):art(ub);col=mix(A,B,m);col=pow(col,vec3(1.18))*1.12;
  vec2 pf=fract(pc)-.5;float dotm=smoothstep(.52,.30,length(pf))*1.75;col*=mix(1.,dotm,sh);col*=.93+.07*sin(q.y*res.y*.35-uTime*9.);vec2 md=fract(q*floor(res/40.)+.0);col*=1.-.22*min(step(.985,md.x)+step(.985,md.y),1.);
  vec2 cab=floor(q*floor(res/40.));float bad=step(.985,h21(cab+floor(ph*900.)));col*=1.-bad*(.6+.4*step(.5,fract(uTime*3.+cab.x)));
  float an=max(dot(N,V),0.);col*=e*(.45+.55*smoothstep(0.,.5,an));gl=.35;
 }else{vec3 t=art(q);if(e<.65)col=t*(lightAt(vW,N,ld)*.8+e*.55);else{float L=max(t.r,max(t.g,t.b));col=t*e*(.75+.35*L*L);}}
 vec3 R=reflect(-V,N);float F=.04+.5*pow(1.-clamp(dot(N,V),0.,1.),5.);col+=glossy(vW+N*.7,R,.1)*F*gl;o=vec4(applyFog(col,vW,.9),1.);}`.replace('rotate2(t*.1+s)', 'mat2(cos(t*.1+s),-sin(t*.1+s),sin(t*.1+s),cos(t*.1+s))');
// ---------------- composed signs: a procedural face ...
const VS_PANEL = /* glsl */`in vec4 _m;in vec4 _w;out vec3 vW,vN;out vec2 vU;out vec4 vC;flat out vec4 vM,vQ;
void main(){vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vN=normalize(normal);vU=uv;vC=color;vM=_m;vQ=_w;gl_Position=projectionMatrix*viewMatrix*w;}`;
const UNP = /* glsl */`vec3 unp(float f){return srgb(vec3(floor(f/65536.),mod(floor(f/256.),256.),mod(f,256.))/255.);}
float state(float m,float s){if(m<.5||m>2.5&&m<3.5)return 1.;if(m<1.5)return 0.;if(m<2.5)return flick(4.,s);if(m<4.5)return step(.4,fract(uTime*(.4+.5*s)+s));if(m<5.5)return .55+.45*sin(uTime*(1.2+s)+s*40.);return 1.;}`;
const FS_PANEL = COMMON + UNP + /* glsl */`
in vec3 vW,vN;in vec2 vU;in vec4 vC;flat in vec4 vM,vQ;out vec4 o;
void main(){vec3 N=normalize(vN),V=cameraPosition-vW;float dist=length(V);V/=dist;vec2 S=vQ.xy,p=vU,hs=S*.5,q=p/S+.5;int pat=int(vM.x+.5);float wr=vM.y/255.,sd=vM.z/255.,md=mod(vQ.w,10.),rad=floor(vQ.w/10.)/100.;float lo=min(S.x,S.y);vec3 A=srgb(vC.rgb),B=unp(vQ.z);float e=vC.a*6.375;float px=max(length(dFdx(p)),length(dFdy(p)));
 vec2 dq=abs(p)-hs+rad;float bx=length(max(dq,0.))+min(max(dq.x,dq.y),0.)-rad;if(rad>.001&&bx>0.)discard;float ed=-bx;
 #define ST(a,x) smoothstep((a)-px,(a)+px,x)
 vec3 c=A;float glo=0.,rough=.25,k;vec3 xt=vec3(0.);
 if(pat==1)c=mix(c,B,ST(lo*.035,ed)*(1.-ST(lo*.075,ed)));
 else if(pat==2)c=mix(c,B,max(ST(lo*.03,ed)*(1.-ST(lo*.05,ed)),ST(lo*.075,ed)*(1.-ST(lo*.13,ed))));
 else if(pat==3)c=mix(c,B,1.-ST(S.y*.13,min(q.y,1.-q.y)*S.y));
 else if(pat==4)c=mix(B,A,smoothstep(.05,.95,q.y));
 else if(pat==5)c=mix(A,B,smoothstep(.1,1.,q.x));
 else if(pat==6){k=min(q.x,1.-q.x)*S.x;c=mix(c,B,(1.-ST(S.y*.5,k+p.y*.5))*ST(.5,fract((p.x+p.y)/(lo*.22))));}
 else if(pat==7){vec2 z=p-vec2((sd-.5)*S.x*.6,-S.y*.3);float a=atan(z.y,z.x)/6.2832*(16.+floor(sd*5.)*4.);float w=fwidth(p.x)*3./(length(z)+.05);c=mix(A,mix(A,B,.55),smoothstep(.25-w,.25+w,abs(fract(a)-.5)));}
 else if(pat==8){vec2 g=p/(lo*.22);float r=1.;c=mix(A,B,.18);for(int i=0;i<3;i++){float yy=floor(g.y*2.)-float(2-i)+1.;vec2 z=vec2(fract(g.x+.5*mod(yy,2.))-.5,g.y-yy*.5);float d=length(z);float w=px/(lo*.22);if(d<.5)c=mix(A,mix(A,B,.6),smoothstep(-w,w,sin(d*31.)*.03));}}
 else if(pat==9){vec2 g=floor(p/(lo*.11));k=min(q.y,1.-q.y)*S.y;c=mix(c,B,(1.-ST(lo*.22,k))*mod(g.x+g.y,2.));}
 else if(pat==10||pat==17){float n=vn(vec2(p.x*1.3+sd*90.,p.y*26.))*.6+vn(vec2(p.x*7.,p.y*70.+sd*50.))*.4;if(pat==10){float pl=floor(p.y/.18+sd*9.);c=mix(vec3(.16,.075,.03),vec3(.36,.20,.09),n)*(.7+.5*h11(pl+sd*70.));c=mix(c,A*(.5+.8*n),.45);c*=.4+.6*smoothstep(0.,.03,abs(fract(p.y/.18+sd*9.)-.5)*-1.+.5);rough=.6;}else{rough=.5;c*=.8+.4*n;}}
 else if(pat==11||pat==23){float n=vn(vec2(p.x*(pat==23?90.:2.),p.y*(pat==23?2.:2.)+sd*50.));c=A*(.7+.6*n);if(pat==11){vec2 g=vec2(p.x/max(.6,S.x/floor(S.x/1.2+1.)),p.y);c*=.55+.45*smoothstep(.0,.02+px,abs(fract(g.x+.5)-.5));}rough=.22;}
 else if(pat==12){float per=lo*.16;float d=abs(ed-lo*.07);vec2 g=ed==hs.x-abs(p.x)?vec2(p.y,0.):vec2(p.x,0.);float i=floor(g.x/per),f=(fract(g.x/per)-.5)*per;float r=length(vec2(f,d));float on=step(.4,fract(i*.25-uTime*1.4+sd));xt=mix(vec3(1.,.72,.35),B,.35)*(smoothstep(lo*.04,lo*.015,r)*5.+exp(-r/(lo*.05))*.7)*(.15+.85*on);c=mix(c,vec3(.02),(1.-ST(lo*.14,ed))*.7);}
 else if(pat==13){vec2 g=p/(lo*.26);g.x+=.5*floor(g.y);vec2 f=fract(g);float d=min(min(f.x,f.y),min(abs(f.x-f.y)*.7,min(abs(f.x-.5),abs(f.x+f.y-1.))));c=mix(mix(A,B,.6),A,smoothstep(.02,.02+px*8.,d));}
 else if(pat==14){vec2 g=p/(lo*.09);float r=length(fract(g+vec2(.5*mod(floor(g.y),2.),0.))-.5);c=mix(c,B,(1.-smoothstep(.45*q.x-px*6.,.45*q.x+px*6.,r))*.8);}
 else if(pat==15)c=mix(A,B,ST(0.,p.x*.35+p.y+(sd-.5)*S.y*.9)*.85);
 else if(pat==16){float n=floor(S.y/.32+1.);float f=fract(q.y*n);glo=.0;c*=.80+.30*exp(-pow((f-.5)*3.4,2.));float seg=floor(q.x*max(1.,floor(S.x/1.2)));float dd=step(.90,h21(vec2(seg,floor(q.y*n))+sd*70.));c*=1.-dd*.62*(.6+.4*step(.5,h11(sd*9.+seg)));}
 else if(pat==18)c=mix(c,B,smoothstep(px,-px,abs(length(p)-lo*.40)-lo*.03));
 else if(pat==19){float n=sin(p.x*22.+sd*40.+sin(p.y*3.)*.8);c*=.72+.28*n*.6;c*=.8+.3*vn(p*3.);rough=.9;}
 else if(pat==20)c=mix(c,B,1.-ST(S.y,q.x*S.x));
 else if(pat==21){vec2 g=abs(fract(p/.28)-.5);c*=.6+.6*smoothstep(.44,.5,max(g.x,g.y));}
 else if(pat==22){vec2 g=p/(lo*.17);g.y*=1.4;float r=floor(g.y);vec2 f=vec2(fract(g.x+.5*mod(r,2.))-.5,fract(g.y));c=mix(A,B,.7*smoothstep(.05+px*5.,.05,abs(length(vec2(f.x,f.y-1.))-.62)));}
 // age: grime along the lower edge, run marks, flaking, cracked or missing corner
 float n1=vn(p*2.3+sd*60.),n2=vn(p*vec2(9.,1.2)+sd*30.),n3=vn(p*14.+sd*20.);float gr=wr*(.35*smoothstep(.35,.9,n2)+.5*exp(-ed/(lo*.12))+.35*smoothstep(.55,.9,n1));
 if(pat==17||(e<.01&&wr>.55)){float fl=smoothstep(.62,.68,n1*.6+n3*.4+wr*.22-.06);c=mix(c,pat==19?c*.6:mix(vec3(.17,.075,.035),vec3(.05,.05,.052),n3)*(pat==10?.5:1.),fl);}
 c*=1.-.75*clamp(gr,0.,1.);
 float st=state(md,h11(sd*77.+floor(vW.x)));vec4 ld;vec3 E=lightAt(vW,N,ld)+headlights(vW,N);
 float L=.82+.30*smoothstep(0.,lo*.35,ed);vec3 col=c*E*.62+c*e*L*st+xt;
 vec3 R=reflect(-V,N);float F=.04+.6*pow(1.-clamp(dot(N,V),0.,1.),5.);col+=glossy(vW+N*.7,R,rough)*F*(1.-rough*.7);o=vec4(applyFog(col,vW,.95),1.);}`;
// ... and lettering cut from one distance-field atlas: ink, lit acrylic, neon tube, stroked, channel letters, LED matrix, paint
const VS_GLYPH = /* glsl */`in vec4 _m;in vec4 _w;out vec3 vW,vN;out vec2 vU;out vec4 vC;flat out vec4 vM,vQ;
void main(){vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;vN=normalize(normal);vU=uv;vC=color;vM=_m;vQ=_w;gl_Position=projectionMatrix*viewMatrix*w;gl_Position.z-=.00002*gl_Position.w;}`;
const FS_GLYPH = COMMON + UNP + /* glsl */`
in vec3 vW,vN;in vec2 vU;in vec4 vC;flat in vec4 vM,vQ;out vec4 o;uniform sampler2D uGlyphs;
float df(vec2 u){vec4 t=texture(uGlyphs,u);int pg=int(vM.y+.5);return ((pg==0?t.r:pg==1?t.g:pg==2?t.b:t.a)-.5)*.21875;} // em units, + inside
void main(){vec3 N=normalize(vN);int sty=int(vM.x+.5);float md=vM.z,sd=vM.w/255.;vec3 A=srgb(vC.rgb),B=unp(vQ.x);float e=vC.a*15.94,em=vQ.y;vec2 uu=vU;
 float d,px;vec3 col=vec3(0.);float a=0.;
 if(sty==6){vec2 g=vU*4096./3.2;vec2 i=floor(g);float l=length(fwidth(g));vec2 f=fract(g)-.5;px=.0001;d=df((i+.5)*3.2/4096.);float s=1.-smoothstep(.4,.9,l);float on=mix(smoothstep(-.02,.02,df(vU)),step(0.,d),s);float dt=mix(.7,smoothstep(.48,.28,length(f))*1.5,s);float st=state(md,sd)*(.8+.2*sin(uTime*30.+i.y));a=on;col=A*e*dt*st;o=vec4(applyFog(col,vW,.9)*a,a);return;}
 d=df(uu);px=clamp(length(vec2(dFdx(d),dFdy(d))),.0008,.2)*.8;
 #define AA(x) smoothstep(-px,px,x)
 float st=state(md,sd);vec4 ld;vec3 E=lightAt(vW,N,ld);
 if(sty==0){a=AA(d);col=e>.01?A*(e*st+E*.4):A*E*.62;}
 else if(sty==1){a=AA(d);col=A*e*st*(.6+.5*smoothstep(0.,.05,d));}
 else if(sty==2||sty==3){float r=.016,rr=abs(d+.004)-r;float t=AA(-rr);float core=smoothstep(r,.0,abs(d+.004));float mx=max(A.r,max(A.g,A.b));vec3 h=A/max(mx,.02);vec3 on=mix(h,vec3(1.),.12+.5*core*core)*e*(.6+.6*core);vec3 of=vec3(.16,.15,.15)*E+h*.012;
  float fade=smoothstep(.02,.10,px);t=mix(t,.55*AA(d+.02),fade);on=mix(on,mix(h,vec3(1.),.2)*e*.75,fade);col=mix(of,on,st)*t;a=t;col+=h*e*st*.055*exp(-abs(d)/.035)*(1.-t);
  if(sty==3){float r2=abs(d-.045)-.009;float t2=AA(-r2)*(1.-fade);vec3 hb=B/max(max(B.r,max(B.g,B.b)),.02);col=mix(col,mix(hb,vec3(1.),.35)*e*.7*st,t2);a=max(a,t2);}}
 else if(sty==4){float so=AA(d+.055);a=so;col=mix(B,A,AA(d))*(e*st+E*.4);}
 else if(sty==5){float f=AA(d);float side=AA(d+.03);vec3 face=mix(A,vec3(1.),.15)*e*(.7+.45*smoothstep(0.,.06,d));a=side;col=mix(vec3(.02,.021,.023)*(1.+E*2.),face*st+A*E*.3,f)*side;col+=A*e*.06*st*exp(-max(-d-.03,0.)/.03)*(1.-side)*step(d,0.);}
 else if(sty==7){float w=vn(vW.xy*9.+vW.zz*9.)*.6+vn((vW.xy+vW.zz)*31.)*.4;a=AA(d)*mix(1.,smoothstep(.30,.42,w),.75)*(vQ.z>.5?.8:.96);col=A*E*.62*(.8+.3*w);}
 else{float ins=smoothstep(0.,.03,d);a=AA(d+.006);float mx=max(A.r,max(A.g,A.b));vec3 h=A/max(mx,.02);vec3 of=vec3(.16)*E+h*.012;col=mix(of,mix(h,vec3(1.),.10+.55*ins)*e*(.6+.55*ins),st)*a;col+=h*e*st*.05*exp(-max(-d,0.)/.035)*(1.-a);}
 if(sty<2||sty==4||sty==7)col*=a;
 if(a<.004&&max(col.r,max(col.g,col.b))<.002)discard;vec3 f1=applyFog(a>.004?col/a:col,vW,.9);o=vec4(a>.004?f1*a:col*exp(-distance(cameraPosition,vW)*.006),a);}`;
// leaves: alpha-tested sprays, lit through from the street side
const VS_LEAF = /* glsl */`in vec4 _m;out vec3 vW,vN,vC;out vec2 vU;out float vA;uniform float uTime;void main(){vec4 p=instanceMatrix*vec4(position,1.);float ph=p.x*.7+p.z*.9;float k=_m.x/255.;p.x+=sin(uTime*1.3+ph+position.y)*.035*k;p.z+=sin(uTime*1.7+ph*1.3)*.03*k;vec4 w=modelMatrix*p;vW=w.xyz;vN=normalize(mat3(modelMatrix)*mat3(instanceMatrix)*normal);vU=uv;vA=_m.w/255.;vC=color.rgb*instanceColor;gl_Position=projectionMatrix*viewMatrix*w;}`;
const FS_LEAF = COMMON + /* glsl */`in vec3 vW,vN,vC;in vec2 vU;in float vA;out vec4 o;uniform sampler2D uLeaf;
void main(){vec4 t=texture(uLeaf,vU);float px=max(fwidth(vU.x),fwidth(vU.y))*1024.;float al=t.a*(1.+min(px,8.)*.16);if(al<.5)discard;vec3 N=normalize(vN),V=normalize(cameraPosition-vW);if(dot(N,V)<0.)N=mix(-N,N,.35);N=normalize(N);vec4 ld;vec3 E=lightAt(vW,N,ld);vec3 E2=irr(vW-N*.6)*.5;vec3 alb=t.rgb*srgb(vC)*1.35;alb=mix(vec3(dot(alb,vec3(.3,.59,.11))),alb,.74);vec3 col=alb*(E*.8+E2*vec3(.9,1.,.5)+headlights(vW,N)*.7)*vA*vA;
 vec3 H=normalize(ld.xyz+V+1e-4);col+=irr(vW+N)*pow(max(dot(N,H),0.),26.)*.12*uWet*vA;col+=glossy(vW,reflect(-V,N),.3)*(.03+.3*pow(1.-max(dot(N,V),0.),5.))*vA;o=vec4(applyFog(col,vW,1.),1.);}`;
export function makeMaterials(U, tex) {
  const D = v => ({ value: v }), base = { uTime: U.uTime, uLightMap: U.uLightMap, uCitySize: U.uCitySize, uWet: U.uWet, uFogColor: U.uFogColor, uFogDensity: U.uFogDensity, uLV: D(tex.lv), uLD: D(tex.ld), uLVH: D(tex.lvh),
    uCarN: U.uCarN ?? D(0), uCarA: U.uCarA ?? D(Array.from({ length: 8 }, () => new THREE.Vector4())), uCarB: U.uCarB ?? D(Array.from({ length: 8 }, () => new THREE.Vector4())) };
  const mk = (name, vs, fs, u, o = {}) => { const m = new THREE.ShaderMaterial({ name, glslVersion: THREE.GLSL3, vertexShader: vs, fragmentShader: fs, uniforms: { ...base, ...u }, ...o }); return m; };
  const solid = mk('city-solid', VS_SOLID, FS_SOLID, { uAlb: D(tex.alb), uNrm: D(tex.nrm) }, { vertexColors: true });
  return { base, solid, solidInst: mk('city-solid-i', VS_SOLID, FS_SOLID, { uAlb: D(tex.alb), uNrm: D(tex.nrm) }, { defines: { INST: 1 }, vertexColors: true, side: THREE.FrontSide }),
    window: mk('city-window', VS_WIN, FS_WIN, { uRooms: D(tex.rooms) }), sign: mk('city-sign', VS_SIGN, FS_SIGN, { uBoards: D(tex.boards) }, { vertexColors: true }),
    panel: mk('city-panel', VS_PANEL, FS_PANEL, {}, { vertexColors: true, side: THREE.DoubleSide }), glyph: mk('city-glyph', VS_GLYPH, FS_GLYPH, { uGlyphs: D(tex.glyphs) }, { vertexColors: true, side: THREE.DoubleSide, transparent: true, premultipliedAlpha: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor }),
    leaf: mk('city-leaf', VS_LEAF, FS_LEAF, { uLeaf: D(tex.leaf) }, { vertexColors: true, side: THREE.DoubleSide }), mk };
}
export const SKY_FS = COMMON + /* glsl */`in vec3 vD;out vec4 o;
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.3;a*=.5;}return s;}
void main(){vec3 d=normalize(vD);float y=max(d.y,0.);float az=atan(d.z,d.x);vec3 hz=mix(vec3(.070,.036,.074),vec3(.026,.056,.082),smoothstep(-.6,.6,sin(az+.7)));hz=mix(hz,vec3(.098,.050,.026),smoothstep(.45,1.,sin(az*1.+2.6)));
 vec3 c=mix(hz,vec3(.010,.013,.028),pow(clamp(y*1.45,0.,1.),.55));vec2 p=d.xz/(y+.10);float t=uTime*.012;float n=fbm(p*.55+t),n2=fbm(p*1.7-t*1.7+n*1.4);float cl=smoothstep(.36,.80,n*.62+n2*.45);
 vec3 lit=mix(hz*1.25,vec3(.030,.032,.055),smoothstep(0.,.75,y));c=mix(c,lit*(.22+1.7*n2*n2),cl*.92*smoothstep(-.02,.10,d.y));c+=hz*.55*exp(-y*9.);
 vec3 md=normalize(vec3(.38,.60,.26));float m=dot(d,md);c+=vec3(.55,.62,.80)*(smoothstep(.99915,.9994,m)*1.6*(1.-cl*.85)+pow(max(m,0.),340.)*.16+pow(max(m,0.),26.)*.035);o=vec4(max(c,0.),1.);}`;
