import numpy as np
from multiprocessing import Pool
from pan import PAN
import sys
PAN={n:PAN[n] for n in(sys.argv[1:] or PAN)}
def f(k):
    M=np.load(f'all/{k}.npy',mmap_mode='r');o={n:[] for n in PAN}
    for s in range(0,len(M),4000000):
        x=np.array(M[s:s+4000000])
        for n,(a,b,z0,z1) in PAN.items():
            a,b=np.array(a),np.array(b);L=np.linalg.norm(b-a);r=(b-a)/L;nn=np.array([r[1],-r[0]])
            m=(x[:,2]>z0-.1)&(x[:,2]<z1+.1)&(x[:,0]>min(a[0],b[0])-1)&(x[:,0]<max(a[0],b[0])+1)&(x[:,1]>min(a[1],b[1])-1)&(x[:,1]<max(a[1],b[1])+1);q=x[m];w=q[:,:2]-a;S=w@r;D=w@nn;k2=(S>-.3)&(S<L+.3)&(np.abs(D)<.95);o[n].append(np.c_[S,q[:,2],D,q[:,3]][k2].astype('f4'))
    return {n:np.concatenate(v) for n,v in o.items()}
if __name__=='__main__':
    with Pool(4) as p:R=p.map(f,'abcd')
    for n in PAN:
        q=np.concatenate([r[n] for r in R]);np.save(f'pn-{n}.npy',q);print(n,len(q))
