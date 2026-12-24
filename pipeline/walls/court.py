import numpy as np,cv2
from gr import *;from sc import xy
g,_=ground();s=20;B=(-24,14,-18,32);W=(B[1]-B[0])*s;H=(B[3]-B[2])*s
A=np.zeros(H*W);N=np.zeros(H*W);Z=np.full(H*W,9.,'f4')
for f in 'acd':
    P=np.load(f'all/{f}.npy',mmap_mode='r');P=np.array(P[(P[:,2]<0)&(P[:,0]>B[0])&(P[:,0]<B[1])&(P[:,1]>B[2])&(P[:,1]<B[3])]);w=xy(P[:,:3]);h=height(g,w[:,0],w[:,1]);k=np.abs(P[:,2]-h)<.12;P=P[k];i=((B[3]-P[:,1])*s).astype(int).clip(0,H-1)*W+((P[:,0]-B[0])*s).astype(int).clip(0,W-1);np.add.at(A,i,P[:,3]);np.add.at(N,i,1);np.minimum.at(Z,i,P[:,2])
I=(A/np.maximum(N,1)).reshape(H,W);np.save('court-i.npy',I);np.save('court-n.npy',N.reshape(H,W));np.save('court-z.npy',Z.reshape(H,W));print(np.percentile(I[I>0],[5,25,50,75,95]))
a=np.clip((I-np.percentile(I[I>0],3))/(np.ptp(np.percentile(I[I>0],[3,97])))*255,0,255).astype('u1')
u,v=np.meshgrid(B[0]+(np.arange(W)+.5)/s,B[3]-(np.arange(H)+.5)/s);w=xy(np.stack([u,v,u*0],-1));c=cv2.remap(g['a'],((w[...,0]-X0)/ST).astype('f4'),((w[...,1]-Y0)/ST).astype('f4'),0)[...,::-1];kk=cv2.remap(g['k'],((w[...,0]-X0)/ST).astype('f4'),((w[...,1]-Y0)/ST).astype('f4'),0)
o=np.hstack([cv2.cvtColor(a,8),c]);
for t in range(0,W,100): cv2.putText(o,str(int(B[0]+t/s)),(t,12),0,.4,(0,255,255));cv2.line(o,(t,0),(t,5),(0,255,255),1)
for t in range(0,H,100): cv2.putText(o,str(int(B[3]-t/s)),(0,t+12),0,.4,(0,255,255))
cv2.imwrite('court.png',o);print(np.unique(g['k'],return_counts=True))
