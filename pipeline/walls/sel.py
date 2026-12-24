# thin the whole survey to 1.5 cm in the built area, one file per group: every later step reads these
import sys,numpy as np
g=sys.argv[1];A=np.load(f'all/{g}.npy',mmap_mode='r');K=[];O=[]
for j in range(0,len(A),4000000):
    q=np.array(A[j:j+4000000]);k=(q[:,0]>-40)&(q[:,0]<36)&(q[:,1]>-26)&(q[:,1]<52)&(q[:,2]>-4)&(q[:,2]<16);q=q[k];O.append(q)
q=np.concatenate(O);k=np.floor(q[:,:3]/.015).astype('i8')+6000;_,i=np.unique((k[:,0]<<40)|(k[:,1]<<20)|k[:,2],return_index=True);q=q[i];np.save(f'thin-{g}.npy',q.astype('f4'));print(g,len(A),len(q))
