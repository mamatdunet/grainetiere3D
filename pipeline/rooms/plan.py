# plans of the rooms : what the laser saw between knee and head, and the photograph's floor, same scale, with a metre grid
import sys,numpy as np,cv2
from pbend import load,where
n=sys.argv[1];F={'tour1':'pts/tour_n1.near.npy','tour2':'pts/tour_n2.near.npy','capitulaire':'pts/cap12.npy'}[n]
A=np.load(F,mmap_mode='r');q,B=load(n);A=np.asarray(A[::max(1,len(A)//12_000_000)])[:,:4];lo,hi=np.percentile(A[:,:2],[.5,99.5],axis=0);k=(np.abs(A[:,:2]-q[3:5])<.12).all(1);
box={'tour1':(-3.1,2.9,-5,2.2),'tour2':(-4,2.8,-4.5,4.6),'capitulaire':(12.8,23.6,3.9,14.6)}[n]
zf={'tour1':None,'tour2':None,'capitulaire':-1.975}[n]
if zf is None:
    from tmap import L
    zf,_,cx,cy=L['tour_n1' if n=='tour1' else 'tour_n2']
r=150 if n!='capitulaire' else 100
if n!='capitulaire' : box=(box[0]+cx,box[1]+cx,box[2]+cy,box[3]+cy)
w,h=int((box[1]-box[0])*r),int((box[3]-box[2])*r);z=A[:,2]-zf;m=(z>.06)&(z<2.3)&(A[:,0]>box[0])&(A[:,0]<box[1])&(A[:,1]>box[2])&(A[:,1]<box[3]);a=A[m];z=z[m]
x=((a[:,0]-box[0])*r).astype(int).clip(0,w-1);y=((box[3]-a[:,1])*r).astype(int).clip(0,h-1);H=np.zeros(w*h,'f4');np.maximum.at(H,y*w+x,z);H=H.reshape(h,w);im=cv2.applyColorMap((H/2.3*255).clip(0,255).astype('u1'),cv2.COLORMAP_TURBO);im[H==0]=255
gx,gy=np.meshgrid((np.arange(w)+.5)/r+box[0],box[3]-(np.arange(h)+.5)/r);P=np.stack([gx,gy,np.full_like(gx,zf)],-1).reshape(-1,3);ph=cv2.imread(f'gm/{n}.jpg');hh,ww=ph.shape[:2];p=where(q,B,P,ww,hh).reshape(h,w,2);o=cv2.remap(np.pad(ph,((0,0),(8,8),(0,0)),'wrap'),(p[...,0]%ww+8).astype('f4'),p[...,1].astype('f4'),1)
for i in (im,o):
    for g in np.arange(np.ceil(box[0]*2)/2,box[1],.5):
        X=int((g-box[0])*r);cv2.line(i,(X,0),(X,h),(0,0,0) if g%1==0 else (150,150,150),1);cv2.putText(i,f'{g:g}',(X+2,10),0,.36,(0,0,255),1)
    for g in np.arange(np.ceil(box[2]*2)/2,box[3],.5):
        Y=int((box[3]-g)*r);cv2.line(i,(0,Y),(w,Y),(0,0,0) if g%1==0 else (150,150,150),1);cv2.putText(i,f'{g:g}',(2,Y-2),0,.36,(0,0,255),1)
    cv2.circle(i,(int((q[3]-box[0])*r),int((box[3]-q[4])*r)),5,(255,0,255),2)
print(n,'floor',zf,'camera',q[3:],box);cv2.imwrite(f'plan-{n}.jpg',np.hstack([im,o]))
