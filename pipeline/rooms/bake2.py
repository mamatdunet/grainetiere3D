# what each photograph sees of each texel
import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,cv2,time
from ray import Room
from masks import mask,M
from pose import proj
t=time.time();a=np.load('cap/atlas.npz');R=Room(a['V'],a['T']);z=np.load('cap/texels.npz');P,N=z['P'],z['N']
for k in M:
    q=np.load(f'cap/{k}.pose.npy');im=cv2.imread(f'cap/{k}.jpg');h,w=im.shape[:2];mk=mask(k,h,w)
    x,dep=proj(q,P.astype('f8'),w,h);C=q[3:6];ok=(dep>.8)&(x[:,0]>4)&(x[:,0]<w-5)&(x[:,1]>4)&(x[:,1]<h-5);j=np.flatnonzero(ok)
    xi=x[j].round().astype(int);g=mk[xi[:,1],xi[:,0]];j=j[g]
    d=C-P[j];l=np.linalg.norm(d,axis=1);d/=l[:,None];c=np.abs((d*N[j]).sum(1));s=c>.12;j,d,l,c=j[s],d[s],l[s],c[s]
    vis=np.zeros(len(j),bool)
    for i in range(0,len(j),2_000_000):
        e=slice(i,i+2_000_000);r=np.concatenate([P[j[e]]+d[e]*.03,d[e]*(l[e][:,None]-.05)],1).astype('f4');vis[e]=~R.sc.test_occlusions(o3d.core.Tensor(r),0.,1.).numpy()
    j,c,l=j[vis],c[vis],l[vis]
    # no colour taken across an outline : distance to the depth edges
    a0=R.cast(C,cv2.Rodrigues(q[:3])[0],q[6]/4,w//4,h//4)['t_hit'].numpy();a0=np.where(np.isfinite(a0),a0,30).astype('f4');ed=(cv2.dilate(a0,np.ones((3,3)))-cv2.erode(a0,np.ones((3,3))))>.18;ds=cv2.distanceTransform((~ed).astype('u1'),2,5)*4
    f=q[6]/4;xy=(P[j]-C)@cv2.Rodrigues(q[:3])[0].T;px=(xy[:,0]/xy[:,2]*f+w/8).astype(int).clip(0,w//4-1);py=(xy[:,1]/xy[:,2]*f+h/8).astype(int).clip(0,h//4-1);e=ds[py,px]
    b=cv2.distanceTransform(mk.astype('u1'),2,5);xi=x[j].round().astype(int);m=np.minimum(b[xi[:,1],xi[:,0]],np.minimum.reduce([x[j,0],w-x[j,0],x[j,1],h-x[j,1]]))
    col=cv2.remap(im,x[j,0].astype('f4').reshape(-1,1)[:30000*(len(j)//30000)].reshape(-1,1000),x[j,1].astype('f4').reshape(-1,1)[:30000*(len(j)//30000)].reshape(-1,1000),cv2.INTER_LINEAR).reshape(-1,3) if len(j)>30000 else None
    j,c,l,e,m=[v[:len(col)] for v in(j,c,l,e,m)]
    np.savez(f'cap/see-{k}.npz',j=j.astype('i4'),col=col[:,::-1],w=(c*(4/l)**2*np.clip((e-3)/25,0,1)*np.clip(m/70,0,1)).astype('f4'),res=(q[6]*c/l).astype('f4'));print(k,len(j),round(time.time()-t),flush=True)
