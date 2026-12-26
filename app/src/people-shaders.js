// How the people of the rebuilt abbey are drawn: a single shape for each posture, moved here (see people.js).
//
// pos: metres, x to the right, y ahead, z up. mat: 0 main cloth, 1 skin, 2 hair, 3 other cloth, 4 leather, 5 wood, 6 iron,
// 7 paper, 8 black, 9 straw, 10 lips. part: 0 body, 1 right arm, 2 left arm, 3 right foot, 4 left foot, 5 head (beasts).
// wei: how much a point follows its part, and the light its folds let through.
// lieu: place and size; cap: which way; marche: phase of the step, how much it walks, breath, sway.
export const PEOPLE_VERTEX = /* glsl */ `in vec3 pos,nor;in float mat,part;in vec2 wei;
uniform vec3 lo,sp;uniform mat4 viewMatrix,projectionMatrix;uniform vec4 lieu,marche;uniform vec2 cap,tete;uniform float penche,enTete,bete,assis;
uniform vec3 epauleD,epauleG,brasD,brasG,cou,teintes[4];
out vec3 P,N,Q,C;out float J;flat out float K;
mat3 tour(vec3 a){float l=length(a);if(l<1e-5)return mat3(1.);vec3 k=a/l;float s=sin(l),c=cos(l),d=1.-c;
 return mat3(c+k.x*k.x*d,k.y*k.x*d+k.z*s,k.z*k.x*d-k.y*s,k.x*k.y*d-k.z*s,c+k.y*k.y*d,k.z*k.y*d+k.x*s,k.x*k.z*d+k.y*s,k.y*k.z*d-k.x*s,c+k.z*k.z*d);}
void plie(inout vec3 p,inout vec3 n,vec3 c,mat3 m){p=c+m*(p-c);n=m*n;}
void main(){vec3 p=lo+pos*sp,n=normalize(nor);int M=int(mat+.5),B=int(part+.5);Q=p+vec3(0.,0.,enTete*1.5);J=wei.y;K=mat;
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
 C=M==0?teintes[0]:M==1?teintes[1]:M==2?teintes[2]:M==3?teintes[3]:M==4?vec3(.085,.042,.02):M==5?vec3(.16,.09,.045):M==6?vec3(.07,.07,.075):M==7?vec3(.62,.55,.42):M==8?vec3(.012):M==9?vec3(.42,.30,.13):teintes[1]*vec3(.8,.42,.4);
 gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
`;

// The light of the place from the six sides of the world, the sun where it comes, and the shine of cloth seen aslant, without
// which black wool would show no fold.
export const PEOPLE_FRAGMENT = /* glsl */ `in vec3 P,N,Q,C;in float J;flat in float K;uniform vec3 cube[6];uniform float plein;out vec4 o;
void main(){if(plein<.999&&h1(ivec3(gl_FragCoord.xy,7))>plein)discard;vec3 n=normalize(N),v=normalize(cam-P);if(dot(n,v)<0.)n=normalize(n-1.05*dot(n,v)*v);
 int M=int(K+.5);vec3 a=C;bool laine=M==0||M==3;float loin=length(P-cam);
 if(laine){float g=1.-smoothstep(2.,9.,loin);a*=1.+(vn(Q*4.)-.5)*.35+g*(vn(Q*vec3(210.,210.,120.))-.5)*.55;}
 else if(M==1)a*=1.+(vn(Q*31.)-.5)*.14;else if(M==2)a*=.72+.6*vn(Q*vec3(240.,240.,46.));else if(M==5||M==9)a*=.7+.6*vn(Q*vec3(90.,90.,30.));
 vec3 s=n*n,b=(n.x>0.?cube[0]:cube[1])*s.x+(n.y>0.?cube[2]:cube[3])*s.y+(n.z>0.?cube[4]:cube[5])*s.z;
 float l=J*J*(3.-2.*J);b*=mix(.16,1.,l);
 float d=dot(n,L),e=d>-.3?ombreA(P+L*.07+n*.04):0.;vec3 k=max(vec3(d),0.);if(M==1)k=max((vec3(d)+vec3(.32,.14,.08))/vec3(1.32,1.14,1.08),0.);k*=mix(.55,1.,l);
 vec3 c=a*(b+SOL*k*e);float f=pow(1.-max(dot(n,v),0.),3.);
 c+=(laine?vec3(.045,.042,.038):vec3(.02))*(b+SOL*max(d,0.)*e*.5)*(.35+2.2*f)*l;
 if(M==1||M==6){vec3 h=normalize(L+v);c+=(M==1?.035:.3)*SOL*pow(max(dot(n,h),0.),28.)*e;}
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
