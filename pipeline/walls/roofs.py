# New tiles on clean planes : r0 -> s5. Shapes from ro3.py (laser, balloon photographs).
import json,shutil,os,numpy as np,cv2
from sc import *
from ro3 import R,B,polys,half
from shapely import contains_xy,constrained_delaunay_triangles
from shapely.geometry import Polygon,LineString,MultiLineString,Point,box as Box
from scipy.spatial import cKDTree
rng=np.random.default_rng(4);P=json.load(open('r0/scene.json'));LO,SP=np.array(P['LO'],'f8'),np.array(P['SP'],'f8')
shutil.rmtree('s5',ignore_errors=True);shutil.copytree('r0','s5')
old={}
for p in P['parts']:
    n=p['n']
    if n=='far':continue
    v=np.fromfile(f'r0/{n}.v',VT);i=np.fromfile(f'r0/{n}.i','<u4').reshape(-1,3);old[n]=[v,i,uv(LO+v['p']/65535*SP)]
kv=np.concatenate([o[2] for n,o in old.items() if n.endswith('k2')]);kd=np.concatenate([o[0] for n,o in old.items() if n.endswith('k2')]);kn=uv(kd['n']/127.);up=kn[:,2]>.6
light=cKDTree(kv[up][::3]);lightb=kd['b'][up][::3];shade=kd['a'][up]
def lit(q): return np.clip(np.median(lightb[light.query(q,16)[1]],1),58,None)
# holes in the roofs : pier, walls that rise above
rp=np.load('rp.npy')
t=rp[(rp[:,0]>-35)&(rp[:,0]<-32.4)&(rp[:,1]>-19.6)&(rp[:,1]<-17)&(rp[:,2]>10.4)&(rp[:,2]<11.3)][:,:2];hull=cv2.minAreaRect(t[::5].astype('f4'));tc=Polygon(cv2.boxPoints(hull));print('tower chimney',np.round(hull[0],2),np.round(hull[1],2),round(hull[2],1))
CH=[(Polygon([(17.76,-13.07),(20.22,-12.98),(20.18,-11.5),(17.76,-11.6)]),6.6,7.92),(Box(-12.55,-11.18,-12.11,-10.0),4.2,7.05),(tc,8.2,11.45)]
KEEP=[Box(-21.6,-15.6,-19.33,-13.42),Polygon([(18.0,19.32),(26,19.72),(26,21),(18.0,21)]),Box(-23.2,28.42,-21.62,30),Polygon([(-26.0,28.3),(-24.4,27.35),(-22.5,27.2),(-22.5,30),(-26,30)])]
cut=lambda r:[r:=r.difference(k) for k in KEEP+[c for c,_,_ in CH]][-1]
R['south',0]=(R['south',0][0],R['south',0][1].intersection(Box(0,-20,14.98,0)))
regs=[(n,i,p,cut(r)) for (n,i),(p,r) in R.items()]
c0=np.array([-31.15,-16.35]);top=10.86;Rt=5.35;N=10;ap=Rt*np.cos(np.pi/N);sl=(top-8.42)/Rt/np.cos(np.pi/N)
tow=[]
for k in range(N):
    a0,a1=2*np.pi*k/N,2*np.pi*(k+1)/N;am=(a0+a1)/2;d=np.array([np.cos(am),np.sin(am)]);p=np.array([-sl*d[0],-sl*d[1],top+sl*(d@c0)]);tow.append(p);regs.append(('tower',k,p,cut(Polygon([c0,c0+Rt*np.array([np.cos(a0),np.sin(a0)]),c0+Rt*np.array([np.cos(a1),np.sin(a1)])]))))
OUT=[]
def add(q,nn,m,a,b,tri):
    k=np.zeros(len(q),VT);k['p']=np.round(np.clip((xy(q)-LO)/SP,0,1)*65535);nn=nn/np.linalg.norm(nn,axis=1)[:,None];k['n']=np.round(xy(nn)*127);k['m']=m;k['a']=np.clip(a,0,255);k['b']=np.clip(b,0,255);OUT.append((k,np.asarray(tri,'i8').reshape(-1,3),q))
PIT,CRS,OV=.21,.36,.035
prof=np.array([0,.17,.34,.5,.66,.83,1.])
def tiles(pl,reg):
    g=np.hypot(*pl[:2]);d=-pl[:2]/g;h=np.array([-d[1],d[0]]);f=1/np.sqrt(1+g*g);NN=np.array([-pl[0],-pl[1],1])*f
    for poly in polys(reg):
        c=np.array(poly.exterior.coords);X=c@h;T=c@d
        i=np.arange(np.floor(X.min()/PIT),np.ceil(X.max()/PIT));t1=T.max()+.03;j=np.arange(0,np.ceil((t1-T.min())/(CRS*f))+1)
        I,J=[z.ravel() for z in np.meshgrid(i,j)];grow=poly.buffer(.4,join_style=2)
        cc=((I+.5)*PIT)[:,None]*h+(t1-(J+.5)*CRS*f)[:,None]*d;m=contains_xy(grow,cc[:,0],cc[:,1]);I,J=I[m],J[m];n=len(I);K=len(prof)
        tint=shade[rng.integers(0,len(shade),n)].astype('f4')*.6+np.array([152,98,73])*.4;cc=cc[m];ph=np.cos((prof-.5)*2*np.pi);hh=.047*ph;sn=.047*2*np.pi/PIT*np.sin((prof-.5)*2*np.pi)
        jt=rng.normal(0,.004,(n,3));V=[];Nn=[];tb=t1-J*CRS*f
        for s,(dt,dz) in enumerate(((0,.018),((-CRS-OV)*f,-.004),(-.012,-.032))):
            x=(I[:,None]+prof)*PIT+jt[:,:1];tt=np.repeat((tb+dt)[:,None],K,1)+jt[:,1:2];w=x[...,None]*h+tt[...,None]*d;off=hh+dz+(0 if s<2 else 0)
            z=w@pl[:2]+pl[2];V.append(np.concatenate([w,z[...,None]],-1)+(off+jt[:,2:])[...,None]*NN);hv=np.r_[h,0];Nn.append(NN+sn[None,:,None]*hv if s<2 else (np.r_[d,-g]*1.0*f+0*sn[None,:,None])*np.ones((n,K,1)))
        q=np.stack(V,1);nr=np.stack([np.broadcast_to(z,(n,K,3)) for z in Nn],1);base=np.arange(n)[:,None]*3*K
        a=np.arange(K-1);lo,hi,li=a,a+K,a+2*K
        T2=np.concatenate([np.stack([lo,lo+1,hi+1],1),np.stack([lo,hi+1,hi],1),np.stack([li,li+1,lo+1],1),np.stack([li,lo+1,lo],1)]);tri=(base[:,:,None]+T2.reshape(1,-1,3)).reshape(-1,3)
        q=q.reshape(-1,3);nr=nr.reshape(-1,3);alb=np.repeat(tint,3*K,0);b=np.repeat(lit(np.c_[cc,cc@pl[:2]+pl[2]]),3*K,0).astype('f4');dark=np.tile(np.r_[.8+.2*(ph>-.5),.8+.2*(ph>-.5),np.full(K,.5)],n);b*=dark[:,None]
        ins=contains_xy(poly,q[:,0],q[:,1]);k=ins[tri].sum(1);full=tri[k==3];part=tri[(k<3)&(contains_xy(poly.buffer(.25),q[tri,0].mean(1),q[tri,1].mean(1)))]
        eq,en,ea,eb,et=[],[],[],[],[];nq=len(q)
        for tr in part:
            Q=q[tr]
            pg=Polygon(Q[:,:2]);
            if pg.area<2e-5:
                if ins[tr].sum()>=2:full=np.concatenate([full,tr[None]])
                continue
            pg=pg.intersection(poly) if pg.is_valid else Polygon()
            for r in polys_(pg):
                pc=np.array(r.exterior.coords[:-1]);A=np.c_[Q[:,:2],np.ones(3)].T;w=np.linalg.solve(A,np.c_[pc,np.ones(len(pc))].T).T
                s=nq+len(eq);eq+=list(w@Q);en+=list(w@nr[tr]);ea+=list(w@alb[tr]);eb+=list(w@b[tr]);et+=[[s,s+x,s+x+1] for x in range(1,len(pc)-1)]
        if eq:q=np.r_[q,eq];nr=np.r_[nr,en];alb=np.r_[alb,ea];b=np.r_[b,eb]
        add(q,nr,3,alb,b,np.concatenate([full,np.array(et,'i8').reshape(-1,3)]))
        # the boards below
        zz=lambda w,o:np.c_[w,w@pl[:2]+pl[2]+o/f]
        for o,s in((-.058,1),(-.105,-1)):
            for tr in constrained_delaunay_triangles(poly.simplify(.01)).geoms:
                w=np.array(tr.exterior.coords[:3]);add(zz(w,o),np.repeat([NN*s],3,0),1,[104,76,56],[52,52,58] if s>0 else [40,41,45],[0,1,2])
        ring=np.array(poly.exterior.coords)
        for a,b2 in zip(ring[:-1],ring[1:]):
            e=b2-a
            if np.linalg.norm(e)<.03:continue
            no=np.array([e[1],-e[0]]);no=no if poly.exterior.is_ccw else -no;w=np.array([a,b2]);add(np.r_[zz(w,-.03),zz(w[::-1],-.115)],np.repeat([np.r_[no,0]],4,0),1,[112,82,60],[62,62,68],[0,1,2,0,2,3])
def polys_(g): return [x for x in(g.geoms if hasattr(g,'geoms') else [g]) if x.geom_type=='Polygon' and x.area>2e-5]
def caps(a,b,rad=.11,lift=.0):
    a,b=np.array(a,'f8'),np.array(b,'f8')
    if a[2]>b[2]+.02:a,b=b,a
    L=np.linalg.norm(b-a)
    if L<.12:return
    d=(b-a)/L;s=np.cross(d,[0,0,1]);s/=np.linalg.norm(s);u=np.cross(s,d);n=max(1,round(L/.38));st=L/n;th=np.linspace(-.12,np.pi+.12,9)
    for k in range(n):
        q=[];nn=[]
        for t,r,o in((k*st-.02,rad,.012),((k+1)*st+.03,rad*.86,-.006),(k*st-.02,rad*.8,.0)):
            c=a+d*np.clip(t,-.02,L);arc=np.cos(th)[:,None]*s+np.sin(th)[:,None]*u;q.append(c+arc*r+u*(o+lift));nn.append(arc if len(q)<3 else np.repeat([-d],9,0))
        i=np.arange(8);T=np.concatenate([np.stack([i,i+1,i+10],1),np.stack([i,i+10,i+9],1),np.stack([i+18,i+19,i+1],1),np.stack([i+18,i+1,i],1)]);q=np.concatenate(q);add(q,np.concatenate(nn),3,shade[rng.integers(0,len(shade))]*1.02,lit((a+d*(k+.5)*st)[None])*np.r_[np.ones(18),np.full(9,.5)][:,None],T)
def lines(g): 
    from shapely.ops import linemerge
    if g.is_empty:return []
    gs=[x for x in(g.geoms if hasattr(g,'geoms') else [g]) if x.geom_type in('LineString','LinearRing')]
    if not gs:return []
    m=linemerge(MultiLineString(gs)) if len(gs)>1 else gs[0];return [x.simplify(.03) for x in(m.geoms if hasattr(m,'geoms') else [m]) if x.length>.15]
zp=lambda p,w:np.r_[w,p[0]*w[0]+p[1]*w[1]+p[2]]
for n,i,p,r in regs:tiles(p,r)
for x,(n,i,p,r) in enumerate(regs):
    for (m,j,q,s) in regs[x+1:]:
        if m==n:
            for l in lines(r.boundary.intersection(s.buffer(.004))):
                c=np.array(l.coords)
                for a,b in zip(c[:-1],c[1:]):caps(zp(p,a),zp(p,b),.115 if n!='tower' else .095)
    # gables and top edges
    F=Polygon(B[n]['foot']) if n in B else None
    if F is None:continue
    dn=-np.array(p[:2]);dn/=np.linalg.norm(dn)
    fr=np.array(F.exterior.coords);ccw=F.exterior.is_ccw
    for a,b in zip(fr[:-1],fr[1:]):
        e=b-a;L=np.linalg.norm(e)
        if L<.3:continue
        no=np.array([e[1],-e[0]])/L*(1 if ccw else -1)
        if no@dn>.45 or (n=='shed' and no@dn<-.5):continue
        for l in lines(LineString([a,b]).buffer(.006).intersection(r).boundary.intersection(r.boundary)):
            c=np.array(l.coords)
            for u,w in zip(c[:-1],c[1:]):
                if np.linalg.norm(w-u)>.15:caps(zp(p,u),zp(p,w),.1,.01)
for poly,z0,z1 in CH:
    c=np.array(poly.exterior.coords[:-1]);c=c if poly.exterior.is_ccw else c[::-1];brick=[158,116,88]
    def ring(c,a,b,m,al):
        for u,w in zip(c,np.roll(c,-1,0)):
            e=w-u;L=np.linalg.norm(e);k=max(1,int(L/.4));zs=np.linspace(a,b,max(2,int((b-a)/.4)+1));s=np.linspace(0,1,k+1);S,Z=np.meshgrid(s,zs);q=np.c_[(u+S.ravel()[:,None]*e),Z.ravel()];id=np.arange(len(q)).reshape(S.shape);f=np.stack([id[:-1,:-1],id[:-1,1:],id[1:,1:],id[1:,:-1]],-1).reshape(-1,4);add(q,np.repeat([[e[1],-e[0],0]],len(q),0),m,al,[84,86,96],np.r_[f[:,[0,1,2]],f[:,[0,2,3]]])
    def lid(c,z,al,b=90):add(np.c_[c,np.full(4,z)],np.repeat([[0,0,1.]],4,0),2,al,b,[0,1,2,0,2,3])
    big=np.array(poly.buffer(.06,join_style=2).exterior.coords[:-1]);big=big if poly.buffer(.06,join_style=2).exterior.is_ccw else big[::-1]
    ring(c,z0,z1-.16,2,brick if len(brick) and z1!=7.92 else [150,132,108]);ring(big,z1-.16,z1,2,[150,138,118]);lid(big,z1,[146,134,114]);lid(big[::-1],z1-.16,[120,108,90],50);
    if z1==7.92:
        m0,m1=(big[0]+big[1])/2,(big[2]+big[3])/2
        for q,nn in(([np.r_[big[1],z1],np.r_[big[2],z1],np.r_[m1,z1+.34],np.r_[m0,z1+.34]],None),([np.r_[big[3],z1],np.r_[big[0],z1],np.r_[m0,z1+.34],np.r_[m1,z1+.34]],None),([np.r_[big[0],z1],np.r_[big[1],z1],np.r_[m0,z1+.34]],None),([np.r_[big[2],z1],np.r_[big[3],z1],np.r_[m1,z1+.34]],None)):
            q=np.array(q);nn=np.cross(q[1]-q[0],q[2]-q[0]);add(q,np.repeat([nn],len(q),0),2,[148,134,112],88,[0,1,2,0,2,3][:3*(len(q)-2)])
        continue
    sm=np.array(poly.buffer(-.13,join_style=2).exterior.coords[:-1]);lid(sm if Polygon(sm).exterior.is_ccw else sm[::-1],z1+.004,[30,27,25],12)
# what the new roofs replace
allr=[(p,r) for n,i,p,r in regs];chz=[(c.buffer(.35),a,b) for c,a,b in CH]
removed=0;turret=np.array([25.6,-13.7])
for n,(v,i,q) in old.items():
    c=q[i].mean(1);m=v['m'][i[:,0]];kill=np.zeros(len(i),bool)
    if n.endswith('k2'):
        d=np.hypot(c[:,0]-turret[0],c[:,1]-turret[1]);inE=contains_xy(R['east',1][1],c[:,0],c[:,1]);pe=R['east',1][0];kill|=~((d<3.82)&~(inE&(c[:,2]<c[:,0]*pe[0]+c[:,1]*pe[1]+pe[2]+.03))&((c[:,1]<-9.9)))
    else:
        for p,r in allr:
            s=contains_xy(r.buffer(.06),c[:,0],c[:,1]);h=c[:,2]-(c[:,0]*p[0]+c[:,1]*p[1]+p[2]);kill|=s&(h>-.13)&(h<2.6)
            # the brown boards of before, just outside the new edges
            s=contains_xy(r.buffer(.45,join_style=2),c[:,0],c[:,1])&(m==1);kill|=s&(h>-.3)&(h<.5)&~contains_xy(r.buffer(-.05),c[:,0],c[:,1])
        d=np.hypot(c[:,0]-turret[0],c[:,1]-turret[1]);h=c[:,2]-(6.215-.341*d);kill|=(d<3.7)&(h>-.1)&(h<1.5)&~contains_xy(R['east',1][1],c[:,0],c[:,1])
        for b,a,z in chz:kill|=contains_xy(b.buffer(-.25 if z==7.92 else 0),c[:,0],c[:,1])&(c[:,2]>(7.25 if z==7.92 else a+.1))
        kill|=(np.hypot(*(c[:,:2]-c0).T)<5.5)&(c[:,2]>8.75)
    if not kill.any():continue
    removed+=kill.sum();i=i[~kill];us=np.unique(i);mp=np.zeros(len(v),'i8');mp[us]=np.arange(len(us));old[n][:]=[v[us],mp[i],q[us]]
    v[us].tofile(f's5/{n}.v');mp[i].astype('<u4').tofile(f's5/{n}.i')
    by=next(p for p in P['parts'] if p['n']==n);by['v']=len(us);by['i']=i.size
P['parts']=[p for p in P['parts'] if p['i']>0]
# in blocks, so that what is out of sight is not drawn
V=np.concatenate([k for k,_,_ in OUT]);Q=np.concatenate([q for _,_,q in OUT]);o=np.cumsum([0]+[len(k) for k,_,_ in OUT]);T=np.concatenate([t+a for (_,t,_),a in zip(OUT,o)]);cc=Q[T].mean(1);blk=np.where(cc[:,0]<-26,np.where(cc[:,1]>0,1,0),np.where(cc[:,0]<-10,2+(cc[:,1]>4)+(cc[:,1]>18),5+(cc[:,1]>-3)+(cc[:,1]>9)))
last=next(k for k,p in enumerate(P['parts']) if p['n'].startswith('ajout'))
for b in np.unique(blk):
    t=T[blk==b];us=np.unique(t);mp=np.zeros(len(V),'i8');mp[us]=np.arange(len(us));w=LO+V[us]['p']/65535*SP;V[us].tofile(f's5/toit{b}.v');mp[t].astype('<u4').tofile(f's5/toit{b}.i');P['parts'].insert(last,dict(n=f'toit{b}',v=len(us),i=int(t.size),lo=w.min(0).round(2).tolist(),hi=w.max(0).round(2).tolist()))
json.dump(P,open('s5/scene.json','w'));print('removed',removed,'new verts',len(V),'tris',len(T))
