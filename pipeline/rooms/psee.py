# what a 360° picture shows of each texel of a room : its colour, and how far to trust it
import numpy as np,cv2
from pano import *
from pbend import load
from pmask import mask
def see(n,P,N,feather=36,edge=3.,shape=None,floor=False):
    q,B=load(n);R=cv2.Rodrigues(q[:3])[0];C=q[3:];M=Model(DIR[n]);f=np.load(shape) if shape else None
    if shape:M.sc.add_triangles(TC(f['V'].astype('f4')),TC(f['T'].astype('u4')))
    im=cv2.imread(f'gm/{n}.jpg');H,W=im.shape[:2];w=3600
    mk=mask(n,w,floor);dm=cv2.distanceTransform(np.pad(mk,((0,0),(100,100)),'wrap'),2,5)[:,100:-100]
    d=dirs(w,w//2)@R;h=np.concatenate([M.sc.cast_rays(TC(np.concatenate([np.broadcast_to(C,d[i:i+300].shape),d[i:i+300]],-1).astype('f4')))['t_hit'].numpy() for i in range(0,w//2,300)]);h=np.where(np.isfinite(h),h,30).astype('f4')
    e=(cv2.dilate(h,np.ones((3,3)))-cv2.erode(h,np.ones((3,3))))>.10;de=cv2.distanceTransform(np.pad((~e).astype('u1'),((0,0),(100,100)),'wrap'),2,5)[:,100:-100]
    J=[];K=[];O=[];im=np.pad(im,((0,0),(8,8),(0,0)),'wrap')
    for i in range(0,len(P),900000):
        p=P[i:i+900000].astype('f8');v=p-C;l=np.linalg.norm(v,axis=1);u=v/l[:,None];c=np.abs((u*N[i:i+900000]).sum(1));o=~M.sc.test_occlusions(TC(np.concatenate([np.broadcast_to(C,u.shape),u],1).astype('f4')),0.,1.).numpy() if 0 else None
        t=M.sc.cast_rays(TC(np.concatenate([np.broadcast_to(C,u.shape),u],1).astype('f4')))['t_hit'].numpy();ok=(t>l*.996-.012)&(c>.06);j=np.flatnonzero(ok);u=u[j]@R.T
        s=sum(b(u) for b in B);x0=pix(u,w,w//2);xi=x0.round().astype(int);xi[:,0]%=w;xi[:,1]=xi[:,1].clip(0,w//2-1);E=de[xi[:,1],xi[:,0]]
        x1=((x0+s*w).round().astype(int));x1[:,0]%=w;x1[:,1]=x1[:,1].clip(0,w//2-1);D=dm[x1[:,1],x1[:,0]];x=pix(u,W,H)+s*W;x[:,0]%=W
        g=np.clip(D/feather,0,1)*np.clip(E/edge,0,1)*np.clip((c[j]-.06)/.16,0,1)*np.clip((x[:,1]/H-.012)/.02,0,1)*np.clip((.985-x[:,1]/H)/.02,0,1);k=g>.003;j,x,g=j[k],x[k],g[k]
        a=[cv2.remap(im,(x[a:a+30000,0:1]+8).astype('f4'),x[a:a+30000,1:2].astype('f4'),cv2.INTER_LINEAR).reshape(-1,3) for a in range(0,len(x),30000)]
        J.append(j+i);K.append(np.concatenate(a)[:,::-1] if a else np.zeros((0,3),'u1'));O.append(g.astype('f4'))
    return np.concatenate(J).astype('i4'),np.concatenate(K),np.concatenate(O)
