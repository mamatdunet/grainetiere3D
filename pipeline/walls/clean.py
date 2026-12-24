import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,glob
from scipy.spatial import cKDTree;from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components as cc
from sc import xy;from gr import ground,height
g=ground()[0]
SKIP={'galerie','galerieB'}
# boxes thrown away: people, tripods, panels, plants (abbey axes)
OUT=[(-20,-16.4,-4.05,0,-2.5,.2),(-20.6,-16.2,7,11.5,1.7,3.0) ] if False else []
exec(open('outs.txt').read()) if __import__('os').path.exists('outs.txt') else None
tot=0
for f in sorted(glob.glob('pat/*.npz')):
    n=f.split('/')[-1][:-4]
    if n in SKIP: continue
    z=np.load(f);X,F,N=z['X'],z['F'],z['N']
    if not len(F): continue
    P=X[F].astype('f8');c=P.mean(1);cr=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);ar=np.linalg.norm(cr,axis=1)/2;fn=cr/np.maximum(2*ar,1e-12)[:,None]
    r=np.random.default_rng(0);k=r.choice(len(F),min(int(ar.sum()*2500)+500,400000),p=ar/ar.sum());b=r.dirichlet([1,1,1],len(k));s=(P[k]*b[...,None]).sum(1);T=cKDTree(s)
    q=np.zeros(len(F));q2=q.copy()
    for R,out in((.10,q),(.28,q2)):
        _,i=T.query(c,60 if R<.2 else 160,distance_upper_bound=R,workers=4);m=i<len(s);i[~m]=0;nn=fn[k][i]*m[...,None];M=np.einsum('nki,nkj->nij',nn,nn)/np.maximum(m.sum(1),1)[:,None,None];w=np.linalg.eigvalsh(M);out[:]=w[:,2]
    w=xy(c);h=c[:,2]-height(g,w[:,0],w[:,1])
    ok=(q2>.62)&(q>.7)&((h>.10)|((np.abs(fn[:,2])<.5)&(h>-.05)))
    for a in OUT: ok&=~((c[:,0]>a[0])&(c[:,0]<a[1])&(c[:,1]>a[2])&(c[:,1]<a[3])&(c[:,2]>a[4])&(c[:,2]<a[5]))
    # components, small ones off; then holes of the filter closed by neighbours
    e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);
    def nb(o):  # share of the kept area around each vertex
        A=np.zeros(len(X));B=A.copy();
        for j in range(3): np.add.at(A,F[:,j],ar*o);np.add.at(B,F[:,j],ar)
        return (A/np.maximum(B,1e-12))[F].mean(1)
    for _ in range(6): v=nb(ok);ok=v>.5
    for a in OUT: ok&=~((c[:,0]>a[0])&(c[:,0]<a[1])&(c[:,1]>a[2])&(c[:,1]<a[3])&(c[:,2]>a[4])&(c[:,2]<a[5]))
    G=F[ok];ed=np.concatenate([G[:,[0,1]],G[:,[1,2]]]);l=cc(coo_matrix((np.ones(len(ed)),(ed[:,0],ed[:,1])),shape=(len(X),)*2),directed=False)[1];A=np.zeros(l.max()+1);np.add.at(A,l[G[:,0]],ar[ok]);G=G[A[l[G[:,0]]]>.02]
    u=np.unique(G);ix=np.full(len(X),-1);ix[u]=np.arange(len(u));np.savez(f'pat2/{n}.npz',X=X[u],F=ix[G],N=N[u],mat=z['mat']);tot+=len(G);print(n,len(F),'->',len(G),'area',round(ar.sum(),1),'->',round(ar[ok].sum(),1))
print(tot)
