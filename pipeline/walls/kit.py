# What the rebuilt buildings are drawn with : flat pieces cut small for the light, boxes, walls and their openings.
# Axes u (east), v (north), z up. Materials : 3 tiles, 10 plaster, 11 rubble, 12 dressed stone, 13 floor tiles, 14 panes, 15 wood, 16 iron, 17 paving.
import numpy as np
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
    def hole(s,x0,x1,z0,z1,arch=0.,kind='window',mull=(1,1),frame=.2,hood=False,depth=None):
        s.h.append((x0,x1,z0,z1,arch));s.dress(x0,x1,z0,z1,arch,kind,mull,frame,hood,depth or s.depth)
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
def turn(c,prof,mat,axis=(0,0,1),k=14,div=.6): # a turned piece : prof is a list of (radius, height along the axis), from the foot up
    c=np.array(c,'f8');a=np.array(axis,'f8');a/=np.linalg.norm(a);x=np.cross(a,[1,0,0] if abs(a[0])<.9 else [0,1,0]);x/=np.linalg.norm(x);y=np.cross(a,x)
    P=lambda r,h,i:c+a*h+r*(x*np.cos(2*np.pi*i/k)+y*np.sin(2*np.pi*i/k))
    for (r0,h0),(r1,h1) in zip(prof[:-1],prof[1:]):
        for i in range(k): quad([P(r0,h0,i),P(r0,h0,i+1),P(r1,h1,i+1),P(r1,h1,i)],mat,div)
def splay(w,x0,x1,z0,z1,h,d0,d1,mat):         # an embrasure, from a wide hole on the face w (at depth d0) to the narrow one h=(x0,x1,z0,z1) at depth d1
    a=[(x0,z0),(x1,z0),(x1,z1),(x0,z1)];b=[(h[0],h[2]),(h[1],h[2]),(h[1],h[3]),(h[0],h[3])]
    for i in range(4): j=(i+1)%4;quad([w.P(*a[i],-d0),w.P(*a[j],-d0),w.P(*b[j],-d1),w.P(*b[i],-d1)],mat,.4)
def slab(P,e=.1,m=3,div=.45):                 # a roof : four corners anticlockwise from above, its boards underneath
    P=[np.array(p,'f8') for p in P];d=np.array([0,0,-e]);quad(P,m,div);quad([p+d for p in P[::-1]],15,div)
    for p,q in zip(P,P[1:]+P[:1]): quad([p+d,q+d,q,p],m,div)
def save(name,cull=None):
    q,n,m=np.concatenate(V),np.concatenate(N),np.concatenate(M);k=cull(q,q.mean(1)) if cull else slice(None);np.savez(name,q=q[k],n=n[k],m=m[k]);print(name,'quads',len(q[k]));V.clear();N.clear();M.clear()
