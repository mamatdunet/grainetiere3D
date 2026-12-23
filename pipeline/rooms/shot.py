# textured views of the baked room, from given places or from the photographs' cameras
import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,cv2
from ray import Room
from pview import look
a=np.load('cap/atlas.npz');R=Room(a['V'],a['T']);A=cv2.imread('cap/atlas.png');uv=a['uv']
def pic(C,Rt,f,w,h):
    r=R.cast(C,Rt,f,w,h);p=r['primitive_ids'].numpy();b=r['primitive_uvs'].numpy();k=p!=0xffffffff;t=a['T'][np.where(k,p,0)];c=np.stack([1-b.sum(-1),b[...,0],b[...,1]],-1)[...,None]
    q=((uv[t]*c).sum(-2)*4096-.5).astype('f4');im=cv2.remap(A,q[...,0],q[...,1],cv2.INTER_LINEAR);im[~k]=(200,190,180);return im
if __name__=='__main__':
    if sys.argv[1]=='views':
        o=[pic(C,look(y,p),f,960,600) for C,y,p,f in(((13.8,12.5,-.4),-30,8,520),((22,5.2,-.4),150,8,520),((14,9,-.4),0,3,520),((20.5,9.3,-.4),180,3,520),((17,12.2,-.4),-90,3,520),((18,6,-.4),90,3,520))]
        cv2.imwrite('a.jpg',np.vstack([np.hstack(o[i:i+2]) for i in(0,2,4)]))
    else:
        o=[]
        for k in sys.argv[1:]:
            q=np.load(f'cap/{k}.pose.npy');im=cv2.imread(f'cap/{k}.jpg');h,w=im.shape[:2];s=700/max(w,h);w2,h2=int(w*s),int(h*s);o.append(cv2.copyMakeBorder(np.hstack([cv2.resize(im,(w2,h2),interpolation=cv2.INTER_AREA),pic(q[3:6],cv2.Rodrigues(q[:3])[0],q[6]*s,w2,h2)]),0,700-h2,0,1400-2*w2,cv2.BORDER_CONSTANT))
        cv2.imwrite('a.jpg',np.vstack(o))
