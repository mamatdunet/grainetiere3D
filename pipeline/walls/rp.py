# the laser points near the roofs, once : 1 in 2, above 3.2 m (0 for the shed)
import numpy as np
from multiprocessing import Pool
def f(k):
    M=np.load(f'all/{k}.npy',mmap_mode='r');o=[]
    for s in range(0,len(M),5000000):
        a=np.array(M[s:s+5000000]);m=(a[:,2]>3.2)|((a[:,0]<-22.7)&(a[:,0]>-29.2)&(a[:,1]>20.5)&(a[:,1]<30)&(a[:,2]>-.5));m&=(a[:,0]>-37.5)&(a[:,0]<30)&(a[:,1]>-23)&(a[:,1]<31)&(a[:,2]<14.5);o.append(a[m])
    return np.concatenate(o)
if __name__=='__main__':
    with Pool(2) as p:P=np.concatenate(p.map(f,'abcd'))
    np.save('rp.npy',P);print(P.shape)
