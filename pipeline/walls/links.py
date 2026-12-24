# What joins the rebuilt buildings together, as it may have stood : axes u (east), v (north), z up.
#   corner : the end of the west gallery and that of the north gallery, where a kitchen was built later (yellow on the plan
#            of the parts pulled down) ; the arcades follow the measures of the bays still standing
#   south  : the roof of the monks' room (Saint-Benoit), carried on from that of the refectory, and the slope it meets
#   belfry : the floor of the bell chamber, its bell and the frame that carries it
from kit import *
# ---- the corner
S0,S1=22.95,29.42;UA,H=-17.02,.28;F0,F1=-1.82,1.38;NV,NH=25.38,.33     # from the last column standing to the church ; the two arcades and their half width ; floors
lean=lambda v:-.0235*(v-22.3);top=lambda u,v:-.4273*u-.0154*v-2.534;wall=lambda v:-21.44-.0235*(v-22.95)
def shaft(u,v,z0=-1.2,z1=.42):
    for s in(-1,1):
        c=[u+(s*.145 if AX else 0),v+(0 if AX else s*.145),0];turn([c[0],c[1],z0],[(.14,0),(.14,.06),(.115,.1),(.125,.15),(.088,.2)],12,k=12);turn([c[0],c[1],z0+.2],[(.085,0),(.082,z1-.36-z0-.2)],12,k=12)
        turn([c[0],c[1],z1-.36],[(.1,0),(.1,.03),(.085,.05),(.13,.24)],12,k=12)
    a,b=((.3,.17) if AX else (.17,.3));box([u-a,v-b,z1-.12],[2*a,0,0],[0,2*b,0],.12,12);box([u-a-.02,v-b-.02,z0-.04],[2*a+.04,0,0],[0,2*b+.04,0],.05,12)
def arcade(f,arches,zt,half,cap):             # both faces of a wall over its arches, from (left, right) ; f(x, o) gives the place, o across
    zs=.42;xs=sorted({0.,cap}|{x for a,b in arches for x in np.linspace(a,b,17)});ar=lambda x:next((zs+min((b-a)/2,.36)*np.sqrt(max(0,1-((x-(a+b)/2)/((b-a)/2))**2)) for a,b in arches if a-1e-9<=x<=b+1e-9),None)
    for l,r in zip(xs[:-1],xs[1:]):
        inn=any(a<(l+r)/2<b for a,b in arches);zl,zr=(ar(l),ar(r)) if inn else (zs if any(abs(l-b)<1e-6 or abs(l-a)<1e-6 for a,b in arches) and any(abs(r-b)<1e-6 or abs(r-a)<1e-6 for a,b in arches) else -2.3,)*2
        P=lambda x,z,o:[*f(x,o),z]
        quad([P(l,zl,half),P(r,zr,half),P(r,zt,half),P(l,zt,half)],12);quad([P(r,zr,-half),P(l,zl,-half),P(l,zt,-half),P(r,zt,-half)],12)
        if inn: quad([P(l,zl,-half),P(r,zr,-half),P(r,zr,half),P(l,zl,half)][::-1],12,.3)
        elif zl>-2: quad([P(l,zl,half),P(l,zl,-half),P(r,zr,-half),P(r,zr,half)],12)
# the last two bays of the west gallery, seen from the garth : x runs north
AX=True;w=lambda x,o:(UA+o,S0+x);arcade(w,[(.06,.97),(1.13,2.1)],2.3,H,2.1);shaft(UA,S0+1.05);shaft(UA,S0+2.02)
box([UA-.4,S0-.02,-2.3],[.8,0,0],[0,2.13,0],1.1,12);box([UA-H-.04,S0-.02,2.3],[2*H+.08,0,0],[0,2.12,0],.09,12)
# the last two bays of the north gallery, seen from the garth : x runs east
AX=False;u0,u1=UA+H,-15.1;n=lambda x,o:(u0+x,NV-o);L=u1-u0;arcade(n,[(.1,L/2-.09),(L/2+.09,L-.02)],1.75,NH,L);shaft(u0+L/2,NV);shaft(u0+.12,NV)
box([u0,NV-.42,-2.3],[L,0,0],[0,.84,0],1.1,12)
# the corner itself : a wide arch from one gallery to the other, under the end of the upper gallery, that a wall closes over the roof of the lower one
a,b=NV-NH,S1;ln=b-a;zt=top(UA,27)-.16
f=Wall((UA+H,a),(UA+H,b),-2.3,zt,depth=2*H,mat=12);f.hole(.66,ln-.25,F0,.92,arch=.85,kind='open',frame=.24);f.build()
g=Wall((UA-H,b),(UA-H,a),-2.3,zt,depth=1e-3,mat=12);g.hole(.25,ln-.66,F0,.92,arch=.85,kind='open',frame=.24);g.build()
quad([[UA-H,a,2.3],[UA+H,a,2.3],[UA+H,a,zt],[UA-H,a,zt]],12);quad([[UA-H,a,-2.3],[UA+H,a,-2.3],[UA+H,a,.42],[UA-H,a,.42]],12)
# floors, joists, the walls of the range, the church and the upper rooms
quad([[wall(S0),S0,F0],[UA,S0,F0],[UA,S1,F0],[wall(S1),S1,F0]],17,.5);quad([[UA,a,F0],[u1+.3,a,F0],[u1+.3,S1,F0],[UA,S1,F0]],17,.5)
box([wall(S0)-.05,S0,F1-.05],[UA-H-wall(S0)+.05,0,0],[0,S1-S0,0],.05,15)
for v in np.arange(S0+.25,S1,.62): box([wall(S0)-.05,v,F1-.2],[UA-H-wall(S0)+.08,0,0],[0,.13,0],.15,15)
Wall((wall(S0),S0),(wall(S1),S1),-2.3,F1,mat=12).build()
Wall((wall(S1),S1),(-14.9,S1),-2.3,F1,mat=11).build();Wall((UA+H,S1),(-14.9,S1),F1,4.35,mat=11).build();Wall((-22.7,S1),(UA-H,S1),F1,lambda x:top(-22.7+x,S1)-.1,mat=11).build()
r=Wall((-18.47,S0-.3),(-18.47,S1),F1,top(-18.47,26)-.16,depth=.14,mat=12);r.hole(1.7,2.65,F1,3.4,kind='door',frame=.12);r.hole(4.5,5.2,2.3,3.35,mull=(2,2),frame=.12);r.build()
box([-17.2,S0+1.15,F1],[.18,0,0],[0,.18,0],2.62,15);box([-17.22,22.2,3.9],[.2,0,0],[0,S1-22.2,0],.18,15)
# the roof of the west gallery, up to the church, over that of the north gallery
def slab(P,e=.1,m=3,div=.45):                 # a roof : four corners anticlockwise from above, its boards underneath
    P=[np.array(p,'f8') for p in P];d=np.array([0,0,-e]);quad(P,m,div);quad([p+d for p in P[::-1]],15,div)
    for p,q in zip(P,P[1:]+P[:1]): quad([p+d,q+d,q,p],m,div)
R0=22.32;tp=lambda v:-22.5-.0235*(v-R0);ev=lambda v:-16.2+lean(v);z=lambda u,v:top(u,v)+.05
slab([[tp(R0),R0,z(tp(R0),R0)],[ev(R0),R0,z(ev(R0),R0)],[ev(S1),S1,z(ev(S1),S1)],[tp(S1),S1,z(tp(S1),S1)]])
for v in np.arange(R0+.3,S1,.55): p,q=np.array([tp(v),v,z(tp(v),v)-.1]),np.array([ev(v)-.1,v,z(ev(v)-.1,v)-.1]);h=np.array([0,0,-.12]);w_=np.array([0,.09,0]);quad([p+h,p+h+w_,q+h+w_,q+h],15);quad([p+h,q+h,q,p],15);quad([q+h+w_,p+h+w_,p+w_,q+w_],15)
nz=lambda v:.58744*v-13.0469+.05
slab([[-15.12,24.65,nz(24.65)],[-15.12,29.4,nz(29.4)],[UA+H-.05,29.4,nz(29.4)],[UA+H-.05,24.65,nz(24.65)]])
for u in np.arange(UA+H+.1,-15.2,.55): h=.12;quad([[u,24.8,nz(24.8)-.1-h],[u+.09,24.8,nz(24.8)-.1-h],[u+.09,29.4,nz(29.4)-.1-h],[u,29.4,nz(29.4)-.1-h]][::-1],15);[quad([[u+d,24.8,nz(24.8)-.1-h],[u+d,29.4,nz(29.4)-.1-h],[u+d,29.4,nz(29.4)-.1],[u+d,24.8,nz(24.8)-.1]],15) for d in(0,.09)]
save('corner.npz')
# ---- the monks' room under the same roof as the refectory
A,B=4.3,13.1;sz=lambda v:.52060*v+14.4826;nz=lambda v:-.51079*v+4.8608;rv=(4.8608-14.4826)/(.52060+.51079);rz=sz(rv);ex=.28
sv,nv=-14.42,-2.86                            # eaves
slab([[A,sv,sz(sv)],[B+ex,sv,sz(sv)],[B+ex,rv,rz],[A,rv,rz]]);slab([[B+ex,nv,nz(nv)],[A,nv,nz(nv)],[A,rv,rz],[B+ex,rv,rz]])
for s in(-1,1): quad([[A,rv,rz+.12],[B+ex,rv,rz+.12],[B+ex,rv+s*.14,rz-.02],[A,rv+s*.14,rz-.02]][::-s],3,.45)
so=[(A,-13.9),(9.,-13.83),(12.2,-13.62),(B,-13.62)];no=[(B,-3.2),(A,-3.42)]
for k,(p,q) in enumerate(zip(so[:-1],so[1:])): Wall(p,q,4.55,sz(p[1])-.12).build()
for p,q in zip(no[:-1],no[1:]): Wall(p,q,4.55,nz(p[1])-.12).build()
ga=Wall((B,-13.62),(B,-3.2),4.2,lambda x:min(sz(x-13.62),nz(x-13.62))-.1);ga.build();ga.quoins(False,7.2,4.9)
box([A,-14.02,sz(-13.9)-.42],[B-A,0,0],[0,.16,0],.17,12);box([A,-3.4,nz(-3.4)-.42],[B-A,0,0],[0,.16,0],.17,12)
# and the slope of the east range that it meets, clean
ez=lambda u,v:.4178*u+.029*v+.2424;slab([[B,-13.62,ez(B,-13.62)],[17.7,-13.62,ez(17.7,-13.62)],[17.7,-2.6,ez(17.7,-2.6)],[B,-2.6,ez(B,-2.6)]][::1])
Wall((B,-13.6),(15.3,-13.6),4.5,lambda x:ez(B+x,-13.6)-.1).build()
save('south.npz')
# ---- the bell chamber
c=np.array([16.8,35.62]);zf=20.43;k=8;ap=4.12
ring=[c+ap/np.cos(np.pi/k)*np.array([np.cos(np.pi/k*(2*i+1)),np.sin(np.pi/k*(2*i+1))]) for i in range(k)]
for y in np.arange(-ap,ap,.24):                # boards, running east
    m=y+.12;w_=lambda y:min(ap,ap*np.sqrt(2)-abs(y));quad([[c[0]-w_(m),c[1]+y+.002,zf+.05],[c[0]+w_(m),c[1]+y+.002,zf+.05],[c[0]+w_(m),c[1]+y+.238,zf+.05],[c[0]-w_(m),c[1]+y+.238,zf+.05]],15,.6)
for su in(-1,1):
    for sv_ in(-1,1): box([c[0]+su*.95-.1,c[1]+sv_*.8-.1,zf+.05],[.2,0,0],[0,.2,0],3.0,15,.5)
    box([c[0]+su*.95-.12,c[1]-1.35,zf+.05],[.24,0,0],[0,2.7,0],.2,15,.5);box([c[0]+su*.95-.12,c[1]-1.1,zf+3.05],[.24,0,0],[0,2.2,0],.22,15,.5)
    for s in(-1,1):
        p=np.array([c[0]+su*.95-.07,c[1]+s*1.3,zf+.25]);e=np.array([0,-s*.42,1.5]);w_=np.array([.14,0,0]);t_=np.array([0,.0,.16]);quad([p,p+w_,p+w_+e,p+e],15);quad([p+t_,p+t_+w_,p+t_+w_+e,p+t_+e],15);quad([p,p+e,p+e+t_,p+t_],15);quad([p+w_,p+w_+e,p+w_+e+t_,p+w_+t_],15)
for s in(-1,1): box([c[0]-1.05,c[1]+s*.8-.09,zf+2.3],[2.1,0,0],[0,.18,0],.18,15,.5)
box([c[0]-1.1,c[1]-.13,zf+3.27],[2.2,0,0],[0,.26,0],.3,15,.5)
turn([*c,zf+2.02],[(.56,0),(.6,.03),(.52,.16),(.42,.4),(.36,.7),(.33,.95),(.24,1.08),(.0,1.12)],16,k=24);turn([*c,zf+2.03],[(.54,0),(.48,.16),(.38,.4),(.3,.95),(0,1.0)],16,k=24)
turn([*c,zf+1.93],[(0,0),(.07,.05),(.08,.12),(.03,.22),(.025,1.0)],16,k=10);[box([c[0]+s-.03,c[1]-.03,zf+3.1],[.06,0,0],[0,.06,0],.2,16) for s in(-.12,.12)]
save('belfry.npz')
