# furniture as volumes : boards, boxes, cushions and turned pieces, coloured from the 360° picture where it sees them
import sys;sys.path.insert(0,'stub')
import numpy as np,cv2,open3d as o3d
from ground import G
from pano import *
class Kit:
    def __init__(s,n,room,zf):
        s.n,s.zf,s.g=n,zf,G(n);s.F=[];s.im=cv2.imread(f'gm/{n}.jpg');s.sm=cv2.GaussianBlur(cv2.resize(s.im,(1800,900),interpolation=3),(0,0),3);a=np.load(f'{room}/atlas.npz');s.rV,s.rT=a['V'],a['T'];s.item=-1;s.names=[];s.own=[];s.Z=None;s.mir=0;s.inset=0
    def new(s,name): s.item+=1;s.names.append(name)
    def tint(s,x,y): return tuple(int(v) for v in s.sm[int(y),int(x)][::-1])
    def quad(s,a,b,c,d,mat,tint,photo=0,dark=1.):      # a b along the bottom seen from outside, c d the top : a b c d turn left
        if photo and mat=='wood' and min(np.linalg.norm(np.subtract(b,a)),np.linalg.norm(np.subtract(d,a)))<.09 and photo!=2:photo=0      # too thin to be aimed at
        s.F.append(dict(mir=s.mir if photo else 0,inset=s.inset,p=np.array([a,b,c,d],'f8'),mat=mat,tint=tuple(tint),photo=photo,item=s.item,dark=dark))
    def hexa(s,B,T,mat,tint,photo=0,skip=''):          # B, T : four corners below and above, turning left seen from above
        for i in range(4):
            j=(i+1)%4
            if str(i) not in skip:s.quad(B[i],B[j],T[j],T[i],mat,tint,photo,1. if photo else (.86,.70,.80,.64)[i])
        if 't' not in skip:s.quad(*T,mat,tint,photo)
        if 'b' not in skip:s.quad(B[3],B[2],B[1],B[0],mat,tint,0,.4)
    def box(s,o,f,x0,x1,y0,y1,z0,z1,mat,tint,photo=0,skip='',top=0):  # o origin, f the way it faces ; x to its left, y forwards, z above the floor
        f=np.array(f,'f8')/np.hypot(*f);l=np.array([-f[1],f[0]]);P=lambda x,y,z:np.r_[np.array(o)+l*x+f*y,s.zf+z]
        c=[(x0,y1),(x1,y1),(x1,y0),(x0,y0)][::-1];c=[c[3],c[0],c[1],c[2]] if 0 else [(x1,y1),(x1,y0),(x0,y0),(x0,y1)]
        c=[(x0,y0),(x0,y1),(x1,y1),(x1,y0)];c=c if (lambda q:sum(q[i][0]*q[(i+1)%4][1]-q[(i+1)%4][0]*q[i][1] for i in range(4)))([tuple(l*x+f*y) for x,y in c])>0 else c[::-1]
        cx,cy=(x0+x1)/2,(y0+y1)/2;s.hexa([P(x,y,z0) for x,y in c],[P(cx+(x-cx)*(1-top),cy+(y-cy)*(1-top),z1) for x,y in c],mat,tint,photo,skip)
    def turned(s,o,prof,mat,tint,n=16,photo=0):        # a profile (radius, height) turned round
        th=np.arange(n)/n*2*np.pi;ring=lambda r,z:np.stack([o[0]+r*np.cos(th),o[1]+r*np.sin(th),np.full(n,s.zf+z)],1)
        for (r,z),(r2,z2) in zip(prof[:-1],prof[1:]):
            a,b=ring(r,z),ring(r2,z2)
            for i in range(n):j=(i+1)%n;s.quad(a[i],a[j],b[j],b[i],mat,tint,photo,1. if photo else round(.82+.18*np.cos(th[i]*2),1))
    def sheet(s,grid,mat,tint,photo=1):                # a cloth : points on a grid
        h,w=grid.shape[:2];z=np.cross(grid[1:,:-1]-grid[:-1,:-1],grid[:-1,1:]-grid[:-1,:-1])[...,2].mean()
        if z>0:grid=grid[::-1]                   # outside upwards
        for i in range(h-1):
            for j in range(w-1):s.quad(grid[i,j],grid[i,j+1],grid[i+1,j+1],grid[i+1,j],mat,tint,photo)
    def carpet(s,A,B,depth,fix,edge=(60,70,66)):       # a rectangle on the floor, from its edge A B towards its left ; its picture taken from above, fix mends it
        r=250;A,B=np.array(A,'f8'),np.array(B,'f8');L=np.hypot(*(B-A));e=(B-A)/L;d=np.array([-e[1],e[0]]);w,h=int(L*r),int(depth*r);X,Y=np.meshgrid((np.arange(w)+.5)/r,depth-(np.arange(h)+.5)/r);Q=A+e*X[...,None]+d*Y[...,None];xy=s.g.px(np.concatenate([Q,0*X[...,None]+s.zf+.01],-1).reshape(-1,3)).reshape(h,w,2)*s.im.shape[1]/1800
        im=fix(cv2.remap(np.pad(s.im,((0,0),(8,8),(0,0)),'wrap'),(xy[...,0]%s.im.shape[1]+8).astype('f4'),xy[...,1].astype('f4'),1)[:,:,::-1].copy());s.own.append(im);z=s.zf+.012;c=[A,B,B+d*depth,A+d*depth];s.quad(*[np.r_[p,z] for p in c],'own',(len(s.own)-1,),1)
        for i in range(4):a,b=c[i],c[(i+1)%4];s.quad(np.r_[a,s.zf],np.r_[b,s.zf],np.r_[b,z],np.r_[a,z],'cloth',edge)
    def drape(s,A,B,depth,S,ends,mat,tint,m=14):       # a cover over a bed, from its near edge A B ; S : (across, height), ends : how the two ends rise (height, width)
        A,B=np.array(A,'f8'),np.array(B,'f8');L=np.hypot(*(B-A));e=(B-A)/L;d=np.array([-e[1],e[0]])*np.sign(depth);D=abs(depth);g=np.zeros((len(S),m,3));u=(1-np.cos(np.linspace(0,1,m)*np.pi))/2
        for i,(y,z) in enumerate(S):
            for j,x in enumerate(u):g[i,j]=(*(A+e*x*L+d*y*D),s.zf+z+sum(h*np.exp(-((x-c)/w)**2) for c,h,w in ends)*np.clip((z-.25)/.15,0,1)*np.clip((1.02-y)/.06,0,1))
        s.sheet(g,mat,tint,1)
        for j in(0,m-1):
            q=[g[i,j] for i in range(len(S))];b=[np.r_[p[:2],s.zf+S[0][1]] for p in q]
            for i in range(len(S)-1):
                a=(b[i+1],b[i],q[i],q[i+1]);nrm=np.cross(a[1]-a[0],a[3]-a[0])[:2]@e;out=(-1 if j==0 else 1)
                s.quad(*(a if nrm*out>0 else (b[i],b[i+1],q[i+1],q[i])),mat,tint,1)
    # ---- pieces
    def chair(s,c,f,wood,straw,h=.88,seat=.43,w=.40,d=.38,prie=False,mat='straw'):
        b=lambda *a,**k:s.box(c,f,*a,**k);w/=2;d/=2;t=.017
        for x in(-w+t,w-t):
            b(x-t,x+t,-d,-d+2*t,0,h,'wood',wood);b(x-t,x+t,d-2*t,d,0,seat-.01,'wood',wood)
            for z in(.12,.24):b(x-.009,x+.009,-d+t,d-t,z,z+.02,'wood',wood) if z<seat-.05 else None
        for z in(.10,.22): b(-w+t,w-t,d-.028,d-.01,z,z+.02,'wood',wood) if z<seat-.05 else None
        b(-w,w,-d+.01,d+.01,seat-.035,seat,mat,straw)
        for k in range(3):z=seat+.10+(h-seat-.17)*k/2;b(-w+t,w-t,-d+.006,-d+.022,z,z+.055,'wood',wood)
        if prie:b(-w-.03,w+.03,-d-.05,-d+.09,h,h+.035,'wood',wood)
    def bench(s,A,B,wood,flip=1,kneel=True,photo=2):   # A, B : the foot of its back, from one end to the other ; it faces the left of A->B if flip
        A,B=np.array(A,'f8'),np.array(B,'f8');L=np.hypot(*(B-A));e=(B-A)/L;f=np.array([-e[1],e[0]])*flip;c=(A+B)/2;b=lambda *a,**k:s.box(c,f,*a,**k);h=L/2
        b(-h,h,.045,.185,.385,.42,'wood',wood,photo);b(-h,h,.20,.345,.375,.41,'wood',wood,photo);b(-h,h,-.012,.02,.52,.70,'wood',wood,photo);b(-h,h,-.03,.03,.70,.735,'wood',wood,photo)
        for x in(-h,-.03,h-.06) if L>2.2 else(-h,h-.06):
            b(x,x+.045,-.035,.05,0,.745,'wood',wood,photo);b(x,x+.045,.05,.33,.30,.375,'wood',wood);b(x,x+.045,.26,.33,0,.31,'wood',wood)
            if kneel:b(x,x+.045,-.34,.30,.0,.055,'wood',wood,photo)
        if kneel:b(-h,h,-.34,-.19,.085,.115,'wood',wood,photo);[b(x,x+.045,-.30,-.22,.05,.088,'wood',wood) for x in(-h,h-.06)]
    def lamp(s,c,z,foot,shade,h=.42,r=.15): s.turned(c,[(.055,z),(.06,z+.02),(.022,z+.05),(.035,z+h*.3),(.012,z+h*.5)],'plain',foot,10);s.turned(c,[(r,z+h*.48),(r*.6,z+h)],'cloth',shade,14);s.turned(c,[(r*.6,z+h),(.004,z+h+.002)],'cloth',shade,14)
    # ---- picture
    def bake(s,out,size=2048,gain=1.,seed=1):
        rng=np.random.default_rng(seed);V=np.concatenate([f['p'] for f in s.F]);m=len(s.F);q=np.arange(m)[:,None]*4;T=np.concatenate([q+[0,1,2],q+[0,2,3]],1).reshape(-1,3);C=s.g.q[3:]
        sc=o3d.t.geometry.RaycastingScene(nthreads=3);sc.add_triangles(TC(np.concatenate([s.rV,V]).astype('f4')),TC(np.concatenate([s.rT,T+len(s.rV)]).astype('u4')))
        # edges of the furniture seen from the camera : colours next to them are not to be trusted
        def noise(h,w,a,b): k=rng.normal(0,1,(h,w)).astype('f4');k=cv2.GaussianBlur(k,(0,0),sigmaX=a,sigmaY=b);return k/max(k.std(),1e-6)
        SW={'wood':noise(512,512,60,1.3)*.09+noise(512,512,25,5)*.07,'straw':noise(512,512,1.2,20)*.10+noise(512,512,1,1)*.05,'cloth':noise(512,512,1.5,1.5)*.03,'plain':noise(512,512,20,20)*.02}
        keys={};
        for f in s.F:
            if not f['photo']: keys.setdefault((f['mat'],f['tint'],f['dark']),len(keys))
        sw=max(64,min(256,int(size/np.ceil(np.sqrt(len(keys)*4+1)))));per=size//sw;rows=int(np.ceil(len(keys)/per)) if keys else 0;top=rows*sw
        E=[(np.linalg.norm(f['p'][1]-f['p'][0]),max(np.linalg.norm(f['p'][3]-f['p'][0]),np.linalg.norm(f['p'][2]-f['p'][1]))) for f in s.F];ph=[i for i,f in enumerate(s.F) if f['photo']]
        def place(r):
            o=sorted(ph,key=lambda i:-int(max(3,E[i][1]*r)));x=0;y=top;hh=0;R={}
            for i in o:
                w=int(np.clip(E[i][0]*r,3,size-4));h=int(np.clip(E[i][1]*r,3,size-4))
                if x+w+4>size:x=0;y+=hh;hh=0
                hh=max(hh,h+4)
                if y+hh>size:return None
                R[i]=(x+2,y+2,w,h);x+=w+4
            return R
        a,b=5.,700.
        for _ in range(18):
            c=(a+b)/2;R=place(c);a,b=(c,b) if R else (a,c)
        R=place(a);print(s.n,'faces',m,'on photo',len(ph),'texels per metre',round(a),'swatches',len(keys),flush=True)
        A=np.zeros((size,size,3),'f4');UV=np.zeros((m*4,2),'f8')
        for (mat,t,dk),i in keys.items():
            x,y=i%per*sw,i//per*sw;A[y:y+sw,x:x+sw]=np.array(t,'f4')*dk*(1+SW[mat][:sw,:sw,None])
        H,W=s.im.shape[:2];im=np.pad(s.im,((0,0),(8,8),(0,0)),'wrap');store=[]
        for i,f in enumerate(s.F):
            p=f['p']
            if not f['photo']:
                k=keys[(f['mat'],f['tint'],f['dark'])];x,y=k%per*sw,k//per*sw;w,h=[min(.94,max(.04,e/1.2)) for e in E[i]];ln=rng.random(2)*(.97-np.array([w,h]) if w>=h else .97-np.array([h,w]))+.015;q=np.array([[0,0],[1,0],[1,1],[0,1]])*[w,h]
                if h>w:q=q[:,::-1]
                UV[i*4:i*4+4]=(np.array([x,y])+(q+ln)*sw)/size;continue
            x,y,w,h=R[i];UV[i*4:i*4+4]=np.array([[x+.5,y+.5],[x+w-.5,y+.5],[x+w-.5,y+h-.5],[x+.5,y+h-.5]])/size
            a_,b_=np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h));ia=min(.45,.012/max(E[i][0],1e-3)) if f['photo']!=1 else 0;ib=min(.45,.012/max(E[i][1],1e-3)) if f['photo']!=1 else 0;a_=np.clip(a_,ia,1-ia)[...,None];b_=np.clip(b_,ib,1-ib)[...,None]
            a_=f['inset']+a_*(1-2*f['inset']);b_=b_*(1-f['inset'])
            Q=(p[0]*(1-a_)+p[1]*a_)*(1-b_)+(p[3]*(1-a_)+p[2]*a_)*b_;Q=Q.reshape(-1,3);N=np.cross(p[1]-p[0],p[3]-p[0]);N/=np.linalg.norm(N)+1e-9;v=Q-C;l=np.linalg.norm(v,axis=1);u=v/l[:,None];c=-(u@N)
            t=sc.cast_rays(TC(np.concatenate([np.broadcast_to(C,u.shape),u],1).astype('f4')))['t_hit'].numpy();z=np.clip((c-.05)/.15,0,1)*(t>l-.03);xy=s.g.px(Q)*W/1800;col=np.concatenate([cv2.remap(im,(xy[q:q+30000,0:1]%W+8).astype('f4'),xy[q:q+30000,1:2].astype('f4'),1).reshape(-1,3) for q in range(0,len(xy),30000)])[:,::-1].astype('f4');z*=np.clip((.93-xy[:,1]/H)/.04,0,1)
            if s.Z is not None and s.names[f['item']] not in('seuil','vitrine'):zz=s.Z[(xy[:,1]/H*s.Z.shape[0]).astype(int).clip(0,s.Z.shape[0]-1),(xy[:,0]/W*s.Z.shape[1]).astype(int)%s.Z.shape[1]];z=z*~(zz<l-.55)
            if f['mir']:col=col.reshape(h,w,3);z=z.reshape(h,w);c_=w//2;col[:,w-c_:]=col[:,:c_][:,::-1];z=z.astype('f4');z[:,w-c_:]=z[:,:c_][:,::-1]
            z=cv2.erode(z.reshape(h,w).astype('f4'),np.ones((3,3)),borderType=cv2.BORDER_REPLICATE);z=np.minimum(z,cv2.GaussianBlur(z,(0,0),2));store.append((i,x,y,w,h,z,col.reshape(h,w,3)))
        # hidden faces : the same stuff, in the colour the rest of the piece shows
        me={}
        for i,x,y,w,h,z,col in store:
            if s.F[i]['mat']=='own':continue
            k=z>.6
            if k.sum()>30:me.setdefault((s.F[i]['item'],s.F[i]['mat'],s.F[i]['tint']),[]).append(col[k][::max(1,k.sum()//2000)])
        me={k:np.median(np.concatenate(v),axis=0) for k,v in me.items()}
        for i,x,y,w,h,z,col in store:
            f=s.F[i]
            if f['mat']=='own':
                A[y-2:y+h+2,x-2:x+w+2]=cv2.copyMakeBorder(cv2.resize(s.own[f['tint'][0]],(w,h),interpolation=cv2.INTER_AREA)[::-1],2,2,2,2,cv2.BORDER_REPLICATE).astype('f4');continue
            t=me.get((f['item'],f['mat'],f['tint']),np.array(f['tint'],'f4'));t=t*.6+np.array(f['tint'],'f4')*.4;g=SW[f['mat']];g=g if w>=h else g.T;oy,ox=rng.integers(0,512,2);g=np.roll(g,(oy,ox),(0,1));g=np.tile(g,(h//512+1,w//512+1))[:h,:w,None];base=t*(1+g*(.55 if f['mat']=='wood' else 1))
            if f['photo']==2:                    # thin boards : what is not the colour of wood is the floor behind them
                mx=np.maximum(col.max(2),1);z=z*np.clip(((mx-col.min(2))/mx-.24)/.08,0,1);z=cv2.GaussianBlur(cv2.erode(z.astype('f4'),np.ones((3,3))),(0,0),1.5)
            c=base*(1-z[...,None])+col*z[...,None];A[y:y+h,x:x+w]=c
            for d in(1,2):A[y-d,x:x+w]=A[y,x:x+w];A[y+h-1+d,x:x+w]=A[y+h-1,x:x+w]
            for d in(1,2):A[y-2:y+h+2,x-d]=A[y-2:y+h+2,x];A[y-2:y+h+2,x+w-1+d]=A[y-2:y+h+2,x+w-1]
        A=((np.clip(A/255,0,1)**2.2*gain).clip(0,1)**(1/2.2)*255+.5).astype('u1');import os;os.makedirs(out,exist_ok=True);np.savez(f'{out}/atlas.npz',V=V,T=T,uv=UV);cv2.imwrite(f'{out}/atlas.png',A[:,:,::-1]);np.savez(f'{out}/shape.npz',V=V,T=T,bulk=np.repeat([s.names[f['item']]!='tapis' for f in s.F],2))
def shade(P,N,shape,reach=.55,cell=.03,n=40):
    # the shade furniture casts around it : part of the half-sphere over each point that it hides, near by
    z=np.load(shape);sc=o3d.t.geometry.RaycastingScene(nthreads=3);sc.add_triangles(TC(z['V'].astype('f4')),TC(z['T'][z['bulk']].astype('u4')));out=np.ones(len(P),'f4');lo,hi=z['V'].min(0)-reach,z['V'].max(0)+reach;k=np.flatnonzero((P>lo).all(1)&(P<hi).all(1));ax=np.abs(N[k]).argmax(1)*2+(np.take_along_axis(N[k],np.abs(N[k]).argmax(1)[:,None],1)[:,0]>0)
    c=np.floor((P[k]-lo)/cell).astype('i8');key=((c[:,0]*4096+c[:,1])*4096+c[:,2])*6+ax;_,first,inv=np.unique(key,return_index=True,return_inverse=True);p=P[k][first]+N[k][first]*.012;m=N[k][first]
    d=np.concatenate([sc.compute_distance(TC(p[i:i+400000].astype('f4'))).numpy() for i in range(0,len(p),400000)]);q=np.flatnonzero(d<reach);oc=np.zeros(len(p),'f4');rng=np.random.default_rng(0);D=rng.normal(0,1,(n,3));D/=np.linalg.norm(D,axis=1,keepdims=True)
    for v in D:
        r=v+m[q]*1.02;r/=np.linalg.norm(r,axis=1,keepdims=True);t=sc.cast_rays(TC(np.concatenate([p[q],r],1).astype('f4')))['t_hit'].numpy();oc[q]+=np.clip(1-t/reach,0,1)**.7
    a=oc[inv.ravel()]/n;out[k]=1-.72*np.clip(a*1.25,0,1);return out
def seen(k,out,room,w=1800):                      # the room and its furniture from the place of the photograph, beside it
    M=[Model(room),Model(out)];R=cv2.Rodrigues(k.g.q[:3])[0];r=[m.look(k.g.q[3:],w,R) for m in M];a,b=[np.where(np.isfinite(x[2]),x[2],1e9) for x in r];return np.where((b<a+.004)[...,None],r[1][0],r[0][0])
