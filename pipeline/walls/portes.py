# The doors, fitted to their walls: every open leaf flat against its jamb instead of through it, the corners where two walls
# did not meet closed, and no grass between a wall of the cloister and its paving. Works on sc/ (scene_codec.mjs unpack) and
# ground.bin. Run after porche.py.
import sys,json,numpy as np
from scipy import ndimage as nd
REPO=sys.argv[1];sys.path.insert(0,REPO+'/pipeline/walls')
from pan import PAN
src=open(REPO+'/pipeline/walls/ouv.py').read();ns={};s=src.index('O=lambda');e=src.index('\nfrom',s) if '\nfrom' in src[s:] else len(src)
body=src[s:];cut=[k for k in(body.find('\nif '),body.find('\nimport'),body.find('\nfrom'),body.find('\nfor '),body.find('\ndef '),body.find('\nD='),body.find('\nout')) if k>0];exec(body[:min(cut)] if cut else body,ns);OUV=ns['OUV']
C,D=.94552,.32556;VT=np.dtype([('p','<u2',3),('n','i1',3),('m','u1'),('a','u1',3),('b','u1',3)])
P=json.load(open('sc/scene.json'));LO,SP=np.array(P['LO']),np.array(P['SP'])
to_xy=lambda q:np.stack([q[...,0]*C+q[...,1]*D,-q[...,0]*D+q[...,1]*C,q[...,2]],-1);to_uv=lambda q:np.stack([q[...,0]*C-q[...,1]*D,q[...,0]*D+q[...,1]*C,q[...,2]],-1)
part={p['n']:p for p in P['parts'] if p['n'].startswith(('mur','verre'))};mesh={}
for n in part:
    v=np.fromfile(f'sc/{n}.v',VT);mesh[n]=[v,np.fromfile(f'sc/{n}.i','<u4').reshape(-1,3),to_uv(v['p']/65535*SP+LO),to_uv(v['n']/127.)]
moved={}
for n,ops in OUV.items():
    if n not in PAN or n=='galH':continue
    a,b=[np.array(x,'f8') for x in PAN[n][:2]];r=(b-a)/np.linalg.norm(b-a);nn=np.array([r[1],-r[0]])
    for o in ops:
        if o['use'] not in('door','glazed','porch') or (n=='soN' and o['use']=='porch'):continue
        for name,(v,i,q,no) in mesh.items():
            s=(q[:,:2]-a)@r;d=(q[:,:2]-a)@nn;box=(s>o['s0']-.4)&(s<o['s1']+.4)&(q[:,2]>o['z0']-.1)&(q[:,2]<o['z1']+.15)&(d>-2.2)&(d<.25);wood=box&(v['m']==8)
            if wood.sum()<20:continue
            side=no[:,:2]@r;rim=box&(v['m']!=8)&(np.abs(side)>.95)&(d<-.15);mid=(o['s0']+o['s1'])/2;one=(o['s1']-o['s0']<1. or o.get('one')) and np.ptp(s[wood])<o['s1']-o['s0']-.2
            for sg in((1,) if one else (1,-1)):
                k=wood if one else wood&((s-mid)*sg<0);j=rim&((s-mid)*sg<0)
                if k.sum()<20 or not j.any():continue
                jamb=np.median(s[j]);x=np.c_[s[k],d[k]];h=x[x[:,1]>x[:,1].max()-.06].mean(0);w,U=np.linalg.eigh(np.cov(x.T));e=U[:,1];e=e if e[1]<0 else -e
                t=np.arctan2(e[0],-e[1]);c_,s_=np.cos(-t),np.sin(-t)            # its lean off the wall's normal
                M=np.array([[c_,-s_],[s_,c_]]);y=(x-h)@M.T+h;edge=(y[:,0]*sg).min();y[:,0]+=sg*(jamb*sg+.008-edge)
                # the panes go with their leaf
                for other in {name,'verre0'}:
                    vv,_,qq,nq=mesh[other];S_=(qq[:,:2]-a)@r;D_=(qq[:,:2]-a)@nn;z=np.c_[S_,D_]-h;in_=(S_>o['s0']-.4)&(S_<o['s1']+.4)&(qq[:,2]>o['z0']-.1)&(qq[:,2]<o['z1']+.15)&(np.abs(z@[-e[1],e[0]])<.07)&(z@e>-.05)&(z@e<np.ptp(x@e)+.05)
                    kk=k if other==name else in_
                    if not kk.any():continue
                    y=z[kk]@M.T+h;y[:,0]+=sg*(jamb*sg+.008-edge);qq[kk,:2]=a+y[:,:1]*r+y[:,1:]*nn;m=np.c_[nq[kk,:2]@r,nq[kk,:2]@nn]@M.T;nq[kk,:2]=m[:,:1]*r+m[:,1:]*nn;moved.setdefault(other,np.zeros(len(vv),bool))[kk]=True
                print(f"{n:7} {o['s0']:5} {name} lean {np.degrees(t):6.1f} deg, jamb {jamb:.2f}")
for n,(v,i,q,no) in mesh.items():
    k=moved.get(n,np.zeros(len(v),bool))
    v['p'][k]=np.round((to_xy(q[k])-LO)/SP*65535);v['n'][k]=np.round(np.clip(to_xy(no[k]),-1,1)*127)
# corners left open between two walls: from, to, bottom, top, seen from
v,i,q,no=mesh['mur0'];stone=v[(v['m']==16)];V,T=[],[]
for p0,p1,z0,z1,eye in(((-20.235,-4.02),(-20.24,-4.27),-2.4,5.,(-18,-3)),((-20.31,-1.48),(-20.37,-1.32),-2.4,3.9,(-18,-1.4)),((12.30,-3.2),(12.36,-3.3),-2.3,5.,(10,-2))):
    p0,p1=np.array(p0),np.array(p1);f=p1-p0;g=np.array([f[1],-f[0]])/np.linalg.norm(f);g=g if (np.array(eye)-p0)@g>0 else -g;zs=np.linspace(z0,z1,20)
    kk=(v['m']==16)&(np.hypot(*(q[:,:2]-p0).T)<1.5);al,am=(np.median(v[x][kk],0) if kk.any() else np.median(stone[x],0) for x in 'ab')
    for za,zb in zip(zs[:-1],zs[1:]):
        c=np.array([[*p0,za],[*p1,za],[*p1,zb],[*p0,zb]]);w=np.zeros(4,VT);w['p']=np.round((to_xy(c)-LO)/SP*65535);w['n']=np.round(to_xy(np.array([[*g,0.]]*4))*127);w['m']=9;w['a']=al;w['b']=am
        t=np.array([[0,1,2],[0,2,3]]);t=t if np.cross(c[1]-c[0],c[2]-c[0])[:2]@g>0 else t[:,::-1];T.append(t+len(v)+4*len(V));V.append(w)
mesh['mur0'][0]=np.concatenate([v,*V]);mesh['mur0'][1]=np.concatenate([i,*T])
for n,(v,i,_,_) in mesh.items():v.tofile(f'sc/{n}.v');i.astype('<u4').tofile(f'sc/{n}.i');part[n]['v'],part[n]['i']=len(v),int(i.size)
json.dump(P,open('sc/scene.json','w'))
# the ground: grass squeezed between a wall and the paving takes the paving's tint
W,H,X0,Y0,ST=500,475,-49.9,-39.9,.2;G=np.dtype([('h','<u2'),('a','u1',3),('b','u1',3),('k','u1')]);raw=np.fromfile('ground0.bin','u1');g=raw[:W*H*9].view(G).reshape(H,W)
Y,X=np.mgrid[:H,:W];c=to_uv(np.stack([X0+X*ST,Y0+Y*ST,X*0],-1).astype('f8'));a=g['a'].astype('f4');green=(a[...,1]>a[...,0]*1.02)
near=np.zeros((H,W),bool)
for n in('estO','sudN','soN','galS','galI'):
    p,b=[np.array(x,'f8') for x in PAN[n][:2]];L=np.linalg.norm(b-p);r=(b-p)/L;nn=np.array([r[1],-r[0]]);s=(c[...,:2]-p)@r;d=(c[...,:2]-p)@nn;near|=(s>-.2)&(s<L+.2)&(d>-1.5)&(d<.75)
bad=near&green;good=~nd.binary_dilation(green,iterations=1);dist,(jy,jx)=nd.distance_transform_edt(~good,return_indices=True);k=bad&(dist*ST<1.6);print('ground cells',k.sum(),'of',bad.sum())
new=g.copy();new['a'][k]=g['a'][jy[k],jx[k]];new['k'][k]=g['k'][jy[k],jx[k]];g[:]=new;raw.tofile(REPO+'/app/src/color/ground.bin')
