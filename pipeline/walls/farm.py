# The farmyard of the abbey, outside its walls, before the west front : barn, stable, wine press, forge, workshop, wash-house, ice-house.
# The story of the abbey names them ; nothing tells where they stood nor what they looked like. An interpretation, every bit of it.
# Axes u (east), v (north), z up.   python3 farm.py <ground.bin> <farz.npy>   farz : the ground further west (see farground.py)
import sys
FZ=__import__('numpy').load(sys.argv[2]);src=open(__file__.replace('farm.py','life.py')).read().split('# ---- the church')[0];exec(src)
near=gz
def gz(u,v):
    x=u*.94552+v*.32556
    return near(u,v) if x>-49.7 else float(FZ[int((v+40)*2),int((u+80)*2)])
def hurdle(p,q):                              # a fence of woven branches, as in life.py
    p,q=np.array(p),np.array(q);n=max(2,int(np.linalg.norm(q-p)/.5));P=[p+(q-p)*i/n for i in range(n+1)]
    for a in P: rod([*a,gz(*a)-.2],[*a,gz(*a)+.95],.024,15,5)
    for a,b in zip(P[:-1],P[1:]):
        for i,h in enumerate(np.arange(.1,.86,.1)): s=.025*(-1)**i;rod([a[0]+s,a[1],gz(*a)+h],[b[0]-s,b[1],gz(*b)+h],.022,20,4)
class Frame:                                  # a building's own axes : x along it, y across, from its middle
    def __init__(s,u,v,a): s.c=np.array([u,v]);s.e=np.array([np.cos(a),np.sin(a)]);s.f=np.array([-s.e[1],s.e[0]]);s.a=a
    def P(s,x,y): return s.c+s.e*x+s.f*y
    def Q(s,x,y,z): return [*s.P(x,y),z]
def low(F,l,w): return min(gz(*F.P(x,y)) for x in np.linspace(-l/2,l/2,7) for y in np.linspace(-w/2,w/2,5))
def high_(F,l,w): return max(gz(*F.P(x,y)) for x in np.linspace(-l/2,l/2,7) for y in np.linspace(-w/2,w/2,5))
def house(F,l,w,zf,eave,ridge,front=(),back=(),left=(),right=(),mat=11,tiles=3,ov=.45,open_=None):
    """zf : its floor ; eave and ridge over it. Openings : (x from the middle, width, bottom, top, arch, kind)."""
    z0=low(F,l,w)-.6;E=zf+eave;R=zf+ridge;top=lambda L:(lambda x:R-(R-E)*abs(x-L/2)/(L/2))
    for a,b,L,H,t in(((-l/2,-w/2),(l/2,-w/2),l,front,None),((l/2,w/2),(-l/2,w/2),l,back,None),((-l/2,w/2),(-l/2,-w/2),w,left,1),((l/2,-w/2),(l/2,w/2),w,right,1)):
        if open_ and (a,b)==((-l/2,-w/2),(l/2,-w/2)):continue
        f=Wall(F.P(*a),F.P(*b),z0,top(L) if t else E,depth=.45,mat=mat)
        for x,wd,b0,b1,ar,k in H: f.hole(L/2+x-wd/2,L/2+x+wd/2,zf+b0,zf+b1,arch=ar,kind=k,frame=.24)
        f.build();f.quoins(False,E);f.quoins(True,E)
    s=(R-E)/(w/2);lo=E-ov*s+.08;r=R+.08;g=l/2+.3
    slab([F.Q(-g,-w/2-ov,lo),F.Q(g,-w/2-ov,lo),F.Q(g,0,r),F.Q(-g,0,r)],.12,tiles);slab([F.Q(g,w/2+ov,lo),F.Q(-g,w/2+ov,lo),F.Q(-g,0,r),F.Q(g,0,r)],.12,tiles)
    for sg in(-1,1): quad([F.Q(-g,sg*.16,r-.05),F.Q(g,sg*.16,r-.05),F.Q(g,0,r+.1),F.Q(-g,0,r+.1)][::-sg],tiles,.45)
    return z0,E,R
def inner(F,l,w,zf,eave,mat=11,t=.45):        # the walls seen from within, for what is open in front
    x,y=l/2-t,w/2-t
    for a,b in(((x,y),(-x,y)),((-x,y),(-x,-w/2)),((x,-w/2),(x,y))): quad([F.Q(*b,zf),F.Q(*a,zf),F.Q(*a,zf+eave),F.Q(*b,zf+eave)],mat,.6)
    quad([F.Q(-x,-w/2,zf),F.Q(x,-w/2,zf),F.Q(x,y,zf),F.Q(-x,y,zf)],23,.6)
    for s in(-1,1): quad([F.Q(s*x,-w/2,zf-.6),F.Q(s*l/2,-w/2,zf-.6),F.Q(s*l/2,-w/2,zf+eave),F.Q(s*x,-w/2,zf+eave)][::s],12,.6)
def post(F,x,y,z,h,r=.13): box(F.Q(x-r,y-r,z),[*(F.e*2*r),0],[*(F.f*2*r),0],h,15);box(F.Q(x-r-.1,y-r-.1,z-.35),[*(F.e*(2*r+.2)),0],[*(F.f*(2*r+.2)),0],.5,12)
def bar(F,x0,x1,y0,y1,z,h,m=15): box(F.Q(x0,y0,z),[*(F.e*(x1-x0)),0],[*(F.f*(y1-y0)),0],h,m)
def brace(F,x,y,z,dx): p=np.array(F.Q(x,y,z));rod(p,np.array(F.Q(x+dx,y,z+abs(dx))),.06,15)
pi=np.pi
# ---- the tithe barn, its great door on the yard, its buttresses
F=Frame(-61.6,12.6,pi/2);l,w=17.,9.;zf=-1.45       # x runs north, the front (y<0) looks east
house(F,l,w,zf,3.7,8.6,front=[(0,3.3,0,3.35,.7,'door'),(-5.6,.16,1.3,2.5,0,'shut'),(5.6,.16,1.3,2.5,0,'shut')],back=[(-5,.16,1.3,2.5,0,'shut'),(0,.16,1.3,2.5,0,'shut'),(5,.16,1.3,2.5,0,'shut')],
      left=[(0,1.1,4.3,5.9,.3,'shut'),(0,.2,1.2,2.4,0,'shut')],right=[(0,1.1,4.3,5.9,.3,'shut'),(-2.6,1.15,0,2.1,.3,'door')])
for x in(-7.6,-3.2,3.2,7.6):
    for s in(-1,1):
        y=s*(w/2);a,b=(x-.4,x+.4);D=.85*s;z0=zf-.9;t=zf+2.5
        P=lambda x,y,z:F.Q(x,y,z);sg=1 if s<0 else -1
        quad([P(a,y+D,z0),P(b,y+D,z0),P(b,y+D,t),P(a,y+D,t)][::sg],11);quad([P(a,y+D,t),P(b,y+D,t),P(b,y,t+.8),P(a,y,t+.8)][::sg],12)
        quad([P(b,y+D,z0),P(b,y,z0),P(b,y,t+.8),P(b,y+D,t)][::sg],11);quad([P(a,y,z0),P(a,y+D,z0),P(a,y+D,t),P(a,y,t+.8)][::sg],11)
# ---- the stable : two doors, a loft for the hay
F=Frame(-54.6,26.6,0.);l,w=11.,6.2;zf=-.55
house(F,l,w,zf,3.0,6.2,front=[(-2.6,1.25,0,2.15,.35,'door'),(2.6,1.25,0,2.15,.35,'door'),(0,.7,1.1,1.8,0,'shut'),(-4.6,.6,1.1,1.8,0,'shut'),(4.6,.6,1.1,1.8,0,'shut')],right=[(0,1.0,3.1,4.5,.3,'shut')],left=[(0,.5,3.4,4.2,0,'shut')])
for x in(-1.35,3.95): u,v=F.P(x,-3.25);rod([u,v,zf+1.2],[u,v-.14,zf+1.2],.02,16)
u,v=F.P(0,-4.2);z=gz(u,v);[bx(u+x,v,z-.1,.12,.5,.35,12) for x in(-1.1,1.1)];bx(u,v,z+.2,2.9,.62,.1,12);[bx(u,v+s*.27,z+.3,2.9,.09,.34,12) for s in(-1,1)];[bx(u+s*1.4,v,z+.3,.09,.6,.34,12) for s in(-1,1)];quad([[u-1.35,v-.24,z+.53],[u+1.35,v-.24,z+.53],[u+1.35,v+.24,z+.53],[u-1.35,v+.24,z+.53]],14)
# ---- the wine press, under a wide roof open on the yard, and the forge beside it
F=Frame(-61.9,-6.3,pi/2);l,w=7.4,7.;zf=-2.1;house(F,l,w,zf,3.1,6.6,open_=1,left=[(1,.5,1.3,2.1,0,'shut')]);inner(F,l,w,zf,3.1)
bar(F,-l/2,l/2,-w/2-.05,-w/2+.25,zf+2.8,.32);[post(F,x,-w/2+.1,zf,2.8) for x in(-.0,)]
u,v=F.P(0,.6);z=zf                            # the press : a stone bed and its spout, a slatted cage, two posts, a beam, a wooden screw and its bars
turn([u,v,z],[(1.35,0),(1.35,.42),(1.22,.42),(1.2,.34),(0,.34)],12,k=20);box([u+1.2,v-.12,z+.28],[.45,0,0],[0,.24,0],.1,12);turn([u+1.85,v,z],[(.34,0),(.4,.3),(.36,.55),(.33,.55),(.33,.45),(0,.45)],15,k=14)
for t in np.arange(26)*2*pi/26: rod([u+.88*np.cos(t),v+.88*np.sin(t),z+.4],[u+.88*np.cos(t),v+.88*np.sin(t),z+1.42],.048,15,5)
for h in(.55,1.25): turn([u,v,z+h],[(.93,0),(.95,.03),(.93,.07)],16,k=20)
turn([u,v,z+1.0],[(.8,0),(0,.02)],29,k=16);turn([u,v,z+1.2],[(.82,0),(.82,.16),(0,.16)],15,k=16)
for s in(-1,1): box([u-.16,v+s*1.55-.16,z],[.32,0,0],[0,.32,0],3.0,15)
box([u-.2,v-1.85,z+2.55],[.4,0,0],[0,3.7,0],.42,15);turn([u,v,z+1.35],[(.13,0),(.13,1.75),(.16,1.75),(.16,1.9),(0,1.9)],15,k=12);[turn([u,v,z+1.5+.12*i],[(.13,0),(.155,.03),(.13,.06)],15,k=12) for i in range(9)]
rod([u-1.1,v-.5,z+1.55],[u+1.1,v+.5,z+1.55],.05,15);[turn([u+a,v+b,z],[(.34,0),(.41,.45),(.34,.9),(.31,.9),(.31,.82),(0,.82)],15,k=12) for a,b in((-2.1,2.4),(-2.1,-2.3),(-1.2,2.6))]
[basket(u+a,v+b,z,.3,.34,29,12) for a,b in((1.9,1.7),(2.2,-1.9))]
F=Frame(-61.9,.55,pi/2);l,w=5.8,6.;zf=-1.95;house(F,l,w,zf,2.8,5.4,open_=1);inner(F,l,w,zf,2.8);bar(F,-l/2,l/2,-w/2-.05,-w/2+.25,zf+2.5,.32);post(F,0,-w/2+.1,zf,2.5)
u,v=F.P(.2,1.9);bx(u,v,zf,1.5,1.9,.8,12);bx(u-.1,v,zf+.8,.9,1.2,.06,23);fire(u,v,zf+.86,1.1);bx(u-.55,v,zf+1.9,1.0,2.0,.25,12)     # the hearth, its hood, its chimney
for s in(-1,1): bx(u-.55,v+s*.85,zf+.8,.9,.2,1.1,12)
quad([[u-.05,v-1.,zf+2.15],[u-.05,v+1.,zf+2.15],[u-.6,v+.45,zf+4.6],[u-.6,v-.45,zf+4.6]],10);bx(u-.85,v,zf+4.0,.85,1.0,3.0,11);bx(u-.85,v,zf+7.,1.0,1.15,.15,12)
turn([u+.5,v+1.5,zf+.7],[(.0,-.6),(.3,-.4),(.34,.1),(.05,.9),(0,.95)],30,(1,-.6,0),10)                                             # its bellows
u,v=F.P(-.6,-.5);turn([u,v,zf],[(.32,0),(.29,.5),(0,.5)],15,k=10);bx(u,v,zf+.5,.3,.2,.12,16);bx(u,v,zf+.62,.62,.2,.13,16);turn([u,v+.1,zf+.69],[(.09,0),(.0,.34)],16,(0,1,0),8);rod([u+.05,v-.1,zf+.78],[u-.35,v-.3,zf+.8],.015,15);bx(u+.03,v-.1,zf+.75,.08,.16,.08,16)
u,v=F.P(1.9,-1.6);turn([u,v,zf],[(.3,0),(.36,.5),(.33,.5),(.33,.4),(0,.4)],15,k=12);wheel([F.P(-2.2,.6)[0],F.P(-2.2,.6)[1],zf+.6],(.25,1,0),.6,10)
# ---- the workshop : a roof on posts, a bench, planks, a wheel being made
F=Frame(-51.2,14.6,pi/2);l,w=7.,4.2;z=max(gz(*F.P(x,y)) for x in(-3,0,3) for y in(-1.8,1.8));zf=z-.05
for x in(-3.2,0,3.2):
    for y in(-1.8,1.8): h=2.3 if y<0 else 3.0;g=gz(*F.P(x,y));post(F,x,y,g,zf+h-g)
for y,h in((-1.8,2.3),(1.8,3.0)): bar(F,-3.5,3.5,y-.12,y+.12,zf+h,.22);[brace(F,x,y,zf+h-.6,d) for x,d in((-3.2,.6),(0,.6),(0,-.6),(3.2,-.6))]
slab([F.Q(-3.8,-2.6,zf+2.52),F.Q(3.8,-2.6,zf+2.52),F.Q(3.8,2.5,zf+3.55),F.Q(-3.8,2.5,zf+3.55)],.12)
u,v=F.P(-1.,0);table(u,v,gz(u,v),2.3,.7,pi/2,.8);bx(u,v+.2,gz(u,v)+.8,.16,1.7,.07,15,.05);bx(u+.2,v-.5,gz(u,v)+.8,.1,.3,.1,15);rod([u-.2,v-.8,gz(u,v)+.82],[u-.2,v-.3,gz(u,v)+.82],.018,15)
u,v=F.P(2.,.2);wheel([u,v,gz(u,v)+.62],(.15,.1,1),.62,10);bx(u,v,gz(u,v),.7,.7,.5,15)
for i in range(9): u,v=F.P(2.4-.02*i,1.2);bx(u-.3*(i%3),v,gz(u,v)+.1+.09*(i//3),.26,3.0,.06,15,.02*(i%2))
# ---- the wash-house : a basin fed by the water of the place, its sloping stones, a roof on posts
F=Frame(-52.0,-2.6,pi/2);l,w=6.4,4.;zf=max(gz(*F.P(x,y)) for x in(-3,0,3) for y in(-2,2))+.02;z0=low(F,8,5)-.5
bar(F,-3.4,3.4,-2.2,2.2,z0,zf-z0,17)
for a,b,c_,d in((-2.6,2.6,-1.45,-1.1),(-2.6,2.6,1.1,1.45),(-2.6,-2.3,-1.1,1.1),(2.3,2.6,-1.1,1.1)): bar(F,a,b,c_,d,zf,.42,12)
for s in(-1,1): q=[F.Q(-2.6,s*1.6,zf+.42),F.Q(2.6,s*1.6,zf+.42),F.Q(2.6,s*1.0,zf+.3),F.Q(-2.6,s*1.0,zf+.3)];quad([[p[0],p[1],p[2]+.1] for p in q][::-s],12);quad([F.Q(-2.6,s*1.6,zf),F.Q(2.6,s*1.6,zf),q[1],q[0]][::-s],12)
quad([F.Q(-2.3,-1.1,zf+.33),F.Q(2.3,-1.1,zf+.33),F.Q(2.3,1.1,zf+.33),F.Q(-2.3,1.1,zf+.33)],14)
for x in(-3.1,0,3.1):
    for y in(-1.95,1.95): post(F,x,y,zf,2.35)
for y in(-1.95,1.95): bar(F,-3.4,3.4,y-.12,y+.12,zf+2.35,.22);[brace(F,x,y,zf+1.75,d) for x,d in((-3.1,.6),(0,.6),(0,-.6),(3.1,-.6))]
for x in(-3.1,0,3.1): bar(F,x-.1,x+.1,-2.1,2.1,zf+2.5,.2);rod(F.Q(x,0,zf+2.6),F.Q(x,0,zf+3.9),.08,15)
slab([F.Q(-3.8,-2.6,zf+2.47),F.Q(3.8,-2.6,zf+2.47),F.Q(3.8,0,zf+4.17),F.Q(-3.8,0,zf+4.17)],.12);slab([F.Q(3.8,2.6,zf+2.47),F.Q(-3.8,2.6,zf+2.47),F.Q(-3.8,0,zf+4.17),F.Q(3.8,0,zf+4.17)],.12)
u,v=F.P(1.2,-1.3);bx(u,v,zf+.5,.4,.7,.08,18,.2);u,v=F.P(-1.4,-1.9);basket(u,v,zf,.3,.24,18,7);u,v=F.P(.3,1.85);bucket(u,v,zf)
# ---- the ice-house : a round pit under a low vault, earth and grass over it, a thatched cap, its passage to the north, away from the sun
u,v=-54.6,-12.4;z=gz(u,v)-.9
turn([u,v,z],[(3.7,-.6),(3.5,.5),(2.95,1.35),(2.35,1.75)],23,k=28,div=.5);turn([u,v,z],[(2.35,1.6),(2.35,2.35)],11,k=28,div=.5);turn([u,v,z],[(2.35,2.3),(2.75,2.2),(2.8,2.3),(1.6,3.3),(.35,4.25),(0,4.35)],20,k=24,div=.5)
F=Frame(u,v+3.1,0.)                           # the passage
f=Wall([u+1.05,v+4.2],[u-1.05,v+4.2],z-.4,z+2.35,depth=.4,mat=12);f.hole(.6,1.5,z+.35,z+2.0,arch=.4,kind='door',frame=.2);f.build()
for s in(-1,1): p=[[u+s*1.05,v+4.2,z-.4],[u+s*1.05,v+2.0,z-.4],[u+s*1.05,v+2.0,z+2.35],[u+s*1.05,v+4.2,z+2.35]];quad(p if s<0 else p[::-1],11)
slab([[u-1.3,v+1.9,z+2.3],[u+0,v+1.9,z+2.95],[u+0,v+4.45,z+2.95],[u-1.3,v+4.45,z+2.3]][::-1],.12);slab([[u,v+1.9,z+2.95],[u+1.3,v+1.9,z+2.3],[u+1.3,v+4.45,z+2.3],[u,v+4.45,z+2.95]],.12);quad([[u+1.05,v+4.2,z+2.3],[u-1.05,v+4.2,z+2.3],[u,v+4.2,z+2.85],[u,v+4.2,z+2.85]],12,.4)
# ---- the wall of the yard, low, and its two pillars on the road to the gate
def low_wall(p,q,h=1.15,t=.42):
    p,q=np.array(p,'f8'),np.array(q,'f8');n=max(1,int(np.linalg.norm(q-p)/1.6));d=(q-p)/np.linalg.norm(q-p);m=np.array([-d[1],d[0]])
    for i in range(n):
        a,b=p+(q-p)*i/n,p+(q-p)*(i+1)/n;za,zb=gz(*a),gz(*b)
        for s in(-1,1): A,B=a+m*s*t/2,b+m*s*t/2;quad([[*A,za-.5],[*B,zb-.5],[*B,zb+h],[*A,za+h]][::-s],11)
        c=t/2+.05;quad([[*(a-m*c),za+h],[*(b-m*c),zb+h],[*b,zb+h+.17],[*a,za+h+.17]],12);quad([[*(b+m*c),zb+h],[*(a+m*c),za+h],[*a,za+h+.17],[*b,zb+h+.17]],12)
    for e,o in((p,-1),(q,1)): z=gz(*e);A,B=e+m*t/2*o*-1,e-m*t/2*o*-1;quad([[*A,z-.5],[*B,z-.5],[*B,z+h],[*A,z+h]],11)
low_wall((-48.4,1.2),(-48.4,-6.2));low_wall((-48.6,22.6),(-48.4,5.2));low_wall((-49.0,-6.2),(-51.2,-9.0))
for v in(1.2,5.2): z=gz(-48.4,v);bx(-48.4,v,z-.4,.62,.62,2.2,12);bx(-48.4,v,z+1.8,.78,.78,.14,12);turn([-48.4,v,z+1.94],[(.2,0),(.24,.18),(.14,.38),(0,.42)],12,k=10)
hurdle((-59.0,24.3),(-59.0,21.6))
# ---- what lies about the yard
u,v,a=-55.2,9.6,.5;z=gz(u,v);e,f=rot(a);c=np.array([u,v,z])
for s in(-1,1): wheel(c+f*s*.78+[0,0,.55],f,.55,10)
rod(c-f*.78+[0,0,.55],c+f*.78+[0,0,.55],.045,15);bx(u,v,z+.66,2.4,1.2,.06,15,a);[bx(*(c+f*s*.6)[:2],z+.72,2.4,.04,.45,15,a) for s in(-1,1)];[rod(c+f*s*.45+e*1.0+[0,0,.68],c+f*s*.4+e*2.7+[0,0,.05],.035,15) for s in(-1,1)]
for i in range(12): x,y=R.uniform(-1.,1.),R.uniform(-.4,.4);p=c+e*x+f*y;turn([p[0],p[1],z+.74+r_(0,.3)],[(.3,0),(.42,.18),(.3,.45),(0,.55)],20,(r_(-.2,.2),r_(-.2,.2),1),9)
for u,v,s in((-56.3,18.2,1.),(-57.0,3.8,.8)): z=gz(u,v);turn([u,v,z-.1],[(1.25*s,0),(1.5*s,.7*s),(1.4*s,1.5*s),(.9*s,2.3*s),(.25*s,2.85*s),(0,2.95*s)],20,k=20,div=.7);rod([u,v,z+2.6*s],[u,v,z+3.4*s],.04,15)
for u,v in((-57.0,13.6),(-56.8,11.9)): sack(u,v,gz(u,v),1.,u)
z=gz(-56.9,21.4)
for j in range(6):
    for i in range(12-(j%2)): rod([-57.3,20.6+.18*i+.09*(j%2),gz(-57.0,21.5)+.08+.15*j],[-56.4,20.6+.18*i+.09*(j%2),gz(-57.0,21.5)+.08+.15*j],r_(.065,.085),15,7)
u,v=-50.4,20.6;z=gz(u,v);turn([u,v,z-.2],[(1.5,0),(1.2,.45),(.6,.75),(0,.85)],23,k=16,div=.6)
save('farm.npz')
