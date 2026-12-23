# every texel : its place, its normal, the laser's grain
import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,time
from scipy.spatial import cKDTree
t=time.time();a=np.load('cap/atlas.npz');uv,T,V,N=a['uv'],a['T'].astype('u4'),a['V'],a['N'];S=4096
s=o3d.t.geometry.RaycastingScene(nthreads=2);W=np.column_stack([uv*S,np.zeros(len(uv))]).astype('f4');s.add_triangles(o3d.core.Tensor(W),o3d.core.Tensor(T))
idx,P,NN=[],[],[]
for y0 in range(0,S,512):
    y,x=np.mgrid[y0:y0+512,0:S];r=np.zeros((512,S,6),'f4');r[...,0]=x+.5;r[...,1]=y+.5;r[...,2]=1;r[...,5]=-1
    h=s.cast_rays(o3d.core.Tensor(r));p=h['primitive_ids'].numpy();b=h['primitive_uvs'].numpy();k=p!=0xffffffff
    tr=T[p[k]];u=b[k];w=np.column_stack([1-u.sum(1),u]);idx.append(((y*S+x)[k]).astype('i4'));P.append((V[tr]*w[...,None]).sum(1).astype('f4'));n=(N[tr]*w[...,None]).sum(1);NN.append((n/np.linalg.norm(n,axis=1,keepdims=True)).astype('f4'))
idx,P,NN=map(np.concatenate,(idx,P,NN));np.savez('cap/texels.npz',idx=idx,P=P,N=NN);print('texels',len(idx),time.time()-t,flush=True)
A=np.load('pts/arch.npy');A=A[A[:,3]>=0][:,:3];d=cKDTree(A).query(P,workers=2,distance_upper_bound=.06)[0];np.save('cap/sup.npy',np.minimum(d,.06).astype('f4'));del A;print('support',time.time()-t,flush=True)
C=np.load('pts/cap.npy',mmap_mode='r');I=np.full(len(P),-1,'f4');o=np.argsort(P[:,0]);PX=P[o,0]
E=np.arange(12,24.8,.8);B=[[] for _ in E]
for i in range(0,len(C),4_000_000):
    c=np.asarray(C[i:i+4_000_000]);c=c[c[:,0]>11.9]
    for j,e in enumerate(E):
        k=(c[:,0]>e-.02)&(c[:,0]<e+.82);
        if k.any():B[j].append(c[k])
for j,e in enumerate(E):
    if not B[j]:continue
    c=np.concatenate(B[j]);B[j]=None;q=o[np.searchsorted(PX,e):np.searchsorted(PX,e+.8)]
    if len(q)==0:continue
    d,i=cKDTree(c[:,:3]).query(P[q],k=5,workers=2,distance_upper_bound=.03);w=np.exp(-(d/.0045)**2)+1e-9*(d<.03);v=np.r_[c[:,3],0][i];I[q]=np.where(w.sum(1)>0,(w*v).sum(1)/np.maximum(w.sum(1),1e-30),-1);print(j,len(c),len(q),round(time.time()-t),flush=True)
np.save('cap/inten.npy',I);print((I<0).mean())
