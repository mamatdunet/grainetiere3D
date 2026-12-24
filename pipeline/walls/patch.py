# patch.py name group_files u0 u1 v0 v1 z0 z1 cell min_gap material  -> what the laser saw and the model lacks
import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,time
from scipy.spatial import cKDTree;from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as cc
from sc import *;from gr import ground,height
t0=time.time();n,G=sys.argv[1:3];u0,u1,v0,v1,z0,z1,cell,gap=map(float,sys.argv[3:11]);mat=int(sys.argv[11]);amin=float(sys.argv[12]) if len(sys.argv)>12 else .03
P=[];S=[]
for g in G:
    A=np.load(f'all/{g}.npy',mmap_mode='r');M=.25
    for j in range(0,len(A),4000000):
        q=np.array(A[j:j+4000000]);k=(q[:,0]>u0-M)&(q[:,0]<u1+M)&(q[:,1]>v0-M)&(q[:,1]<v1+M)&(q[:,2]>z0-M)&(q[:,2]<z1+M);q=q[k];P.append(q[:,:3]);S.append(q[:,4]+100*'abcd'.index(g))
P=np.concatenate(P);S=np.concatenate(S);k=np.floor(P/.02).astype('i8')+5000;_,i=np.unique(k[:,0]*10**10+k[:,1]*10**5+k[:,2],return_index=True);P=P[i];S=S[i]
if len(P)>3e6: i=np.random.default_rng(0).permutation(len(P))[:3000000];P=P[i];S=S[i]
pc=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(P.astype('f8')));pc.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(.12,24));N=np.asarray(pc.normals).copy()
st=np.concatenate([np.c_[np.load(f'all/{g}.st.npy')[:,1:],np.load(f'all/{g}.st.npy')[:,0]+100*'abcd'.index(g)] for g in G])
for z in np.unique(S):
    s=st[st[:,3]==z][:,:3];k=np.flatnonzero(S==z);d,i=cKDTree(s).query(P[k],min(3,len(s)));i=i.reshape(len(k),-1);w=np.zeros(len(k))
    for c in range(i.shape[1]): r=s[i[:,c]]-P[k];r/=np.linalg.norm(r,axis=1)[:,None]+1e-9;a=(r*N[k]).sum(1);w=np.where(np.abs(a)>np.abs(w)*1.3,a,w)
    N[k[w<0]]*=-1
pc.normals=o3d.utility.Vector3dVector(N)
m,den=o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pc,depth=0,width=cell,scale=1.05,linear_fit=True,n_threads=4) if False else o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pc,depth=int(np.clip(np.ceil(np.log2((max(u1-u0,v1-v0,z1-z0)+.5)*1.1/cell)),5,10)),n_threads=4)
X=np.asarray(m.vertices);F=np.asarray(m.triangles)
V,T,D,K=merged(sys.argv[13] if len(sys.argv)>13 else 's3');sc=o3d.t.geometry.RaycastingScene();sc.add_triangles(V.astype('f4'),T.astype('u4'))
dl=cKDTree(P).query(X,workers=4)[0];dm=sc.compute_distance(X.astype('f4'),nthreads=4).numpy();w=xy(X);h=X[:,2]-height(ground()[0],w[:,0],w[:,1])
far=(dm>gap);inb=(X[:,0]>u0)&(X[:,0]<u1)&(X[:,1]>v0)&(X[:,1]<v1)&(X[:,2]>z0)&(X[:,2]<z1)&(h>-.05);ok=(dl<max(.045,cell))&inb
core=far&ok
e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);
def comp(k):
    q=e[k[e].all(1)];return cc(coo_matrix((np.ones(len(q)),(q[:,0],q[:,1])),shape=(len(X),)*2),directed=False)[1]
# drop the crumbs and what is rough (leaves)
ft=core[F].all(1);l=comp(core);cr=np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]]);ar=np.linalg.norm(cr,axis=1)/2;A=np.zeros(l.max()+1);np.add.at(A,l[F[ft,0]],ar[ft]);R=np.zeros((l.max()+1,3,3));fn=cr/np.maximum(2*ar,1e-12)[:,None];np.add.at(R,l[F[ft,0]],fn[ft][:,:,None]*fn[ft][:,None,:]*ar[ft][:,None,None]);
# local roughness: how the normals of the points turn over 15 cm
Tn=cKDTree(P);_,j=Tn.query(X[core],12,workers=4);NN=N[j];M=np.einsum('nki,nkj->nij',NN,NN)/12;co=np.linalg.eigvalsh(M)[:,2];rg=np.zeros(l.max()+1);np.add.at(rg,l[core],co);rg/=np.maximum(np.bincount(l[core],minlength=len(rg)),1)
good=(A>amin)&(rg>.72);keep=core&good[l]
for _ in range(3): k2=keep.copy();q=keep[e].any(1);k2[e[q].ravel()]=True;keep=k2&inb&(dl<max(.06,cell*1.3))   # overlap the old surface a little
f=F[keep[F].all(1)];us=np.unique(f);ix=np.full(len(X),-1);ix[us]=np.arange(len(us));X=X[us];f=ix[f]
mm=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(X),o3d.utility.Vector3iVector(f));tgt=int(len(f)*.16)
if len(f)>200: mm=mm.simplify_quadric_decimation(tgt,maximum_error=.0003)
mm.remove_unreferenced_vertices();mm.compute_vertex_normals();X=np.asarray(mm.vertices);f=np.asarray(mm.triangles)
np.savez(f'pat/{n}.npz',X=X.astype('f4'),F=f.astype('i4'),N=np.asarray(mm.vertex_normals).astype('f4'),mat=mat);print(n,'pts',len(P),'tris',len(f),'area',round(mm.get_surface_area(),2) if len(f) else 0,'comps',int((A>amin).sum()),'dropped rough',round(A[(A>amin)&~good].sum(),2),round(time.time()-t0,1),'s')
