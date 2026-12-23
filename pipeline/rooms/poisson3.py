import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,time
t=time.time();pc=o3d.io.read_point_cloud('pts/arch.ply')
m,de=o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pc,depth=9,scale=1.05,linear_fit=True,n_threads=2);del pc,de
o3d.io.write_triangle_mesh('cap/arch.ply',m);print(m,time.time()-t)
