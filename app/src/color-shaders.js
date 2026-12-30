// Shaders of the coloured model, as in its own page: the light of the sky is computed ahead and stored in each
// vertex, the sun and its shadows are computed here. They write colours ready for the screen.
// masque: where the rebuilt parts stand; restit: the one shown, 1 church, 2 galleries, 3 refectory, 4 west range, 5 all, 0 none (see church.js);
// below 0, today's abbey with the Projet 2030, -1 its first version, -2 the second (see projet.js). baisse: the light that today's walls keep then.
// creux: rooms with a model of their own, each as the matrix that brings it into a cube of side 2 (w: 1 for a round one);
// nothing else is drawn inside. L: towards the sun, ombre: shadow map, pas: size of its texel, expo: exposure, cam: the eye, pas0: angle of a pixel.

export const COMMON = /* glsl */ `precision highp float;precision highp int;precision highp sampler2D;precision highp sampler3D;
uniform vec3 L;uniform sampler3D ombrage;uniform sampler2D emprise;uniform sampler2D masque;uniform float restit;uniform float perte;uniform vec2 coup;uniform sampler2D ombre;uniform mat4 matO;uniform float pas,expo;uniform vec3 cam;uniform mat4 creux[20];uniform int creuxN;uniform sampler2D ombreG;uniform mat4 matG;uniform float gens;
// The shadows of the people of the rebuilt abbey, around the eye (see people.js).
float ombreGens(vec3 p){if(gens<.5)return 1.;vec3 s=(matG*vec4(p,1.)).xyz*.5+.5;if(s.x<.01||s.y<.01||s.x>.99||s.y>.99||s.z>1.)return 1.;vec2 n=vec2(textureSize(ombreG,0)),t=s.xy*n-.5,i=floor(t),f=t-i;float a=0.;
 for(int y=0;y<2;y++)for(int x=0;x<2;x++)a+=(x==0?1.-f.x:f.x)*(y==0?1.-f.y:f.y)*step(s.z-.0004,texelFetch(ombreG,ivec2(i)+ivec2(x,y),0).r);return a;}
float h1(ivec3 p){uint h=uint(p.x)*374761393u+uint(p.y)*668265263u+uint(p.z)*1274126177u;h=(h^(h>>13))*1274126177u;h^=h>>16;return float(h&0xffffffu)/16777216.;}
float vn(vec3 p){ivec3 i=ivec3(floor(p));vec3 f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h1(i),h1(i+ivec3(1,0,0)),f.x),mix(h1(i+ivec3(0,1,0)),h1(i+ivec3(1,1,0)),f.x),f.y),mix(mix(h1(i+ivec3(0,0,1)),h1(i+ivec3(1,0,1)),f.x),mix(h1(i+ivec3(0,1,1)),h1(i+ivec3(1,1,1)),f.x),f.y),f.z);}
float ombreA(vec3 p){vec4 q=matO*vec4(p,1.);vec3 s=q.xyz*.5+.5;if(s.x<.002||s.y<.002||s.x>.998||s.y>.998)return 1.;
 vec2 t=s.xy/pas-.5,i=floor(t),f=t-i;float a=0.,w=0.;for(int y=-1;y<=2;y++)for(int x=-1;x<=2;x++){vec2 d=1.9-abs(vec2(x,y)-f);if(d.x<=0.||d.y<=0.)continue;float k=d.x*d.y;w+=k;a+=k*step(s.z,texture(ombre,(i+vec2(x,y)+.5)*pas).r);}return a/w*ombreGens(p);}
vec2 enUV(vec2 p){return vec2(p.x*.94552-p.y*.32556,p.x*.32556+p.y*.94552);}
// Which part a place belongs to; d widens the church and the refectory, whose walls face the galleries.
float bat(vec2 q,float d){return q.y>29.4-d||(q.x>11.4-d&&q.y>20.)||(d>0.&&q.x>8.5&&q.y>27.5)?1.:q.y<-3.9+d*.5&&q.x<4.8?3.:2.;}
// Where the west range stood: what takes its place today, less the abbot's tower and what is left of its stairs.
bool ouest(vec2 q,float z){return z>-2.6&&q.y>-15.&&q.y<29.35&&q.x<(q.y>28.4?-24.8:q.y>-2.4?-22.05-.0235*(q.y+1.5):-21.3-.0235*(q.y+4.))&&q.x>(q.y>-6.&&q.y<0.?-32.4:-30.6-.0235*(q.y+11.))&&length(q-vec2(-31.4,-16.5))>(z>7.2?6.6:4.95)&&!(q.x<-28.6&&q.y<-10.7);}
// What takes the place of the corner of the west and north galleries, a kitchen of later days; and, all standing, the ruins at
// the foot of the church. The same in pipeline/fly_drone.py.
bool angle(vec2 q,float z){return q.y>22.3&&q.y<31.5&&((q.y>22.95&&q.y<29.9&&q.x>-21.47&&q.x<-14.4&&z>-2.6)||(z>3.9&&q.y>22.33&&q.x>-23.4&&q.x<-14.)||(q.x>-15.9&&q.x<-14.4&&q.y<29.9&&z>-1.75)||(restit>4.5&&q.y>25.&&q.y<31.2&&q.x>-21.4&&q.x<11.3&&z>-2.6));}
// What was lost, and when (see VIEWS in pipeline/aim_tour.py): 1 the farmyard, 2 the refectory's vaults and the south gallery, 3 the nave,
// 4 the west range, the other galleries and the high roofs, 5 the choir and its tower. perte: how many are gone; its fraction, the next one
// glowing, then going from the top. coup: a blow to what stays standing, x where (1 east range, 2 the church and the two other ranges), y how fresh.
float etape(vec2 q){if(q.x<-43.)return 1.;if(q.y>29.4||(q.x>11.4&&q.y>20.))return q.x<13.4?3.:5.;if(q.x<-21.35)return 4.;return (q.y<-3.9&&q.x<4.8)||(q.y<.45&&q.x>-15.6&&q.x<11.)?2.:4.;}
bool perdu(vec3 p){if(perte<=0.)return false;float s=etape(enUV(p.xy)),f=perte-s+1.;if(f>=1.)return true;if(f<=.4)return false;float h=clamp((p.z+2.5)/(s==5.?25.:s==3.?15.:11.),0.,1.);return (1.-h)*.7+.3*vn(p*1.7)<(f-.4)*1.7;}
vec3 braise(vec3 c,vec3 p,bool reste){if(perte<=0.&&coup.y<=0.)return c;vec2 q=enUV(p.xy);float s=etape(q),f=perte-s+1.,k=!reste&&f>0.&&f<1.?smoothstep(0.,.3,f)*.72:0.;
 if(coup.y>0.&&(coup.x<1.5?s==4.&&q.x>10.9:q.x>-43.&&(s==3.||s==5.||q.x<-21.35||(q.y<-3.9&&q.x<4.8))))k=max(k,coup.y*.72);return mix(c,vec3(.98,.36,.12)*(.3+.9*dot(c,vec3(.3,.5,.2))),k);}
// When everything stands, it is drawn for itself (see pipeline/whole): of what the laser saw between these walls, only the ground stays, and not
// under the buildings (emprise), until they are lost.
bool dans(vec3 p){vec2 q=enUV(p.xy);return restit>4.5&&q.x>-43.&&q.x<45.&&q.y>-24.&&q.y<52.&&!perdu(p);}
vec2 masq2(vec3 p){if(restit<.5||p.z<-3.||(restit>4.5&&perdu(p)))return vec2(0.);vec2 q=enUV(p.xy);if(restit>1.5&&(restit<2.5||restit>4.5)&&angle(q,p.z))return vec2(q.x>-16.6&&q.y<25.?.6:1.,0.);
 if(restit>4.5){vec2 k=(q-vec2(-37.,-21.))/vec2(70.,54.);if(k.x>0.&&k.y>0.&&k.x<1.&&k.y<1.&&textureLod(emprise,k,0.).r>.5)return vec2(1.,0.);}
 else if(restit>3.5&&ouest(q,p.z))return vec2(q.x>-30.05-.0235*(q.y+11.)?1.:.5,0.);vec2 du=restit>4.5?vec2(1.):vec2(bat(q,.4)==restit,bat(q,0.)==restit);vec2 t=(q-vec2(-27.5,-16.5))/vec2(63.,70.);return t.x>0.&&t.y>0.&&t.x<1.&&t.y<1.?textureLod(masque,t,0.).rg*du:vec2(0.);}
// The garth of the rebuilt abbey: a lawn, without today's path across it.
bool preau(vec2 q){return restit>4.5&&q.x>-15.6&&q.x<8.4&&q.y>.2&&q.y<26.3;}
// The big trees hide the front of the west range: when it stands, they grow 38 m further west.
// Those before the refectory go underground when everything stands, and so do the bushes of today's garden in the garth.
vec3 recule(vec3 p){vec2 q=enUV(p.xy);if(preau(q)&&(length(q-vec2(-10.8,10.5))<4.8||length(q-vec2(-.8,15.8))<2.))return p-vec3(0.,0.,90.);if(restit>4.5&&((q.x>-25.&&q.x<6.&&q.y<-20.&&q.y>-50.&&p.z>1.)||(q.x>25.4&&q.x<30.&&q.y>-1.2&&q.y<3.2&&p.z<1.)))return p-vec3(0.,0.,90.);return restit>3.5&&q.x<(p.z>2.?-25.5:-27.2)&&q.x>-58.&&q.y>(q.x<-39.?-22.:q.x<-36.5?-13.:-7.)&&q.y<37.?p+vec3(-35.93,12.37,0.):p;}
// Where the Projet 2030 has its floors: neither today's ground nor what grows there. The same in pipeline/projet/foot.py.
bool projet(vec2 q){vec2 c=vec2(dot(q-vec2(7.2,.4),vec2(.99933,.03664)),dot(q-vec2(7.2,.4),vec2(-.03664,.99933)));
 return (q.x>-23.9&&q.x<13.&&q.y>31.&&q.y<41.4)||(q.x>-15.8&&c.x<4.82&&c.y>-4.12&&q.y<29.4&&(c.y<0.||c.x>0.||(c.y>23.8&&q.x>-14.32)))||(q.x>-11.75&&q.x<3.9&&q.y>-13.2&&q.y<-3.8)||(q.x>-40.2&&q.x<-21.7&&q.y>-3.95&&q.y<-.95)
 ||(restit<-1.5&&((q.x>12.95&&q.x<21.4&&q.y>20.9&&q.y<49.3)||(q.x>20.&&q.x<28.6&&q.y>31.2&&q.y<40.1)||length(q-vec2(28.6,35.6))<5.55||(q.x>21.2&&q.x<25.7&&q.y>40.9&&q.y<49.1)||length(q-vec2(25.8,46.9))<2.1||length(q-vec2(25.6,42.8))<1.9||(q.x>21.2&&q.x<24.6&&q.y>21.2&&q.y<30.6)||length(q-vec2(24.6,28.1))<2.1||length(q-vec2(24.6,23.4))<2.1));}
// The rubble it clears away. m: what it is made of (see SURFACE_VERTEX).
bool ote(vec3 p,int m){if(restit>-.5)return false;vec2 q=enUV(p.xy);return ((m==5||m==6)&&p.z<9.&&projet(q))||(q.x>-11.75&&q.x<(q.y>-5.5?2.8:3.45)&&q.y>-12.87&&q.y<-3.9&&p.z<1.)||(q.x>-15.6&&q.x<11.&&q.y-.03667*q.x>-3.414&&q.y<.1&&p.z<-.6)||(q.x>-10.6&&q.x<3.45&&q.y>-14.4&&q.y<-12.8&&p.z>.1&&p.z<1.2);}
float baisse(vec3 p){if(restit>-.5)return 1.;vec3 t=(vec3(enUV(p.xy),p.z)-vec3(-26.,-21.,-3.5))/vec3(56.,72.,17.),b=min(t,1.-t);float d=min(b.x,min(b.y,b.z));if(d<=0.)return 1.;float s=textureLod(ombrage,t,0.).r;return mix(1.,s*s*1.25,smoothstep(0.,.03,d));}
float masq(vec3 p){return masq2(p).r;}
bool debris(vec3 p){vec2 q=enUV(p.xy);return (restit==3.||restit>4.5)&&p.z>1.5&&q.x>-21.4&&q.x<4.3&&q.y>-20.&&q.y<-15.;}
bool vide(vec3 p){if(restit>4.5)return false;for(int i=0;i<creuxN;i++){vec4 q=creux[i]*vec4(p,1.);if(abs(q.z)<1.&&(q.w>.5?dot(q.xy,q.xy)<1.:max(abs(q.x),abs(q.y))<1.))return true;}return false;}
bool cache(vec3 p){if(restit<-.5){vec2 q=enUV(p.xy);return p.z<9.&&(projet(q)||(q.x>-41.5&&q.x<-21.&&q.y>-5.4&&q.y<.5));}vec2 m=masq2(p);return m.r>.24||(m.g>.5&&p.z<1.6);}
float sousToit(vec3 p){if(restit!=2.||p.z>4.3)return 1.;vec2 q=enUV(p.xy);if(q.x<-15.3||q.y<-4.3||q.y>30.2||q.x>12.7)return 1.;float e=11.3-.0396*(q.y-24.)-q.x,n=29.4-q.y,s=q.y+4.,d=min(max(e,-.3),min(max(n,-.3),max(s,-.3)));if(d>4.4||p.z>4.25-.56*max(d,0.))return 1.;return mix(.30,.75,smoothstep(1.5,4.4,d));}
vec3 brume(vec3 c,vec3 p){vec3 d=p-cam;float l=length(d);d/=l;float h=1.-exp(-max(l-45.,0.)*.00095),s=clamp(dot(d,L),0.,1.);return mix(c,(vec3(.62,.70,.80)+vec3(.55,.36,.12)*s*s*s)*.85,h);}
vec3 ton(vec3 c){c*=expo;c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);c=pow(clamp(c,0.,1.),vec3(1./2.2));float g=dot(c,vec3(.333));c=mix(vec3(g),c,.9);return mix(c,c*c*(3.-2.*c),.22);}
// To an eye used to the dark of a room, the sun that comes in would only be white: it is held back.
float retenu(){return min(1.,1.1/expo);}
// What the eye keeps of a light once used to the dark: the same as eye() in pipeline/whole/light.py.
vec3 oeil(vec3 b){return b*pow(clamp(dot(b,vec3(.33,.45,.22))/.6,.0005,1.),-.35);}
const vec3 SOL=vec3(2.9,2.65,2.28);const float CIEL=1.55;const vec3 FOND=vec3(.115,.108,.095);
`;

// The same for a headset (see headset-scene.js), whose models have already been sorted: all of the rebuilt abbey stands, or none
// of it, nothing is hidden any more, and a single look at the shadows, that the graphics card softens by itself.
const lineOf = (start) => {
  const from = COMMON.indexOf(start);
  if (from < 0) throw new Error(start);
  return COMMON.slice(from, COMMON.indexOf('\n', from) + 1);
};
export const headsetCommon = (standing) => /* glsl */ `precision highp float;precision highp int;precision highp sampler2D;precision highp sampler2DShadow;precision highp sampler2DArray;
uniform vec3 L,cam;uniform sampler2DShadow ombre;uniform mat4 matO;uniform float expo;const float restit=${standing ? '5.' : '0.'};
${COMMON.slice(COMMON.indexOf('float h1('), COMMON.indexOf('float ombreA('))}
float ombreA(vec3 p){return texture(ombre,(matO*vec4(p,1.)).xyz*.5+.5);}
${lineOf('vec2 enUV(')}${lineOf('bool preau(')}bool cache(vec3 p){return false;}bool ote(vec3 p,int m){return false;}float baisse(vec3 p){return 1.;}bool vide(vec3 p){return false;}vec3 recule(vec3 p){return p;}bool perdu(vec3 p){return false;}vec3 braise(vec3 c,vec3 p,bool reste){return c;}
${lineOf('vec3 brume(')}${lineOf('vec3 ton(')}${lineOf('float retenu(')}${lineOf('vec3 oeil(')}${lineOf('const vec3 SOL')}`;

// Materials: 0 stone, 1 wood, 2 dressed stone, 3 tiles, 5 ground, 6 plants, 8 and 9
// wood and dressed stone of the doors, which stay even inside the rooms that have a model of their own; from 10 on, the walls drawn straight, each
// with its own piece of the picture of the real stones, which the laser saw (see pipeline/walls). faces: where each
// starts, which way it runs, then its place in the picture, its top and the pixels in a metre.
export const SURFACE_VERTEX = /* glsl */ `#define VERT
in vec3 pos;in vec3 nor;in float mat;in vec3 alb;in vec3 amb;uniform vec3 lo,sp;uniform mat4 viewMatrix,projectionMatrix;uniform vec4 faces[64];uniform vec2 mursT;out vec3 P,N,A,B;out vec2 T;flat out int M,K;
void main(){P=lo+pos*sp;N=nor;A=alb*alb;B=amb*amb*2.;M=int(mat+.5);T=vec2(0.);K=0;if(M==8||M==9){M-=7;K=1;}
if(M>9){vec4 f=faces[(M-10)*2],g=faces[(M-10)*2+1];T=(g.xy+vec2(dot(enUV(P.xy)-f.xy,f.zw),g.z-P.z)*g.w)/mursT;M=-1;}gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
// The bush by the way to the fields, all of a piece in the survey: a grown one stands there.
if(M==6&&P.z<3.)gl_Position=vec4(2.,2.,2.,1.);}
`;

export const RELIEF = /* glsl */ `// The relief of a surface, from its height h in metres: the slope of h across the picture bends the way it faces.
vec3 relief(vec3 n,float h){vec3 a=dFdx(P),b=dFdy(P),r=cross(b,n),t=cross(n,a);float d=dot(a,r);return normalize(abs(d)*n-sign(d)*(dFdx(h)*r+dFdy(h)*t)+n*1e-12);}
// How much of the light of the place a slope takes: more when it faces up, or the side of the sun and of the great windows.
float versJour(vec3 n,vec3 n0){return clamp(1.+.9*dot(n-n0,normalize(vec3(L.xy,.9))),.45,1.6);}
`;

export const STONES = /* glsl */ `// The real masonry of the abbey, as on the surveyed walls, so that what is rebuilt is of the same stone.
float vraie(vec3 q,vec3 w){vec4 a=vec4(q.y+.7,q.x+2.3,-q.z,q.z)/4.4;float t=texture(pierre,a.xz).r*w.x+texture(pierre,a.yz).r*w.y+texture(pierre,q.xy/4.4).r*w.z,
 u=texture(pierre,a.xz*.61+.37).r*w.x+texture(pierre,a.yz*.61+.37).r*w.y+texture(pierre,q.xy/7.2).r*w.z;t=mix(t,u,smoothstep(.35,.65,vn(q*.45)));return 1.+1.05*clamp((t*255.-128.)/210.,-.5,.45);}
vec3 tri(sampler2D t,vec3 q,vec3 w,float s){return (texture(t,q.yz*s).rgb*w.x+texture(t,q.xz*s).rgb*w.y+texture(t,q.xy*s).rgb*w.z)*2.;}
float trait(float x,float w,float fp){float d=abs(fract(x+.5)-.5);return (1.-smoothstep(w,w+fp*1.4,d))*min(1.,w*2./(fp+1e-5)+.12);}
// Rubble in lime mortar, then dressed stone. a: their colour; H: their relief; pente: the slope of the joints.
void moellon(vec3 q,vec3 w,float fp,float net,float fin,out vec3 a,out float H,out vec3 pente){pente=vec3(0.);float vr=vraie(q,w);vec3 gr=tri(granit,q,w,.8);a=vec3(.305,.252,.170)*vr*mix(vec3(1.),gr,.35);H=net*.016*vr+fin*(.004*gr.g+.0022*vn(q*46.));float fd=clamp(1.5-fp*9.,0.,1.);vec3 p=q*vec3(3.1,3.1,6.6);
  // Small stones laid flat, nearly of one colour, in a pale lime mortar.
  if(fd>0.){p+=.28*vec3(vn(p*1.1),vn(p*1.1+5.),vn(p*1.1+9.));ivec3 c=ivec3(floor(p));float d1=9.,d2=9.,id=0.;vec3 r1,r2;for(int z=-1;z<=1;z++)for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ivec3 g=c+ivec3(x,y,z);uint h=uint(g.x)*374761393u+uint(g.y)*668265263u+uint(g.z)*1274126177u;h=(h^(h>>13))*1274126177u;h^=h>>16;vec3 r=vec3(g)+vec3(.12,.12,.32)+vec3(.76,.76,.36)*vec3(h&1023u,(h>>10)&1023u,(h>>20)&1023u)/1023.-p;float d=dot(r,r);if(d<d1){d2=d1;r2=r1;d1=d;r1=r;id=float((h>>5)&255u)/255.;}else if(d<d2){d2=d;r2=r;}}
   float j=clamp((sqrt(d2)-sqrt(d1))/.17,0.,1.);a*=mix(vec3(1.),mix(vec3(1.09,1.08,1.06),vec3(.98)*(.84+.29*id)*mix(vec3(1.05,1.,.92),vec3(.98,1.,1.04),fract(id*7.)),j),fd);H+=net*(.007*vn(q*17.)*j+.003*vn(q*41.));
   // The slope of the joints, worked out rather than measured on the picture: the stones keep clean edges.
   float x=clamp(j/.8,0.,1.);pente=(r1/max(sqrt(d1),1e-3)-r2/max(sqrt(d2),1e-3))/.17*vec3(3.1,3.1,6.6)*net*(.35+1.1*vn(q*5.3)*vn(q*17.))*(.015*6.*x*(1.-x)/.8+.008*id)*step(j,.999);}
  a*=.90+.24*(vn(q*.4)+vn(q*vec3(1.1,1.1,.25))-1.)+.08;a*=1.-.26*smoothstep(1.6,-.7,q.z)*vn(q*1.9);}
void dalles(vec3 q,vec3 w,float fp,float net,float fin,out vec3 a,out float H,inout vec3 n,out float poli){vec2 t=q.xy/vec2(.82,.55);float r=floor(t.y);t.x+=.37*mod(r*1.7,2.)+.3*h1(ivec3(int(r),4,4));ivec2 c=ivec2(floor(t.x),r);float id=h1(ivec3(c,2)),j=max(trait(t.x,.010,fp/.82),trait(t.y,.014,fp/.55));vec3 gr=tri(granit,q,w,.8);a=vec3(.32,.278,.212)*mix(vec3(1.),gr,.9)*(.80+.4*id)*(.85+.3*vn(q*1.2));a=mix(a,vec3(.12,.115,.08),j*.75);H=net*(-.009*j+.010*vn(q*2.6)+.004*vn(q*9.))+fin*.003*gr.g;n=normalize(n+vec3(h1(ivec3(c,5))-.5,h1(ivec3(c,6))-.5,0.)*.05);poli=.3*(1.-j);}
void taille(vec3 q,vec3 w,vec3 m,float fp,float net,float fin,out vec3 a,out float H){float vr=vraie(q,w);vec3 gr=tri(granit,q,w,.9);a=vec3(.395,.328,.226)*mix(1.,vr,.55)*mix(vec3(1.),gr,.6);float z=(q.z+.22)/.36,r=floor(z);float j=abs(m.z)<.6?trait(z,.012,fp/.36):0.;a*=(.88+.24*h1(ivec3(int(r),int(floor(q.x*.9)),int(floor(q.y*.9)))))*(1.-.42*j);H=net*(.007*vr-.006*j+.006*vn(q*7.))+fin*(.0032*gr.g+.0016*vn(q*52.));}
`;

export const SURFACE_FRAGMENT = /* glsl */ `in vec3 P,N,A,B;in vec2 T;flat in int M,K;uniform sampler2D murs,pierre,granit;out vec4 o;
${RELIEF}${STONES}float fb(vec3 p,float s,float fp){float r=0.,a=.55;for(int i=0;i<3;i++){float k=clamp(1.4-2.2*fp*s,0.,1.);if(k<=0.)break;r+=a*k*(vn(p*s)-.5);s*=2.13;a*=.6;}return r*2.;}
void main(){bool la=dans(P);if(la&&M!=5&&M!=6)discard;vec2 mq=masq2(P);if(ote(P,M)||(M!=3&&K==0&&vide(P))||debris(P)||mq.r>(M==5?.75:.24)||(mq.g>.5&&M>3))discard;vec3 n=normalize(N),n0=n;float fp=length(P-cam)*pas0,k=1.,b=0.,H=0.,net=clamp(1.3-fp*95.,0.,1.),fin=clamp(1.4-fp*260.,0.,1.);vec3 a=A;if(M==5&&preau(enUV(P.xy)))a=mix(a,vec3(.128,.185,.04),max(smoothstep(.045,.07,a.b),1.-smoothstep(.015,.04,a.g-a.r)));
 vec3 pente=vec3(0.);vec3 uv=vec3(enUV(P.xy),P.z);bool neuf=restit>4.5&&(M<=0||M==2)&&!perdu(P);
 // In the rebuilt abbey, what is left of the old walls is as clean as the walls rebuilt around it.
 if(neuf){vec2 nq=enUV(n.xy);vec3 q=uv,m=vec3(nq,n.z),w=pow(abs(m),vec3(4.));w/=w.x+w.y+w.z;
  if(M==2)taille(q,w,m,fp,net,fin,a,H);else moellon(q,w,fp,net,fin,a,H,pente);
}
 else if(M<=0){
  // The real masonry: its own on the walls drawn straight, a sample of it on the others, laid along the abbey's axes.
  vec2 w=enUV(P.xy),m=abs(enUV(n.xy));float t;
  if(M<0)t=texture(murs,T).r;
  else{t=mix(texture(pierre,vec2(w.y,-P.z)/4.4).r,texture(pierre,vec2(w.x+1.7,-P.z)/4.4).r,smoothstep(.35,.65,m.y/(m.x+m.y+1e-4)));t=mix(t,texture(pierre,w/4.4).r,smoothstep(.7,.9,abs(n.z)));}
  H=net*.030*t+fin*(.004*vn(P*24.)+.0022*vn(P*55.));k*=(1.+1.15*clamp((t*255.-128.)/210.,-.5,.45))*(1.+.16*(vn(P*.8)-.5))*(1.+.14*fb(P,30.,fp));}
 else if(M==1)k*=1.+.7*fb(P*vec3(1,1,5),7.,fp*2.);
 else if(M==2)k*=1.+.22*fb(P,45.,fp);else if(M==3)k*=1.+.45*fb(P,22.,fp);else if(M==5){k*=1.+.7*fb(P,9.,fp);
  // The paved ways are the only grey ground: their slabs, in uneven courses.
  float mx=max(a.r,max(a.g,a.b)),w=smoothstep(.24,.15,(mx-min(a.r,min(a.g,a.b)))/max(mx,1e-3));
  if(w>0.){vec2 p=enUV(P.xy)+.03*vec2(vn(P*5.),vn(P*5.+7.));float r=floor(p.y/.46),x=p.x+h1(ivec3(int(r),3,1))*.9,s=.62+.22*h1(ivec3(int(r),5,2)),c=floor(x/s);
   vec2 e=vec2(x-c*s,p.y-r*.46);e=min(e,vec2(s,.46)-e);float f=clamp(1.5-fp*26.,0.,1.),id=h1(ivec3(int(c),int(r),9)),j=smoothstep(.004,.022,min(e.x,e.y)+.012*vn(P*23.)-.004);
   a=mix(a,a*vec3(1.10,1.,.80)*mix(1.,(.78+.36*id)*mix(.68,1.,j),f)*mix(vec3(.88,.97,.76),vec3(1.),mix(1.,j,f)),w);H=w*f*(.010*j+.008*id*j+.004*vn(P*11.));}}else k*=1.+.7*fb(P,12.,fp);
 // Beside the rebuilt parts, the same relief.
 if(restit>.5)n=relief(n,H);
 if(neuf){pente=vec3(pente.x*.94552+pente.y*.32556,-pente.x*.32556+pente.y*.94552,pente.z);n=normalize(n-pente+dot(pente,n0)*n0);}
 float nl=dot(n,L);
 #ifdef FIN
 if(M!=1&&(M>0||restit<.5)&&fp<.012){float s=M==2?60.:M==5?35.:38.;b=(vn((P+L*.35/s)*s)-vn(P*s))*clamp(1.5-fp*140.,0.,1.)*(M==5?.9:M==3?.6:.22);}
 #endif
 float d=max(nl-b*sqrt(max(0.,1.-nl*nl)+.05),0.),s=d>0.?d*ombreA(P+L*.06+n0*(nl>0.?.035:0.)):0.;if(restit>.5)s*=smoothstep(-.02,.06,dot(n0,L));
 o=vec4(ton(brume(a*max(k,0.)*((B*CIEL+FOND)*sousToit(P)*baisse(P+n0*.35)*(restit>.5?versJour(n,n0):1.)*(1.-b*.35)+SOL*s),P)),1.);
 // What stood through the blows glows with them, but not the ground.
 if(coup.y>0.&&M<4&&K==0&&uv.x<42.&&uv.y>-22.&&uv.y<47.)o.rgb=braise(o.rgb,P,true);}
`;

// Discreet panes: hardly more than the sky they mirror when seen at an angle.
export const GLASS_FRAGMENT = /* glsl */ `in vec3 P,N,A,B;in vec2 T;flat in int M,K;out vec4 o;
void main(){vec2 mq=masq2(P);if(dans(P)||debris(P)||mq.r>.24)discard;
 vec3 v=normalize(cam-P),n=normalize(N);float c=abs(dot(v,n)),f=pow(1.-c,4.);vec3 r=reflect(-v,n);float s=.5+.5*vn(vec3(r.xy*3.,r.z*4.));
 vec3 e=mix(vec3(.10,.13,.10),vec3(.62,.74,.88)*s,smoothstep(-.05,.25,r.z))*mix(.55,1.,clamp(B.g*2.,0.,1.));float g=smoothstep(.45,.62,vn(vec3((P.x+P.y)*.55+P.z*.9,P.z*.25-(P.x-P.y)*.3,2.)));
 // a little tint, a pale slanting gleam, and the sky where it is seen aslant : enough to tell that there is a pane
 o=vec4(mix(ton(e),vec3(.80,.87,.90),.45*g),.17+.10*g+.5*f);}
`;

export const LEAF_VERTEX = /* glsl */ `in vec3 position;in vec3 ce;in vec3 ax;in vec3 bx;in float ta;in vec3 alb;in vec3 amb;uniform vec3 lo,sp;uniform mat4 viewMatrix,projectionMatrix;out vec3 P;out vec2 q;flat out vec3 C;
void main(){vec3 c=recule(lo+ce*sp);if(cache(c)||vide(c)){gl_Position=vec4(2.,2.,2.,1.);return;}float s=ta*1.2*mix(.42,1.,smoothstep(1.5,16.,distance(c,cam)));q=position.xy;vec3 t=normalize(ax),b=normalize(bx);P=c+(t*position.x+b*position.y)*s;
#ifdef OMBRE
gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
#else
vec3 n=normalize(cross(t,b));float nl=dot(n,L),d=.62*max(nl,0.)+.38*max(-nl,0.)+.12;C=alb*alb*(max(amb*amb*2.*CIEL,vec3(.16,.18,.17))+SOL*d*ombreA(c+L*.12));gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
#endif
}
`;

export const LEAF_FRAGMENT = /* glsl */ `in vec3 P;in vec2 q;flat in vec3 C;out vec4 o;void main(){if(distance(P,cam)<14.&&abs(q.y)>.44*(1.-pow((q.x+.225)/.925,2.)))discard;o=vec4(ton(brume(C*(.86+.28*step(0.,q.y)),P)),1.);}
`;

// For powerful computers: each leaf becomes a spray of FINES smaller ones, no two alike. So many of them that each has to be
// quick: nothing for those out of the picture, a single look at the shadows for the others.
export const FINE_LEAF_VERTEX = /* glsl */ `in vec3 position;in vec3 ce;in vec3 ax;in vec3 bx;in float ta;in vec3 alb;in vec3 amb;uniform vec3 lo,sp;uniform mat4 viewMatrix,projectionMatrix;out vec3 P;out vec2 q;flat out vec3 C;
float ombre1(vec3 p){vec4 q=matO*vec4(p,1.);vec3 s=q.xyz*.5+.5;return step(s.z,textureLod(ombre,s.xy,0.).r);}
void main(){vec3 c=recule(lo+ce*sp);vec4 f=projectionMatrix*viewMatrix*vec4(c,1.);if(f.w<-1.||max(abs(f.x),abs(f.y))>abs(f.w)*1.1+1.5||cache(c)||vide(c)){gl_Position=vec4(2.,2.,2.,1.);return;}
ivec3 g=ivec3(ce*65535.+.5)+(gl_InstanceID%FINES)*ivec3(101,57,23);vec3 e=vec3(h1(g),h1(g.yzx+7),h1(g.zxy+31))-.5;
float s=ta*.72*(1.+.5*e.x)*mix(.6,1.,smoothstep(1.5,30.,distance(c,cam)));c+=e*ta*2.1;q=position.xy;
vec3 t=normalize(normalize(ax)+e.yzx*1.7),b=normalize(bx+e.zxy*1.2);b=normalize(b-t*dot(b,t));P=c+(t*position.x+b*position.y)*s;
vec3 n=normalize(cross(t,b));float nl=dot(n,L),d=.62*max(nl,0.)+.38*max(-nl,0.)+.12;C=alb*alb*vec3(1.+.2*e.z,1.,1.-.2*e.z)*(1.+.4*e.y)*(max(amb*amb*2.*CIEL,vec3(.16,.18,.17))+SOL*d*ombre1(c+L*.12));gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
`;

export const TREE_FRAGMENT = /* glsl */ `in vec3 P;in vec2 q;flat in vec3 C;uniform sampler2D feuilles;out vec4 o;void main(){if(q.x<0.||q.x>1.||q.y<0.||q.y>1.)discard;vec2 t=vec2(q.x/3.,1.-q.y),s=vec2(textureSize(feuilles,0)),a=dFdx(t)*s,b=dFdy(t)*s;if(texture(feuilles,t).a*(1.+.4*max(0.,.5*log2(max(dot(a,a),dot(b,b)))))<.45)discard;o=vec4(ton(brume(C,P)),1.);}
`;

export const GRASS_VERTEX = /* glsl */ `in vec3 position;in vec4 r;uniform mat4 viewMatrix,projectionMatrix;uniform sampler2D sol,teinte;uniform float R;out vec3 P,C;
void main(){vec2 g=cam.xy+mod(r.xy*R-cam.xy,R)-R*.5;vec2 t=(g-vec2(-50.,-40.))/vec2(100.,95.);vec4 e=texture(teinte,t);if(preau(enUV(g)))e.a=min(e.a,.04);float d=distance(g,cam.xy),k=clamp((R*.5-d)/(R*.22),0.,1.)*step(e.a,.05+r.z*.5)*step(abs(cam.z-1.6-texture(sol,t).r),6.);
 float an=r.w*6.283,h=(.045+.05*r.z)*k;vec2 w=vec2(cos(an),sin(an))*position.x*.0065*k,l=vec2(sin(an*3.7),cos(an*5.1))*h*.45;P=vec3(g+w+l*position.z,texture(sol,t).r-.01+h*position.z-(cache(vec3(g,0.))||vide(vec3(g,-1.9))?50.:0.));
 vec3 a=vec3(.12,.175,.036)*(.72+.58*fract(r.w*17.))*(.62+.62*position.z);C=a*(e.rgb*e.rgb*2.*CIEL+SOL*.8*ombreA(P+L*.06));gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
`;

export const GRASS_FRAGMENT = /* glsl */ `in vec3 P,C;out vec4 o;void main(){o=vec4(ton(brume(C,P)),1.);}
`;

export const TREE_VERTEX = /* glsl */ `in vec3 position;in vec4 pl;in float an;uniform mat4 viewMatrix,projectionMatrix;out vec3 P;out vec2 q;flat out vec3 C;
void main(){float c=cos(an)*pl.w,s=sin(an)*pl.w;P=pl.xyz+vec3((position.x*c-position.y*s)*1.15,(position.x*s+position.y*c)*1.15,position.z*pl.w);int t=gl_VertexID/3,k=gl_VertexID%3;q=k==0?vec2(.5,-.25):vec2(k==1?1.45:-.45,1.12);float h=clamp(position.z/13.,0.,1.);vec3 n=normalize(vec3((P.xy-pl.xy)/(5.*pl.w),h*1.6-.5));
 C=vec3(.105,.165,.035)*(.7+.6*h1(ivec3(t,3,7)))*(vec3(.55,.68,.85)*(.18+.55*h)+SOL*clamp(dot(n,L)*.75+.25,0.,1.)*.85);gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
`;

// The trees around the abbey, grown by EZ-Tree (pipeline/trees): the same few, each turned and stretched to the size the laser
// measured. pied: where it stands today and which way it faces; pied2: where it stands when the west range does (see recule), and
// its half width; taille: its height. vu: how much sky reaches it. feuille: which picture of leaves.
export const GROWN_VERTEX = /* glsl */ `in vec3 pos;in vec2 uv;in vec3 nor;in vec2 vu;in vec4 pied,pied2;in float taille;uniform vec3 lo,sp;uniform mat4 viewMatrix,projectionMatrix;out vec3 P,N;out vec3 T;flat out float F;flat out vec3 G;
void main(){vec3 b=restit>3.5?pied2.xyz:pied.xyz,p=(lo+pos*sp)*vec3(pied2.w,pied2.w,taille);float c=cos(pied.w),s=sin(pied.w);if(b.z<-50.||cache(b+vec3(0.,0.,.5))){gl_Position=vec4(2.,2.,2.,1.);return;}
P=b+vec3(p.x*c-p.y*s,p.x*s+p.y*c,p.z-.12);N=vec3(nor.x*c-nor.y*s,nor.x*s+nor.y*c,nor.z);F=vu.y;T=vec3(F>.5?uv:vec2(uv.x*2.,p.z*.45),vu.x/255.);int k=F>.5?gl_VertexID/4:0;G=vec3(.82+.36*h1(ivec3(k,5,2)),.86+.28*fract(pied.w*3.7),h1(ivec3(k,1,8)));gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
`;
const TWIG = /* glsl */ `uniform sampler2D feuilles,ecorce;uniform float feuille;
// Seen from afar, the picture fades into its gaps: what is left of it counts for more, or the crown would thin out.
vec4 rameau(){vec2 q=vec2((feuille+clamp(T.x,.004,.996))/3.,1.-T.y),s=vec2(textureSize(feuilles,0)),a=dFdx(q)*s,b=dFdy(q)*s;float m=max(0.,.5*log2(max(dot(a,a),dot(b,b))));vec4 t=texture(feuilles,q);t.a*=1.+.32*m;return t;}
`;
export const GROWN_FRAGMENT = /* glsl */ `in vec3 P,N,T;flat in float F;flat in vec3 G;out vec4 o;
${TWIG}void main(){vec3 n=normalize(N),a,c;float e=ombreA(P+L*(F>.5?.22:.05));
 if(F>.5){vec4 t=rameau();if(t.a<.5)discard;vec3 f=normalize(cross(dFdx(P),dFdy(P)));f*=sign(dot(f,n)+1e-4);n=normalize(n+.55*f);a=pow(t.rgb,vec3(2.2))*G.x*G.y*mix(vec3(1.,.93,.9),vec3(.9,1.,1.05),G.z);
  float d=dot(n,L);c=a*(vec3(.62,.72,.80)*CIEL*1.05*T.z*(.75+.25*n.z)+FOND*.7+SOL*e*(.72*max(d,0.)+.30*pow(clamp(dot(normalize(P-cam),L),0.,1.),3.)+.14));}
 else{a=pow(texture(ecorce,T.xy).rgb,vec3(2.2))*vec3(.95,.92,.85);c=a*(vec3(.62,.70,.78)*CIEL*.6*T.z+FOND*.5+SOL*e*max(dot(n,L),0.));}
 o=vec4(ton(brume(c,P)),1.);}
`;
export const GROWN_DEPTH = /* glsl */ `in vec3 P,N,T;flat in float F;flat in vec3 G;out vec4 o;
${TWIG}void main(){if(F>.5&&rameau().a<.45)discard;o=vec4(1.);}
`;

// A room dressed with photographs, inside the rest: they are taken back to the light they show, for the exposure of
// the moment to apply to them as to everything else. expoP: the exposure at which they look as they are.
export const ROOM_VERTEX = /* glsl */ `in vec3 position;in vec2 uv;uniform mat4 modelMatrix,viewMatrix,projectionMatrix;out vec2 q;out vec3 P;void main(){q=uv;vec4 p=modelMatrix*vec4(position,1.);P=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}
`;

// The back of a room's walls sometimes shows between the stones of the next one: it takes their colour.
export const ROOM_FRAGMENT = /* glsl */ `uniform sampler2D photos;uniform float expoP,sombre;in vec2 q;in vec3 P;out vec4 o;
#ifdef NU
// What today's life has put on the walls of an old room: when the abbey is rebuilt, the stone around goes over it. Each: a box along the
// abbey's axes, from and to, then the colour of that stone.
uniform float nu[NU*9];uniform sampler2D pierre;
vec3 nue(vec3 c){vec3 p=vec3(enUV(P.xy),P.z);for(int i=0;i<NU;i++){int k=i*9;vec3 a=p-vec3(nu[k],nu[k+1],nu[k+2]),b=vec3(nu[k+3],nu[k+4],nu[k+5])-p;vec3 m=min(a,b);float d=min(m.x,min(m.y,m.z));if(d>0.){float t=texture(pierre,vec2(p.x+p.y,-p.z)/4.4).r-.5,j=vn(p*vec3(9.,9.,14.))-.5;c=mix(c,vec3(nu[k+6],nu[k+7],nu[k+8])*(1.+.55*t+.16*j),smoothstep(0.,.03,d));}}return c;}
#endif
vec3 lumiere(vec3 x){vec3 c=x;for(int i=0;i<3;i++)c=x-.22*(c*c*(3.-2.*c)-c);c=clamp((c-.1*dot(c,vec3(.333)))/.9,0.,.985);c=pow(c,vec3(2.2));vec3 a=2.51-2.43*c,b=.59*c-.03;return (b+sqrt(b*b+.56*a*c))/(2.*a);}
void main(){vec3 t=texture(photos,q).rgb;
#ifdef NU
 // Its floor of today goes under the tiles.
 if(restit>4.5){if(P.z<-1.9)discard;t=nue(t);}
#endif
 vec3 c=lumiere(t)/expoP;if(!gl_FrontFacing)c=min(c.r,min(c.g,c.b))*expoP>sombre?vec3(.012):dot(c,vec3(.333))*vec3(.60,.55,.45);o=vec4(ton(brume(c,P)),1.);}
`;

export const SKY_VERTEX = /* glsl */ `in vec3 position;uniform mat4 viewMatrix,projectionMatrix;out vec3 P;void main(){P=position;gl_Position=(projectionMatrix*vec4(mat3(viewMatrix)*position,1.)).xyww;}
`;

export const SKY_FRAGMENT = /* glsl */ `in vec3 P;out vec4 o;void main(){vec3 d=normalize(P);float z=max(d.z,.0001),zz=pow(z,.55),s=clamp(dot(d,L),0.,1.);vec3 c=mix(vec3(.62,.74,.90),vec3(.13,.28,.60),zz)+vec3(.5,.36,.2)*pow(s,5.);
 vec2 q=d.xy/(z+.13);float n=0.,a=.5;vec2 w=q*1.7+37.;for(int i=0;i<6;i++){n+=a*vn(vec3(w,float(i)*3.));w*=2.03;a*=.5;}float k=smoothstep(.57,.82,n)*clamp(z*7.,0.,1.)*.75;c=mix(c,vec3(.98,.95,.92)+.35*s,k)+vec3(1.,.8,.55)*.9*pow(s,300.)*2.;o=vec4(ton(c),1.);}
`;

export const DEPTH_ONLY = /* glsl */ `out vec4 o;
void main(){o=vec4(1.);}
`;

// The same for the ruins, less what the church stands on when it is shown.
export const RUINS_DEPTH = /* glsl */ `in vec3 P;flat in int M;out vec4 o;
void main(){if((M!=5&&M!=6&&dans(P))||(restit<-.5?ote(P,M):cache(P))||debris(P))discard;o=vec4(1.);}
`;

// The same for the rebuilt parts, less what has been lost of them.
export const CHURCH_DEPTH = /* glsl */ `in vec3 P;out vec4 o;
void main(){if(perdu(P))discard;o=vec4(1.);}
`;

export const CHURCH_VERTEX = /* glsl */ `in vec3 pos;in vec3 nor;in float mat;in vec3 amb;uniform vec3 lo,sp;uniform mat4 viewMatrix,projectionMatrix;uniform float cloche;out vec3 P,N,B;flat out int M;
// cloche: how far the bell leans, in radians. All that is of metal around its axle goes with it (see pipeline/walls/links.py), the
// clapper a little further. It is of bronze. Cloths have two sides in the same place: they are drawn a little apart, or they show through
// one another in squares.
void main(){P=lo+pos*sp;N=nor;B=amb*amb*2.;M=int(mat+.5);if(M==16&&P.z>22.2&&P.z<23.9){vec2 e=vec2(.94552,-.32556),f=vec2(.32556,.94552),d=vec2(dot(P.xy,e)-16.8,dot(P.xy,f)-35.62);if(dot(d,d)<.42){M=26;float t=cloche*(dot(d,d)<.012?1.35:1.),c=cos(t),s=sin(t),h=P.z-23.85,l=dot(N.xy,f);P.xy+=f*(d.y*c-h*s-d.y);P.z=23.85+d.y*s+h*c;N=vec3(e*dot(N.xy,e)+f*(l*c-N.z*s),l*s+N.z*c);}}if(M==18||M==19||M==27||M==28||M==30)P+=N*.003;gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
`;

export const CHURCH_FRAGMENT = /* glsl */ `in vec3 P,N,B;flat in int M;uniform sampler2D enduit,granit,pierre;uniform float tuiles;out vec4 o;
${RELIEF}${STONES}void main(){if(perdu(P))discard;vec3 n=normalize(N);vec2 nq=enUV(n.xy),pq=enUV(P.xy);
 // The low wall that holds today's ground at the foot of the church, once that ground is gone.
 if(M==11&&restit>4.5&&P.z<0.&&pq.x>-15.05&&pq.x<11.3&&pq.y>26.&&pq.y<29.68)discard;
 vec3 q=vec3(pq,P.z),m=vec3(nq,n.z),w=pow(abs(m),vec3(4.));w/=w.x+w.y+w.z;float fp=length(P-cam)*pas0,H=0.,poli=0.,net=clamp(1.3-fp*95.,0.,1.),fin=clamp(1.4-fp*260.,0.,1.);vec3 a,n0=n,pente=vec3(0.);
 // H: the relief, in metres; poli: how much the surface shines.
 if(M==14){vec2 g=abs(m.x)>abs(m.y)?q.yz:q.xz;vec2 c=mat2(1.,1.,-1.,1.)*vec2(g.x*1.5,g.y)*5.6;float pl=max(trait(c.x,.05,fp*8.),trait(c.y,.05,fp*8.)),h=h1(ivec3(floor(c),3)),bd=trait(g.y*1.6,.02,fp*1.6);vec3 v=mix(vec3(.9,.94,.86),h<.12?vec3(.55,.75,1.):h>.9?vec3(1.,.82,.45):vec3(.84,.95,.9),.75)*(.75+.4*h1(ivec3(floor(c),9)));o=vec4(ton(brume(v*(1.-.86*max(pl,bd))*(.10+.10*max(0.,dot(normalize(P-cam),L))),P)),1.);return;}
 float s=abs(m.x)>abs(m.y)?q.y:q.x;
 if(M==10){vec3 en=tri(enduit,q,w,.42);a=vec3(.66,.60,.50)*mix(vec3(1.),en,.38);
  // Laid by hand: the trowel left waves in it.
  H=.022*vn(q*2.1)+.007*vn(q*6.3)*net+fin*(.0016*vn(q*38.)+.0022*en.g);a*=1.+.16*(vn(q*.55)+.5*vn(q*1.7)-.75);
  float mur=1.-smoothstep(.3,.5,abs(m.z));if(mur>0.){float z=(q.z+.22)/.34,r=floor(z);float t=q.x>28.?atan(q.y-35.62,q.x-28.)*4.36:s;float j=max(trait(z,.013,fp/.34),trait(t/.78+.5*mod(r,2.),.006,fp/.78)*step(.02,fract(z)));a=mix(a,vec3(.40,.17,.095),j*.42*mur*smoothstep(.2,.7,vn(q*1.3)+.35));H-=.0012*j*mur*fin;}}
 else if(M==11){moellon(q,w,fp,net,fin,a,H,pente);}
 else if(M==12){taille(q,w,m,fp,net,fin,a,H);}
 else if(M==3){vec2 h=normalize(vec2(-n.y,n.x)+1e-5);float t=dot(P.xy,h)/.21,l=length(vec2(dot(P.xy,normalize(n.xy+1e-5)),P.z))/.36,f=clamp(1.4-fp*14.,0.,1.);float id=h1(ivec3(int(floor(t)),int(floor(l)),1)),x=fract(t)-.5;a=vec3(.36,.17,.09)*(.72+.6*id)*mix(vec3(1.),vec3(1.05,.92,.8),h1(ivec3(int(floor(t)),int(floor(l)),5)));a*=mix(1.,(.62+.5*cos(x*6.28))*(.75+.25*smoothstep(0.,.18,fract(l))),f);n=normalize(n+vec3(h,0.)*sin(x*6.28)*.55*f);H=net*(.012*id+.010*smoothstep(0.,.14,fract(l))+.004*vn(q*21.));a*=.8+.4*vn(q*.8);if(restit>4.5)a*=mix(.42,1.,smoothstep(tuiles*.7,tuiles,length(P-cam)));}
 else if(M==13){vec2 t=q.xy/.17;ivec2 c=ivec2(floor(t));float id=h1(ivec3(c,2)),j=max(trait(t.x,.028,fp/.17),trait(t.y,.028,fp/.17));vec3 e=((c.x+c.y)&1)==0?vec3(.40,.175,.095):vec3(.29,.135,.08);if(id>.93)e=vec3(.16,.10,.075);a=e*(.78+.44*id)*mix(vec3(1.),tri(enduit,q,w,1.1),.6);a=mix(a,vec3(.30,.25,.19),j*.7);a*=.85+.3*vn(q*1.1);
  // Worn in the middle, each a little askew, and polished by the steps.
  vec2 x=fract(t)-.5;H=net*.006*vn(q*3.)+fin*(-.0022*j-.0035*dot(x,x)+.0011*vn(q*31.));n=normalize(n+vec3(h1(ivec3(c,5))-.5,h1(ivec3(c,6))-.5,0.)*.045*clamp(1.4-fp*24.,0.,1.));poli=(1.-j)*(.55+.45*vn(q*1.7));}
 else if(M==17){dalles(q,w,fp,net,fin,a,H,n,poli);}
 else if(M==15){float ve=vn(q*vec3(26.,26.,2.5)),fi=vn(q*vec3(4.,4.,60.));a=vec3(.115,.062,.032)*(1.+.8*(ve-.5))*(1.+.4*(fi-.5));H=net*.0035*ve+fin*.0016*fi;poli=.45;
  // Boards, underfoot and overhead.
  if(restit>4.5&&w.z>.7){float b=floor(q.y/.21),l=q.x/3.1+h1(ivec3(int(b),4,1)),id=h1(ivec3(int(b),int(floor(l)),2)),j=max(trait(q.y/.21,.012,fp/.21),trait(l,.0012,fp/3.1));ve=vn(q*vec3(3.,34.,8.)+id*9.);a=vec3(.17,.098,.054)*(.68+.6*id)*(1.+.7*(ve-.5))*(1.-.75*j);H=net*(.0025*ve+.004*id-.006*j);poli=.25*m.z;}}
 else if(M>17){float t=vn(q*7.)-.5,g=vn(q*vec3(90.,90.,90.))-.5;
  // What an abbey at work holds: linen, red and blue cloth, straw, bread, leaves, soil, wax, flames, brass, sacking, fruit, leather.
  if(M==18)a=vec3(.62,.58,.49)*(1.+.12*t);else if(M==19)a=vec3(.30,.045,.035)*(1.+.3*t+.3*g);else if(M==27)a=vec3(.075,.12,.22)*(1.+.3*t+.3*g);
  else if(M==20)a=vec3(.42,.30,.13)*(1.+.9*(vn(q*vec3(38.,38.,110.))-.5));else if(M==21)a=mix(vec3(.46,.27,.11),vec3(.27,.13,.05),vn(q*24.));
  else if(M==22)a=mix(vec3(.09,.16,.04),vec3(.16,.23,.07),vn(q*5.))*(1.+.6*g);else if(M==23)a=vec3(.10,.062,.038)*(.45+.75*vn(q*13.)+.6*vn(q*31.)+.5*g);
  else if(M==24)a=vec3(.62,.53,.36)*(1.+.2*t);else if(M==26)a=vec3(.42,.29,.10)*(1.+.3*t);else if(M==28)a=vec3(.35,.28,.19)*(1.+.5*(vn(q*vec3(160.,160.,160.))-.5)+.25*t);
  else if(M==29){float id=h1(ivec3(floor(q*9.)));a=id<.45?vec3(.36,.07,.03):id<.75?vec3(.42,.22,.07):vec3(.34,.33,.08);}
  else a=vec3(.15,.075,.038)*(1.+.7*t+.3*g);
  H=net*(M==18||M==19||M==27||M==28?.012*vn(q*9.)+.004*vn(q*27.):M==20||M==23?.012*vn(q*30.):M==21?.004*vn(q*24.):0.);}
 else a=vec3(.02);
 // A flame shines the same whatever the eye is used to.
 if(M==25){o=vec4(ton(mix(vec3(1.9,.62,.10),vec3(2.3,1.5,.55),smoothstep(.2,.9,abs(dot(n,normalize(cam-P)))))/expo),1.);return;}
 n=relief(n,H);pente=vec3(pente.x*.94552+pente.y*.32556,-pente.x*.32556+pente.y*.94552,pente.z);n=normalize(n-pente+dot(pente,n0)*n0);float nl=dot(n,L),nn=dot(n0,L),d=max(nl,0.)*smoothstep(-.02,.06,nn),e=d>0.?d*ombreA(P+L*.05+n0*.03):0.;vec3 I=B*versJour(n,n0);bool in_=M==10||M==13||((M==12||M==15)&&B.g<(q.y<20.?.03:.13))||(M>17&&B.g<.3);
 vec3 c;
 if(restit>4.5){
  // Everything stands: one light for all, worked out with all of it (pipeline/whole/light.py). Inside, warmer, the sun held back.
  float air=smoothstep(.10,.34,B.g);I=oeil(B)*versJour(n,n0);
  c=a*(I*CIEL*mix(vec3(1.07,1.,.90),vec3(1.),air)+FOND*air+SOL*mix(vec3(.62,.54,.42)*retenu(),vec3(1.),air)*e);}
 else{
 bool abri=(M==11||M==12)&&q.z<4.3&&((q.y>29.3&&q.y<30.3&&q.x<11.8)||(q.x>11.25&&q.x<11.9&&q.y>20.)||(q.y>27.&&q.y<28.6&&q.x>8.5&&q.x<11.4&&q.z<-.2));
 // The rooms of the west range, the corner of the galleries and the bell chamber, whose light is computed with what the walls send back.
 bool jour_=q.x>5.&&q.x<13.5&&q.y>-12.8&&q.y<-4.3&&q.z<1.6,chap=q.x>12.3&&q.x<23.5&&q.y>4.&&q.y<14.7&&q.z<2.;if(chap){I=dot(I,vec3(.33,.45,.22))*vec3(3.4,3.6,4.1)+.03;a*=vec3(.92,1.,1.16);}if(jour_&&q.z>1.1)e=0.;bool salle=jour_||q.z<1.47&&q.y>-13.8&&q.y<28.5&&q.x>-29.1-.0235*(q.y+11.)&&q.x<-21.2,angleG=q.x>-21.6&&q.x<-15.&&q.y>22.3&&q.y<29.44&&q.z<6.,cloches=q.z>20.4&&q.z<25.6&&length(q.xy-vec2(16.8,35.62))<5.;
 // Under the galleries, one light for the four sides, as grey as on the surveyed walls.
 if((M==11||M==12)&&!salle&&!angleG&&q.z<4.3&&q.x>-15.5&&q.x<11.9&&q.y>-4.9&&q.y<30.3)a*=mix(vec3(.96,1.,1.13),vec3(1.),smoothstep(0.,.3,e));
 c=a*(salle?(I*CIEL+FOND*.12)*vec3(1.08,1.,.88)+SOL*e:angleG?I*CIEL+FOND+SOL*e:cloches?(I*1.5+.12)*vec3(1.5,1.4,1.25)+SOL*e:abri?(mix(I,dot(I,vec3(.33,.45,.22))*vec3(.97,1.02,.93),.85)*CIEL+FOND)*sousToit(P)+SOL*e:in_?I*vec3(1.09,1.01,.89)+SOL*vec3(.62,.54,.42)*retenu()*e:I*CIEL+FOND+SOL*e);
 }
 if(M==26){vec3 v=normalize(cam-P);c+=vec3(.9,.62,.22)*(B*CIEL+.02)*pow(1.-abs(dot(v,n)),2.)+vec3(1.2,.9,.4)*B*pow(max(dot(reflect(-v,n),normalize(L+vec3(0.,0.,.6))),0.),12.)*2.;}
 {vec3 v=normalize(cam-P),h=normalize(L+v);float f=pow(1.-max(dot(v,n),0.),5.),b=max(dot(n,h),0.);c+=(.03+.5*f)*poli*I*.75+.05*f*I+SOL*retenu()*step(1e-5,e)*smoothstep(0.,.1,nn)*(poli*.10*pow(b,70.)+.022*pow(b,14.));}
 o=vec4(braise(ton(brume(c,P)),P,false),1.);}
`;

// A tile: where it is, the way it runs down and its slope, and the light there. position: x down the slope, y across, z away from it.
export const TILE_VERTEX = /* glsl */ `in vec3 position,normal,lieu,amb;in vec2 sens;uniform vec3 lo,sp;uniform mat4 viewMatrix,projectionMatrix;out vec3 P,N;flat out vec3 A,B;
void main(){ivec3 g=ivec3(lieu*65535.+.5);float a=h1(g),b=h1(g.yzx+3),y=sens.x*.0245437+(a-.5)*.07,s=sens.y*.00615999;
 vec3 d=vec3(cos(y)*cos(s),sin(y)*cos(s),-sin(s)),u=vec3(cos(y)*sin(s),sin(y)*sin(s),cos(s)),w=cross(u,d);
 vec3 l=position;l.x+=(b-.5)*.035;l.z+=(h1(g.zxy+5)-.5)*.008;P=lo+lieu*sp+d*l.x+w*l.y+u*l.z;N=d*normal.x+w*normal.y+u*normal.z;
 // Baked by hand, no two alike; the oldest gone grey under the lichen.
 A=mix(vec3(.37,.165,.085)*(.68+.62*a),vec3(.30,.235,.16)*(.75+.5*b),step(.80,b)*.75)*mix(vec3(1.),vec3(1.06,.90,.76),h1(g+11));
 A*=.82+.36*vn(P*.45);B=amb*amb*2.;gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
`;
export const TILE_FRAGMENT = /* glsl */ `in vec3 P,N;flat in vec3 A,B;out vec4 o;
void main(){if(perdu(P))discard;vec3 n=normalize(N);if(dot(n,cam-P)<0.)n=-n;float fp=length(P-cam)*pas0,k=clamp(1.4-fp*60.,0.,1.),t=vn(P*17.),m=vn(P*43.);
 vec3 a=A*(1.+k*(.5*(t-.5)+.35*(m-.5)));a=mix(a,vec3(.20,.20,.13),k*.55*smoothstep(.62,.85,t*.6+m*.4));
 float nl=dot(n,L),e=nl>0.?nl*ombreA(P+L*.09+n*.03):0.;vec3 c=a*(B*CIEL*clamp(.55+.55*n.z,.3,1.1)+FOND+SOL*e);
 o=vec4(braise(ton(brume(c,P)),P,false),1.);}
`;

// The Projet 2030 (see projet.js). Materials: 1 copper oxidised beforehand, 2 oak, 3 boards of the walls, 4 granite in single blocks,
// 5 glass, 6 slabs, 7 steel, 8 boards underfoot and overhead, 9 lime plaster, 10 cloth, 11 sills of granite, 12 paper, 13 a screen,
// 14 lamps, 15 sand of the paths, 16 brass, 17 seams of the copper, 18 the small model of the abbey.
export const PROJECT_DEPTH = /* glsl */ `out vec4 o;
void main(){o=vec4(1.);}
`;
export const PROJECT_FRAGMENT = /* glsl */ `in vec3 P,N,B;flat in int M;uniform sampler2D granit,pierre;out vec4 o;
${RELIEF}${STONES}void main(){vec3 n=normalize(N);if(dot(n,cam-P)<0.)n=-n;vec2 nq=enUV(n.xy);vec3 q=vec3(enUV(P.xy),P.z),m=vec3(nq,n.z),w=pow(abs(m),vec3(4.));w/=w.x+w.y+w.z;
 float fp=length(P-cam)*pas0,H=0.,poli=0.,net=clamp(1.3-fp*95.,0.,1.),fin=clamp(1.4-fp*260.,0.,1.),s=abs(m.x)>abs(m.y)?q.y:q.x;vec3 a,n0=n;
 if(M==14){o=vec4(ton(vec3(2.1,1.65,1.05)/expo),1.);return;}
 if(M==1||M==17){float t=vn(q*.7)+.5*vn(q*2.3)-.75,g=vn(q*vec3(9.,9.,1.5))-.5;a=mix(vec3(.235,.088,.052),vec3(.15,.062,.043),clamp(.5+.8*t,0.,1.))*(1.+.18*g);if(M==17)a*=.62;H=net*.004*vn(q*3.);poli=.3;}
 else if(M==2||M==16&&false){vec3 g=abs(m.z)<.5?q*vec3(30.,30.,3.):q*vec3(11.,11.,11.);float ve=vn(g),fi=vn(q*vec3(70.,70.,9.));a=vec3(.385,.265,.155)*(.86+.28*vn(q*1.3))*(1.+.42*(ve-.5))*(1.+.25*(fi-.5));H=fin*(.0016*ve+.0008*fi);poli=.2;}
 else if(M==3){float b=s/.135,id=h1(ivec3(int(floor(b)),int(floor(q.z/2.7+h1(ivec3(int(floor(b)),1,1)))),7)),j=abs(m.z)<.5?trait(b,.035,fp/.135):0.,ve=vn(vec3(s*34.,q.z*2.6,id*9.));a=vec3(.42,.345,.245)*(.84+.3*id)*(1.+.26*(ve-.5))*(1.-.62*j);H=net*(-.007*j+.0014*ve);poli=.1;}
 else if(M==4||M==11){vec3 g=tri(granit,q,w,M==4?1.1:1.6);float c=vn(q*95.),d=vn(q*150.+7.);a=(M==4?vec3(.225,.218,.205):vec3(.31,.297,.268))*mix(vec3(1.),g,.35)*(1.+fin*(.45*(c-.5)-.35*step(.78,d)))*(.92+.16*vn(q*.9));H=fin*.0018*c+net*.002*vn(q*8.);poli=.22;}
 else if(M==6){vec3 k;dalles(q,w,fp,net,fin,a,H,n,poli);k=vec3(dot(a,vec3(.3,.5,.2)));a=mix(k,a,.45)*vec3(1.16,1.13,1.08);if(w.z<.6)a=vec3(.33,.31,.27);}
 else if(M==8){float b=floor(q.y/.16),l=q.x/2.8+h1(ivec3(int(b),4,1)),id=h1(ivec3(int(b),int(floor(l)),2)),j=max(trait(q.y/.16,.014,fp/.16),trait(l,.001,fp/2.8)),ve=vn(q*vec3(3.,36.,3.)+id*9.);a=vec3(.44,.30,.165)*(.80+.36*id)*(1.+.36*(ve-.5))*(1.-.6*j);H=net*(.001*ve-.004*j);poli=n.z>.7?.35:.08;}
 else if(M==9){a=vec3(.64,.605,.54)*(.97+.06*vn(q*3.));H=net*.006*vn(q*2.1)+fin*.001*vn(q*40.);}
 else if(M==7){a=vec3(.045,.045,.05);poli=.5;}
 else if(M==10)a=vec3(.17,.05,.042)*(1.+.3*(vn(q*90.)-.5));
 else if(M==12)a=mix(vec3(.62,.59,.52),mix(vec3(.24,.30,.36),vec3(.45,.20,.12),step(.5,h1(ivec3(floor(q*6.))))),step(.55,h1(ivec3(floor(q*7.)+3.)))*.8);
 else if(M==13){vec2 u=(q.yz-vec2(-10.9,1.7))/vec2(4.2,2.35);float g=.5+.5*vn(vec3(u*3.,2.));a=vec3(.05);o=vec4(ton((mix(vec3(.10,.16,.24),vec3(.34,.42,.48),u.y)*g+.03)*.9),1.);return;}
 else if(M==15){a=vec3(.40,.345,.25)*(.86+.28*vn(q*2.))*(1.+.4*fin*(vn(q*70.)-.5));H=fin*.003*vn(q*60.);}
 else if(M==19){vec3 pente;moellon(q,w,fp,net,fin,a,H,pente);n=normalize(n-pente+dot(pente,n0)*n0);}
 else if(M==16){a=vec3(.42,.29,.10);poli=1.;}
 else a=vec3(.60,.575,.52);
 n=relief(n,H);float nl=dot(n,L),nn=dot(n0,L),d=max(nl,0.)*smoothstep(-.02,.06,nn),e=d>0.?d*ombreA(P+L*.05+n0*.03):0.,air=smoothstep(.12,.42,B.g);
 vec3 I=B*versJour(n,n0),c=a*(I*CIEL*mix(vec3(1.05,1.,.93),vec3(1.),air)+FOND*mix(.25,1.,air)+SOL*mix(mix(.8,1.,retenu())*retenu(),1.,air)*e);
 vec3 v=normalize(cam-P),h=normalize(L+v),r=reflect(-v,n);float f=pow(1.-max(dot(v,n),0.),5.),b=max(dot(n,h),0.);
 c+=(M==1||M==17||M==16?a*2.6:vec3(1.))*((.03+.45*f)*poli*I*(.6+.6*smoothstep(-.1,.5,r.z))+SOL*retenu()*step(1e-5,e)*smoothstep(0.,.1,nn)*poli*.14*pow(b,40.));
 o=vec4(ton(brume(c,P)),1.);}
`;
export const PROJECT_GLASS = /* glsl */ `in vec3 P,N,B;flat in int M;out vec4 o;
void main(){vec3 v=normalize(cam-P),n=normalize(N);float c=abs(dot(v,n)),f=pow(1.-c,4.);vec3 r=reflect(-v,n);float s=.6+.4*vn(vec3(r.xy*3.,r.z*4.));
 vec3 e=mix(vec3(.12,.16,.09),vec3(.60,.73,.88)*s,smoothstep(-.05,.25,r.z))*mix(.35,1.,clamp(B.g*2.,0.,1.));
 // Seen against the sky, a pane without any tint is not there at all: a little green, and broad slanting gleams.
 float g=smoothstep(.45,.8,vn(vec3((P.x+P.y)*.3+P.z*.5+dot(cam.xy,vec2(.05)),r.z*2.,7.)));
 o=vec4(mix(vec3(.40,.53,.54),max(ton(e),vec3(.72,.80,.84)*g),clamp(.25+f+.6*g,0.,1.)),clamp(.32+.5*f+.12*g,0.,.85));}
`;
