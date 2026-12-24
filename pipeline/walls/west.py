# The west range of the abbey, pulled down in the 19th century, as it may have stood : axes u (east), v (north), z up.
import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,os
from sc import *
V=[];N=[];M=[];nq=0
def quad(p,mat,div=.6):                      # p : four corners, anticlockwise from outside ; cut small for the light
    p=np.array(p,'f8');n=np.cross(p[1]-p[0],p[3]-p[0]);l=np.linalg.norm(n)
    if l<1e-7:n=np.cross(p[2]-p[0],p[3]-p[0]);l=np.linalg.norm(n)
    if l<1e-7:return
    n/=l;a=max(1,int(np.ceil(max(np.linalg.norm(p[1]-p[0]),np.linalg.norm(p[2]-p[3]))/div)));b=max(1,int(np.ceil(max(np.linalg.norm(p[3]-p[0]),np.linalg.norm(p[2]-p[1]))/div)))
    s,t=np.meshgrid(np.linspace(0,1,a+1),np.linspace(0,1,b+1));g=(1-t)[...,None]*((1-s)[...,None]*p[0]+s[...,None]*p[1])+t[...,None]*((1-s)[...,None]*p[3]+s[...,None]*p[2])
    q=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],2).reshape(-1,4,3);V.append(q);N.append(np.repeat(n[None],len(q),0));M.append(np.full(len(q),mat))
def box(o,e,f,h,mat,div=.6):                 # o corner, e and f along the ground (e x f upwards), h height
    o,e,f=[np.array(x,'f8') for x in(o,e,f)];u=np.array([0,0,h]);a,b,c,d=o,o+e,o+e+f,o+f
    quad([a,b,b+u,a+u],mat,div);quad([b,c,c+u,b+u],mat,div);quad([c,d,d+u,c+u],mat,div);quad([d,a,a+u,d+u],mat,div);quad([a+u,b+u,c+u,d+u],mat,div);quad([d,c,b,a],mat,div)
class Wall:
    """A face seen from outside, from a (left) to b (right) ; top(s) its height, holes cut through it."""
    def __init__(s,a,b,z0,top,depth=.45,mat=11):
        s.a,s.b=np.array(a,'f8'),np.array(b,'f8');s.L=np.linalg.norm(s.b-s.a);s.d=(s.b-s.a)/s.L;s.n=np.array([s.d[1],-s.d[0]]);s.z0,s.top,s.depth,s.mat,s.h=z0,top if callable(top) else (lambda x:top),depth,mat,[]
    def P(s,x,z,o=0.): q=s.a+s.d*x+s.n*o;return [q[0],q[1],z]
    def B(s,x0,x1,z0,z1,out,back,mat): box(s.P(x0,z0,out),[*(s.d*(x1-x0)),0],[*(-s.n*(out+back)),0],z1-z0,mat)
    def hole(s,x0,x1,z0,z1,arch=0.,kind='window',mull=(1,1),frame=.2,hood=False,depth=None): s.h.append((x0,x1,z0,z1,arch));s.dress(x0,x1,z0,z1,arch,kind,mull,frame,hood,depth or s.depth)
    def head(s,x,h): x0,x1,z0,z1,ar=h;c=(x0+x1)/2;r=(x1-x0)/2;return z1-ar+ar*np.sqrt(max(0,1-((x-c)/r)**2)) if ar else z1
    def dress(s,x0,x1,z0,z1,ar,kind,mull,fr,hood,D):
        h=(x0,x1,z0,z1,ar);xs=np.linspace(x0,x1,13 if ar else 2);o=.035
        for l,r in zip(xs[:-1],xs[1:]):       # lintel or arch : front, edge, underside
            zl,zr=s.head(l,h),s.head(r,h)
            if ar:
                c=(x0+x1)/2;g=lambda x,z:(c+(x-c)*(1+fr*2/(x1-x0)),z1-ar+(z-(z1-ar))*(1+fr/ar));L,ZL=g(l,zl);R,ZR=g(r,zr)
            else: L,ZL,R,ZR=l,zl+fr,r,zr+fr
            quad([s.P(l,zl,o),s.P(r,zr,o),s.P(R,ZR,o),s.P(L,ZL,o)],12);quad([s.P(L,ZL,o),s.P(R,ZR,o),s.P(R,ZR,0),s.P(L,ZL,0)],12);quad([s.P(l,zl,-D),s.P(r,zr,-D),s.P(r,zr,o),s.P(l,zl,o)],12)
        zs=z1-ar;k=0;z=z0
        while z<zs-1e-6:                      # jambs, long and short stones in turn
            e=min(z+.36,zs);w=fr*(1.35 if k%2 else .85);k+=1
            quad([s.P(x0-w,z,o),s.P(x0,z,o),s.P(x0,e,o),s.P(x0-w,e,o)],12);quad([s.P(x1,z,o),s.P(x1+w,z,o),s.P(x1+w,e,o),s.P(x1,e,o)],12)
            quad([s.P(x0-w,z,0),s.P(x0-w,z,o),s.P(x0-w,e,o),s.P(x0-w,e,0)],12);quad([s.P(x1+w,z,o),s.P(x1+w,z,0),s.P(x1+w,e,0),s.P(x1+w,e,o)],12)
            quad([s.P(x0,z,o),s.P(x0,z,-D),s.P(x0,e,-D),s.P(x0,e,o)],12);quad([s.P(x1,z,-D),s.P(x1,z,o),s.P(x1,e,o),s.P(x1,e,-D)],12);z=e
        if kind!='door' and kind!='open': s.B(x0-fr,x1+fr,z0-.16,z0,.09,.3,12)
        if hood:                              # the ogee of the 15th century windows
            c=(x0+x1)/2;w=(x1-x0)/2+fr
            for sg in(-1,1):
                for i in range(8):
                    t0,t1=i/8,(i+1)/8;f=lambda t:z1+fr+.05+.42*(t**2.2);p0,p1=c+sg*w*(1-t0),c+sg*w*(1-t1);q=[(p0,f(t0)),(p1,f(t1))];q=q if sg<0 else q[::-1]
                    quad([s.P(q[0][0],q[0][1]-.09,.09),s.P(q[1][0],q[1][1]-.09,.09),s.P(q[1][0],q[1][1]+.05,.09),s.P(q[0][0],q[0][1]+.05,.09)],12);quad([s.P(q[0][0],q[0][1]+.05,.09),s.P(q[1][0],q[1][1]+.05,.09),s.P(q[1][0],q[1][1]+.05,0),s.P(q[0][0],q[0][1]+.05,0)],12)
        if kind=='open': return
        mat=15 if kind in('door','shut') else 14;b=.12 if kind=='door' else D*.55
        for l,r in zip(xs[:-1],xs[1:]): quad([s.P(l,z0,-b),s.P(r,z0,-b),s.P(r,s.head(r,h),-b),s.P(l,s.head(l,h),-b)],mat)
        if kind=='window':
            for i in range(1,mull[0]): c=x0+(x1-x0)*i/mull[0];s.B(c-.055,c+.055,z0,z1,-.08,D*.55-.02,12)
            for i in range(1,mull[1]): c=z0+(z1-z0)*(i/mull[1] if mull[1]!=2 else .62);s.B(x0,x1,c-.05,c+.05,-.08,D*.55-.02,12)
        if kind=='door':
            for i in range(1,int((x1-x0)/.24)): c=x0+(x1-x0)*i/int((x1-x0)/.24);s.B(c-.008,c+.008,z0,s.head(c,h)-.01,-b+.012,b,15)
            for z in(z0+.45,z1-ar-.1): s.B(x0,x1,z,z+.1,-b+.03,b,16)
    def build(s,back=False):
        xs={0.,s.L}
        for x0,x1,z0,z1,ar in s.h: xs|=set(np.linspace(x0,x1,13 if ar else 2))
        xs|=set(np.arange(0,s.L,1.2)) ;xs=sorted(xs)
        for l,r in zip(xs[:-1],xs[1:]):
            if r-l<1e-6:continue
            m=(l+r)/2;hs=sorted([h for h in s.h if h[0]<m<h[1]],key=lambda h:h[2]);zl=zr=s.z0
            for h in hs: quad([s.P(l,zl),s.P(r,zr),s.P(r,h[2]),s.P(l,h[2])],s.mat);zl,zr=s.head(l,h),s.head(r,h)
            quad([s.P(l,zl),s.P(r,zr),s.P(r,s.top(r)),s.P(l,s.top(l))],s.mat)
    def quoins(s,right,z1,z0=None):           # dressed stones of a corner, on this face
        z=z0 if z0 is not None else s.z0;k=int(right)
        while z<z1: e=min(z+.36,z1);w=.62 if k%2 else .34;k+=1;s.B(*((s.L-w,s.L+.03) if right else (-.03,w)),z,e,.03,.0,12);z=e
t=.0235;G=-2.75;EA=6.55;RI=8.5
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
    x,b,D,h=X(v),.85,1.15,4.3;x=max(x,b)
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
a=(-27.3,vs);b=(-21.2,vs);so=Wall(a,b,G,EA-.02,depth=.5)
so.hole(1.45,1.9,-1.95,-1.2,kind='shut',frame=.24);win(so,3.7,-.35,.32,1.1,frame=.2);win(so,2.9,2.4,.95,1.5,mull=(2,2),frame=.22);so.build()
# the way in, between two walls, under a floor of boards
vp,vq=-.75,-5.0;zc=1.45
for v,sg in((vp,1),(vq,-1)):
    A,B=(uw(v)+1.1,v),(ue(v)+.05,v)
    p=[[*A,G],[*B,G],[*B,zc],[*A,zc]] if sg<0 else [[*B,G],[*A,G],[*A,zc],[*B,zc]]
    quad(p,10)
quad([[uw(vq)+.4,vq,zc],[ue(vq),vq,zc],[ue(vp),vp,zc],[uw(vp)+.4,vp,zc]][::-1],15)
for u in np.arange(-28.6,-22,.75): box([u,vq,zc-.2],[.18,0,0],[0,vp-vq,0],.2,15)
ip=Wall((uw(vq)+1.1,vq),(uw(vp)+1.1,vp),G,zc,depth=.05);c=ip.L/2-.075;ip.h.append((c-1.3,c+1.3,-2.45,.95,1.3));ip.build()
# above today's wall on the cloister's side, and its chimney
for v0,v1 in((vn,-2.4),(-2.4,vs)):
    A,B=(ue(v1+.001 if v1<-3 else v1+.001),v1),(ue(v0-.001),v0);quad([[*A,5.9],[*B,5.9],[*B,EA],[*A,EA]],11)
box([-22.75,3.2,6.3],[.95,0,0],[0,1.75,0],3.1,11);box([-22.83,3.12,9.4],[1.11,0,0],[0,1.91,0],.16,12);box([-22.6,3.35,9.56],[.65,0,0],[0,1.45,0],.3,12)
# roof : two slopes, a gable to the north, a hip to the south
ov=.42;ex=.14;r=lambda v:(uw(v)+ue(v))/2;sl=(RI-EA)/((ue(0)-uw(0))/2);lo=EA-ov*sl+.1;R=RI+.1;hip=vs+3.6
Wn,Ws=[uw(vn)-ov,vn+ex,lo],[uw(vs)-ov,vs-ov,lo];En,Es=[ue(vn)+.1,vn+ex,EA+.06],[ue(vs)+.1,vs-ov,lo+.12];Rn,Rs=[r(vn),vn+ex,R],[r(hip),hip,R]
def slope(p,q,p2,q2,k=60,m=6):                # strips, for the tower to be cut out neatly
    p,q,p2,q2=[np.array(x,'f8') for x in(p,q,p2,q2)]
    for i in range(k):
        s0,s1=i/k,(i+1)/k;quad([p+(q-p)*s0,p+(q-p)*s1,p2+(q2-p2)*s1,p2+(q2-p2)*s0],3,.45)
slope(Wn,Ws,Rn,Rs,70);slope(Es,En,Rs,Rn,70);slope(Ws,Es,Rs,Rs,18)
D=np.array([0,0,-.09])
for p,q in((Wn,Ws),(Ws,Es),(En,Rn),(Rn,Wn)): p,q=np.array(p),np.array(q);quad([p+D,q+D,q,p],3)
for p,q in((Wn,Ws),(Ws,Es)):                  # rafters' ends and the underside
    p,q=np.array(p),np.array(q);i=np.array([ov+.05,0,sl*ov]) if p is not q and abs(p[1]-q[1])>9 else np.array([0,ov+.05,sl*ov]);quad([q+D,p+D,p+D+i,q+D+i],15)
for a,b in((Rn,Rs),(Ws,Rs),(Es,Rs)):          # ridge tiles
    a,b=np.array(a),np.array(b);d=b-a;s=np.cross(d,[0,0,1]);s*=.13/np.linalg.norm(s);u=np.array([0,0,.1])
    quad([a+s-u*.3,b+s-u*.3,b+u,a+u],3,.45);quad([b-s-u*.3,a-s-u*.3,a+u,b+u],3,.45)
q=np.concatenate(V);nn=np.concatenate(N);mm=np.concatenate(M);c=q.mean(1);rr=np.hypot(q[...,0]+31.4,q[...,1]+16.5).max(1);k=(rr>4.35)&~((c[:,0]<-28.95)&(c[:,1]<-11.05)&(c[:,2]<5.6));q,nn,mm=q[k],nn[k],mm[k];print('quads',len(q),q.reshape(-1,3).min(0),q.reshape(-1,3).max(0))
np.savez('west.npz',q=q,n=nn,m=mm)
