from kit import *
k=Kit('tour1','tour_n1',1.27);t=k.tint
RED=t(1650,600);DARK=(74,44,34);MIR=t(200,560);STR=t(1330,622);CHW=(96,58,40);G1=t(660,690)
# wardrobe with a mirror, its front bowed
k.new('miroir');f=(.04,-1);o=(-32.60,-14.27);w=.84;P=[(-w,.42),(-.42,.55),(.42,.55),(w,.42)]
for a,b in zip(P[:-1],P[1:]):k.quad(*[np.r_[np.array(o)+np.array([-(-1),0])*0+np.array([x,-y]),1.27+z] for (x,y),z in((a,.10),(b,.10),(b,1.84),(a,1.84))],'wood',MIR,1)
for x,sg in((-w,1),(w,-1)):q=[np.array([o[0]+x,o[1]]),np.array([o[0]+x,o[1]-.42])];q=q if sg>0 else q[::-1];k.quad(*[np.r_[p,1.27+z] for p,z in((q[0],.1),(q[1],.1),(q[1],1.84),(q[0],1.84))],'wood',MIR,1)
c=[(o[0]-w,o[1])]+[(o[0]+x,o[1]-y) for x,y in P]+[(o[0]+w,o[1])]
for i in range(1,5):k.quad(*[np.r_[p,3.11] for p in(c[0],c[i],c[i+1],c[i+1])],'wood',MIR)
for x,y in((-.70,.38),(.70,.38),(-.4,.5),(.4,.5)):k.box(o,(0,-1),x-.03,x+.03,y-.05,y,0,.11,'wood',DARK)
# double bed
k.new('lit');o=(-29.27,-16.90);f=(-1,0);k.box(o,f,-.72,.72,0,.05,.15,1.0,'wood',DARK,1);k.box(o,f,-.74,.74,0,.07,1.0,1.03,'wood',DARK)
k.box(o,f,-.70,.70,1.88,1.94,.12,.68,'wood',DARK,1)
for x in(-.71,.71):k.box(o,f,x-.03,x+.03,1.72,1.97,.0,.72,'wood',DARK,1)
n=13;Y=np.linspace(.05,1.88,n);X=np.array([-.76,-.75,-.72,-.6,-.3,0,.3,.6,.72,.75,.76]);Z=np.array([.28,.5,.64,.665,.67,.67,.67,.665,.64,.5,.28]);g=np.zeros((n,len(X),3))
for i,y in enumerate(Y):
    up=.11*np.exp(-((y-.28)/.2)**2);g[i]=np.stack([o[0]-y+0*X,o[1]-X,1.27+Z+up*(np.abs(X)<.7)],1)
k.sheet(g[::-1] if 0 else g,'cloth',G1,1)
# night tables, lamps
k.new('chevet');c=(-29.50,-15.80);k.box(c,(-1,0),-.21,.21,-.18,.18,.48,.72,'wood',(96,66,48),1);k.box(c,(-1,0),-.23,.23,-.20,.20,.72,.75,'wood',(110,78,58),1);k.box(c,(-1,0),-.20,.20,-.17,.17,.12,.30,'wood',(96,66,48),1)
for x in(-.19,.19):
    for y in(-.16,.16):k.box(c,(-1,0),x-.018,x+.018,y-.018,y+.018,0,.5,'wood',(80,54,40))
k.lamp((-29.48,-15.78),.75,(214,196,170),(236,224,200),.33,.10)
k.new('chevet2');c=(-29.50,-18.02);k.box(c,(-1,0),-.24,.24,-.2,.2,.06,.62,'wood',(92,54,38),1);k.box(c,(-1,0),-.25,.25,-.21,.21,.62,.65,'plain',(60,58,60),1);k.turned(c,[(.15,.65),(.16,.67),(.02,.675)],'cloth',(226,222,212))
# day bed under its cover
k.new('divan');k.drape((-32.12,-18.36),(-30.02,-18.98),-.92,[(-.03,.05),(-.01,.3),(.03,.44),(.10,.50),(.45,.50),(.80,.51),(1.,.48)],[(0,.24,.07),(1,.12,.06)],'cloth',t(1000,600))
# white low table, its lamp
k.new('table');A,B=np.array([-32.28,-17.66]),np.array([-31.87,-17.78]);e=(B-A)/np.hypot(*(B-A));d=np.array([e[1],-e[0]]);d=d if d[1]<0 else -d;c=(A+B)/2+d*.36;k.box(c,-d,-.215,.215,-.36,.36,0.02,.36,'plain',(200,198,188),1);k.lamp(c+d*.02,.36,(176,92,66),(232,182,120),.40,.10)
# wardrobe
k.new('armoire');k.inset=.035;A,B=np.array([-33.74,-16.76]),np.array([-33.60,-15.76]);e=(B-A)/np.hypot(*(B-A));f=np.array([e[1],-e[0]]);c=(A+B)/2-f*.24;h=np.hypot(*(B-A))/2;k.box(c,f,-h,h,-.24,.24,.10,1.80,'wood',RED,1);k.box(c,f,-h-.05,h+.05,-.24,.29,1.80,1.93,'wood',RED,1)
for x in(-h+.05,h-.05):k.box(c,f,x-.05,x+.05,.12,.24,0,.1,'wood',DARK)
# chairs
k.inset=0;k.new('chaises');k.chair((-31.39,-14.42),(0,-1),CHW,(206,178,132),.90,.31,.42,.36,True)
for p in((-33.27,-18.36),(-33.72,-17.66)):k.zf=1.39;k.chair(np.array(p),(.83,.56),(84,50,36) if p[1]<-18 else (122,80,58),STR,.88,.30,.42,.36,True)
k.zf=1.27;k.chair((-33.78,-15.36),(.45,.89),(70,36,26),(120,92,62),.86,.32,.42,.36,True)
k.chair((-29.55,-19.75),(-.3,.95),(40,32,30),(180,170,150),.86,.42)
k.new('tapis')
def quarter(im):                                 # one clean quarter, the pattern being the same four times ; the shade across it evened
    h,w=im.shape[:2];q=im[:(h+1)//2,w//2:].astype('f4');l=cv2.GaussianBlur(q.mean(2),(0,0),22);q=np.clip(q*(np.median(l)/np.maximum(l,8))[...,None],0,255);q=np.concatenate([q[:,::-1],q],1);return np.concatenate([q,q[::-1]],0).astype('u1')
half=lambda im:np.concatenate([im[-(len(im)//2):][::-1],im[-(len(im)//2):]])
k.carpet((-32.58,-17.74),(-31.345,-17.74),1.80,quarter);k.carpet((-29.745,-15.48),(-30.86,-15.60),.60,half);k.carpet((-30.82,-18.33),(-29.76,-18.13),.60,half)
cv2.imwrite('own.jpg',cv2.copyMakeBorder(k.own[0],0,0,0,300,0)[:,:,::-1]);cv2.imwrite('own2.jpg',k.own[1][:,:,::-1])
if __name__=='__main__':
    k.bake('meu1',2048,1.);im=seen(k,'meu1','tour_n1');cv2.imwrite('f1.jpg',np.vstack([im[330:800],cv2.imread('gm/tour1-v.jpg')[330:800]]))
