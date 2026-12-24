import numpy as np,cv2,time
from scipy import ndimage as nd
t0=time.time();P=np.load('all/pass.npy');P=P[(P[:,0]>12.9)&(P[:,0]<23.8)&(P[:,2]<2.4)&(P[:,2]>-2.4)]
sl=.0448;c,s=np.cos(np.arctan(sl)),np.sin(np.arctan(sl));A=P[:,0]*c+P[:,1]*s;B=-P[:,0]*s+P[:,1]*c;Z=P[:,2];I=P[:,3]
def peak(x,lo,hi): h,e=np.histogram(x[(x>lo)&(x<hi)],np.arange(lo,hi,.01));i=h.argmax();return e[i]+.005
z=(Z>1.65)&(Z<2.0);bs=peak(B[z],-.6,.3);bn=peak(B[z],2.3,3.2);m=(B>bs+.3)&(B<bn-.3);zc=peak(Z[m],2.0,2.4);zf=np.median(Z[m&(Z<-1.7)&(Z>-2.2)]);z=(Z>1.6)&(Z<2.0)&m;aw=peak(A[z],12.9,14);ae=peak(A[z],22.9,23.8);print('walls',bs,bn,'ends',aw,ae,'z',zf,zc,len(P))
S=4096;R=330;atlas=np.zeros((S,S,3),'f4');Vs=[];Ts=[];Us=[];n=0
xyz=lambda a,b,z:np.stack([a*c-b*s,a*s+b*c,z],-1)
lo,hi=np.percentile(I[(Z>-1.5)&(Z<1.6)],[2,98]);print('I',lo,hi)
def grain(sh,k,seed): return cv2.resize(np.random.default_rng(seed).normal(0,1,(sh[0]//k+2,sh[1]//k+2)).astype('f4'),(sh[1],sh[0]),interpolation=cv2.INTER_CUBIC)
def light(a,b,z): return .74+.55*np.exp(-np.abs(a-aw)/1.5)*np.exp(-((b-(bs+bn)/2)/2.4)**2)+.45*np.exp(-np.abs(ae-a)/1.4)-.10*np.clip((z-1.0)/1.2,0,1)
STONE=(np.array([84,72,58.]),np.array([206,190,162.]));SEP=(np.array([44,36,30.]),np.array([226,211,182.]));SLAB=(np.array([66,62,57.]),np.array([176,166,148.]));CEIL=(np.array([128,116,98.]),np.array([176,163,140.]));WOOD=(np.array([52,38,28.]),np.array([122,92,64.]))
def face(name,x,y,d,sel,X,Y,out,box,r,maxd,pic=(),leaf=(),mir=False,tone=STONE,hf=True,holes=(),frame=()):
    """x across, y up, d in front of the wall (towards the room); out(x,y,d) -> room place"""
    global n
    q=np.flatnonzero(sel&(x>X[0])&(x<X[1])&(y>Y[0])&(y<Y[1])&(d<maxd)&(d>-.75));x,y,d,i=x[q],y[q],d[q],I[q]
    g=.03;w=int(round((X[1]-X[0])/g));h=int(round((Y[1]-Y[0])/g));gx=(X[1]-X[0])/w;gy=(Y[1]-Y[0])/h
    if hf:
        f=.015;W2,H2=int((X[1]-X[0])/f)+1,int((Y[1]-Y[0])/f)+1;ix=((x-X[0])/f).astype(int);iy=((Y[1]-y)/f).astype(int);k=iy*W2+ix;o=np.lexsort((-d,k));k_,st,ct=np.unique(k[o],return_index=True,return_counts=True);D=np.full(H2*W2,np.nan,'f4');D[k_]=d[o][st+np.minimum(ct//5,ct-1)];D=D.reshape(H2,W2)
        for a0,a1,z0,z1,v in leaf: gxx=X[0]+(np.arange(W2)+.5)*f;gyy=Y[1]-(np.arange(H2)+.5)*f;D[np.ix_((gyy>z0)&(gyy<z1),(gxx>a0)&(gxx<a1))]=v
        bad=np.isnan(D);j=nd.distance_transform_edt(bad,return_distances=False,return_indices=True);D=D[tuple(j)];O=nd.grey_opening(D,(1,9));O=np.minimum(O,D);D=np.where(D-O>.05,O,D);O=nd.grey_opening(D,(7,1));D=np.where(D-O>.06,O,D);D=nd.median_filter(D,7);D=np.where(np.abs(D)<.02,D*.7,D);D=np.maximum(D,-.13);yy=Y[1]-(np.arange(H2)+.5)*f;D=np.minimum(D,np.where(yy>-.25,.2,.45)[:,None]);xx=X[0]+(np.arange(W2)+.5)*f;D=D*np.clip((np.minimum(xx-X[0],X[1]-xx)-.04)/.2,0,1).astype('f4')
    else: D=np.zeros((2,2),'f4')
    # picture
    pw,ph=int((X[1]-X[0])*r),int((Y[1]-Y[0])*r);dd=cv2.resize(D,(pw,ph),interpolation=cv2.INTER_LINEAR);px=((x-X[0])*r).astype(int).clip(0,pw-1);py=((Y[1]-y)*r).astype(int).clip(0,ph-1);k=np.abs(d-dd[py,px])<(.035 if hf else .03);A_=np.bincount(py[k]*pw+px[k],i[k],minlength=pw*ph).reshape(ph,pw);N_=np.bincount(py[k]*pw+px[k],minlength=pw*ph).reshape(ph,pw).astype('f4')
    v=np.zeros((ph,pw),'f4');done=np.zeros((ph,pw),bool)
    for sg in(0,.8,1.6,3,6,14,40):
        a_,n_=(A_,N_) if sg==0 else (cv2.GaussianBlur(A_,(0,0),sg),cv2.GaussianBlur(N_,(0,0),sg));ok=(n_>(.99 if sg==0 else .02))&~done;v[ok]=(a_/np.maximum(n_,1e-6))[ok];done|=ok
    hole=cv2.GaussianBlur((N_>0).astype('f4'),(0,0),6)<.12;v[~done]=np.median(v[done]);v=cv2.GaussianBlur(v,(0,0),.7)
    # far blank places : a grain of stone instead of a smear
    gr=(grain(v.shape,14,3)*.5+grain(v.shape,5,4)*.35);v=np.where(cv2.GaussianBlur(hole.astype('f4'),(0,0),4)>.5,cv2.GaussianBlur(v,(0,0),12)+gr*(hi-lo)*.12,v)
    t=np.clip((v-lo)/(hi-lo),0,1);t=(np.clip(.60+(t-cv2.GaussianBlur(t,(0,0),45))*1.9+(cv2.GaussianBlur(t,(0,0),45)-.7)*.5,0,1) if tone is not CEIL else t)[...,None];C=tone[0]+(tone[1]-tone[0])*t;gx_=X[0]+(np.arange(pw)+.5)/r;gy_=Y[1]-(np.arange(ph)+.5)/r
    big=grain(v.shape,120,7)[...,None]*.035+grain(v.shape,3,8)[...,None]*.02;C=C*(1+big)
    for a0,a1,z0,z1 in pic:
        w_=np.ix_((gy_>z0)&(gy_<z1),(gx_>a0)&(gx_<a1));tt=cv2.GaussianBlur(v,(0,0),1.5)[w_];l,u=np.percentile(tt,[1,99]);tt=np.clip((tt-l)/(u-l),0,1)[...,None]**.9;C[w_]=SEP[0]+(SEP[1]-SEP[0])*tt
    for a0,a1,z0,z1,_ in leaf:
        w_=np.ix_((gy_>z0)&(gy_<z1),(gx_>a0)&(gx_<a1));xx=np.broadcast_to(gx_[(gx_>a0)&(gx_<a1)][None],C[w_].shape[:2]);gg=cv2.GaussianBlur(np.random.default_rng(2).normal(0,1,xx.shape).astype('f4'),(0,0),sigmaX=1.2,sigmaY=60);gg/=gg.std();C[w_]=(WOOD[0]*.45+WOOD[1]*.55)*(1+.13*gg[...,None])*np.where(((xx-a0)%.2)<.012,.45,1)[...,None]
    XX,YY=np.meshgrid(gx_,gy_);L=out(XX,YY,dd,True);C=C*L[...,None]
    # what stands out throws a soft shade
    if hf: sh=np.clip(cv2.GaussianBlur(dd,(0,0),r*.06)-dd,0,.25);C=C*(1-np.clip(sh*2.2,0,.45))[...,None]
    x0,y0=box;atlas[y0:y0+ph,x0:x0+pw]=C
    # mesh
    gx2,gy2=(w,h) if hf else (max(int((X[1]-X[0])/.5),1),max(int((Y[1]-Y[0])/.5),1));U,V_=np.meshgrid(np.linspace(0,1,gx2+1),np.linspace(0,1,gy2+1));Dg=cv2.remap(D,(U*(D.shape[1]-1)).astype('f4'),(V_*(D.shape[0]-1)).astype('f4'),1) if hf else U*0
    pos=out(X[0]+U*(X[1]-X[0]),Y[1]-V_*(Y[1]-Y[0]),Dg,False).reshape(-1,3);uvs=np.stack([(x0+1+U*(pw-2))/S,(y0+1+V_*(ph-2))/S],-1).reshape(-1,2);id=np.arange((gx2+1)*(gy2+1)).reshape(gy2+1,gx2+1);qd=np.stack([id[:-1,:-1],id[:-1,1:],id[1:,1:],id[1:,:-1]],-1).reshape(-1,4)
    ce=pos[qd].mean(1);keep=np.ones(len(qd),bool);Uc=(X[0]+(U[:-1,:-1]+.5/gx2)*(X[1]-X[0])).ravel();Vc=(Y[1]-(V_[:-1,:-1]+.5/gy2)*(Y[1]-Y[0])).ravel()
    for h_ in holes: keep&=~h_(Uc,Vc)
    qd=qd[keep];T=np.concatenate([qd[:,[0,1,2]],qd[:,[0,2,3]]])
    if mir: T=T[:,::-1]
    Vs.append(pos);Us.append(uvs);Ts.append(T+n);n+=len(pos);print(name,pw,ph,'tris',len(T),'blank',hole.mean().round(3),round(time.time()-t0,1),flush=True)
def lt(f):
    def g(x,y,d,L):
        a,b,z=f(x,y,d);return light(a,b,z) if L else xyz(a,b,z)
    return g
a_of=lambda u,b:(u*c+(u*sl+b)*s)            # a place along the walls from its u
pn=[(u0,u1,z0,z1) for u0,u1,z0,z1 in((14.52,16.08,.0,1.58),(16.54,18.08,.0,1.58),(18.82,20.36,.0,1.58),(20.92,22.47,.0,1.6),(14.68,15.92,-.86,0),(19.28,20.97,-1.36,-.2),(20.98,22.27,-.86,0),(16.86,17.32,-1.6,-.5))]
ps=[(21.68,23.32,-.05,1.62),(19.86,20.88,-.05,1.62),(16.28,17.32,-.05,1.62),(13.83,15.42,-.2,1.42),(21.96,23.25,-.88,-.03),(19.76,21.02,-.88,-.03),(16.83,17.35,-1.05,-.35),(15.48,16.7,-1.05,-.12)]
F_=lambda q,b:[(a_of(x[0],b),a_of(x[1],b),x[2],x[3]) for x in q]
W_=int((ae-aw)*R);Hh=int((zc-zf)*R);print(W_,Hh)
face('north',A,Z,bn-B,np.ones(len(A),bool),(aw,ae),(zf,zc),lt(lambda x,y,d:(x,bn-d,y)),(0,0),R,.62,F_(pn,2.6))
dr=[(a_of(17.62,-.2),a_of(19.38,-.2),zf-.1,.31,-.12)]
face('south',-A,Z,B-bs,np.ones(len(A),bool),(-ae,-aw),(zf,zc),lt(lambda x,y,d:(-x,bs+d,y)),(0,Hh+4),R,.62,[(-q[1],-q[0],q[2],q[3]) for q in F_(ps,-.2)],[(-dr[0][1],-dr[0][0],*dr[0][2:])])
face('floor',A,B,Z-zf,Z<zf+.12,(aw,ae),(bs-.16,bn+.16),lt(lambda x,y,d:(x,y,zf+0*x)),(0,2*Hh+8),R,.05,tone=SLAB,hf=False)
face('ceiling',B,A,zc-Z,Z>zc-.12,(bs-.02,bn+.02),(aw,ae),lt(lambda x,y,d:(y,x,zc+0*x)),(W_+6,0),100,.05,tone=CEIL,hf=False)
wo=(A>aw-.35)&(A<aw+.35);x0=W_+6;print('ends width',(bn-bs)*250)
np.savez('passage/w.npz',bs=bs,bn=bn,aw=aw,ae=ae,zf=zf,zc=zc,c=c,s=s)
def opening(sel,flip):   # what the ends leave open, from the density of points in the plane
    f=.03;w=int((bn-bs)/f)+1;h=int((zc-zf)/f)+1;H=np.histogram2d(Z[sel],B[sel],[np.linspace(zf,zc,h+1),np.linspace(bs,bn,w+1)])[0];return H
k1=np.abs(A-aw)<.06;k2=np.abs(A-ae)<.06;h1=opening(k1,0)>0;h2=opening(k2,0)>0
np.savez('passage/ends.npz',h1=h1,h2=h2)
def arch(b0,b1,zs,zt,sg):
    return lambda x,y:(sg*x>bs+b0)&(sg*x<bs+b1)&(y<zs+(zt-zs)*np.sqrt(np.clip(1-((sg*x-bs-(b0+b1)/2)/((b1-b0)/2))**2,0,1)))
rr=250
np.savez('passage/part.npz',n=n)
def endface(name,sel,a0,sg,box,h):
    global n
    # fine flat grid with its opening cut out
    import types
    face(name,sg*B,Z,sg*(A-a0) if sg>0 else (a0-A),sel,(bs,bn) if sg>0 else (-bn,-bs),(zf,zc),lt(lambda x,y,d:(a0+0*x,sg*x,y)),box,rr-8,.06,hf=True,holes=[h])
endface('west',k1,aw,1,(x0,1010),arch(.76,2.33,.17,1.07,1));endface('east',k2,ae,-1,(x0,2060),arch(.60,2.31,.77,1.3,-1))
V=np.concatenate(Vs);T=np.concatenate(Ts);U=np.concatenate(Us)
# faces look into the room
P3=V[T];nm=np.cross(P3[:,1]-P3[:,0],P3[:,2]-P3[:,0]);ce=P3.mean(1);mid=xyz(np.array((aw+ae)/2),np.array((bs+bn)/2),np.array(0.));k=(nm*(mid-ce)).sum(1)
f=0
for Tq in Ts:
    m=slice(f,f+len(Tq));f+=len(Tq)
    if np.sum(k[m]>0)<np.sum(k[m]<0): T[m]=T[m][:,::-1]
u=np.unique(T);ix=np.full(len(V),-1);ix[u]=np.arange(len(u));np.savez('passage/atlas.npz',V=V[u],T=ix[T],uv=U[u]);cv2.imwrite('passage/atlas.png',np.clip(atlas,0,250)[...,::-1].astype('u1'));print(len(u),len(T),V.min(0),V.max(0),time.time()-t0)
