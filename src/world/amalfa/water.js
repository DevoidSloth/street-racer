import * as THREE from 'three';
import { NOISE, FSQ_VS } from '../../render/glsl.js';
import { COMMON } from './glsl.js';
// wave slopes and squared slopes in one mip-mapped tile: what the mips lose becomes roughness, so the glitter path stays right at any distance
export function bakeWaves(renderer, n = 512) {
  const rt = new THREE.WebGLRenderTarget(n, n, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping }); rt.texture.anisotropy = 8;
  const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, vertexShader: FSQ_VS, fragmentShader: NOISE + `in vec2 vUv;out vec4 o;void main(){vec2 s=vec2(0.);for(int i=0;i<90;i++){float f=float(i);vec2 r=h22(vec2(f,3.7));float k=2.+floor(pow(r.x,1.6)*34.);float a=(r.y-.5)*2.6+.9;vec2 K=floor(vec2(cos(a),sin(a))*k+.5);float l=max(length(K),1.);float ph=dot(K,vUv)*6.28318+h11(f*7.3)*6.28318;float am=.42/pow(l,.62);s+=K/l*am*cos(ph+.35*sin(ph));}s*=.16;o=vec4(s,s*s);}` });
  const sc = new THREE.Scene(), q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m); q.frustumCulled = false; sc.add(q); const old = renderer.getRenderTarget(); renderer.setRenderTarget(rt); renderer.render(sc, new THREE.Camera()); renderer.setRenderTarget(old); m.dispose(); q.geometry.dispose(); return rt;
}
export function makeSea(U, sea, waves, cube, front) {
  const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...U, uSea: { value: sea }, uWv: { value: waves }, uHarb: cube, uFront: { value: front } }, vertexShader: `out vec3 vW;void main(){vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`,
    fragmentShader: COMMON + /* glsl */`in vec3 vW;out vec4 o;uniform sampler2D uSea,uWv,uFront;uniform samplerCube uHarb;
    void main(){vec2 p=vW.xz;vec3 V=cameraPosition-vW;float dist=length(V);V/=dist;vec2 su=p/960.+.5;vec3 sd=texture(uSea,clamp(su,.002,.998)).rgb;bool in_=all(lessThan(abs(su-.5),vec2(.498)));float depth=in_?sd.r*16.:16.,sh=in_?sd.g*40.:40.;if(!in_)depth=16.;
     float harb=smoothstep(330.,260.,length((p-vec2(60.,215.))*vec2(1.,1.9)))*step(150.,p.y);float amp=mix(1.,.34,harb)*mix(.55,1.,smoothstep(1.,14.,sh));
     float t=uTime;vec4 a=texture(uWv,p/31.+t*vec2(.010,.006)),b=texture(uWv,mat2(.8,.6,-.6,.8)*p/9.7+t*vec2(-.017,.021)),c=texture(uWv,mat2(.6,-.8,.8,.6)*p/143.+t*vec2(.0022,.0031)),d=texture(uWv,p.yx/3.1+t*vec2(.05,.03));
     vec4 w=vec4(1.,.75,.9,.55)*amp;vec2 s=a.xy*w.x+b.xy*w.y*mat2(.8,-.6,.6,.8)+c.xy*w.z+d.yx*w.w*.6;vec4 va=vec4(dot(a.zw-a.xy*a.xy,vec2(.5)),dot(b.zw-b.xy*b.xy,vec2(.5)),dot(c.zw-c.xy*c.xy,vec2(.5)),dot(d.zw-d.xy*d.xy,vec2(.5)));float var=dot(max(va,0.),w*w)+.00035;
     vec3 N=normalize(vec3(-s.x,1.,-s.y));float nv=max(dot(N,V),.0);nv=max(nv,.02+sqrt(var)*.45);float F=.02+.98*pow(1.-nv,5.)/(1.+18.*var);
     vec3 R=reflect(-V,N);R.y=abs(R.y)+sqrt(var)*.35;R=normalize(R);vec3 rf=skyL(R,1.5+sqrt(var)*16.);
     // the painted house fronts lie in the harbour water
     if(harb>.01&&R.z<-.02&&p.y>214.){float tt=(p.y-204.)/-R.z;float hx=p.x+R.x*tt,hy=R.y*tt;vec4 f=texture(uFront,vec2((hx+100.)/330.,.5));float so=1.+sqrt(var)*tt*.6;float m=smoothstep(f.a*40.+so,f.a*40.-so,hy-3.)*step(-98.,hx)*smoothstep(230.,215.,hx);vec3 fc=f.rgb*f.rgb*(uSunCol*.10+vec3(.16,.18,.23));float win=smoothstep(.2,.5,abs(fract(hy/3.2)-.5))*.25;fc*=.8+win;vec3 hill=vec3(.34,.24,.17)*(.5+.5*vn(vec2(hx*.09,hy*.1)));float hm=smoothstep(95.,30.,hy)*smoothstep(-90.,0.,hx)*.75;rf=mix(mix(rf,hill,hm*harb),fc,m*harb);}
     #ifdef HARB
     if(harb>.01){vec3 bc=vec3(60.,3.,236.);vec3 q=vW-bc;vec3 dr=R;float tt=60.;for(int i=0;i<4;i++){vec3 e=q+dr*tt;float dd=textureLod(uHarb,vec3(-e.x,e.y,e.z),1.).a;tt+=(dd-length(e))*.8;tt=clamp(tt,2.,400.);}vec3 e=q+dr*tt;vec4 hc=textureLod(uHarb,vec3(-e.x,e.y,e.z),1.+sqrt(var)*7.);rf=mix(rf,hc.rgb,harb);}
     #endif
     float sun=sunMap(vW+vec3(0.,.25,0.),3.);vec3 H=normalize(V+uSunDir);vec2 hs=-H.xz/max(H.y,.05)-(-N.xz/N.y)*-1.*0.;hs=vec2(-H.x,-H.z)/max(H.y,.05);vec2 dl=hs-(-N.xz/N.y)*1.;dl=vec2(H.x/H.y-N.x/N.y,H.z/H.y-N.z/N.y);float va2=var*1.3+.0006;float D=exp(-dot(dl,dl)/(2.*va2))/(6.28318*va2*pow(H.y,4.));float Fs=.02+.98*pow(1.-max(dot(V,H),0.),5.);
     vec3 sp=uSunCol*sun*D*Fs*.25/max(nv,.08)*max(uSunDir.y,.05)*.9;sp=min(sp,vec3(46.));
     vec3 li=uSunCol*sun*.20+vec3(.42,.50,.62);vec3 body=mix(vec3(.052,.21,.205),vec3(.004,.030,.046),1.-exp(-depth*.30))*li;body+=vec3(.01,.07,.06)*uSunCol*sun*.10*max(0.,s.x*1.5+.3)*pow(max(dot(-V,uSunDir)*.5+.5,0.),2.);
     vec3 col=body*(1.-F)+rf*F+sp;
     // foam: lace on the shore, streaks where swell meets rock
     float f1=vn(p*.9+vec2(t*.13,-t*.09)),f2=vn(p*3.1-t*.2),f3=vn(p*9.);float wash=.5+.5*sin(t*.55+vn(p*.05)*9.-sh*.8);float e=smoothstep(4.6,.2,sh-1.6*wash)*(1.-harb*.85);float foam=e*smoothstep(.40,.70,f1*.5+f2*.35+f3*.25);foam+=smoothstep(.9,.1,sh)*.25*(1.-harb);foam*=step(.001,1.-step(39.9,sh));vec3 fc=vec3(.80)*(uSunCol*sun*.24+vec3(.42,.47,.55)*.8);col=mix(col,fc,clamp(foam,0.,.92));
     o=vec4(fogged(col,vW),1.);}` });
  return m;
}
