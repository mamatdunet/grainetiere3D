import numpy as np,cv2,sys,time
# floor, highest ceiling, axis
L={'tour_n0':(-2.62,1.49,-31.05,-16.05),'tour_n1':(1.27,5.6,-31.3,-15.7),'tour_n2':(5.42,11.6,-31.2,-16.3)}
def maps(z,cap=5.2,bt=.02,bz=.02,n=4):
    zf,zc,cx,cy=L[z];A=np.load(f'pts/{z}.near.npy');A=A[(A[:,2]>zf-.05)&(A[:,2]<zc)]
    d=A[:,:2]-[cx,cy];r=np.hypot(*d.T);W=int(2*np.pi*3.3/bt);H=int((zc-zf)/bz);t=((np.arctan2(d[:,1],d[:,0])/2/np.pi)%1*W).astype(int)%W;y=((zc-A[:,2])/bz).astype(int).clip(0,H-1);m=(r<cap)&(A[:,2]>zf+.02)
    j=(y*W+t)[m];q=r[m];g=A[m,3];o=np.lexsort((-q,j));j,q,g=j[o],q[o],g[o];s=np.r_[0,np.flatnonzero(np.diff(j))+1,len(j)];c=np.diff(s);k=c>=n
    R=np.full(H*W,np.nan,'f4');G=np.full(H*W,np.nan,'f4');a=s[:-1][k]+np.minimum((c[k]*.12).astype(int),40)
    R[j[s[:-1][k]]]=q[a];G[j[s[:-1][k]]]=g[a];return A,R.reshape(H,W),G.reshape(H,W),t,y,r
if __name__=='__main__':
    o=[]
    for z in L:
        A,R,G,*_=maps(z);a=cv2.applyColorMap((np.nan_to_num(np.clip((R-1.6)/3.6,0,1))*255).astype('u1'),cv2.COLORMAP_TURBO);a[np.isnan(R)]=0;b=np.nan_to_num(np.clip((G-90)/150,0,1)*255).astype('u1');o+=[a,cv2.cvtColor(b,8)]
        zf,zc,cx,cy=L[z];p=A[(A[:,2]>zf+1.9)];x=((p[:,0]-cx+4.5)*50).astype(int);yy=((cy+4.5-p[:,1])*50).astype(int);k=(x>=0)&(x<450)&(yy>=0)&(yy<450);C=np.full(450*450,-9.,'f4');np.maximum.at(C,(yy*450+x)[k],p[k,2]);cv2.imwrite(f'ce-{z}.png',np.clip((C.reshape(450,450)-zf-2.2)/(zc-zf-2.2)*255,0,255).astype('u1'));del A,_
    w=min(x.shape[1] for x in o);cv2.imwrite('a.jpg',np.vstack(o));cv2.imwrite('b.jpg',np.hstack([cv2.imread(f'ce-{z}.png') for z in L]))
