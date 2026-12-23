// Offline sky + far mountains + horizon cloud sea, ray-marched once in WebGL2 -> sky.webp (log encoded HDR equirect).  usage: node pano.mjs [scale]
import { launch } from '../../city/browser.mjs'; import fs from 'fs'; import { execFileSync } from 'child_process'; import path from 'path'; import { fileURLToPath } from 'url'
import { NOISE } from '../../../src/render/glsl.js'
const D = path.dirname(fileURLToPath(import.meta.url)) + '/', sc = +(process.argv[2] ?? 1), W = 8192*sc, H = 2048*sc, T = 128
const FS = `#version 300 es
precision highp float;out vec4 o;uniform vec2 off,res;` + NOISE + `
const vec3 SUN=normalize(vec3(.865,.272,.422)),SA=normalize(vec3(.865,.150,.422));const vec3 SC=vec3(1.,.66,.36)*4.6;
const float PI=3.14159265;
vec3 dir(vec2 v){float a=(v.x-.5)*2.*PI,e=-.3+1.87*pow(v.y,1.8);return vec3(cos(a)*cos(e),sin(e),sin(a)*cos(e));}
// single scattering
vec2 rs(vec3 p,vec3 d,float r){float b=dot(p,d),c=dot(p,p)-r*r,h=b*b-c;return h<0.?vec2(1e9,-1e9):vec2(-b-sqrt(h),-b+sqrt(h));}
vec3 sky(vec3 d){const float R=6360e3,A=6420e3;vec3 p=vec3(0,R+300.,0);d.y=max(d.y,.002);d=normalize(d);float L=rs(p,d,A).y;const int N=40;float ds=L/float(N),oR=0.,oM=0.;vec3 sR=vec3(0.),sM=vec3(0.);const vec3 bR=vec3(5.8e-6,13.5e-6,33.1e-6);const float bM=16e-6;
 for(int i=0;i<N;i++){vec3 q=p+d*(float(i)+.5)*ds;float h=length(q)-R;float hr=exp(-h/8000.)*ds,hm=exp(-h/1300.)*ds;oR+=hr;oM+=hm;float l=rs(q,SA,A).y,s=l/10.,a=0.,b=0.;for(int j=0;j<10;j++){float k=length(q+SA*(float(j)+.5)*s)-R;a+=exp(-k/8000.)*s;b+=exp(-k/1300.)*s;}vec3 t=exp(-(bR*(oR+a)+bM*1.1*(oM+b)));sR+=t*hr;sM+=t*hm;}
 float m=dot(d,SA),g=.76;vec3 c=(sR*bR*(3./(16.*PI))*(1.+m*m)+sM*bM*(3./(8.*PI))*((1.-g*g)*(1.+m*m))/((2.+g*g)*pow(1.+g*g-2.*g*m,1.5)));c*=19.;float el=d.y;c=mix(c,vec3(dot(c,vec3(.3,.5,.2)))*vec3(1.22,.98,.86),.62*exp(-el*6.5));c*=vec3(1.04,.93,1.06);return c;}
float ridge(vec2 p){float a=.5,s=0.,w=1.;for(int i=0;i<9;i++){float n=1.-abs(vn2(p)*2.-1.);n*=n;n*=w;w=clamp(n*1.8,0.,1.);s+=n*a;a*=.5;p=mat2(1.6,1.2,-1.2,1.6)*p+13.7;}return s;}
const vec2 FC=vec2(.930,-.367)*15500.; // the lone volcano
float hgt(vec2 p){float r=length(p);float lo=vn2(p*.00016+3.1);float k=smoothstep(2300.,5200.,r);float base=mix(-260.,120.,lo);float m=ridge(p*.00023+4.2)*mix(560.,1750.,smoothstep(3500.,24000.,r))*(.35+.95*lo);
 float a=atan(p.y,p.x);float open=exp(-pow((a-.46)/.42,2.));m*=1.-.62*open*smoothstep(30000.,5000.,r); // let the sun through
 vec2 q=p-FC;float d=length(q);float an=atan(q.y,q.x);float cone=3050.*exp(-d/3000.)-90.;cone=min(cone,2380.-20.*vn2(q*.01));cone+=(ridge(vec2(an*3.,d*.0004))-.5)*150.*smoothstep(400.,3500.,d)*exp(-d/5000.);
 m*=1.-.8*exp(-d*d/3.2e7);return max(base+m*k-170.,cone*1.0-120.)-(1.-k)*500.;}
float hd(vec2 p){return hgt(p)+ (vn2(p*.012)-.5)*34.+(vn2(p*.04)-.5)*16.;}
// cloud sea
float seaTop(vec2 p){float n=fbm2(p*.00042+2.)*1.0+fbm2(p*.0017+9.)*.42;float b=1.-abs(vn2(p*.0030+4.)*2.-1.);vec2 q=p+vec2(vn2(p*.0016),vn2(p*.0016+9.))*260.;float bl=1.-abs(vn2(q*.0042)*2.-1.),b2=1.-abs(vn2(q*.0105+3.)*2.-1.);return -205.+n*215.+b*b*30.+bl*bl*52.+b2*b2*24.+fbm2(p*.02)*12.;}
float seaD(vec3 p){float t=seaTop(p.xz);float h=t-p.y;if(h<-30.)return 0.;float n=fbm3(p*.011)*.6+fbm3(p*.034+3.)*.4;return clamp((h+ (n-.5)*70.)/38.,0.,1.);}
float hg(float c,float g){return (1.-g*g)/(4.*PI*pow(1.+g*g-2.*g*c,1.5));}
void main(){vec2 uv=(gl_FragCoord.xy+off)/res;vec3 acc=vec3(0.);const int AA=2;for(int s=0;s<AA;s++){
 vec3 d=dir((gl_FragCoord.xy+off+(vec2(h21(gl_FragCoord.xy+off+float(s)*17.),h21(gl_FragCoord.yx+off.yx+float(s)*31.))-.5))/res);vec3 ro=vec3(120.,62.,0.);float m=dot(d,SUN);
 vec3 S=sky(d);vec3 hz=sky(normalize(vec3(d.x,.035,d.z)));
 float gl=max(m,0.);S+=SC*(pow(gl,900.)*2.2+pow(gl,90.)*.42+pow(gl,12.)*.13);
 // high clouds: rippled sheets and mares' tails lit from below the horizon side
 if(d.y>.012){for(int L=0;L<2;L++){float hh=L==0?9000.:3600.;float t=hh/ (d.y+.018);vec2 p=(d*t).xz+float(L)*7000.;vec2 q=mat2(.86,.5,-.5,.86)*p;float cv,dn;
   if(L==0){vec2 w=vec2(fbm2(q*.00005),fbm2(q*.00006+7.))*9000.;q+=w;cv=fbm2(q*vec2(.00005,.00022)+1.);float st=fbm2(q*vec2(.00013,.0011)+5.);dn=smoothstep(.46,.86,cv*.8+st*.38)*.72;}
   else{vec2 w=vec2(fbm2(q*.00020),fbm2(q*.00022+7.))*2600.;q+=w;cv=smoothstep(.44,.72,fbm2(q*.00009+4.6));float rp=.5+.5*sin(q.x*.0046+fbm2(q*.0005)*9.);float bl=fbm2(q*.0021+2.);dn=cv*smoothstep(.40,.74,bl*.75+rp*.30)*.85;}
   float fade=smoothstep(.012,.10,d.y);dn*=fade*(L==1?smoothstep(.95,.35,d.y):1.);
   vec2 sd=normalize(SUN.xz)*(L==0?500.:170.);vec2 q2=mat2(.86,.5,-.5,.86)*(p+sd);float sh=L==1?fbm2((q2+vec2(fbm2(q2*.00020),fbm2(q2*.00022+7.))*2600.)*.0021+2.):.5;float lt=L==1?clamp(.62+(fbm2(q*.0021+2.)-sh)*3.4,.10,1.35):.9;
   vec3 cs=mix(vec3(1.,.43,.27),vec3(1.,.60,.42),smoothstep(.05,.6,d.y))*SC.r*(.135*lt+1.05*hg(m,.72)*lt*(1.-dn*.55))+vec3(.27,.30,.50)*.36;
   S=mix(S,mix(cs,hz,exp(-d.y*7.)*.55),dn);}}
 // mountains
 float t=1900.,ht=-1.;float pt=t;for(int i=0;i<520;i++){vec3 p=ro+d*t;float h=p.y-hgt(p.xz);if(h<0.){float a=pt,b=t;for(int j=0;j<12;j++){float c=(a+b)*.5;vec3 q=ro+d*c;if(q.y<hd(q.xz))b=c;else a=c;}ht=b;break;}if(p.y>2600.&&d.y>0.)break;pt=t;t+=clamp(h*.32,t*.0016,t*.011);if(t>70000.)break;}
 vec3 col=S;float dist=1e6;
 if(ht>0.){dist=ht;vec3 p=ro+d*ht;float e=max(6.,ht*.0011);vec3 n=normalize(vec3(hd(p.xz-vec2(e,0))-hd(p.xz+vec2(e,0)),2.*e,hd(p.xz-vec2(0,e))-hd(p.xz+vec2(0,e))));
   float sh=1.;float st=e*3.;for(int i=0;i<36;i++){vec3 q=p+SUN*st;q.y+=6.;float h=q.y-hgt(q.xz);sh=min(sh,.5+h/(st*.05));if(h<-20.||q.y>2400.)break;st+=max(40.,h*.6);}sh=clamp(sh,0.,1.);
   float df=length(p.xz-FC);float fo=fbm2(p.xz*.02);vec3 al=mix(vec3(.050,.055,.030),vec3(.20,.075,.026),smoothstep(.40,.70,fbm2(p.xz*.0023)*.7+fo*.4)*smoothstep(900.,300.,p.y));al=mix(al,vec3(.115,.10,.10),smoothstep(.55,.35,n.y)*.8+smoothstep(500.,1000.,p.y)*.7);
   float sn=smoothstep(930.,1330.,p.y+(ridge(p.xz*.0011)-.5)*760.)*smoothstep(.30,.62,n.y+.2*fo);if(df<8000.||p.y>1150.)al=mix(al,vec3(.86,.88,.93),sn);
   vec3 c=al*(SC*max(dot(n,SUN),0.)*sh*1.05+vec3(.36,.46,.68)*(.6+.4*n.y)*1.15);
   // aerial perspective: blue first, then the glow of the horizon
   vec3 ex=exp(-ht*vec3(.55,.80,1.25)*.000085);vec3 air=mix(vec3(.30,.40,.58),hz*.95,smoothstep(4000.,42000.,ht))+SC*(pow(gl,7.)*.18+pow(gl,40.)*.25);float vf=exp(-max(p.y+60.,0.)/190.)*(1.-exp(-ht*.00016));c=c*ex+air*(1.-ex);col=mix(c,air*1.12,vf*.9);}
 // cloud sea
 if(d.y<.05){float t0=d.y<0.?max((ro.y-90.)/-d.y,700.):700.,t1=min(dist,60000.);if(d.y<-.001)t1=min(t1,(ro.y+230.)/-d.y);float T_=1.;vec3 L=vec3(0.);float tt=t0*(1.+.01*h21(gl_FragCoord.xy+off));
   for(int i=0;i<150&&tt<t1&&T_>.01;i++){vec3 p=ro+d*tt;float st=max(22.,tt*.0065);float dn=seaD(p);if(dn>0.){float ls=0.;for(int j=1;j<=5;j++){float s=float(j*j)*17.;ls+=seaD(p+SUN*s)*float(2*j-1)*17.;}
      float be=exp(-ls*.016)+.20*exp(-ls*.0035);float ph=.42+1.5*hg(m,.55);vec3 li=SC*be*ph*.34*(1.-.5*exp(-dn*3.))+vec3(.34,.42,.66)*(.20+.42*clamp((p.y-seaTop(p.xz)+80.)/80.,0.,1.));vec3 ex=exp(-tt*vec3(.6,.8,1.1)*.00007);li=li*ex+(hz*.85+SC*pow(gl,8.)*.15)*(1.-ex);float a=1.-exp(-dn*st*.022);L+=T_*a*li;T_*=1.-a;}tt+=st;}
   if(tt>=60000.*.98||(t1>=59000.&&T_>.01)){}
   col=col*T_+L;}
 acc+=col;}
 acc/=float(AA);o=vec4(clamp(log2(1.+max(acc,0.)*8.)/8.2,0.,1.),1.);}`
const b = await launch(), p = await b.newPage(); p.on('console', m => console.log(m.text())); await p.setContent('<canvas id=c></canvas>')
const raw = await p.evaluate(async ({ FS, W, H, T }) => {
  const c = new OffscreenCanvas(W, T), g = c.getContext('webgl2', { preserveDrawingBuffer: true }), sh = (t, s) => { const q = g.createShader(t); g.shaderSource(q, s); g.compileShader(q); if (!g.getShaderParameter(q, g.COMPILE_STATUS)) console.log(g.getShaderInfoLog(q)); return q }
  const P = g.createProgram(); g.attachShader(P, sh(g.VERTEX_SHADER, '#version 300 es\nvoid main(){vec2 v=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);gl_Position=vec4(v,0,1);}')); g.attachShader(P, sh(g.FRAGMENT_SHADER, FS)); g.linkProgram(P); g.useProgram(P); g.uniform2f(g.getUniformLocation(P, 'res'), W, H); const off = g.getUniformLocation(P, 'off'), out = new OffscreenCanvas(W, H), x = out.getContext('2d')
  g.viewport(0, 0, W, T); g.enable(g.SCISSOR_TEST)
  for (let y = 0; y < H; y += T) { for (let a = 0; a < W; a += 512) { g.scissor(a, 0, 512, T); g.uniform2f(off, 0, y); g.drawArrays(g.TRIANGLES, 0, 3); g.finish(); if (a % 2048 === 0) await new Promise(r => setTimeout(r)) } x.drawImage(c, 0, H-y-T) }
  const bl = await out.convertToBlob({ type: 'image/png' }), a = new Uint8Array(await bl.arrayBuffer()); let s = ''; for (let i = 0; i < a.length; i += 32768) s += String.fromCharCode(...a.subarray(i, i+32768)); return btoa(s)
}, { FS, W, H, T })
await b.close(); fs.writeFileSync(D+'work/sky.png', Buffer.from(raw, 'base64')); if (sc === 1) execFileSync('cwebp', ['-quiet', '-q', '92', '-m', '5', '-sharp_yuv', D+'work/sky.png', '-o', D+'../../../public/assets/maps/akagane/sky.webp'])
