# rooms and furniture together, from places other than the photograph's
import sys
from kit import *
from pview import look
def view(ms,C,yaw,pitch,w=960,h=600,f=520):
    y,x=np.mgrid[0:h,0:w];b=np.full((h,w),1e9);o=np.zeros((h,w,3),'u1');R=look(yaw,pitch);d=np.stack([(x-w/2+.5)/f,(y-h/2+.5)/f,np.ones((h,w))],-1)@R;d/=np.linalg.norm(d,axis=-1,keepdims=True)
    for m in ms:
        r=np.concatenate([np.broadcast_to(np.array(C),d.shape),d],-1).astype('f4');q=m.sc.cast_rays(TC(r));t=q['t_hit'].numpy();p=q['primitive_ids'].numpy();g=q['primitive_uvs'].numpy();k=t<b-.002;tr=m.T[np.where(np.isfinite(t),p,0)];a=np.stack([1-g.sum(-1),g[...,0],g[...,1]],-1)[...,None];uv=(m.uv[tr]*a).sum(-2)*len(m.im);im=cv2.remap(m.im,uv[...,0].astype('f4')-.5,uv[...,1].astype('f4')-.5,1);o[k]=im[k];b=np.where(k,t,b)
    return o
VW={'tour1':('tour_n1','meu1',[((-33.0,-15.2,2.95),-40,-12),((-30.2,-18.2,2.95),140,-10),((-30.0,-15.2,2.95),215,-12),((-33.0,-17.3,2.95),20,-12)]),
'tour2':('tour_n2','meu2',[((-32.8,-16.6,7.1),-45,-10),((-30.6,-17.2,7.1),150,-10),((-32.6,-17.6,7.1),50,-8),((-31.4,-15.9,7.1),-90,-8)]),
'cap':('cap','meuc',[((13.8,12.5,-.4),-30,-4),((22.4,9.4,-.2),180,-6),((14,9.3,-.4),0,-4),((17.6,9.4,-.4),40,-6),((17.4,9.4,-.4),-60,-6),((19.6,9.4,-.5),0,-6)])}
if __name__=='__main__':
    for z in sys.argv[1:]:
        r,m,l=VW[z];ms=[Model(r),Model(m)];o=[view(ms,*v) for v in l];cv2.imwrite(f'g-{z}.jpg',np.vstack([np.hstack(o[i:i+2]) for i in range(0,len(o),2)]))
