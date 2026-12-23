import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,cv2
from pview import look
class Room:
    def __init__(s,V,T):
        s.V,s.T=V.astype('f4'),T.astype('u4');s.sc=o3d.t.geometry.RaycastingScene(nthreads=2);s.sc.add_triangles(o3d.core.Tensor(s.V),o3d.core.Tensor(s.T))
    def cast(s,C,R,f,w,h):
        x,y=np.meshgrid((np.arange(w)+.5-w/2)/f,(np.arange(h)+.5-h/2)/f);d=np.stack([x,y,np.ones_like(x)],-1)@R
        r=np.concatenate([np.broadcast_to(np.array(C),d.shape),d],-1).astype('f4');return s.sc.cast_rays(o3d.core.Tensor(r))
if __name__=='__main__':
    m=o3d.io.read_triangle_mesh('cap/low.ply');q=Room(np.asarray(m.vertices),np.asarray(m.triangles));o=[]
    for C,yw,pt in(((13.8,12.5,-.4),-30,10),((22,5.2,-.4),150,5),((14,9,-.4),0,0),((20.5,9.3,-.4),180,0),((17,12.2,-.4),-90,0),((18,6,-.4),90,0)):
        a=q.cast(C,look(yw,pt),330,640,420);n=a['primitive_normals'].numpy();t=a['t_hit'].numpy();d=look(yw,pt)[2]
        s=np.abs(n@np.array([.5,.3,.8]))/1.0;g=np.where(np.isfinite(t),60+190*np.clip(s,0,1),0);back=(n@d)>.0;im=np.dstack([g,g,np.where(back,g*.6,g)]).astype('u1');o.append(im)
    cv2.imwrite('a.jpg',np.vstack([np.hstack(o[:3]),np.hstack(o[3:])]))
