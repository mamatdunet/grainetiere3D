# colours of the shop : the 360° picture wherever it sees, the first model's photographs elsewhere, brought to its light
import sys;sys.path.insert(0,'stub')
import numpy as np,cv2,open3d as o3d,time
from scipy.spatial import cKDTree
from ground import G
from pano import pix
TC=o3d.core.Tensor;t0=time.time();g=G('boutique');C=g.q[3:];im=cv2.imread('gm/boutique.jpg');H,W=im.shape[:2];pad=np.pad(im,((0,0),(8,8),(0,0)),'wrap');Z=np.load('shop/Z.npy');ZH,ZW=Z.shape
a=np.load('shopa/atlas.npz');f=np.load('meus/shape.npz');sc=o3d.t.geometry.RaycastingScene(nthreads=3);sc.add_triangles(TC(np.concatenate([a['V'],f['V']]).astype('f4')),TC(np.concatenate([a['T'],f['T']+len(a['V'])]).astype('u4')))
# next to an edge of what stands in front, the picture is not to be trusted
ze=np.where(np.isfinite(Z),Z,30).astype('f4');ed=(cv2.dilate(ze,np.ones((3,3)))-cv2.erode(ze,np.ones((3,3))))>np.maximum(.10,.05*ze);near=cv2.distanceTransform((~ed).astype('u1'),2,5)
def shot(P,N,tol):
    floor=(N[:,2]**2>.8)&(P[:,2]<-1.8)
    col=np.zeros((len(P),3),'f4');w=np.zeros(len(P),'f4')
    for i in range(0,len(P),500000):
        p=P[i:i+500000].astype('f8');v=p-C;l=np.linalg.norm(v,axis=1);u=v/l[:,None];c=np.abs((u*N[i:i+500000]).sum(1));t=sc.cast_rays(TC(np.concatenate([np.broadcast_to(C,u.shape),u],1).astype('f4')))['t_hit'].numpy()
        d=u@g.R.T;x=pix(d,ZW,ZH).round().astype(int);x[:,0]%=ZW;x[:,1]=x[:,1].clip(0,ZH-1);z=Z[x[:,1],x[:,0]];e=near[x[:,1],x[:,0]]
        fl=floor[i:i+500000];tl=np.where(fl,np.maximum(tol,.035*l),tol);ok=(t>l*np.where(fl,.975,.995)-.015)&(c>.05)&(l>.3)&~(z<l-tl)&~(z>l+np.maximum(tl,.10)*2);j=np.flatnonzero(ok);xy=g.px(p[j])*W/1800
        if len(j):col[i+j]=np.concatenate([cv2.remap(pad,(xy[q:q+30000,0:1]%W+8).astype('f4'),xy[q:q+30000,1:2].astype('f4'),1).reshape(-1,3) for q in range(0,len(xy),30000)])
        w[i+j]=np.clip((c[j]-.05)/.15,0,1)*np.clip(e[j]/2.5,0,1)*np.clip((.965-xy[:,1]/H)/.03,0,1)*np.clip((xy[:,1]/H-.012)/.02,0,1)
    return col,w
def fill(A,w,mask=None):                         # what nobody sees : the colours around, with the grain of somewhere else on the wall
    lo=A*w[...,None];m=w.copy();out=np.where(w[...,None]>.98,A,0);h,W_=w.shape;B=None
    acc=np.zeros_like(A);aw=np.zeros(w.shape,'f4')
    for s in(4,12,36,110):
        k=cv2.GaussianBlur(w,(0,0),s);x=cv2.GaussianBlur(lo,(0,0),s)/np.maximum(k,1e-6)[...,None];q=(1-aw)*np.clip(k/.25,0,1);acc+=x*q[...,None];aw+=q
    return acc/np.maximum(aw,1e-6)[...,None]
which=sys.argv[1]
if which=='wall':
    z=np.load('shop/wall.npz');V,u,zz=z['V'],z['u'],z['z'];r=1/(u[1]-u[0]);S=2048
    def warp(D,ax,x):
        s=np.sqrt(1+np.percentile(np.abs(cv2.GaussianBlur(np.gradient(V,1/r,axis=ax).astype('f4'),(0,0),1.5)),93,axis=1-ax)**2).clip(1,7);c=np.concatenate([[0],np.cumsum((s[1:]+s[:-1])/2)]);return c/c[-1]
    su,sz=warp(V,1,u),warp(V,0,zz);tu=np.interp((np.arange(S)+.5)/S,su,np.arange(len(u))).astype('f4');tz=np.interp((np.arange(S)+.5)/S,sz,np.arange(len(zz))).astype('f4');X,Y=np.meshgrid(tu,tz);Vt=cv2.remap(V.astype('f4'),X,Y,1);U_=u[0]+X/r;Z_=zz[0]+Y/r
    gu=cv2.remap(np.gradient(cv2.GaussianBlur(V,(0,0),1),1/r,axis=1).astype('f4'),X,Y,1);gz=cv2.remap(np.gradient(cv2.GaussianBlur(V,(0,0),1),1/r,axis=0).astype('f4'),X,Y,1);N=np.stack([gu,-np.ones_like(gu),gz],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True)
    door=(U_>-16.45)&(U_<-15.2)&(Vt>-4.85)&(Z_<.4);P=np.stack([U_,Vt,Z_],-1).reshape(-1,3);c,w=shot(P,N.reshape(-1,3),.10);c=c.reshape(S,S,3);w=w.reshape(S,S)
    d,wd=shot(P[door.ravel()],N.reshape(-1,3)[door.ravel()],9.);c[door]=d;w[door]=wd                # through the doorway : what lies beyond
    b=fill(c,w);hi=c-cv2.GaussianBlur(c,(0,0),14);gr=None
    # grain : a well seen stretch of plaster and stone, turned over and over
    y0,x0=[int(np.interp(q,s,(np.arange(S)))) for q,s in((2.5,Z_[:,0]),(-19.3,U_[0]))];ph=hi[y0:y0+340,x0:x0+340]*cv2.resize(np.minimum(1,w[y0:y0+340,x0:x0+340]),(340,340))[...,None];n=S;Fq=np.abs(np.fft.fft2(ph.mean(2)*np.outer(np.hanning(340),np.hanning(340)),(n,n)));rg=np.random.default_rng(3);tl=np.fft.ifft2(Fq*np.exp(1j*np.angle(np.fft.fft2(rg.normal(0,1,(n,n)))))).real;tl=(tl/tl.std()*5).astype('f4')[...,None]
    A=c*w[...,None]+(b+tl*.8)*(1-w[...,None]);print('wall seen',(w>.5).mean().round(2),round(time.time()-t0))
    k=np.load('shop/wallm.npz');uv=np.stack([np.interp((k['V'][:,0]-u[0])*r,np.arange(len(u)),su),np.interp((k['V'][:,2]-zz[0])*r,np.arange(len(zz)),sz)],-1);np.savez('shop/wallt.npz',V=k['V'],T=k['T'],uv=uv);cv2.imwrite('shop/wall.png',A.clip(0,255).astype('u1'))
else:
    b=np.load('shop/atlas.npz');T=np.load('shop/kept.npz')['T'];uv=b['uv'];S=4096;im0=cv2.imread('shop/atlas.png');q=o3d.t.geometry.RaycastingScene(nthreads=3);q.add_triangles(TC(np.c_[uv,np.zeros(len(uv))].astype('f4')),TC(T.astype('u4')))
    pid=np.empty((S,S),'u4');bc=np.empty((S,S,2),'f4');xs=(np.arange(S)+.5)/S
    for y in range(0,S,256):
        X,Y=np.meshgrid(xs,xs[y:y+256]);h=q.cast_rays(TC(np.stack([X,Y,np.ones_like(X),0*X,0*X,-np.ones_like(X)],-1).astype('f4')));pid[y:y+256]=h['primitive_ids'].numpy();bc[y:y+256]=h['primitive_uvs'].numpy()
    k=np.flatnonzero(pid.ravel()!=0xffffffff);tr=T[pid.ravel()[k]];e=bc.reshape(-1,2)[k];V=b['V'];P=(V[tr[:,0]]*(1-e.sum(1))[:,None]+V[tr[:,1]]*e[:,:1]+V[tr[:,2]]*e[:,1:]).astype('f4');fn=np.cross(V[tr[:,1]]-V[tr[:,0]],V[tr[:,2]]-V[tr[:,0]]);fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12);fn=fn.astype('f4');print('texels',len(k),round(time.time()-t0),flush=True)
    c,w=shot(P,fn,.05);o=im0.reshape(-1,3)[k].astype('f4');print('seen',(w>.5).mean().round(2),round(time.time()-t0),flush=True)
    lg=lambda x:np.log((x/255)**2.2+.004);j=np.flatnonzero(w>.7);j=j[::max(1,len(j)//250000)];rt=np.clip(lg(c[j])-lg(o[j]),-1.6,1.6);cell=.45;key=np.floor(P/cell*2).astype(int);ks,inv=np.unique(key,axis=0,return_inverse=True);cen=(ks+.5)*cell/2;d,n=cKDTree(P[j]).query(cen,k=300,workers=3);wt=np.exp(-(d/.5)**2)+1e-9;fld=np.stack([(rt[n][...,a]*wt).sum(1)/wt.sum(1) for a in range(3)],1);far=np.clip(d[:,0]/1.5,0,1)[:,None];fld=fld*(1-far)+np.median(rt,0)*far
    d,n=cKDTree(cen).query(P[::1],k=4,workers=3);wt=1/(d+.05);L=(fld[n]*(wt/wt.sum(1,keepdims=True))[...,None]).sum(1);x=np.exp(np.log((o/255)**2.2+.004)+L)-.004*np.exp(L);x=np.clip(x,0,1)**(1/2.2)*255;print('light',np.exp(np.median(rt,0)).round(2),round(time.time()-t0),flush=True)
    r=c*w[:,None]+x*(1-w[:,None]);A=np.zeros((S*S,3),'f4');A[k]=r;m=np.zeros(S*S,'u1');m[k]=1;A=A.reshape(S,S,3);m=m.reshape(S,S);_,lab=cv2.distanceTransformWithLabels(1-m,2,5,labelType=cv2.DIST_LABEL_PIXEL);yx=np.zeros(lab.max()+1,'i8');yy=np.flatnonzero(m);yx[lab.ravel()[yy]]=yy;A=A.reshape(-1,3)[yx[lab]];cv2.imwrite('shop/new.png',A.clip(0,255).astype('u1'));print('done',round(time.time()-t0))
