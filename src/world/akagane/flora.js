import * as THREE from 'three';
import { geo } from './pack.js';
import { SOLID_VS, SOLID_FS } from './surfaces.js';
import { GROW } from './common.js';
import { Batch, FETCH } from './batch.js';
// species: height, radius, [palette hue 0: dark leaf, light leaf], [hue 1: ...], wood colour, translucency
const RED = [[.27, .008, .010], [.52, .034, .014], [.60, .085, .012], [.78, .27, .030]], GLD = [[.58, .19, .012], [.74, .36, .030], [.60, .34, .030], [.80, .56, .085]], SUG = [[.030, .062, .022], [.082, .120, .034], [.050, .078, .028], [.150, .125, .046]];
export const SPECIES = { mapleA: [9, 5.4, RED], mapleB: [6.6, 5.6, RED], mapleC: [12.4, 4.8, RED], mapleL: [9, 8.2, RED], beech: [14, 4.4, GLD], birch: [12.8, 2.8, GLD], sugiA: [25.6, 3.9, SUG], sugiB: [20.6, 3.5, SUG], sugiC: [13.5, 3.1, SUG], pine: [11.1, 4.6, [[.022, .050, .020], [.055, .095, .034], [.034, .058, .024], [.075, .105, .040]]], bush: [1.6, 1.5, RED], bushG: [1.5, 1.4, GLD],
  mapleD: [8.6, 5.9, RED], mapleE: [11.3, 4.8, RED], beechB: [11.7, 4.8, GLD], birchB: [10.5, 3.2, GLD], sugiD: [28.4, 3.6, SUG], sugiE: [17.4, 3.6, SUG], bamboo: [14.6, 4.6, [[.060, .120, .022], [.20, .27, .060], [.090, .140, .030], [.34, .33, .085]]] ,
  mapleF: [6.6, 5, RED], mapleG: [11, 4.4, RED], mapleH: [8.7, 5.8, RED], mapleI: [13.9, 5.6, RED], beechC: [16.2, 5, GLD], beechD: [10.8, 4.8, GLD], beechE: [14, 4, GLD], birchC: [14.5, 2.8, GLD], sugiF: [23.6, 4.3, SUG], sugiG: [30.4, 3.3, SUG], sugiH: [15.4, 2.9, SUG], bushB: [2.3, 1.4, RED] };
SPECIES.bambooB = SPECIES.bambooC = SPECIES.bambooD = SPECIES.bamboo; SPECIES.mapleJ = [11.8, 5.6, RED]; SPECIES.mapleK = [7.6, 6, RED]; SPECIES.mapleM = [10, 5, RED]; SPECIES.sugiI = [27.2, 4.4, SUG]; SPECIES.sugiJ = [19.6, 3.4, SUG]; SPECIES.sugiK = [22.6, 3.8, SUG]; SPECIES.pineB = [9.6, 4.2, SPECIES.pine[2]]; SPECIES.pineC = [14, 4, SPECIES.pine[2]];
const GR = [[.085, .105, .026], [.27, .24, .070], [.16, .135, .040], [.46, .34, .12]], FE = [[.045, .095, .016], [.16, .20, .032], [.13, .095, .020], [.40, .23, .038]], SU = [[.17, .13, .045], [.42, .29, .13], [.24, .16, .055], [.50, .36, .18]];
const TUFT = { grass: GR, grassB: GR, susuki: SU, susukiB: SU, fern: FE, fernB: FE, sasa: [[.028, .070, .016], [.13, .17, .045], [.045, .080, .018], [.20, .21, .065]] }, PL = [[.17, .014, .010], [.55, .10, .018], [.34, .13, .016], [.66, .40, .055]]; for (let i = 0; i < 3; i++) TUFT['pile'+i] = PL;
const HARD = ['stone0', 'stone1', 'stone2', 'stone3', 'twig0', 'twig1', 'twig2'];
const N = Object.keys(SPECIES), ALL = [...N, ...Object.keys(TUFT), ...HARD], L0 = 36, L1 = 112, BAND = 10, FAR = [0, 0, 78, 0, 46];
const LR = `const vec2 LR[5]=vec2[5](vec2(0.,${L0}.),vec2(${L0}.,${L1}.),vec2(0.,78.),vec2(${L0}.,95.),vec2(0.,46.));`;
const LEAF_VS = GROW + FETCH + LR + /* glsl */`in vec4 color;out vec2 vUv;out vec3 vN;out vec4 vC;flat out vec4 vI;flat out vec3 vPA,vPB;out float vF;uniform vec3 uEye;uniform vec3 uPals[${ALL.length*4}];uniform vec2 uTr[${ALL.length}];
void main(){fetchInst();float soft=lod==2?2.2:lod==4?0.:1.;float c=cos(iB.x),s=sin(iB.x);mat3 R=mat3(c,0.,-s,0.,1.,0.,s,0.,c);
#ifdef FIXED
 vec3 q=position,n=normal;soft=0.;
#else
 vec3 q=R*(lod==2||lod==4?position:grow(position,iA))*iA.w,n=R*normal;
#endif
 float h=color.a*255./6.*iA.w;
 // gusts roll across the hillside, twigs flutter on their own phase
 float g=.55+.45*sin(uTime*.42+dot(iA.xz,vec2(.021,.013)));float b=min(h*h*.0022,.26)*soft;q.xz+=vec2(sin(uTime*.7+iA.x*.13),cos(uTime*.55+iA.z*.11))*b*(.6+g);float fl=color.b*(.020+.038*g)*soft,ph=color.g*6.283+iA.x;q+=vec3(sin(uTime*2.3+ph),sin(uTime*3.1+ph*1.7)*.8,cos(uTime*2.7+ph*1.3))*fl;
 int K=int(iB.z+.5);float ii=fract(iA.x*.37+iA.z*.71);if(K>=${N.length}&&K<${N.length+Object.keys(TUFT).length}&&lod==4)ii=iB.y;vPA=mix(uPals[K*4],uPals[K*4+2],ii);vPB=mix(uPals[K*4+1],uPals[K*4+3],ii);
 vec3 w=iA.xyz+q;vW=w;vN=n;vUv=uv;vC=color;vI=vec4(lod==4?.5:iB.y,fract(iA.x*.73+iA.z*.39),uTr[K]);float d=distance(iA.xyz,uEye);vec2 r=LR[lod];float fi=r.x<1.?1.:smoothstep(r.x-${BAND}.,r.x,d+.001);vF=fi<1.?-max(fi,.001):1.-smoothstep(r.y-${BAND}.,r.y,d);`;
// far cards must not close up into slabs: below leaf size, coverage turns into a grain of leaf-sized holes that stays fixed to the twig
const GRAIN = /* glsl */`float grain(float a,vec2 px,out float rnd){float A=dot(dFdx(px),dFdx(px)),B=dot(dFdy(px),dFdy(px)),l=max(0.,.25*(log2(A+1e-6)+log2(B+1e-6)));float s=exp2(floor(l)),k=smoothstep(.8,2.4,l);float h1=h21(floor(px/(s*1.5))+3.),h2=h21(floor(px/(s*3.))+3.);rnd=mix(.5,mix(h1,h2,fract(l)),k);float th=mix(.46,.10+.62*rnd,k);return clamp((a-th)/mix(max(fwidth(a),.02),.22,k)+.5,0.,1.);}`;
export const LEAFLIGHT = /* glsl */`
vec3 leafLight(vec3 al,vec3 N,vec3 V,float ao,float sh,float tr,vec3 p){float nl=dot(N,uSunDir);vec3 fr=al*max(nl*.82+.18,0.)*1.02;
 // light coming through the blade: brighter, more saturated, strongest looking into the sun
 float thru=pow(max(dot(-V,uSunDir),0.),3.);vec3 ta=pow(al,vec3(.74))*al/(dot(al,vec3(.34))*1.15+.02)*.62;ta=mix(al,ta,.65);vec3 bk=ta*(.42*max(-nl*.7+.4,0.)+1.15*thru)*tr;
 float in2=max(ao*ao*(1.6-.6*ao),.20);vec3 c=(fr+bk)*uSunCol*sh*mix(.30,1.,ao);c+=al*skyAt(N)*in2*1.55+al*lampAt(p)*1.2;
 // deep forest: the whole canopy is a soft box
 c+=al*skyAt(vec3(N.x*.4,.55,N.z*.4))*(.35+.65*ao)*sunMap(p.xz).y*3.6;
 // sun that has bounced off the forest floor and neighbouring trunks
 c+=al*uSunCol*vec3(1.,.72,.46)*.050*(1.15-N.y*.6)*(.35+.65*ao);return c;}
`;
const LEAF_FS = `uniform sampler2D uLeafC,uLeafN;` + GRAIN + LEAFLIGHT + /* glsl */`in vec2 vUv;in vec3 vN;in vec4 vC;flat in vec4 vI;flat in vec3 vPA,vPB;in float vF;
void main(){vec4 t=texture(uLeafC,vUv);vec4 nt=texture(uLeafN,vUv);vec3 a1=dFdx(vW),b1=dFdy(vW);vec2 c1=dFdx(vUv),d1=dFdy(vUv);vec3 V=normalize(cameraPosition-vW);float rnd;
#ifdef BAKE
 rnd=.5;if(t.a<.42)discard;
#else
 float a=t.a;
 // a card seen edge-on is a smear, not a spray: let it go
 a*=smoothstep(.20,.52,abs(dot(normalize(cross(a1,b1)),V)));a=grain(a,vUv*4096.,rnd);if(a<.04)discard;
 if(vF<.999){float h=h21(gl_FragCoord.xy);if(vF<0.?h<1.+vF:h>vF)discard;}
#endif
 vec3 N0=normalize(vN);vec3 q=cross(b1,N0),r=cross(N0,a1);vec3 T=q*c1.x+r*d1.x,B=-(q*c1.y+r*d1.y);float m=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-14));vec3 tn=nt.rgb*2.-1.;tn.xy+=(vec2(rnd,fract(rnd*7.31))-.5)*.9*step(.001,abs(rnd-.5));vec3 N=normalize(T*m*tn.x*1.15+B*m*tn.y*1.15+N0*max(tn.z,.22));
 #ifdef BAKE
 oN=vec4(N*.5+.5,vC.r*(.55+.45*nt.a));o=vec4(t.rgb,1.);
 #else
 float hue=clamp(t.g+(vC.g-.5)*.34+(vI.x-.5)*.9+(rnd-.5)*.5,0.,1.);vec3 al=mix(vPA,vPB,hue)*(t.r*1.32)*(.42+1.16*rnd);float ao=vC.r*(.40+.60*nt.a);
 // the frost reaches the inside of a crown last: it is still green there
 al=mix(al,vec3(.105,.150,.022)*(t.r*1.1),vI.w*smoothstep(.50,.24,vC.r+(vC.g-.5)*.22)*smoothstep(.35,.75,vI.y)*.85);al=mix(al,vec3(.060,.042,.030),t.b);
 float sh=sunAt(vW);vec3 c=leafLight(al,N,V,ao,sh,vI.z*(1.-t.b),vW);c+=uSunCol*sh*ggx(N,V,uSunDir,.38)*max(dot(N,uSunDir),0.)*.05*(1.-t.b)*ao;
 o=vec4(atmo(c,vW),a);
 #endif
}`;
const inst = (g, buf) => { const q = new THREE.InstancedBufferGeometry(); q.index = g.index; for (const k in g.attributes) q.setAttribute(k, g.attributes[k]); q.setAttribute('iA', new THREE.InterleavedBufferAttribute(buf, 4, 0)); q.setAttribute('iB', new THREE.InterleavedBufferAttribute(buf, 2, 4)); q.instanceCount = 0; q.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6); return q; };
class List { constructor(cap) { this.a = new Float32Array(cap*6); this.n = 0; this.cap = cap; this.b = new THREE.InstancedInterleavedBuffer(this.a, 6); this.b.setUsage(THREE.DynamicDrawUsage); } flush() { this.b.clearUpdateRanges(); if (this.n) { this.b.addUpdateRange(0, this.n*6); this.b.needsUpdate = true; } } }

export class Flora {
  constructor({ renderer, mats, F, P, leafC, leafN, surf, group }) {
    Object.assign(this, { mats, P, trash: [], renderer, group }); const S = mats.shared; this.kinds = []; this.fr = new THREE.Frustum(); this.m4 = new THREE.Matrix4(); this.sph = new THREE.Sphere();
    const tex = this.tex = { uLeafC: { value: leafC }, uLeafN: { value: leafN } }, B = this.batch = new Batch(renderer, ALL.map(n => P[n+'.i'].i)), pal = [], tr = [];
    for (const n of ALL) { for (const c of SPECIES[n]?.[2] ?? TUFT[n] ?? PL) pal.push(new THREE.Vector3(...c)); const p = SPECIES[n]?.[2]; tr.push(new THREE.Vector2(p === SUG || n.startsWith('pine') ? .30 : n[0] === 'b' && n[2] === 'm' ? .8 : TUFT[n] ? .9 : 1, p === RED || p === GLD ? 1 : 0)); }
    this.leafU = { ...tex, uPals: { value: pal }, uTr: { value: tr } }; const ext = { extensions: { multiDraw: true } };
    const leaf = mats.make(LEAF_VS + `shadowCoords(vec4(w,1.),n);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`, LEAF_FS, { ...this.leafU, ...B.uniforms(0) }, { side: THREE.DoubleSide, alphaToCoverage: true, ...ext }), bark = mats.make(SOLID_VS, SOLID_FS, { ...surf, ...B.uniforms(1) }, { defines: { INST: 1 }, ...ext });
    const dep = (vs, fs, h) => { const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, ...ext, uniforms: { uTime: S.uTime, uEye: { value: new THREE.Vector3() }, ...this.leafU, ...B.uniforms(h) }, vertexShader: vs, fragmentShader: fs }); this.trash.push(m); return m; };
    const dLeaf = dep('uniform float uTime;out vec3 vW;' + LEAF_VS + `gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`, `in vec2 vUv;uniform sampler2D uLeafC;out vec4 o;float h21(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x);}void main(){float a=texture(uLeafC,vUv).a;if(a<.12+.5*h21(floor(vUv*1024.)))discard;o=vec4(1.);}`, 2);
    const dBark = dep(GROW + FETCH + `in vec4 aM;uniform float uTime;void main(){fetchInst();float c=cos(iB.x),s=sin(iB.x);mat3 R=mat3(c,0.,-s,0.,1.,0.,s,0.,c);vec3 q=R*grow(position,iA)*iA.w;float b=aM.w/255.;q.xz+=vec2(sin(uTime*.7+iA.x*.13),cos(uTime*.55+iA.z*.11))*b*b*.16;gl_Position=projectionMatrix*viewMatrix*vec4(q+iA.xyz,1.);}`, `out vec4 o;void main(){o=vec4(1.);}`, 3);
    const M = [B.mesh(0, leaf, 'plants-leaf'), B.mesh(1, bark, 'plants-bark'), B.mesh(2, leaf, 'plants-leaf-shadow', dLeaf), B.mesh(3, bark, 'plants-bark-shadow', dBark)];
    N.forEach((n, k) => { const [h] = SPECIES[n], src = P[n+'.i'].i, e = { n, k, h, rs: Math.hypot(h*.62, SPECIES[n][1])*1.35, src, id: B.base[k], a: B.list(), b: B.list(), s: B.list(), cells: this.cells(src) }; B.part(0, F[n+'.l0'], e.a, 0); B.part(0, F[n+'.l1'], e.b, h > 3 ? 1 : 3); B.part(1, F[n+'.b0'], e.a, 0); B.part(1, F[n+'.b1'], e.b, 1); B.part(2, F[n+'.l1'], e.s, 0); B.part(3, F[n+'.b1'], e.s, 0); this.kinds.push(e); });
    this.tufts = [...Object.keys(TUFT), ...HARD].map((n, i) => { const k = N.length+i, src = P[n+'.i'].i, hard = HARD.includes(n), lod = hard || n.startsWith('pile') ? 4 : 2, L = B.list(); B.part(hard ? 1 : 0, F[n+(hard ? '.b0' : '.l0')], L, lod); return { src, L, id: B.base[k], cells: this.cells(src), far: FAR[lod] }; });
    B.build(M); M.forEach(m => group.add(m)); this.bake(F, surf); this.impostors();
  }
  cells(src) { const S = 28, map = new Map(); for (let o = 0; o < src.length; o += 6) { const k = Math.floor((src[o]+450)/S)+1000*Math.floor((src[o+2]+450)/S); let c = map.get(k); if (!c) map.set(k, c = { i: [], y0: 1e9, y1: -1e9, x: (k % 1000+.5)*S-450, z: (Math.floor(k/1000)+.5)*S-450 }); c.i.push(o); c.y0 = Math.min(c.y0, src[o+1]); c.y1 = Math.max(c.y1, src[o+1]); } return [...map.values()]; }
  /** photograph every species from 8 sides, level and from above, into an atlas with the same channels the live shader uses */
  bake(F, surf) {
    const C = this.C = 192, W = C*16, H = C*N.length, r = this.renderer, rt = this.rt = new THREE.WebGLRenderTarget(W, H, { count: 2, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, samples: 0 }); rt.textures.forEach(t => { t.anisotropy = 4; }); const sc = new THREE.Scene(), cam = new THREE.OrthographicCamera(), old = r.getRenderTarget(), au = r.autoClear, cc = new THREE.Color(), ca = r.getClearAlpha(); r.getClearColor(cc);
    const lm = this.mats.make(LEAF_VS + `vF=1.;shadowCoords(vec4(w,1.),n);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`, `layout(location=1) out vec4 oN;` + LEAF_FS, { ...this.leafU }, { side: THREE.DoubleSide, defines: { FIXED: 1, BAKE: 1 } }), bm = this.mats.make(SOLID_VS, `layout(location=1) out vec4 oN;` + SOLID_FS, surf, { defines: { INST: 1, FIXED: 1, BAKE: 1 } });
    r.autoClear = false; r.setClearColor(0x000000, 0); r.setRenderTarget(rt); r.clear(); this.size = [];
    const mk = (k, m) => { const q = new THREE.Mesh(geo(F[k]), m); q.frustumCulled = false; sc.add(q); return q; };
    N.forEach((n, k) => { const [h, rad] = SPECIES[n], s = Math.max(h, rad*2)+.3; this.size.push(s); if (h < 3) return; const a = mk(n+'.b0', bm), b = mk(n+'.l0', lm); cam.left = -s/2; cam.right = s/2; cam.near = 1; cam.far = 200;
      for (let v = 0; v < 16; v++) { const t = (v & 7)*Math.PI/4, el = v > 7 ? .70 : 0, ce = Math.cos(el), se = Math.sin(el); cam.up.set(0, 1, 0); cam.position.set(Math.cos(t)*60*ce, 60*se+h/2, Math.sin(t)*60*ce); cam.lookAt(0, h/2, 0); cam.bottom = -s/2; cam.top = s/2; cam.updateProjectionMatrix(); cam.updateMatrixWorld(); rt.viewport.set(v*C, k*C, C, C); rt.scissor.set(v*C+1, k*C+1, C-2, C-2); rt.scissorTest = true; r.setRenderTarget(rt); r.render(sc, cam); } sc.remove(a, b); a.geometry.dispose(); b.geometry.dispose(); });
    rt.viewport.set(0, 0, W, H); rt.scissorTest = false; r.setRenderTarget(old); r.autoClear = au; r.setClearColor(cc, ca);
  }
  impostors() {
    const q = new THREE.PlaneGeometry(1, 1), n = N.length, pal = []; for (const k of N) for (const c of SPECIES[k][2]) pal.push(new THREE.Vector3(...c)); this.far = [];
    const mkm = (nr, dim = 1) => this.mats.make(GROW + `in vec4 iA;in vec2 iB;out vec2 vA,vB;flat out vec4 vK;out vec2 vR;out float vF;uniform vec3 uEye;uniform float uSize[${n}],uHt[${n}];flat out float vEl;void main(){float k=mod(floor(iB.y*.5),64.),hue=fract(iB.y*.5)*2.;int K=int(k+.5);vec3 e=cameraPosition-iA.xyz;vec2 h=normalize(e.xz+1e-4);float sz=uSize[K]*iA.w;vec3 r=vec3(h.y,0.,-h.x);vec4 gs=gh(iA.xz);float H=uHt[K]*iA.w*(1.+(gs.y-.5)*.30);float el=atan(e.y-H*.5,length(e.xz));vEl=smoothstep(.12,.55,el);float te=clamp(el,0.,.9);vec3 up=vec3(-h.x*sin(te),cos(te),-h.y*sin(te));float yy=position.y*sz*(1.+(gs.y-.5)*.30);vec3 w=iA.xyz+vec3(0.,H*.5,0.)+r*position.x*sz*(1.+(gs.x-.5)*.32)+up*yy;w.xz+=(gs.zw-.5)*.055*max(w.y-iA.y,0.)/(1.+max(w.y-iA.y,0.)*.06);
      float ang=(atan(h.y,h.x)+iB.x)/6.2831853*8.;float f=floor(ang),t=ang-f;vec2 u=vec2(position.x+.5,position.y+.5);vA=vec2((mod(f,8.)+u.x)/16.,(k+u.y)/${n}.);vB=vec2((mod(f+1.,8.)+u.x)/16.,vA.y);vK=vec4(k,hue,smoothstep(.3,.7,t),f);vR=vec2(cos(iB.x),sin(iB.x));vW=w+vec3(h.x,0.,h.y)*sz*.12;float d=distance(iA.xyz,uEye);vF=smoothstep(${L1-BAND}.,${L1}.,d);shadowCoords(vec4(vW,1.),vec3(h.x,0.,h.y));gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`,
      GRAIN + `uniform vec3 uPals[${n*4}];` + LEAFLIGHT.concat('vec3 leafCol(float hue,float inst,int k){return mix(mix(uPals[k*4],uPals[k*4+1],hue),mix(uPals[k*4+2],uPals[k*4+3],hue),inst);}') + `in vec2 vA,vB;flat in vec4 vK;in vec2 vR;in float vF;flat in float vEl;uniform sampler2D uImpC,uImpN;uniform float uNear,uDim,uCon[${n}];
      void main(){bool gone=uNear>.5&&vF<.999&&h21(gl_FragCoord.xy)<1.-vF;vec2 w2=vec2(sin(vW.y*.9+vK.y*40.+vW.x*.31),sin(dot(vW.xz,vec2(.61,.57))))*vec2(.0022,.0018)*(1.-vEl*.5)*(uCon[int(vK.x+.5)]>.5?.15:1.);vec2 A=vA+w2,Bb=vB+w2;float t=vK.z;vec4 c,nn;if(vEl<.01){c=mix(texture(uImpC,A),texture(uImpC,Bb),t);nn=mix(texture(uImpN,A),texture(uImpN,Bb),t);}else{vec2 o5=vec2(.5,0.);c=mix(mix(texture(uImpC,A),texture(uImpC,Bb),t),mix(texture(uImpC,A+o5),texture(uImpC,Bb+o5),t),vEl);nn=mix(mix(texture(uImpN,A),texture(uImpN,Bb),t),mix(texture(uImpN,A+o5),texture(uImpN,Bb+o5),t),vEl);}float rnd;float a=grain(c.a*1.05,vA*vec2(${this.C*16}.,${this.C*n}.)*1.6,rnd);float gr=vn2(vW.xz*1.1+vW.y*.9)*.5+rnd*.5;if(a<.06||gone)discard;c.rgb/=max(c.a,.02);nn/=max(c.a,.02);
      vec3 N=nn.xyz*2.-1.;N=normalize(vec3(N.x*vR.x+N.z*vR.y,N.y,-N.x*vR.y+N.z*vR.x));vec3 V=normalize(cameraPosition-vW);int K=int(vK.x+.5);float con=uCon[K];vec3 al=mix(leafCol(clamp(c.g+(vK.y-.5)*.7+(rnd-.5)*.6,0.,1.),fract(vK.y*7.3),K)*c.r*1.32,vec3(.060,.042,.030)*(.5+c.r),clamp(c.b,0.,1.));float ao=clamp(nn.w*(.45+1.1*gr),0.,1.);al*=.52+.80*gr;if(con<.5)al=mix(al,vec3(.105,.150,.022)*c.r,smoothstep(.42,.20,nn.w)*smoothstep(.35,.75,fract(vK.y*13.7))*.8);
      o=vec4(atmo(leafLight(al,N,V,ao,sunFar(vW,uCarA[0].xy,3.),mix(1.,.25,con)*(1.-c.b),vW),vW),a);if(uNear<.5&&uDim<.9){float g=dot(o.rgb,vec3(.33));o.rgb=mix(vec3(g),o.rgb,.62)*uDim;}}`, { uImpC: { value: this.rt.textures[0] }, uImpN: { value: this.rt.textures[1] }, uSize: { value: this.size }, uPals: { value: pal }, uNear: { value: nr }, uDim: { value: dim }, uHt: { value: N.map(k => SPECIES[k][0]) }, uCon: { value: N.map(k => SPECIES[k][2] === SUG || k.startsWith('pine') ? 1 : 0) } }, { alphaToCoverage: true }), mat = mkm(1), fmat = mkm(0), rmat = mkm(0, .4);
    const near = this.imp = new List(24000), g = inst(q, near.b), m = this.impM = new THREE.Mesh(g, mat); m.frustumCulled = false; m.layers.set(2); m.matrixAutoUpdate = false; m.name = 'impostors'; this.group.add(m); this.trash.push(g);
    // what the paint reflects: a ring of impostors around the player, all the way round
    const ring = this.ring = new List(1600), rg = inst(q, ring.b), rm = new THREE.Mesh(rg, rmat); rm.frustumCulled = false; rm.matrixAutoUpdate = false; rm.name = 'ring'; rm.onBeforeRender = (r, s, c) => { rg.instanceCount = c.isOrthographicCamera || c.layers.mask & 4 ? 0 : ring.n; }; rm.onAfterRender = () => { rg.instanceCount = ring.n; }; this.group.add(rm); this.trash.push(rg);
    // far woods, static chunks
    const src = this.P['far.i'].i, map = new Map(); for (let o = 0; o < src.length; o += 6) { const k = Math.floor((src[o]+1600)/800)+16*Math.floor((src[o+2]+1600)/800); (map.get(k) ?? map.set(k, []).get(k)).push(o); }
    for (const list of map.values()) { const L = new List(list.length), box = new THREE.Box3(), v = new THREE.Vector3(); for (const o of list) { const i = L.n++*6; L.a.set([src[o], src[o+1], src[o+2], src[o+3], (o*.618) % 6.283, src[o+4]*2+Math.min(.98, src[o+5])*2*.999], i); L.a[i+5] = src[o+4]*2+Math.min(.98, src[o+5])*.999*2*.5*1; box.expandByPoint(v.set(src[o], src[o+1], src[o+2])); } const g2 = inst(q, L.b); g2.instanceCount = L.n; box.expandByScalar(26); g2.boundingBox = box; g2.boundingSphere = box.getBoundingSphere(new THREE.Sphere()); const m2 = new THREE.Mesh(g2, fmat); m2.matrixAutoUpdate = false; m2.layers.set(2); m2.name = 'farwood'; this.group.add(m2); this.trash.push(g2); }
  }
  update(camera, me) {
    const e = camera.position, fr = this.fr.setFromProjectionMatrix(this.m4.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)), s = this.sph, I = this.imp, R = this.ring; I.n = R.n = 0;
    // cells are coarse; each plant is tested against the four side planes as a sphere
    const pl = fr.planes, seen = (x, y, z, q) => { for (let i = 0; i < 4; i++) { const p = pl[i], n = p.normal; if (n.x*x+n.y*y+n.z*z+p.constant < -q) return false; } return true; };
    const far = (L, src, o, hue) => { if (L.n >= L.cap) return; const i = L.n++*6, A = L.a; A[i] = src[o]; A[i+1] = src[o+1]; A[i+2] = src[o+2]; A[i+3] = src[o+3]; A[i+4] = src[o+4]; A[i+5] = hue+Math.min(.98, src[o+5]); };
    for (const K of this.kinds) { const { a, b, s: sh, src, id } = K, hue = K.k*2; a.n = b.n = sh.n = 0; const lim = K.h > 3 ? L1 : 95;
      for (const c of K.cells) { const dx = c.x-e.x, dz = c.z-e.z, pd = Math.hypot(c.x-me.x, c.z-me.z)-20; s.center.set(c.x, (c.y0+c.y1)/2+K.h*.5, c.z); s.radius = 22+(c.y1-c.y0)/2+K.h*.7; const vis = fr.intersectsSphere(s) && (K.h > 3 || Math.hypot(dx, dz) < 115), shd = pd < 74, rg = K.h > 3 && pd < 110; if (!vis && !shd && !rg) continue;
        for (const o of c.i) { const X = src[o], Z = src[o+2]; if (vis && seen(X, src[o+1]+K.h*.5, Z, K.rs)) { const r = Math.hypot(X-e.x, src[o+1]-e.y, Z-e.z); if (r < L0) a.push(id+o/6); if (r > L0-BAND && r < lim) b.push(id+o/6); if (K.h > 3 && r > L1-BAND) far(I, src, o, hue); }
          if (shd || rg) { const px = X-me.x, pz = Z-me.z, d2 = px*px+pz*pz, al = px*this.sx+pz*this.sz, ac = Math.abs(px*this.sz-pz*this.sx); if (shd && ac < 52 && al > -56 && al < 82) sh.push(id+o/6); if (rg && d2 < 9e3 && d2 > 260) far(R, src, o, hue); } } } }
    for (const T of this.tufts) { T.L.n = 0; for (const c of T.cells) { const d = Math.hypot(c.x-e.x, c.z-e.z)-20; if (d > T.far) continue; s.center.set(c.x, (c.y0+c.y1)/2+.5, c.z); s.radius = 22+(c.y1-c.y0)/2; if (!fr.intersectsSphere(s)) continue; for (const o of c.i) if (Math.hypot(T.src[o]-e.x, T.src[o+2]-e.z) < T.far && seen(T.src[o], T.src[o+1]+.4, T.src[o+2], 2.4)) T.L.push(T.id+o/6); } }
    I.flush(); R.flush(); this.impM.geometry.instanceCount = I.n; this.batch.flush();
  }
  dispose() { this.trash.forEach(t => t.dispose()); this.batch.dispose(); this.rt.dispose(); }
}
