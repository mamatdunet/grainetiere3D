import numpy as np,time
from psee import see
t=time.time();z=np.load('cap/texels.npz');P=z['P'];N=z['N'];SH='meuc/shape.npz';sol=np.flatnonzero((P[:,2]<-1.94)&(N[:,2]>.7));j,c,w=see('capitulaire',P[sol],N[sol],feather=40,edge=14,shape=SH,floor=True);np.savez('cap/see-sol.npz',j=sol[j],col=c,w=w)
j,c,w=see('capitulaire',P,N,feather=24,edge=9,shape=SH);k=w>.02;j,c,w=j[k],c[k],w[k]
np.savez('cap/see-360.npz',j=j,col=c,w=(w*6).astype('f4'));print(len(j),len(z['P']),round(time.time()-t))
