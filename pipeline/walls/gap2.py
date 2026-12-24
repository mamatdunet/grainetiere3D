import numpy as np,time,cv2
from scipy.spatial import cKDTree
t=time.time();z=np.load('all/vox.npz');P=z['P'];d=z['d']
# around the walls only : not the trees, by flatness of 20 cm around
from gr import *;from sc import xy
gg,_=ground();w=xy(P[:,:3]);h=height(gg,w[:,0],w[:,1]);g=np.flatnonzero((d>.10)&(P[:,2]-h>.18));print(len(g))
T=cKDTree(P[:,:3]);print(time.time()-t,flush=True)
fl=np.zeros(len(g),'f4');n=np.zeros(len(g),'i4');N=np.zeros((len(g),3),'f4')
for j in range(0,len(g),300000):
    s_=slice(j,j+300000);_,I=T.query(P[g[s_],:3],20,workers=4,distance_upper_bound=.22);m=I<len(P);I[~m]=0;q=P[I][:,:,:3]*m[...,None];c_=m.sum(1);c=q.sum(1)/c_[:,None];q=(q-c[:,None])*m[...,None];M=np.einsum('nki,nkj->nij',q.astype('f8'),q.astype('f8'));w,E=np.linalg.eigh(M);fl[s_]=np.sqrt(np.maximum(w[:,0],0)/w.sum(1).clip(1e-9));n[s_]=c_;N[s_]=E[:,:,0]
ok=(n>=14)&(fl<.12);print('flat',ok.sum(),time.time()-t);np.savez('all/gap.npz',P=P[g],d=d[g],ok=ok,N=N,fl=fl)
G=P[g][ok]
def im(a,b,ra,rb,s,f,v=None):
    H=np.zeros((int((rb[1]-rb[0])*s),int((ra[1]-ra[0])*s)));x=((a-ra[0])*s).astype(int);y=((rb[1]-b)*s).astype(int);q=(x>=0)&(y>=0)&(x<H.shape[1])&(y<H.shape[0]);np.add.at(H,(y[q],x[q]),1);cv2.imwrite(f,np.clip(H*40,0,255).astype('u1'))
V=(G[:,2]>-1.7)&(G[:,2]<4);im(G[V,0],G[V,1],(-42,30),(-25,48),20,'g-top.png')
V=(G[:,2]>=4);im(G[V,0],G[V,1],(-42,30),(-25,48),20,'g-top2.png')
