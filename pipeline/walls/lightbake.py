# The light of the sky on what west.py, links.py and heights.py draw, and what the walls send back of it, in two bounces, for the rooms
# not to be black. Writes newp/{v.bin,i.bin,n.json} for add_rebuilt.mjs.  python3 lightbake.py west corner south belfry heights
import sys;sys.path.insert(0,'stub');sys.path.insert(0,sys.argv.pop(1)) # the folder of fly_drone.py
import numpy as np,open3d as o3d,json,os
from sc import *
from fly_drone import Model
from pathlib import Path
names=sys.argv[1:];U='un';P=plan(U);LO=np.array(P['LO'],'f8');SP=np.array(P['SP'],'f8');SUN=uv(np.array(P['L'],'f8'));SUN/=np.linalg.norm(SUN)
ALB=np.zeros((32,3));ALB[3]=.36,.17,.09;ALB[10]=.55,.5,.42;ALB[11]=.29,.25,.2;ALB[12]=.40,.35,.28;ALB[13]=.35,.16,.09;ALB[14]=.1;ALB[15]=.115,.062,.032;ALB[16]=.02;ALB[17]=.27,.24,.19
# what life.py adds : linen, red cloth, straw, bread, leaves, soil, wax, flame, brass, blue cloth, sacking, fruit, leather
for i,c in enumerate(((.6,.56,.48),(.32,.05,.04),(.42,.3,.13),(.42,.24,.1),(.1,.17,.045),(.11,.07,.045),(.62,.54,.38),(1,.45,.12),(.4,.28,.1),(.08,.13,.24),(.36,.29,.2),(.4,.14,.05),(.15,.07,.035))): ALB[18+i]=c
CIEL,SOL=1.55,np.array([2.9,2.65,2.28])
p,nn,mm,T,parts,p2=[],[],[],[],{},[];nv=ni=0
for name in names:
    z=np.load(name+'.npz');q,n,m=z['q'],z['n'],z['m'];o_=np.argsort(m==14,kind='stable');q,n,m=q[o_],n[o_],m[o_]
    key=np.concatenate([np.round(q.reshape(-1,3)*1000),np.round(np.repeat(n,4,0)*127),np.repeat(m,4)[:,None]],1).astype('i4');_,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel()
    a=q.reshape(-1,3)[ix];c=np.zeros_like(a);k=np.zeros(len(a));np.add.at(c,inv,np.repeat(q.mean(1),4,0));np.add.at(k,inv,1);c/=k[:,None];nx=np.repeat(n,4,0)[ix]
    I=inv.reshape(-1,4);t=np.concatenate([I[:,[0,1,2]],I[:,[0,2,3]]],1).reshape(-1,3);op=int((m!=14).sum())*6
    p.append(a);p2.append(a+(c-a)*.08+nx*.045);nn.append(nx);mm.append(np.repeat(m,4)[ix]);T.append(t+nv);parts[name]=[ni,t.size,op];nv+=len(a);ni+=t.size
p,nn,mm,T,p2=map(np.concatenate,(p,nn,mm,T,p2))
# around : today's abbey less what gives way to the rebuilt one, and the rest of the rebuilt one
V,F,D,K=merged(U);mod=Model(Path(U));c=V[F].mean(1);F=F[~mod.gone(c)];BV=(D['b']/255.)**2*2;AV=(D['a']/255.)**2
e=json.load(open('eglise.json'));w=np.fromfile(U+'/church.v','u1').reshape(-1,16);cv=uv(LO+w[:,:6].copy().view('<u2')/65535*SP);cf=np.fromfile(U+'/church.i','<u4').reshape(-1,3)
alone=names==['rooms'];OUT='newr' if alone else 'newp'
if alone: c=V[F].mean(1);F=F[~((c[:,2]>-2.27)&(c[:,2]<1.62)&(np.abs(c[:,0]-9.3)<4.2)&(np.abs(c[:,1]+8.5)<4.3)|(np.abs(c[:,0]-18)<5.5)&(np.abs(c[:,1]-9.3)<4.9)&(c[:,2]<2.2)&(c[:,2]>-2.3))]   # what the laser saw in them today
cf=np.concatenate([cf[e['parts'][n][0]//3:(e['parts'][n][0]+e['parts'][n][2])//3] for n in(e['parts'] if alone else('church','galleries','refectory')) if n!='rooms'])
# the real walls and vaults of the chapter house, whose own model stays (rm/ comes from rooms_un.mjs) : what they send back, about as in its photographs
if alone:
    r=next(r for r in json.load(open(Path(__file__).parents[2]/'app/src/color/salles.json')) if r['f']=='salle-capitulaire');k=np.fromfile('rm/salle-capitulaire.v','u1').reshape(-1,12)
    k=np.array(r['lo'])+k[:,:6].copy().view('<u2')/65535*np.array(r['sp']);cf=np.concatenate([cf,np.fromfile('rm/salle-capitulaire.i','<u4').reshape(-1,3)+len(cv)])
    w=np.concatenate([w,np.zeros((len(k),16),'u1')]);w[len(cv):,9]=12;w[len(cv):,10:16]=np.full(3,int(np.sqrt(.16)*65535),'<u2').view('u1');cv=np.concatenate([cv,k])
allv=np.concatenate([V,cv,p]);opq=mm[T[:,0]]!=14;allf=np.concatenate([F,cf+len(V),T[opq]+len(V)+len(cv)])
alb=np.concatenate([AV,ALB[np.minimum(w[:,9],31)],ALB[mm]]);Bv=np.concatenate([BV,(w[:,10:16].copy().view('<u2')/65535.)**2*2,np.zeros((len(p),3))]);off=len(V)+len(cv)
fn=np.cross(allv[allf[:,1]]-allv[allf[:,0]],allv[allf[:,2]]-allv[allf[:,0]]);fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12
s=o3d.t.geometry.RaycastingScene();s.add_triangles(allv.astype('f4'),allf.astype('u4'));cast=lambda O,d:s.cast_rays(o3d.core.Tensor(np.concatenate([O,d],-1).astype('f4').reshape(-1,6)))
R=160;i=np.arange(R)+.5;r=np.sqrt(i/R);a=i*2.399963;h=np.stack([r*np.cos(a),r*np.sin(a),np.sqrt(1-r*r)],-1)
t=np.where(np.abs(nn[:,2:])<.9,[[0,0,1.]],[[1.,0,0]]);x=np.cross(t,nn);x/=np.linalg.norm(x,axis=1,keepdims=True);y=np.cross(nn,x)
base=np.zeros((len(p),3));HF=np.full((len(p),R),-1,'i4');HS=np.zeros((len(p),R),'f4')
for j in range(0,len(p),4000):
    k=slice(j,j+4000);d=(h[None,:,0,None]*x[k,None]+h[None,:,1,None]*y[k,None]+h[None,:,2,None]*nn[k,None]);O=np.broadcast_to(p2[k,None],d.shape);H=cast(O,d);th=H['t_hit'].numpy().reshape(d.shape[:2]);f=~np.isfinite(th);up=d[...,2]>0
    base[k]=(f&up).mean(1)[:,None]*np.array([.60,.76,.84])+(f&~up).mean(1)[:,None]*np.array([.075,.075,.055])+.004
    ids=H['primitive_ids'].numpy().reshape(th.shape).astype('i8');HF[k]=np.where(f,-1,ids);w_=np.where(~f);q=O[w_]+d[w_]*(th[w_]-.02)[:,None];N_=fn[ids[w_]];N_=N_*-np.sign((N_*d[w_]).sum(1))[:,None];c_=N_@SUN;g=c_>0;v=np.zeros(len(q));v[g]=c_[g]*~np.isfinite(cast(q[g]+N_[g]*.02,np.broadcast_to(SUN,q[g].shape))['t_hit'].numpy());HS[k][w_]=v
base[mm==25]+=1.6                             # flames give their own light
B=base
for it in range(3):
    Bv[off:]=B;tB=Bv[allf].mean(1);tA=alb[allf[:,0]];N2=np.zeros_like(B)
    for j in range(0,len(p),8000):
        k=slice(j,j+8000);f=HF[k];hit=f>=0;N2[k]=(np.where(hit[...,None],tA[f]*(tB[f]+SOL/CIEL*HS[k][...,None]),0)).mean(1)
    B=base+N2;print(it,np.median(B,0).round(3))
wd=xy(p);wn=xy(nn);v=np.zeros((len(p),16),'u1');u16=lambda a:np.round(a).clip(0,65535).astype('<u2').view('u1').reshape(-1,6);v[:,0:6]=u16((wd-LO)/SP*65535);v[:,6:9]=np.round(wn*127).astype('i1').view('u1').reshape(-1,3);v[:,9]=mm;v[:,10:16]=u16(np.sqrt(np.clip(B/2,0,1))*65535)
os.makedirs(OUT,exist_ok=True);v.tofile(OUT+'/v.bin');T.astype('<u4').tofile(OUT+'/i.bin');json.dump(parts,open(OUT+'/n.json','w'));print(len(p),len(T),parts)
