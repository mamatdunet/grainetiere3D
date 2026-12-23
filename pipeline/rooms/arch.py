import numpy as np
from scipy import ndimage
from scipy.spatial import ConvexHull
p=np.load('pts/cap12.npy');p=p[p[:,4]>=3];u,v,z=p[:,0],p[:,1],p[:,2]
W={'S':(1,4.25,.0427,16.7,1),'N':(1,14.11,.0427,16.26,-1),'E':(0,23.13,-.0494,7.86,-1),'W':(0,13.24,-.0459,7.6,1)}
D={};O={}
for n,(ax,c,s,o0,sg) in W.items():
    o=p[:,1-ax];D[n]=(p[:,ax]-(c+s*(o-o0)))*sg;O[n]=o
inside=(D['S']>-.12)&(D['N']>-.12)&(D['E']>-1.35)&(D['W']>-.95)&(z>-2.02)
T=.12
keep=np.zeros(len(p),bool)
# vaults, ribs, tops of the walls
hi=inside&(z>T);lamp=np.zeros(len(p),bool)
for a,b in((14.74,10.84),(18.06,11.0),(21.3,11.2),(15.0,7.4),(18.15,7.54),(21.55,7.7)): lamp|=(np.hypot(u-a,v-b)<.33)&(z<1.93)
keep|=hi&~lamp
# columns
COL=((16.42,10.80),(19.685,10.955),(16.566,7.541),(19.825,7.682));FZ=-1.975;SYN=[];F={}
for a,b in COL:
    r=np.hypot(u-a,v-b);R=np.where(z>-.42,.36,np.where(z>-1.4,.175,.275));keep|=(r<R)&(z<=T)&(z>-1.9)
# low walls: nothing in front of the local surface
def low(n,corb,lo):
    d,o=D[n],O[n];k=inside&(z<=T)&(d>-.1)&(d<.11)
    a=((o-3)/.2).astype(int);b=((z+2.2)/.2).astype(int);m=np.full((110,13),np.nan)
    A,B,dd=a[k],b[k],d[k];key=A*13+B;s=np.argsort(key);key,dd=key[s],dd[s]
    for q in np.split(np.arange(len(key)),np.flatnonzero(np.diff(key))+1):
        if len(q)>40: m[key[q[0]]//13,key[q[0]]%13]=np.percentile(dd[q],35)
    f=np.where(np.isnan(m),np.nanmedian(m),m);f=ndimage.median_filter(f,5);F[n]=ndimage.gaussian_filter(f,1)
    g=k&(d<f[a.clip(0,109),b.clip(0,12)]+.035)
    for c in corb: g|=inside&(z<=T)&(z>-.34)&(np.abs(o-c)<.24)&(d>-.1)&(d<.24)
    return g
keep|=low('S',(16.70,19.98),0);keep|=low('N',(16.26,19.54),0)
e=low('E',(7.86,11.1),0);w=low('W',(7.58,10.65),0)
# the four corner shafts
for a,b in((13.2,4.35),(22.95,4.6),(13.05,13.95),(22.75,14.2)): keep|=(np.hypot(u-a,v-b)<.33)&(z<=T)&(z>-.4)&inside
keep|=e|w
# window bays : a convex hollow, kept near its skin only
for a,b,sill in((5.6,7.6,-1.0),(8.75,10.5,-.62),(12.0,13.95,-1.0)):
    k=np.flatnonzero((D['E']<-.1)&(D['E']>-1.35)&(v>a)&(v<b)&(z<2.2)&(z>sill-.05));q=p[k]
    # trim strays: percentile clip on sparse outer cells
    g=np.floor(q[:,:3]/.05).astype(int);_,iv,ct=np.unique(g,axis=0,return_inverse=True,return_counts=True);q0=q[ct[iv.ravel()]>6]
    h=ConvexHull(q0[:,:3].astype('f8'));eq=h.equations[h.equations[:,0]>-.6]
    d=np.full(len(q),-9.);
    for i in range(0,len(eq),200): d=np.maximum(d,(q[:,:3]@eq[i:i+200,:3].T+eq[i:i+200,3]).max(1))
    print('window',q0[:,:3].min(0),q0[:,:3].max(0),(d>-.06).mean().round(2));keep[k[d<-.06]]=False;keep[k[d>=-.06]]=True
# west openings: piers and arches only
wo=inside&(D['W']<-.03)&(z<=T)
piers=((v<4.83)|((v>6.88)&(v<8.24))|((v>9.82)&(v<11.12))|(v>13.17));keep[wo]=piers[wo];ww=inside&(z<=T)&(D['W']<.3)&~piers&(z>-1.9);keep[ww]=False
keep&=u>12.0
keep[z<-1.93]=False
# pictures, statues, lamps on the walls
def rect(n,o0,o1,z0,z1,q=.02):
    global keep
    keep&=~((D[n]>-.12)&(D[n]<.6)&(O[n]>o0-q)&(O[n]<o1+q)&(z>z0-q)&(z<z1+q))
N=lambda x0,x1,y0,y1:rect('N',11+(x0-1000)*.0125,11+(x1-1000)*.0125,4.2-y1*.0125,4.2-y0*.0125)
S=lambda x0,x1,y0,y1:rect('S',25-(x1-1000)*.0125,25-(x0-1000)*.0125,4.2-(y1-550)*.0125,4.2-(y0-550)*.0125)
Ea=lambda x0,x1,y0,y1:rect('E',15-x1*.0125,15-x0*.0125,4.2-y1*.0125,4.2-y0*.0125)
Wa=lambda x0,x1,y0,y1:rect('W',4+x0*.0125,4+x1*.0125,4.2-(y1-550)*.0125,4.2-(y0-550)*.0125)
N(1262,1318,290,364);N(1528,1578,292,350);N(1703,1942,295,493);S(1140,1268,848,1040)
for x in(1214,1420,1556,1682):N(x-10,x+10,360,386)
S(1253,1299,838,907);S(1508,1555,810,910);S(1700,1768,822,902);S(1797,1828,855,892)
for x in(1277,1402,1532,1665,1800):S(x-11,x+11,908,938)
Ea(338,370,330,365);Ea(510,545,292,350);Ea(290,325,375,412)
for x in(272,549,733):Ea(x-10,x+10,360,386)
for x in(24,275,533):Wa(x-11,x+11,908,936)
Wa(284,310,874,928)

keep&=~((D['W']<-.03)&(v>8.33)&(v<9.74)&(z>-1.9)&(z<.62))
# glass : a flat pane
for a,b,zb,zt,g in((6.29,7.0,-1.0,1.44,None),(9.17,9.92,-.62,1.55,None),(12.43,13.17,-1.0,1.53,None)):
    k=keep&(v>a+.05)&(v<b-.05)&(z>zb+.3)&(z<zt-.3)&(D['E']<-.7);g=np.median(u[k]);r=(b-a)/2;m=(a+b)/2
    keep&=~((v>a)&(v<b)&(z>zb)&(z<zt)&(D['E']<-.4)&(np.abs(u-g)<.35));y0,z0=np.meshgrid(np.arange(a-.02,b+.02,.02),np.arange(zb-.02,zt+.02,.02));c=(z0<zt-r)|(np.hypot(y0-m,z0-(zt-r))<r+.02);SYN.append(np.column_stack([np.full(c.sum(),g),y0[c],z0[c]]));print('glass at',g)
# where furniture hid the wall : the wall goes on, flat ; and a flat floor
for n,(ax,c,sl,o0,sg) in W.items():
    lim={'S':(13.35,22.95),'N':(13.15,22.75),'E':(4.6,14.25),'W':(4.35,13.95)}[n];st=.03
    O1,Z1=np.meshgrid(np.arange(*lim,st),np.arange(-1.96,T,st),indexing='ij');have=np.zeros(O1.shape,bool)
    k=keep&(D[n]>-.12)&(D[n]<.25)&(z<=T)&(O[n]>lim[0])&(O[n]<lim[1]-st)&(z>-1.96);have[((O[n][k]-lim[0])/st).astype(int).clip(0,O1.shape[0]-1),((z[k]+1.96)/st).astype(int).clip(0,O1.shape[1]-1)]=True
    have=ndimage.binary_dilation(have,iterations=1)
    if n=='E':
        for a,b,si in((5.6,7.55,-1.0),(8.75,10.5,-.62),(12.0,13.9,-1.0)): have|=(O1>a)&(O1<b)&(Z1>si-.04)
    if n=='W': have|=((O1>4.80)&(O1<6.9))|((O1>8.2)&(O1<9.85))|((O1>11.1)&(O1<13.2))
    o1,z1=O1[~have],Z1[~have];d1=ndimage.map_coordinates(F[n],[(o1-3)/.2-.5,(z1+2.2)/.2-.5],order=1,mode='nearest')
    a1=c+sl*(o1-o0)+sg*d1;SYN.append(np.column_stack([a1,o1,z1] if ax==0 else [o1,a1,z1]))
    print(n,'cells filled',len(o1))
fu,fv=[a.ravel() for a in np.meshgrid(np.arange(12.0,23.3,.03),np.arange(4.0,14.6,.03))]
ok=(fv>4.25+.0427*(fu-16.7)-.03)&(fv<14.11+.0427*(fu-16.26)+.07)&(fu<23.13-.0494*(fv-7.86)+.07)&((fu>13.24-.0459*(fv-7.6)-.05)|((fv>4.8)&(fv<6.9))|((fv>8.2)&(fv<9.85))|((fv>11.1)&(fv<13.2)))
for a,b in COL: ok&=np.hypot(fu-a,fv-b)>.2
SYN.append(np.column_stack([fu[ok],fv[ok],np.full(ok.sum(),FZ)]))
q=p[keep];y=np.concatenate(SYN);Q=np.concatenate([q,np.column_stack([y,np.full(len(y),-1.),np.zeros(len(y))]).astype('f4')])
np.save('pts/arch.npy',Q[:,:5]);print(len(p),len(q),len(Q))
# normals : each surface looks into the room
import sys;sys.path.insert(0,'stub');import open3d as o3d
pc=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(Q[:,:3].astype('f8')));pc.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(.045,24));n=np.asarray(pc.normals).copy();x=Q[:,:3].astype('f8')
v0=np.zeros(len(x))
for a in np.arange(13.9,23,1.2):
    for b in np.arange(5.2,14,1.2):
        d=np.array([a,b,-.9])-x;l=np.linalg.norm(d,axis=1)+.3;v0+=(n*d).sum(1)/l**4
G=np.zeros_like(x)
for m,(ax,c,sl,o0,sg) in W.items():
    d=(x[:,ax]-(c+sl*(x[:,1-ax]-o0)))*sg;G[(np.abs(d)<.1)&(x[:,2]<T),ax]=sg
for a,b in COL:
    r=np.hypot(x[:,0]-a,x[:,1]-b);k=(r<.37)&(x[:,2]<T);G[k]=np.column_stack([x[k,0]-a,x[k,1]-b,0*r[k]])
G[x[:,2]<FZ+.004]=[0,0,1]
g=(n*G).sum(1);s0=np.where(np.abs(g)>.02,g,v0);n[s0<0]*=-1
f=x[:,2]<FZ+.004;n[f]=[0,0,1];pc.normals=o3d.utility.Vector3dVector(n);o3d.io.write_point_cloud('pts/arch.ply',pc)
