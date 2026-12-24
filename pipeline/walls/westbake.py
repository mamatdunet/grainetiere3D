import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,json,os
from sc import *
z=np.load('west.npz');q,n,m=z['q'],z['n'],z['m'];P=plan();LO=np.array(P['LO'],'f8');SP=np.array(P['SP'],'f8')
o_=np.argsort(m==14,kind='stable');q,n,m=q[o_],n[o_],m[o_];no=int((m!=14).sum())
key=np.concatenate([np.round(q.reshape(-1,3)*1000),np.round(np.repeat(n,4,0)*127),np.repeat(m,4)[:,None]],1).astype('i4');_,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel().reshape(-1,4)
p=q.reshape(-1,3)[ix];nn=np.repeat(n,4,0)[ix];mm=np.repeat(m,4)[ix];T=np.concatenate([inv[:,[0,1,2]],inv[:,[0,2,3]]],1).reshape(-1,3)
V,F,D,K=merged('s3');k=(V[F].mean(1)[:,0]<-12);c=V[F].mean(1);out=(c[:,0]>-29.5)&(c[:,0]<-22.8)&(c[:,1]>-10.8)&(c[:,1]<29.3)&(c[:,2]>-1.4);F=F[k&~out]
s=o3d.t.geometry.RaycastingScene();s.add_triangles(V.astype('f4'),F.astype('u4'));s.add_triangles(p.astype('f4'),T.astype('u4'))
R=128;i=np.arange(R)+.5;r=np.sqrt(i/R);a=i*2.399963;h=np.stack([r*np.cos(a),r*np.sin(a),np.sqrt(1-r*r)],-1)
t=np.where(np.abs(nn[:,2:])<.9,[[0,0,1.]],[[1.,0,0]]);x=np.cross(t,nn);x/=np.linalg.norm(x,axis=1,keepdims=True);y=np.cross(nn,x);B=np.zeros((len(p),3))
# a little inside its own quad, for the corners not to fall in the next wall
cen=np.zeros_like(p);cn=np.zeros(len(p));np.add.at(cen,inv.ravel(),np.repeat(q.mean(1),4,0));np.add.at(cn,inv.ravel(),1);cen/=cn[:,None];p2=p+(cen-p)*.08+nn*.03
for j in range(0,len(p),4000):
    e=slice(j,j+4000);d=(h[None,:,0,None]*x[e,None]+h[None,:,1,None]*y[e,None]+h[None,:,2,None]*nn[e,None]);O=np.broadcast_to(p2[e,None],d.shape);hit=s.cast_rays(o3d.core.Tensor(np.concatenate([O,d],-1).astype('f4').reshape(-1,6)))['t_hit'].numpy().reshape(d.shape[:2]);up=d[...,2]>0;f=~np.isfinite(hit);sky=(f&up).mean(1);gr=(f&~up).mean(1);near=(np.isfinite(hit)&(hit>1.)).mean(1);B[e]=sky[:,None]*np.array([.60,.76,.84])+(gr[:,None]*1.+near[:,None]*.35)*np.array([.075,.075,.055])+.012
w=xy(p);wn=xy(nn);v=np.zeros((len(p),16),'u1');v[:,0:6]=np.round((w-LO)/SP*65535).clip(0,65535).astype('<u2').view('u1').reshape(-1,6);v[:,6:9]=np.round(wn*127).astype('i1').view('u1').reshape(-1,3);v[:,9]=mm;v[:,10:16]=np.round(np.sqrt(np.clip(B/2,0,1))*65535).astype('<u2').view('u1').reshape(-1,6)
os.makedirs('westp',exist_ok=True);v.tofile('westp/v.bin');T.astype('<u4').tofile('westp/i.bin');json.dump(no*6,open('westp/n.json','w'));print(len(p),len(T),B.min(0),np.median(B,0),B.max(0))
