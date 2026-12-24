# The walls redrawn from the laser: straight faces with their real stones, clean openings, doors and glass. s5 -> s6
import json,shutil,sys,pickle,numpy as np,cv2
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from shapely import contains_xy,constrained_delaunay_triangles
from shapely.geometry import Polygon,LineString,box as Box
from shapely.ops import unary_union
from shapely.affinity import translate
from sc import *
from pan import PAN
from ro3 import R
OUV=pickle.load(open('ouv.pkl','rb'));S=.02
P=json.load(open('s5/scene.json'));LO,SP=np.array(P['LO'],'f8'),np.array(P['SP'],'f8');shutil.rmtree('s6',ignore_errors=True);shutil.copytree('s5','s6')
old={}
for p in P['parts']:
    n=p['n']
    if n=='far' or n.startswith('toit'):continue
    v=np.fromfile(f's5/{n}.v',VT);old[n]=[v,np.fromfile(f's5/{n}.i','<u4').reshape(-1,3),uv(LO+v['p']/65535*SP)]
kq=np.concatenate([o[2] for o in old.values()]);kd=np.concatenate([o[0] for o in old.values()]);kn=uv(kd['n']/127.);a=kd['a'].astype('f4');st=(kd['m']==0)&(a[:,1]<a[:,0]*1.0)
Tl=cKDTree(np.c_[kq[st],kn[st]*.5]);Bl=kd['b'][st].astype('f4');Al=a[st]
def light(q,n):
    i=Tl.query(np.c_[q,n*.5],14)[1];return Bl[i].mean(1)
Ta=cKDTree(kq[st][::4]);A4=Al[::4]
def tone(q): i=Ta.query(q,60)[1];return A4[i].mean(1)
OUT=[];GL=[]
KEEP=False
def add(q,n,m,al,b,tri,to=OUT):
    if KEEP and m in(1,2):m+=7
    q=np.asarray(q,'f8').reshape(-1,3);n=np.asarray(n,'f8').reshape(-1,3);n=n/np.maximum(np.linalg.norm(n,axis=1),1e-9)[:,None];k=np.zeros(len(q),VT);k['p']=np.round(np.clip((xy(q)-LO)/SP,0,1)*65535);k['n']=np.round(xy(n)*127);k['m']=m;k['a']=np.clip(al,0,255);k['b']=np.clip(b,0,255);to.append((k,np.asarray(tri,'i8').reshape(-1,3),q))
polys=lambda g:[x for x in(g.geoms if hasattr(g,'geoms') else [g]) if x.geom_type=='Polygon' and x.area>1e-5]
EXC=dict(sudO=[Polygon([(-.1,-2.4),(1.62,-2.4),(1.5,1.98),(.7,1.98),(.5,1.2),(-.1,1.1)])],
 soN=[Box(5.78,1.0,8.5,7)],soE=[Box(-.1,-2.5,1.28,1.9),Box(8.82,-2.5,10.6,1.92)],soS=[Box(6.62,-2.7,8,1.85)],
 soO=[Polygon([(-.1,-2.4),(.5,-2.4),(.55,4.5),(4.3,4.55),(4.8,4.3),(9.3,4.12),(9.3,7),(-.1,7)])],
 galH=[Box(21.42,1.2,24,2.65)],noS=[Box(-.1,1.2,1.78,7),Box(-.1,.95,4.1,1.38)],
 porS=[Polygon([(-.1,-.65),(2.1,-.62),(2.1,-.4),(2.5,-.2),(2.55,.2),(5.4,.15),(5.4,1),(-.1,1)])],porN=[Polygon([(-.1,.1),(1,.22),(2.75,.2),(2.8,-.25),(3.15,-.3),(3.2,-.6),(5.4,-.65),(5.4,1),(-.1,1)])],
 porS2=[Box(-.1,.06,4.35,1),Polygon([(4.35,.06),(4.5,.4),(5.7,.4),(5.7,1),(4.35,1)])],porN2=[Polygon([(-.1,-.32),(1.0,-.3),(1.35,.08),(5,.1),(5,1),(-.1,1)])],
 estE=[Box(a,-2.6,b,7) for a,b in((3.92,4.9),(8.9,9.86),(13.78,14.68),(18.9,19.8),(22.8,23.66))])
BUT=((3.92,4.9),(8.9,9.86),(13.78,14.68),(18.9,19.8),(22.8,23.66))
STR=dict(estO=[(1.36,20.3,3.98,4.06,.1)]);COR=dict(estO=[(2.5,2.72,3.32,3.56),(4.64,4.88,3.3,3.52),(7.05,7.3,3.25,3.5),(11.0,11.24,3.25,3.48),(14.8,15.03,3.15,3.38),(18.65,18.88,2.95,3.22)],
 sudN=[(.93,1.1,3.22,3.4),(3.82,4.0,3.14,3.37),(8.28,8.47,3.2,3.45),(1.7,1.88,.93,1.13),(4.82,4.97,.98,1.2),(8.4,8.58,1.0,1.2)],soN=[(1.98,2.18,3.1,3.34),(2.15,2.37,.9,1.12)])
THIN={'galH':.13}
def top(n,fr,L,z1):
    a,r,nn,_=fr;s=np.append(np.arange(0,L,.1),L);z=np.full(len(s),z1)
    for i,x in enumerate(s):
        x=np.clip(x,.03,L-.03);best=None
        for d in(.12,.0,-.12,-.25):
            c=a+r*x+nn*d;zz=[float(p[:2]@c+p[2])-.1 for (m,_),(p,g) in R.items() if contains_xy(g,c[0],c[1])]
            if zz and best is None:best=max(zz)
        if best is not None:z[i]=min(best,z1)
    return Polygon([(0,-3.2),(L,-3.2)]+list(zip(s[::-1],z[::-1])))
PAN.pop('reO');FR={};REG={};TEX={}
gz=np.load('pm-estO.npz')
for n,(a,b,z0,z1) in PAN.items():
    a,b=np.array(a,'f8'),np.array(b,'f8');L=np.linalg.norm(b-a);r=(b-a)/L;nn=np.array([r[1],-r[0]]);z=np.load(f'pm-{n}.npz');D,G,co=z['D'],z['G'],z['co'];FR[n]=(a,r,nn,co)
    if n=='porte':continue
    H,W=D.shape;ok=np.abs(np.nan_to_num(D,nan=9))<.13;I=np.zeros((H,W),'u1')
    for o in OUV[n]:cv2.fillPoly(I,[np.array([[s/S,(z1-zz)/S] for s,zz in o['P']]).astype(int)],1)
    ok2=ok&(nd.binary_dilation(I,iterations=2)==0)
    # the slow swell of the wall, without what grows on it
    f=np.where(ok2|((np.abs(np.nan_to_num(D,nan=9))<.3)&(np.abs(nd.median_filter(np.nan_to_num(D,nan=9),25))<.3)&(I==0)),np.clip(np.nan_to_num(D),-.3,.3),0);w=(f!=0).astype('f4');sg=11
    num,den=nd.gaussian_filter(f,sg),nd.gaussian_filter(w,sg);swell=np.where(den>.05,num/np.maximum(den,.05),0);num2,den2=nd.gaussian_filter(swell*(den>.05),30),nd.gaussian_filter((den>.05).astype('f4'),30);swell=np.where(den>.05,swell,num2/np.maximum(den2,.02))
    # its stones: the brightness the laser met, evened over a metre, and the hollows of the joints
    g=np.where(ok2,G,0).astype('f4');k=ok2.astype('f4');lo=nd.gaussian_filter(g,28)/np.maximum(nd.gaussian_filter(k,28),1e-3);sd=np.sqrt(nd.gaussian_filter(np.where(ok2,(G-lo)**2,0),28)/np.maximum(nd.gaussian_filter(k,28),1e-3))
    t=np.where(ok2,(G-lo)/np.maximum(sd,.4*np.median(sd[ok2])),0);fine=np.nan_to_num(D)-nd.gaussian_filter(np.where(ok2,np.nan_to_num(D),0),4)/np.maximum(nd.gaussian_filter(k,4),.1);t=t*.15+np.clip(np.where(ok2,fine,0)*9,-.3,.12)
    TEX[n]=(t,ok2,swell)
    reg=top(n,FR[n],L,z1).intersection(Box(0,z0-.35,L,z1))
    if n=='galO3':reg=Polygon([(2.33,2.15),(4.05,2.1),(4.1,3.4),(3.95,4.5),(2.4,4.5)])
    if n in('sudO',):reg=reg.union(Box(8.9,-2.6,L,2))
    for e in EXC.get(n,[]):reg=reg.difference(e)
    REG[n]=reg
# a sample of masonry that repeats, for the walls without an elevation of their own and what plants hide
t,ok,_=TEX['estO'];z1=PAN['estO'][3];N=220;w=55;rows=[]
for s0 in(1.9,6.6,11.3,14.9):
    y=int((z1-3.2)/S);x=int(s0/S);q=t[y:y+w+8,x:x+N+16];m=ok[y:y+w+8,x:x+N+16];f=nd.gaussian_filter(np.where(m,q,0),1.2)/np.maximum(nd.gaussian_filter(m.astype('f4'),1.2),.05);q=np.where(m,q,f);e=np.linspace(0,1,16);q[:,:16]=q[:,:16]*e+q[:,N:N+16]*(1-e);rows.append(q[:,:N])
T0=np.zeros((N,N),'f4');W0=T0.copy();e=np.r_[np.linspace(.06,.94,8),np.ones(w-8),np.linspace(.94,.06,8)][:,None]
for i,q in enumerate(rows):
    y=np.arange(i*w,i*w+w+8)%N;np.add.at(T0,y,q*e);np.add.at(W0,y,np.repeat(e,N,1))
tile=cv2.resize(T0/W0,(256,256),interpolation=cv2.INTER_CUBIC);tile-=nd.gaussian_filter(tile,40,mode='wrap')
enc=lambda t:np.clip(128+t*210,0,255).astype('u1');tile=cv2.resize(cv2.GaussianBlur(tile,(0,0),1.1),(512,512),interpolation=cv2.INTER_CUBIC)*1.25;cv2.imwrite('pierre.jpg',enc(tile),[1,85]);tile=cv2.resize(tile,(256,256),interpolation=cv2.INTER_AREA)
# the elevations side by side in one picture
order=sorted(TEX,key=lambda n:-TEX[n][0].shape[0]);AW=2048;x=y=h=0;AT={};pad=6
for n in order:
    H,W=TEX[n][0].shape
    done=False
    for sh in range(len(AT) and len(SH) if AT else 0):
        yy,hh,xx=SH[sh]
        if H+pad<=hh and xx+W+pad<=AW:AT[n]=(xx,yy);SH[sh]=(yy,hh,xx+W+pad);done=True;break
    if not done:
        if not AT:SH=[]
        AT[n]=(0,y);SH.append((y,H+pad,W+pad));y+=H+pad
AH=int(np.ceil(y/256)*256);atlas=np.zeros((AH,AW),'f4');print('atlas',AW,AH)
for n,(X,Y) in AT.items():
    t,ok,_=TEX[n];H,W=t.shape;yy,xx=np.mgrid[0:H,0:W];fill=tile[(yy*256//220)%256,((xx+137*len(n))*256//220)%256];m=nd.binary_closing(np.pad(ok,3),iterations=2)[3:-3,3:-3];m=nd.binary_opening(m,iterations=3);f=nd.gaussian_filter(np.where(ok,t,0),.9)/np.maximum(nd.gaussian_filter(ok.astype('f4'),.9),.03);t2=np.where(ok,t*.75+f*.25,f);al=nd.gaussian_filter(m.astype('f4'),3);al=np.where(m,al,0);T=t2*al+fill*(1-al);atlas[Y:Y+H,X:X+W]=T;atlas[Y+H:Y+H+pad,X:X+W]=T[-1:];e=min(pad,AW-X-W);atlas[Y:Y+H,X+W:X+W+e]=T[:,-1:]
A8=cv2.fastNlMeansDenoising(enc(atlas),None,11,5,13);A8=np.clip(A8.astype('f4')*.85+enc(atlas)*.15,0,255).astype('u1');cv2.imwrite('murs.png',A8);cv2.imwrite('murs.jpg',A8,[1,80]);names=[n for n in PAN if n in AT]
def at(n,s,z,d):
    a,r,nn,co=FR[n];s,z,d=np.broadcast_arrays(np.asarray(s,'f8'),z,d);return np.c_[a+s[:,None]*r+(d+co[0]*s+co[1])[:,None]*nn,z]
def swell(n,s,z):
    t=TEX[n][2];H,W=t.shape;return t[np.clip(((PAN[n][3]-np.asarray(z))/S).astype(int),0,H-1),np.clip((np.asarray(s)/S).astype(int),0,W-1)]
def vec(n,ds,dz,dd=0):
    a,r,nn,co=FR[n];return np.c_[np.asarray(ds)[:,None]*r+np.broadcast_to(np.asarray(dd,'f8'),np.shape(ds))[:,None]*nn,dz]
def flat(n,g,d,m,al,b=None,back=False,to=OUT,xf=None,dim=1.):
    for p in polys(g):
        for t in constrained_delaunay_triangles(p).geoms:
            c=np.array(t.exterior.coords[:3]);q=at(n,c[:,0],c[:,1],d) if xf is None else xf(c[:,0],c[:,1],np.full(3,d));nr=np.cross(q[1]-q[0],q[2]-q[0]);f=at(n,[0,0],[0,0],[0,1]) if xf is None else xf(np.zeros(2),np.zeros(2),np.array([0.,1]));f=f[1]-f[0]
            if (nr@f<0)!=back:nr=-nr
            nr=np.repeat(nr[None]/max(np.linalg.norm(nr),1e-9),3,0);add(q,nr,m,al,(light(q,nr) if b is None else np.asarray(b,'f4'))*dim,[0,1,2],to)
def rim(n,p,d0,d1,m,al,inside,xf=None,b=None,dark=.62):
    # faces across the thickness, along every edge of p; inside: of a hole, looking at its middle
    for rg in [p.exterior,*p.interiors]:
        c=np.array(rg.coords);ccw=rg.is_ccw!=(rg is not p.exterior)
        ln=LineString(c);u=np.unique(np.r_[[ln.project(__import__('shapely').Point(x)) for x in c[:-1]],0,ln.length]);u=np.concatenate([np.linspace(x,y,max(1,int((y-x)/.35))+1)[:-1] for x,y in zip(u[:-1],u[1:])]+[[ln.length]]);w=np.array([ln.interpolate(x).coords[0] for x in u])
        e=np.diff(w,axis=0);no=np.c_[e[:,1],-e[:,0]]/np.maximum(np.linalg.norm(e,axis=1),1e-9)[:,None]*(1 if ccw else -1)*(-1 if inside else 1)
        for i in range(len(e)):
            s,z=w[[i,i+1,i+1,i]].T;d=np.array([d0(s[:2],z[:2]) if callable(d0) else [d0,d0],[d1,d1]]).ravel()[[0,1,3,2]] if True else 0
            q=at(n,s,z,d) if xf is None else xf(s,z,d);nv=vec(n,np.full(4,no[i,0]),np.full(4,no[i,1])) if xf is None else xf(np.full(4,no[i,0]),np.full(4,no[i,1]),np.zeros(4),True)
            bb=light(q,nv) if b is None else np.repeat([b],4,0).astype('f4');bb=bb*np.array([1,1,dark,dark])[:,None];add(q,nv,m,al,bb,[0,1,2,0,2,3])
def slab(n,g,d0,d1,m,al,xf=None,b=None):
    for p in polys(g):
        flat(n,p,d0,m,al,b,False,OUT,xf);flat(n,p,d1,m,al,b,True,OUT,xf);rim(n,p,d0,d1,m,al,False,xf,b,1.)
def hinge(n,s0,d0,ang):
    # a leaf drawn shut, turned about the line s0,d0 ; ang > 0 opens towards the inside
    c,s=np.cos(ang),np.sin(ang)
    def f(x,z,d,direction=False):
        x,z,d=[np.asarray(k,'f8') for k in(x,z,d)]
        if direction:return vec(n,x*c+d*s,z,-x*s*1.+d*c) if True else 0
        X,Dd=x-s0,d-d0;return at(n,s0+X*c+Dd*s,z,d0-X*s+Dd*c)
    return f
WOOD=np.array([112,92,74.]);OAK=np.array([104,82,62.]);GREY=np.array([98,92,84.]);rng=np.random.default_rng(3);LB=lambda n,o,d=.15:light(at(n,[(o['s0']+o['s1'])/2],[(o['z0']+o['z1'])/2],[.05]),FR[n][2][None]@np.eye(2,3))[0]
def planks(n,g,d,xf,b,al,battens=True):
    x0,z0,x1,z1=g.bounds;w=(x1-x0)/max(1,round((x1-x0)/.15))
    for k in range(int(round((x1-x0)/w))):slab(n,g.intersection(Box(x0+k*w+.004,z0,x0+(k+1)*w-.004,z1)),d+rng.uniform(-.003,.003),d-.04,1,al*rng.uniform(.88,1.1),xf,b)
    slab(n,g.buffer(-.01),d-.012,d-.03,1,al*.5,xf,b)
    if battens:
        for f in(.12,.5,.82):
            zz=z0+(z1-z0)*f;slab(n,g.buffer(-.03).intersection(Box(x0,zz,x1,zz+.12)),d-.04,d-.065,1,al*.9,xf,b)
            slab(n,g.buffer(-.02).intersection(Box(x0,zz+.03,x0+(x1-x0)*.8,zz+.07)),d+.008,d,1,[44,42,42],xf,b)
def frame(g,cols,rows,fr,bar,low=0,zs=None):
    x0,z0,x1,z1=g.bounds;inn=g.buffer(-fr,join_style=2);pn=[]
    zb=z0+fr+(low if low else 0);X=np.linspace(x0+fr,x1-fr,cols+1);Z=np.linspace(zb,z1-fr,rows+1) if zs is None else zs
    for i in range(cols):
        for j in range(len(Z)-1):pn+=polys(inn.intersection(Box(X[i]+(bar/2 if i else 0),Z[j]+(bar/2 if j else 0),X[i+1]-(bar/2 if i<cols-1 else 0),Z[j+1]-(bar/2 if j<len(Z)-2 else 0))))
    pn=[p for p in pn if p.area>.002];return g.difference(unary_union(pn)),pn
def sash(n,g,d,xf,b,cols,rows,al=OAK,fr=.05,bar=.028,low=0,th=.045):
    f,pn=frame(g,cols,rows,fr,bar,low);slab(n,f,d,d-th,1,al,xf,b)
    for p in pn:flat(n,p,d-th/2,2,[200,210,215],b,False,GL,xf)
CUT={n:[] for n in PAN}
# no bar in the glass of the chapter house, of the Saint-Benoit room and of the shop: plain panes, as on the spot
CLEAR={'estO','estE','sudN','sudS','sudC','pignon','soS'}
STONE=np.array([158,146,126.])
for n in names:
    reg=REG[n];a,r,nn,co=FR[n];L=np.linalg.norm(np.array(PAN[n][1])-PAN[n][0]);mid=10+names.index(n);holes=[]
    for o in OUV[n]:
        o['poly']=Polygon(o['P']).buffer(0);holes.append(o['poly'])
        if 'P2' in o:o['poly2']=Polygon(o['P2']).buffer(0)
    face=reg.difference(unary_union(holes)) if holes else reg;x0,z0,x1,z1=reg.bounds;st_=.22;pts={};VQ=[];TR=[]
    def vid(s,z):
        k=(round(s,4),round(z,4))
        if k not in pts:pts[k]=len(VQ);VQ.append(k)
        return pts[k]
    for i in range(int(np.ceil((x1-x0)/st_))):
        for j in range(int(np.ceil((z1-z0)/st_))):
            c=Box(x0+i*st_,z0+j*st_,min(x0+(i+1)*st_,x1),min(z0+(j+1)*st_,z1))
            if face.contains(c):
                q=[vid(*k) for k in c.exterior.coords[:-1]];TR+=[[q[0],q[1],q[2]],[q[0],q[2],q[3]]]
            else:
                for p in polys(face.intersection(c)):
                    for t in constrained_delaunay_triangles(p).geoms:TR.append([vid(*k) for k in t.exterior.coords[:3]])
    VQ=np.array(VQ);sw=swell(n,VQ[:,0],VQ[:,1]);ed=np.clip(np.minimum(VQ[:,0],L-VQ[:,0])/.25,0,1);Dw=lambda s,z:swell(n,s,z)*np.clip(np.minimum(s,L-np.asarray(s))/.25,0,1);q=at(n,VQ[:,0],VQ[:,1],sw*ed);e=.3;gs=(Dw(VQ[:,0]+e,VQ[:,1])-Dw(VQ[:,0]-e,VQ[:,1]))/2/e;gz_=(Dw(VQ[:,0],VQ[:,1]+e)-Dw(VQ[:,0],VQ[:,1]-e))/2/e;nr=vec(n,-gs*.6,-gz_*.6,1.)
    T=np.array(TR);z=q[T];fl=np.einsum('ij,j->i',np.cross(z[:,1]-z[:,0],z[:,2]-z[:,0]),np.r_[nn,0])<0;T[fl]=T[fl][:,::-1];lb=light(q,nr/np.linalg.norm(nr,axis=1)[:,None]);add(q,nr,mid,tone(q),lb,T)
    if n in THIN:
        add(at(n,VQ[:,0],VQ[:,1],-THIN[n]),-nr,0,tone(q),lb*.8,T[:,::-1])
    for s0,s1,za,zb,w in STR.get(n,[]):slab(n,Box(s0,za,s1,zb),w,-.02,2,STONE*.95)
    for c in COR.get(n,[]):slab(n,Box(c[0],c[2],c[1],c[3]),.24,-.05,2,STONE*.9);slab(n,Box(c[0]+.03,c[2]-.07,c[1]-.03,c[2]),.13,-.05,2,STONE*.85)
    KEEP=True
    for o in OUV[n]:
        p=o['poly'];use=o['use'];t=o['T'];b=LB(n,o);d1=0;c=p
        if 'poly2' in o:
            D=np.load(f'pm-{n}.npz')['D'];z1_=PAN[n][3];yy,xx=np.mgrid[0:D.shape[0],0:D.shape[1]];ann=contains_xy(p.buffer(-.04).difference(o['poly2'].buffer(.04)),(xx+.5)*S,z1_-(yy+.5)*S)&np.isfinite(D);d1=float(np.clip(np.median(D[ann]),-.6,-.1));rim(n,p,Dw,d1,2,STONE,True);flat(n,p.difference(o['poly2']),d1,2,STONE*.97);c=o['poly2'];rim(n,c,d1,-t,2,STONE,True);print(n,use,'ring at',round(d1,2))
        elif use=='slit':rim(n,p,Dw,-t,2,STONE,True)
        else:rim(n,p,Dw,-t,2,STONE,True)
        # private rooms behind these doors: a plain, empty recess instead of what the laser saw
        shy=use=='door' and n in('galH','noS')
        if shy:rim(n,c,-t,-t-1.25,2,STONE,True);flat(n,c,-t-1.25,2,STONE*.8,dim=.5)
        CUT[n].append((p.buffer(.03),t+(1.4 if shy else .12)))
        x0,z0,x1,z1=c.bounds;xm=(x0+x1)/2
        if use=='blind':
            if o.get('wood'):flat(n,c,-t-.02,1,OAK*.5,b*.5);[planks(n,c.intersection(Box(u,z0,w,z1)),-t+.05,None,b*.8,OAK*.95,False) for u,w in((x0,xm-.004),(xm+.004,x1))]
            else:flat(n,c,-t,0,STONE*.95,None,dim=.8)
        if use in('slit','window'):flat(n,c,-t+.005,2,[34,31,29],[26,27,30])
        if use=='window':sash(n,c,-min(.16,t*.4),None,b*.85,*((1,1) if n in CLEAR else o.get('bars',(1,2))),fr=.045 if x1-x0>.35 else .03)
        if use=='lancet':
            dg=-min(.3,t*.6)
            for g in polys(c):flat(n,g,dg-.007,2,[200,210,215],b,False,GL)
        if use=='tracery':
            D=np.load(f'pm-{n}.npz')['D'];z1_=PAN[n][3];sx=int(xm/S);col=D[int((z1_-.2)/S):int((z1_+.7)/S),sx-3:sx+4];md=float(np.nanmedian(col[(col>-.7)&(col<-.15)]));M=(np.abs(np.nan_to_num(D,nan=9)-md)<.13);yy,xx=np.mgrid[0:D.shape[0],0:D.shape[1]];M&=contains_xy(c.buffer(.1),(xx+.5)*S,z1_-(yy+.5)*S)
            M=nd.binary_closing(M,iterations=1);lb_,k=nd.label(M);sz=nd.sum(M,lb_,range(1,k+1));M=lb_==1+int(np.argmax(sz));big=cv2.resize(M.astype('f4'),None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC);big=(cv2.GaussianBlur(big,(0,0),2.6)>.58).astype('u1');cs,hi=cv2.findContours(big,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
            g=None
            for w_,h_ in zip(cs,hi[0]):
                if len(w_)<12:continue
                pp=Polygon(np.c_[(w_[:,0,0]+.5)*S/4,z1_-(w_[:,0,1]+.5)*S/4]).buffer(0)
                if h_[3]<0:g=pp if g is None else g.union(pp)
            for w_,h_ in zip(cs,hi[0]):
                if h_[3]>=0 and len(w_)>=12:g=g.difference(Polygon(np.c_[(w_[:,0,0]+.5)*S/4,z1_-(w_[:,0,1]+.5)*S/4]).buffer(0))
            g=g.intersection(c.buffer(.03)).simplify(.006);print('   tracery',round(md,2),'area',round(g.area,2),'mullion',round(g.intersection(Box(x0+.3,-.6,x1-.3,-.4)).area/.2,3))
            f=max(md+.02,d1-.02) if False else md+.05;slab(n,g,f,f-.17,2,STONE*1.02);slab(n,Box(xm-.14,z0,xm+.14,z0+.1),f+.03,f-.2,2,STONE*.98)
            gl=c.difference(g.buffer(-.01))
            for q_ in polys(gl):flat(n,q_,f-.104,2,[200,210,215],b,False,GL)
        if use in('door','porch','glazed'):
            glz=use=='glazed' or (n=='estO' and use=='porch' and x0<11);none=n=='estO' and use=='porch' and x0>12
            if none:continue
            d=(-.14 if use!='porch' else d1-.18) if n not in THIN else -.03;c2=c.buffer(-.012,join_style=2);spring=z1
            if glz and (x1-x0>1.4 or use=='porch'):
                # a fixed fanlight above, so that the leaves turn clear of the arch
                spring=z1-(x1-x0)/2*(.98 if use=='porch' else .8);fan=c2.intersection(Box(x0,spring,x1,z1+1));[flat(n,q_,d-.022,2,[200,210,215],b,False,GL) for q_ in polys(fan)];c2=c2.intersection(Box(x0,z0,x1,spring-.01))
            one=x1-x0<1.0 or o.get('one');X=[(x0,x1,x0,1)] if one else [(x0,xm-.004,x0,1),(xm+.004,x1,x1,-1)]
            for u,w,hs,sg in X:
                leaf=c2.intersection(Box(u,z0+.015,w,z1+1));ang=np.radians(100 if n not in THIN else 78)*sg;xf=hinge(n,hs+sg*.02,d-.02,ang)
                if glz:sash(n,leaf,d,xf,b*.7,1,1,fr=.035,th=.035)
                else:planks(n,leaf,d,xf,b*.72,GREY if n in('soN','estE','galO1') else OAK)
    KEEP=False
    # buttresses of the east side
    if n=='estE':
        for s0,s1 in BUT:
            for za,zb,w in((-2.7,3.72,.47),(3.72,5.08,.33)):
                c=Box(s0,za,s1,zb);q=[];tr=[]
                S_=np.linspace(s0,s1,4);Z_=np.linspace(za,zb,max(3,int((zb-za)/.4)));SS,ZZ=np.meshgrid(S_,Z_);i=np.arange(SS.size).reshape(SS.shape);f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4);q=at(n,SS.ravel(),ZZ.ravel(),w);nr=np.repeat([np.r_[nn,0]],len(q),0);add(q,nr,mid,tone(q),light(q,nr),np.r_[f[:,:3],f[:,[0,2,3]]])
                for s,sg in((s0,-1),(s1,1)):
                    for za_,zb_ in zip(Z_[:-1],Z_[1:]):q=at(n,[s]*4,[za_,za_,zb_,zb_],[-.1,w,w,-.1]);nr=np.repeat([np.r_[r*sg,0]],4,0);add(q,nr,0,tone(q),light(q,nr),[0,1,2,0,2,3])
            q=at(n,[s0,s1,s1,s0],[3.72,3.72,3.9,3.9],[.49,.49,.32,.32]);add(q,np.repeat([np.r_[nn*.7,.7]],4,0),2,STONE*.9,light(q,np.repeat([np.r_[nn*.7,.7]],4,0)),[0,1,2,0,2,3])
        CUT[n]+=[(Box(u,-3,w,5.1),.05) for u,w in BUT]
    # flat tops of the garden walls
    if n in('porS','porN','porS2','porN2'):
        c=np.array(reg.exterior.coords);up=1 if reg.exterior.is_ccw else -1
        for u,w in zip(c[:-1],c[1:]):
            if (w[0]-u[0])*up<-.02 and min(u[1],w[1])>-1.2:
                q=at(n,[u[0],w[0],w[0],u[0]],[u[1],w[1],w[1]+.02,u[1]+.02],[.02,.02,-.5,-.5]);nr=np.repeat([[0,0,1.]],4,0);add(q,nr,0,tone(q),light(q,nr),[0,1,2,0,2,3])
# the short returns that join two walls: from, to, bottom, top, which way they look
def ret(p,q_,z0,z1,m=0):
    p,q_=np.array(p,'f8'),np.array(q_,'f8');e=q_-p;nr=np.r_[e[1],-e[0],0]/np.linalg.norm(e);zs=np.linspace(z0,z1,max(2,int((z1-z0)/.4)+1))
    for za,zb in zip(zs[:-1],zs[1:]):q=np.c_[np.array([p,q_,q_,p]),[za,za,zb,zb]];nn4=np.repeat([nr],4,0);add(q,nn4,m,tone(q),light(q,nn4),[0,1,2,0,2,3])
def end(n,s,d=0):return at(n,[s],[0.],[d])[0,:2]
Ln=lambda n:np.linalg.norm(np.array(PAN[n][1])-PAN[n][0])
ret(end('sudS',Ln('sudS')-.02,-.15),end('sudC',.0),-2.9,5.0);ret(end('sudC',Ln('sudC')),end('pignon',.02,-.15),-2.9,5.75);ret(end('sudO',Ln('sudO')-.02,-.1),end('sudS',0),-2.9,4.6);ret(end('sudO',Ln('sudO')),end('sudS',.02,-.1),-2.9,4.6);ret(end('porS2',Ln('porS2')-.05,.02),end('sudS',.0,.01),-2.9,1.25);ret(end('soS',Ln('soS')),end('soE',.0),1.6,4.6);ret(end('estO',Ln('estO')),end('sudN',0),-2.2,4.7)
# where the gate wall meets the refectory, and a plain room behind the small door of the gallery
def block(u0,u1,v0,v1,z0,z1):
    ret((u0,v0),(u1,v0),z0,z1);ret((u1,v0),(u1,v1),z0,z1);ret((u1,v1),(u0,v1),z0,z1);ret((u0,v1),(u0,v0),z0,z1);q=np.array([(u0,v0,z1),(u1,v0,z1),(u1,v1,z1),(u0,v1,z1)],'f8');u=np.repeat([[0,0,1.]],4,0);add(q,u,0,tone(q),light(q,u),[0,1,2,0,2,3])
block(2.78,3.98,-13.86,-12.74,-2.9,.72)
R0=(12.45,16.4,15.1,18.95);zz=(-1.72,1.95)
for p,q_ in(((R0[0],R0[2]),(R0[0],17.25)),((R0[1],R0[2]),(R0[0],R0[2])),((R0[1],R0[3]),(R0[1],R0[2])),((R0[0],R0[3]),(R0[1],R0[3]))):
    zs=np.linspace(*zz,6)
    for za,zb in zip(zs[:-1],zs[1:]):
        p_,q2=np.array(p,'f8'),np.array(q_,'f8');e=q2-p_;nr=np.r_[e[1],-e[0],0]/np.linalg.norm(e);q=np.c_[np.array([p_,q2,q2,p_]),[za,za,zb,zb]];add(q,np.repeat([nr],4,0),0,[150,140,124],[70,69,70],[0,1,2,0,2,3])
for z,nz,al,m in((zz[0],1,[120,112,102],2),(zz[1],-1,[104,82,62],1)):add([(R0[0]-.4,R0[2],z),(R0[1],R0[2],z),(R0[1],R0[3],z),(R0[0]-.4,R0[3],z)],np.repeat([[0,0,nz]],4,0),m,al,[62,61,62],[0,1,2,0,2,3])
# the main gate, its two leaves open
n='porte';FR[n]=(FR[n][0],FR[n][1],FR[n][2],np.array([0,.36]));b=np.array([92,90,92.])
for u,w,hs,sg in((.17,1.76,.17,1),(1.77,3.4,3.4,-1)):planks(n,Box(u,-2.42,w,-.12),0,hinge(n,hs,-.02,np.radians(96)*sg),b,np.array([118,98,78.]))
# what this replaces
rem=0
for k,(v,i,q) in old.items():
    c=q[i].mean(1);m=v['m'][i[:,0]];N_=np.cross(q[i[:,1]]-q[i[:,0]],q[i[:,2]]-q[i[:,0]]);N_/=np.maximum(np.linalg.norm(N_,axis=1),1e-12)[:,None];kill=np.zeros(len(i),bool)
    for n in names+['porte']:
        a,r,nn,co=FR[n];w=c[:,:2]-a;s=w@r;d=w@nn-co[0]*s-co[1];L=np.linalg.norm(np.array(PAN[n][1])-PAN[n][0]);near=(s>-.3)&(s<L+.3)&(np.abs(d)<2)
        if n=='porte':kill|=near&(s>-.02)&(s<3.52)&(d>-.75)&(d<.4)&(c[:,2]>-2.8)&(c[:,2]<.2)&(m<3);continue
        if not near.any():continue
        x=np.flatnonzero(near);x=x[contains_xy(REG[n].buffer(.03),s[x],c[x,2])];dd=d[x]-Dw_(n,s[x],c[x,2]) if False else d[x]-swell(n,s[x],c[x,2])
        if n in THIN:kill[x[(dd>-.22)&(dd<.1)&(m[x]<3)]]=1
        else:kill[x[(dd>-.24)&(dd<.38)&((m[x]==0)|(m[x]==2))&~((np.abs(N_[x]@np.r_[nn,0])<.35)&(dd>.12)&(m[x]==2))]]=1
        if n=='estO':kill|=((c[:,0]>12.2)&(c[:,0]<16.45)&(c[:,1]>15.05)&(c[:,1]<19)&(c[:,2]>-1.9)&(c[:,2]<2.0)&(m<4))|((c[:,0]>2.7)&(c[:,0]<4.9)&(c[:,1]>-13.95)&(c[:,1]<-12.35)&(c[:,2]<1.7)&(m<3))
        if n=='estO':kill|=near&(s>18.7)&(s<21)&(c[:,2]>.05)&(c[:,2]<1.9)&(d<1.3)&(d>.1)&(m<4)
        for p,t in CUT[n]:
            x=np.flatnonzero(near);x=x[contains_xy(p,s[x],c[x,2])];kill[x[(d[x]>-t)&(d[x]<.55)&(m[x]<3)]]=1
    # loose chips of the old meshes near the new walls
    from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
    ki=np.flatnonzero(~kill&(m==0));pk_=np.unique(np.round(q/.002).astype('i8'),axis=0,return_inverse=True)[1].ravel();e=pk_[i[ki]];N1=pk_.max()+1;_,lab=connected_components(coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,2]])),(N1,N1)),directed=False);l=lab[e[:,0]];cnt=np.bincount(l);ar=np.bincount(l,np.linalg.norm(np.cross(q[i[ki][:,1]]-q[i[ki][:,0]],q[i[ki][:,2]]-q[i[ki][:,0]]),axis=1)/2);nw=np.zeros(len(ki),bool)
    for n in names:
        a,r,nn,co=FR[n];w=c[ki][:,:2]-a;s=w@r;d=w@nn;L=Ln(n);nw|=(s>-.6)&(s<L+.6)&(d>-1.3)&(d<1.4)
    bad=(ar<.45)&(np.bincount(l,nw)>cnt*.5);kill[ki[bad[l]]]=1
    if not kill.any():continue
    rem+=kill.sum();i=i[~kill];us=np.unique(i);mp=np.zeros(len(v),'i8');mp[us]=np.arange(len(us));old[k][:]=[v[us],mp[i],q[us]]
# the other stones: no more swellings, each vertex goes to the plane its neighbours make
Q=np.concatenate([o[2] for k,o in old.items()]);V=np.concatenate([o[0] for o in old.values()]);M=V['m']==0;pk=np.round(Q[M]/.002).astype('i8');u,first,inv=np.unique(pk,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();q=Q[M][first];nn_=np.zeros((len(u),3));np.add.at(nn_,inv,uv(V['n'][M]/127.));nn_/=np.maximum(np.linalg.norm(nn_,axis=1),1e-9)[:,None]
tr=cKDTree(q);_,nb=tr.query(q,24,distance_upper_bound=.45,workers=4);pad_=nb==len(q);nb[pad_]=0
for it in range(3):
    w=np.clip((np.einsum('ijk,ik->ij',nn_[nb],nn_)-.55)/.35,0,1)*~pad_;nn_=np.einsum('ij,ijk->ik',w,nn_[nb])+nn_*.2;nn_/=np.maximum(np.linalg.norm(nn_,axis=1),1e-9)[:,None]
w=np.clip((np.einsum('ijk,ik->ij',nn_[nb],nn_)-.7)/.25,0,1)*~pad_;dv=np.einsum('ijk,ik->ij',q[nb]-q[:,None],nn_);w*=np.abs(dv)<.12;mv=np.clip((w*dv).sum(1)/np.maximum(w.sum(1),1e-6),-.05,.05)*(w.sum(1)>5);q2=q+nn_*mv[:,None];print('stones moved mean',np.abs(mv).mean().round(4),'n',len(q))
Q[M]=q2[inv];nv=V['n'].copy();nv[M]=np.round(xy(nn_[inv])*127);pv=V['p'].copy();pv[M]=np.round(np.clip((xy(Q[M])-LO)/SP,0,1)*65535);V['n']=nv;V['p']=pv
at_=0
for k,o in old.items():
    v=V[at_:at_+len(o[0])];at_+=len(o[0]);v.tofile(f's6/{k}.v');o[1].astype('<u4').tofile(f's6/{k}.i');p=next(p for p in P['parts'] if p['n']==k);p['v']=len(v);p['i']=int(o[1].size)
P['parts']=[p for p in P['parts'] if p['i']>0]
def put(L_,name,blocks):
    V=np.concatenate([k for k,_,_ in L_]);Q=np.concatenate([q for _,_,q in L_]);o=np.cumsum([0]+[len(k) for k,_,_ in L_]);T=np.concatenate([t+a for (_,t,_),a in zip(L_,o)]);last=next(k for k,p in enumerate(P['parts']) if p['n'].startswith('ajout'));c=Q[T].mean(1);b=np.where(c[:,0]<-10,(c[:,1]>5).astype(int),2+(c[:,1]>-2)+(c[:,1]>9)) if blocks else np.zeros(len(T),int)
    for x in np.unique(b):
        t=T[b==x];v=V[t.ravel()];uq,ix=np.unique(v,return_inverse=True);t=ix.reshape(-1,3);w=LO+uq['p']/65535*SP;nm=f'{name}{x}';uq.tofile(f's6/{nm}.v');t.astype('<u4').tofile(f's6/{nm}.i');P['parts'].insert(last,dict(n=nm,v=len(uq),i=int(t.size),lo=w.min(0).round(2).tolist(),hi=w.max(0).round(2).tolist()));print(nm,len(uq),len(t))
put(OUT,'mur',True);put(GL,'verre',False)
pickle.dump({n:(FR[n],[(o['poly'],o.get('poly2'),o) for o in OUV[n]]) for n in names},open('fr.pkl','wb'));P['murs']=dict(size=[AW,AH],faces=[[*(FR[n][0]).round(4).tolist(),*FR[n][1].round(6).tolist(),AT[n][0],AT[n][1],PAN[n][3],1/S] for n in names]);json.dump(P,open('s6/scene.json','w'));print('removed',rem)
