import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,glob,json,shutil,os,time
from scipy.spatial import cKDTree
from sc import *;from gr import *
t0=time.time();rg=np.random.default_rng(5);shutil.rmtree('s4',ignore_errors=True);shutil.copytree('s3','s4')
P,LO,SP,o=load();names=list(o);V=np.concatenate([uv(LO+o[n][0]['p']/65535*SP) for n in names]);D=np.concatenate([o[n][0] for n in names]);off=np.cumsum([0]+[len(o[n][0]) for n in names]);T=np.concatenate([o[n][1]+off[k] for k,n in enumerate(names)])
a=D['a'].astype('f8');green=(D['m']==0)&(a[:,1]>a[:,0]*1.04);u,v,z=V.T;nz=np.abs(D['n'][:,2])/127
wing=(u>9.4)&(u<25.4)&(v>-15.6)&(v<20.6);ben=(u>-22.6)&(u<-10.4)&(v>-15.9)&(v<-3.2);west=(u>-24.8)&(u<-13)&(v>-4.5)&(v<31)&(z<6.5);sth=(u>2.8)&(u<14)&(v>-15.2)&(v<-3);nef=(u>-16)&(u<14)&(v>20)&(v<31.6)&(nz<.6)&(z<4.4)
zone=(wing|ben|west|sth|nef);h=np.zeros(len(V));w=xy(V);h=V[:,2]-height(ground()[0],w[:,0],w[:,1])
fix=green&zone&(h>.12);stone=(D['m']==0)&~green&(a.min(1)>90)&(a.max(1)<190);print('green',green.sum(),'to stone',fix.sum())
S=np.flatnonzero(stone);Ts=cKDTree(V[S]);_,i=Ts.query(V[fix],12,workers=4);D['a'][fix]=np.median(D['a'][S][i],1)
# additions
X=[];F=[];M=[];N=[];n=0
WOOD=np.array([86,64,47]);
def add(x,f,nn,m):
    global n;X.append(x);F.append(f+n);M.append(np.full(len(x),m));N.append(nn);n+=len(x)
for f in sorted(glob.glob('pat3/*.npz')):
    q=np.load(f)
    if len(q['F']): add(q['X'],q['F'],q['N'],int(q['mat']))
# closed leaves behind the two south doors of the shop building
for u0,u1,z1 in((5.3,6.8,.05),(6.9,8.8,.15)):
    y=lambda x:.05*x-14.12+.34
    x=np.array([[u0,y(u0),-2.6],[u1,y(u1),-2.6],[u1,y(u1),z1],[u0,y(u0),z1]],'f4');add(x,np.array([[0,1,2],[0,2,3]]),np.tile([0,-1,0],(4,1)).astype('f4'),1)
X=np.concatenate(X).astype('f8');F=np.concatenate(F);M=np.concatenate(M);N=np.concatenate(N)
E_=np.zeros(len(X),VT);wx=xy(X);E_['p']=np.round((wx-LO)/SP*65535).clip(0,65535)
nw=xy(N);nw/=np.maximum(np.linalg.norm(nw,axis=1),1e-9)[:,None];E_['n']=np.round(nw*127);E_['m']=M
# wooden leaves of doors and gates: by place
door=((X[:,0]>-5.5)&(X[:,0]<-1.7)&(X[:,1]<-12)&(X[:,1]>-15.2)&(X[:,2]<.1))|((X[:,0]>24)&(X[:,1]>16)&(X[:,1]<19.7)&(X[:,2]<1.3)&(X[:,0]<25.3)&(np.abs(N[:,0])>.5)&(X[:,1]>16.1)&(X[:,1]<19.3));E_['m'][door]=1
col=np.zeros((len(X),3));k=E_['m']==0;_,i=Ts.query(X[k],10,workers=4);col[k]=np.median(D['a'][S][i],1)+rg.normal(0,3,(k.sum(),1));k=~k;col[k]=WOOD+rg.normal(0,4,(k.sum(),1))+np.where(door[k],18,0)[:,None];E_['a']=np.clip(np.round(col),0,255)
# light
b=(D['b']/255.)**2;brown=(b[:,0]>b[:,2]*1.25)&(D['m']!=6);print('wrong light',brown.sum())
VA=np.concatenate([V,X]);TA=np.concatenate([T,F+len(V)]);DA=np.concatenate([D,E_]);sc=o3d.t.geometry.RaycastingScene();sc.add_triangles(VA.astype('f4'),TA.astype('u4'))
g=ground()[0];gx,gy=np.meshgrid(X0+np.arange(0,W,2)*ST,Y0+np.arange(0,H,2)*ST);gv=uv(np.stack([gx,gy,g['h'][::2,::2][:gx.shape[0],:gx.shape[1]]/65535*16-8],-1)).reshape(-1,3);r,c=gx.shape;id=np.arange(r*c).reshape(r,c);qd=np.stack([id[:-1,:-1],id[:-1,1:],id[1:,1:],id[1:,:-1]],-1).reshape(-1,4);sc.add_triangles(gv.astype('f4'),np.concatenate([qd[:,[0,1,2]],qd[:,[0,2,3]]]).astype('u4'))
NA=uv(DA['n']/127.);NA/=np.maximum(np.linalg.norm(NA,axis=1),1e-9)[:,None]
R=48;hs=(np.arange(R)+.5)/R;ph=np.arange(R)*2.399963;L0=np.stack([np.sqrt(hs)*np.cos(ph),np.sqrt(hs)*np.sin(ph),np.sqrt(1-hs)],1)
def vis(ix):
    out=np.zeros((len(ix),2))
    for s in range(0,len(ix),60000):
        q=ix[s:s+60000];nn=NA[q];tt=np.where(np.abs(nn[:,2:])<.9,np.array([[0,0,1.]]),np.array([[1.,0,0]]));tt=np.cross(tt,nn);tt/=np.linalg.norm(tt,axis=1)[:,None];bb=np.cross(nn,tt)
        best=None
        for sg in(1,-1):
            d=L0[None,:,:1]*tt[:,None]+L0[None,:,1:2]*bb[:,None]+sg*L0[None,:,2:]*nn[:,None];oo=np.broadcast_to((VA[q]+sg*nn*.03)[:,None],d.shape);th=sc.cast_rays(o3d.core.Tensor(np.concatenate([oo,d],-1).astype('f4').reshape(-1,6)),nthreads=4)['t_hit'].numpy().reshape(len(q),R);sky=(~np.isfinite(th)&(d[...,2]>-.05)).mean(1);op=np.minimum(np.where(np.isfinite(th),th,6),6).mean(1)/6
            r_=np.stack([sky,op*(1-sky)],1)
            best=r_ if best is None else np.where((r_[:,:1]+.2*r_[:,1:]>best[:,:1]+.2*best[:,1:]+.02),r_,best)
        out[s:s+60000]=best
    return out
good=np.flatnonzero(~brown&(D['m']==0)&(b.sum(1)>.01));tr=rg.choice(good,12000,replace=False);f=vis(tr);A=np.c_[f,np.full(len(f),1)];B=b[tr]
from scipy.optimize import nnls
Cc=np.stack([nnls(A,B[:,c])[0] for c in range(3)],1);pr=A@Cc;print('fit',Cc.round(3).tolist(),'corr',np.corrcoef(pr[:,1],B[:,1])[0,1].round(3),'median err',np.median(np.abs(pr-B)).round(4),'med',np.median(B,0).round(3))
ix=np.r_[np.flatnonzero(brown),np.arange(len(V),len(VA))];fx=vis(ix);nb=np.c_[fx,np.full(len(fx),1)]@Cc;DA['b'][ix]=np.round(np.sqrt(np.clip(nb,0,1))*255);print('baked',len(ix),np.median(nb,0).round(3),round(time.time()-t0,1))
for k,n in enumerate(names): DA[off[k]:off[k+1]].tofile(f's4/{n}.v')
# additions cut in two pieces along v so that what is out of sight is not drawn
Pl=json.load(open('s4/scene.json'));cu=X[F].mean(1);far=Pl['parts'].pop()
for t,(lab,q) in enumerate((('ajout0',cu[:,0]<-8),('ajout1',(cu[:,0]>=-8)&(cu[:,0]<9)),('ajout2',cu[:,0]>=9))):
    f=F[q];us=np.unique(f);m=np.full(len(X),-1);m[us]=np.arange(len(us));DA[len(V)+us].tofile(f's4/{lab}.v');m[f].astype('<u4').tofile(f's4/{lab}.i');w=wx[us];Pl['parts'].append(dict(n=lab,v=len(us),i=int(f.size),lo=(w.min(0)-.05).round(2).tolist(),hi=(w.max(0)+.05).round(2).tolist(),vb=[0,0],ib=[0,0]));print(lab,len(us),len(f))
Pl['parts'].append(far)
# leaves clinging to walls that are bare in the photographs
LT=np.fromfile('s4/leaves','u1').reshape(-1,20);p=LT[:,:6].copy().view('<u2')/65535*SP+LO;q=uv(p);hl=q[:,2]-height(g,p[:,0],p[:,1]);d=np.full(len(q),9.);k=np.flatnonzero((q[:,0]>-26)&(q[:,0]<27)&(q[:,1]>-20)&(q[:,1]<33)&(hl>.9));sc2=o3d.t.geometry.RaycastingScene();sw=np.isin(D['m'][T[:,0]],(0,2,3));sc2.add_triangles(V.astype('f4'),T[sw].astype('u4'));d[k]=sc2.compute_distance(q[k].astype('f4')).numpy()
u,v,z=q.T;zn=((u>9.4)&(u<26)&(v>-19)&(v<20.6))|((u>-23.8)&(u<-10.4)&(v>-17.8)&(v<-3.2))|((u>-22.8)&(u<-13)&(v>-4.5)&(v<27.5)&(z<6.5))|((u>2.8)&(u<14)&(v>-18)&(v<-3))|((u>-16)&(u<12)&(v>20)&(v<30)&(z<3.6)&(hl>1.6))
out=zn&(d<.4);print('leaves off',out.sum(),'of',len(q));LT[~out].tofile('s4/leaves');Pl['leaves']=int((~out).sum())
json.dump(Pl,open('s4/scene.json','w'));print(round(time.time()-t0,1))
