import * as THREE from 'three';
import { FSQ_VS, NOISE } from './glsl.js';
const tri = new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1,-1,0, 3,-1,0, -1,3,0]), 3));
const cam0 = new THREE.Camera();
class Pass { constructor(fs, uniforms = {}, opt = {}) { this.u = uniforms; this.m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: FSQ_VS, fragmentShader: `in vec2 vUv;out vec4 o;\n` + fs, uniforms, depthTest: false, depthWrite: false, ...opt }); this.q = new THREE.Mesh(tri, this.m); this.q.frustumCulled = false; this.s = new THREE.Scene(); this.s.add(this.q); }
  draw(r, rt) { r.setRenderTarget(rt); r.render(this.s, cam0); } }
const U = v => ({ value: v });
const hdr = (o = {}) => new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, ...o });

export class Pipeline {
  constructor(renderer, samples = 4) {
    this.r = renderer; this.enabled = { ao: true, mb: true, dof: false };
    this.main = hdr({ depthBuffer: true, samples }); this.main.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType);
    this.ao = hdr({ type: THREE.UnsignedByteType }); this.ao2 = hdr({ type: THREE.UnsignedByteType }); this.mbrt = hdr(); this.dofrt = hdr(); this.ldr = hdr({ type: THREE.UnsignedByteType });
    this.mips = Array.from({ length: 7 }, () => hdr({ format: THREE.RGBAFormat })); this.ups = Array.from({ length: 6 }, () => hdr());
    this.exposure = 1; this.grade = { flash: U(0), sat: U(1.12), speed: U(0), focus: U(6), aperture: U(0), rainLens: U(0), hit: U(0) };
    const depthFns = `uniform sampler2D tD;uniform mat4 iP;vec3 vp(vec2 u){float d=texture(tD,u).r;vec4 q=iP*vec4(vec3(u,d)*2.-1.,1.);return q.xyz/q.w;}`;
    this.pAO = new Pass(depthFns + NOISE + `uniform vec2 px;uniform float t;void main(){vec3 P=vp(vUv);if(P.z<-120.){o=vec4(1.);return;}vec3 a=vp(vUv+vec2(px.x,0.)),b=vp(vUv-vec2(px.x,0.)),c=vp(vUv+vec2(0.,px.y)),d=vp(vUv-vec2(0.,px.y));
      vec3 dx=abs(a.z-P.z)<abs(b.z-P.z)?a-P:P-b,dy=abs(c.z-P.z)<abs(d.z-P.z)?c-P:P-d;vec3 N=normalize(cross(dx,dy));float R=clamp(-P.z*.06,.35,1.6);float rs=R/(-P.z)*.8;float j=h21(gl_FragCoord.xy)*6.283,s=0.;const int K=14;
      for(int i=0;i<K;i++){float f=(float(i)+h21(gl_FragCoord.yx+.5))/float(K);float an=j+float(i)*2.39996;vec2 u=vUv+vec2(cos(an)*px.y/px.x*0.+cos(an)*px.x/px.y,sin(an))*rs*f;vec3 q=vp(u)-P;float l2=dot(q,q);float v=max(0.,dot(q,N)-.012*(-P.z)*.12-.008);s+=v/(l2+.02)*smoothstep(R*R*1.6,0.,l2)*sqrt(l2+.0001);}
      float A=clamp(1.-s*2.1/float(K),0.,1.);o=vec4(A,A,A,1.);}`, { tD: U(null), iP: U(new THREE.Matrix4()), px: U(new THREE.Vector2()), t: U(0) });
    this.pBlur = new Pass(depthFns + `uniform sampler2D tA;uniform vec2 dir;void main(){float z=vp(vUv).z,s=0.,w=0.;for(int i=-4;i<=4;i++){vec2 u=vUv+dir*float(i);float k=exp(-float(i*i)*.09-abs(vp(u).z-z)*5./(1.+abs(z)*.12));s+=texture(tA,u).r*k;w+=k;}o=vec4(vec3(s/w),1.);}`, { tD: U(null), iP: this.pAO.u.iP, tA: U(null), dir: U(new THREE.Vector2()) });
    this.pMB = new Pass(depthFns + NOISE + `uniform sampler2D tC,tA;uniform mat4 V2W,prevVP;uniform float amt,aoOn;uniform vec4 car,carS;uniform mat4 carM;uniform vec2 res;void main(){vec3 v=vp(vUv);vec3 w=(V2W*vec4(v,1.)).xyz;
      vec4 q=prevVP*vec4(w,1.);vec2 pu=q.xy/q.w*.5+.5;vec2 vel=(vUv-pu)*amt;vec2 d=w.xz-car.xy;vec2 l=vec2(d.x*car.z-d.y*car.w,d.x*car.w+d.y*car.z);bool own=abs(l.x)<carS.x&&abs(l.y)<carS.y&&w.y<carS.z+1.8&&w.y>carS.z+.03;if(own){q=prevVP*(carM*vec4(w,1.));vel=(vUv-(q.xy/q.w*.5+.5))*amt;}
      float L=length(vel*res);vel*=min(1.,38./max(L,.001));float ao=1.;if(aoOn>.5)ao=texture(tA,vUv).r;vec3 c0=texture(tC,vUv).rgb;if(any(isnan(c0))||any(isinf(c0)))c0=vec3(0.);c0=clamp(c0,0.,400.);c0*=mix(ao,1.,smoothstep(.8,3.,max(c0.r,max(c0.g,c0.b))));vec3 s=c0;float n=1.;
      if(L>.8){float j=h21(gl_FragCoord.xy)-.5;for(int i=0;i<10;i++){float f=(float(i)+.5+j)/10.-.5;vec2 u=vUv+vel*f;vec3 vv=vp(u);vec3 ww=(V2W*vec4(vv,1.)).xyz;vec2 dd=ww.xz-car.xy;vec2 ll=vec2(dd.x*car.z-dd.y*car.w,dd.x*car.w+dd.y*car.z);float k=(abs(ll.x)<carS.x&&abs(ll.y)<carS.y&&ww.y<carS.z+1.8&&ww.y>carS.z+.03)?(own?1.:0.):(own?.35:1.);vec3 q0=texture(tC,u).rgb;if(any(isnan(q0))||any(isinf(q0)))q0=c0;s+=clamp(q0,0.,30.)*k;n+=k;}}
      o=vec4(max(s/n,0.),1.);}`, { tD: U(null), iP: this.pAO.u.iP, tC: U(null), tA: U(null), V2W: U(new THREE.Matrix4()), prevVP: U(new THREE.Matrix4()), amt: U(.6), aoOn: U(1), car: U(new THREE.Vector4(1e5, 1e5, 1, 0)), carS: U(new THREE.Vector4(2.7, 1.3, 0, 0)), carM: U(new THREE.Matrix4()), res: U(new THREE.Vector2()) });
    this.pDOF = new Pass(depthFns + `uniform sampler2D tC;uniform float focus,ap;uniform vec2 px;float coc(float z){return clamp(abs(1./focus-1./z)*ap*focus,0.,1.);}void main(){float z=-vp(vUv).z;float c=coc(z);vec3 s=texture(tC,vUv).rgb;float w=1.;for(int i=0;i<56;i++){float r=sqrt((float(i)+.5)/56.),a=float(i)*2.39996;vec2 u=vUv+vec2(cos(a),sin(a))*r*px*22.;float zz=-vp(u).z;float cc=coc(zz);if(zz>z)cc=min(cc,c*1.6);float k=smoothstep(r-.12,r+.06,cc);vec3 t=texture(tC,u).rgb;t=min(t,vec3(40.));s+=t*k;w+=k;}o=vec4(s/w,1.);}`, { tD: U(null), iP: this.pAO.u.iP, tC: U(null), focus: this.grade.focus, ap: this.grade.aperture, px: U(new THREE.Vector2()) });
    this.ray = hdr(); this.pRay = new Pass(NOISE + `uniform sampler2D tD;uniform vec2 sun;uniform vec3 col;uniform float asp;void main(){vec2 d=(sun-vUv)/40.;vec2 u=vUv+d*h21(gl_FragCoord.xy);float s=0.,w=1.;for(int i=0;i<40;i++){if(u.x>0.&&u.x<1.&&u.y>0.&&u.y<1.)s+=step(.99999,texture(tD,u).r)*w;w*=.965;u+=d;}vec2 q=(vUv-sun)*vec2(asp,1.);float g=exp(-dot(q,q)*2.2);o=vec4(col*s/22.*(.12+g),1.);}`, { tD: U(null), sun: U(new THREE.Vector2()), col: U(new THREE.Color()), asp: U(1) });
    this.pDown = new Pass(`uniform sampler2D t;uniform vec2 px;uniform float first;vec3 S(vec2 u){vec3 c=min(texture(t,u).rgb,vec3(60.));return c;}float kw(vec3 c){return first>.5?1./(1.+max(c.r,max(c.g,c.b))*.35):1.;}void main(){vec2 u=vUv;vec3 a=S(u+px*vec2(-2,2)),b=S(u+px*vec2(0,2)),c=S(u+px*vec2(2,2)),d=S(u+px*vec2(-2,0)),e=S(u),f=S(u+px*vec2(2,0)),g=S(u+px*vec2(-2,-2)),h=S(u+px*vec2(0,-2)),i=S(u+px*vec2(2,-2)),j=S(u+px*vec2(-1,1)),k=S(u+px*vec2(1,1)),l=S(u+px*vec2(-1,-1)),m=S(u+px*vec2(1,-1));
      vec3 q0=(j+k+l+m)*.25,q1=(a+b+d+e)*.25,q2=(b+c+e+f)*.25,q3=(d+e+g+h)*.25,q4=(e+f+h+i)*.25;float w0=.5*kw(q0),w1=.125*kw(q1),w2=.125*kw(q2),w3=.125*kw(q3),w4=.125*kw(q4);vec3 r=(q0*w0+q1*w1+q2*w2+q3*w3+q4*w4)/(w0+w1+w2+w3+w4);if(first>.5){float L=max(r.r,max(r.g,r.b));r*=smoothstep(.55,1.9,L);}o=vec4(r,1.);}`, { t: U(null), px: U(new THREE.Vector2()), first: U(0) });
    this.pUp = new Pass(`uniform sampler2D t,b;uniform vec2 px;uniform float k;void main(){vec3 s=vec3(0.);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){float w=(x==0?2.:1.)*(y==0?2.:1.);s+=texture(t,vUv+px*vec2(x,y)).rgb*w;}o=vec4(texture(b,vUv).rgb+s/16.*k,1.);}`, { t: U(null), b: U(null), px: U(new THREE.Vector2()), k: U(.9) });
    this.pFin = new Pass(NOISE + `uniform sampler2D t,b,ray,st;uniform float film,rayOn;uniform float ex,time,flash,sat,speed,asp,rainLens,hit;
      vec3 agx(vec3 v){const mat3 A=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);v=A*v;v=clamp(log2(max(v,1e-10)),-12.47393,4.026069);v=(v+12.47393)/16.5;vec3 x2=v*v,x4=x2*x2;v=15.5*x4*x2-40.14*x4*v+31.96*x4-6.868*x2*v+.4298*x2+.1191*v-.00232;return v;}
      vec3 agxOut(vec3 v){const mat3 B=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);return B*v;}
      vec4 drops(vec2 u,float t,float n){u*=vec2(n*asp,n);u.y+=t*.0;vec2 i=floor(u),f=fract(u)-.5;vec3 k=h33(vec3(i,n));float life=fract(t*(.12+k.z*.2)+k.x*9.);vec2 c=(k.xy-.5)*.6;c.y-=(life*life)*.25*step(.7,k.z);float r=.10+.16*k.y;float d=length((f-c)*vec2(1.,.85));float m=smoothstep(r,r*.55,d)*step(.62,k.z)*smoothstep(1.,.7,life);return vec4((f-c)*m,m,1.);}
      void main(){vec2 u=vUv,c=u-.5;vec2 off=vec2(0.);float wm=0.;if(rainLens>.01){vec4 a=drops(u,time,9.),d2=drops(u+.31,time*1.2,17.);off=-(a.xy*a.z*.10+d2.xy*d2.z*.06)*rainLens;wm=max(a.z,d2.z)*rainLens;}u+=off;c=u-.5;
      float r2=dot(c,c);float ca=.0012+.0042*speed+hit*.007;vec3 h;vec2 k=c*r2*ca*4.;h.r=texture(t,u-k*2.).r;h.g=texture(t,u).g;h.b=texture(t,u+k*2.).b;
      if(speed>.02){vec3 s=h;for(int i=1;i<6;i++){float f=float(i)/6.;s+=texture(t,u-c*r2*f*.10*speed).rgb;}h=mix(h,s/6.,smoothstep(.05,.25,r2));}
      vec3 bl=texture(b,u).rgb;h=h+bl*.085;if(rayOn>.5)h+=texture(ray,u).rgb;if(film>.01){vec3 a=vec3(0.);float ws=0.;for(int i=-9;i<=9;i++){float f=float(i)/9.;float w=exp(-f*f*5.);a+=max(texture(st,vec2(u.x+f*.22,u.y)).rgb-1.2,0.)*w;ws+=w;}h+=min(a/ws,vec3(3.))*vec3(.22,.42,1.)*.10*film;}h+=bl*wm*.08;h*=ex;h*=1.-r2*.62;h+=flash*vec3(.9,.95,1.);
      float L=dot(h,vec3(.2126,.7152,.0722));vec3 v=agx(max(h,0.));
      v=pow(max(v,0.),vec3(1.17));float l2=dot(v,vec3(.2126,.7152,.0722));v=l2+(v-l2)*1.24*sat;v=v*1.09;
      v+=mix(vec3(-.008,.000,.014),vec3(.010,.002,-.008),smoothstep(.1,.7,l2))*(1.-smoothstep(.8,1.,l2));
      v=agxOut(max(v,0.));v+=(h21(gl_FragCoord.xy+fract(time)*vec2(71.,113.))-.5)*(.016+.022*film)*(1.-l2*.6);o=vec4(clamp(v,0.,1.),1.);}`,
      { t: U(null), b: U(null), ray: U(null), st: U(null), film: U(.35), rayOn: U(0), ex: U(1), time: U(0), asp: U(1), ...this.grade });
    this.pFX = new Pass(`uniform sampler2D t;uniform vec2 px;float L(vec3 c){return dot(c,vec3(.299,.587,.114));}void main(){vec3 m=texture(t,vUv).rgb;float nw=L(texture(t,vUv+px*vec2(-1,-1)).rgb),ne=L(texture(t,vUv+px*vec2(1,-1)).rgb),sw=L(texture(t,vUv+px*vec2(-1,1)).rgb),se=L(texture(t,vUv+px*vec2(1,1)).rgb),c=L(m);float mn=min(c,min(min(nw,ne),min(sw,se))),mx=max(c,max(max(nw,ne),max(sw,se)));
      vec3 n=texture(t,vUv+px*vec2(0,1)).rgb+texture(t,vUv-px*vec2(0,1)).rgb+texture(t,vUv+px*vec2(1,0)).rgb+texture(t,vUv-px*vec2(1,0)).rgb;
      if(mx-mn<max(.045,mx*.12)){o=vec4(clamp(m+(m-n*.25)*.22,0.,1.),1.);return;}
      vec2 d=vec2(-((nw+ne)-(sw+se)),(nw+sw)-(ne+se));float q=max((nw+ne+sw+se)*.03125,.0078);float r=1./(min(abs(d.x),abs(d.y))+q);d=clamp(d*r,-2.,2.)*px;vec3 A=.5*(texture(t,vUv+d*(1./3.-.5)).rgb+texture(t,vUv+d*(2./3.-.5)).rgb);vec3 B=A*.5+.25*(texture(t,vUv-d*.5).rgb+texture(t,vUv+d*.5).rgb);float lb=L(B);o=vec4(mix(m,(lb<mn||lb>mx)?A:B,.45),1.);}`, { t: U(null), px: U(new THREE.Vector2()) });
    this.prev = new THREE.Matrix4(); this.first = true;
  }
  resize(w, h) {
    this.w = w; this.h = h; for (const t of [this.main, this.mbrt, this.dofrt, this.ldr]) t.setSize(w, h);
    const hw = w >> 1, hh = h >> 1; this.ray.setSize(hw >> 1, hh >> 1); this.pRay.u.asp.value = w/h; this.ao.setSize(hw, hh); this.ao2.setSize(hw, hh);
    let a = hw, b = hh; this.mips.forEach((m, i) => { m.setSize(Math.max(2, a), Math.max(2, b)); if (i < 6) this.ups[i].setSize(Math.max(2, a), Math.max(2, b)); a >>= 1; b >>= 1; });
    this.pAO.u.px.value.set(1/hw, 1/hh); this.pMB.u.res.value.set(w, h); this.pDOF.u.px.value.set(1/w, 1/h).multiplyScalar(h/1080); this.pFX.u.px.value.set(1/w, 1/h); this.pFin.u.asp.value = w/h; this.first = true;
  }
  render(scene, camera, dt, time) {
    const r = this.r; r.setRenderTarget(this.main); r.clear(); r.render(scene, camera);
    const D = this.main.depthTexture, vp = new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    this.pAO.u.iP.value.copy(camera.projectionMatrixInverse); for (const p of [this.pAO, this.pBlur, this.pMB, this.pDOF]) p.u.tD.value = D;
    if (this.enabled.ao) { this.pAO.draw(r, this.ao); this.pBlur.u.tA.value = this.ao.texture; this.pBlur.u.dir.value.set(2/this.w, 0); this.pBlur.draw(r, this.ao2); this.pBlur.u.tA.value = this.ao2.texture; this.pBlur.u.dir.value.set(0, 2/this.h); this.pBlur.draw(r, this.ao); }
    const mb = this.pMB.u; mb.tC.value = this.main.texture; mb.tA.value = this.ao.texture; mb.aoOn.value = +this.enabled.ao; mb.V2W.value.copy(camera.matrixWorld); mb.prevVP.value.copy(this.first ? vp : this.prev); mb.amt.value = this.enabled.mb ? .55*Math.min(1.5, (1/60)/Math.max(dt, .004)) : 0; this.pMB.draw(r, this.mbrt); this.prev.copy(vp); this.first = false;
    let src = this.mbrt; if (this.grade.aperture.value > .01) { this.pDOF.u.tC.value = src.texture; this.pDOF.draw(r, this.dofrt); src = this.dofrt; }
    let t = src; this.mips.forEach((m, i) => { this.pDown.u.t.value = t.texture; this.pDown.u.px.value.set(1/t.width, 1/t.height); this.pDown.u.first.value = i ? 0 : 1; this.pDown.draw(r, m); t = m; });
    let up = this.mips[6]; for (let i = 5; i >= 0; i--) { this.pUp.u.t.value = up.texture; this.pUp.u.b.value = this.mips[i].texture; this.pUp.u.px.value.set(1/up.width, 1/up.height); this.pUp.u.k.value = .92; this.pUp.draw(r, this.ups[i]); up = this.ups[i]; }
    const f = this.pFin.u; f.st.value = this.mips[2].texture; f.rayOn.value = 0; if (this.sk > 1) { const q = (this.sv ??= new THREE.Vector4()).set(this.sd.x, this.sd.y, this.sd.z, 0).applyMatrix4(vp); if (q.w > .05) { this.pRay.u.sun.value.set(q.x/q.w*.5+.5, q.y/q.w*.5+.5); if (Math.abs(q.x/q.w) < 2 && Math.abs(q.y/q.w) < 2) { this.pRay.u.tD.value = D; this.pRay.draw(r, this.ray); f.ray.value = this.ray.texture; f.rayOn.value = 1; } } }
    f.t.value = src.texture; f.b.value = up.texture; f.ex.value = this.exposure; f.time.value = time; this.pFin.draw(r, this.ldr);
    this.pFX.u.t.value = this.ldr.texture; this.pFX.draw(r, null);
  }
  car(x, z, c, s, on, y = 0, h = 0) { const u = this.pMB.u, M = this.cm ??= new THREE.Matrix4(), P = this.cp ??= new THREE.Matrix4(); u.carS.value.z = y; u.car.value.set(on ? x : 1e5, z, c, s); P.copy(M); M.makeRotationY(h).setPosition(x, y, z); if (this.first || !this.cOn) P.copy(M); this.cOn = on; u.carM.value.copy(M).invert().premultiply(P); }
  sun(dir, col, k) { this.sd = dir; this.sk = k; this.pRay.u.col.value.copy(col).multiplyScalar(k > 1 ? .035 : 0); }
  film(k) { this.pFin.u.film.value = k; }
  cut() { this.first = true; }
}
