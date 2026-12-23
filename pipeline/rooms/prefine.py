# finer and finer : small windows of the laser's picture looked for in the photograph, then the place solved again, then a soft bend for what a phone's stitching leaves
import sys,numpy as np,cv2,time
from scipy.optimize import least_squares
from pano import *
from psplat import splat
F={'tour1':'pts/tour_n1.near.npy','tour2':'pts/tour_n2.near.npy','capitulaire':'pts/cap12.npy','boutique':'pts/magasin.near.npy'}
HAND={'tour2':[(300,45,215,70),(805,262,793,250),(998,262,1003,248),(812,360,800,347),(992,360,998,350),(1025,630,1025,640),(1180,420,1188,430),(1380,500,1367,508),(1523,418,1519,427),(1550,418,1551,427),(1550,503,1551,508),(1577,438,1585,450),(1628,438,1635,450),(475,430,447,433),(1199,497,1214,510),(1013,407,1016,406),(290,398,278,407),(435,408,413,415),(190,165,185,178),(353,160,325,175),(497,140,475,150)]}
def ray(x,y,w):
    a=(np.asarray(x)+.5)/w*2*np.pi-np.pi;b=np.pi/2-(np.asarray(y)+.5)/(w/2)*np.pi;return np.stack([np.cos(b)*np.cos(a),-np.cos(b)*np.sin(a),np.sin(b)],-1)
def solve(p,d,q,fs):
    f=lambda q:(((lambda e:e/np.linalg.norm(e,axis=1,keepdims=True))((p-q[3:])@cv2.Rodrigues(q[:3])[0].T)-d)*900/np.pi).ravel()
    r=least_squares(f,q,loss='soft_l1',f_scale=fs);return r.x,np.linalg.norm(f(r.x).reshape(-1,3),axis=1)
def feat(g,s):                                   # edges with their direction, evened out
    g=cv2.GaussianBlur(g.astype('f4'),(0,0),s);x=cv2.Sobel(g,cv2.CV_32F,1,0);y=cv2.Sobel(g,cv2.CV_32F,0,1);m=np.hypot(x,y);n=cv2.GaussianBlur(m,(0,0),14)+.02*m.max()*.2;m/=n;o=np.arctan2(y,x)*2;c=np.minimum(m,3);return np.dstack([c*np.cos(o),c*np.sin(o),c*.5]).astype('f4')
def pairs(L,Z,ph,w,rad,half,smooth,thr,step):
    a=feat(np.pad(L,((0,0),(200,200)),'wrap'),smooth)[:,200:-200];b=feat(np.pad(ph,((0,0),(200,200)),'wrap'),smooth);out=[]
    for y in range(int(w*.03)+half+rad,int(w*.36),step):
        s=1/np.cos((y/w*2-.5)*np.pi);st=int(step*min(s,3))
        for x in range(half,w-half,st):
            if not np.isfinite(Z[y,x]):continue
            t=a[y-half:y+half+1,x-half:x+half+1]
            if t[...,2].std()<.25:continue
            r=cv2.matchTemplate(b[y-half-rad:y+half+rad+1,x+200-half-rad:x+200+half+rad+1],t,cv2.TM_CCOEFF_NORMED);_,v,_,(i,j)=cv2.minMaxLoc(r);r2=r.copy();r2[max(0,j-6):j+7,max(0,i-6):i+7]=-1
            if v>thr and v-r2.max()>.05 and 0<i<2*rad and 0<j<2*rad:out.append((x,y,x+i-rad,y+j-rad,v))
    return np.array(out)
if __name__=='__main__':
    n=sys.argv[1];t0=time.time();A=np.load(F[n],mmap_mode='r');A=np.asarray(A[::max(1,len(A)//9_000_000)])[:,:4];q=np.load(f'gm/{n}.pose.npy');W=1800;im=cv2.imread(f'gm/{n}.jpg');ph=cv2.cvtColor(cv2.resize(im,(W,W//2),interpolation=3),6);ph=cv2.createCLAHE(3,(12,6)).apply(ph)
    if n in HAND:
        Z=np.load(f'gm/{n}.laser.npz')['Z'];h=np.array(HAND[n],float);z=np.array([np.nanmedian(Z[int(b*3000/1800)-4:int(b*3000/1800)+5,int(a*3000/1800)-4:int(a*3000/1800)+5]) for a,b in h[:,:2]]);R=cv2.Rodrigues(q[:3])[0];P=q[3:]+ray(h[:,0],h[:,1],W)*z[:,None]@R;q,e=solve(P,ray(h[:,2],h[:,3],W),q,3);print('by hand',e.round(1),q.round(3))
    for rad,half,sm,thr,fs in((26,26,2.2,.42,3),(14,20,1.6,.42,2),(9,17,1.3,.42,1.5)):
        g,m,Z=splat(A,q,W);g=g.astype('f4');k=pairs(np.clip(g/np.percentile(g[m>0],98),0,1)*255,Z,ph,W,rad,half,sm,thr,16);R=cv2.Rodrigues(q[:3])[0];P=q[3:]+ray(k[:,0],k[:,1],W)*Z[k[:,1].astype(int),k[:,0].astype(int)][:,None]@R;d=ray(k[:,2],k[:,3],W);q,e=solve(P,d,q,fs);print(n,len(k),'median',np.median(e).round(2),'within 4 px',(e<4).mean().round(2),q.round(3),round(time.time()-t0),flush=True)
    # bend : what is left, where neighbours agree
    R=cv2.Rodrigues(q[:3])[0];x0=pix((P-q[3:])@R.T,W,W//2);dx=k[:,2:4]-x0;dx[:,0]=(dx[:,0]+W/2)%W-W/2;D=d;c=D@D.T;ok=np.zeros(len(k),bool)
    for i in range(len(k)):
        nb=np.argsort(-c[i])[:14];md=np.median(dx[nb],0);ok[i]=np.hypot(*(dx[i]-md))<2.5
    ok&=e<14;np.savez(f'gm/{n}.bend.npz',q=q,d=((P-q[3:])@R.T/np.linalg.norm(P-q[3:],axis=1,keepdims=True))[ok],dx=dx[ok]/W);print(n,'kept',ok.sum(),'left',np.hypot(*dx[ok].T).mean().round(2))
