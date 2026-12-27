# The monks' dining room of today, in colour. The laser gives the walls, the openings and the place of the furniture; photographs
# of 2009 give the materials. The shapes are plain volumes, the light is computed. An interpretation, and the page says so.
# python3 refectoire.py <repository> ; writes repas/ (to pack with encode_room.mjs) and the two pictures.
import sys,os,json,numpy as np,open3d as o3d
from PIL import Image
from scipy import ndimage as nd
REPO=sys.argv[1];rng=np.random.default_rng(11);F,CE=-2.10,2.23;Q=[]
def quad(a,b,c,d,mat,den=70):Q.append((np.array([a,b,c,d],'f8'),mat,den))      # turning left seen from the side that shows
def toward(eye,a,b,c,d,mat,den=70):                     # the same, turned to be seen from a place
    n=np.cross(np.subtract(b,a),np.subtract(d,a));quad(*((a,b,c,d) if n@np.subtract(eye,a)>0 else (b,a,d,c)),mat,den)
MID=(18.9,-9.,0.)
def box(x0,x1,y0,y1,z0,z1,mat,den=45,skip='',top=None):
    p=lambda i,j,k:(x[i],y[j],z[k]);x,y,z=(x0,x1),(y0,y1),(z0,z1)
    for k,f in dict(s=((0,0,0),(1,0,0),(1,0,1),(0,0,1)),n=((1,1,0),(0,1,0),(0,1,1),(1,1,1)),w=((0,1,0),(0,0,0),(0,0,1),(0,1,1)),e=((1,0,0),(1,1,0),(1,1,1),(1,0,1)),t=((0,0,1),(1,0,1),(1,1,1),(0,1,1)),b=((0,1,0),(1,1,0),(1,0,0),(0,0,0))).items():
        if k not in skip:quad(*[p(*q) for q in f],top if k=='t' and top else mat,den)
def turned(c,prof,mat,n=12):
    t=np.arange(n+1)/n*2*np.pi
    for (r,z),(s,w) in zip(prof[:-1],prof[1:]):
        for a,b in zip(t[:-1],t[1:]):
            P=lambda k,r,z:(c[0]+r*np.cos(k),c[1]+r*np.sin(k),z);quad(P(a,r,z),P(b,r,z),P(b,s,w),P(a,s,w),mat,40)
# --- walls, turning left as seen from above; openings cut in them
def wall(p,q,holes=()):                                # seen from inside: the room is on the left of p -> q ; holes: s0,s1,z0,z1
    p,q=np.array(p),np.array(q);L=np.hypot(*(q-p));e=(q-p)/L;S=sorted({0,L,*[h for a in holes for h in a[:2]]});Z=sorted({F,CE,*[h for a in holes for h in a[2:]]});at=lambda s,z:(*(p+e*s),z)
    for a,b in zip(S[:-1],S[1:]):
        z=F
        while z<CE-1e-6:
            top=next(w for w in Z if w>z+1e-6)
            if not any(h[0]<=a+1e-6 and h[1]>=b-1e-6 and h[2]<=z+1e-6 and h[3]>=top-1e-6 for h in holes):toward(MID,at(a,z),at(b,z),at(b,top),at(a,top),'plaster')
            z=top
    return at
NW,NE=(13.98,-6.42),(23.86,-6.24);SEn,SEs=(24.02,-10.40),(22.95,-11.42);SWs,SWw=(15.12,-11.62),(14.08,-11.16)
south=np.hypot(SWs[0]-SEs[0],SWs[1]-SEs[1]);so=lambda u:(SEs[0]-u)/(SEs[0]-SWs[0])*south
W1,W2,DR=(16.02,17.50),(20.06,21.56),(17.97,19.55);sv=lambda u:SWs[1]+(u-SWs[0])/(SEs[0]-SWs[0])*(SEs[1]-SWs[1])
SIL,HEA=-.98,1.30;DH=.30
def splay(i0,i1,o0,o1,vo,zi,zo,face,pane):               # an opening that narrows outwards, its frame and its pane
    eye=((i0+i1)/2,(face(i0)+vo)/2,(zi[0]+zi[1])/2);a,b=(i0,face(i0)),(i1,face(i1));c,d=(o0,vo),(o1,vo);P=lambda p,z:(*p,z)
    toward(eye,P(c,zo[0]),P(a,zi[0]),P(a,zi[1]),P(c,zo[1]),'dressed');toward(eye,P(b,zi[0]),P(d,zo[0]),P(d,zo[1]),P(b,zi[1]),'dressed')
    toward(eye,P(a,zi[0]),P(b,zi[0]),P(d,zo[0]),P(c,zo[0]),'dressed');toward(eye,P(c,zo[1]),P(d,zo[1]),P(b,zi[1]),P(a,zi[1]),'plaster')
    w=.045;v=vo+.03;m=(o0+o1)/2
    toward(eye,(o0,vo,zo[0]),(o1,vo,zo[0]),(o1,vo,zo[1]),(o0,vo,zo[1]),pane)
    for x0,x1,z0,z1 in((o0,o0+w,*zo),(o1-w,o1,*zo),(o0,o1,zo[0],zo[0]+w),(o0,o1,zo[1]-w,zo[1]),*(((m-.02,m+.02,*zo),) if o1-o0>.9 else ())):box(x0,x1,vo,v,z0,z1,'frame',60,'b')
wall(SEs,SWs,[(so(W1[1]),so(W1[0]),SIL,HEA),(so(W2[1]),so(W2[0]),SIL,HEA),(so(DR[1]),so(DR[0]),F,DH)])
splay(*W1,16.50,17.05,-12.58,(SIL,HEA),(.0,.95),sv,'sky');splay(*W2,20.62,21.10,-12.58,(SIL,HEA),(.08,1.0),sv,'sky');splay(*DR,18.16,19.48,-12.34,(F,DH),(F,.22),sv,'garden')
wall(SWs,SWw);wall(SWw,NW)
EW=(1.0,1.95);we=lambda y:NE[0]+(y-NE[1])/(SEn[1]-NE[1])*(SEn[0]-NE[0])
Le=np.hypot(NE[0]-SEn[0],NE[1]-SEn[1]);wall(NW,NE);n0=Le-1.02;wall(NE,SEn,[(.06,1.02,-.95,1.35)]);wall(SEn,SEs)
# the window of the east wall, above the worktop
a,b=-6.30,-7.26;c,d=-6.50,-6.98;xo=24.58;zi,zo=(-.95,1.35),(-.42,.72)
P=lambda x,y,z:(x,y,z);xa,xb=we(a),we(b)
eye=(24.2,-6.75,.2)
toward(eye,P(xa,a,zi[0]),P(xo,c,zo[0]),P(xo,c,zo[1]),P(xa,a,zi[1]),'dressed');toward(eye,P(xo,d,zo[0]),P(xb,b,zi[0]),P(xb,b,zi[1]),P(xo,d,zo[1]),'dressed')
toward(eye,P(xb,b,zi[0]),P(xo,d,zo[0]),P(xo,c,zo[0]),P(xa,a,zi[0]),'dressed');toward(eye,P(xo,d,zo[1]),P(xb,b,zi[1]),P(xa,a,zi[1]),P(xo,c,zo[1]),'plaster');toward(eye,P(xo,d,zo[0]),P(xo,d,zo[1]),P(xo,c,zo[1]),P(xo,c,zo[0]),'sky')
for y0,y1,z0,z1 in((c-.05,c,*zo),(d,d+.05,*zo),(d,c,zo[0],zo[0]+.05),(d,c,zo[1]-.05,zo[1])):box(xo-.05,xo,y0,y1,z0,z1,'wood',60)
for x0,x1 in zip(np.linspace(13.9,24.1,5)[:-1],np.linspace(13.9,24.1,5)[1:]):
    for y0,y1 in((-13.,-9.2),(-9.2,-6.2)):quad((x0,y0,F),(x1,y0,F),(x1,y1,F),(x0,y1,F),'floor',90);y0=max(y0,-11.7);quad((x0,y1,CE),(x1,y1,CE),(x1,y0,CE),(x0,y0,CE),'ceiling',30)
# --- what stands in it
def chair(x,y,f):                                       # f: where it looks, a multiple of 90 degrees
    c,s=[(1,0),(0,1),(-1,0),(0,-1)][f]
    def b(l0,l1,d0,d1,z0,z1,mat='chair'):
        X=[x+d*c-l*s for l in(l0,l1) for d in(d0,d1)];Y=[y+d*s+l*c for l in(l0,l1) for d in(d0,d1)];box(min(X),max(X),min(Y),max(Y),F+z0,F+z1,mat,40,'b' if z0<.01 else '')
    for l in(-.20,.17):b(l,l+.032,-.20,-.168,0,.93);b(l,l+.032,.17,.202,0,.44)
    b(-.2,.2,-.2,.2,.43,.465,'straw')
    for z in(.58,.71,.85):b(-.17,.17,-.195,-.175,z,z+.065)
    b(-.17,.17,.175,.195,.2,.225)
    for l in(-.19,.17):b(l,l+.02,-.17,.17,.16,.185)
def table(x0,x1,y0,y1):
    box(x0,x1,y0,y1,F+.735,F+.77,'cloth',90);box(x0-.004,x1+.004,y0-.004,y1+.004,F+.60,F+.745,'hem',70,'tb');box(x0+.03,x1-.03,y0+.03,y1-.03,F+.62,F+.735,'chair',30,'t')
    for x in(x0+.05,x1-.11):
        for y in(y0+.05,y1-.11):box(x,x+.06,y,y+.06,F,F+.63,'chair',30,'tb')
table(15.95,16.60,-10.62,-8.08);table(16.61,19.20,-8.75,-8.08);table(16.61,19.20,-10.62,-9.95)
for x in(17.05,17.72,18.38,18.95):chair(x+rng.uniform(-.04,.04),-7.84,3);chair(x+rng.uniform(-.04,.04),-10.86,1)
for y in(-8.75,-9.35,-9.95):chair(15.72,y+rng.uniform(-.03,.03),0)
def plate(x,y):
    z=F+.77;turned((x,y),[(.0,z+.004),(.075,z+.004),(.115,z+.016)][::-1],'china',14)
def carafe(x,y,m='glass'):z=F+.77;turned((x,y),[(.045,z),(.05,z+.06),(.022,z+.17),(.028,z+.23)],m,10)
def tumbler(x,y):z=F+.77;turned((x,y),[(.026,z),(.032,z+.09)],'glass',8)
for x in(17.05,17.72,18.38,18.95):
    for y,g in((-8.24,-8.42),(-10.46,-10.28)):plate(x,y);tumbler(x+.17,g)
for y in(-8.75,-9.35,-9.95):plate(16.12,y);tumbler(16.32,y+.16)
for x,y in((17.4,-8.5),(18.65,-8.5),(17.9,-10.2),(16.36,-9.6)):carafe(x,y)
z=F+.77;turned((18.1,-8.45),[(.06,z),(.11,z+.07)],'straw',12);turned((18.1,-8.45),[(.09,z+.05),(.0,z+.10)],'bread',12);turned((17.3,-10.22),[(.06,z),(.11,z+.07)],'straw',12);turned((17.3,-10.22),[(.09,z+.05),(.0,z+.10)],'bread',12)
# the dresser, dark and carved
box(14.06,14.66,-9.46,-8.06,F,F+.95,'dresser',110);box(14.06,14.72,-9.50,-8.02,F+.95,F+1.0,'dark',50);box(14.06,14.46,-9.42,-8.10,F+1.0,F+2.30,'dresser',110,'b');box(14.06,14.56,-9.52,-8.0,F+2.30,F+2.40,'dark',50)
for y in np.linspace(-9.44,-8.08,13):box(14.47,14.50,y-.014,y+.014,F+2.40,F+2.50,'dark',30)
box(14.46,14.51,-9.5,-8.02,F+2.50,F+2.53,'dark',40)
box(14.03,14.30,-10.55,-9.62,F,F+.86,'wood',60);box(14.80,16.05,-7.10,-6.62,F,F+.92,'cupboard',80);box(14.77,16.08,-7.13,-6.60,F+.92,F+.95,'dark',40)
box(16.45,17.35,-6.47,-6.38,F+.14,F+.78,'radiator',80)
box(15.45,15.51,-6.41,-6.375,1.0,1.55,'dark',40);box(15.31,15.65,-6.41,-6.375,1.32,1.38,'dark',40)
# the glazed door to the corridor and its high frame
for x0,x1,z0,z1 in((18.02,18.12,F,CE),(19.18,19.28,F,CE),(18.12,19.18,F+2.12,F+2.24)):box(x0,x1,-6.45,-6.32,z0,z1,'orange',50)
box(18.12,19.18,-6.40,-6.34,F,F+2.12,'glazed',70);box(18.12,19.18,-6.40,-6.34,F+2.24,CE,'darkglass',50)
# the counter, then the kitchen
box(19.85,20.42,-10.14,-6.36,F,F+1.08,'counter',80);box(19.80,20.47,-10.18,-6.36,F+1.08,F+1.12,'wood',60)
box(20.47,22.70,-6.96,-6.32,F,F+.88,'counter',70);box(20.47,22.70,-6.99,-6.32,F+.88,F+.92,'tiletop',60);toward(MID,(22.70,-6.262,F+.92),(20.47,-6.302,F+.92),(20.47,-6.302,F+1.42),(22.70,-6.262,F+1.42),'tiles',90)
toward(MID,(22.35,-6.262,F+1.42),(21.25,-6.288,F+1.42),(21.25,-6.288,F+1.72),(22.35,-6.262,F+1.72),'tiles',90)
box(22.72,23.26,-6.93,-6.26,F,F+1.35,'white',50);box(23.30,23.92,-10.20,-7.35,F,F+.88,'counter',70);box(23.27,23.97,-10.22,-7.32,F+.88,F+.92,'tiletop',60)
toward(MID,(23.905,-7.35,F+.92),(24.0,-10.2,F+.92),(24.0,-10.2,F+1.35),(23.905,-7.35,F+1.35),'tiles',90)
hx,hy=21.8,-6.62
for A,B in(((-.45,-.32),(.45,-.32)),((.45,-.32),(.45,.30)),((-.45,.30),(-.45,-.32))):
    t=lambda p,k,z:(hx+p[0]*k,hy+(p[1]*k if p[1]<0 else p[1]),z);quad(t(A,1,F+1.78),t(B,1,F+1.78),t(B,.24,F+2.12),t(A,.24,F+2.12),'steel',60)
box(hx-.45,hx+.45,hy-.32,hy+.3,F+1.72,F+1.78,'steel',50);box(hx-.10,hx+.10,hy-.08,hy+.3,F+2.1,CE-.4,'steel',50)
turned((21.62,-6.6),[(.13,F+.92),(.13,F+1.06),(.02,F+1.10)],'steel');box(23.45,23.85,-8.4,-8.0,F+.92,F+1.18,'steel',50)
turned((22.15,-8.55),[(.03,F),(.03,F+.72)],'dark',8);turned((22.15,-8.55),[(.42,F+.72),(.42,F+.75),(.0,F+.751)],'wood',20)
for x,y in((21.65,-9.0),(22.6,-9.05)):turned((x,y),[(.15,F),(.12,F+.44),(.16,F+.45),(.16,F+.48),(.0,F+.481)],'chair',12)
box(21.60,22.78,-11.36,-10.76,F,F+.86,'white',50)
turned((14.45,-7.55),[(.20,F),(.03,F+.06),(.025,F+1.7)],'chair',8)
for k in range(6):a=k*np.pi/3;turned((14.45+.13*np.cos(a),-7.55+.13*np.sin(a)),[(.012,F+1.62),(.02,F+1.78)],'chair',6)
turned((14.45,-7.55),[(.15,F+1.60),(.15,F+1.63)],'chair',12)
for x0 in(15.70,18.20,20.60):box(x0,x0+1.54,-9.37,-9.23,.83,.86,'neon',30);box(x0,x0+1.54,-9.39,-9.21,.86,.90,'white',30);box(x0+.3,x0+.306,-9.303,-9.297,.9,CE,'dark',10,'tb');box(x0+1.24,x0+1.246,-9.303,-9.297,.9,CE,'dark',10,'tb')
# --- one picture for all: a place for each face
K=len(Q);uvp=[];sz=[]
for p,m,den in Q:den*=1.45;sz.append((max(4,int(np.linalg.norm(p[1]-p[0])*den)),max(4,int(np.linalg.norm(p[3]-p[0])*den))))
sz=np.array(sz);order=np.lexsort((-sz[:,0],-sz[:,1]));A=2048;pos=np.zeros((K,2),int);x=y=h=0
for k in order:
    w,t=sz[k]+2
    if x+w>A:x=0;y+=h;h=0
    pos[k]=x,y;x+=w;h=max(h,t)
H=y+h;print(K,'faces, picture',A,'x',H);A2=int(np.ceil(H/64)*64)
MAT=dict(plaster=(216,201,174),dressed=(176,160,134),ceiling=(222,214,198),floor=(158,102,78),wood=(136,92,56),counter=(150,108,72),chair=(158,112,72),straw=(182,154,106),cloth=(226,224,208),hem=(222,220,204),dresser=(58,34,24),dark=(48,30,22),cupboard=(96,60,38),radiator=(214,212,204),orange=(152,92,48),glazed=(74,78,74),darkglass=(42,44,42),tiletop=(166,92,62),tiles=(176,108,80),white=(214,214,210),steel=(168,168,166),china=(236,234,226),glass=(196,208,204),bread=(176,120,62),frame=(222,220,212),sky=(238,244,250),garden=(150,170,110),neon=(236,238,232))
EM=dict(sky=np.array([1.,1.05,1.12])*13,garden=np.array([.95,1.05,.82])*5.5,neon=np.array([1.,.98,.9])*7)
lin=lambda c:(np.asarray(c,'f8')/255)**2.2
noise=lambda s,sg:(lambda a:a/a.std())(nd.gaussian_filter(rng.normal(0,1,s),sg))
def paint(m,P,w,t):                                     # colour of each point, in linear light ; P: where it is
    c=np.ones((t,w,3))*MAT[m];X,Y,Z=P[...,0],P[...,1],P[...,2]
    if m in('plaster','ceiling','dressed'):
        c*=(1+.014*noise((t,w),min(9,t/3))+.012*noise((t,w),1.2))[...,None]
        if m=='plaster':c*=(1-.10*np.exp(-(Z-F)/.35))[...,None]
        if m=='dressed':
            r=np.floor((Z+5)/.34);e=np.minimum((Z+5)%.34,.34-(Z+5)%.34);g=(Y+X+.37*r)%.62;c*=(1+.07*np.sin(r*7.3+np.floor((Y+X+.37*r)/.62)*3.1))[...,None];c*=np.where((e<.008)|(np.minimum(g,.62-g)<.006),.80,1)[...,None]
    elif m in('floor','tiles','tiletop'):
        d=dict(floor=.20,tiles=.108,tiletop=.108)[m];a,b=(X,Y) if m!='tiles' else (X+Y,Z);i,j=np.floor(a/d),np.floor(b/d);h=np.sin(i*127.1+j*311.7)*43758.5453;h-=np.floor(h);k=np.sin(i*269.5+j*183.3)*43758.5453;k-=np.floor(k);c*=(.84+.30*h)[...,None];c*=1+(k-.5)[...,None]*[.02,.14,.16];e=np.minimum(np.minimum(a%d,d-a%d),np.minimum(b%d,d-b%d));c=np.where((e<.0055)[...,None],np.array([146,122,100.]),c);c*=(1+.03*noise((t,w),2))[...,None]
    elif m in('wood','counter','chair','orange','cupboard','dresser','dark'):
        long=w>t*1.2;g=noise((t,w),(.7,14) if long else (14,.7));c*=(1+.07*g+.03*noise((t,w),4))[...,None]
        if m in('counter','cupboard','dresser') and t>30 and w>60:       # doors and their mouldings
            nx=max(1,round(w/(t*.75))) if m!='dresser' else 2;u=(np.arange(w)+.5)/w*nx%1;v=(np.arange(t)+.5)/t;U,V=np.meshgrid(u,v);e=np.minimum(np.minimum(U,1-U)*w/nx,np.minimum(V,1-V)*t);c*=np.where(e<1.4,.45,1)[...,None]
            if m!='counter':
                c*=np.where((e>9)&(e<11),.6,1)[...,None]*np.where((e>11)&(e<13),1.5,1)[...,None]
                if m=='dresser':r=np.hypot((U-.5)*1.3,(V-.5));a=np.arctan2(V-.5,U-.5);c*=(1+.45*np.sin(r*46+3*np.sin(a*6))*np.exp(-(r/.27)**4))[...,None]
    elif m in('cloth','hem'):
        c*=(1+.012*noise((t,w),1))[...,None]
        for _ in range(int(w*t/1100)+1):                   # small sprigs, as on the oilcloth
            cx,cy,s=rng.uniform(0,w),rng.uniform(0,t),rng.uniform(2,4.5);yy,xx=np.mgrid[:t,:w];a=rng.uniform(0,3.14);du,dv=(xx-cx)*np.cos(a)+(yy-cy)*np.sin(a),-(xx-cx)*np.sin(a)+(yy-cy)*np.cos(a);k=np.exp(-(du/s)**2-(dv/(s*.35))**2);c=c*(1-.45*k[...,None])+np.array([[120,136,96],[150,112,84]][rng.integers(2)])*.45*k[...,None]
    elif m=='straw':c*=(1+.12*np.sin(np.minimum(np.abs(np.linspace(-1,1,w))[None],9)*40+np.abs(np.linspace(-1,1,t))[:,None]*0)+.06*noise((t,w),.8))[...,None]
    elif m=='radiator':c*=(1-.28*(np.sin(np.arange(w)/w*np.pi*2*18)>.3))[None,:,None]
    elif m=='steel':c*=(1+.05*noise((t,w),(1,12)))[...,None]
    elif m=='garden':c=c*(1+.18*noise((t,w),3))[...,None];c=np.where(((Z-F)>1.25+.2*noise((t,w),4)[...,:])[...,None],np.array([226,236,240]),c)
    elif m=='glazed':
        u=np.abs(np.linspace(-1,1,w))[None];v=np.linspace(0,1,t)[:,None];c=np.where(((u>.86)|(v<.05)|(v>.95))[...,None],np.array([50,48,44]),c*(1+.25*v[...,None]))
    return lin(np.clip(c,2,250))
V=np.concatenate([q[0] for q in Q]).astype('f4');T=np.concatenate([np.array([[0,1,2],[0,2,3]])+4*k for k in range(K)]);sc=o3d.t.geometry.RaycastingScene();sc.add_triangles(V,T.astype('u4'))
alb=np.zeros((A2,A,3),'f4');Ps=[];where=[];small=[]
for k,(p,m,den) in enumerate(Q):
    w,t=sz[k];U,W=np.meshgrid((np.arange(w)+.5)/w,(np.arange(t)+.5)/t);P=((1-U)*(1-W))[...,None]*p[0]+(U*(1-W))[...,None]*p[1]+(U*W)[...,None]*p[2]+((1-U)*W)[...,None]*p[3];x,y=pos[k]+1;c=paint(m,P,w,t);alb[y-1:y+t+1,x-1:x+w+1]=np.pad(c,((1,1),(1,1),(0,0)),'edge')
    a,b=max(2,w//6),max(2,t//6);U,W=np.meshgrid((np.arange(a)+.5)/a,(np.arange(b)+.5)/b);P=((1-U)*(1-W))[...,None]*p[0]+(U*(1-W))[...,None]*p[1]+(U*W)[...,None]*p[2]+((1-U)*W)[...,None]*p[3];small.append((a,b));Ps.append(P.reshape(-1,3))
n=np.array([np.cross(q[0][1]-q[0][0],q[0][2]-q[0][0]) for q in Q]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12;cnt=np.array([len(p) for p in Ps]);first=np.r_[0,np.cumsum(cnt)[:-1]];P=np.concatenate(Ps);N=np.repeat(n,cnt,0);small=np.array(small)
mean=np.array([alb[pos[k][1]+1:pos[k][1]+1+sz[k][1],pos[k][0]+1:pos[k][0]+1+sz[k][0]].reshape(-1,3).mean(0) for k in range(K)]);em=np.array([EM.get(q[1],np.zeros(3)) for q in Q]);print(len(P),'light samples')
E=np.zeros((len(P),3));t1=np.where(np.abs(N[:,2:])<.9,[[0,0,1.]],[[1.,0,0]]);t1=np.cross(N,t1);t1/=np.linalg.norm(t1,axis=1)[:,None];t2=np.cross(N,t1)
for it,rays in enumerate((48,48,768)):
    acc=np.zeros_like(E)
    for r in range(rays//16):
        a=rng.random((16,len(P)));b=rng.random((16,len(P)));a=(a+np.arange(16)[:,None]%4)/4;b=(b+np.arange(16)[:,None]//4)/4;rr=np.sqrt(a);ph=2*np.pi*b;d=t1*(rr*np.cos(ph))[...,None]+t2*(rr*np.sin(ph))[...,None]+N*np.sqrt(1-a)[...,None];o=np.broadcast_to(P+N*.004,d.shape)
        h=sc.cast_rays(np.concatenate([o,d],-1).reshape(-1,6).astype('f4'));g=h['primitive_ids'].numpy();ok=g!=4294967295;g=np.where(ok,g,0).astype(int);f=g//2;uvh=h['primitive_uvs'].numpy();e1=g%2;U=np.where(e1==0,uvh[:,0]+uvh[:,1],uvh[:,0]);W=np.where(e1==0,uvh[:,1],uvh[:,0]+uvh[:,1])
        s=small[f];ix=first[f]+np.minimum((W*s[:,1]).astype(int),s[:,1]-1)*s[:,0]+np.minimum((U*s[:,0]).astype(int),s[:,0]-1);front=(n[f]*d.reshape(-1,3)).sum(1)<0
        L=em[f]+mean[f]*E[ix];L[~(ok&front)]=0;acc+=L.reshape(16,-1,3).sum(0)
    E=acc/rays;print('bounce',it,E.mean(0).round(3))
out=np.zeros((A2,A,3),'f4')
for k,(p,m,den) in enumerate(Q):
    w,t=sz[k];a,b=small[k];e=E[first[k]:first[k]+a*b].reshape(b,a,3);e=nd.gaussian_filter(e,(min(b,14)/8,min(a,14)/8,0),mode='nearest') if min(a,b)>3 else e;gy=(np.arange(t+2)-.5)/t*b-.5;gx=(np.arange(w+2)-.5)/w*a-.5;Y,X=np.meshgrid(gy,gx,indexing='ij');e=np.stack([nd.map_coordinates(e[...,j],[Y,X],order=1,mode='nearest') for j in range(3)],-1)
    x,y=pos[k];c=alb[y:y+t+2,x:x+w+2];out[y:y+t+2,x:x+w+2]=c*e if m not in EM else c*(1.6 if m!='garden' else 1.)
x=out*float(sys.argv[2]) if len(sys.argv)>2 else out*3.6
im=np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1)**(1/2.2);g=im.mean(-1,keepdims=True);im=np.clip(g+(im-g)*.86,0,1);im=(im*255).astype('u1')
uv=np.concatenate([np.array([[0,0],[1,0],[1,1],[0,1]])*sz[k]+pos[k]+1 for k in range(K)])/[A,A2];lo=V.min(0).astype('f8');sp=V.max(0)-lo;os.makedirs('repas',exist_ok=True)
r=np.zeros(len(V),np.dtype([('p','<u2',3),('x','<u2'),('uv','<u2',2)]));r['p']=np.round((V-lo)/sp*65535);r['uv']=np.round(uv*65535);r.tofile('repas/v.bin');T.astype('<u4').tofile('repas/i.bin')
json.dump({'nom':'Réfectoire des moines','sol':F,'expo':1.5,'aujourdhui':True,'creux':[{'at':[18.98,-8.95,.065],'half':[5.02,2.72,2.17],'lean':[-0.018,0.018]}],'lo':lo.tolist(),'sp':sp.tolist()},open('repas/plan.json','w'),ensure_ascii=False)
O=REPO+'/app/src/color/refectoire-moines';a=Image.fromarray(im);a.save(O+'.jpg',quality=88);a.resize((A//2,A2//2),1).save(O+'-2048.jpg',quality=82)
