# where the laser saw a smooth surface that the coloured model lacks. miss.py folder out.png
import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,cv2,os
from sc import *
d=sys.argv[1]
if not os.path.exists('smooth.npy'):
    from scipy.spatial import cKDTree
    A=np.load('thin.npy',mmap_mode='r');r=np.random.default_rng(1);A=np.array(A[np.sort(r.choice(len(A),16000000,False))]);k=(A[:,0]>-37.5)&(A[:,0]<31)&(A[:,1]>-22)&(A[:,1]<49);A=A[k]
    pc=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(A.astype('f8')))
    s=r.choice(len(A),1500000,False);T=cKDTree(A);dd,j=T.query(A[s],24,distance_upper_bound=.12,workers=4);ok=np.isfinite(dd).sum(1)>=16;s=s[ok];j=j[ok];j[j==len(A)]=0;w=np.isfinite(dd[ok])[...,None];p=A[j];m=(p*w).sum(1)/w.sum(1);q=(p-m[:,None])*w;C_=np.einsum('nki,nkj->nij',q,q)/w.sum(1)[...,None];e,v=np.linalg.eigh(C_);rough=np.sqrt(np.maximum(e[:,0],0));print('rough',np.percentile(rough,[5,25,50,75,95]));k=rough<.008;np.save('smooth.npy',np.c_[A[s][k],v[k][:,:,0]].astype('f4'))
S_=np.load('smooth.npy');V,T,D,K=merged(d);sc=o3d.t.geometry.RaycastingScene();sc.add_triangles(V.astype('f4'),T.astype('u4'));dist=sc.compute_distance(S_[:,:3].copy(),nthreads=4).numpy()
from gr import ground,height
g=ground()[0];w=xy(S_[:,:3].astype('f8'));h=S_[:,2]-height(g,w[:,0],w[:,1]);k=(h>.25);S_=S_[k];dist=dist[k];mi=dist>.07;print('points',len(S_),'missing',mi.sum(),(mi.mean()*100).round(2),'%')
B=(-40,34,-24,50);q=.08;W=int(74/q);H=int(74/q);h1=np.zeros((H,W));y=np.clip(((B[3]-S_[mi,1])/q).astype(int),0,H-1);x=np.clip(((S_[mi,0]-B[0])/q).astype(int),0,W-1);np.add.at(h1,(y,x),1);h0=np.zeros((H,W));np.add.at(h0,(np.clip(((B[3]-S_[~mi,1])/q).astype(int),0,H-1),np.clip(((S_[~mi,0]-B[0])/q).astype(int),0,W-1)),1)
I=np.zeros((H,W,3),'u1');I[...,0]=I[...,1]=np.clip(h0*6,0,130);I[...,2]=np.clip(h1*40,0,255)
for u in range(-40,34,4):cv2.putText(I,str(u),(int((u-B[0])/q),10),0,.35,(255,255,0))
for v in range(-24,50,4):cv2.putText(I,str(v),(0,int((B[3]-v)/q)),0,.35,(0,255,255))
cv2.imwrite(sys.argv[2],I);np.save('missing.npy',S_[mi])
