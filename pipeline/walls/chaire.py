# Two pieces of the rebuilt refectory : the reader's pulpit, closed by a parapet and a door, and the hatch to the kitchen, cut through the
# west wall. An interpretation : the niche, its stair and the hatch are in the texts and the walls ; the parapet, the door and the shutters are not.
# The triangles that stood in the hatch are taken out by ../add_rebuilt.mjs (HATCH there, the same box as here). Writes chaire.npz
from kit import *
# ---- the pulpit : half an octagon on a corbel, in front of the niche of the east wall
U,C=3.42,-11.9
plan=[(-.84,0),(-.84,.26),(-.46,.62),(.46,.62),(.84,.26),(.84,0)]     # (north of the middle, out into the hall)
P=lambda i,z,s=1.,d=0.:[U-(plan[i][1]*s+(d if 0<i<5 else 0)),C+plan[i][0]*(s+d/.84),z]
def ring(z0,s0,z1,s1,m=12,d0=0.,d1=0.):       # seen from the hall
    for i in range(5): quad([P(i+1,z0,s0,d0),P(i,z0,s0,d0),P(i,z1,s1,d1),P(i+1,z1,s1,d1)],m,.3)
cor=[(-1.74,.0),(-1.7,.24),(-1.6,.3),(-1.52,.46),(-1.42,.52),(-1.32,.74),(-1.22,.8),(-1.14,.97),(-1.1,1.03),(-1.03,1.03),(-1.0,1.0)]
for a,b in zip(cor[:-1],cor[1:]): ring(a[0],a[1],b[0],b[1])
ring(-1.0,1.,-.2,1.);ring(-.2,1.,-.16,1.06);ring(-.16,1.06,-.08,1.06)
t=.13;In=lambda i,z:[U-max(0,plan[i][1]-(t if 0<i<5 else 0)),C+plan[i][0]*(1-t/.84),z]
for i in range(5):
    quad([P(i+1,-.08,1.06),P(i,-.08,1.06),In(i,-.08),In(i+1,-.08)],12,.3);quad([In(i,-1.04),In(i+1,-1.04),In(i+1,-.08),In(i,-.08)],12,.3)
F=lambda i:In(i,-1.035)
quad([F(1),F(4),F(3),F(2)][::-1],13,.3);quad([[U+.3,F(5)[1],-1.035],F(5),F(4),F(4)][::-1],13,.3);quad([F(0),F(5),F(4),F(1)][::-1],13,.3);quad([[U+.3,F(0)[1],-1.035],[U+.3,F(5)[1],-1.035],F(5),F(0)][::-1],13,.3)
for i in range(5):                            # a blind arcade : on each side, posts and little pointed arches standing out
    a,b=np.array(P(i,0)[:2]),np.array(P(i+1,0)[:2]);L=np.linalg.norm(b-a);w=Wall(b,a,-1,0);n=max(1,round(L/.4));o=.035
    if L<.3: continue
    for k in range(n+1): x=L*k/n;x0,x1=max(0,x-.035),min(L,x+.035);w.B(x0,x1,-.94,-.24,o,0,12)
    w.B(0,L,-1.0,-.94,o+.015,0,12)
    for k in range(n):
        x0,x1=L*k/n+.035,L*(k+1)/n-.035;c,r=(x0+x1)/2,(x1-x0)/2;h=lambda x:-.55+.27*np.sqrt(max(0,1-(abs(x-c)/r)**1.6))
        for l,m in zip(np.linspace(x0,x1,9)[:-1],np.linspace(x0,x1,9)[1:]): quad([w.P(l,h(l),o),w.P(m,h(m),o),w.P(m,-.24,o),w.P(l,-.24,o)],12);quad([w.P(l,h(l),0),w.P(m,h(m),0),w.P(m,h(m),o),w.P(l,h(l),o)],12)
# the desk of the reader, and his book
e=np.array([[U-.66,C-.28,-.02],[U-.66,C+.28,-.02],[U-.3,C+.28,.12],[U-.3,C-.28,.12]]);e=e[[0,1,2,3]];e[:,2]=[.13,.13,-.02,-.02]
quad(e,15,.2);quad((e-[0,0,.035])[::-1],15,.2);[quad([e[i]-[0,0,.035],e[j]-[0,0,.035],e[j],e[i]][::-1],15,.2) for i,j in((0,1),(1,2),(2,3),(3,0))]
box([U-.52,C-.04,-.1],[.08,0,0],[0,.08,0],.14,15);b=lambda x,y:[U-.6+x,C+y,.13-.42*x-.025+.045]
quad([b(0.,-.17),b(0.,0),b(.24,0),b(.24,-.17)],24,.2);quad([b(0,0),b(0,.17),b(.24,.17),b(.24,0)],24,.2)
# round the niche, a moulding ; in its south side the narrow opening that lights the page ; the door of the stair
f=Wall((U,-10.),(U,-13.6),-1.92,3);X=lambda v:-10.-v
f.hole(X(-11.07),X(-12.73),-1.03,1.62,arch=.62,kind='open',frame=.1,depth=.04)
s=Wall((4.02,-12.735),(3.42,-12.735),-1,2);s.hole(.2,.42,-.45,.85,arch=.11,kind='window',frame=.06,depth=.02)
f.hole(X(-10.2),X(-10.95),-1.92,.4,arch=.3,kind='door',frame=.09)
# ---- the hatch : both faces of the wall made again round it, then the opening, its sills, its shutters against the wall
V0,V1,Z0,Z1=-9.4,-8.4,-1.2,-.28
def face(u,a,b,z0,z1,m,fr,D):
    w=Wall((u,b),(u,a),z0,z1,mat=m) if m==11 else Wall((u,a),(u,b),z0,z1,mat=m)
    x=(lambda v:b-v) if m==11 else (lambda v:v-a);i,j=sorted((x(V0),x(V1)));w.hole(i,j,Z0,Z1,kind='open',frame=fr,depth=D);w.build();return w,i,j
import sys
OUTER,INNER=[tuple(float(k) for k in x.split(',')) for x in sys.argv[1:3]]    # what is taken out : south, north, bottom, top (see hatch.py)
face(-21.2,*OUTER,11,.0001,.02);w,i,j=face(-20.15,*INNER,10,.16,1.05)
w.B(i-.2,j+.2,Z0-.07,Z0,.2,.0,12);w.B(i,j,Z0-.07,Z0,.0,1.06,12)
for a,b in((i-.76,i-.18),(j+.18,j+.76)):
    w.B(a,b,Z0+.02,Z1-.02,.075,-.04,15);[w.B(a+.02,b-.02,z,z+.06,.09,-.075,16) for z in(Z0+.14,Z1-.22)];[w.B(a+(b-a)*k/3-.006,a+(b-a)*k/3+.006,Z0+.02,Z1-.02,.08,-.075,15) for k in(1,2)]
for k,(d,r,m) in enumerate(((.25,.12,13),(.62,.13,21),(.9,.1,15))):
    p=w.P(i+d,Z0,-.35+.1*k);turn(p,[(r*.45,0),(r,r*.62),(r*.9,r*.62),(0,r*.2)] if m!=21 else [(r*.9,0),(r,r*.3),(r*.75,r*.75),(0,r*.95)],m,k=12)
save('chaire.npz')
