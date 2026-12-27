# The two rooms of the east range that are still in use, as they may have been when the abbey was at work.  python3 rooms_then.py <ground.bin>
# The chapter house keeps its real walls, pillars and vaults : only its floor, its stone benches and what stands in it are drawn.
# The room now called Saint-Benoît is drawn whole, inside its real walls and openings : a day room with its hearth. Its use is supposed,
# and so is all the furniture.
import sys;from pathlib import Path
src=(Path(__file__).parent/'life.py').read_text();exec(compile(src[:src.index('# ---- the church')],'life.py','exec'))
# ---- the chapter house : tiles, a bench along three walls, on a step ; the abbot's seat at the middle of the east one
z=-1.93
quad([[12.35,4.,z],[23.4,4.,z],[23.4,14.6,z],[12.35,14.6,z]],13,.45)
for b,c in((8.15,9.9),): quad([[12.05,b,z-.002],[12.4,b,z-.002],[12.4,c,z-.002],[12.05,c,z-.002]],13)
def ledge(a,b,w,h,z,mat=12,lip=.04):           # against a wall, the room on the left of a -> b
    a,b=np.array(a,'f8'),np.array(b,'f8');d=(b-a)/np.linalg.norm(b-a);n=np.array([-d[1],d[0]])
    box([*a,z],[*(b-a),0],[*(n*(w-lip)),0],h-.09,11);box([*a,z+h-.09],[*(b-a),0],[*(n*w),0],.09,12)
N0,N1,S0,S1=(13.1,13.93),(22.8,14.36),(13.45,4.17),(23.25,4.53)
def along(a,b,f): return tuple(np.array(a)+(np.array(b)-np.array(a))*f)
for a,b in((S0,S1),(N1,N0)): ledge(a,b,.86,.17,z);ledge(a,b,.47,.17+.43,z)
E0,E1=(23.18,4.95),(22.80,13.9)
ledge(E0,along(E0,E1,.38),.86,.17,z);ledge(E0,along(E0,E1,.38),.47,.6,z);ledge(along(E0,E1,.62),E1,.86,.17,z);ledge(along(E0,E1,.62),E1,.47,.6,z)
c=9.42;box([21.45,c-1.05,z],[1.6,0,0],[0,2.1,0],.17,12);box([21.85,c-.85,z+.17],[1.2,0,0],[0,1.7,0],.15,12);y=z+.32
bx(22.55,c,y+.4,.56,.74,.06,15)
for s in(-1,1): bx(22.55,c+s*.36,y,.6,.055,.72,15);bx(22.5,c+s*.36,y+.72,.66,.09,.05,15);turn([22.24,c+s*.36,y+.77],[(.035,0),(.05,.05),(.02,.1),(0,.11)],15,k=10)
bx(22.84,c,y,.06,.8,1.5,15);bx(22.55,c,y,.5,.66,.4,15);bx(22.83,c,y+1.5,.1,.9,.09,15);bx(22.53,c,y+.46,.46,.6,.05,19)
cloth([22.26,c+.36,y+.5],[22.26,c-.36,y+.5],.02,.42,19)
# the desk where a chapter of the Rule is read each morning, two tall candles, mats for those who kneel
def lectern(u,v,z,a):
    bx(u,v,z,.5,.5,.07,15,a);bx(u,v,z+.07,.09,.09,1.02,15,a);e,f=rot(a);c=np.array([u,v,z+1.12]);P=lambda x,y,h:c+e*x+f*y+[0,0,h+.35*x]
    quad([P(-.24,-.3,0),P(.24,-.3,0),P(.24,.3,0),P(-.24,.3,0)],15);quad([P(-.24,.3,-.035),P(.24,.3,-.035),P(.24,-.3,-.035),P(-.24,-.3,-.035)],15)
    for y0,y1 in((-.24,-.004),(.004,.24)): quad([P(-.17,y0,.045),P(.17,y0,.045),P(.17,y1,.045),P(-.17,y1,.045)],24)
    quad([P(-.19,-.26,.02),P(.19,-.26,.02),P(.19,.26,.02),P(-.19,.26,.02)],30);bx(*(c+e*-.24)[:2],z+1.03,.03,.6,.08,15,a)
lectern(18.1,9.25,z,0.)
for v in(7.95,10.75): stick(21.1,v,z,1.15)
for u in(15.2,): bx(u,9.1,z,1.0,.62,.018,20)
for u,v,a in((14.6,4.95,.03),(19.4,5.12,.03),(17.2,13.65,.04)): book(u,v-.42 if v<9 else v+.42,z+.6,a,False)
stick(16.0,14.0,z+.6,.25,False)
# ---- the room now called Saint-Benoît
z,zc=-2.17,1.5;NW,NE,EB,SE,SW=(5.12,-4.36),(13.16,-4.36),(13.37,-10.4),(11.85,-12.47),(5.52,-12.72)
fl=[NW,SW,SE,EB,NE];quad([[*NW,z],[*SW,z],[*SE,z],[*SE,z]],17,.5);quad([[*NW,z],[*SE,z],[*EB,z],[*NE,z]],17,.5)
quad([[*SW,zc],[*NW,zc],[*NE,zc],[*NE,zc]],15,.5);quad([[*SW,zc],[*NE,zc],[*EB,zc],[*SE,zc]],15,.5)
n=Wall(NW,NE,z,zc,depth=.06,mat=11);U=lambda u:u-NW[0]
for a,b,t,ar in((5.2,6.12,.22,.4),(8.27,10.1,.42,.85)): n.hole(U(a),U(b),z,t,arch=ar,kind='open',frame=.2)
n.hole(U(11.42),U(12.1),-1.0,.32,arch=.3,kind='open',frame=.16);n.build()
s=Wall(SE,SW,z,zc,depth=.9,mat=11);X=lambda u:(SE[0]-u)*s.L/(SE[0]-SW[0])
s.hole(X(8.64),X(7.47),z,-.36,arch=.14,kind='open',frame=.2);s.hole(X(6.44),X(5.72),z,-.5,kind='open',frame=.18);s.build()
Wall(NE,EB,z,zc,mat=11).build();Wall(EB,SE,z,zc,mat=11).build();Wall(SW,NW,z,zc,mat=11).build()
for a,b in((5.1,6.2),(8.2,10.2)): box([a,-4.5,z-.1],[b-a,0,0],[0,.42,0],.295,12)
for a,b in((5.65,6.5),(7.4,8.72)): box([a,-13.75,z-.1],[b-a,0,0],[0,1.3,0],.103,12)
for v in np.arange(-12.2,-4.5,.78):              # the beams, on a girder and its two posts
    a=5.12+(-4.36-v)*.048;b=13.16+(-4.36-v)*.035 if v>-10.4 else 13.37-(-10.4-v)*.734
    box([a-.03,v-.09,zc-.21],[b-a+.06,0,0],[0,.18,0],.21,15,.5)
box([9.1,-12.6,zc-.5],[.28,0,0],[0,8.2,0],.29,15,.5)
for v in(-9.75,-6.9): box([9.12,v-.12,z+.3],[.24,0,0],[0,.24,0],zc-.5-z-.3,15,.5);box([9.02,v-.22,z],[.44,0,0],[0,.44,0],.3,12);bx(9.24,v,zc-.62,.24,.9,.12,15)
# the hearth, on the east wall, where a mass of masonry still stands out
h0,h1=-8.45,-6.35;e=lambda v:13.16+(-4.36-v)*.035
for v in(h0,h1-.3): box([e(v)-.75,v,z],[.75,0,0],[0,.3,0],1.4,12);box([e(v)-.95,v-.03,z+1.4],[.95,0,0],[0,.36,0],.22,12)
box([e(h0)-.98,h0-.06,z+1.62],[.98,0,0],[0,h1-h0+.12,0],.3,12);box([e(h0)-1.2,h0-.1,z],[1.2,0,0],[0,h1-h0+.2,0],.08,12)
a,b,c_,d=[e(h0)-.95,h0-.02,z+1.92],[e(h0)-.95,h1+.02,z+1.92],[e(h1)-.4,h1-.3,zc],[e(h0)-.4,h0+.3,zc];w0,w1=[e(h0),h0-.02,z+1.92],[e(h1),h1+.02,z+1.92];x0,x1=[e(h0),h0+.3,zc],[e(h1),h1-.3,zc]
quad([b,a,d,c_],10);quad([a,w0,x0,d],10);quad([w1,b,c_,x1],10)
fire(e(h0)-.55,(h0+h1)/2,z+.14,1.1)
for i in range(11): turn([e(-5.6)-.06,-5.95+.17*(i%5),z+.09+.16*(i//5)],[(0,0),(.075,0),(.075,.42),(0,.42)],15,(-1,0,0),8)
# benches round the fire and along the west wall, tables where shoes are greased, clothes mended, tools seen to
bench(11.35,-7.4,z,1.9,np.pi/2);bench(11.5,-5.35,z,1.5,.25);bench(11.55,-9.55,z,1.5,-.3)
for v in(-6.2,-8.9,-11.2): bench(5.12+(-4.36-v)*.048+.24,v,z,1.9,np.pi/2)
table(7.3,-9.0,z,2.3,.85,np.pi/2);bench(8.05,-9.0,z,1.9,np.pi/2);stool(6.55,-8.5,z,.2);stool(6.6,-9.6,z,1.1);y=z+.75
bx(7.3,-8.4,y,.6,.5,.025,30,.3);bx(7.2,-9.2,y,.5,.42,.05,28,-.2);basket(7.45,-9.8,y,.15,.12,18,6);candle(7.05,-8.95,y,.14);cup(7.55,-9.35,y);jug(7.05,-9.75,y,.9)
for a in(0,.22): bx(7.0+a*.4,-8.15+a,y,.26,.095,.075,30,.25)
bx(11.0,-11.6,z,1.3,.42,.5,15,.2);bx(11.0,-11.6,z+.5,1.34,.46,.06,15,.2)
desk(6.55,-5.35,z,np.pi/2);stool(7.2,-5.35,z,0.,.42);basket(9.9,-11.9,z,.24,.26,20,0);broom(10.5,-12.35,z,(.02,-.1));bucket(9.4,-12.1,z)
for v in(-9.6,-10.3,-11.0): u=5.12+(-4.36-v)*.048;rod([u,v,z+1.75],[u+.14,v,z+1.8],.014,15);cloth([u+.07,v-.2,z+1.72],[u+.07,v+.2,z+1.72],.05,1.15,(18,28,30)[int(round((-9.6-v)/.7))],3)
save('rooms.npz')
