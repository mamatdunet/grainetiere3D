import numpy as np,cv2
from gr import *;from sc import uv
g,tail=ground() if not __import__('os').path.exists('ground0.bin') else (None,None)
import shutil,os
if g is not None: shutil.copy(F,'ground0.bin')
b=np.fromfile('ground0.bin','u1');g=b[:W*H*9].view(G).reshape(H,W).copy();tail=b[W*H*9:]
i,j=np.meshgrid(np.arange(W),np.arange(H));p=uv(np.stack([X0+i*ST,Y0+j*ST,i*0.],-1).astype('f8'));u,v=p[...,0],p[...,1]
I=np.load('court-i.npy');n=np.load('court-n.npy');I=np.where(n>0,I,np.nan);J=cv2.blur(np.nan_to_num(I,nan=0),(5,5))/np.maximum(cv2.blur((n>0).astype('f8'),(5,5)),1e-6);J=np.where(J>0,J,175)
X=((u+24)*20).astype('f4');Y=((32-v)*20).astype('f4');q=cv2.remap(J.astype('f4'),X,Y,1,borderValue=175)
sm=cv2.remap(cv2.GaussianBlur(J.astype('f4'),(0,0),30),X,Y,1,borderValue=175);t=np.clip((q-sm)/14,-1,1)
def poly(P): 
    m=np.zeros((H*4,W*4),'u1');P=np.array(P,'f8');C,Q=.94552,.32556;x=P[:,0]*C+P[:,1]*Q;y=-P[:,0]*Q+P[:,1]*C;cv2.fillPoly(m,[np.round(np.stack([(x-X0)/ST*4+1.5,(y-Y0)/ST*4+1.5],1)).astype('i4')],255);return cv2.resize(m,(W,H),interpolation=cv2.INTER_AREA)/255.
def line(P,w):
    P=np.array(P,'f8');d=np.full((H,W),9e9)
    for a,b_ in zip(P[:-1],P[1:]):
        e=b_-a;s=np.clip(((u-a[0])*e[0]+(v-a[1])*e[1])/(e@e),0,1);d=np.minimum(d,np.hypot(u-a[0]-s*e[0],v-a[1]-s*e[1]))
    return np.clip((w-d)/ST+.5,0,1)
yard=(u>-16.2)&(u<11.9)&(v>-13.6)&(v<29.4)
A=g['a'].astype('f4');gr=(A[...,1]>A[...,0]*1.08)&(g['k']<60)
bad=yard&~(gr&(cv2.erode(gr.astype('u1'),np.ones((5,5)))>0));fill=cv2.inpaint(g['a'].copy(),bad.astype('u1'),5,cv2.INPAINT_TELEA);A=np.where(bad[...,None],fill,A).astype('f4');K=np.where(bad,0,g['k']).astype('f4')
SL=np.array([141,139,133.]);GV=np.array([164,155,137.]);SB=np.array([176,161,134.]);BD=np.array([98,84,62.])
def put(m,c,amp):
    global A,K
    col=np.clip(c*(1+amp*t)[...,None],0,255);A=A*(1-m[...,None])+col*m[...,None];K=np.maximum(K,m*255)
put(poly([(-14.8,28),(-13.9,22.3),(-12.4,26.2),(8.6,26.3),(8.6,28.1),(-14.6,28.1)]),GV,.10)
put(poly([(8.45,10),(8.35,28.1),(11.0,28.1),(11.6,20),(11.9,10)]),GV,.10)
put(poly([(8.7,-.2),(8.5,10.3),(11.9,10.3),(12.3,-3.2),(8.7,-3.2)]),SL,.22)
put(poly([(-20.6,-3.7),(-20.6,-.3),(-17,-.35),(8.8,.3),(12.4,.3),(12.4,-3.4),(-15,-3.7)]),SL,.22)
put(poly([(-5.25,-3.4),(-5.35,-13.8),(-2.0,-13.8),(-2.25,-3.4)]),SB,.06)
for x in(-5.2,-2.2): put(line([(x,-3.4),(x-.05,-13.5)],.16),SL*.92,.2)
put(line([(-17.6,21.2),(-15.5,20.95),(-13.2,20.05),(-9,17.75),(-4,15.35),(1,12.85),(6,10.6),(8.9,9.35)],.48),SL*1.05,.18)
put(poly([(11.6,1.0),(11.6,2.75),(24.9,3.35),(24.9,1.2)]),SL*.93,.2)
gal=(u>-22)&(u<-16.1)&(v>-4.4)&(v<23.8)&(K>200)&(A.max(-1)<118);A=np.where(gal[...,None],np.clip(np.array([113,111,106.])*(1+.2*t)[...,None],0,255),A);print('gallery cells',gal.sum())
o=g.copy();o['a']=np.round(A).astype('u1');o['k']=np.round(K).astype('u1')
np.concatenate([o.reshape(-1).view('u1'),tail]).tofile(F);print(os.path.getsize(F),(o['k']!=g['k']).sum())
