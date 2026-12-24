# the architecture alone : what stands in front of the walls goes, what it hid is filled
import numpy as np,cv2,sys,time
from tmap import L
W=1440;h=.02;t0=time.time()
def span(a,b): return np.arange(a,b+1 if b>=a else b+1+W)%W
# profile bands ; openings (from, to, lowest, highest, depth) ; places where the profile is drawn straight between its ends ; what is kept in front
# flat : (from, to, lowest, highest, part of the depths seen) a pane or a door ; ext : what stands above goes on down
CFG={'tour_n0':dict(band=[(.45,.75)],top=.80,open=[(96,212,-3,-.12,1.3),(262,445,-3,-.42,1.9),(640,765,-3,-.42,1.8),(770,812,-1.7,-.55,.6),(820,935,-3,.62,.7),(936,1040,-3,2,.5)],line=[(140,214),(468,582),(1250,1292)],keep=[(815,1040,-3,2)],
  flat=[(100,206,-3,-.62,.5),(262,445,-3,-1.97,.5),(645,762,-3,-1.96,.5),(773,809,-1.65,-.62,.6),(838,922,-3,-.85,.75)],ext=[]),
'tour_n1':dict(band=[(3.75,4.6)],top=5.05,open=[(78,176,0,3.14,1.2),(236,322,0,3.2,.35),(1132,1262,1.95,4.75,.35),(838,962,0,4.95,.8),(996,1032,2.3,3.3,.5)],line=[(312,366)],keep=[(833,990,0,3.42),(805,990,3.42,9)],
  flat=[(96,172,0,3.1,.5),(242,316,0,3.12,.8),(1150,1212,2.0,4.6,.6),(850,958,3.78,4.72,.6),(856,948,0,3.45,.6),(1000,1030,2.35,3.25,.6)],ext=[]),
'tour_n2':dict(band=[(7.15,7.45)],top=7.5,open=[(396,432,5.4,7.6,.5),(1172,1232,6.15,7.6,.5)],line=[],keep=[(455,690,0,7.6),(780,960,0,20)],
  flat=[(1346,124,0,7.6,.5),(402,424,5.5,7.45,.6),(1180,1212,6.25,7.45,.6)],ext=[(455,535,6.12,6.3)])}
# the walls, read by eye on the survey's plans (metres from the axis) ; the survey then sets them to the centimetre
OUT={'tour_n0':[(-2.45,1.87),(-1,1.9),(.8,1.88),(1.2,1.6),(1.5,1.2),(1.72,.7),(1.87,0),(1.92,-.7),(1.9,-1.3),(1.7,-2.1),(1.3,-2.75),(.8,-3.28),(.3,-3.3),(-.55,-3.23),(-1.9,-4.45),(-2.4,-4.25),(-2.2,-3.7),(-1.8,-2.7),(-1.7,-2.47),(-2.75,-1.13),(-2.9,-1.18),(-3.05,-.7),(-3.07,-.3),(-2.95,.5),(-2.7,1.3)],
'tour_n1':[(1.1,1.51),(1.5,1.),(1.85,.45),(2.,.1),(2.08,-.8),(2.1,-1.5),(2.03,-2.1),(1.85,-2.75),(2.3,-3.4),(2.55,-3.9),(2.62,-4.2),(1.7,-4.78),(1.1,-4.4),(.97,-3.9),(0,-3.67),(-.8,-3.42),(-1.2,-3.22),(-1.12,-2.77),(-2.4,-1.12),(-2.82,-1.26),(-2.84,-.8),(-2.75,0),(-2.48,1.3),(-1,1.4),(.2,1.5)],
'tour_n2':[(.65,4.37),(.7,2.6),(.75,2.13),(1.,2.07),(1.25,1.87),(1.8,1.17),(1.8,-.85),(1.9,-1.4),(1.77,-2.2),(2.2,-2.7),(2.4,-3.3),(2.5,-3.75),(1.7,-4.25),(1.3,-3.92),(.5,-4.1),(-.2,-4.17),(-1,-4.08),(-2.15,-3.62),(-1.73,-2.42),(-1.95,-2.3),(-2.85,-1.2),(-2.68,-1.05),(-2.95,-.7),(-2.98,-.2),(-2.9,.45),(-3.8,.72),(-3.2,1.95),(-2.4,2.9),(-1.67,3.52),(-1.87,4.1),(-1.35,4.3),(-.85,4.45)]}
# the great beams under the ceilings : from, to, half their width, how low they may hang
BEAM={'tour_n0':[(-1.3,1.87,.55,-3.3,.24,.3)],'tour_n1':[(-2.68,.33,2.06,-1.95,.09,3.7),(-2.72,.05,2.02,-2.25,.09,3.7)],'tour_n2':[]}
FRONT={'tour_n0':.32,'tour_n1':.75,'tour_n2':1.8}
# the guards' room : what opens at the back of its three niches, read on the points to the centimetre. An arrow slit with its
# round hole for a gun : direction of the niche, how far to its left, the hole (height, radius), the cross, top and bottom, distance.
SLIT=[(353.5,.10,-1.69,.09,-1.42,-1.12,-1.87,3.8),(675,.125,-1.79,.095,-1.515,-1.21,-1.93,4.35),(973,.185,-1.835,.10,-1.55,-1.27,-2.0,4.85)]
DAY=(973,-.13,.20,.90,1.34,4.6)                     # and the small glazed opening on top of the third : from, to, lowest, highest
NICHE=[(262,445,-1.97,-.42),(640,765,-1.96,-.42),(944,1036,-2.03,1.47)]
def local(P,t0):
    x0,y0=-31.05,-16.05;a=t0/W*2*np.pi;return (P[:,0]-x0)*np.cos(a)+(P[:,1]-y0)*np.sin(a),-(P[:,0]-x0)*np.sin(a)+(P[:,1]-y0)*np.cos(a)
def slits(P,grow=0.):                               # through which one sees the day
    o=np.zeros(len(P),bool);h=P[:,2]
    for t0,xs,zh,rh,zx,zt,zb,far in SLIT:
        d,x=local(P,t0);x=np.abs(x-xs);o|=(d>far)&(((x<.021+grow)&(h>zb-grow)&(h<zt+grow))|(np.hypot(x,h-zh)<rh+grow)|((x<.045+grow)&(np.abs(h-zx)<.025+grow)))
    return o
def day(P,grow=0.):
    t0,a,b,lo,hi,far=DAY;d,x=local(P,t0);h=P[:,2];return (d>far)&(x>a-grow)&(x<b+grow)&(h>lo-grow)&(h<hi+grow)
def prof(z,A,t,r):
    P=np.array(OUT[z]);Q=np.roll(P,-1,0);th=(np.arange(W)+.5)/W*2*np.pi;d=np.stack([np.cos(th),np.sin(th)],1);g=np.full(W,9.)
    for a,b in zip(P,Q):
        e=b-a;den=d[:,0]*e[1]-d[:,1]*e[0]
        with np.errstate(all='ignore'): s=(a[0]*e[1]-a[1]*e[0])/den;u=(a[0]*d[:,1]-a[1]*d[:,0])/den
        ok=(s>0)&(u>=-1e-6)&(u<=1+1e-6);g[ok]=np.minimum(g[ok],s[ok])
    b0,b1=CFG[z]['band'][0];m=(A[:,2]>b0)&(A[:,2]<b1)&(r<5.4);H=np.zeros((W,540));np.add.at(H,(t[m],(r[m]*100).astype(int)),1);H=H+np.roll(H,1,0)+np.roll(H,-1,0);H=H+np.roll(H,1,1)+np.roll(H,-1,1)
    c=(np.arange(540)+.5)/100;H*=np.abs(c-g[:,None])<.16;k=H.argmax(1);off=np.where(H.max(1)>4,c[k]-g,0);off=np.array([np.median(off[np.arange(i-4,i+5)%W]) for i in range(W)]);off=cv2.bilateralFilter(np.concatenate([off[-60:],off,off[:60]]).astype('f4').reshape(1,-1),0,.02,9).reshape(-1)[60:-60];return g+off
def run(z):
    c=CFG[z];zf,zc,cx,cy=L[z];A=np.load(f'pts/{z}.near.npy');A=A[(A[:,2]>zf-.05)&(A[:,2]<zc)];d=A[:,:2]-[cx,cy];r=np.hypot(*d.T);t=((np.arctan2(d[:,1],d[:,0])/2/np.pi)%1*W).astype(int)%W;p=prof(z,A,t,r)
    Hh=int((zc-zf)/h);y=((zc-A[:,2])/h).astype(int).clip(0,Hh-1);zz=zc-(np.arange(Hh)+.5)*h
    lim=np.repeat(p[None]+.10,Hh,0);op=np.zeros((Hh,W),bool)
    for a,b,lo,hi,dep in c['open']:
        q=np.ix_((zz>lo)&(zz<hi),span(a,b));lim[q]=np.maximum(lim[q],(p[None]+dep).repeat(Hh,0)[q]);op[q]=True
    up=zz>c['top'];lim[up]=4.75 if z=='tour_n2' else np.maximum(lim[up],(p+.12)[None])
    m=(r<lim[y,t])&(A[:,2]>zf+.015);R=np.zeros(Hh*W,'f4');j=y*W+t;o=np.argsort(r[m],kind='stable');R[j[m][o]]=r[m][o]
    if z!='tour_n0':                             # hoods stand out : there, the nearest and not the farthest
        a,b,lo,hi,back=(800,995,3.42,5.02,1.1) if z=='tour_n1' else (770,968,7.42,9.6,1.)
        nr=np.full(Hh*W,99.,'f4');k=m&(t>=a)&(t<=b)&(r>p[t]-back);np.minimum.at(nr,j[k],r[k]);nr=nr.reshape(Hh,W);R=R.reshape(Hh,W);q=np.ix_((zz>lo)&(zz<hi),np.arange(a,b+1));R[q]=np.where(nr[q]<98,nr[q],R[q])
        if z=='tour_n1':
            for a,b in((834,852),(950,992)):     # the pillars go straight down
                w=nr[(zz>2.75)&(zz<3.35)][:,a:b+1];v=np.nanmedian(np.where(w<98,w,np.nan),0);v=np.where(np.isfinite(v),v,p[a:b+1]);R[np.ix_((zz<3.38),np.arange(a,b+1))]=v[None]
        R=R.ravel()
    G=np.zeros(Hh*W,'f4');G[j[m][o]]=A[m,3][o];return A,r,t,y,p,lim,op,R.reshape(Hh,W),G.reshape(Hh,W),zz
if __name__=='__main__':
    o=[]
    for z in sys.argv[1:]:
        A,r,t,y,p,lim,op,R,G,zz=run(z);rel=np.where(R>0,R-p,-9);a=cv2.applyColorMap(np.clip((rel+.6)/1.6*255,0,255).astype('u1'),cv2.COLORMAP_TURBO);a[R==0]=0;g=cv2.cvtColor(np.clip((G-90)/150*255,0,255).astype('u1'),8)
        for im in(a,g):
            for x in range(0,W,100):cv2.putText(im,str(x),(x+2,12),0,.4,(255,255,255),1);cv2.line(im,(x,0),(x,8),(255,255,255),1)
            for k in np.arange(zz.min()//.5*.5+.5,zz.max(),.5): cv2.putText(im,f'{k:.1f}',(1406,int((zz.max()-k)/h)+4),0,.4,(255,255,255),1)
        o+=[a,g]
    cv2.imwrite('b.jpg',np.vstack(o))
