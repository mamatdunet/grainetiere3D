import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,time
from sc import *
V,T,D,K=merged();o=[]
key=lambda P,s:(lambda k:(k[:,0]+4000)*10**10+(k[:,1]+4000)*10**5+k[:,2]+4000)(np.floor(P[:,:3]/s).astype('i8'))
for f in 'acd':
    P=np.load(f'all/{f}.npy',mmap_mode='r');P=np.array(P[(P[:,2]>-2.7)&(P[:,2]<13.5)]);_,i=np.unique(key(P,.05),return_index=True);q=P[i];q[:,4]+=100*'abcd'.index(f);o.append(q);del P
P=np.concatenate(o);_,i=np.unique(key(P,.05),return_index=True);P=P[i]
sc=o3d.t.geometry.RaycastingScene();sc.add_triangles(V.astype('f4'),T.astype('u4'))
d=np.concatenate([sc.compute_distance(P[j:j+1000000,:3],nthreads=4).numpy() for j in range(0,len(P),1000000)])
np.savez('all/vox.npz',P=P,d=d);print(len(P),(d>.1).sum())
