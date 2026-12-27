# The west range of the abbey, pulled down in the 19th century, as it may have stood : axes u (east), v (north), z up.
# Outside, its front ; inside, on the ground floor, the four rooms of the plan of the parts pulled down : store-room, guest house, way in, kitchen.
from kit import *
t=.0235;G=-2.75;EA=7.5;RI=10.3
uw=lambda v:-30.0-t*(v+11);ue=lambda v:-22.0-t*(v+1.5) if v>-2.4 else -21.25-t*(v+4)
vn,vs=29.2,-14.9;W0=lambda v:(uw(v),v)
# west front, from north (left) to south
w=Wall(W0(vn),W0(-11.),G,EA);X=lambda v:(vn-v)*np.hypot(1,t)
def win(wl,x,z,wd,ht,**k): wl.hole(x-wd/2,x+wd/2,z,z+ht,**k)
for v in(26.2,23.8,19.6,13.9,11.2): win(w,X(v),-.75,.22,1.15,kind='window',frame=.2)            # slits of the cellar
for v in(25.2,18.7,12.4): win(w,X(v),2.35,.62,1.25,kind='window',frame=.2)
for v in(5.7,2.5): win(w,X(v),-.9,.95,1.45,mull=(2,2),frame=.22);win(w,X(v),2.2,1.15,1.75,mull=(2,2),frame=.24,hood=True)
w.hole(X(-2.95)-1.3,X(-2.95)+1.3,-2.45,.95,arch=1.3,kind='open',frame=.42,depth=1.1)
win(w,X(-8.5),-.8,.7,1.1,mull=(1,2),frame=.2);win(w,X(-8.5),2.3,.95,1.55,mull=(2,2),frame=.22)
w.build();w.quoins(False,EA)
# buttresses, where the plan of 1978 has them : one between the bays, two on either side of the gate
for v in(28.2,21.9,15.8,8.8,-.55,-5.45):
    x,b,D,h=X(v),.85,1.15,5.2;x=max(x,b)
    f=Wall(w.P(x-b,0,D)[:2],w.P(x+b,0,D)[:2],G,h-.75);f.build();f.quoins(False,h-.8);f.quoins(True,h-.8)
    for sg in(-1,1):
        p=[w.P(x+sg*b,G,0),w.P(x+sg*b,G,D),w.P(x+sg*b,h-.75,D),w.P(x+sg*b,h,0)];quad(p if sg<0 else p[::-1],11)
    quad([w.P(x-b-.06,h-.79,D+.08),w.P(x+b+.06,h-.79,D+.08),w.P(x+b+.06,h+.05,0),w.P(x-b-.06,h+.05,0)],12);quad([w.P(x-b-.06,h-.9,D+.08),w.P(x+b+.06,h-.9,D+.08),w.P(x+b+.06,h-.79,D+.08),w.P(x-b-.06,h-.79,D+.08)],12)
# the small lookout on corbels, over the gate
x=X(-2.95)
for i in range(4):
    c=x-.95+i*.633
    for j in range(3): w.B(c-.11,c+.11,2.55+.24*j,2.79+.24*j,.22*(j+1),0,12)
br=[(x-1.15,0),(x-1.15,.72),(x+1.15,.72),(x+1.15,0)]
f=Wall(w.P(x-1.15,0,.72)[:2],w.P(x+1.15,0,.72)[:2],3.27,5.3,depth=.25)
for q in(.55,1.75): f.hole(q-.06,q+.06,3.85,4.65,kind='shut',frame=.12)
f.build()
for a,b in((br[0],br[1]),(br[2],br[3])): quad([w.P(a[0],3.27,a[1]),w.P(b[0],3.27,b[1]),w.P(b[0],5.3 if b[1] else 5.75,b[1]),w.P(a[0],5.3 if a[1] else 5.75,a[1])],11)
quad([w.P(x+1.15,3.27,0),w.P(x+1.15,3.27,.72),w.P(x-1.15,3.27,.72),w.P(x-1.15,3.27,0)][::-1],12)
quad([w.P(x-1.3,5.25,.9),w.P(x+1.3,5.25,.9),w.P(x+1.3,5.85,0),w.P(x-1.3,5.85,0)],3);quad([w.P(x-1.3,5.17,.9),w.P(x+1.3,5.17,.9),w.P(x+1.3,5.25,.9),w.P(x-1.3,5.25,.9)],3)
# north gable : the windows of the print of 1843
e0=(ue(vn)-.6,vn);n=np.subtract(W0(vn),e0);ln=np.hypot(*n);mid=ln/2
gn=Wall(e0,W0(vn),G,lambda x:RI-(RI-EA)*abs(x-mid)/mid,depth=.5);win(gn,mid+.35,1.15,1.05,1.9,mull=(2,2),frame=.24,hood=True);win(gn,mid+.15,4.35,.95,1.15,mull=(2,1),frame=.2);win(gn,mid-1.6,-.7,.2,1.0,frame=.18)
gn.build();gn.quoins(True,EA)
# south wall, over the hatch where bread was handed out
r=lambda v:(uw(v)+ue(v))/2;PI=lambda u:RI-(RI-EA)*abs(u-r(vs))/((ue(vs)-uw(vs))/2)
a=(-27.3,vs);b=(-21.05,vs);so=Wall(a,b,G,lambda x:PI(-27.3+x)-.02,depth=.5)
so.hole(1.45,1.9,-1.95,-1.2,kind='shut',frame=.24);win(so,3.7,-.35,.32,1.1,frame=.2);win(so,2.9,2.4,.95,1.5,mull=(2,2),frame=.22);win(so,1.75,7.0,.6,.95,mull=(1,2),frame=.18);so.build();so.quoins(True,EA)
for i in range(8): u0,u1=-29.6+i*.2875,-29.6+(i+1)*.2875;quad([[u0,vs,5.6],[u1,vs,5.6],[u1,vs,PI(u1)-.02],[u0,vs,PI(u0)-.02]],11,.4)   # the gable behind the tower
box([-24.35,vs-.12,8.2],[1.35,0,0],[0,.95,0],3.0,11);box([-24.43,vs-.2,11.2],[1.51,0,0],[0,1.11,0],.16,12);box([-24.2,vs+.05,11.36],[1.05,0,0],[0,.6,0],.28,12)
# ---- The ground floor, from the plan : walls, doors and hearth are where it has them ; heights, floors and furniture are supposed.
zc=1.45;T=.95;vp,vq=-.75,-5.0                  # ceiling ; how thick the front is ; the two walls of the way in
wi=lambda v:uw(v)+T;ei=lambda v:min(ue(v)-.14,-21.27) if v<-5.01 else -22.0-t*(v+1.5)-.14   # in front of the refectory's own wall, at -21.2
STORE,GUEST,WAY,KITCHEN=(9.25,28.25,-2.0),(-.05,8.45,-2.12),(vq,vp,-2.18),(-13.6,-5.7,-2.3)     # from, to, floor
HEAR=(3.75,5.85)                              # the hearth, where the wall still carries the marks of its hood
def front(v0,v1,z0,holes,mat):                # the inner face of the front, its embrasures ; holes : (v, width, bottom, height)
    f=Wall((wi(v0),v0),(wi(v1),v1),z0,zc,depth=.02,mat=mat);Y=lambda v:(v-v0)*np.hypot(1,t)
    for v,wd,z,ht in holes:
        a,b=Y(v)-wd/2,Y(v)+wd/2;g=.28;f.h.append((a-g,b+g,z-.25,min(z+ht+.12,zc-.02),0.));splay(f,a-g,b+g,z-.25,min(z+ht+.12,zc-.02),(a,b,z,z+ht),0,T-.44,mat)
    f.build();return f
def floor(v0,v1,z,mat,west=0.):               # west : how far it goes out under the gate
    quad([[wi(v0)-west,v0,z],[ei(v0),v0,z],[ei(v1),v1,z],[wi(v1)-west,v1,z]],mat,.5)
def ceiling(v0,v1,beams):
    k=max(1,int((v1-v0)/4))
    for i in range(k): a,b=v0+(v1-v0)*i/k,v0+(v1-v0)*(i+1)/k;quad([[wi(a),a,zc],[wi(b),b,zc],[ei(b),b,zc],[ei(a),a,zc]],15,.5)
    for v in beams: box([wi(v)-.02,v-.09,zc-.2],[ei(v)-wi(v)+.04,0,0],[0,.18,0],.2,15,.5)
def cross(v,z0,north,holes=(),mat=11,kind='open',u0=None,u1=None): # a wall across the range, seen from the south (north=False) or from the north
    a,b=(u0 or wi(v),v),(u1 or ei(v),v);f=Wall(*((b,a) if north else (a,b)),z0,zc,depth=.02,mat=mat)
    for u,wd,h,D in holes:
        x=abs(u-f.a[0]);f.hole(x-wd/2,x+wd/2,z0,h,arch=.0 if D<.1 else wd/2*.6,kind=kind,frame=.2,depth=D) if D else f.h.append((x-wd/2,x+wd/2,z0,h,wd/2*.6))
    f.build();return f
def back(v0,v1,z0,holes,mat):                 # today's wall, on the cloister's side, seen from the rooms
    f=Wall((ei(v1),v1),(ei(v0),v0),z0,zc,depth=.14,mat=mat)
    for a,b,h,ar in holes: f.hole(v1-b,v1-a,z0,h,arch=ar,kind='open',frame=.2)
    f.build();return f
# the store-room : a row of posts, casks along the walls, no way to the guest house
v0,v1,z=STORE;front(v0,v1,z,[(v,.22,-.75,1.15) for v in(26.2,23.8,19.6,13.9,11.2)],11);floor(v0,v1,z,17)
cross(v0,z,True);nw=Wall((wi(v1),v1),(ei(v1),v1),z,zc,mat=11);x=(e0[0]-(mid-1.6))-wi(v1);nw.h.append((x-.38,x+.38,-.95,.42,0.));splay(nw,x-.38,x+.38,-.95,.42,(x-.1,x+.1,-.7,.3),0,.5,11);nw.build()
back(v0,v1,z,[(19.85,21.2,.8,.12)],11);ceiling(v0,v1,np.arange(v0+.45,v1,.8))
um=lambda v:(wi(v)+ei(v))/2
quad([[um(v0)-.14,v0,zc-.2],[um(v0)-.14,v1,zc-.2],[um(v0)-.14,v1,zc-.5],[um(v0)-.14,v0,zc-.5]],15,.5);
for i in range(5): a,b=v0+(v1-v0)*i/5,v0+(v1-v0)*(i+1)/5;box([um(a)-.14,a,zc-.5],[.28,0,0],[um(b)-um(a),b-a,0],.3,15,.5)
for v in np.linspace(v0,v1,6)[1:-1]:
    box([um(v)-.14,v-.14,z+.3],[.28,0,0],[0,.28,0],zc-.5-z-.3,15,.5);box([um(v)-.24,v-.24,z],[.48,0,0],[0,.48,0],.3,12)
    for s in(-1,1):
        p=np.array([um(v)-.09,v+s*.14,z+2.0]);e=np.array([0,s*.75,.7]);quad([p,p+[.18,0,0],p+[.18,0,0]+e,p+e] if s<0 else [p+[.18,0,0],p,p+e,p+[.18,0,0]+e],15)
        for d in(0,.18): quad([p+[d,0,0],p+[d,0,0]+e,p+[d,0,.2]+e,p+[d,0,.25]],15)
def cask(u,v,z,r=.42,l=1.05,along=(1,0,0)):   # lying on two beams, its iron hoops
    a=np.array(along,'f8');c=np.array([u,v,z+r+.14]);f=lambda h:r*(1-.28*(2*h/l)**2);hs=np.linspace(-l/2,l/2,7);turn(c,[(0,-l/2+.05),(f(-l/2)*.9,-l/2+.05)]+[(f(h),h) for h in hs]+[(f(l/2)*.9,l/2-.05),(0,l/2-.05)],15,a,14)
    for h in(-.44,-.3,.3,.44): turn(c,[(f(h*l)+.012,h*l-.03),(f(h*l)+.012,h*l+.03)],16,a,14)
    s=np.array([a[1],-a[0],0])
    for h in(-.32,.32): q=c+a*h*l;box([*(q-s*.45-a*.05)[:2],z],a*.1,-s*-.9 if np.cross(a,s)[2]>0 else s*.9,.16,15)
for v in(27.3,26.2,25.1,24.0,22.9): cask(wi(v)+.75,v,z)
for v in(17.9,16.8,15.7): cask(ei(v)-.75,v,z)
for u,v in((-24.6,10.1),(-23.6,10.0),(-24.2,10.9),(-28.9,10.2)): turn([u,v,z],[(.34,0),(.41,.45),(.34,.9),(.31,.9),(.31,.82),(0,.82)],15,k=12);[turn([u,v,z],[(r+.012,h),(r+.012,h+.05)],16,k=12) for r,h in((.365,.12),(.365,.72))]
def chest(o,e,f,h): box(o,e,f,h,15);o,e,f=[np.array(x,'f8') for x in(o,e,f)];box(o-(e+f)*.02+[0,0,h],e*1.04,f*1.04,.06,15);[box(o+e*s-f*.01,e*.04,f*1.02,h+.005,16) for s in(.2,.76)]
chest([wi(13)+.1,12.3,z],[.6,0,0],[0,1.3,0],.55);chest([ei(13)-.7,12.8,z],[.6,0,0],[0,1.2,0],.55)
# the guest house, its hearth against the cloister
v0,v1,z=GUEST;front(v0,v1,z,[(5.7,.95,-.9,1.45),(2.5,.95,-.9,1.45)],10);floor(v0,v1,z,13);cross(v1,z,False,mat=10);cross(v0,z,True,[(-26.2,1.15,.2,.7)],10)
back(v0,v1,z,[],10);ceiling(v0,v1,np.arange(v0+.5,v1,.85))
h0,h1=HEAR;e=lambda v:ei(v)
for v in(h0,h1-.3): box([e(v)-.75,v,z],[.75,0,0],[0,.3,0],1.45,12);box([e(v)-.95,v-.03,z+1.45],[.95,0,0],[0,.36,0],.22,12)
box([e(h0)-.98,h0-.06,z+1.67],[.98,0,0],[0,h1-h0+.12,0],.3,12);box([e(h0)-1.2,h0-.1,z],[1.2,0,0],[0,h1-h0+.2,0],.08,12)
a,b,c_,d=[e(h0)-.95,h0-.02,z+1.97],[e(h0)-.95,h1+.02,z+1.97],[e(h1)-.4,h1-.3,zc],[e(h0)-.4,h0+.3,zc];w0,w1=[e(h0),h0-.02,z+1.97],[e(h1),h1+.02,z+1.97];x0,x1=[e(h0),h0+.3,zc],[e(h1),h1-.3,zc]
quad([b,a,d,c_],10);quad([a,w0,x0,d],10);quad([w1,b,c_,x1],10)
for i,(du,dv,l) in enumerate(((-.62,.45,1.1),(-.45,.5,1.0),(-.53,.42,1.15))): turn([e(h0)+du,h0+dv,z+.2+(.13 if i==2 else 0)],[(0,0),(.075,0),(.07,l),(0,l)],15,(0.05*(i-1),1,0),8)
box([-26.6,2.7,z+.72],[.85,0,0],[0,2.6,0],.07,15)       # table and benches
for v in(2.95,4.9): box([-26.45,v,z],[.55,0,0],[0,.12,0],.72,15)
for u in(-27.2,-25.4):
    box([u,2.8,z+.42],[.32,0,0],[0,2.4,0],.06,15);[box([u+.03,v,z],[.26,0,0],[0,.08,0],.42,15) for v in(3.0,4.9)]
turn([-26.2,3.6,z+.79],[(.06,0),(.09,.08),(.07,.16),(.045,.2)],16,k=10)
for v in(6.35,):
    for u in(wi(7)+.12,wi(7)+2.6):                     # two beds, their straw and their sheet
        box([u,v,z+.2],[1.95,0,0],[0,1.05,0],.25,15);box([u+.05,v+.05,z+.45],[1.85,0,0],[0,.95,0],.14,10);box([u+.08,v+.12,z+.59],[.35,0,0],[0,.8,0],.1,10)
        for du,dv in((0,0),(1.87,0),(0,.97),(1.87,.97)): box([u+du,v+dv,z],[.08,0,0],[0,.08,0],.95,15)
chest([ei(.5)-.65,.6,z],[.55,0,0],[0,1.3,0],.52)
# the way in : from the gate to the cloister, a door on each side
v0,v1,z=WAY;floor(v0,v1,z,17,west=T+.1);cross(v1,z,False,[(-26.2,1.15,.2,.7)],11);cross(v0,z,True,[(-26.2,1.15,.2,.7)],11);back(v0,v1,z,[(-3.2,-1.8,.15,0.)],11);ceiling(v0,v1,np.arange(v0+.4,v1,.75))
ip=Wall((wi(v0),v0),(wi(v1),v1),G,zc,depth=.05);c=-2.95-v0;ip.h.append((c-1.3,c+1.3,-2.45,.95,1.3));ip.build()
for s in(vq+.12,vp-.47): box([-24.9,s,z+.42],[2.1,0,0],[0,.35,0],.07,15);[box([u,s+.04,z],[.1,0,0],[0,.27,0],.42,15) for u in(-24.7,-23.1)]
for a,b in((vp,GUEST[0]),(KITCHEN[1],vq)): box([-26.85,a-.05,G],[1.3,0,0],[0,b-a+.1,0],-2.14-G,12)       # thresholds
box([ei(20.5)-.35,19.85,STORE[2]-.3],[1.5,0,0],[0,1.35,0],.47,12);box([ei(-2.5)-.1,-3.2,G],[1.1,0,0],[0,1.4,0],-1.95-G,12)
# the kitchen : the hatch where bread was handed out, the one to the refectory, the passage to the abbot's tower
v0,v1,z=KITCHEN;front(-10.0,v1,z,[(-8.5,.7,-.8,1.1)],11);u0=wi(-10.);us=-27.9
quad([[u0,-10.0,z],[us,v0,z],[ei(v0),v0,z],[ei(v1),v1,z]],17,.5);quad([[wi(v1),v1,z],[u0,-10.0,z],[ei(v1),v1,z],[ei(v1),v1,z]],17,.5)
quad([[u0,-10.0,zc],[wi(v1),v1,zc],[ei(v1),v1,zc],[ei(-10.),-10.,zc]],15,.5);quad([[us,v0,zc],[u0,-10.0,zc],[ei(-10.),-10.,zc],[ei(v0),v0,zc]],15,.5)
for v in np.arange(v0+.5,v1,.8): l=u0+(us-u0)*max(0,(-10.-v)/3.6) if v<-10 else wi(v);box([l-.02,v-.09,zc-.2],[ei(v)-l+.04,0,0],[0,.18,0],.2,15,.5)
cross(v1,z,False,[(-26.2,1.15,.2,.7)],11)
ks=Wall((ei(v0),v0),(us,v0),z,zc,mat=11);x=lambda u:ei(v0)-u
for u,wd,zb,ht in((-25.625,.45,-1.95,.75),(-23.6,.32,-.35,1.1)): g=.3;ks.h.append((x(u)-wd/2-g,x(u)+wd/2+g,max(zb-.2,z),zb+ht+.15,0.));splay(ks,x(u)-wd/2-g,x(u)+wd/2+g,max(zb-.2,z),zb+ht+.15,(x(u)-wd/2,x(u)+wd/2,zb,zb+ht),0,.85,11)
ks.build();tw=Wall((us,v0),(u0,-10.0),z,zc,depth=.45,mat=11);tw.hole(tw.L/2-.48,tw.L/2+.48,z,-.25,arch=.4,kind='door',frame=.22);tw.build()
kb=Wall((ei(v1),v1),(ei(v0),v0),z,zc,depth=.3,mat=11);kb.hole(v1+8.4,v1+9.4,-1.2,-.28,kind='open',frame=.16,depth=.08);kb.build()   # the hatch goes through : see chaire.py
box([wi(-8)+.02,-9.8,z],[.75,0,0],[0,2.6,0],.85,12)     # a stone bench for the embers and the pots, under the window
for v,r in((-9.3,.2),(-8.6,.26),(-7.8,.17)): turn([wi(-8)+.42,v,z+.87],[(r*.6,0),(r,r*.5),(r,r*.9),(r*.8,r*1.2),(r*.72,r*1.2),(r*.8,r*.8),(0,r*.5)],16,k=12)
box([-25.9,-10.6,z+.76],[1.0,0,0],[0,2.9,0],.09,15);[box([-25.8+du,v,z],[.14,0,0],[0,.14,0],.76,15) for du in(0,.66) for v in(-10.4,-8.05)]
for u,v,r in((-25.5,-10.0,.17),(-25.2,-9.2,.13),(-25.6,-8.5,.15)): turn([u,v,z+.85],[(r*.5,0),(r,r*.7),(r*.95,r*.75),(0,r*.2)],15,k=12)
for i,zz in enumerate((-.75,-.3,.15)): box([ei(-7)-.36,-7.4,zz],[.34,0,0],[0,1.5,0],.045,15);[turn([ei(-7)-.2,-7.2+.28*j,zz+.045],[(.05,0),(.085,.09),(.05,.17),(.06,.2)] if (i+j)%3 else [(.04,0),(.12,.06),(0,.03)],13,k=10) for j in range(5)]
turn([-28.2,-6.3,z],[(.3,0),(.36,.35),(.33,.75),(.3,.75),(.3,.7),(0,.7)],15,k=12);cask(-22.4,-12.6,z,along=(1,0,0))
# above today's wall on the cloister's side, and its chimney
for v0,v1 in((vn,-2.4),(-2.4,vs)):
    A,B=(ue(v1+.001 if v1<-3 else v1+.001),v1),(ue(v0-.001),v0);quad([[*A,5.9],[*B,5.9],[*B,EA],[*A,EA]],11)
box([-22.75,3.9,6.3],[.95,0,0],[0,1.75,0],4.6,11);box([-22.83,3.82,10.9],[1.11,0,0],[0,1.91,0],.16,12);box([-22.6,4.05,11.06],[.65,0,0],[0,1.45,0],.3,12)
# roof : two slopes, a gable at each end, as on a drawing made for this project
ov=.42;ex=.14;r=lambda v:(uw(v)+ue(v))/2;sl=(RI-EA)/((ue(0)-uw(0))/2);lo=EA-ov*sl+.1;R=RI+.1;hip=vs-ov
Wn,Ws=[uw(vn)-ov,vn+ex,lo],[uw(vs)-ov,vs-ov,lo];En,Es=[ue(vn)+.1,vn+ex,EA+.06],[ue(vs)+.1,vs-ov,lo+.12];Rn,Rs=[r(vn),vn+ex,R],[r(hip),hip,R]
def slope(p,q,p2,q2,k=60,m=6):                # strips, for the tower to be cut out neatly
    p,q,p2,q2=[np.array(x,'f8') for x in(p,q,p2,q2)]
    for i in range(k):
        s0,s1=i/k,(i+1)/k;quad([p+(q-p)*s0,p+(q-p)*s1,p2+(q2-p2)*s1,p2+(q2-p2)*s0],3,.45)
slope(Wn,Ws,Rn,Rs,70);slope(Es,En,Rs,Rn,70)
D=np.array([0,0,-.09])
for p,q in((Wn,Ws),(Ws,Rs),(Rs,Es),(En,Rn),(Rn,Wn)): p,q=np.array(p),np.array(q);quad([p+D,q+D,q,p],3)
for p,q in((Wn,Ws),):                         # rafters' ends and the underside
    p,q=np.array(p),np.array(q);i=np.array([ov+.05,0,sl*ov]) if p is not q and abs(p[1]-q[1])>9 else np.array([0,ov+.05,sl*ov]);quad([q+D,p+D,p+D+i,q+D+i],15)
for a,b in((Rn,Rs),):          # ridge tiles
    a,b=np.array(a),np.array(b);d=b-a;s=np.cross(d,[0,0,1]);s*=.13/np.linalg.norm(s);u=np.array([0,0,.1])
    quad([a+s-u*.3,b+s-u*.3,b+u,a+u],3,.45);quad([b-s-u*.3,a-s-u*.3,a+u,b+u],3,.45)
# less the abbot's tower, and what is left of its stairs
def cull(q,c): rr=np.hypot(q[...,0]+31.4,q[...,1]+16.5).max(1);return (rr>4.35)&~((c[:,0]<-28.95)&(c[:,1]<-11.05)&(c[:,2]<5.6))
save('west.npz',cull)
