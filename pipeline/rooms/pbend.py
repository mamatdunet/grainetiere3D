# the soft bend : where on the photograph each direction really is ; two more rounds of looking, each on the picture already bent
import sys,numpy as np,cv2,time
from pano import *
class Bend:
    def __init__(s,D,dx,sig,pw=.6,w=360):         # smooth field, on a coarse picture of all directions
        g=dirs(w,w//2).reshape(-1,3);k=np.exp((g@D.T-1)/sig**2);f=(k@dx)/(k.sum(1,keepdims=True)+pw);s.f=f.reshape(w//2,w,2).astype('f4');s.w=w
    def __call__(s,d):                           # shift, in widths of the picture
        x=pix(d,s.w,s.w//2).astype('f4');sh=x.shape[:-1];x=x.reshape(-1,2);f=np.pad(s.f,((0,0),(2,2),(0,0)),'wrap');o=np.concatenate([cv2.remap(f,x[i:i+30000,0:1]+2,x[i:i+30000,1:2],1,borderMode=cv2.BORDER_REPLICATE).reshape(-1,2) for i in range(0,len(x),30000)]);return o.reshape(*sh,2)
def where(q,bends,P,w,h):                        # place on the photograph of points of the room
    d=(P-q[3:])@cv2.Rodrigues(q[:3])[0].T;x=pix(d,w,h);return x+sum(b(d) for b in bends)*w
def bent(im,bends,w):                            # the photograph straightened
    d=dirs(w,w//2);H,W=im.shape[:2];x=pix(d,W,H)+(sum(b(d) for b in bends) if bends else 0)*W;m=60;return cv2.remap(np.pad(im,((0,0),(m,m))+((0,0),)*(im.ndim-2),'wrap'),(x[...,0]%W+m).astype('f4'),x[...,1].astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def load(n):
    z=np.load(f'gm/{n}.final.npz');i=0;b=[]
    while f'D{i}' in z:b.append(Bend(z[f'D{i}'],z[f'x{i}'],float(z[f's{i}'])));i+=1
    return z['q'],b
if __name__=='__main__':
    from prefine import *
    n=sys.argv[1];t0=time.time();A=np.load(F[n],mmap_mode='r');A=np.asarray(A[::max(1,len(A)//9_000_000)])[:,:4];b0=np.load(f'gm/{n}.bend.npz');q=b0['q'];W=1800;im=cv2.resize(cv2.imread(f'gm/{n}.jpg'),(3600,1800),interpolation=3);g,m,Z=splat(A,q,W);L=np.clip(g/np.percentile(g[m>0],98),0,1)*255
    S=[(b0['d'],b0['dx'],.30)];B=[Bend(*S[0])]
    for rad,half,thr,sg in((12,17,.40,.20),(8,15,.42,.13),(6,14,.45,.10)):
        ph=cv2.createCLAHE(3,(12,6)).apply(cv2.cvtColor(bent(im,B,W),6));k=pairs(L.astype('f4'),Z,ph,W,rad,half,1.3,thr,12);dx=k[:,2:4]-k[:,:2];D=ray(k[:,0],k[:,1],W);c=D@D.T;ok=np.zeros(len(k),bool)
        for i in range(len(k)):
            nb=np.argsort(-c[i])[:12];ok[i]=np.hypot(*(dx[i]-np.median(dx[nb],0)))<2
        print(n,len(k),'kept',ok.sum(),'off by',np.median(np.hypot(*dx[ok].T)).round(2),round(time.time()-t0),flush=True);S.append((D[ok],dx[ok]/W,sg));B.append(Bend(*S[-1]))
    np.savez(f'gm/{n}.final.npz',q=q,**{f'D{i}':s[0] for i,s in enumerate(S)},**{f'x{i}':s[1] for i,s in enumerate(S)},**{f's{i}':s[2] for i,s in enumerate(S)})
    p=bent(im,B,W);l=L.astype('u1');y,x=np.mgrid[0:W//2,0:W];k=((x//75+y//75)%2==0);p[k]=np.repeat(l[...,None],3,2)[k];cv2.imwrite(f'pc-{n}.jpg',p)
