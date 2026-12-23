import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,cv2
from pview import look
E={'tour_n0':(-31.6,-15.6,-1.0),'tour_n1':(-31.3,-15.9,2.9),'tour_n2':(-31.4,-16.2,7.0)};o=[]
for z in sys.argv[1:]:
    a=np.load(f'{z}/atlas.npz');T=a['T'].astype('u4');im=cv2.imread(f'{z}/atlas.png').astype('f4');S=im.shape[0];s=o3d.t.geometry.RaycastingScene(nthreads=2);s.add_triangles(o3d.core.Tensor(a['V'].astype('f4')),o3d.core.Tensor(T));row=[]
    from ray import Room
    q=Room(a['V'].astype('f8'),T.astype('i4'))
    for yw in(0,90,180,270):
        h=q.cast(np.array(E[z])-.9*np.array([np.cos(np.radians(yw)),np.sin(np.radians(yw)),0]),look(yw,3),420,960,600);t=h['primitive_ids'].numpy();b=h['primitive_uvs'].numpy();k=t!=0xffffffff;tr=T[t[k]];w=np.column_stack([1-b[k].sum(1),b[k]]);u=(a['uv'][tr]*w[...,None]).sum(1)*S-.5;c=np.zeros((*t.shape,3),'f4');c[k]=cv2.remap(im,u[:,0].astype('f4').reshape(1,-1)[:,:0] if 0 else u[:,0].astype('f4').reshape(-1,1)[:32000] if 0 else np.pad(u[:,0].astype('f4'),(0,-len(u)%960)).reshape(-1,960),np.pad(u[:,1].astype('f4'),(0,-len(u)%960)).reshape(-1,960),1).reshape(-1,3)[:len(u)];row.append(c)
    o+=[np.hstack(row[:2]),np.hstack(row[2:])]
cv2.imwrite('l'+sys.argv[1][-1]+'.jpg',np.vstack(o))
