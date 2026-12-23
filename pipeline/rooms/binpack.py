import numpy as np
def pack(R,S):                                   # best short side fit, free rectangles kept maximal
    F=np.array([[0,0,S,S]]);out={}
    for h,w,i in sorted(R,key=lambda r:(-max(r[0],r[1]),-min(r[0],r[1]))):
        best=None
        for a,b in((w,h),(h,w)):
            k=(F[:,2]>=a)&(F[:,3]>=b)
            if k.any():
                q=np.minimum(F[k,2]-a,F[k,3]-b)*10000+np.maximum(F[k,2]-a,F[k,3]-b);j=q.argmin()
                if best is None or q[j]<best[0]:best=(q[j],*F[k][j,:2],a,b)
        if best is None:return None
        _,x,y,a,b=best;out[i]=(x,y,a,b)
        c=(F[:,0]<x+a)&(F[:,0]+F[:,2]>x)&(F[:,1]<y+b)&(F[:,1]+F[:,3]>y);G=F[c];F=F[~c];n=[F]
        n.append(np.column_stack([G[:,0],G[:,1],x-G[:,0],G[:,3]]));n.append(np.column_stack([np.full(len(G),x+a),G[:,1],G[:,0]+G[:,2]-x-a,G[:,3]]))
        n.append(np.column_stack([G[:,0],G[:,1],G[:,2],y-G[:,1]]));n.append(np.column_stack([G[:,0],np.full(len(G),y+b),G[:,2],G[:,1]+G[:,3]-y-b]))
        N=np.concatenate(n);N=np.unique(N[(N[:,2]>4)&(N[:,3]>4)],axis=0);E=N[:,:2]+N[:,2:]
        inn=((N[None,:,0]<=N[:,None,0])&(N[None,:,1]<=N[:,None,1])&(E[None,:,0]>=E[:,None,0])&(E[None,:,1]>=E[:,None,1])).sum(1)>1;F=N[~inn]
    return out
