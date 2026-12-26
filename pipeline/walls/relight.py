# The light of the sky on the walls drawn straight by walls.py, seen anew from each corner of them. They had kept that of the old mesh,
# taken from the nearest points, under the eaves or in a hollow : dark clouds on the wall over the chapter house.
#   node ../scene_codec.mjs unpack <model> s ; python3 relight.py s ; node ../scene_codec.mjs pack <model> s
import sys,os;sys.path.insert(0,'stub');sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,open3d as o3d;from scipy.optimize import nnls;from sc import *;from gr import *
S_=sys.argv[1];P,LO,SP,o=load(S_);Q={k:uv(LO+v['p']/65535*SP) for k,(v,_) in o.items()}
sc=o3d.t.geometry.RaycastingScene()
for k,(v,i) in o.items():
    if not k.startswith('verre'):sc.add_triangles(Q[k].astype('f4'),i.astype('u4'))
g=ground()[0];gx,gy=np.meshgrid(X0+np.arange(0,W,2)*ST,Y0+np.arange(0,H,2)*ST);gz=g['h'][::2,::2][:gx.shape[0],:gx.shape[1]]/65535*16-8;gv=uv(np.stack([gx,gy,gz],-1)).reshape(-1,3);r,c=gx.shape;n=np.arange(r*c).reshape(r,c);q=np.stack([n[:-1,:-1],n[:-1,1:],n[1:,1:],n[1:,:-1]],-1).reshape(-1,4)
sc.add_triangles(gv.astype('f4'),np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]).astype('u4'))
R=160;h=(np.arange(R)+.5)/R;a=np.arange(R)*2.399963;L0=np.stack([np.sqrt(h)*np.cos(a),np.sqrt(h)*np.sin(a),np.sqrt(1-h)],1)
def vis(q,n):                                 # the part of the sky seen, and the room around where it is not
    out=np.zeros((len(q),2))
    for s in range(0,len(q),20000):
        a,m=q[s:s+20000],n[s:s+20000];t=np.cross(np.where(np.abs(m[:,2:])<.9,[[0,0,1.]],[[1.,0,0]]),m);t/=np.linalg.norm(t,axis=1)[:,None]+1e-9;b=np.cross(m,t);d=L0[None,:,:1]*t[:,None]+L0[None,:,1:2]*b[:,None]+L0[None,:,2:]*m[:,None]
        z=sc.cast_rays(o3d.core.Tensor(np.concatenate([np.broadcast_to((a+m*.05)[:,None],d.shape),d],-1).astype('f4').reshape(-1,6)))['t_hit'].numpy().reshape(len(a),R);f=np.isfinite(z);sky=(~f&(d[...,2]>-.05)).mean(1);out[s:s+20000]=np.stack([sky,np.minimum(np.where(f,z,6),6).mean(1)/6*(1-sky)],1)
    return out
nrm=lambda v:(lambda w:w/(np.linalg.norm(w,axis=1)[:,None]+1e-9))(uv(v['n']/127.))
# the scale : that of the ruins, whose light was made the same way
ru=[k for k in o if k.startswith('ruine')];V=np.concatenate([o[k][0] for k in ru]);X=np.concatenate([Q[k] for k in ru]);t=np.random.default_rng(3).choice(len(V),12000,False);f=vis(X[t],nrm(V[t]));A=np.c_[f,np.ones(len(f))];y=(V['b'][t]/255.)**2
C_=np.stack([nnls(A,y[:,c])[0] for c in range(3)],1);print('fit',C_.round(3).tolist(),np.corrcoef((A@C_)[:,1],y[:,1])[0,1].round(3))
for k in o:
    if not k.startswith('mur'):continue
    v=o[k][0];f=vis(Q[k],nrm(v));new=np.c_[f,np.ones(len(f))]@C_;old=(v['b']/255.)**2;w=np.clip((f[:,0]-.03)/.07,0,1)[:,None]   # what hardly sees the sky keeps the light of the rooms
    print(k,'changed',int((w>0).sum()),'of',len(v),'before',np.median(old,0).round(3),'after',np.median(old*(1-w)+new*w,0).round(3),'mean step',np.abs(new-old)[w[:,0]>0].mean().round(3))
    v['b']=np.round(np.sqrt(np.clip(old*(1-w)+new*w,0,1))*255);v.tofile(f'{S_}/{k}.v')
