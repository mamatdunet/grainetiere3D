import sys;sys.path.insert(0,'stub')
import json,numpy as np,open3d as o3d
A='/home/user/grainetiere3D/app/src/';t=json.load(open(A+'tour.json'));d=json.load(open(A+'drone.json'))
def pts(o,out):
    if isinstance(o,dict):[pts(v,out) for v in o.values()]
    elif isinstance(o,list):
        if len(o)>=3 and all(isinstance(x,(int,float)) for x in o):out.append(o[:3])
        else:[pts(v,out) for v in o]
    return out
TC=o3d.core.Tensor;V=[];T=[];n=0
for m in('meu1','meu2','meuc','meus'):
    z=np.load(m+'/shape.npz');V.append(z['V']);T.append(z['T']+n);n+=len(z['V'])
sc=o3d.t.geometry.RaycastingScene();sc.add_triangles(TC(np.concatenate(V).astype('f4')),TC(np.concatenate(T).astype('u4')))
for k,o in(('visite',t),('drone',d)):
    P=np.array(pts(o,[]),'f8');Q=np.stack([P[:,0]*.94552-P[:,1]*.32556,P[:,0]*.32556+P[:,1]*.94552,P[:,2]],1);r=sc.compute_distance(TC(Q.astype('f4'))).numpy();i=np.argsort(r)[:400];s=[]
    for j in i:
        if r[j]<.35 and all(np.linalg.norm(Q[j]-Q[a])>.4 for a in s):s.append(j)
    print(k,len(P),'nearest',r.min().round(2),[(Q[j].round(2).tolist(),float(r[j].round(2))) for j in s])
