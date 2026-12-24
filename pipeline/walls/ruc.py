import numpy as np
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
def clean(k,far=.55,top=1.1):
    z=np.load(f'ru/{k}.npz');X,F,N,d,h,b=[z[c] for c in('X','F','N','d','h','box')]
    ok=((d<far)|((d<top)&(N[:,2]>.55)))&(h>-.35)&(X[:,0]>=b[0]-.01)&(X[:,0]<=b[1]+.01)&(X[:,1]>=b[2]-.01)&(X[:,1]<=b[3]+.01)&(X[:,2]<b[5])
    F=F[ok[F].all(1)];g=~((h[F].max(1)<.05)&(N[F,2].mean(1)>.75));F=F[g]
    n,l=connected_components(coo_matrix((np.ones(len(F)*2),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),(len(X),)*2),directed=False)
    a=np.linalg.norm(np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]]),axis=1)/2;A=np.bincount(l[F[:,0]],a,n);F=F[A[l[F[:,0]]]>1.5]
    us=np.unique(F);m=np.full(len(X),-1);m[us]=np.arange(len(us));return X[us],m[F],N[us],d[us]
