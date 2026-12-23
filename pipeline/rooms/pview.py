# picture of the laser points seen from a camera : intensity, and the 3D place of each pixel. pinhole f px
import numpy as np
P=None
def look(yaw,pitch,roll=0):
    y,p,r=np.radians([yaw,pitch,roll]);f=np.array([np.cos(y)*np.cos(p),np.sin(y)*np.cos(p),np.sin(p)]);R=np.cross(f,[0,0,1]);R/=np.linalg.norm(R);U=np.cross(R,f)
    a,b=np.cos(r)*R+np.sin(r)*U,-np.sin(r)*R+np.cos(r)*U
    return np.stack([a,-b,f])   # rows x right, y down, z forward
def shot(C,R,f,w,h,src='pts/cap8.npy',near=.4):
    global P
    if P is None:P=np.load(src,mmap_mode='r')
    z=np.full(w*h,99.,'f4');I=np.zeros(w*h,'f4');X=np.zeros((w*h,3),'f4')
    for a in range(0,len(P),3_000_000):
        p=np.asarray(P[a:a+3_000_000]);q=(p[:,:3]-C)@R.T;k=q[:,2]>near;p,q=p[k],q[k]
        u=q[:,0]/q[:,2]*f+w/2;v=q[:,1]/q[:,2]*f+h/2;k=(u>1)&(u<w-2)&(v>1)&(v<h-2);p,q,u,v=p[k],q[k,2],u[k].astype(int),v[k].astype(int)
        # splat about one point spacing wide
        n=np.clip(np.ceil(.014*f/q).astype(int),1,7)
        for dx in range(7):
            for dy in range(7):
                m=(n>dx)&(n>dy);c=(u[m]+dx-n[m]//2).clip(0,w-1)+(v[m]+dy-n[m]//2).clip(0,h-1)*w;zz=q[m]
                o=np.argsort(-zz,kind='stable');c,zz=c[o],zz[o];ii=np.flatnonzero(m)[o];b=zz<z[c]
                c,zz,ii=c[b],zz[b],ii[b];z[c]=zz;I[c]=p[ii,3];X[c]=p[ii,:3]
    return I.reshape(h,w),z.reshape(h,w),X.reshape(h,w,3)
if __name__=='__main__':
    import sys
    from PIL import Image
    g=dict(a.split('=') for a in sys.argv[2:]);v=[float(t) for t in g['p'].split(',')]
    w,h=map(int,g.get('s','660x1000').split('x'));f=float(g.get('f',28/23.7*1000))
    I,z,X=shot(np.array(v[:3]),look(*v[3:]),f,w,h);Image.fromarray((np.clip((I-110)/100,0,1)*255).astype('u1')).save(sys.argv[1])
