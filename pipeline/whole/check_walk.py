"""Where nothing seems to stand in the way and yet one cannot go on foot, and holes in the floor or the walls, seen from where one walks.
Usage : python check_walk.py ground.bin ../un new   (after walk.py, in the same folder : reads floors.npy)
What it says of the garth's low walls (one sees over them), of the balustrade upstairs and of the garden behind the farm is as it should be."""
import json, sys
from pathlib import Path
import numpy as np, shapely
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'walls')]
import rooms_of,sc
from plan import *
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
ground, un, new = sys.argv[1:4]
P=sc.plan(un);LO,SP=np.array(P['LO']),np.array(P['SP'])
f=lambda w:sc.uv(LO+w[:,:6].copy().view('<u2')/65535*SP)
e,n=json.load(open(un + '/eglise.json'))['parts'],json.load(open(new + '/n.json'))
cv,cf=np.fromfile(un + '/church.v','u1').reshape(-1,16),np.fromfile(un + '/church.i','<u4').reshape(-1,3)
kf=[];nm=[]
for k in('church','galleries','refectory','life','chaire','farm'):
    x=np.delete(cf[e[k][0]//3:sum(e[k][:2])//3],n['gone'].get(k,[]),0);kf.append(x);nm+=[k]*len(x)
nv,nf=np.fromfile(new + '/v.bin','u1').reshape(-1,16),np.fromfile(new + '/i.bin','<u4').reshape(-1,3)
for k,p in sorted(n['parts'].items(),key=lambda x:x[1][0]): nm+=[k]*(p[1]//3)
g=np.fromfile(ground,'u1')[:475*500*9].reshape(475,500,9)
gz=g[...,:2].copy().view('<u2')[...,0]/65535*16-8
gx,gy=np.meshgrid(-49.9+.2*np.arange(500),-39.9+.2*np.arange(475))
gv=sc.uv(np.stack([gx,gy,gz],-1).reshape(-1,3));a=(np.arange(474)[:,None]*500+np.arange(499)).ravel()
gf=np.concatenate([np.stack([a,a+1,a+501],1),np.stack([a,a+501,a+500],1)])
gf=gf[~shapely.contains_xy(rooms_of.FOOT,gv[:,0],gv[:,1])[gf].any(1)]
V=np.concatenate([f(cv),f(nv),gv]);F=np.concatenate([*kf,nf+len(cv),gf+len(cv)+len(nv)]);nm+=['ground']*len(gf)
M=np.concatenate([cv[:,9],nv[:,9],np.full(len(gv),5)])[F[:,0]]
S=rtcs.EmbreeScene();TriangleMesh(S,V[F].astype('f4'))
ray=lambda o,d:S.run(np.atleast_2d(o).astype('f4'),np.broadcast_to(d,np.atleast_2d(o).shape).astype('f4').copy(),query='INTERSECT',output=True)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
H=np.load('floors.npy');K,D,Wd=H.shape
l,j,i=np.nonzero(~np.isnan(H));u,v=-50+(i+.5)*.1,-35+(j+.5)*.1;z=H[l,j,i]
k=(u>-34.5)&(u<30)&(v>-18)&(v<30.5)
l,j,i,u,v,z=[x[k] for x in(l,j,i,u,v,z)]
rank=np.full(H.shape,-1);rank[l,j,i]=np.arange(len(l))
A,B,L=[],[],[]
for dj,di in((0,1),(1,0),(1,1),(1,-1)):
    for q in range(K):
        o=rank[q,j+dj,i+di];ok=(o>=0)&(np.abs(H[q,j+dj,i+di]-z)<.5);A.append(np.flatnonzero(ok));B.append(o[ok]);L.append(np.full(ok.sum(),.1*np.hypot(di,dj)))
A,B,L=map(np.concatenate,(A,B,L));G=coo_matrix((L,(A,B)),shape=(len(l),)*2).tocsr()
found=[];holes=[]
for a in range(8):
    t=a*np.pi/4;d=np.array([np.cos(t),np.sin(t),0]);s=np.array([-d[1],d[0],0])
    di,dj=int(round(d[0])),int(round(d[1]))
    edge=np.ones(len(l),bool)
    for q in range(K):
        with np.errstate(invalid='ignore'): edge&=~(np.abs(H[q,j+dj,i+di]-z)<.5)
    e=np.flatnonzero(edge);p=np.column_stack([u,v,z])[e]
    clear=np.full(len(e),2.5)
    for up in(.55,.75,.95,1.25,1.55):
        for x in(-.18,0,.18): clear=np.minimum(clear,ray(p+[0,0,up]+s*x,d)['tfar'])
    best=np.full(len(e),-1)
    for m in np.arange(.2,1.7,.1):
        c=(clear>m+.15)&(best<0);w=np.flatnonzero(c)
        if not len(w):continue
        at=p[w]+d*m;f=1.0-ray(at+[0,0,1.0],[0,0,-1])['tfar'] 
        for x in w[(f<-3)]: holes.append((*(p[x]+d*m).round(1),))
        ii=np.floor((at[:,0]+50)*10).astype(int);jj=np.floor((at[:,1]+35)*10).astype(int)
        for q in range(K):
            r=rank[q,jj,ii];ok=(r>=0)&(np.abs(H[q,jj,ii]-p[w,2])<1.0);best[w[ok]]=np.where(best[w[ok]]<0,r[ok],best[w[ok]])
    w=np.flatnonzero(best>=0);found+=[(e[x],best[x]) for x in w]
print(len(found),'candidates',len(holes),'holes')
f=np.array(found);src=np.unique(f[:,0]);
# one source every half metre is enough
key=np.unique(np.column_stack([(u[f[:,0]]*2).round(),(v[f[:,0]]*2).round(),z[f[:,0]].round(),(u[f[:,1]]*2).round(),(v[f[:,1]]*2).round()]),axis=0,return_index=True)[1];f=f[key]
out=[]
for c in range(0,len(f),400):
    g_=f[c:c+400];us,inv=np.unique(g_[:,0],return_inverse=True);dd=dijkstra(G,directed=False,indices=us,limit=9)
    m=dd[inv,g_[:,1]];out+=[(a,b) for (a,b),x in zip(g_,m) if not x<8]
seen=[]
for a,b in out:
    p=np.array([(u[a]+u[b])/2,(v[a]+v[b])/2,z[a]])
    if all(np.linalg.norm(p-q)>1 for q in seen): seen.append(p);print('blocked',p.round(1),'from',(u[a].round(1),v[a].round(1),z[a].round(2)),'to',(u[b].round(1),v[b].round(1),z[b].round(2)))
hs=[]
for h in np.unique(np.array(holes).reshape(-1,3),axis=0):
    if all(np.linalg.norm(h-q)>.8 for q in hs): hs.append(h);print('hole',h)
