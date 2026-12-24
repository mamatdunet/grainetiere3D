import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,glob,os
from scipy.spatial import cKDTree;from scipy.ndimage import median_filter,label,binary_dilation,gaussian_filter;from scipy.interpolate import griddata
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as cc
from sc import *;from gr import ground,height
G0=ground()[0];gh=lambda P:(lambda w:height(G0,w[:,0],w[:,1]))(xy(P))
V,T,D,K=merged();sc=o3d.t.geometry.RaycastingScene();sc.add_triangles(V.astype('f4'),T.astype('u4'))
# name: axis, front sense (+1: the front is at larger values), range across, start in front, max z to complete, patches it cleans, openings (a0,a1,z0,z1)
W={'est':(0,-1,-3.9,20.2,9.4,1.9,['estA','estB'],[(17,18.9,-3,1.6),(15.0,16.1,-.7,1.1),(10.6,13.7,-1.05,2.3),(7.6,10.3,-3,2.3),(4.2,7.2,-1.05,2.3),(.7,3.2,-3,1.7)]),
'sudext':(1,-1,3.6,21.9,-19,1.4,['sudE3','sudE4'],[(5.4,6.8,-3,0),(6.9,8.8,-3,.1),(17.7,19.7,-3,.8),(15.6,16.8,-.1,1.6),(19.7,20.9,-.1,1.6)]),
'sudcour':(1,1,4.6,13,-2.2,.7,['sudE1'],[(8.2,10.7,-3,.7),(5,6.5,-3,.4),(11.3,13.1,-3,6)]),
'nef':(1,-1,-15,10.4,25.5,2.2,['nordW','nordE'],[(7.6,10.4,-1.2,3)]),
'transept':(0,-1,20.4,29,8.4,1.2,['transept'],[(26.6,29,-3,3)]),
'benoitS':(1,-1,-21.6,-11,-19,-.2,['benoitS'],[]),
'enclos':(1,-1,-11,3.8,-19,.0,['portail'],[(-5.6,-1.5,-3,2)]),
'estext':(0,1,-10.6,19.9,26.5,-.7,['extA','extB'],[(.7,3.8,-3,2),(15.6,19.9,-3,2)])}
def field(ax,sg,a0,a1,st,z0,z1,r,extra=()):
    s=o3d.t.geometry.RaycastingScene();s.add_triangles(V.astype('f4'),T.astype('u4'))
    for X,F in extra:
        if len(F): s.add_triangles(X.astype('f4'),F.astype('u4'))
    A,Z=np.meshgrid(np.arange(a0,a1,r)+r/2,np.arange(z0,z1,r)+r/2,indexing='ij');o=np.zeros(A.shape+(6,),'f4');o[...,ax]=st;o[...,1-ax]=A;o[...,2]=Z;o[...,3+ax]=-sg
    t=s.cast_rays(o3d.core.Tensor(o),nthreads=4)['t_hit'].numpy();return A,Z,st-sg*t
face={}
for n,(ax,sg,a0,a1,st,zt,pp,op) in W.items():
    r=.1;zz=(.6,3.6) if n not in('enclos',) else (-1.2,0);A,Z,Y=field(ax,sg,a0,a1,st,*zz,r)
    m=np.nanmedian(np.where(np.isfinite(Y),Y,np.nan),1);q=np.full(len(m),np.nan)
    k=np.isfinite(m);m=np.interp(A[:,0],A[k,0],m[k]);p=np.polyfit(A[:,0],m,1)
    for _ in range(6): e=m-np.polyval(p,A[:,0]);g=np.abs(e-np.median(e))<.35;p=np.polyfit(A[g,0],m[g],1)
    e=m-np.polyval(p,A[:,0]);m=np.where(np.abs(e)<.9,m,np.polyval(p,A[:,0]));face[n]=(A[:,0],m);print(n,'plane',p.round(3),'relief',np.percentile(m-np.polyval(p,A[:,0]),[5,95]).round(2))
of={q:n for n,w in W.items() for q in w[6]}
FREE={'loggia','pilier','pignonN'}
out={}
for f in sorted(glob.glob('pat2/*.npz')):
    n=f.split('/')[-1][:-4];z=np.load(f);X,F=z['X'],z['F'];N=z['N'];c=X[F].mean(1);ok=np.ones(len(F),bool)
    if n in of:
        w=W[of[n]];a,m=face[of[n]];ax,sg=w[:2];fr=(c[:,ax]-np.interp(c[:,1-ax],a,m))*sg;ina=(c[:,1-ax]>a[0])&(c[:,1-ax]<a[-1])
        ok&=~(ina&(fr>(.12 if n!='portail' else .2))&~((n=='portail')&(c[:,0]>-5.8)&(c[:,0]<-1.4)))
    if n=='loggia': uw=-17.4-.045*(c[:,1]+2);ok&=~((c[:,0]>uw+.22)&(c[:,2]<3.8))
    F=F[ok]
    P=X[F].astype('f8');ar=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1)/2;ed=np.concatenate([F[:,[0,1]],F[:,[1,2]]]);l=cc(coo_matrix((np.ones(len(ed)),(ed[:,0],ed[:,1])),shape=(len(X),)*2),directed=False)[1]
    A=np.zeros(l.max()+1);np.add.at(A,l[F[:,0]],ar);u=np.unique(F);d=sc.compute_distance(X[u],nthreads=4).numpy();tch=np.zeros(l.max()+1);np.add.at(tch,l[u],d<.06);cn=np.bincount(l[u],minlength=l.max()+1);sh=tch/np.maximum(cn,1)
    g=(A>.04)&((sh>.12)|(np.isin(n,list(FREE)))|(A>1.2)) if n!='portail' else (A>.12)&((sh>.12)|(A>1.2))
    F=F[g[l[F[:,0]]]];u=np.unique(F);ix=np.full(len(X),-1);ix[u]=np.arange(len(u));out[n]=[X[u],ix[F],N[u],int(z['mat'])];print(n,round(ar.sum(),1),'->',round(A[g].sum(),1))
# plain walls : what neither knows
r=.06
for n,(ax,sg,a0,a1,st,zt,pp,op) in W.items():
    A,Z,Y=field(ax,sg,a0,a1,st,-2.9,zt,r,[(o[0],o[1]) for o in out.values()]);a,m=face[n];M=np.interp(A[:,0],a,m)[:,None]
    P=np.zeros(A.shape+(3,));P[...,ax]=M;P[...,1-ax]=A;P[...,2]=Z;h=(Z.ravel()-gh(P.reshape(-1,3))).reshape(A.shape)
    kn=np.isfinite(Y)&((Y-M)*sg<.16)&((Y-M)*sg>-.32);need=~kn&(h>-.12)
    # something of ours stands right in front (bench, plant): the wall behind is still needed
    for q in op: need&=~((A>q[0])&(A<q[1])&(Z>q[2])&(Z<q[3]))
    lb,k=label(need);sz=np.bincount(lb.ravel());need&=(sz>=3)[lb]
    fl=np.where(kn,Y,np.nan);
    # only from cells near the need, median-smoothed
    src=kn&binary_dilation(need,iterations=5);i=np.argwhere(src);j=np.argwhere(need)
    if not len(j): continue
    ys=Y[src];val=griddata(i,ys,j,'linear');v2=np.interp(A[need],a,m);val=np.where(np.isfinite(val),val,v2)
    Fl=np.where(kn,Y,0.);Fl[need]=val
    use=binary_dilation(need,np.ones((3,3)))&(kn|need);rg=np.random.default_rng(1);
    Fs=gaussian_filter(np.where(use,Fl,0),1.2)/np.maximum(gaussian_filter(use.astype(float),1.2),1e-6);Fl=np.where(need,Fs,Fl)
    for q in op: use&=~((A>q[0])&(A<q[1])&(Z>q[2])&(Z<q[3]))
    id=np.full(A.shape,-1);id[use]=np.arange(use.sum());X=np.zeros((use.sum(),3),'f4');X[:,ax]=Fl[use];X[:,1-ax]=A[use];X[:,2]=Z[use]
    q=np.stack([id[:-1,:-1],id[1:,:-1],id[1:,1:],id[:-1,1:]],-1).reshape(-1,4);q=q[(q>=0).all(1)];F=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]])
    # the wall's own faces only: not joining two depths
    e=np.abs(X[F][:,:,ax].max(1)-X[F][:,:,ax].min(1));F=F[e<.25]
    mm=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(X.astype('f8')),o3d.utility.Vector3iVector(F));mm=mm.simplify_quadric_decimation(max(int(len(F)*.35),20),maximum_error=.0002);mm.compute_vertex_normals();N=np.asarray(mm.vertex_normals).copy();N*=np.where(N[:,ax]*sg<0,-1,1)[:,None]
    out['mur-'+n]=[np.asarray(mm.vertices).astype('f4'),np.asarray(mm.triangles),N.astype('f4'),0];print('mur',n,'cells',int(need.sum()),'m2',round(need.sum()*r*r,2),len(mm.triangles))
for f in glob.glob('pat3/*'): os.remove(f)
t=0
for n,(X,F,N,m) in out.items(): np.savez(f'pat3/{n}.npz',X=X,F=F,N=N,mat=m);t+=len(F)
print(t)
