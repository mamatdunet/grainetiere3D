import numpy as np
n=(760,780,200);c=np.zeros(n[0]*n[1]*n[2],'u1')
Q=np.load('thin.npy',mmap_mode='r');acc=np.zeros(len(c),'u2')
for a in range(0,len(Q),8000000):
    i=np.floor((np.array(Q[a:a+8000000])+[40,26,4])/.1).astype('i8');k=((i>=0)&(i<n)).all(1);i=i[k];np.add.at(acc,(i[:,0]*n[1]+i[:,1])*n[2]+i[:,2],1)
np.save('occ.npy',(acc>=6).reshape(n))
