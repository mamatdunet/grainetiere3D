# the shop's entrance wall : a relief measured by the laser, in place of what the first model had there
import sys;sys.path.insert(0,'stub')
import numpy as np,cv2,open3d as o3d,os
from psplat import splat
B=np.load('shop/ent.npy');U0,U1,Z0,Z1=-20.12,-12.93,-2.12,5.12;r=60;W,H=int((U1-U0)*r),int((Z1-Z0)*r);u=U0+(np.arange(W)+.5)/r;z=Z0+(np.arange(H)+.5)/r;UU,ZZ=np.meshgrid(u,z)
k=(B[:,1]>-5.72)&(B[:,1]<-4.5)&(B[:,0]>U0)&(B[:,0]<U1)&(B[:,2]>Z0)&(B[:,2]<Z1);b=B[k];N=np.full(W*H,99.,'f4');np.minimum.at(N,((b[:,2]-Z0)*r).astype(int).clip(0,H-1)*W+((b[:,0]-U0)*r).astype(int).clip(0,W-1),b[:,1]);N=N.reshape(H,W)
box=lambda a,b_,c,d:(UU>a)&(UU<b_)&(ZZ>c)&(ZZ<d)
deep=box(-16.68,-14.98,-3,.85)|box(-17.85,-16.3,1.0,5.2)|box(-16.1,-14.5,.9,5.2)
flat=(~deep)&(N>-5.72)&(N<-5.35)&~box(-19.8,-16.4,-3,1.2)&~box(-15.1,-13,-3,.2);q=np.stack([UU[flat],ZZ[flat],np.ones(flat.sum())],1);y=N[flat]
for _ in range(6):c=np.linalg.lstsq(q,y,rcond=None)[0];e=np.abs(q@c-y);q,y=q[e<max(.03,2*np.median(e))],y[e<max(.03,2*np.median(e))]
P=c[0]*UU+c[1]*ZZ+c[2];print('plane',c.round(3))
ok=(N<9)&((np.abs(N-P)<.09)|(deep&(N>P-.05)));ok&=~(box(-17.95,-16.55,-3,.12)|box(-15.06,-13.,-3,.12)|(box(-19.6,-16.4,-3,1.3)&(np.abs(N-P)>.05)&~deep))
F=np.where(ok,N,0).astype('f4');m=ok.astype('f4')
F=np.where(ok,N,P).astype('f4');
# holes filled from their edge, little by little
D=np.where(ok,N-P,0).astype('f4');w=ok.astype('f4');out=D.copy()
for s in(1,2,4,8,16,32):
    a=cv2.GaussianBlur(w,(0,0),s);g=cv2.GaussianBlur(D*w,(0,0),s)/np.maximum(a,1e-6);n=(w==0)&(a>.02) if s<32 else (w==0);out[n&(m==0)]=g[n&(m==0)];m[n]=1
out[(ZZ<.12)&(box(-17.95,-16.68,-3,.12)|box(-14.98,-13,-3,.12))]=0
D=cv2.medianBlur(out,5);door=box(-16.45,-15.2,-3,.28);D[door&(D<.55)]=np.float32(np.median(D[door]));up=box(-17.62,-16.52,1.1,3.12);D[up&(D<.62)]=np.float32(np.median(D[up&(D>.62)]));D=cv2.bilateralFilter(D,7,.04,3);V=P+D;print('door depth',np.median(V[door]))
np.savez('shop/wall.npz',V=V,u=u,z=z)
i=np.arange(W*H).reshape(H,W);T=np.concatenate([np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:]],-1).reshape(-1,3),np.stack([i[:-1,:-1],i[1:,1:],i[1:,:-1]],-1).reshape(-1,3)])
M=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(np.stack([UU,V,ZZ],-1).reshape(-1,3).astype('f8')),o3d.utility.Vector3iVector(T)).simplify_quadric_decimation(26000)
v,t=np.asarray(M.vertices),np.asarray(M.triangles);v[:,0]=v[:,0].clip(U0,U1);v[:,2]=v[:,2].clip(Z0,Z1);np.savez('shop/wallm.npz',V=v,T=t)
# what the first model keeps
a=np.load('shop/atlas.npz');c=a['V'][a['T']].mean(1);kill=(c[:,1]>-6.36)&(c[:,0]>-19.90)&(c[:,0]<-13.17)&(c[:,2]>-1.93)&(c[:,2]<4.98)
kill|=(c[:,1]>-6.52)&(c[:,1]<-6.3)&(c[:,0]>-19.6)&(c[:,0]<-16.35)&(c[:,2]>-1.9)&(c[:,2]<3)
kill|=(c[:,0]>-19.05)&(c[:,0]<-17.55)&(c[:,1]>-7.12)&(c[:,1]<-6.3)&(c[:,2]>-1.9)&(c[:,2]<.6)
kill|=(c[:,1]>-5.35)&(c[:,2]<4.9)
T0=a['T'][~kill];np.savez('shop/kept.npz',T=T0);print('removed',kill.sum(),'kept',len(T0),'wall',len(t))
os.makedirs('shopa',exist_ok=True);np.savez('shopa/atlas.npz',V=np.concatenate([a['V'],v]),T=np.concatenate([T0,t+len(a['V'])]),uv=np.zeros((len(a['V'])+len(v),2)));cv2.imwrite('shopa/atlas.png',np.zeros((8,8,3),'u1'))
qf=np.load('gm/boutique.final.npz')['q'];A=np.load('pts/magasin.near.npy',mmap_mode='r');A=np.asarray(A[::3]);np.save('shop/Z.npy',splat(A,qf,2400)[2].astype('f4'))
cv2.imwrite('a.jpg',cv2.applyColorMap(np.clip((cv2.flip(V,0)+5.8)/1.4*255,0,255).astype('u1'),cv2.COLORMAP_TURBO))
