# our own unfolding : pieces that look the same way, laid flat, packed on a square
import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d,time
from scipy import sparse
from scipy.sparse import csgraph
t=time.time();m=o3d.io.read_triangle_mesh(sys.argv[1]+'/low.ply');V=np.asarray(m.vertices).astype('f8');T=np.asarray(m.triangles);VN=np.asarray(m.vertex_normals)
nl,ll=__import__('scipy.sparse.csgraph',fromlist=['x']).connected_components(__import__('scipy.sparse',fromlist=['x']).coo_matrix((np.ones(3*len(T)),(T.reshape(-1),T[:,[1,2,0]].reshape(-1))),(len(V),)*2));a_=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)/2;ar_=np.bincount(ll[T[:,0]],a_,minlength=nl);keep=ar_[ll[T[:,0]]]>.05;print('parts',nl,'kept',keep.sum(),'of',len(T),np.sort(ar_)[-6:].round(2));T=T[keep]
e=np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1);f=np.tile(np.arange(len(T)),3);k=e[:,0]*len(V)+e[:,1];o=np.argsort(k);k,f=k[o],f[o];s=np.flatnonzero(k[1:]==k[:-1]);A=sparse.coo_matrix((np.ones(len(s)),(f[s],f[s+1])),(len(T),)*2).tocsr();A=((A+A.T)>0).astype('f8')
c=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);ar=np.linalg.norm(c,axis=1)/2;n=c/np.maximum(2*ar,1e-12)[:,None]
sm=c.copy()                                     # neighbours soften the direction, so pieces stay large
for _ in range(6): sm=sm*.5+(A@sm)*.5
sm/=np.maximum(np.linalg.norm(sm,axis=1),1e-12)[:,None]
D=np.array([(x,y,z) for x in(-1,0,1) for y in(-1,0,1) for z in(-1,0,1) if (x,y,z)!=(0,0,0)],float);D/=np.linalg.norm(D,axis=1)[:,None];al=np.arctan2(.0427,1);R=np.array([[np.cos(al),np.sin(al),0],[-np.sin(al),np.cos(al),0],[0,0,1]]);D=D@R
sc=sm@D.T+.35*(n@D.T);sc[:,np.abs(D).max(1)>.99]+=.12;lab=sc.argmax(1)
for _ in range(12):                              # each face follows its neighbours unless it would be too slanted
    vote=np.stack([A@(lab==i) for i in range(len(D))],1);q=vote*.35+sc;q[(n@D.T)<.35]-=9;lab=q.argmax(1)
def parts(lab):
    C=A.tocoo();k=lab[C.row]==lab[C.col];return csgraph.connected_components(sparse.coo_matrix((np.ones(k.sum()),(C.row[k],C.col[k])),A.shape))
for _ in range(8):                               # crumbs join the piece next door
    nc,cc=parts(lab);cnt=np.bincount(cc,ar);small=(cnt[cc]<.012)
    if not small.any():break
    vote=np.stack([A@((lab==i)&~small) for i in range(len(D))],1);b=vote.max(1)>0;q=vote*.5+(n@D.T);q[(vote==0)|((n@D.T)<.3)]=-9;ch=small&(q.max(1)>-9);lab[ch]=q[ch].argmax(1)
nc,cc=parts(lab);print('pieces',nc,'faces slanted',((n*D[lab]).sum(1)<.25).mean().round(4),time.time()-t,flush=True)
# split overlapping depth : a piece that hides itself is cut by layers of depth
rect=[];UV=np.zeros((len(T),3,2));order=np.argsort(cc);b=np.searchsorted(cc[order],np.arange(nc+1))
import cv2
rows=[];ar_s=ar.sum()-94
for i in range(nc):
    fi=order[b[i]:b[i+1]];d=D[lab[fi[0]]];x=np.cross(d,[0,0,1]) if abs(d[2])<.9 else np.array([1.,.0427,0]);x/=np.linalg.norm(x);y=np.cross(d,x);P=V[T[fi]];p=np.stack([P@x,P@y],-1)
    # tightest box
    if len(fi)>1:
        r=cv2.minAreaRect(p.reshape(-1,2).astype('f4'));a=np.radians(r[2]);Q=np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]]);p=p@Q.T
    p-=p.reshape(-1,2).min(0);w,h=p.reshape(-1,2).max(0)
    if h>w: p=p[...,::-1].copy();w,h=h,w
    pass
    UV[fi]=p;rows.append((h,w,i))
S=3072;pad=3
import binpack
print('box fill',ar_s/sum(h*w for h,w,i in rows))
def pack(sc):
    return binpack.pack([(int(np.ceil((h*sc+2*pad)/2)),int(np.ceil((w*sc+2*pad)/2)),i) for h,w,i in rows],S//2)
lo,hi=60.,300.
for _ in range(7):
    m_=(lo+hi)/2;p=pack(m_);print(round(m_),bool(p),round(time.time()-t),flush=True)
    if p:lo,best=m_,p
    else:hi=m_
for h,w,i in rows:                               # turned pieces
    q=best[i]
    if (q[2],q[3])!=(int(np.ceil((w*lo+2*pad)/2)),int(np.ceil((h*lo+2*pad)/2))): fi=order[b[i]:b[i+1]];UV[fi]=UV[fi][...,::-1].copy()
best={i:(q[0]*2+pad,q[1]*2+pad) for i,q in best.items()}
off=np.array([best[i] for i in range(nc)],float);UV=UV*lo+off[cc][:,None];print('texels per metre',round(lo),'pieces area',ar.sum(),time.time()-t)
key=np.column_stack([T.reshape(-1),np.repeat(cc,3)]);_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True)
np.savez(sys.argv[1]+'/atlas.npz',V=V[T.reshape(-1)[first]].astype('f4'),N=VN[T.reshape(-1)[first]].astype('f4'),T=inv.reshape(-1,3).astype('u4'),uv=(UV.reshape(-1,2)[first]/S).astype('f4'));print('vertices',len(first),time.time()-t)
