# What a drawing made for this project adds to the rebuilt abbey : axes u (east), v (north), z up.
#   the abbot's tower and the south-east tower under pointed roofs, on a parapet carried by corbels
#   the east range, one storey higher : a dormitory over the chapter house, lit from both sides
#   an iron hoop over the well
# An artist's idea, not a survey. The walls below are the measured ones ; the page hides today's roofs (see haut, in color-shaders.js).
from kit import *
def tower(c,r,z0,zp,apex,k=56):               # r : of today's wall ; z0 : where the new masonry starts ; zp : foot of the parapet
    c=np.array(c,'f8');R=r+.42;H=1.45;P=lambda q,a,z:[c[0]+q*np.cos(a),c[1]+q*np.sin(a),z]
    turn([*c,0],[(r,z0),(r,zp)],11,k=k,div=.7);turn([*c,0],[(r,zp),(R,zp),(R,zp+H)],11,k=k,div=.5);turn([*c,0],[(R+.06,zp+H-.14),(R+.06,zp+H)],12,k=k)
    n=int(2*np.pi*r/.72)
    for i in range(n):                        # corbels, two courses
        a=2*np.pi*i/n;e=np.array([np.cos(a),np.sin(a),0]);s=np.array([-e[1],e[0],0])
        for j,(d,h) in enumerate(((.22,.26),(.42,.24))): box(np.array([*c,zp-.5+.26*j])+e*(r-.05)-s*.11,e*(d+.05),s*.22,h,12)
        if i%3==0: box(np.array([*c,zp+.62])+e*(R-.02)-s*.14,e*.035,s*.28,.36,16);box(np.array([*c,zp+.98])+e*(R-.02)-s*.24,e*.06,s*.48,.14,12)
    z=zp+H;q=R+.38;h=apex-z                   # the roof kicks out a little at the eaves
    turn([*c,0],[(R-.05,z-.04),(q,z-.08),(q,z)],15,k=k,div=.6)
    prof=[(q,z),(q-.62,z+.62)]+[((q-.62)*(1-t)+.05*t,z+.62+(h-.62)*t) for t in np.linspace(0,1,9)[1:]];turn([*c,0],prof,3,k=k,div=.5)
    turn([*c,apex-.1],[(.16,0),(.2,.15),(.08,.35),(.05,.5),(.12,.62),(.12,.72),(.02,.85),(.015,1.7),(0,1.7)],16,k=10)
tower((-31.4,-16.5),4.72,7.2,8.75,19.2);tower((25.6,-13.3),3.84,4.2,5.75,14.8)
# ---- the east range
RU,RZ,S=18.2,10.75,.46;W=lambda u,v:RZ-S*abs(u-RU);old=lambda u,v:min(.4178*u+.029*v+.2424,7.97-.44*(u-18.3))
wl=lambda v:11.22+(19.9-v)*(12.38-11.22)/23.15 if v>-3.25 else 12.38;el=lambda v:25.44-(v+8.6)*(25.44-24.03)/28.5
VN,VS,VE=19.95,-13.95,-8.62;ov=.42
def high(a,b,z0,wins=()):                     # a long side, its small round-headed windows
    f=Wall(a,b,z0,lambda x:W(a[0]+(b[0]-a[0])*x/np.hypot(b[0]-a[0],b[1]-a[1]),0)-.1,depth=.5,mat=11)
    for v in wins: x=abs(a[1]-v);f.hole(x-.36,x+.36,5.75,7.15,arch=.36,kind='window',frame=.2)
    f.build();return f
high((wl(VN)-.1,VN),(wl(-3.25)-.1,-3.25),3.85,(17.6,13.6,9.6,5.6,1.6));high((wl(-3.25)-.1,-3.25),(wl(VS)-.1,VS),4.3)
f=high((el(VE)+.04,VE),(el(VN)+.04,VN),4.4,(-6.4,-2.4,1.6,5.6,9.6,13.6,17.4));f.quoins(False,7.3)
def strip(a,b,n,lo):                          # the top of a wall that follows today's slope
    a,b=np.array(a),np.array(b)
    for i in range(n):
        p,q=a+(b-a)*i/n,a+(b-a)*(i+1)/n;quad([[*p,lo(*p)],[*q,lo(*q)],[*q,W(*q)-.1],[*p,W(*p)-.1]],11,.5)
strip((wl(VS)-.04,VS),(14.97,VS),5,lambda u,v:4.7);quad([[14.97,VS,4.7],[14.97,-13.3,4.7],[14.97,-13.3,W(14.97,0)-.1],[14.97,VS,W(14.97,0)-.1]],11,.5)
strip((14.97,-13.36),(21.9,-13.06),14,lambda u,v:old(u,v)-.6);strip((21.92,-13.06),(21.92,VE),6,lambda u,v:old(u,v)-.6);strip((21.9,VE-.03),(el(VE)+.04,VE-.03),6,lambda u,v:old(u,v)-.6)
z=lambda u:W(u,0);R=[RU,0,RZ]
def pane(p): slab([[u,v,z(u)] for u,v in p])
VG,VH=-14.35,-13.75
pane([(wl(VN)-ov,VN),(wl(-3.25)-ov,-3.25),(RU,-3.25),(RU,VN)]);pane([(wl(0)-.0-ov+.05,-3.25),(wl(VS)-ov,VG),(14.97+.3,VG),(14.97+.3,-3.25)]);pane([(15.27,-3.25),(15.27,VH),(RU,VH),(RU,-3.25)])
pane([(RU,VH),(21.9+.35,VH),(21.9+.35,VE-.4),(RU,VE-.4)]);pane([(RU,VE-.4),(el(VE)+ov,VE-.4),(el(VN)+ov,VN),(RU,VN)])
for s in(-1,1): quad([[RU,VH,RZ+.12],[RU,VN,RZ+.12],[RU+s*.15,VN,RZ-.02],[RU+s*.15,VH,RZ-.02]][::s],3,.45)
box([18.9,-13.45,9.2],[1.35,0,0],[0,.95,0],2.9,11);box([18.82,-13.53,12.1],[1.51,0,0],[0,1.11,0],.16,12);box([19.05,-13.28,12.26],[1.05,0,0],[0,.6,0],.28,12)
# the roof of the refectory carried on into the west range, up to the valleys
sz=lambda v:.52060*v+14.4826;nz=lambda v:-.51079*v+4.8608;rv=(4.8608-14.4826)/(.52060+.51079)
quad([[-21.0,-14.42,sz(-14.42)],[-21.0,rv,sz(rv)],[-25.3,rv,sz(rv)],[-21.0,-14.42,sz(-14.42)]][:3]+[[-21.02,-14.42,sz(-14.42)]],3,.45);quad([[-21.0,rv,sz(rv)],[-21.0,-2.86,nz(-2.86)],[-21.02,-2.86,nz(-2.86)],[-25.3,rv,sz(rv)]],3,.45)
# ---- the hoop over the well
c=np.array([-10.8,10.2]);r=.72;zs=.55
for s in(-1,1): box([c[0]+s*r-.025,c[1]-.025,-1.6],[.05,0,0],[0,.05,0],zs+1.6,16)
for i in range(12):
    a,b=np.pi*i/12,np.pi*(i+1)/12
    for o,n in((r+.025,1),(r-.025,-1)):
        q=[[c[0]+o*np.cos(t),c[1]+d,zs+o*np.sin(t)] for t,d in((a,-.025),(b,-.025),(b,.025),(a,.025))];quad(q if n<0 else q[::-1],16)
    for d,n in((-.025,-1),(.025,1)):
        q=[[c[0]+o*np.cos(t),c[1]+d,zs+o*np.sin(t)] for o,t in((r-.025,a),(r+.025,a),(r+.025,b),(r-.025,b))];quad(q if n<0 else q[::-1],16)
turn([c[0],c[1]-.05,zs+r-.22],[(0,0),(.11,0),(.08,.05),(.11,.1),(0,.1)],16,(0,1,0),14);box([c[0]-.012,c[1]-.012,-.75],[.024,0,0],[0,.024,0],zs+r+.62,15)
save('heights.npz')
