# elevations: depth (m, + outwards) and laser brightness, 2 cm per pixel
import numpy as np,cv2,sys
from pan import PAN
from multiprocessing import Pool
S=.02
def f(n):
    a,b,z0,z1=PAN[n];L=np.hypot(b[0]-a[0],b[1]-a[1]);q=np.load(f'pn-{n}.npy');W,H=int(round(L/S)),int(round((z1-z0)/S));
    X=np.c_[q[:,0],np.ones(len(q))];h=np.histogram(q[:,2],190,(-.95,.95));d0=h[1][h[0].argmax()]+.005;w=np.abs(q[:,2]-d0)<.12;co=np.array([0,d0])
    for t in(.12,.08,.05,.04):w=np.abs(q[:,2]-X@co)<t;co=np.linalg.lstsq(X[w],q[w,2],rcond=None)[0]
    d=q[:,2]-X@co;i=((q[:,0])/S).astype(int);j=((z1-q[:,1])/S).astype(int);k=(i>=0)&(i<W)&(j>=0)&(j<H);id=(j*W+i)[k];d=d[k];I=q[k,3]
    o=np.lexsort((d,id));id=id[o];d=d[o];I=I[o];u,st,c=np.unique(id,return_index=True,return_counts=True)
    D=np.full(W*H,np.nan,'f4');G=np.zeros(W*H,'f4');near=np.abs(d)<.1
    # what lies on the wall first; else the median of what is behind or before
    D[u]=d[st+c//2];G[u]=I[st+c//2];un,sn,cn=np.unique(id[near],return_index=True,return_counts=True);D[un]=d[near][sn+cn//2];G[un]=np.add.reduceat(I[near],sn)/cn
    D=D.reshape(H,W);G=G.reshape(H,W);np.savez(f'pm-{n}.npz',D=D,G=G,co=co)
    ok=np.isfinite(D);lo,hi=np.percentile(G[ok&(np.abs(D)<.1)],[1,99]);g=np.clip((G-lo)/(hi-lo),0,1)*255;sc=2 if W<700 else 1
    hue=np.clip((np.nan_to_num(D)+.5),0,1)*150;C=np.dstack([hue,np.where(np.abs(np.nan_to_num(D))<.08,25,190),np.where(ok,70+.72*g,0)]).astype('u1');C=cv2.cvtColor(C,cv2.COLOR_HSV2BGR);C=cv2.resize(C,None,fx=sc,fy=sc,interpolation=0)
    for s in range(0,int(L)+1):x=int(s/S*sc);cv2.line(C,(x,0),(x,H*sc),(255,255,255) if s%5==0 else (150,150,150),1);cv2.putText(C,str(s),(x+2,12),0,.45,(0,255,255))
    for z in range(int(np.ceil(z0)),int(z1)+1):y=int((z1-z)/S*sc);cv2.line(C,(0,y),(W*sc,y),(150,150,150),1);cv2.putText(C,str(z),(2,y-2),0,.45,(0,255,255))
    cv2.imwrite(f'pm-{n}.png',C);return n,W,H,co.round(3).tolist(),round(float((np.abs(D)<.08).mean()),2)
if __name__=='__main__':
    with Pool(4) as p:
        for r in p.imap(f,sys.argv[1:] or list(PAN)):print(*r)
