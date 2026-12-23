// Shaders of the coloured model, as in its own page: the light of the sky is computed ahead and stored in each
// vertex, the sun and its shadows are computed here. They write colours ready for the screen.
// L: towards the sun, ombre: shadow map, pas: size of its texel, expo: exposure, cam: the eye, pas0: angle of a pixel.

export const COMMON = /* glsl */ `precision highp float;precision highp int;precision highp sampler2D;
uniform vec3 L;uniform sampler2D ombre;uniform mat4 matO;uniform float pas,expo;uniform vec3 cam;
float h1(ivec3 p){uint h=uint(p.x)*374761393u+uint(p.y)*668265263u+uint(p.z)*1274126177u;h=(h^(h>>13))*1274126177u;h^=h>>16;return float(h&0xffffffu)/16777216.;}
float vn(vec3 p){ivec3 i=ivec3(floor(p));vec3 f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h1(i),h1(i+ivec3(1,0,0)),f.x),mix(h1(i+ivec3(0,1,0)),h1(i+ivec3(1,1,0)),f.x),f.y),mix(mix(h1(i+ivec3(0,0,1)),h1(i+ivec3(1,0,1)),f.x),mix(h1(i+ivec3(0,1,1)),h1(i+ivec3(1,1,1)),f.x),f.y),f.z);}
float ombreA(vec3 p){vec4 q=matO*vec4(p,1.);vec3 s=q.xyz*.5+.5;if(s.x<.002||s.y<.002||s.x>.998||s.y>.998)return 1.;
 vec2 t=s.xy/pas-.5,i=floor(t),f=t-i;float a=0.,w=0.;for(int y=-1;y<=2;y++)for(int x=-1;x<=2;x++){vec2 d=1.9-abs(vec2(x,y)-f);if(d.x<=0.||d.y<=0.)continue;float k=d.x*d.y;w+=k;a+=k*step(s.z,texture(ombre,(i+vec2(x,y)+.5)*pas).r);}return a/w;}
vec3 brume(vec3 c,vec3 p){vec3 d=p-cam;float l=length(d);d/=l;float h=1.-exp(-max(l-45.,0.)*.00095),s=clamp(dot(d,L),0.,1.);return mix(c,(vec3(.62,.70,.80)+vec3(.55,.36,.12)*s*s*s)*.85,h);}
vec3 ton(vec3 c){c*=expo;c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);c=pow(clamp(c,0.,1.),vec3(1./2.2));float g=dot(c,vec3(.333));c=mix(vec3(g),c,.9);return mix(c,c*c*(3.-2.*c),.22);}
const vec3 SOL=vec3(2.9,2.65,2.28);const float CIEL=1.55;const vec3 FOND=vec3(.115,.108,.095);
`;

export const SURFACE_VERTEX = /* glsl */ `#define VERT
in vec3 pos;in vec3 nor;in float mat;in vec3 alb;in vec3 amb;uniform vec3 lo,sp;uniform mat4 viewMatrix,projectionMatrix;out vec3 P,N,A,B;flat out int M;
void main(){P=lo+pos*sp;N=nor;A=alb*alb;B=amb*amb*2.;M=int(mat+.5);gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
`;

export const SURFACE_FRAGMENT = /* glsl */ `in vec3 P,N,A,B;flat in int M;out vec4 o;
float fb(vec3 p,float s,float fp){float r=0.,a=.55;for(int i=0;i<3;i++){float k=clamp(1.4-2.2*fp*s,0.,1.);if(k<=0.)break;r+=a*k*(vn(p*s)-.5);s*=2.13;a*=.6;}return r*2.;}
void main(){vec3 n=normalize(N);float fp=length(P-cam)*pas0,k=1.,b=0.;vec3 a=A;
 if(M==0){
  #ifdef FIN
  float fd=clamp(1.6-fp*14.,0.,1.);if(fd>0.){vec3 p=P*vec3(2.3,2.3,4.6);vec3 q=p*1.4;p.x+=vn(q)*.6;p.z+=vn(q+vec3(9,4,7))*.6;ivec3 c=ivec3(floor(p));float d1=9.,d2=9.,id=0.;
   for(int z=-1;z<=1;z++)for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ivec3 g=c+ivec3(x,y,z);uint h=uint(g.x)*374761393u+uint(g.y)*668265263u+uint(g.z)*1274126177u;h=(h^(h>>13))*1274126177u;h^=h>>16;vec3 r=vec3(g)+.1+.8*vec3(h&1023u,(h>>10)&1023u,(h>>20)&1023u)/1023.-p;float d=dot(r,r);if(d<d1){d2=d1;d1=d;id=float((h>>5)&255u)/255.;}else if(d<d2)d2=d;}
   float j=clamp((sqrt(d2)-sqrt(d1))/.13,0.,1.);k*=1.+fd*((.85+.30*id)*(.84+.16*j)-1.);}
  #endif
  k*=1.+.55*fb(P,24.,fp);}
 else if(M==1)k*=1.+.7*fb(P*vec3(1,1,5),7.,fp*2.);
 else if(M==2)k*=1.+.55*fb(P,45.,fp);else if(M==3)k*=1.+.45*fb(P,22.,fp);else if(M==5)k*=1.+.7*fb(P,9.,fp);else k*=1.+.7*fb(P,12.,fp);
 float nl=dot(n,L);
 #ifdef FIN
 if(M!=1&&fp<.012){float s=M==2?60.:M==5?35.:38.;b=(vn((P+L*.35/s)*s)-vn(P*s))*clamp(1.5-fp*140.,0.,1.)*.9;}
 #endif
 float d=max(nl-b*sqrt(max(0.,1.-nl*nl)+.05),0.),s=d>0.?d*ombreA(P+L*.06+n*(nl>0.?.035:0.)):0.;
 o=vec4(ton(brume(a*max(k,0.)*((B*CIEL+FOND)*(1.-b*.35)+SOL*s),P)),1.);}
`;

export const LEAF_VERTEX = /* glsl */ `in vec3 position;in vec3 ce;in vec3 ax;in vec3 bx;in float ta;in vec3 alb;in vec3 amb;uniform vec3 lo,sp;uniform mat4 viewMatrix,projectionMatrix;out vec3 P;out vec2 q;flat out vec3 C;
void main(){vec3 c=lo+ce*sp;float s=ta*1.2*mix(.42,1.,smoothstep(1.5,16.,distance(c,cam)));q=position.xy;vec3 t=normalize(ax),b=normalize(bx);P=c+(t*position.x+b*position.y)*s;
#ifdef OMBRE
gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
#else
vec3 n=normalize(cross(t,b));float nl=dot(n,L),d=.62*max(nl,0.)+.38*max(-nl,0.)+.12;C=alb*alb*(max(amb*amb*2.*CIEL,vec3(.16,.18,.17))+SOL*d*ombreA(c+L*.12));gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
#endif
}
`;

export const LEAF_FRAGMENT = /* glsl */ `in vec3 P;in vec2 q;flat in vec3 C;out vec4 o;void main(){if(distance(P,cam)<14.&&abs(q.y)>.44*(1.-pow((q.x+.225)/.925,2.)))discard;o=vec4(ton(brume(C*(.86+.28*step(0.,q.y)),P)),1.);}
`;

export const TREE_FRAGMENT = /* glsl */ `in vec3 P;flat in vec3 C;out vec4 o;void main(){o=vec4(ton(brume(C,P)),1.);}
`;

export const GRASS_VERTEX = /* glsl */ `in vec3 position;in vec4 r;uniform mat4 viewMatrix,projectionMatrix;uniform sampler2D sol,teinte;uniform float R;out vec3 P,C;
void main(){vec2 g=cam.xy+mod(r.xy*R-cam.xy,R)-R*.5;vec2 t=(g-vec2(-50.,-40.))/vec2(100.,95.);vec4 e=texture(teinte,t);float d=distance(g,cam.xy),k=clamp((R*.5-d)/(R*.22),0.,1.)*step(e.a,.05+r.z*.5)*step(abs(cam.z-1.6-texture(sol,t).r),6.);
 float an=r.w*6.283,h=(.045+.05*r.z)*k;vec2 w=vec2(cos(an),sin(an))*position.x*.0065*k,l=vec2(sin(an*3.7),cos(an*5.1))*h*.45;P=vec3(g+w+l*position.z,texture(sol,t).r-.01+h*position.z);
 vec3 a=vec3(.12,.175,.036)*(.72+.58*fract(r.w*17.))*(.62+.62*position.z);C=a*(e.rgb*e.rgb*2.*CIEL+SOL*.8*ombreA(P+L*.06));gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
`;

export const GRASS_FRAGMENT = /* glsl */ `in vec3 P,C;out vec4 o;void main(){o=vec4(ton(brume(C,P)),1.);}
`;

export const TREE_VERTEX = /* glsl */ `in vec3 position;in vec4 pl;in float an;uniform mat4 viewMatrix,projectionMatrix;out vec3 P;flat out vec3 C;
void main(){float c=cos(an)*pl.w,s=sin(an)*pl.w;P=pl.xyz+vec3((position.x*c-position.y*s)*1.15,(position.x*s+position.y*c)*1.15,position.z*pl.w);int t=gl_VertexID/3;float h=clamp(position.z/13.,0.,1.);vec3 n=normalize(vec3((P.xy-pl.xy)/(5.*pl.w),h*1.6-.5));
 C=vec3(.105,.165,.035)*(.7+.6*h1(ivec3(t,3,7)))*(vec3(.55,.68,.85)*(.18+.55*h)+SOL*clamp(dot(n,L)*.75+.25,0.,1.)*.85);gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
`;

export const SKY_VERTEX = /* glsl */ `in vec3 position;uniform mat4 viewMatrix,projectionMatrix;out vec3 P;void main(){P=position;gl_Position=(projectionMatrix*vec4(mat3(viewMatrix)*position,1.)).xyww;}
`;

export const SKY_FRAGMENT = /* glsl */ `in vec3 P;out vec4 o;void main(){vec3 d=normalize(P);float z=max(d.z,.0001),zz=pow(z,.55),s=clamp(dot(d,L),0.,1.);vec3 c=mix(vec3(.62,.74,.90),vec3(.13,.28,.60),zz)+vec3(.5,.36,.2)*pow(s,5.);
 vec2 q=d.xy/(z+.13);float n=0.,a=.5;vec2 w=q*1.7+37.;for(int i=0;i<6;i++){n+=a*vn(vec3(w,float(i)*3.));w*=2.03;a*=.5;}float k=smoothstep(.57,.82,n)*clamp(z*7.,0.,1.)*.75;c=mix(c,vec3(.98,.95,.92)+.35*s,k)+vec3(1.,.8,.55)*.9*pow(s,300.)*2.;o=vec4(ton(c),1.);}
`;

export const DEPTH_ONLY = /* glsl */ `out vec4 o;
void main(){o=vec4(1.);}
`;
