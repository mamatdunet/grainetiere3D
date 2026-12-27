# How high the ground is to the west of what ground.bin covers, every 50 cm : for farm.py.   python3 farground.py <un> ; writes farz.npy
import sys;sys.path.insert(0,'stub')
from sc import *;import open3d as o3d
U=sys.argv[1];P=plan(U);v=np.fromfile(U+'/far.v',VT);i=np.fromfile(U+'/far.i','<u4').reshape(-1,3)
q=uv(np.array(P['R0'],'f8')+v['p']/65535*np.array(P['RS'],'f8'));k=(np.abs(q[i][:,:,:2])<300).all((1,2))
s=o3d.t.geometry.RaycastingScene();s.add_triangles(q.astype('f4'),i[k].astype('u4'))
u,w=np.meshgrid(np.arange(-80,-28,.5),np.arange(-40,50,.5));r=np.stack([u,w,u*0+50,u*0,u*0,u*0-1],-1).astype('f4');np.save('farz.npy',50-s.cast_rays(o3d.core.Tensor(r.reshape(-1,6)))['t_hit'].numpy().reshape(u.shape))
