# Takes the hatch out of the refectory's west wall in un/church.i (add_rebuilt.mjs does the same in the site's file), and says what is to be
# made again round it, for chaire.py : "south,north,bottom,top" of the outer face, then of the inner one.   python3 hatch.py
import sys;sys.path.insert(0,'stub')
from sc import *
P=plan('un');w=np.fromfile('un/church.v','u1').reshape(-1,16);q=uv(np.array(P['LO'],'f8')+w[:,:6].copy().view('<u2')/65535*np.array(P['SP'],'f8'));f=np.fromfile('un/church.i','<u4').reshape(-1,3)
a,b,_=json.load(open('eglise.json'))['parts']['refectory'];g=f[a//3:(a+b)//3];t=q[g]
for lo,hi,v0,v1 in((-21.3,-21.1,-9.62,-8.19),(-20.2,-20.1,-9.47,-8.1)):
    k=(t[:,:,0]>lo).all(1)&(t[:,:,0]<hi).all(1)&(t[:,:,1].min(1)>v0)&(t[:,:,1].max(1)<v1)&(t[:,:,2].max(1)<-.24)
    r=t[k];print(','.join('%.3f'%x for x in(r[...,1].min(),r[...,1].max(),r[...,2].min(),r[...,2].max())),end=' ')
    A=np.abs(np.cross(r[:,1]-r[:,0],r[:,2]-r[:,0])).sum()/2;print('%d triangles, %.3f m2 for %.3f'%(k.sum(),A,np.ptp(r[...,1])*np.ptp(r[...,2])),file=sys.stderr);f[a//3:(a+b)//3][k]=f[a//3:(a+b)//3][k][:,:1]
if '-w' in sys.argv: f.tofile('un/church.i')
