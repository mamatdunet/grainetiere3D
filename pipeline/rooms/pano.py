# 360° pictures : where they were taken from, against the model of the room
import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,cv2
TC=o3d.core.Tensor
DIR={'tour1':'tour_n1','tour2':'tour_n2','capitulaire':'cap','boutique':'shop'}
def dirs(w,h):                                   # to the right on the picture = clockwise seen from above
    x,y=np.meshgrid((np.arange(w)+.5)/w*2*np.pi-np.pi,np.pi/2-(np.arange(h)+.5)/h*np.pi);return np.stack([np.cos(y)*np.cos(x),-np.cos(y)*np.sin(x),np.sin(y)],-1)
def pix(d,w,h):
    d=d/np.linalg.norm(d,axis=-1,keepdims=True);return np.stack([(np.arctan2(-d[...,1],d[...,0])+np.pi)/2/np.pi*w-.5,(np.pi/2-np.arcsin(np.clip(d[...,2],-1,1)))/np.pi*h-.5],-1)
class Model:
    def __init__(s,z,threads=3):
        a=np.load(f'{z}/atlas.npz');s.V,s.T,s.uv=a['V'],a['T'],a['uv'];s.im=cv2.imread(f'{z}/atlas.png');s.sc=o3d.t.geometry.RaycastingScene(nthreads=threads);s.sc.add_triangles(TC(s.V.astype('f4')),TC(s.T.astype('u4')))
        s.fn=np.cross(s.V[s.T[:,1]]-s.V[s.T[:,0]],s.V[s.T[:,2]]-s.V[s.T[:,0]]);s.fn/=np.maximum(np.linalg.norm(s.fn,axis=1,keepdims=True),1e-12)
    def look(s,C,w=1800,R=np.eye(3),light=.0):    # picture and points seen from C ; R turns the room into the camera
        d=dirs(w,w//2)@R;r=np.concatenate([np.broadcast_to(np.array(C),d.shape),d],-1).astype('f4');h=s.sc.cast_rays(TC(r));t=h['t_hit'].numpy();p=h['primitive_ids'].numpy();b=h['primitive_uvs'].numpy();k=np.isfinite(t);tr=s.T[np.where(k,p,0)];q=np.stack([1-b.sum(-1),b[...,0],b[...,1]],-1);uv=(s.uv[tr]*q[...,None]).sum(2)*s.im.shape[0]
        im=cv2.remap(s.im,uv[...,0].astype('f4')-.5,uv[...,1].astype('f4')-.5,cv2.INTER_LINEAR);im[~k]=0;n=s.fn[np.where(k,p,0)]
        return im,np.array(C)+d*np.where(k,t,0)[...,None],np.where(k,t,np.nan),n
if __name__=='__main__':
    n=sys.argv[1];C=[float(x) for x in sys.argv[2].split(',')];im,P,t,_=Model(DIR[n]).look(C);
    for x in range(0,1800,100):cv2.putText(im,str(x),(x,890),0,.4,(255,255,255));cv2.line(im,(x,870),(x,878),(255,255,255))
    for y in range(0,900,100):cv2.putText(im,str(y),(2,y+4),0,.4,(255,255,255))
    cv2.imwrite(f'pn-{n}.jpg',im);np.save(f'pn-{n}.npy',P.astype('f4'))
