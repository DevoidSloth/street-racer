import * as THREE from 'three';
import { NOISE, FSQ_VS, CARS } from './glsl.js';

// Tileable asphalt: rgb = normal xy + height, a = aggregate brightness
export function bakeAsphalt(renderer, res = 2048) {
  const rt = new THREE.WebGLRenderTarget(res, res, { depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping });
  rt.texture.anisotropy = 16;
  const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, depthTest: false, uniforms: { r: { value: res } }, vertexShader: FSQ_VS, fragmentShader: NOISE + `
  in vec2 vUv; out vec4 o; uniform float r;
  vec2 stones(vec2 uv,float n){vec2 p=uv*n,i=floor(p),f=fract(p);float d=9.,id=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y);vec2 c=mod(i+g,n);vec2 k=h22(c+n);float q=length(g+k-f)*(1.1+.6*h21(c+3.));if(q<d){d=q;id=h21(c+9.);}}return vec2(d,id);}
  float tn(vec2 uv,float n){vec2 p=uv*n,i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(mod(i,n)),h21(mod(i+vec2(1,0),n)),f.x),mix(h21(mod(i+vec2(0,1),n)),h21(mod(i+vec2(1,1),n)),f.x),f.y);}
  float H(vec2 uv){vec2 a=stones(uv,170.),b=stones(uv+.37,330.);float s=smoothstep(.75,.15,a.x)*(.55+.45*a.y);float t=smoothstep(.7,.1,b.x)*.5*b.y;return clamp(max(s,t)*.8+tn(uv,24.)*.12+tn(uv,700.)*.12,0.,1.);}
  void main(){float e=1./r;float h=H(vUv);vec2 g=vec2(H(vUv+vec2(e,0))-H(vUv-vec2(e,0)),H(vUv+vec2(0,e))-H(vUv-vec2(0,e)));vec2 a=stones(vUv,170.);
  o=vec4(clamp(.5-g*.9,0.,1.),h,.35+.65*a.y*smoothstep(.7,.2,a.x));}` });
  const sc = new THREE.Scene(), q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m); q.frustumCulled = false; sc.add(q);
  renderer.setRenderTarget(rt); renderer.render(sc, new THREE.Camera()); renderer.setRenderTarget(null); m.dispose();
  const T = rt.texture; T.addEventListener('dispose', function f() { T.removeEventListener('dispose', f); rt.dispose(); }); return T;
}

export class Ground {
  constructor(renderer, U, marks, size, env, geos, hook) {
    this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, samples: 0 });
    this.cam = new THREE.PerspectiveCamera(); this.cam.layers.enable(0); this.cam.layers.enable(1); this.scale = .5;
    this.mat = new THREE.Matrix4();
    this.uniforms = { uReflMat: { value: this.mat }, uRefl: { value: this.rt.texture }, uAsphalt: { value: bakeAsphalt(renderer) }, uMarks: { value: marks }, uRain: U.uRain, uTime: U.uTime,
      uLightMap: U.uLightMap, uCitySize: U.uCitySize, uWet: U.uWet, uFogColor: U.uFogColor, uFogDensity: U.uFogDensity, uCarN: U.uCarN, uCarA: U.uCarA, uCarB: U.uCarB, uCarG: U.uCarG, uProbe: U.uProbe };
    this.env = env; const hill = !env.flat; this.hill = hill; this.uniforms.uSunDir = U.uSunDir; this.uniforms.uSunCol = U.uSunCol; this.uniforms.uAmb = U.uAmb; this.uniforms.uSnow = U.uSnow;
    const lit = THREE.UniformsUtils.clone(THREE.UniformsLib.lights); Object.assign(this.uniforms, lit, hook?.uniforms);
    const m = this.material = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, lights: true, defines: { GLOWK: env.snowMask ? '.22' : '1.', ...(hill && { HILL: 1 }), ...(env.snowMask && { SNOWMASK: 1 }), ...(hook && { HOOK: 1 }) }, uniforms: this.uniforms,
      vertexShader: `#include <common>
      #include <shadowmap_pars_vertex>
      out vec3 vW;out vec3 vGN;out vec4 vR;uniform mat4 uReflMat;void main(){vec4 worldPosition=modelMatrix*vec4(position,1.);vec4 w=worldPosition;vW=w.xyz;vGN=normalize(mat3(modelMatrix)*normal);vec3 transformedNormal=normalMatrix*normal;
      #include <shadowmap_vertex>
      vR=uReflMat*w;gl_Position=projectionMatrix*viewMatrix*w;}`,
      fragmentShader: `precision highp sampler2DArray;
      #include <common>
      #include <packing>
      #include <lights_pars_begin>
      #include <shadowmap_pars_fragment>
      #include <shadowmask_pars_fragment>
      in vec3 vGN;uniform samplerCube uProbe;uniform vec3 uSunDir,uSunCol,uAmb;uniform float uSnow;
      in vec3 vW;in vec4 vR;out vec4 o;uniform sampler2D uRefl,uAsphalt,uLightMap;uniform sampler2DArray uMarks;uniform float uTime,uCitySize,uWet,uFogDensity,uRain;uniform vec3 uFogColor;` + CARS + NOISE + (hook?.glsl ?? '') + `
      vec3 ripple(vec2 p,float t){vec2 i=floor(p),f=fract(p);vec2 n=vec2(0.);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y);vec2 k=h22(i+g);float ph=fract(t*.9+k.x*7.1+k.y*3.);vec2 d=g+k-f;float r=length(d);float w=sin((r-ph*.9)*34.)*smoothstep(.16,.0,abs(r-ph*.9))*(1.-ph)*(1.-ph);n+=d/(r+.001)*w;}return vec3(n,0.);}
      void main(){
        vec2 p=vW.xz;vec3 V=cameraPosition-vW;float dist=length(V);V/=dist;
        vec2 muv=p/uCitySize+.5;vec2 tl=clamp(floor(muv*2.),0.,1.);vec2 tuv=fract(clamp(muv,.0001,.9999)*2.);
        vec4 mk=textureGrad(uMarks,vec3(tuv,tl.y*2.+tl.x),dFdx(muv)*2.,dFdy(muv)*2.);
        {float tx=uCitySize/8192.,fp=length(fwidth(p));float w=clamp(fp/tx*.25,.03,.5);vec2 e=(vec2(vn2(p*31.),vn2(p*37.+5.))-.5)*.02*smoothstep(.03,.004,fp);vec2 sm=mk.rg;if(fp<tx){ // cubic B-spline: smooth edges, and a double line stays double
          float L=tl.y*2.+tl.x;vec2 P=tuv*4096.-.5,i=floor(P),f=P-i,q=1.-f;vec2 w0=q*q*q/6.,w1=(4.-6.*f*f+3.*f*f*f)/6.,w3=f*f*f/6.,g0=w0+w1,g1=1.-g0;vec2 h0=(i-.5+w1/g0)/4096.,h1=(i+1.5+w3/g1)/4096.;
          sm=g0.y*(g0.x*textureLod(uMarks,vec3(h0,L),0.).rg+g1.x*textureLod(uMarks,vec3(h1.x,h0.y,L),0.).rg)+g1.y*(g0.x*textureLod(uMarks,vec3(h0.x,h1.y,L),0.).rg+g1.x*textureLod(uMarks,vec3(h1,L),0.).rg);}
        vec2 c=smoothstep(vec2(.45-w*.7),vec2(.45+w*.7),sm+e);mk.rg=mix(c,mk.rg,smoothstep(.25,.6,fp/tx*.5));}
        vec3 GN=normalize(vGN);float px=max(length(dFdx(p)),length(dFdy(p)));
        vec4 a1=texture(uAsphalt,p/1.7),a2=texture(uAsphalt,mat2(.8,.6,-.6,.8)*p/4.3+.3);
        float big=fbm2(p*.09),mid=fbm2(p*.55+9.);
        // wheel-track polish, tar seams, patches
        float patchy=smoothstep(.56,.60,vn2(floor(p*.16+vec2(.0,big*.0))*3.7))*.5;
        vec3 alb=vec3(.034,.035,.039)*(.55+a1.a*.75)*(.72+.6*mid);alb*=1.-.35*patchy;{float g1=h21(floor(p*140.)),k=smoothstep(.006,.0015,px);alb*=mix(1.,.55+.9*g1,k*.55);alb+=vec3(.05,.048,.044)*step(.93,g1)*k;alb*=.86+.28*vn2(p*vec2(.9,.9)+3.);}
        vec2 cq=p+vec2(vn2(p*2.3+7.),vn2(p*2.3+31.))*.34+vec2(vn2(p*9.),vn2(p*9.+17.))*.09;   // jagged, and broken into open pieces: a plain contour line closes into loops
        float crack=smoothstep(.0055,.0,abs(fbm2(cq*vec2(.21,.33))-.5))*smoothstep(.5,.66,vn2(p*.55+53.))*smoothstep(.45,.65,big);alb*=1.-.42*crack;
        float wear=smoothstep(.18,.62,a1.b+mid*.55);
        alb=mix(alb,vec3(.52,.53,.54)*(.6+.4*a1.a),mk.r*wear*.85);alb=mix(alb,vec3(.55,.34,.04)*(.6+.4*a1.a),mk.g*wear*.85);
        // water: film everywhere, standing puddles in the lows
        float lows=fbm2(p*.13+31.)*.65+mid*.25+mk.b*.45-a2.b*.10;
        #ifdef HILL
        float pud=smoothstep(.46,.70,lows+(uWet-.6)*.35);
        #else
        float pud=smoothstep(.50,.60,lows+(uWet-.6)*.35);
        #endif
        #ifdef SNOWMASK
        float ice=1.-mk.a;pud=ice*(.75+.25*smoothstep(.3,.6,mid));alb=mix(alb,vec3(.040,.075,.092)*(.6+.8*mid),ice);
        #endif
        float film=clamp(uWet*(.75-.5*a1.b)+.2*mid,0.,1.);
        float wet=max(film,pud);
        vec2 n1=(a1.rg-.5)*1.3+(a2.rg-.5)*.6;n1*=smoothstep(.022,.002,px);
        vec2 n=n1*mix(1.,.28,film)*(1.-pud);
        float near=smoothstep(26.,4.,dist);
        if(near>.0&&uRain>.01){vec2 r=ripple(p*3.2,uTime).xy+ripple(p*5.1+7.,uTime*1.13).xy*.7;n+=r*near*uRain*(.05+.16*pud);}
        n+=pud*(vec2(vn2(p*2.2+uTime*.7),vn2(p*2.2+9.-uTime*.6))-.5)*.012;
        vec3 N=normalize(GN+vec3(n.x,0.,n.y));
        float nv=clamp(dot(N,V),.02,1.);
        #ifdef HILL
        pud=smoothstep(0.,1.,pud)*.8; // the probe is coarse: keep puddles soft-edged and slightly rough
        float rough=mix(mix(.62,.30,film),.14,pud);
        #else
        float rough=mix(mix(.62,.30,film),.03,pud);
        #endif
        float F=.02+.98*pow(1.-nv,5.);F=mix(F*(1.-rough*.55)*mix(.30,1.,film),F,pud);
        #ifdef HILL
        vec3 rv=reflect(-V,N);rv.y=abs(rv.y);vec3 refl=min(textureLod(uProbe,vec3(-rv.x,rv.y,rv.z),log2(1.+330.*rough*rough)).rgb,vec3(24.));
        #else
        // planar reflection, stretched vertically with roughness like real wet asphalt
        vec2 ruv=vR.xy/vR.w;vec2 off=n*vec2(.11,.20)*(1.-exp(-dist*.18));ruv+=off;
        float lod=rough*7.2*(1.-.35*smoothstep(4.,60.,dist));float st=rough*.16;
        vec3 refl=vec3(0.);float ws=0.;
        for(int i=-3;i<=3;i++){float t=float(i)/3.;float w=exp(-t*t*1.7);vec2 u=clamp(ruv+vec2(0.,t*st),.002,.998);refl+=min(textureLod(uRefl,u,lod).rgb,vec3(24.))*w;ws+=w;}
        refl/=ws;
        #endif
        // diffuse light
        
        #ifdef HOOK
        vec3 amb=mapAmb(vW);float sh=min(getShadowMask(),mapSun(vW));
        #else
        vec3 amb=uAmb;float sh=getShadowMask();
        #endif
        vec3 E=textureLod(uLightMap,muv,0.).rgb+amb;float ndl=max(dot(N,uSunDir),0.);E+=uSunCol*ndl*sh;
        float occ=1.;vec3 car=vec3(0.);
        for(int i=0;i<uCarN;i++){vec4 A=uCarA[i],B=uCarB[i];vec2 d=p-A.xy;if(dot(d,d)>3600.)continue;
          vec2 l=vec2(d.x*A.z-d.y*A.w,d.x*A.w+d.y*A.z); // local fwd, right
          vec2 q=abs(l)-(B.xy-vec2(.28,.18));float sd=length(max(q,0.))+min(max(q.x,q.y),0.);
          occ*=mix(1.,smoothstep(-.22,.62,sd),.93);
          float under=smoothstep(.0,.0+.9,sd+.30);car+=uCarG[i].rgb*GLOWK/(1.+dot(uSunCol,vec3(1.6)))*(exp(-max(sd,0.)*2.1)*smoothstep(-.5,.05,sd)*1.7+exp(-max(sd,0.)*.75)*.22);
          float fx=l.x-B.x;if(fx>0.&&B.w>.01){for(int s=-1;s<=1;s+=2){float ly=l.y-float(s)*B.y*.68;float ang=ly/(fx+.6);float beam=exp(-ang*ang*7.)*smoothstep(.1,3.2,fx)*(1.-smoothstep(22.,46.,fx));beam*=14./(6.+fx*fx*.09)*(1.+.8*exp(-pow((fx-9.)*.16,2.)));car+=vec3(1.,.95,.84)*beam*B.w*.62/(1.+dot(uSunCol,vec3(1.2)));}}
          float bx=-l.x-B.x;if(bx>-.4){float w=exp(-max(bx,0.)*.55)*exp(-pow(l.y/(B.y*1.3+max(bx,0.)*.5),2.));car+=vec3(1.,.03,.02)*w*(.16+B.z*1.5)*GLOWK/(1.+dot(uSunCol,vec3(1.6)));}
        }
        vec3 dif=alb*mix(1.,.62,wet)*(E*occ+car*1.0);
        // snow: packed in the tracks, loose on the shoulders
        if(uSnow>.01){
        #ifdef SNOWMASK
        float sn=smoothstep(.35,.75,mk.b*1.15+(mid-.47)*.8)*(1.-ice);
        #else
        float sn=clamp(uSnow*(.35+mid*.9)+mk.b*.6-(mk.r+mk.g)*.15,0.,1.);sn=smoothstep(.35,.75,sn);
        #endif
        dif=mix(dif,vec3(.62,.67,.74)*(.8+.3*a2.a)*(E*occ+car),sn);F*=1.-sn*.8;}
        vec3 col=dif*(1.-F)+refl*F*mix(1.,occ*.85+.15,.8)*mix(1.55,1.25,pud);
        {vec3 Hh=normalize(V+uSunDir);float a=max(rough*rough,.004);float nh=max(dot(N,Hh),0.);float d=nh*nh*(a*a-1.)+1.;col+=uSunCol*sh*ndl*min(a*a/(3.1416*d*d),60.)*F*.5*mix(.35,1.,wet)*(.4+1.2*a1.a*a1.a);}
        // glint of wet aggregate under lights
        col+=(E*occ+car*.7)*pow(a1.a,6.)*.05*film*smoothstep(.02,.003,px)*step(.86,h21(floor(p*190.)));
        float f=1.-exp(-pow(dist*uFogDensity,2.));
        #ifdef HOOK
        vec3 fogc=mapFog(-V);
        #else
        vec3 fogc=uFogColor+E*.10;
        #endif
        o=vec4(mix(col,fogc,f),1.);
      }` });
    this.mesh = new THREE.Group(); this.mesh.name = 'ground'; const flatGeo = new THREE.PlaneGeometry(size*1.6, size*1.6, 1, 1).rotateX(-Math.PI/2);
    for (const g of hill ? geos : [flatGeo]) { const q = new THREE.Mesh(g, m); q.receiveShadow = true; q.frustumCulled = hill; q.layers.set(2); this.mesh.add(q); }
    // cheap ground for the probe
    this.dark = new THREE.Group(); const dm = ( new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { uLightMap: U.uLightMap, uCitySize: U.uCitySize, uSunCol: U.uSunCol, uAmb: U.uAmb, uSunDir: U.uSunDir }, vertexShader: `out vec2 v;uniform float uCitySize;void main(){vec4 w=modelMatrix*vec4(position,1.);v=w.xz/uCitySize+.5;gl_Position=projectionMatrix*viewMatrix*w;}`, fragmentShader: `in vec2 v;uniform vec3 uSunCol,uAmb,uSunDir;uniform sampler2D uLightMap;out vec4 o;void main(){o=vec4(texture(uLightMap,v).rgb*.09+(uAmb+uSunCol*uSunDir.y*.6)*.09,1.);}` }));
    for (const g of hill ? geos : [flatGeo]) { const q = new THREE.Mesh(g, dm); q.layers.set(3); q.frustumCulled = hill; this.dark.add(q); }
  }
  resize(w, h) { if (!this.dead) this.rt.setSize(Math.max(4, w*this.scale|0), Math.max(4, h*this.scale|0)); }
  dispose() { this.dead = true; this.mesh.removeFromParent(); this.dark.removeFromParent(); this.material.dispose(); this.rt.dispose(); this.uniforms.uAsphalt.value.dispose(); this.uniforms.uMarks.value?.dispose(); }
  renderReflection(renderer, scene, camera) {
    if (this.hill) return;
    const c = this.cam, p = new THREE.Vector3().setFromMatrixPosition(camera.matrixWorld); if (p.y < .02 || this.dead) return; // frames still run while the next map loads
    const f = new THREE.Vector3(0, 0, -1).transformDirection(camera.matrixWorld), u = new THREE.Vector3(0, 1, 0).transformDirection(camera.matrixWorld);
    c.position.set(p.x, -p.y, p.z); c.up.set(u.x, -u.y, u.z); c.lookAt(p.x+f.x, -p.y-f.y, p.z+f.z);
    c.near = camera.near; c.far = camera.far; c.updateMatrixWorld(); c.projectionMatrix.copy(camera.projectionMatrix);
    this.mat.set(.5,0,0,.5, 0,.5,0,.5, 0,0,.5,.5, 0,0,0,1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);
    // oblique near plane so nothing below the road leaks in
    const pl = new THREE.Plane(new THREE.Vector3(0, 1, 0), -.01).applyMatrix4(c.matrixWorldInverse), cp = new THREE.Vector4(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant), e = c.projectionMatrix.elements;
    const q = new THREE.Vector4((Math.sign(cp.x)+e[8])/e[0], (Math.sign(cp.y)+e[9])/e[5], -1, (1+e[10])/e[14]); cp.multiplyScalar(2/cp.dot(q));
    e[2] = cp.x; e[6] = cp.y; e[10] = cp.z+1; e[14] = cp.w; c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    const old = renderer.getRenderTarget(), au = renderer.shadowMap.autoUpdate; renderer.shadowMap.autoUpdate = false;
    renderer.setRenderTarget(this.rt); renderer.clear(); renderer.render(scene, c); renderer.setRenderTarget(old); renderer.shadowMap.autoUpdate = au;
  }
}
