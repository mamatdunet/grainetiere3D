# Last touches east of the passage : the bush is a bush, the way in is clear, the buttress is whole.
from sc import *
from gr import *
import json
g=ground()[0];P=plan('s4');LO,SP=np.array(P['LO'],'f8'),np.array(P['SP'],'f8');by={p['n']:p for p in P['parts']}
def save(n,v,i):
    used=np.unique(i);m=np.zeros(len(v),'i8');m[used]=np.arange(len(used));v=v[used];i=m[i].astype('<u4');v.tofile(f's4/{n}.v');i.tofile(f's4/{n}.i');by[n]['v']=len(v);by[n]['i']=i.size
for n in[k for k in by if k!='far']:
    v=np.fromfile(f's4/{n}.v',VT);i=np.fromfile(f's4/{n}.i','<u4').reshape(-1,3);w=LO+v['p']/65535*SP;q=uv(w);u,b,z=q.T
    if not((u>24)&(u<42)&(b>-8)&(b<11)).any():continue
    h=z-height(g,w[:,0],w[:,1]);c=q[i].mean(1);hc=h[i].mean(1);reg=(c[:,0]>25.75)&(c[:,0]<42)&(c[:,1]>-8)&(c[:,1]<10)&(c[:,2]<4)
    arch=(c[:,0]>24.1)&(c[:,0]<25.3)&(np.abs(c[:,1]-2.42)<.62)&(c[:,2]<.25+.6*np.sqrt(np.clip(1-((c[:,1]-2.42)/.66)**2,0,1)))&(c[:,2]>-1.85)
    drop=(reg&(hc<.5))|arch;bush=(u>25.75)&(u<31.5)&(b>-1.5)&(b<8.5)&(h>.3)&(z<4)&(v['m']!=3);v['m'][bush]=6;v['a'][bush]=np.clip(np.array([84,108,52])+(np.random.default_rng(1).normal(0,7,(bush.sum(),1))),0,255).astype('u1')
    print(n,'low',int((reg&(hc<.5)).sum()),'door',int(arch.sum()),'bush',int(bush.sum()));save(n,v,i[~drop])
    if n=='ajout2':
        pass
n='ajout2';v=np.fromfile(f's4/{n}.v',VT);i=np.fromfile(f's4/{n}.i','<u4').reshape(-1,3)
def quad(p,mat=0):
    global v,i
    p=np.array(p,'f8');a=max(2,int(np.linalg.norm(p[1]-p[0])/.12));b=max(2,int(np.linalg.norm(p[3]-p[0])/.12));s,t=np.meshgrid(np.linspace(0,1,a+1),np.linspace(0,1,b+1));G=((1-t)[...,None]*((1-s)[...,None]*p[0]+s[...,None]*p[1])+t[...,None]*((1-s)[...,None]*p[3]+s[...,None]*p[2])).reshape(-1,3);nn=np.cross(p[1]-p[0],p[3]-p[0]);nn/=np.linalg.norm(nn);G=G+nn*np.random.default_rng(5).uniform(-.012,.012,(len(G),1));k=np.zeros(len(G),VT);k['p']=np.round((xy(G)-LO)/SP*65535);k['n']=np.round(xy(nn)*127);k['m']=mat;k['a']=np.clip(np.array([155,141,114])+np.random.default_rng(6).normal(0,6,(len(G),1)),0,255);k['b']=np.round(np.sqrt(np.array([.30,.37,.40])/2*(.55+.45*np.clip((G[:,2:]+2.2)/2,0,1)))*255)
    id=np.arange(len(G)).reshape(b+1,a+1);q=np.stack([id[:-1,:-1],id[:-1,1:],id[1:,1:],id[1:,:-1]],-1).reshape(-1,4);i=np.concatenate([i,len(v)+q[:,[0,1,2]],len(v)+q[:,[0,2,3]]]);v=np.concatenate([v,k])
f=lambda u,v0,v1,z0,z1:quad([[u,v0,z0],[u,v1,z0],[u,v1,z1],[u,v0,z1]])
f(25.40,.38,1.27,-2.2,.05);quad([[25.4,1.27,-2.2],[24.9,1.27,-2.2],[24.9,1.27,.7],[25.4,1.27,.7]]);f(24.94,-.5,-.02,-.6,.55);f(24.93,.0,.4,-.6,0.);f(24.88,1.25,1.74,-2.2,.75);quad([[24.9,1.74,-2.2],[24.0,1.70,-2.2],[24.0,1.70,.35],[24.9,1.74,.35]])
save(n,v,i);json.dump(P,open('s4/scene.json','w'))
# nothing of what was added may close a way the visit or the drone takes
import json as js
d=js.load(open('../depot/app/src/drone.json'));t=js.load(open('../depot/app/src/tour.json'));from scipy.spatial import cKDTree
way=[np.array(d['today'])[:,:3]]+[np.array([k[:3] for k in x]) for x in t['chains']];pts=np.concatenate([np.stack([np.interp(np.linspace(0,len(w)-1,len(w)*8),np.arange(len(w)),w[:,k]) for k in range(3)],1) for w in way]);tr=cKDTree(uv(pts))
for n in('ajout0','ajout1','ajout2'):
    v=np.fromfile(f's4/{n}.v',VT);i=np.fromfile(f's4/{n}.i','<u4').reshape(-1,3);c=uv(LO+v['p']/65535*SP)[i].mean(1);e,_=tr.query(c);k=(e<np.where((np.abs(c[:,0]+15.8)<1)&(np.abs(c[:,1]+4.9)<1.2)|(c[:,0]>23),.6,.32))&(c[:,2]-(-2)>.25);print(n,'in the way',k.sum(),np.unique(c[k].round(0)[:,:2],axis=0).tolist()[:12]);save(n,v,i[~k])
json.dump(P,open('s4/scene.json','w'))
