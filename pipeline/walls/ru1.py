# a ruin from the laser, closed: ru1.py name u0 u1 v0 v1 z0 z1 [cell]
import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,time
from scipy.spatial import cKDTree
t0=time.time();n=sys.argv[1];u0,u1,v0,v1,z0,z1=map(float,sys.argv[2:8]);cell=float(sys.argv[8]) if len(sys.argv)>8 else .035;M=.8
from gr import ground,height
from sc import xy
P=[];S=[]
for t,g in enumerate('abcd'):
    A=np.load(f'thin-{g}.npy',mmap_mode='r');st=np.load(f'all/{g}.st.npy')
    for j in range(0,len(A),4000000):
        q=np.array(A[j:j+4000000]);k=(q[:,0]>u0-M)&(q[:,0]<u1+M)&(q[:,1]>v0-M)&(q[:,1]<v1+M)&(q[:,2]>z0-1)&(q[:,2]<z1+M);q=q[k];P.append(q[:,:3]);S.append(q[:,4]+10*t)
P=np.concatenate(P).astype('f8');S=np.concatenate(S)
k=np.floor(P/.018).astype('i8')+3000;_,i=np.unique((k[:,0]<<40)|(k[:,1]<<20)|k[:,2],return_index=True);P=P[i];S=S[i]
T=cKDTree(P);N=np.zeros_like(P);R=np.zeros(len(P))
for a in range(0,len(P),400000):
    d,j=T.query(P[a:a+400000],20,distance_upper_bound=.07,workers=2);w=np.isfinite(d)[...,None];j[j==len(P)]=0;p=P[j]*w;c=w.sum(1);m=p.sum(1)/c;q=(P[j]-m[:,None])*w;C=np.einsum('nki,nkj->nij',q,q)/c[...,None];e,v=np.linalg.eigh(C);N[a:a+400000]=v[:,:,0];r=np.sqrt(np.maximum(e[:,0],0));r[c[:,0]<7]=.03;R[a:a+400000]=r

# which side of the surface is out : the one from which the stations of its group see it
occ=np.load('occ.npy',mmap_mode='r');occ=np.array(occ);rg=np.random.default_rng(3);ss=rg.permutation(len(P))[:120000];sg=np.zeros(len(ss))
def busy(q):
    i=np.floor((q+[40,26,4])/.1).astype('i4');k=((i>=0)&(i<occ.shape)).all(-1);i[~k]=0;return occ[i[...,0],i[...,1],i[...,2]]&k
for z in np.unique(S):
    st=np.load(f'all/{"abcd"[int(z)//10]}.st.npy');st=st[st[:,0]==z%10][:,1:4].astype('f8');k=np.flatnonzero(S[ss]==z)
    if not len(k):continue
    p=P[ss[k]];dd,ii=cKDTree(st).query(p,min(7,len(st)));dd=dd.reshape(len(k),-1);ii=ii.reshape(len(k),-1)
    for c in range(ii.shape[1]):
        s=st[ii[:,c]];r=s-p;L=np.linalg.norm(r,axis=1);r/=L[:,None];cs=(r*N[ss[k]]).sum(1);bl=np.zeros(len(k))
        for t in np.linspace(.03,.97,90): d=.22+(np.minimum(L,14)-.4)*t;bl+=busy(p+r*d[:,None])
        sg[k]+=np.where(bl<=1,1.,np.where(bl<=3,.15,0))*np.sign(cs)*np.minimum(np.abs(cs)*3,1)/(1+dd[:,c]*.05)
# neighbours that face the same way agree
Tq=cKDTree(P[ss]);d,j=Tq.query(P[ss],24,distance_upper_bound=.35,workers=2);w=np.isfinite(d);j[~w]=0
for it in range(3):
    dot=np.einsum('nki,ni->nk',N[ss][j],N[ss]);v=(np.clip(sg[j],-2,2)*dot**3*w).sum(1);sg=np.clip(v,-2,2)
o=np.zeros_like(P)
for a in range(0,len(P),400000):
    d,j=Tq.query(P[a:a+400000],10,distance_upper_bound=.4,workers=2);w=np.isfinite(d);j[~w]=0;o[a:a+400000]=(N[ss][j]*(sg[j]*w/(np.minimum(d,1)+.02))[...,None]).sum(1)
N*=np.where((o*N).sum(1)<0,-1,1)[:,None];
if n in('gard','tur'):
    ax=dict(gard=(-31.2,-16.35),tur=(25.6,-13.7))[n];r=P[:,:2]-ax;rr=np.linalg.norm(r,axis=1);cs=(r*N[:,:2]).sum(1)/rr;k=(rr>(3.9 if n=='gard' else 3.2))&(np.abs(cs)>.35);N[k&(cs<0)]*=-1
if n[0]=='C':   # above the columns, each side of the arcade faces its own way
    k=(P[:,2]>.55)&(np.abs(N[:,0])>.6);N[k&(P[:,0]>-16.72)&(N[:,0]<0)]*=-1;N[k&(P[:,0]<-17.08)&(N[:,0]>0)]*=-1
print(n,'side known',(np.abs(sg)>.3).mean().round(3),round(time.time()-t0,1),flush=True)
# leaves : rough at 7 cm, and among other rough points at 20 cm
sub=np.random.default_rng(0).permutation(len(P))[:len(P)//6];Ts=cKDTree(P[sub]);R2=np.zeros(len(P))
for a in range(0,len(P),400000):
    d,j=Ts.query(P[a:a+400000],14,distance_upper_bound=.2,workers=2);w=np.isfinite(d);j[~w]=0;R2[a:a+400000]=(R[sub][j]*w).sum(1)/np.maximum(w.sum(1),1)

Pl=np.zeros(len(P));bk=np.zeros(len(P),bool);N2=np.zeros_like(P)
for a in range(0,len(P),400000):
    d,j=Ts.query(P[a:a+400000],20,distance_upper_bound=.2,workers=2);w=np.isfinite(d)[...,None];j[~np.isfinite(d)]=0;p=P[sub][j]*w;c=np.maximum(w.sum(1),1);m_=p.sum(1)/c;q=(P[sub][j]-m_[:,None])*w;C=np.einsum('nki,nkj->nij',q,q)/c[...,None];e,v=np.linalg.eigh(C);Pl[a:a+400000]=np.sqrt(np.maximum(e[:,0],0));nn=v[:,:,0];nn=nn*np.where((o[a:a+400000]*nn).sum(1)<0,-1,1)[:,None];N2[a:a+400000]=nn
    of=((P[a:a+400000]-m_)*nn).sum(1);ofn=np.where(w[...,0]>0,np.einsum('nki,ni->nk',q,nn),9);bk[a:a+400000]=(ofn<of[:,None]-.004).sum(1)<=.12*c[:,0]
leaf=((R2>.0095)|((R2>.0075)&(R>.012)))&(Pl>.017)
u_,v_,z_=P.T;zone=((v_>29.15)&(v_<31.4)&(u_>-21.7)&(u_<10.4))|((u_>-25.3)&(u_<=-21.7)&(v_>28.2)&(v_<31.5))|((u_>10.4)&(u_<13.6)&(v_>19)&(v_<32.2))|((u_>20)&(v_>19.3)&(v_<33))|((u_>20)&(v_>38.2)&(v_<49))
under=leaf&bk&zone&((np.abs(N2[:,2])<.85));N[under]=N2[under]
w=xy(P);h=P[:,2]-height(ground()[0],w[:,0],w[:,1]);gr=h<.12
good=(~leaf&((R<.02)|(Pl<.012)))|(gr&(R<.02))|(under&~gr);print(n,'pts',len(P),'leaf',leaf.mean().round(3),'t',round(time.time()-t0,1),flush=True)
pc=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(P[good]));pc.normals=o3d.utility.Vector3dVector(N[good]);sp=(np.ptp(P[good],0)).max()*1.1
o3d.utility.set_verbosity_level(o3d.utility.VerbosityLevel.Error)
m,den=o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pc,depth=int(np.clip(np.ceil(np.log2(sp/cell)),6,10)),n_threads=2)
X=np.asarray(m.vertices);F=np.asarray(m.triangles)
G=cKDTree(P[good]);d=G.query(X,workers=2)[0];nr=np.asarray(m.vertex_normals) if m.has_vertex_normals() else None
if nr is None: m.compute_vertex_normals();nr=np.asarray(m.vertex_normals)
w=xy(X);h=X[:,2]-height(ground()[0],w[:,0],w[:,1])
np.savez(f'ru/{n}.npz',X=X.astype('f4'),F=F.astype('i4'),N=nr.astype('f4'),d=d.astype('f4'),h=h.astype('f4'),box=[u0,u1,v0,v1,z0,z1]);np.savez(f'ru/{n}.leaf.npz',P=P[leaf&~gr].astype('f4'),N=N[leaf&~gr].astype('f4'))
print(n,'verts',len(X),'far>.1',(d>.1).mean().round(3),'t',round(time.time()-t0,1))
