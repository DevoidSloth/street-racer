// Shared shading of Porto Amalfa: one low sun with a whole-map shadow map, baked sky and bounce light, haze taken from the sky itself.
export const COMMON = /* glsl */`
precision highp sampler2DArray;precision highp sampler2DShadow;
uniform sampler2D uSky,uLightMap,uAmbMap;uniform sampler2DShadow uSunMap;uniform mat4 uSunMat;uniform vec3 uSunDir,uSunCol,uAmb;uniform float uTime,uCitySize,uFogDensity;
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vn(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.3;a*=.5;}return s;}
vec2 skyUv(vec3 d){return vec2(atan(d.z,abs(d.x)<1e-5?1e-5:d.x)*.1591549+.5,sqrt(clamp(d.y,0.,1.)));}
vec3 skyL(vec3 d,float lod){return textureLod(uSky,skyUv(d),lod).rgb;}
vec3 hazeCol(vec3 d){float m=max(dot(normalize(vec3(d.x,.0,d.z)),normalize(vec3(uSunDir.x,0.,uSunDir.z))),0.);vec3 h=skyL(normalize(vec3(d.x,.075,d.z)),5.5);return min(h,vec3(2.6))*mix(vec3(.62,.66,.74),vec3(.80,.72,.62),m*m);}
vec3 fogged(vec3 c,vec3 p){vec3 V=p-cameraPosition;float d=length(V);float h=exp(-max(p.y+cameraPosition.y,0.)*.0042);float x=d*uFogDensity*mix(.72,1.12,h);c=mix(c,hazeCol(V/d),1.-exp(-pow(max(x,0.),1.45)));return vec3(c.r>=0.?min(c.r,80.):0.,c.g>=0.?min(c.g,80.):0.,c.b>=0.?min(c.b,80.):0.);}
float sunMap(vec3 w,float r){vec3 q=(uSunMat*vec4(w,1.)).xyz;if(any(lessThan(q,vec3(.001)))||any(greaterThan(q,vec3(.999))))return 1.;float a=h21(gl_FragCoord.xy)*6.283;vec2 e=vec2(cos(a),sin(a));mat2 R=mat2(e,-e.y,e.x);vec2 px=vec2(1./8192.,1./4096.)*r;float s=texture(uSunMap,q);
 s+=texture(uSunMap,vec3(q.xy+R*vec2(.9,.2)*px,q.z));s+=texture(uSunMap,vec3(q.xy+R*vec2(-.4,.8)*px,q.z));s+=texture(uSunMap,vec3(q.xy+R*vec2(-.6,-.7)*px,q.z));s+=texture(uSunMap,vec3(q.xy+R*vec2(.45,-.5)*px,q.z));return s*.2;}
vec3 degi(vec3 g){return g*g*4.;}
`;
// what the lead's asphalt shader needs from this map
export const HOOK = COMMON.replace(/uniform (float|vec3|sampler2D) [^;]*;/g, '').replace(/float h11[\s\S]*?(?=vec2 skyUv)/, '').replace('precision highp sampler2DShadow;', 'precision highp sampler2DShadow;uniform sampler2D uSky,uAmbMap;') + /* glsl */`
float mapSun(vec3 w){return sunMap(w+vec3(0.,.06,0.)+uSunDir*.12,1.6);}
vec3 mapAmb(vec3 w){return degi(texture(uAmbMap,w.xz/uCitySize+.5).rgb)*AMB_GAIN;}
vec3 mapFog(vec3 d){return hazeCol(d);}
`;
