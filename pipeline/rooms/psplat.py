# the laser's own picture from the same place : nearest point in each direction, its brightness
import sys,numpy as np,cv2
from pano import pix
def splat(A,q,w=3000,near=.25):
    h=w//2;R=cv2.Rodrigues(q[:3])[0];Z=np.full(w*h,99.,'f4');G=np.zeros(w*h,'f4')
    for pas in(0,1):
        for i in range(0,len(A),6_000_000):
            a=np.asarray(A[i:i+6_000_000],'f4');d=(a[:,:3]-q[3:].astype('f4'))@R.T.astype('f4');r=np.linalg.norm(d,axis=1);k=r>near;d,r,I=d[k],r[k],a[k,3];x=pix(d,w,h).round().astype(int);j=x[:,1].clip(0,h-1)*w+x[:,0]%w
            if pas==0:np.minimum.at(Z,j,r)
            else:
                m=r<Zm[j]*1.02+.01;np.add.at(G,j[m],I[m]);np.add.at(N,j[m],1)
        if pas==0:Zm=cv2.erode(Z.reshape(h,w),np.ones((3,3))).ravel();N=np.zeros(w*h,'f4')
    g=np.where(N>0,G/np.maximum(N,1),0).reshape(h,w);m=(N>0).astype('f4').reshape(h,w)
    for _ in range(3):
        b=cv2.GaussianBlur(m,(0,0),1.2);f=cv2.GaussianBlur(g*m,(0,0),1.2)/np.maximum(b,1e-6);n=(m==0)&(b>.05);g[n]=f[n];m[n]=1
    return g,m,np.where(Zm<98,Zm,np.nan).reshape(h,w)
if __name__=='__main__':
    n=sys.argv[1];f={'tour1':'pts/tour_n1.near.npy','tour2':'pts/tour_n2.near.npy','capitulaire':'pts/cap12.npy','boutique':'pts/magasin.near.npy'}[n];A=np.load(f,mmap_mode='r');print(n,A.shape,A.dtype)
    q=np.load(f'gm/{n}.pose.npy');g,m,Z=splat(A,q);np.savez(f'gm/{n}.laser.npz',g=g,m=m,Z=Z);k=m>0;lo,hi=np.percentile(g[k],[2,98]);im=np.clip((g-lo)/(hi-lo)*235+10,0,255)*k;cv2.imwrite(f'ps-{n}.jpg',cv2.resize(im.astype('u1'),(1800,900),interpolation=3))
