# The rooms with photographs lose what stood in the way of the new doors and windows, and open onto the rest. rm/ -> app
import json,pickle,subprocess,numpy as np,shutil,os
from shapely import contains_xy
from sc import *
C='../../app/src/color/';FR=pickle.load(open('fr.pkl','rb'));ALL=json.load(open(C+'salles.json'))
if not os.path.exists('salles0.json'):json.dump(ALL,open('salles0.json','w'))
ALL=json.load(open('salles0.json'))
G=dict(**{'saint-benoit':dict(sudN=.26,sudS=.26,sudC=.2,sudO=.2),'boutique':dict(soN=.3,soS=.13,soE=.1),'entree-boutique':dict(soN=.3),'salle-capitulaire':dict(estO=.55,estE=.13),'meubles-capitulaire':dict(estO=.3),'passage':dict(estO=.6,estE=.3)})
shutil.rmtree('ro',ignore_errors=True);os.makedirs('ro')
for r in ALL:
    f=r['f'];v=np.fromfile(f'rm/{f}.v','u1').reshape(-1,12);i=np.fromfile(f'rm/{f}.i','<u4').reshape(-1,3)
    if f in G:
        q=np.frombuffer(v.tobytes(),'<u2').reshape(-1,6)[:,:3]/65535*np.array(r['sp'])+r['lo'];t=q[i];kill=np.zeros(len(i),bool)
        for n,dm in G[f].items():
            (a,rr,nn,co),ops=FR[n];w=t[:,:,:2]-a;s=w@rr;d=w@nn-co[0]*s-co[1];dx=d.max(1);sm=s.mean(1);zm=t[:,:,2].mean(1);kill|=(dx>-dm)&(dx<3)
            for p,p2,o in ops:
                if o['use'] in('blind','slit','window'):continue
                k=contains_xy((p2 or p).buffer(.07 if o['use']!='tracery' else .0),sm,zm);kill|=k&(d.mean(1)>-(o['T']+.03))&(d.mean(1)<2)
        i=i[~kill];us=np.unique(i);mp=np.zeros(len(v),'i8');mp[us]=np.arange(len(us));print(f,'less',kill.sum(),'of',len(kill));v=v[us];i=mp[i];r['v'],r['i']=len(v),int(i.size)
    if f=='saint-benoit':r.pop('depart',None);r.pop('regard',None);r['expo']=1.5;r['creux']=[dict(at=[9.1,-8.55,-.65],half=[4.45,4.8,1.62],lean=[-.03,.025])]
    if f=='boutique':r.pop('depart',None);r.pop('regard',None);r['expo']=1.5;r['creux']=[dict(at=[-16.55,-9.45,1.25],half=[4.1,4.68,3.42],lean=[-.035,.025]),dict(at=[-16.9,-9.5,5.2],half=[3,2.7,.55])]
    v.tofile(f'ro/{f}.v');i.astype('<u4').tofile(f'ro/{f}.i')
json.dump(ALL,open('ro/salles.json','w'))
# a stone floor inside the buildings, instead of the lawn the ground runs into

g=np.fromfile('ground_head.bin','u1').copy();N=500*475;c=g[:N*9].reshape(475,500,9);yy,xx=np.mgrid[0:475,0:500];w=uv(np.c_[-49.9+xx.ravel()*.2,-39.9+yy.ravel()*.2,np.zeros(N)]).reshape(475,500,3);U,V=w[...,0],w[...,1]
IN=((U>12.3+.0)&(U<24.2)&(V>-12.6)&(V<18.9))|((U>4.3)&(U<13)&(V>-13.0)&(V<-3.9))|((U>-20.6)&(U<-12.7)&(V>-13.8)&(V<-4.8))|((U>-21)&(U<-15.4)&(V>23.9)&(V<28.8))|((U>-27.3)&(U<-22.6)&(V>21.9)&(V<28.4))
c[IN,2:5]=[128,120,110];c[IN,8]=255;g[:N*9]=c.reshape(-1);g.tofile(C+'ground.bin');print('floor cells',IN.sum())
