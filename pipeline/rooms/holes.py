import sys;sys.path.insert(0,'stub')
import numpy as np,open3d as o3d
def close(V,T,most=1.6):                         # small openings of the surface, by their middle ; most : longest rim, in metres
    e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);k=np.sort(e,1);_,i,c=np.unique(k[:,0]*len(V)+k[:,1],return_index=True,return_counts=True);b=e[i[c==1]]
    nxt={}
    for a,d in b: nxt.setdefault(int(d),[]).append(int(a))      # walked the other way round
    A=[];N=[];n=0
    while nxt:
        s=next(iter(nxt));l=[s];x=s
        while x in nxt:
            y=nxt[x].pop()
            if not nxt[x]:del nxt[x]
            x=y
            if x in l: l=l[l.index(x):];break
            l.append(x)
        else: continue
        if len(l)<3:continue
        p=V[l];r=np.linalg.norm(p-np.roll(p,-1,0),axis=1).sum()
        if r<most:
            m=len(V)+len(A);A.append(p.mean(0));N+=[(l[j],l[(j+1)%len(l)],m) for j in range(len(l))];n+=1
    return (np.vstack([V,A]),np.vstack([T,N]),n) if n else (V,T,0)
if __name__=='__main__':
    f=sys.argv[1];m=o3d.io.read_triangle_mesh(f);V,T,n=close(np.asarray(m.vertices),np.asarray(m.triangles),float(sys.argv[2]));q=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(V),o3d.utility.Vector3iVector(T.astype('i4')));q.compute_vertex_normals();o3d.io.write_triangle_mesh(f,q);print('closed',n,len(T))
