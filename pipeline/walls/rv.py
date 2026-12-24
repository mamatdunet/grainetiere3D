# rv.py out.jpg names(comma) "u,v,z,yaw,pitch" ...  shaded look at the new ruins; orange = filled far from any point
import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,cv2
from ruc import clean
out,names=sys.argv[1:3];W,H=900,560;sc=o3d.t.geometry.RaycastingScene();V=[];F=[];D=[];n=0
for k in names.split(','):
    X,f,N,d=clean(k);V.append(X);F.append(f+n);D.append(d);n+=len(X)
V=np.concatenate(V);F=np.concatenate(F);D=np.concatenate(D);sc.add_triangles(V.astype('f4'),F.astype('u4'));I=[]
fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);fn/=np.linalg.norm(fn,axis=1)[:,None]+1e-12
for s in sys.argv[3:]:
    u,v,z,y,p=map(float,s.split(','));y,p=np.radians([y,p]);f=np.array([np.cos(y)*np.cos(p),np.sin(y)*np.cos(p),np.sin(p)]);r=np.array([np.sin(y),-np.cos(y),0]);up=np.cross(r,f)
    a,b=np.meshgrid((np.arange(W)+.5-W/2)/(H/2)*.87,(H/2-np.arange(H)-.5)/(H/2)*.87);d=f+a[...,None]*r+b[...,None]*up;d/=np.linalg.norm(d,axis=-1)[...,None]
    q=sc.cast_rays(o3d.core.Tensor(np.concatenate([np.broadcast_to([u,v,z],d.shape),d],-1).astype('f4')),nthreads=4);t=q['primitive_ids'].numpy();hit=np.isfinite(q['t_hit'].numpy());t[~hit]=0;m=fn[t];back=(m*d).sum(-1)>0;L=np.clip((m@np.array([-.4,.5,.75]))*.45+.5,.05,1)*230;c=np.repeat(L[...,None],3,-1);far=D[F[t]].mean(-1)>.1;c[far]*=[.5,.75,1];c[back]=c[back]*[1,.4,.4];c[~hit]=[150,110,70];I.append(c.astype('u1'))
if len(I)%2:I.append(I[0]*0)
cv2.imwrite(out,np.vstack([np.hstack(I[i:i+2]) for i in range(0,len(I),2)]))
