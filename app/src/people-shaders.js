// How the people of the rebuilt abbey are drawn: a single shape for each posture, moved here (see people.js).
//
// pos: metres, x to the right, y ahead, z up. mat: 0 main cloth, 1 skin, 2 hair, 3 other cloth, 4 leather, 5 wood, 6 iron,
// 7 paper, 8 black, 9 straw, 10 comb, 11 eye. part: 0 body, 1 right arm, 2 left arm, 3 right foot, 4 left foot, 5 head (beasts).
// wei: how much a point follows its part (on a head: how much hair shades the skin; hair: its length), and the light its folds
// let through. lieuPeau: where on the sheet of skins; on an eye, where on the iris.
// POIL: hair, laid in coats one over the other, each with fewer strands than the one before.
// levre: how much a point of the face follows the jaw, and whether it is inside the mouth. bouche: height, half width and
// front of the lips; parle: how far the mouth opens and how much the lips are rounded (see pipeline/life/mouths.mjs).
// lieu: place and size; cap: which way; marche: phase of the step, how much it walks, breath, sway.
export const PEOPLE_VERTEX = /* glsl */ `in vec3 pos,nor;in float mat,part;in vec2 wei,lieuPeau,levre;
uniform vec3 lo,sp;uniform mat4 viewMatrix,projectionMatrix;uniform vec4 lieu,marche;uniform vec2 cap,tete;uniform float penche,enTete,bete,assis;
uniform vec3 bouche;uniform vec2 parle;uniform vec3 epauleD,epauleG,brasD,brasG,cou,teintes[4];
out vec3 P,N,Q,C;out vec2 U;out float J,W;flat out float K;out vec4 dedans;
#ifdef POIL
uniform float couches;out float H;
#endif
mat3 tour(vec3 a){float l=length(a);if(l<1e-5)return mat3(1.);vec3 k=a/l;float s=sin(l),c=cos(l),d=1.-c;
 return mat3(c+k.x*k.x*d,k.y*k.x*d+k.z*s,k.z*k.x*d-k.y*s,k.x*k.y*d-k.z*s,c+k.y*k.y*d,k.z*k.y*d+k.x*s,k.x*k.z*d+k.y*s,k.y*k.z*d-k.x*s,c+k.z*k.z*d);}
void plie(inout vec3 p,inout vec3 n,vec3 c,mat3 m){p=c+m*(p-c);n=m*n;}
void main(){vec3 p=lo+pos*sp,n=normalize(nor);int M=int(mat+.5),B=int(part+.5);Q=p+vec3(0.,0.,enTete*1.5);J=wei.y;K=mat;U=lieuPeau;W=wei.x*enTete;
#ifdef POIL
 H=(float(gl_InstanceID)+1.)/couches;{float l=wei.x*.025*H;p+=n*l+vec3(0.,0.,-.35*l*H);}
#endif
 // The jaw turns under the ears; the upper lip lifts a little; rounded lips draw in and come forward.
 dedans=vec4(0.);if(enTete>.5&&bouche.y>0.&&parle.x+parle.y>.001){vec3 r=p-vec3(0.,bouche.z,bouche.x);float g=exp(-dot(r.xz,r.xz)/(bouche.y*bouche.y*1.1))*smoothstep(-.05,-.01,r.y);
  plie(p,n,vec3(0.,.02,.15),tour(vec3(-.108*parle.x*levre.x,0.,0.)));p.z+=.0016*parle.x*g*(1.-levre.x);p.x*=1.-g*(.34*parle.y+.07*parle.x);p.y+=.0045*parle.y*g;
  dedans=vec4(p.x,p.z-bouche.x,levre.y,parle.x);}
 float va=marche.y*(1.-assis),ph=marche.x;
 if(enTete>.5){float w=smoothstep(-.12,.06,p.z);plie(p,n,vec3(0.,0.,.03),tour(vec3(-tete.y*w,0.,0.))*tour(vec3(0.,0.,tete.x*w)));p+=cou;}
 else if(bete<.5){
  if(B==1)plie(p,n,epauleD,tour(brasD*wei.x));
  if(B==2)plie(p,n,epauleG,tour(brasG*wei.x));
  // The breath, then the step: the feet, and the cloth they push before them.
  p+=n*marche.z*.005*smoothstep(.25,.0,abs(p.z-cou.z+.25));
  if(va>0.){
   if(B==3||B==4){float s=B==3?1.:-1.;p.y+=va*.27*s*sin(ph)*wei.x;p.z+=va*.085*max(0.,cos(ph)*s)*wei.x;}
   else if(B==0){float w=va*smoothstep(1.,.05,p.z),s=clamp(p.x*7.,-1.,1.);p.y+=w*(.15*sin(ph)*s+.02*sin(ph*2.));p.x+=w*.018*cos(ph);p.y-=w*.03*smoothstep(0.,-.2,p.y);n=normalize(n+vec3(-w*.35*sin(ph)*exp(-p.x*p.x*60.)*sign(p.y),0.,0.));}
  }
 }
 if(bete>.5&&bete<1.5&&B==5)plie(p,n,epauleD,tour(brasD*wei.x));
 if(bete>1.5)plie(p,n,vec3(0.,.0,.13),tour(vec3(-penche*smoothstep(.1,.16,p.z),0.,0.)));
 else if(bete<.5&&penche!=0.){float h=cou.z-.52;plie(p,n,vec3(0.,0.,h),tour(vec3(-penche*(enTete>.5?1.:smoothstep(h-.12,h+.2,p.z)),0.,0.)));}
 p.z+=va*.018*cos(ph*2.)*smoothstep(.2,.5,p.z+enTete);p.x+=(va*.022*sin(ph)+marche.w)*smoothstep(0.,1.6,p.z);
 p*=lieu.w;vec3 d=vec3(cap.y,-cap.x,0.),e=vec3(cap,0.);P=lieu.xyz+d*p.x+e*p.y+vec3(0.,0.,p.z);N=d*n.x+e*n.y+vec3(0.,0.,n.z);
 C=M==0?teintes[0]:M==1?teintes[1]:M==2?teintes[2]:M==3?teintes[3]:M==4?vec3(.085,.042,.02):M==5?vec3(.16,.09,.045):M==6?vec3(.07,.07,.075):M==7?vec3(.62,.55,.42):M==8?vec3(.012):M==9?vec3(.42,.30,.13):M==11?vec3(.72,.67,.62):teintes[1]*vec3(.8,.42,.4);
 gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
`;

// The light of the place from the six sides of the world, the sun where it comes. Cloth: its weave, small creases, and the shine
// of its nap seen aslant, without which black wool would show no fold. Skin: its own picture, light that goes through a
// little, redder, and a thin sheen. Eyes: iris, pupil, and the wet light on them. Hair: strands.
export const PEOPLE_FRAGMENT = /* glsl */ `in vec3 P,N,Q,C;in vec2 U;in float J,W;flat in float K;in vec4 dedans;uniform vec3 cube[6];uniform float plein;uniform sampler2D peaux;uniform vec3 teintes[4];out vec4 o;
#ifdef POIL
in float H;
#endif
vec3 autour(vec3 n){vec3 s=n*n;return (n.x>0.?cube[0]:cube[1])*s.x+(n.y>0.?cube[2]:cube[3])*s.y+(n.z>0.?cube[4]:cube[5])*s.z;}
vec3 relief(vec3 n,float h){vec3 a=dFdx(P),b=dFdy(P),r=cross(b,n),t=cross(n,a);float d=dot(a,r);return normalize(abs(d)*n-sign(d)*(dFdx(h)*r+dFdy(h)*t));}
void main(){if(plein<.999&&h1(ivec3(gl_FragCoord.xy,7))>plein)discard;vec3 n=normalize(N),v=normalize(cam-P);if(dot(n,v)<0.)n=normalize(n-1.05*dot(n,v)*v);
 int M=int(K+.5);vec3 a=C;float loin=length(P-cam);
#ifdef POIL
 // Strands: long downwards, as fine as the eye can tell from here.
 float g=exp2(floor(log2(min(1300.,900./max(loin,.05)))+.5));vec3 q=Q+vec3(0.,0.,.012*H);float m=vn(vec3(q.xy*g,q.z*g*.16)),u=vn(vec3(q.xy*g*.23+7.,q.z*g*.05)),z=smoothstep(1.5,4.,loin);
 if(m*.75+u*.25<(.12+.42*H)*(1.-.6*z)+.5*smoothstep(.12,.0,W))discard;
 m=mix(m,.5,.7*z);u=mix(u,.5,.5*z);a*=(mix(.32,.6,z)+mix(.78,.4,z)*H)*(.55+.95*m)*(.8+.5*u);
#endif
 bool laine=M==0||M==3;float l=J*J*(3.-2.*J);
 if(laine){float g=1.-smoothstep(1.2,5.,loin),k=1.-smoothstep(3.,14.,loin);
  float pli=vn(Q*vec3(26.,26.,9.))*.006+vn(Q*vec3(70.,70.,38.))*.0016;n=relief(n,pli*k);
  float fil=vn(Q*vec3(520.,520.,520.)),tr=sin(Q.z*2600.)*.5+.5;
  a*=1.+(vn(Q*4.)-.5)*.3+(vn(Q*17.)-.5)*.16;a*=1.+g*((fil-.5)*.36+(tr-.5)*.12*(1.-smoothstep(.6,1.6,loin)));}
 else if(M==1){vec3 t=texture(peaux,U).rgb;a=mix(a,vec3(dot(a,vec3(.3,.6,.1))),.2)*.86*2.*t*t;n=relief(n,(vn(Q*900.)*.00012+vn(Q*210.)*.00022)*(1.-smoothstep(.8,2.5,loin)));
  a=mix(a,teintes[2]*.7+a*.08,min(W*1.25,.94));}
 else if(M==2)a*=.72+.6*vn(Q*vec3(240.,240.,46.));else if(M==5||M==9)a*=.7+.6*vn(Q*vec3(90.,90.,30.));
 else if(M==11){float r=length(U-.5)*2.,i=1.-smoothstep(.43,.48,r);vec2 d=U-.5;float w=vn(vec3(atan(d.x,d.y)*9.,r*6.,3.));
  a=mix(a*(1.-.25*smoothstep(.5,1.,r)),mix(vec3(.16,.12,.075),vec3(.05,.035,.022),smoothstep(.25,.45,r))*(.6+.8*w),i);a*=smoothstep(.17,.21,r)*.97+.03;l=min(l+.25,1.);a*=.72;}
 // Inside the mouth: dark, with the upper teeth just under the lip, the tongue lower down.
 if(M==1&&dedans.z>.001){float i=smoothstep(.45,.95,dedans.z)*smoothstep(.0,.05,dedans.w),x=dedans.x/.0068,t=smoothstep(-.0056,-.0044,dedans.y)*smoothstep(.019,.012,abs(dedans.x)),e=smoothstep(.0,.09,abs(fract(x)-.5)*-1.+.5);
  vec3 m=mix(vec3(.05,.014,.012),vec3(.30,.09,.08),smoothstep(-.0065,-.0105,dedans.y));m=mix(m,vec3(.40,.29,.19)*(.72+.28*e)*smoothstep(.021,.004,abs(dedans.x)),t);a=mix(a,m,i);l=mix(l,mix(.3,.62,t),i);n=normalize(mix(n,v,.7*i));}
 vec3 b=autour(n)*mix(.16,1.,l);
 if(M==1)b=mix(b,(cube[0]+cube[1]+cube[2]+cube[3]+cube[4]+cube[5])/6.*mix(.3,1.,l),vec3(.26,.18,.13));
 float d=dot(n,L),e=d>-.3?ombreA(P+L*.07+n*.04):0.;vec3 k=max(vec3(d),0.);if(M==1)k=max((vec3(d)+vec3(.26,.15,.10))/vec3(1.26,1.15,1.10),0.);k*=mix(.55,1.,l);
 e*=retenu();vec3 c=a*(b+SOL*k*e);float f=pow(1.-max(dot(n,v),0.),3.);vec3 h=normalize(L+v);
#ifdef POIL
 // Light runs along the strands.
 vec3 t=normalize(vec3(0.,0.,-1.)+n*(.45+.5*(m-.5))+n.z*vec3(n.xy,0.));float x=dot(t,h),y=dot(t,normalize(v+vec3(0.,0.,.8)));
 c+=(a*.8+.014)*(SOL*e*pow(max(1.-x*x,0.),30.)*max(d+.3,0.)*.55+cube[4]*pow(max(1.-y*y,0.),18.)*.35*l)*H;
#else
 if(M==11){vec3 r=reflect(-v,n);c+=autour(r)*(.03+.35*f)*l+SOL*pow(max(dot(n,h),0.),900.)*e*6.+cube[4]*smoothstep(.93,.97,dot(n,normalize(v+vec3(0.,0.,.9))))*.22;}
 else c+=(laine?vec3(.045,.042,.038):vec3(.02))*(b+SOL*max(d,0.)*e*.5)*(.35+2.2*f)*l;
 if(M==1)c+=(autour(reflect(-v,n))*(.012+.16*f)*l+SOL*(.05*pow(max(dot(n,h),0.),22.)+.05*pow(max(dot(n,h),0.),70.))*e)*(1.-.7*W);
 if(M==6)c+=.3*SOL*pow(max(dot(n,h),0.),28.)*e;
#endif
 o=vec4(ton(brume(c,P)),1.);}
`;

export const PEOPLE_DEPTH = /* glsl */ `out vec4 o;void main(){o=vec4(1.);}
`;

// What a body keeps from the ground under it.
export const STAIN_VERTEX = /* glsl */ `in vec3 position;uniform mat4 viewMatrix,projectionMatrix;uniform vec4 lieu;uniform vec2 cap,large;out vec2 q;
void main(){q=position.xy;vec2 p=position.xy*large*lieu.w*1.35;gl_Position=projectionMatrix*viewMatrix*vec4(lieu.xyz+vec3(cap.y,-cap.x,0.)*p.x+vec3(cap,0.)*p.y+vec3(0.,0.,.012),1.);}
`;
export const STAIN_FRAGMENT = /* glsl */ `in vec2 q;uniform float plein;out vec4 o;void main(){float r=length(q);o=vec4(vec3(1.-.62*plein*pow(max(1.-r,0.),1.35)),1.);}
`;
