import numpy as np,json
A='/Users/matthieuchatry/Documents/lasergrainetiere/app/src/color/salles.json'
d=np.load('ic.npz');P,c=d['P'],d['c'].astype('f4')
N=[(14.05,14.9,-.25,.66),(13.36,13.65,-.48,-.17),(16.1,16.4,-.59,-.29),(17.45,18.4,-.26,.6),(17.82,18.11,-.59,-.29),(19.4,19.7,-.59,-.29),(19.85,20.95,-.88,.47),(20.85,22.02,-1.92,.56),(22.08,22.47,-1.12,-.58)]
S=[(15.33,16.24,-.25,.8),(13.95,15.24,-1.05,.65),(14.4,14.72,.1,1.6),(16.5,16.79,-.64,-.33),(17.92,18.79,-.35,1.15),(18.17,18.45,-.64,-.33),(19.81,20.08,-.64,-.33),(21.2,22.08,-.66,.61)]
E=[(7.96,8.82,-.33,.74),(7.6,8.21,-.86,-.3),(10.33,10.7,-.35,.12),(10.88,11.15,-.85,.08)]
W=[(7.2,7.76,-.58,.22),(9.93,10.8,-.66,-.33)]
out=[]
for side,L in zip('NSEW',(N,S,E,W)):
    for a,b,z0,z1 in L:
        box={'N':(a,b,13.4,15),'S':(a,b,3.5,5),'E':(22.3,25,a,b),'W':(11.5,13.7,a,b)}[side]+(z0,z1);lo,hi=np.array(box[::2]),np.array(box[1::2])
        g=np.array([.22]*3);near=((P>lo-g)&(P<hi+g)).all(1)&~((P>lo-.03)&(P<hi+.03)).all(1);k=np.median(c[near],0);w_={'N':(P[:,1]>13.6)&(P[:,0]>15)&(P[:,0]<19.3),'S':(P[:,1]<4.8)&(P[:,0]>16)&(P[:,0]<21)}.get(side)
        if (b-a)>.9 and w_ is not None: k=np.median(c[w_&(np.abs(P[:,2]+.2)<.7)],0)
        out.append([round(float(x),2) for x in (*lo,*hi)]+[round(float(x)/255,3) for x in k])
s=json.load(open(A))
for r in s:
    if r['f']=='salle-capitulaire':r['nu']=out
    if r['f']=='meubles-capitulaire':r['aujourdhui']=True
    if r['f']=='saint-benoit':r['aujourdhui']=True;r['creuxAncien']=[{'at':[9.25,-8.5,-.33],'half':[4.3,4.45,1.94],'lean':[-.03,.025]}]
open(A,'w').write(json.dumps(s,ensure_ascii=False,separators=(',',':')));print(len(out),out[:3])
