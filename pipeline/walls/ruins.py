import cv2
from pathlib import Path
# The ruins and the outer stones redrawn whole from the laser: s6 -> s7
import sys;sys.path.insert(0,'stub')
import json,shutil,time,numpy as np,open3d as o3d
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
from scipy.optimize import nnls
from sc import *;from gr import *
t0=time.time();say=lambda *a:print(*a,round(time.time()-t0,1),flush=True);rg=np.random.default_rng(5)
NAMES='N1 N2 N3 N4 N5 T1 T2 apS apN L2 W1 W2 W3 P1 gard C1 C2'.split()
shutil.rmtree('s7',ignore_errors=True);shutil.copytree('s6','s7')
P,LO,SP,o=load('s6');Q={k:uv(LO+v['p']/65535*SP) for k,(v,i) in o.items()}
def inside(c):   # the rooms, which keep what they have
    u,v,z=c[...,0],c[...,1],c[...,2]
    r=(u>-22.9)&(u<-15.45)&(v>23.2)&(v<29.52)&(z<5.6)
    r|=(u>-28.0)&(u<-23.15)&(v>21.5)&(v<28.75)
    r|=(u>-20.75)&(v>-14.3)&(v<-4.6)&(u<-12)
    r|=(u>-20.72)&(v>-4.6)&(v<0)|(u>-21.35)&(u<-15)&(v>=0)&(v<23.2)
    r|=(u>12.35)&(u<23.9)&(v<20.2)&(v>14)
    r|=np.hypot(u-25.6,v+13.7)<3.45
    r|=(u<25.2)&(u>13)&(v<-9.6)&(v>-13.1)
    r|=np.hypot(u+31.2,v+16.35)<4.0
    r|=(u>-22.6)&(u<-20)&(v>-3.4)&(v<-1.5)&(z<.45)   # the door of the west side
    return r
def arcade(c):   # the west side of the cloister, up to the boards of the gallery
    u,v,z=c[...,0],c[...,1],c[...,2];return (u>-17.4)&(u<-16.3)&(v>4.75)&(v<22.65)&(z<np.where(u<-16.95,1.2,1.17))
def zone(n,c):
    u,v,z=c[...,0],c[...,1],c[...,2]
    if n=='L2':return ((v<32.9)&(u<30.4))|((v>38)&(u<33.5))
    if n=='W1':return (u<-20.7)&((u>-22.45)|(v<-14))&(u>-23.1)
    if n=='W2':return (u<-20.7)&(u>-23.2)
    if n=='W3':return ~((u>-19.2)&(u<-13.05)&(v<-14.85))&(u<-10.75)&(v>-16.05)
    if n=='P1':return (z<5)&(v<29.3)&(u>-28.75)
    if n=='N1':return ~((v>31.75)&(u<-21.4))&(u>-25.45)
    if n=='tur':return (u>21.6)|(v<-13.3)
    return np.ones(u.shape,bool)
# what the new stones must not double: drawn walls, wood, glass, tiles
Vo=[];To=[];n0=0;Vr=[];Tr=[];n1=0
for k,(v,i) in o.items():
    m=v['m'][i[:,0]]
    if k.startswith('toit'):Vr.append(Q[k]);Tr.append(i+n1);n1+=len(v);continue
    f=i[(m!=0)&(m!=5)&(m!=6)&(m!=1)]
    if len(f):Vo.append(Q[k]);To.append(f+n0);n0+=len(v)
def scene(V,T):
    s=o3d.t.geometry.RaycastingScene();s.add_triangles(np.concatenate(V).astype('f4'),np.concatenate(T).astype('u4'));return s
OT=(np.concatenate(Vo),np.concatenate(To));FN=np.cross(OT[0][OT[1][:,1]]-OT[0][OT[1][:,0]],OT[0][OT[1][:,2]]-OT[0][OT[1][:,0]]);FN/=np.linalg.norm(FN,axis=1)[:,None]+1e-12
def double(q,N):   # already there, and facing the same way
    r=S1.compute_closest_points(q,nthreads=4);p=r['points'].numpy();return (np.linalg.norm(p-q,axis=1)<.085)&(np.abs((FN[r['primitive_ids'].numpy().astype('i8')]*N).sum(1))>.6)
S1,S2=scene(Vo,To),scene(Vr,Tr);roof=cKDTree(np.concatenate(Vr)[::9][:,:2]);rz=np.concatenate(Vr)[::9][:,2]
NEW=[];LEAF=[];TOP=[]
import pickle
PART=sys.argv[1:]
for n in PART:
    z=np.load(f'ru/{n}.npz');X,F,N,d,h,b=[z[c] for c in('X','F','N','d','h','box')];q=X.astype('f4');E=.05
    ok=((d<.4)|((d<1.1)&(N[:,2]>.3)))&(h>-.3)&(X[:,0]>=b[0]-E)&(X[:,0]<=b[1]+E)&(X[:,1]>=b[2]-E)&(X[:,1]<=b[3]+E)&(X[:,2]<b[5])&~inside(X)&zone(n,X)
    dbl=double(q,N);nd_=~dbl;fk=nd_[F].any(1);nd_[F[fk].ravel()]=True;ok&=nd_&(S2.compute_distance(q,nthreads=4).numpy()>.12)
    fp=cKDTree(np.concatenate([np.c_[uv(np.array(x)[:,:3].astype('f8'))] for x in [__import__('json').load(open('../depot/app/src/drone.json'))['today']]]))
    if n=='gard':ok&=fp.query(X)[0]>.5   # the doorway the drone goes through
    ok&=~((n=='apS')&(X[:,0]<23)&(X[:,1]>28.8)&(X[:,2]>9.5)&(d>.35))   # a sheet of nothing above the crest
    ok&=~((n=='N1')&(X[:,0]>-22.3)&(X[:,1]>30.85)&(X[:,2]>4.2)&(d>.07));rd,ri=roof.query(X[:,:2],workers=4);ok&=~((rd<.35)&(X[:,2]>rz[ri]-.02)&(X[:,2]<rz[ri]+(1.0 if n in('P1','W1','W2','W3','gard','tur') else .22)))
    if n[0]=='C':ok=(d<.17)&(h>-.3)&arcade(X)&(X[:,1]>b[2])&(X[:,1]<=np.where(n=='C1',13.52,99))&(X[:,1]>=np.where(n=='C2',13.48,0))
    F=F[ok[F].all(1)];F=F[~((h[F].max(1)<.1)&(np.abs(N[F,2].mean(1))>.6))]
    nc,l=connected_components(coo_matrix((np.ones(len(F)*2),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),(len(X),)*2),directed=False)
    a=np.linalg.norm(np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]]),axis=1)/2;lf=l[F[:,0]];A=np.bincount(lf,a,nc);D=np.bincount(lf,a*d[F].mean(1),nc)/np.maximum(A,1e-9);H_=np.bincount(lf,a*(d[F].max(1)>.09),nc)/np.maximum(A,1e-9);keep=(A>(8 if n=='L2' else 1.2))&(D<.22)&((H_<.4)|(A>25))
    lo=np.full(nc,9.);np.minimum.at(lo,lf,h[F].min(1));ce=np.stack([np.bincount(lf,a*X[F].mean(1)[:,j],nc)/np.maximum(A,1e-9) for j in range(3)],1)
    for j in np.flatnonzero(keep&(A<25)):print('   ',n,j,'area',A[j].round(1),'filled',H_[j].round(2),'low',lo[j].round(2),'at',ce[j].round(1),flush=True)
    keep&=~((A<12)&(lo>.4)&(H_>.15));F=F[keep[lf]]
    # grass and ivy on the tops, which nobody saw from the ground
    tp=np.unique(F);tp=tp[(d[tp]>.06)&(N[tp,2]>-.3)&(h[tp]>1.8)];tp=tp[rg.random(len(tp))<.22] if n not in('gard','tur','W1','W2','P1','C1','C2') else tp[:0];TOP.append((X[tp],N[tp]))
    if n=='N5':   # ivy on the head of the pillar, taken for stone
        k=(X[:,0]>10.2)&(X[:,1]>29.7);X[:,2]=np.where(k,np.minimum(X[:,2],4.62+.06*np.sin(X[:,0]*5)*np.cos(X[:,1]*4)),X[:,2])
    m=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(X.astype('f8')),o3d.utility.Vector3iVector(F));m.remove_unreferenced_vertices();m=m.filter_smooth_taubin(8 if n[0]=='C' else 3)
    ar=m.get_surface_area();m=m.simplify_quadric_decimation(max(3000,int(ar*(170 if n=='gard' else 1300 if n[0]=='C' else 420))),maximum_error=.00004 if n[0]=='C' else .0002,boundary_weight=3.);m.remove_unreferenced_vertices();m.compute_vertex_normals()
    X=np.asarray(m.vertices);F=np.asarray(m.triangles);N=np.asarray(m.vertex_normals)
    # down into the ground, so that no light comes in at the foot of the walls
    if not len(F):print(n,'nothing left');continue
    w=xy(X);hh=X[:,2]-height(ground()[0],w[:,0],w[:,1]);e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);ky=np.sort(e,1);_,iv,ct=np.unique(ky[:,0]*10**7+ky[:,1],return_inverse=True,return_counts=True);e=e[ct[iv.ravel()]==1];e=e[(hh[e]<1.).all(1)]
    if len(e):
        us=np.unique(e);mp=np.full(len(X),-1);mp[us]=len(X)+np.arange(len(us));dn=X[us].copy();dn[:,2]=X[us,2]-hh[us]-.35;nn_=N[us].copy();nn_[:,2]=0;nn_/=np.linalg.norm(nn_,axis=1)[:,None]+1e-9;X=np.r_[X,dn];N=np.r_[N,nn_];F=np.r_[F,np.c_[e[:,1],e[:,0],mp[e[:,0]]],np.c_[e[:,1],mp[e[:,0]],mp[e[:,1]]]]
    NEW.append((n,X.astype('f8'),F,N));say(n,'area',round(ar),'tris',len(F))
    if n not in('L2','P1','W1','W3','C1','C2'):
        z=np.load(f'ru/{n}.leaf.npz');p=z['P'];s=o3d.t.geometry.RaycastingScene();s.add_triangles(X.astype('f4'),F.astype('u4'));dd=s.compute_distance(p,nthreads=4).numpy();w=xy(p.astype('f8'));hh=p[:,2]-height(ground()[0],w[:,0],w[:,1]);k=(dd>.045)&(dd<.5)&(hh>.9)&~inside(p)&zone(n,p)&(p[:,0]<28.6)&(S1.compute_distance(p,nthreads=4).numpy()>.05)&(S2.compute_distance(p,nthreads=4).numpy()>.15);p=p[k];nn=z['N'][k];_,i=np.unique(np.floor(p/.07).astype('i8')@np.array([1<<40,1<<20,1]),return_index=True);LEAF.append((p[i],nn[i]))
if PART:
    pickle.dump((NEW,LEAF,TOP),open('ru/part-'+PART[0]+'.pkl','wb'));sys.exit()
for f_ in sorted(Path('ru').glob('part-*.pkl')):
    x_=pickle.load(open(f_,'rb'));NEW+=x_[0];LEAF+=x_[1];TOP+=x_[2]
# what the eaves of the north-west rooms rest on
pl=lambda u,v:.0055*u-.4013*v+16.56-.13
q=[];f=[];nn=[]
for a,b in(((-14.75,30.93),(-21.75,30.93)),((-14.75,30.2),(-14.75,30.93))):
    a,b=np.array(a),np.array(b);e=b-a;k=max(2,int(np.linalg.norm(e)/.35));t=np.linspace(0,1,k+1);w=a+t[:,None]*e;o_=len(q)*0+sum(len(x) for x in q);q.append(np.r_[np.c_[w,np.full(k+1,3.45)],np.c_[w,pl(w[:,0],w[:,1])]]);nn.append(np.repeat([np.r_[-e[1],e[0],0]/np.linalg.norm(e)*-1],2*k+2,0));i=np.arange(k)+o_;f.append(np.r_[np.c_[i,i+1,i+k+2],np.c_[i,i+k+2,i+k+1]])
# the ceiling of the west gallery, just above its boards: daylight came in between them and the arcade
vv=np.arange(5,22.7,.5);zz=np.interp(vv,[8,14,19,22],[1.28,1.32,1.38,1.39]);uu=np.linspace(-19.3,-17.02,6);gu,gv_=np.meshgrid(uu,vv);k=len(uu);o_=sum(len(x) for x in q)
q.append(np.c_[gu.ravel(),gv_.ravel(),np.repeat(zz,k)]);nn.append(np.tile([0,0,-1.],(gu.size,1)));i=(np.arange(len(vv)-1)[:,None]*k+np.arange(k-1)).ravel()+o_;f.append(np.r_[np.c_[i,i+k,i+1],np.c_[i+1,i+k,i+k+1]])
# and what the beams hide of the top of the arcade
k=len(vv);o_=sum(len(x) for x in q);q.append(np.r_[np.c_[np.full(k,-17.12),vv,np.full(k,1.12)],np.c_[np.full(k,-17.12),vv,zz+.06]]);nn.append(np.tile([-1.,0,0],(2*k,1)));i=np.arange(k-1)+o_;f.append(np.r_[np.c_[i,i+k,i+1],np.c_[i+1,i+k,i+k+1]])
o_=sum(len(x) for x in q);q.append(np.r_[np.c_[np.full(k,-16.73),vv,np.full(k,.97)],np.c_[np.full(k,-16.73),vv,np.full(k,1.35)]]);nn.append(np.tile([1.,0,0],(2*k,1)));i=np.arange(k-1)+o_;f.append(np.r_[np.c_[i,i+1,i+k],np.c_[i+1,i+k+1,i+k]])
NEW.append(('eaves',np.concatenate(q),np.concatenate(f),np.concatenate(nn)));print('eaves normal',nn[0][0],nn[1][0])
# the old stones go
box=[np.load(f'ru/{n}.npz')['box'] for n in NAMES];rem=crumbs=0
newT=cKDTree(np.concatenate([x[1] for x in NEW])[::2])
AV=np.concatenate([o[k][0] for k in o]);AQ=np.concatenate([Q[k] for k in o]);old_m0=(AV['m']==0)
for k in list(o):
    if k.startswith(('toit','mur','verre')):continue
    v,i=o[k];q=Q[k];c=q[i].mean(1);m=v['m'][i[:,0]];kill=np.zeros(len(i),bool)
    for n,b in zip(NAMES,box):
        x=(c[:,0]>b[0])&(c[:,0]<b[1])&(c[:,1]>b[2])&(c[:,1]<b[3])&(c[:,2]<b[5]+1.5)&(m==0)&zone(n,c)&~inside(c)
        if n in('L2','P1','tur','W1','W2','W3','T2'):y=np.flatnonzero(x);x[y]=newT.query(c[y],workers=4)[0]<.45
        if n[0]=='C':x=arcade(c)&(c[:,2]<np.where(c[:,0]<-16.95,1.18,1.14))&np.isin(m,(0,1,2))&(c[:,2]>-1.8)&((m!=1)|(c[:,2]<1.08))
        if n[0]=='C':y=np.flatnonzero(x&(c[:,0]>-16.95)&(c[:,2]>.5));x[y]=newT.query(c[y],workers=4)[0]<.1   # the old wall stays where nothing new stands
        kill|=x
    kill|=(m==1)&(c[:,0]>-22.6)&(c[:,0]<-20.55)&(c[:,1]>-4.6)&(c[:,1]<.4)&(c[:,2]>.6)&(c[:,2]<4.4)&(not k.startswith('loggia'))
    # what is left of the old stones in small pieces against the new ones: branches of ivy, crumbs
    r=np.flatnonzero(~kill&(m==0)&~inside(c))
    if len(r):
        _,wd=np.unique(np.round(q/.004).astype('i8'),axis=0,return_inverse=True);t=wd.ravel()[i[r]];nw_=wd.max()+1
        _,l=connected_components(coo_matrix((np.ones(len(t)*2),(np.r_[t[:,0],t[:,1]],np.r_[t[:,1],t[:,2]])),(nw_,nw_)),directed=False);l=l[t[:,0]]
        a=np.linalg.norm(np.cross(q[i[r,1]]-q[i[r,0]],q[i[r,2]]-q[i[r,0]]),axis=1)/2;A=np.bincount(l,a);nr=np.bincount(l,a*(newT.query(c[r],workers=4)[0]<.8))/np.maximum(A,1e-9)
        b_=(A[l]<4)&(nr[l]>.5);crumbs+=b_.sum();kill[r[b_]]=True
    if k=='c130k1':   # a scrap hanging between two columns of the west gallery
        kill|=(c[:,0]>-17.16)&(c[:,0]<-16.85)&(c[:,1]>12.38)&(c[:,1]<12.76)&(c[:,2]>-.99)&(c[:,2]<-.12)
    kill|=(m==0)&(c[:,0]>-23)&(c[:,0]<-20.4)&(c[:,1]>30.9)&(c[:,1]<32.6)&(c[:,2]>.8)
    if not kill.any():continue
    rem+=kill.sum();i=i[~kill];us=np.unique(i);mp=np.zeros(len(v),'i8');mp[us]=np.arange(len(us));o[k]=(v[us],mp[i]);Q[k]=q[us]
    # brown boards seen in the place of stones on the west side
say('old stones out',rem,'of which crumbs',crumbs)
# light : the sky that each new vertex sees, on the scale of the old
VA=[];TA=[];nn=0
for k in o:VA.append(Q[k]);TA.append(o[k][1]+nn);nn+=len(Q[k])
base=nn
for _,X,F,_ in NEW:VA.append(X);TA.append(F+nn);nn+=len(X)
sc=scene(VA,TA);g=ground()[0];gx,gy=np.meshgrid(X0+np.arange(0,W,2)*ST,Y0+np.arange(0,H,2)*ST);gv=uv(np.stack([gx,gy,g['h'][::2,::2][:gx.shape[0],:gx.shape[1]]/65535*16-8],-1)).reshape(-1,3);r,c=gx.shape;id=np.arange(r*c).reshape(r,c);qd=np.stack([id[:-1,:-1],id[:-1,1:],id[1:,1:],id[1:,:-1]],-1).reshape(-1,4);sc.add_triangles(gv.astype('f4'),np.concatenate([qd[:,[0,1,2]],qd[:,[0,2,3]]]).astype('u4'))
R=48;hs=(np.arange(R)+.5)/R;ph=np.arange(R)*2.399963;L0=np.stack([np.sqrt(hs)*np.cos(ph),np.sqrt(hs)*np.sin(ph),np.sqrt(1-hs)],1)
def vis(q,nn):
    out=np.zeros((len(q),2))
    for s in range(0,len(q),60000):
        a,m=q[s:s+60000],nn[s:s+60000];tt=np.where(np.abs(m[:,2:])<.9,np.array([[0,0,1.]]),np.array([[1.,0,0]]));tt=np.cross(tt,m);tt/=np.linalg.norm(tt,axis=1)[:,None]+1e-9;bb=np.cross(m,tt);d=L0[None,:,:1]*tt[:,None]+L0[None,:,1:2]*bb[:,None]+L0[None,:,2:]*m[:,None];oo=np.broadcast_to((a+m*.03)[:,None],d.shape);th=sc.cast_rays(o3d.core.Tensor(np.concatenate([oo,d],-1).astype('f4').reshape(-1,6)),nthreads=4)['t_hit'].numpy().reshape(len(a),R);sky=(~np.isfinite(th)&(d[...,2]>-.05)).mean(1);op=np.minimum(np.where(np.isfinite(th),th,6),6).mean(1)/6;out[s:s+60000]=np.stack([sky,op*(1-sky)],1)
    return out
KV=np.concatenate([o[k][0] for k in o]);KQ=np.concatenate([Q[k] for k in o]);b=(KV['b']/255.)**2;mu=np.concatenate([np.full(len(o[k][0]),k.startswith('mur')) for k in o]);good=np.flatnonzero(mu&(b.sum(1)>.02));tr=rg.choice(good,min(12000,len(good)),False);nk=uv(KV['n'][tr]/127.);nk/=np.linalg.norm(nk,axis=1)[:,None]+1e-9
f=vis(KQ[tr],nk);A=np.c_[f,np.ones(len(f))];Cc=np.stack([nnls(A,b[tr][:,c])[0] for c in range(3)],1);say('light fit',Cc.round(3).tolist(),np.corrcoef((A@Cc)[:,1],b[tr][:,1])[0,1].round(3))
# colour : that of the stones that stood there, without the green
a=AV['a'].astype('f4');st=(np.arange(len(a))%3==0)&old_m0&(a.max(1)<195)&(a.min(1)>84)&(a[:,1]<a[:,0]*.985);Ts=cKDTree(AQ[st]);As=a[st];say('stones to take the colour from',st.sum())
sc_=(AV['m']==2)&arcade(AQ)&(a.max(1)<200)&(a.min(1)>84);Tc=cKDTree(AQ[sc_]);Ac=a[sc_];say('dressed stones',sc_.sum())
MAT=[];last=next(k for k,p in enumerate(P['parts']) if p['n'].startswith('ajout'));fr=next(k for k,p in enumerate(P['parts']) if p['n']=='far')
for p in P['parts']:
    if p['n'] in o:
        v,i=o[p['n']];v.tofile(f"s7/{p['n']}.v");i.astype('<u4').tofile(f"s7/{p['n']}.i");p['v']=len(v);p['i']=int(i.size)
P['parts']=[p for p in P['parts'] if p['i']>0]
tot=0
for n,X,F,N in NEW:
    k=np.zeros(len(X),VT);w=xy(X);k['p']=np.round(np.clip((w-LO)/SP,0,1)*65535);k['n']=np.round(xy(N)*127);dd,ii=(Tc if n[0]=='C' else Ts).query(X,40,workers=4);al=np.median((Ac if n[0]=='C' else As)[ii],1);k['m']=2 if n[0]=='C' else 0
    if n[0]=='C':t=(np.clip((X[:,2]-1.0)/.17,0,1)*(X[:,0]>-16.95))[:,None];al=al*(1-t)+t*np.median(As[Ts.query(X,40,workers=4)[1]],1)
    k['a']=np.clip(al,0,255)
    k['b']=np.round(np.sqrt(np.clip(np.c_[vis(X,N),np.ones(len(X))]@Cc,0,1))*255)
    k.tofile(f's7/ruine_{n}.v');F.astype('<u4').tofile(f's7/ruine_{n}.i');at=next(j for j,p in enumerate(P['parts']) if p['n'].startswith('ajout'));P['parts'].insert(at,dict(n=f'ruine_{n}',v=len(k),i=int(F.size),lo=(w.min(0)-.05).round(2).tolist(),hi=(w.max(0)+.05).round(2).tolist()));tot+=len(F)
say('new tris',tot)
# ivy where the laser met it
LT=np.fromfile('s7/leaves','u1').reshape(-1,20);lq=uv(LT[:,:6].copy().view('<u2')/65535*SP+LO)
# old leaves that now hang in the air or hide in the wall
s=scene([x[1] for x in NEW],[x[2]+c for x,c in zip(NEW,np.cumsum([0]+[len(x[1]) for x in NEW]))]);inb=np.zeros(len(lq),bool)
for n,bb in zip(NAMES,box):
    if n in('N1','N2','N3','N4','N5','T1','T2','apS','apN','gard'):inb|=(lq[:,0]>bb[0])&(lq[:,0]<bb[1])&(lq[:,1]>bb[2]+(.4 if n[0]=='N' else 0))&(lq[:,1]<bb[3]-(1.2 if n[0]=='N' else 0))&(lq[:,2]<bb[5]+1)&(lq[:,2]>.9)
LT=LT[~inb];lq=lq[~inb]
print('tops',sum(len(x[0]) for x in TOP));p=np.concatenate([x[0] for x in LEAF+TOP]).astype('f8');nn=np.concatenate([x[1] for x in LEAF+TOP]).astype('f8');nl=len(p);dd,ii=cKDTree(lq[::3]).query(p,1);pick=LT[::3][rg.integers(0,len(LT[::3]),nl)]
grn=LT[(LT[:,14]>LT[:,13]*1.1)&(LT[:,14]>45)&(LT[:,14]<110)]
new=grn[rg.integers(0,len(grn),nl)].copy();w=xy(p+nn*.02+rg.normal(0,.012,p.shape));new[:,:6]=np.round(np.clip((w-LO)/SP,0,1)*65535).astype('<u2').view('u1').reshape(-1,6)
nw=xy(nn)+rg.normal(0,.35,nn.shape);nw/=np.linalg.norm(nw,axis=1)[:,None];t=np.cross(nw,rg.normal(0,1,nn.shape));t/=np.linalg.norm(t,axis=1)[:,None];bt=np.cross(nw,t);new[:,6:9]=np.round(t*127).astype('i1').view('u1');new[:,9:12]=np.round(bt*127).astype('i1').view('u1');new[:,12]=rg.integers(17,30,nl)
new[:,16:19]=np.round(np.sqrt(np.clip(np.c_[vis(p,nn),np.ones(nl)]@Cc,0,1))*255)
LT=np.concatenate([LT,new]);LT.tofile('s7/leaves');P['leaves']=len(LT);json.dump(P,open('s7/scene.json','w'));say('leaves dropped',inb.sum(),'new',nl)
