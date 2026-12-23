import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,time,xatlas
from scipy.spatial import cKDTree
t=time.time();m=o3d.io.read_triangle_mesh('cap/arch.ply')
V=np.asarray(m.vertices);p=np.load('pts/arch.npy')[:,:3];d,_=cKDTree(p).query(V,workers=2,distance_upper_bound=1.5)
u,v,z=V.T
dW=u-(13.24-.0459*(v-7.6))
out=(u<12.06)|(u>24.62)|(z<-2.1)|(z>2.5)
op=(dW<.1)&(d>.05)&(((v>4.7)&(v<7.0))|((v>8.1)&(v<9.95))|((v>11.0)&(v<13.3)))|(dW<-.1)&(d>.05)                       # doorways stay open
out|=op|(d>1.4)
# behind everything : the closed skin Poisson adds outside the room
S=4.25+.0427*(u-16.7);N=14.11+.0427*(u-16.26);out|=(v<S-.12)|(v>N+.2)
out|=(z>.9)&(d>.09)
m.remove_vertices_by_mask(out);c,n,_=m.cluster_connected_triangles();c,n=np.asarray(c),np.asarray(n);m.remove_triangles_by_mask(n[c]<n.max()*.02);m.remove_unreferenced_vertices();print(m,time.time()-t,flush=True)
s=m.simplify_quadric_decimation(170000,boundary_weight=4.);s.remove_degenerate_triangles();s.remove_unreferenced_vertices();s.compute_vertex_normals();o3d.io.write_triangle_mesh('cap/low.ply',s);print(s,time.time()-t,flush=True)
V=np.asarray(s.vertices).astype('f4');T=np.asarray(s.triangles).astype('u4')
a=xatlas.Atlas();a.add_mesh(V,T,np.asarray(s.vertex_normals).astype('f4'));co=xatlas.ChartOptions();co.max_iterations=1;co.max_cost=4.;po=xatlas.PackOptions();po.resolution=4096;po.padding=3;po.bilinear=True;po.bruteForce=False
a.generate(co,po);vm,ix,uv=a[0];print('atlas',a.width,a.height,a.atlas_count,a.chart_count,len(vm),len(ix),time.time()-t);np.savez('cap/atlas.npz',V=V[vm],N=np.asarray(s.vertex_normals)[vm].astype('f4'),T=ix,uv=uv,size=[a.width,a.height])
