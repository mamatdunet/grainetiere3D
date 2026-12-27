# The shop's door, redrawn on the laser: its carved porch on the gallery side (put in the big model, folder sc/), its leaf open
# against the jamb as it was scanned, and the paving behind it (a small room model, folder porte/, to pack with encode_room.mjs).
# Run in a folder with sc/ (scene_codec.mjs unpack) and top.npz, the paving of the shop seen from above.
import sys,json,os,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
REPO=sys.argv[1];C,D=.94552,.32556
VT=np.dtype([('p','<u2',3),('n','i1',3),('m','u1'),('a','u1',3),('b','u1',3)])
P=json.load(open('sc/scene.json'));LO,SP=np.array(P['LO']),np.array(P['SP'])
to_xy=lambda q:np.c_[q[:,0]*C+q[:,1]*D,-q[:,0]*D+q[:,1]*C,q[:,2]];to_uv=lambda q:np.c_[q[:,0]*C-q[:,1]*D,q[:,0]*D+q[:,1]*C,q[:,2]]
U0,Z0,FL=-15.845,-.465,-1.955                      # centre of the arch, foot of the threshold
wall=lambda u:-4.15+.046*(u+17)                     # the gallery's face
part=next(p for p in P['parts'] if p['n']=='mur0')
v=np.fromfile('sc/mur0.v',VT);i=np.fromfile('sc/mur0.i','<u4').reshape(-1,3);q=to_uv(v['p']/65535*SP+LO);c=q[i].mean(1)
near=(c[:,0]>-17.2)&(c[:,0]<-14.6)&(c[:,1]>-5.6)&(c[:,1]<-4.1)&(c[:,2]>-2.4)&(c[:,2]<.75);kill=near&np.isin(v['m'][i[:,0]],(8,9));i=i[~kill];print('removed',kill.sum())
rng=np.random.default_rng(5);V,T=[],[]
def quad(p,n,al,b):
    p=np.asarray(p,'f8');n=np.asarray(n,'f8');n=n/np.linalg.norm(n,axis=1)[:,None];k=np.zeros(4,VT);k['p']=np.round((to_xy(p)-LO)/SP*65535);k['n']=np.round(to_xy(n)*127);k['m']=9;k['a']=np.clip(al,0,255);k['b']=np.clip(b,0,255)
    f=np.array([[0,1,2],[0,2,3]]);g=np.cross(p[1]-p[0],p[2]-p[0]);f=f if g@n.mean(0)>0 else f[:,::-1];T.append(f+4*len(V));V.append(k)
# radius, depth from the wall's face: read on the laser at z=-.8
prof=np.array([(.625,-.60),(.625,-.52),(.633,-.47),(.655,-.43),(.69,-.39),(.71,-.35),(.72,-.31),(.76,-.285),(.86,-.262),(.895,-.25),(.90,-.22),(.90,-.15),(.93,-.105),(.965,-.07),(.98,-.03),(.98,.02),(1.0,.05),(1.03,.055),(1.05,.036),(1.075,.056),(1.105,.05),(1.12,.0)])
flat=prof.copy();flat[prof[:,1]>-.02]=np.c_[np.linspace(.985,1.09,(prof[:,1]>-.02).sum()),np.r_[0,np.full((prof[:,1]>-.02).sum()-2,.006),0]]
light=lambda d,z:np.array([43,44,43])*(.72+.28*np.clip((d+.6)/.6,0,1))*(1 if z>-1.6 else .9)
def strip(pr,pos,nor,t0,t1,al):                      # one stone, between two places along the opening
    ts=np.linspace(t0,t1,max(2,int(abs(t1-t0)/(.12 if pr is flat else .09))+1))
    dr=np.gradient(pr[:,0]);dd=np.gradient(pr[:,1]);n2=np.c_[-dd,dr];n2/=np.linalg.norm(n2,axis=1)[:,None]
    for a,b in zip(ts[:-1],ts[1:]):
        for j in range(len(pr)-1):
            pts,ns,ls=[],[],[]
            for t,k in((a,j),(b,j),(b,j+1),(a,j+1)):
                x=pos(t,pr[k,0]);pts.append([x[0],wall(x[0])+pr[k,1],x[1]]);e=nor(t);ns.append([e[0]*n2[k,0],n2[k,1],e[1]*n2[k,0]]);ls.append(light(pr[k,1],x[1]))
            quad(pts,ns,al,np.array(ls))
STONE=np.array([157,140,118.]);JOINT=STONE*.62
def run(pr,pos,nor,cuts,gap):
    for a,b in zip(cuts[:-1],cuts[1:]):
        warm=rng.uniform(-1,1);strip(pr,pos,nor,a+gap,b-gap,STONE*rng.uniform(.88,1.08)*[1+.05*warm,1,1-.05*warm])
    low=pr-[0,.006]
    for a in cuts[1:-1]:strip(low,pos,nor,a-gap,a+gap,JOINT)
arch=np.linspace(0,np.pi,14);arch[1:-1]+=rng.uniform(-.03,.03,12)
run(prof,lambda t,r:(U0+r*np.cos(t),Z0+r*np.sin(t)),lambda t:(np.cos(t),np.sin(t)),arch,.008)
for sg in(1,-1):
    cuts=np.r_[FL-.13,-1.62,-1.22,-.86,Z0]+np.r_[0,rng.uniform(-.05,.05,3),0]
    run(flat,lambda t,r,sg=sg:(U0+sg*r,t),lambda t,sg=sg:(sg,0),cuts,.007)
# the threshold, its worn step down to the gallery
us=np.linspace(U0-1.0,U0+1.0,9);vs=[-4.76,-4.6,-4.4,-4.17]
for a,b in zip(us[:-1],us[1:]):
    al=STONE*rng.uniform(.86,.98)
    for y0,y1 in zip(vs[:-1],vs[1:]):quad([(a,y0,FL),(b,y0,FL),(b,y1,FL),(a,y1,FL)],[[0,0,1]]*4,al,[[40,41,40]]*4)
    quad([(a,-4.17,FL),(b,-4.17,FL),(b,-4.15,FL-.3),(a,-4.15,FL-.3)],[[0,1,0]]*4,al*.9,[[34,35,34]]*4)
V=np.concatenate(V);T=np.concatenate(T)+len(v);v=np.concatenate([v,V]);i=np.concatenate([i,T]);k,i=np.unique(i,return_inverse=True);v=v[k];i=i.reshape(-1,3)
v.tofile('sc/mur0.v');i.astype('<u4').tofile('sc/mur0.i');part['v'],part['i']=len(v),i.size;json.dump(P,open('sc/scene.json','w'))
print('porch',len(T),'triangles')

# --- the leaf and the paving, dressed with photographs
AW,AH=1500,1100;atlas=np.zeros((AH,AW,3),'f4')
im=np.asarray(Image.open(REPO+'/app/src/photos/porte-boutique.jpg').convert('RGB')).astype('f4')
W0,H0=1.27,2.115;SPR=1.50                            # the leaf: width, height, where its round top starts
def homography(a,b):
    M=[];r=[]
    for (x,y),(u,w) in zip(a,b):M+=[[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-w*x,-w*y]];r+=[u,w]
    return np.r_[np.linalg.solve(np.array(M),np.array(r)),1].reshape(3,3)
tw,th=500,832;HM=homography([(0,0),(W0,0),(W0,SPR),(0,SPR)],[(24,896),(205,893),(200,388),(19,381)])
X,Y=np.meshgrid((np.arange(tw)+.5)/tw*W0,(1-(np.arange(th)+.5)/th)*H0);w=np.stack([X,Y,X*0+1],-1)@HM.T;xy=w[...,:2]/w[...,2:]
top=lambda x:SPR+(H0-SPR)*np.sqrt(np.clip(1-((x-W0/2)/(W0/2))**2,0,1))
leaf=np.stack([nd.map_coordinates(im[...,k],[xy[...,1],xy[...,0]],order=1,mode='nearest') for k in range(3)],-1)
good=(Y<top(X)-.05)&(X>.03)&(X<W0-.03);j=nd.distance_transform_edt(~good,return_indices=True)[1];leaf=leaf[j[0],j[1]];atlas[:th,:tw]=leaf
# its other side is not in any photograph used here: the same planks, plain, with three ledges
back=np.zeros((th,tw,3),'f4');grain=nd.gaussian_filter(rng.normal(0,1,(th,tw)),(30,.8));grain/=grain.std();pl=(X/W0*8).astype(int);tone=rng.uniform(.88,1.1,9)[pl];edge=np.abs(X/W0*8-np.round(X/W0*8))<.02
back[:]=np.array([92,72,56]);back*=(tone*(1+.07*grain)*np.where(edge,.5,1))[...,None]
for y in(.22,.95,1.62):
    k=(np.abs(Y-y)<.075);back[k]*=1.12;back[(np.abs(Y-y+.085)<.012)]*=.55
atlas[:th,tw+10:2*tw+10]=back
z=np.load('top.npz');g=z['im'].astype('f4');bad=(z['t']>.215)|(z['t']<.12);yy,xx=np.mgrid[:g.shape[0],:g.shape[1]]
hole=(yy<322)&(xx<432-(yy-60)*.652+16)
k=(yy>120)&(yy<300)&~hole&(xx<440);m1,s1=g[k].mean(0),g[k].std(0);k=(yy>385)&(yy<560)&(xx>240)&(xx<440);m0,s0=g[k].mean(0),g[k].std(0);twin=(g-m0)/s0*s1*.9+m1
mix=nd.gaussian_filter(hole.astype('f4'),2.5)[...,None];s=np.roll(twin,-262,0);fill=g*(1-mix)+s*mix;s=np.roll(fill,-112,0);k=np.clip((112-yy)/14,0,1)[...,None]*np.maximum(mix,(yy<60)[...,None]);fill=fill*(1-k)+s*k
x0,x1,y0,y1=200,452,22,330;fl=np.clip(fill[y0:y1,x0:x1],0,255);fl=np.asarray(Image.fromarray(fl.astype('u1')).resize(((x1-x0)*18//10,(y1-y0)*18//10),3)).astype('f4');fh,fw=fl.shape[:2];atlas[:fh,2*tw+20:2*tw+20+fw]=fl
atlas[900:1000,:200]=[128,112,96];atlas[900:1000,:200]+=nd.gaussian_filter(rng.normal(0,60,(100,200)),2)[...,None];atlas[900:1000,210:410]=[58,46,38]
Image.fromarray(np.clip(atlas,0,255).astype('u1')).save('porte.png')
V,T,Q=[],[],[]
def tri(p,uv,n):
    p=np.asarray(p,'f8');
    for f in ((0,1,2),(0,2,3)) if len(p)==4 else ((0,1,2),):
        f=list(f);g_=np.cross(p[f[1]]-p[f[0]],p[f[2]]-p[f[0]]);f=f if g_@np.asarray(n,'f8')>0 else f[::-1];T.append([len(V)+k for k in f])
    V.extend(p.tolist());Q.extend([[a/AW,b/AH] for a,b in uv])
# hinge at the west jamb, turned as on the day of the scan
hin,free=np.array([-16.43,-4.74]),np.array([-16.27,-6.0]);e=(free-hin)/np.linalg.norm(free-hin);n=np.array([-e[1],e[0]]);n=n if n[0]>0 else -n
xs=(1-np.cos(np.linspace(0,np.pi,25)))/2*W0;xs[[0,-1]]=[.004,W0-.004]
at=lambda x,h,d:[*(hin+e*(W0-x)+n*d),FL+.012+h]      # x from the free edge, as in the photograph
for a,b in zip(xs[:-1],xs[1:]):
    ta,tb=min(top(a),H0),min(top(b),H0)
    tri([at(a,0,.04),at(b,0,.04),at(b,tb,.04),at(a,ta,.04)],[(a/W0*tw,th-2),(b/W0*tw,th-2),(b/W0*tw,(1-tb/H0)*th+1),(a/W0*tw,(1-ta/H0)*th+1)],[*n,0])
    o=tw+10;tri([at(a,0,0),at(b,0,0),at(b,tb,0),at(a,ta,0)],[(o+a/W0*tw,th-2),(o+b/W0*tw,th-2),(o+b/W0*tw,(1-tb/H0)*th+1),(o+a/W0*tw,(1-ta/H0)*th+1)],[*-n,0])
    dark=[(230,920),(250,920),(250,960),(230,960)];tri([at(a,ta,0),at(b,tb,0),at(b,tb,.04),at(a,ta,.04)],dark,[0,0,1])
for x,s in((xs[0],-1),(xs[-1],1)):tri([at(x,0,0),at(x,0,.04),at(x,top(x),.04),at(x,top(x),0)],dark,[*(-e*s),0])
# the rebate the leaf shuts against, and the paving
ring=[(U0+r_*np.cos(t),Z0+r_*np.sin(t)) for t in np.linspace(0,np.pi,25) for r_ in(.62,.80)];sw=[(20,910),(20,990),(60,990),(60,910)]
for k in range(24):p=[ring[2*k],ring[2*k+1],ring[2*k+3],ring[2*k+2]];tri([(a,wall(a)-.60,b) for a,b in p],sw,[0,-1,0])
for s in(1,-1):tri([(a,wall(a)-.60,b) for a,b in((U0+s*.62,Z0),(U0+s*.80,Z0),(U0+s*.80,FL),(U0+s*.62,FL))],[(20,910),(20,990),(180,990),(180,910)],[0,-1,0])
X0,X1,Y1,Y0=[-18+x0/150,-18+x1/150,-4.5-y0/150,-4.5-y1/150];o=2*tw+20;Zf=-1.93
tri([(X0,Y0,Zf),(X1,Y0,Zf),(X1,Y1,Zf),(X0,Y1,Zf)],[(o+1,fh-1),(o+fw-1,fh-1),(o+fw-1,1),(o+1,1)],[0,0,1])
V,T,Q=np.array(V),np.array(T),np.array(Q);os.makedirs('porte',exist_ok=True);lo=V.min(0);sp=V.max(0)-lo
r=np.zeros(len(V),np.dtype([('p','<u2',3),('x','<u2'),('uv','<u2',2)]));r['p']=np.round((V-lo)/sp*65535);r['uv']=np.round(np.clip(Q,0,1)*65535);r.tofile('porte/v.bin');T.astype('<u4').tofile('porte/i.bin')
json.dump({'nom':'Porte de la boutique','avec':'boutique','lo':lo.tolist(),'sp':sp.tolist()},open('porte/plan.json','w'),ensure_ascii=False)
O=REPO+'/app/src/color/porte-boutique';a=Image.open('porte.png');a.save(O+'.jpg',quality=86);a.resize((AW//2,AH//2),1).save(O+'-2048.jpg',quality=80)
