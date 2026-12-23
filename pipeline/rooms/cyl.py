# a floor of the tower as seen from its axis: farthest surface in every direction, and the ceiling from below
import sys,numpy as np,cv2,time
z=sys.argv[1];t0=time.time();P=np.load(f'pts/{z}.p.npy',mmap_mode='r');I=np.load(f'pts/{z}.i.npy',mmap_mode='r')
CX,CY=-31.0,-16.0
k=[];
for i in range(0,len(P),4_000_000):
    p=np.asarray(P[i:i+4_000_000]);m=np.hypot(p[:,0]-CX,p[:,1]-CY)<5.6;k.append(np.column_stack([p[m],np.asarray(I[i:i+4_000_000])[m]]).astype('f4'))
A=np.concatenate(k);np.save(f'pts/{z}.near.npy',A);h=np.histogram(A[:,2],np.arange(A[:,2].min(),A[:,2].max(),.02));o=np.argsort(-h[0])[:14];print(z,len(A),'heavy levels',sorted((h[1][o]+.01).round(2).tolist()))
zf=np.sort(h[1][o])[0]
rng=np.random.default_rng(1);zm=[float(x) for x in sys.argv[2].split(',')];b=A[(A[:,2]>zm[0])&(A[:,2]<zm[1])][:,:2];b=b[rng.integers(0,len(b),60000)];best=(0,)
for _ in range(4000):
    q=b[rng.integers(0,len(b),3)];M=np.column_stack([2*q,np.ones(3)])
    try:s=np.linalg.solve(M,(q**2).sum(1))
    except:continue
    R=np.sqrt(max(s[2]+s[0]**2+s[1]**2,0))
    if not 2.4<R<4.8:continue
    n=(np.abs(np.hypot(*(b-s[:2]).T)-R)<.04).mean()
    if n>best[0]:best=(n,s[0],s[1],R)
print('circle',np.round(best,3),round(time.time()-t0))
im=np.zeros((1100,1100),'f4');s=A[(A[:,2]>zm[0])&(A[:,2]<zm[1])];np.add.at(im,(((-10.5-s[:,1])*100).astype(int).clip(0,1099),((s[:,0]+36.5)*100).astype(int).clip(0,1099)),1);cv2.imwrite(f'pl-{z}.jpg',np.clip(np.log1p(im)*45,0,255))
