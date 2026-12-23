import numpy as np,cv2,time,sys
from scipy import ndimage
from scipy.spatial import cKDTree
t0=time.time();rng=np.random.default_rng(3)
z=np.load('cap/texels.npz');P,N,idx=z['P'],z['N'],z['idx'];I=np.load('cap/inten.npy');sup=np.load('cap/sup.npy');n=len(P);u,v,h=P.T
K=('6672','6670','6669','6671','6667','6668','360')
COL=((16.42,10.80),(19.685,10.955),(16.566,7.541),(19.825,7.682));FZ=-1.975
dS=v-(4.25+.0427*(u-16.7));dN=(14.11+.0427*(u-16.26))-v;dE=(23.13-.0494*(v-7.86))-u;dW=u-(13.24-.0459*(v-7.6))
# ---- what each texel is : 0 wall, 1 cut stone (columns, ribs, piers), 2 rough vault, 3 window bays, 4 glass, 5 floor
cl=np.zeros(n,'u1');hi=h>.12;cl[hi]=2;cl[(dN<.09)&hi&(h<1.95)]=0;cl[(dS<.09)&hi]=0;cl[(dE<.09)&hi]=0;cl[(dW<.09)]=1;cl[(dW<-.02)]=1
keys=[(15.0,5.875),(18.34,6.03),(21.56,6.15),(14.81,9.09),(18.1,9.29),(21.4,9.41),(14.66,12.4),(17.96,12.61),(21.26,12.7)]
W_=[(13.25,7.5),(13.1,10.65)];Sx=[(16.7,4.3),(19.98,4.45)];Nx=[(16.26,14.1),(19.54,14.2)];Ex=[(23.1,7.86),(22.95,11.1)];cor=[(13.35,4.2),(23.2,4.6),(13.0,13.95),(22.8,14.35)]
grid=[[cor[0],Sx[0],Sx[1],cor[1]],[W_[0],COL[2],COL[3],Ex[0]],[W_[1],COL[0],COL[1],Ex[1]],[cor[2],Nx[0],Nx[1],cor[3]]]
seg=[]
for i in range(3):
    for j in range(3):
        k=keys[i*3+j]
        for a in(grid[i][j],grid[i][j+1],grid[i+1][j],grid[i+1][j+1]): seg.append((a,k))
for i in(1,2):
    for j in range(3): seg.append((grid[i][j],grid[i][j+1]))
for j in(1,2):
    for i in range(3): seg.append((grid[i][j],grid[i+1][j]))
q=P[hi][:,:2];d=np.full(len(q),9.,'f4')
for a,b in seg:
    a,b=np.array(a),np.array(b);ab=b-a;t=np.clip(((q-a)@ab)/(ab@ab),0,1);d=np.minimum(d,np.hypot(*(q-a-t[:,None]*ab).T))
m=np.flatnonzero(hi);cl[m[(d<.125)]]=1
form=hi&(np.minimum.reduce([dS,dN,dE,dW])>.05)&(np.minimum.reduce([dS,dN,dE,np.where(dW<0,9,dW)])<.20);cl[form]=1
for a,b in COL: cl[(np.hypot(u-a,v-b)<.36)&(h<.6)]=1
for a,b in Sx+Nx+Ex+W_+cor: cl[(np.hypot(u-a,v-b)<.3)&(h>-.3)&(h<.6)&(np.minimum(np.minimum(dS,dN),np.minimum(dE,dW))>.035)]=1
cl[(dE<-.06)]=0;bay=np.zeros(n,bool)
for a,b in((5.5,7.8),(8.45,10.75),(11.65,13.95)): bay|=(v>a)&(v<b)
cl[(dE<-.06)&bay&(h>-1.16)&(h<2.0)]=3
for a,b,zb,zt,g in((6.29,7.0,-1.0,1.44,24.481),(9.17,9.92,-.62,1.55,24.055),(12.43,13.17,-1.0,1.53,24.147)): cl[(np.abs(u-g)<.07)&(v>a-.01)&(v<b+.01)&(h>zb)&(h<zt)&(np.abs(N[:,0])>.6)]=4
cl[(h<FZ+.03)]=5
print('classes',np.bincount(cl),round(time.time()-t0),flush=True)
# ---- slow fields on a 10 cm grid
lo=np.array([11.9,3.9,-2.2]);G=.1;sh=(130,110,48);cell=((P-lo)/G);ci=np.clip(cell.astype(int),0,np.array(sh)-1);flat=np.ravel_multi_index(ci.T,sh)
def slow(val,w,s,prior=None,pw=0):
    A=ndimage.gaussian_filter(np.bincount(flat,w*val,minlength=np.prod(sh)).reshape(sh),s);B=ndimage.gaussian_filter(np.bincount(flat,w,minlength=np.prod(sh)).reshape(sh),s)
    if prior is not None:A=A+pw*prior;B=B+pw
    return ndimage.map_coordinates(A/np.maximum(B,1e-9),(cell-.5).T,order=1,mode='nearest').astype('f4')
has=(I>20)&(sup<.03);hp=np.zeros(n,'f4')
for c in(0,1,2,3):
    k=has&(cl==c);l=slow(I,k.astype('f4'),.9);hp[k]=np.log(I[k]/np.maximum(l[k],20))
print('grain',hp[has].std(),round(time.time()-t0),flush=True)
# ---- the photographs, made to agree
see={}
for k in K:
    s=np.load(f'cap/see-{k}.npz');c=np.log((s['col'].astype('f4')/255)**2.2+.004);ok=(s['col'].max(1)<250)&(s['w']>.002);
    if k=='360':                                 # the columns, lit from one side there, keep to the other photographs
        q=s['j'];ok&=~((np.min([np.hypot(u[q]-a,v[q]-b) for a,b in COL],axis=0)<.50)&(h[q]<.8));fz=np.where(np.min([np.hypot(u[q]-a,v[q]-b) for a,b in COL],axis=0)<.75,np.clip((h[q]-.8)/.9,0,1),1).astype('f4')
    else: ok&=s['col'].max(1)<236
    see[k]=(s['j'][ok],c[ok],s['w'][ok]*(fz[ok] if k=='360' else 1))
rows=[];rhs=[];wt=[]
full={k:np.full(n,-1,'i4') for k in K}
for k in K: full[k][see[k][0]]=np.arange(len(see[k][0]))
for a in range(7):
    for b in range(a+1,7):
        j=np.flatnonzero((full[K[a]]>=0)&(full[K[b]]>=0)&(cl<3));print(K[a],K[b],len(j),end=' ; ')
        if len(j)<4000:continue
        d=np.median(see[K[a]][1][full[K[a]][j]]-see[K[b]][1][full[K[b]][j]],axis=0);r=np.zeros(7);r[a]=1;r[b]=-1;rows.append(r*len(j)**.25);rhs.append(-d*len(j)**.25)
rows.append(np.r_[np.zeros(6),1]*100);rhs.append(np.zeros(3));g=np.linalg.lstsq(np.array(rows),np.array(rhs),rcond=None)[0];print('\ngains',np.exp(g).round(2).tolist(),flush=True)
S=np.zeros((n,3),'f4');Wt=np.zeros(n,'f4');Mx=np.zeros(n,'f4')
for i,k in enumerate(K):
    j,c,w=see[k];w4=w**2;S[j]+=(c+g[i].astype('f4'))*w4[:,None];Wt[j]+=w4;Mx[j]=np.maximum(Mx[j],w)
B=np.zeros(4096*4096,'f4');B[idx]=1;Q=np.zeros(4096*4096,'f4');Q[idx]=np.clip((Mx-.004)/.05,0,1)
blur=lambda a:cv2.GaussianBlur(cv2.boxFilter(a.reshape(4096,4096),-1,(9,9)),(0,0),4)
q=(blur(Q)/np.maximum(blur(B),1e-3)).reshape(-1)[idx];Mx=np.where(q<.35,0,Mx);soft_=np.clip((q-.35)/.45,0,1);del B,Q
chairs=(np.abs(dS)<.12)&(h<-1.0);chairs|=(np.abs(dE)<.12)&(h<-1.42);Mx[chairs]=0
OBJ=np.zeros(n,bool)                             # what stood against the walls and left a trace of its outline
for d_,x_,a,b,lo,hi in ((dS,u,20.8,23.4,-1.2,.15),(dN,u,21.7,22.95,-2,-.3),(dE,v,4.3,5.5,-1.6,1.05)): OBJ|=(np.abs(d_)<.13)&(x_>a)&(x_<b)&(h>lo)&(h<hi)
OBJ&=cl!=4;Mx[OBJ]=0
seen=Mx>.004;S[seen]/=Wt[seen][:,None];conf=np.clip((Mx-.004)/.05,0,1)*soft_;print('seen',seen.mean(),conf.mean(),round(time.time()-t0),flush=True)
del see,full
# overall balance : granite of the columns, a warm grey
gr=seen&(cl==1)&(conf>.5);m=np.median(S[gr],axis=0);want=np.log(np.array([1.10,1.0,.86]));cur=m-m.mean();S[seen]+=(want-want.mean()-cur)*.35;print('granite',np.exp(np.median(S[gr],axis=0)))
near=np.min([np.hypot(u-a,v-b) for a,b in COL],axis=0);col=(cl==1)&(near<.42)&(h<.9);al=np.clip((.9-h)/.5,0,1)*col
for c,k,A_ in((1,col,.92),(1,(cl==1)&~col,.6),(3,cl==3,.45),(0,cl==0,.4),(2,cl==2,.4)):
    s=k&seen
    m=np.median(S[s&(conf>.4)],axis=0);w=(s*conf).astype('f4')
    if c==1: m=m*.4+np.median(S[seen&(cl==1)&(conf>.4)],axis=0)*.6
    f=np.stack([slow(S[:,a],w,1.6,m[a],.5) for a in range(3)],1);e_=f[s]-m;l_=e_.mean(1,keepdims=True);S[s]-=A_*l_+max(A_,.8)*(e_-l_)
print('levelled',round(time.time()-t0),flush=True)
# ---- the stone nobody photographed : same stone, laser grain
out=np.zeros((n,3),'f4')
for c in(0,1,2,3):
    k=cl==c;s=k&seen&(conf>.4)
    if s.sum()<3000: print('few',c,s.sum());continue
    Lum=S.mean(1);pri=np.median(S[s],axis=0);low=np.stack([slow(S[:,a],(s*1.).astype('f4'),6,pri[a],.6) for a in range(3)],1);fast=np.stack([slow(S[:,a],(s*1.).astype('f4'),.9) for a in range(3)],1)
    j=np.flatnonzero(s&has);j=j[rng.integers(0,len(j),min(len(j),400000))];det=S[j]-fast[j];lum=det.mean(1)
    qs=np.linspace(.002,.998,200);x=np.quantile(hp[j],qs);y=np.quantile(lum,qs)*{0:.6,1:.6,2:.8,3:.6}[c]
    r=np.corrcoef(hp[j],lum)[0,1];ch=[np.polyfit(lum,det[:,a]-lum,1)[0] for a in range(3)]
    near=np.stack([slow(np.where(s,S[:,a]-low[:,a],0).astype('f4'),(s*1.).astype('f4'),1.1,0,.15) for a in range(3)],1)
    near+=np.stack([slow(np.where(s,S[:,a]-low[:,a]-near[:,a],0).astype('f4'),(s*1.).astype('f4'),.45,0,.08) for a in range(3)],1)
    e=np.interp(hp[k],x,y);e[~has[k]]=0;out[k]=low[k]+near[k]+e[:,None]*(1+np.array(ch,'f4'));print('class',c,'link laser/photo',round(float(r),2),'chroma',np.round(ch,2),flush=True)
    # weak link: stones keep their grain, photo detail keeps its own
f=(cl<4)&(conf>0);out[f]=out[f]*(1-conf[f][:,None])+S[f]*conf[f][:,None]
# hidden by furniture : the same wall, one bay away
bad=(cl<4)&~has&(conf<.6);good=(cl<4)&~bad;mm=np.median(out[good&(cl==0)],axis=0);FL=np.stack([slow(out[:,a],(good*1.).astype('f4'),1.6,mm[a],.05) for a in range(3)],1);print('hidden',bad.mean(),flush=True)
for w,(dd,ax) in {'S':(dS,(1,.0427,0)),'N':(dN,(1,.0427,0)),'E':(dE,(-.0494,1,0)),'W':(dW,(-.0459,1,0))}.items():
    k=np.flatnonzero(bad&(np.abs(dd)<.13)&(h<1.3));gd=np.flatnonzero(good&(np.abs(dd)<.13)&(h<1.5));
    if len(k)==0 or len(gd)==0:continue
    gd=gd[rng.random(len(gd))<.8];T=cKDTree(P[gd]);ax=np.array(ax)
    for s_,dz in((-3.28,0),(3.28,0),(-1.5,.0),(1.5,0),(-.75,.1),(.75,.1),(-2.3,.2),(2.3,.2),(-6.5,0),(6.5,0),(-.4,.3),(.4,.3),(0,.5),(-3.3,-.4),(3.3,.4),(-1.1,.3),(1.1,.3),(-5,0),(5,0),(-4,.2),(4,.2),(0,.8),(-2,.6),(2,.6),(-.9,-.2),(.9,-.2)):
        if len(k)==0:break
        d,i=T.query(P[k]+ax*s_+[0,0,dz],distance_upper_bound=.05,workers=2);o=np.isfinite(d);src=gd[i[o]];out[k[o]]=out[src]-FL[src]+FL[k[o]];bad[k[o]]=False;k=k[~o]
    print(w,'left',len(k),flush=True)
out[bad]=FL[bad]+rng.normal(0,.05,(bad.sum(),1))
# floor : the sisal carpet of the photographs, and the shade along the walls
fl=cl==5;a,b=u[fl],v[fl];tex=lambda f,s:np.sin(a*f+s)*np.sin(b*f*1.03+s*2);ns=rng.normal(0,1,fl.sum()).astype('f4')
base=np.log(np.array([.235,.185,.150]));e=.10*np.sin((a+b)*420)*np.sin((a-b)*420)+.05*ns+.05*tex(3.1,1.)+.04*tex(7.7,2.)
near=np.minimum(np.minimum(dS[fl],dN[fl]),np.minimum(dE[fl],np.where(dW[fl]<0,1,dW[fl])))
for c in COL: near=np.minimum(near,np.hypot(a-c[0],b-c[1])-.27)
e=e-.55*np.exp(-np.maximum(near,0)/.16);out[fl]=base+e[:,None]
# where the 360° picture sees it, the carpet itself ; next to it the drawn one takes its tint
z=np.load('cap/see-sol.npz');J=z['j'];cs=np.log((z['col'].astype('f4')/255)**2.2+.004);mc=np.median(cs,axis=0);cs=mc-.45+(cs-mc)*np.array([.72,.72,.72])+(cs-mc).mean(1,keepdims=True)*0;ws=z['w']*(z['col'].max(1)<238);W5=np.zeros(n,'f4');W5[J]=ws;W5[cl!=5]=0;D5=np.zeros((n,3),'f4');D5[J]=cs-out[J];b5=(W5>.6).astype('f4');md=np.median(D5[b5>0],axis=0);print('carpet seen',b5[fl].mean(),np.exp(md))
sl=np.stack([slow(D5[:,q]*b5,b5,1.0,md[q],.15) for q in range(3)],1);out[fl]+=sl[fl];out[J]=out[J]*(1-W5[J][:,None])+cs*W5[J][:,None]
# glass : daylight through small leaded panes
gl=cl==4;ys,zs=v[gl],h[gl];p=(ys-.18*np.round(ys/.18));lead=np.minimum(np.abs(p),np.abs(zs-.155*np.round(zs/.155)))<.0045;bar=np.abs(zs-.46*np.round(zs/.46))<.012
out[gl]=np.log(np.where((lead|bar)[:,None],np.array([.10,.11,.11]),np.array([.80,.86,.86])*np.exp(.10*np.sin(np.round(ys/.18)*5.1+np.round(zs/.155)*3.7))[:,None]))
from kit import shade
K5=np.maximum(np.where(cl==5,W5,0),np.clip(Mx*8,0,1)*(cl!=5));L=(np.exp(out)-.004)*(1-(1-shade(P,N,'meuc/shape.npz'))*(1-K5))[:,None]**1.8;np.save('cap/lin.npy',L.astype('f4'));np.save('cap/class.npy',cl)
rgb=(np.clip(L*float(sys.argv[1] if len(sys.argv)>1 else 1.),0,1)**(1/2.2)*255+.5).astype('u1')
A=np.zeros((4096*4096,3),'u1');A[idx]=rgb;f=np.ones(4096*4096,'u1');f[idx]=0;A=A.reshape(4096,4096,3);_,(yy,xx)=ndimage.distance_transform_edt(f.reshape(4096,4096),return_indices=True);A=A[yy,xx]
cv2.imwrite('cap/atlas.png',A[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1]);print('done',round(time.time()-t0))
