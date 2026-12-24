import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,cv2
from sc import *
SRC=sys.argv[1] if len(sys.argv)>1 else 's3';OUT=sys.argv[2] if len(sys.argv)>2 else 'fac'
V,T,D,K=merged(SRC);s=o3d.t.geometry.RaycastingScene();s.add_triangles(V.astype('f4'),T.astype('u4'));m=D['m'][T[:,0]]
P=np.concatenate([(lambda q:np.array(q[(q[:,2]>-2.7)&(q[:,2]<11)]))(np.load(f'all/{f}.npy',mmap_mode='r'))[:,:3] for f in 'acd'])
# name, axis of view, sense, start, depth, range across, scale
F=[('est-cour',0,1,8.7,5.5,(-4,30)),('est-ext',0,-1,30,11,(-14,30)),('nord-cour',1,1,25,7,(-18,14)),('sud-cour',1,-1,-2.2,5,(-24,14)),('sud-ext',1,1,-20,8,(-36,26)),('ouest-ext',0,1,-30,10,(-16,32)),('nord-ext',1,-1,36,8,(-26,14)),('ouest-cour',0,-1,-13,8,(-16,32))]
z0,z1,r=-2.6,8.4,25
for n,ax,sg,st,dp,(a0,a1) in F:
    W=int((a1-a0)*r);H=int((z1-z0)*r);A,Z=np.meshgrid(a0+(np.arange(W)+.5)/r,z1-(np.arange(H)+.5)/r);o=np.zeros((H*W,6),'f4');b=1-ax
    o[:,ax]=st;o[:,b]=A.ravel();o[:,2]=Z.ravel();o[:,3+ax]=sg;h=s.cast_rays(o3d.core.Tensor(o),nthreads=4)['t_hit'].numpy().reshape(H,W)
    t=(P[:,ax]-st)*sg;k=(t>0)&(t<dp)&(P[:,b]>a0)&(P[:,b]<a1)&(P[:,2]>z0)&(P[:,2]<z1);q=P[k];t=t[k];i=((z1-q[:,2])*r).astype(int).clip(0,H-1)*W+((q[:,b]-a0)*r).astype(int).clip(0,W-1)
    L=np.full(H*W,np.inf);np.minimum.at(L,i,t);L=L.reshape(H,W);L2=cv2.morphologyEx(np.where(np.isfinite(L),L,99).astype('f4'),cv2.MORPH_CLOSE,np.ones((3,3)))
    I=np.zeros((H,W,3),'u1');g=np.where(np.isfinite(h),np.clip(230-h/dp*170,30,230),0);I[:]=g[...,None]
    bad=(L2<dp)&(h>L2+.12);bad=cv2.morphologyEx(bad.astype('u1'),cv2.MORPH_OPEN,np.ones((3,3)))>0;I[bad]=(0,0,255)
    none=(L2>=dp)&~np.isfinite(h);I[none]=(90,40,0)
    if sg*(1 if ax==1 else -1)<0: I=I[:,::-1].copy()
    for x in range(int(np.ceil(a0)),int(a1)+1,2):
        X=int((x-a0)*r);X=X if sg*(1 if ax==1 else -1)>0 else W-1-X;cv2.putText(I,str(x),(X,H-3),0,.4,(0,255,255))
    print(n,'void m2',round(bad.sum()/r/r,2));cv2.imwrite(f'{OUT}-{n}.png',I)
