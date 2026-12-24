# the texture of a room of the tower : places, laser grain, light from its windows, materials
import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,cv2,time
from scipy.spatial import cKDTree
from tmap import L
from tgeo import CFG,BEAM,W,slits,day
z=sys.argv[1];t0=time.time();zf,zc,cx,cy=L[z];top=CFG[z]['top'];S=4096;TC=o3d.core.Tensor;rng=np.random.default_rng(1);a=np.load(f'{z}/atlas.npz');uv,T,V,N=a['uv'],a['T'].astype('u4'),a['V'],a['N']
s=o3d.t.geometry.RaycastingScene(nthreads=2);s.add_triangles(TC(np.column_stack([uv*S,np.zeros(len(uv))]).astype('f4')),TC(T));y,x=np.mgrid[0:S,0:S];r=np.zeros((S,S,6),'f4');r[...,0]=x+.5;r[...,1]=y+.5;r[...,2]=1;r[...,5]=-1;h=s.cast_rays(TC(r));p=h['primitive_ids'].numpy();b=h['primitive_uvs'].numpy();k=p!=0xffffffff;idx=np.flatnonzero(k.ravel());tr=T[p[k]];u=b[k];w=np.column_stack([1-u.sum(1),u]).astype('f4')
P=(V[tr]*w[...,None]).sum(1).astype('f4');fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12);NN=fn[p[k]].astype('f4')
# faces look into the room
rm=o3d.t.geometry.RaycastingScene(nthreads=2);rm.add_triangles(TC(V.astype('f4')),TC(T))
del r,h,p,b,tr,u,w;print('texels',len(idx),round(time.time()-t0),flush=True)
def polar(P): d=P[:,:2]-[cx,cy];return (np.arctan2(d[:,1],d[:,0])/2/np.pi%1*W),np.hypot(*d.T)
def inside(t,h,a,b,lo,hi): return ((t>=a)&(t<=b) if b>a else (t>=a)|(t<=b))&(h>lo)&(h<hi)
PANE={'tour_n0':[],'tour_n1':[(1150,1212,2.0,4.6)],'tour_n2':[(402,424,5.55,7.42),(1180,1212,6.28,7.42)]}[z]
MIN={'tour_n0':1.9,'tour_n1':2.2,'tour_n2':2.0}[z]
def pane(P):
    t,r=polar(P);o=np.zeros(len(P),bool)
    if z=='tour_n0':return slits(P)|day(P)
    for a,b,lo,hi in PANE:o|=inside(t,P[:,2],a,b,lo,hi)&(r>MIN)
    return o
# light : what each place sees of the windows, then of the lit walls
area=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1);n=40000;f=rng.choice(len(T),n,p=area/area.sum());q=rng.random((n,2));q=np.where(q.sum(1,keepdims=True)>1,1-q,q);Q=(V[T[f,0]]+q[:,:1]*(V[T[f,1]]-V[T[f,0]])+q[:,1:]*(V[T[f,2]]-V[T[f,0]])).astype('f4');QN=fn[f];C=np.array([cx,cy,(zf+min(top,zc))/2]);
R=192;sum_=0;G=[];g=np.concatenate([rng.normal(size=(n,R,3))],0).astype('f4');g/=np.linalg.norm(g,axis=2,keepdims=True);g+=QN[:,None].astype('f4');g/=np.linalg.norm(g,axis=2,keepdims=True)+1e-9
ray=np.concatenate([np.repeat((Q+QN*.004)[:,None],R,1),g],2).astype('f4');h=rm.cast_rays(TC(ray));d=h['t_hit'].numpy();print('hits',np.isfinite(d).mean(),round(time.time()-t0),flush=True)
H=(ray[...,:3]+np.where(np.isfinite(d),d,0)[...,None]*g).reshape(-1,3);tree=cKDTree(Q);hp=pane(H).reshape(n,R)&np.isfinite(d);hp|=(z=='tour_n2')&~np.isfinite(d);j=tree.query(H,workers=2)[1].reshape(n,R);E0=hp.mean(1)*8+.02
if z=='tour_n0':E0=(slits(H,.09)|day(H,.03)).reshape(n,R).mean(1)*2.5+.2*np.minimum(np.where(np.isfinite(d),d,3)/1.8,1).mean(1)**1.5     # so little day comes in : a lamp's even light, too
E=E0.copy()
for _ in range(6):E=E0+.72*np.where(np.isfinite(d)&~hp,E[j],0).mean(1)
nb=tree.query(Q,k=28,workers=2);nw=np.exp(-(nb[0]/.16)**2)*np.clip((QN[nb[1]]*QN[:,None]).sum(2),0,1)**6
for _ in range(2):E=(E[nb[1]]*nw).sum(1)/nw.sum(1)
del ray,g,H,j;dd,ii=tree.query(P,k=10,workers=2);ww=np.exp(-(dd/.09)**2)*np.clip((QN[ii]*NN[:,None]).sum(2),0,1)**4+1e-9;Lt=(E[ii]*ww).sum(1)/ww.sum(1);del dd,ii,ww;Lt/=np.median(Lt);Lt=Lt**(.8 if z=='tour_n0' else .42);print('light',np.percentile(Lt,[1,10,50,90,99]).round(2),round(time.time()-t0),flush=True)
# the laser's grain, at 6 mm
A=np.load(f'pts/{z}.near.npy',mmap_mode='r');st=max(1,len(A)//30_000_000);A=np.asarray(A[::st]);A=A[(A[:,2]>zf-.05)];d=rm.compute_distance(TC(A[:,:3].astype('f4').copy())).numpy();A=A[d<.02];key=(np.floor((A[:,:3]-[cx-6,cy-6,zf-1])/.006).astype('i8')@np.array([1,4000,16_000_000]));o=np.argsort(key,kind='stable');ks=key[o];st=np.flatnonzero(np.r_[True,ks[1:]!=ks[:-1]]);ct=np.diff(np.r_[st,len(ks)]);A=np.stack([np.add.reduceat(A[o,i].astype('f8'),st)/ct for i in range(4)],1);print('grain',len(A),round(time.time()-t0),flush=True)
tr=cKDTree(A[:,:3]);d,i=tr.query(P,k=3,workers=2,distance_upper_bound=.02);w=np.exp(-(d/.005)**2)*np.isfinite(d);I=np.where(w.sum(1)>1e-6,(w*np.r_[A[:,3],0][i]).sum(1)/np.maximum(w.sum(1),1e-9),-1).astype('f4')
np.savez(f'{z}/tex.npz',idx=idx,P=P,N=NN,L=Lt.astype('f4'),I=I,pane=pane(P));print('done',(I<0).mean().round(3),round(time.time()-t0))
