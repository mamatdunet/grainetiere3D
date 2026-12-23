import sys;sys.path.insert(0,'stub')
import numpy as np,xatlas,time
t=time.time();a=np.load('cap/atlas.npz');V,N,T,uv=a['V'],a['N'],a['T'].astype('u4'),a['uv']*4096/float(sys.argv[1])
x=xatlas.Atlas();x.add_uv_mesh(uv.astype('f4'),T);co=xatlas.ChartOptions();po=xatlas.PackOptions();po.resolution=4096;po.padding=3;po.bruteForce=False;po.rotate_charts=True
x.generate(co,po,False);vm,ix,u=x[0];print('charts',x.chart_count,'atlases',x.atlas_count,x.width,x.height,'texels per metre',x.texels_per_unit,'fill',x.utilization,time.time()-t)
np.savez('cap/atlas_p.npz',V=V[vm],N=N[vm],T=ix,uv=u.astype('f4'))
