# the materials of a room of the tower, tints taken from the photographs
import sys,numpy as np,cv2,time
from tmap import L
from tgeo import CFG,BEAM,W
from tbake_lib import polar,inside,PANE
z=sys.argv[1];t0=time.time();zf,zc,cx,cy=L[z];top=CFG[z]['top'];S=3072;a=np.load(f'{z}/tex.npz');idx,P,N,Lt,I,pn=(a[k] for k in('idx','P','N','L','I','pane'));t,r=polar(P,cx,cy);h=P[:,2];M=np.load(f'{z}/map.npz');p=M['p'];rel=r-p[t.astype(int)%W];n=len(P);rng=np.random.default_rng(3)
u,v=(P[:,0]-cx),(P[:,1]-cy);arc=t/W*2*np.pi*np.maximum(p[t.astype(int)%W],1.5)
def noise(q,scale,seed):                          # soft lumps, the same on both sides of a seam
    g=np.random.default_rng(seed).random((64,64,64)).astype('f4');c=q/scale;i=np.floor(c).astype('i4');f=(c-i).astype('f4');f=f*f*(3-2*f);o=np.zeros(len(q),'f4')
    for k in range(8):
        d=np.array([k&1,k>>1&1,k>>2&1]);j=(i+d)&63;o+=g[j[:,0],j[:,1],j[:,2]]*np.prod(np.where(d,f,1-f),1)
    return o-.5
big=.5*noise(P,.9,1)+.35*noise(P,.3,2);mid=noise(P,.05,4);fine=.6*noise(P,.011,5)+.4*noise(P,.006,6)
# grain of the laser, against its surroundings
im=np.zeros(S*S,'f4');wt=im.copy();ok=I>0;im[idx[ok]]=I[ok];wt[idx[ok]]=1;im=im.reshape(S,S);wt=wt.reshape(S,S);sm=lambda q:cv2.GaussianBlur(q,(0,0),28);loc=sm(im)/np.maximum(sm(wt),1e-3);g=(im/np.maximum(loc,1)-1)*wt;g=cv2.GaussianBlur(g,(0,0),.7);g=np.clip(g.reshape(-1)[idx],-.3,.3)*ok;del im,wt,loc
C=np.zeros((n,3),'f4');col=lambda *c:np.array(c,'f4')
def put(k,c): C[k]=c if np.ndim(c)==1 else c[k]
plaster=col(214,202,176)*(1+.10*big[:,None])*(1+.05*mid[:,None]+.04*fine[:,None])+np.outer(big,[4,-2,-10]);C[:]=plaster;gain=np.full(n,.55,'f4')
def granite(k):                                   # dressed stones, courses of about thirty centimetres
    cr=np.floor((h-zf)/.31);jt=np.minimum((h-zf)%.31,.31-(h-zf)%.31);q=np.random.default_rng(9).random((64,3)).astype('f4')[(cr.astype(int)*7+np.floor(arc/.6).astype(int)*3)%64]
    c=col(158,143,122)*(.9+.2*q[:,:1])*(1+.12*big[:,None]+.16*mid[:,None]+.28*fine[:,None])+(q[:,1:2]-.5)*[10,4,-6];c=np.where((jt<.007)[:,None],col(196,184,160),c);put(k,c);gain[k]=.9
def wood(k,c,along):                              # fibres run along
    c0=np.array(c);w=noise(np.stack([along*.35,(u*.8+v*.6)*6,h*6],1),.12,7)+.6*noise(np.stack([along*.2,(u*.6-v*.8)*14,h*14],1),.12,8);put(k,col(*c)*(1+.32*w[:,None]+.10*fine[:,None]));gain[k]=.8
wall=(h>zf+.02)&(h<top)
# openings and the band of stone around them
def band(a,b,lo,hi,e=.24):
    d=np.where(inside(t,h,a,b,-99,99),0,np.minimum(np.abs((t-a+W/2)%W-W/2),np.abs((t-b+W/2)%W-W/2))/W*2*np.pi*p[t.astype(int)%W]);q=e+.09*((np.floor((h-zf)/.31)%2)-.5);return wall&(d<q)&(h>lo)&(h<hi+e)
FR={'tour_n0':[(100,206,zf,-.45),(320,402,-2.1,-.7),(655,707,-2.05,-1.05),(955,992,-2.15,-.95)],'tour_n1':[(94,174,zf,3.55),(240,318,zf,3.15),(1140,1220,1.9,4.7)],'tour_n2':[(398,429,5.45,7.5),(1176,1216,6.2,7.5)]}[z]
for q in FR:granite(band(*q))
CH={'tour_n0':(800,940),'tour_n1':(805,990),'tour_n2':(780,960)}[z]
if z=='tour_n2':
    k=inside(t,h,*CH,zf,7.75)&(((t<815)|(t>925))|(h>7.45));granite(k);b=inside(t,h,806,932,zf,9.3)&((h<7.45)|(h>7.75))&(rel<.12);cr=np.floor(h/.065);ux=arc/.23+.5*(cr%2);jt=(h%.065<.011)|(ux%1<.05);q=np.random.default_rng(5).random(4096).astype('f4')[(cr.astype(int)*131+np.floor(ux).astype(int)*17)%4096]
    put(b,np.where(jt[:,None],col(186,170,146),col(150,102,80)*(.82+.36*q[:,None])*(1+.2*fine[:,None])));gain[b]=.8
else:
    granite(inside(t,h,*CH,zf,top));f=dict(tour_n0=[(840,915,zf,-.87)],tour_n1=[(858,946,zf,3.43)])[z][0];k=inside(t,h,*f)&(rel>.2);put(k,col(74,66,58)*(1+.4*big[:,None]+.2*fine[:,None]));gain[k]=.6
    k=inside(t,h,848,962,3.78,4.9)&(rel>.25) if z=='tour_n1' else inside(t,h,830,922,-.85,.5)&(rel>.25);C[k]=plaster[k]*.93;gain[k]=.0
DOOR={'tour_n0':[(101,205,zf,-.62)],'tour_n1':[(97,171,zf,3.1),(243,315,zf,3.12)],'tour_n2':[(338,374,zf,7.2)]}[z]
for q in DOOR:
    k=inside(t,h,*q)&((rel>.25) if z!='tour_n2' else (np.abs(rel)<.2));wood(k,(112,74,46),h);s=(arc%.17)<.008;C[k&s]*=.45
if z=='tour_n2':
    k=(u>1.2)&(u<1.36)&(v>-.58)&(v<.86)&(h<7.62)&(h>zf+.02);wood(k,(124,82,50),h);k=inside(t,h,455,690,zf+.03,7.4)&(rel<-.12)&(N[:,2]>.9)&(h>zf+.35);wood(k,(150,108,70),u)
# ceilings
if z=='tour_n2':
    k=(h>8.12)&~(inside(t,h,806,932,0,9.3)&(rel<.12));wood(k,(158,122,86),r)
    from scipy import ndimage;F=M['F'];zz=M['zz'];pr=ndimage.maximum_filter(F,(1,45),mode='wrap')-F;pr=ndimage.median_filter(pr,(17,3));yy=np.clip(((zz[0]-h)/(zz[0]-zz[1])+.5).astype(int),0,len(zz)-1);j=k&(pr[yy,t.astype(int)%W]>.04)&(h<9.7)&(h>8.3);C[j]*=.68
else:
    k=((h>=top)&(r<p[t.astype(int)%W]+.02))|((h>top-.36)&(r<p[t.astype(int)%W]-.12));wood(k,(136,100,66),u);hi=np.quantile(h[k],.9);j=k&(h<hi-.07)&(h>top);C[j]*=.82
    for x0,y0,x1,y1,hw,lw in BEAM[z]:
        e=np.array([x1-x0,y1-y0]);e/=np.hypot(*e);s=np.abs((u-x0)*e[1]-(v-y0)*e[0]);l=(u-x0)*e[0]+(v-y0)*e[1];wood(k&(s<hw+.02),(104,72,46),l)
# floor : square terracotta tiles
k=(h<zf+.02)&(N[:,2]>.5);d=.2;x,y=u*.94+v*.34,v*.94-u*.34;i,j=np.floor(x/d),np.floor(y/d);q=np.random.default_rng(4).random((4096,2)).astype('f4')[(i.astype(int)*61+j.astype(int)*1009)%4096];jt=np.minimum(np.minimum(x%d,d-x%d),np.minimum(y%d,d-y%d))<.0045
c=col(158,98,70)*(.86+.26*q[:,:1])*(1+.14*mid[:,None]+.10*fine[:,None]+.10*big[:,None])+(q[:,1:]-.5)*[14,12,4];put(k,np.where(jt[:,None],col(150,128,104),c));gain[k]=.35
hl=2.3 if z!='tour_n2' else 1.9
if 1:gain[(gain==np.float32(.55))]*=.25+.75*np.clip((h[gain==np.float32(.55)]-zf-hl)/.3,0,1)     # what hung or leaned there leaves no trace
C*=(1+gain*g)[:,None]
C*=np.clip(Lt,.5,1.28)[:,None]*col(1,.985,.95)
m_=C.max(1);q=np.where(m_>205,205+32*(1-np.exp(-np.clip(m_-205,0,None)/32)),m_);C*=(q/np.maximum(m_,1))[:,None]      # bright, never burnt : no colour of its own
for a_,b_,lo,hi in PANE[z]:                       # daylight, and the wood of the frames
    k=pn&inside(t,h,a_-3,b_+3,lo-.05,hi+.05);x=((t-a_)%W)/((b_-a_)%W);y=(h-lo)/(hi-lo);big_=(b_-a_)*(hi-lo)>40;fr=(x<.06)|(x>.94)|(y<.03)|(y>.97)|(big_&((np.abs(x-.5)<.035)|(np.abs((y*3)%1-.5)>.485)));C[k]=np.where(fr[k,None],col(96,68,46),col(246,249,250))
k=C.max(1)>235;out=np.zeros((S*S,3),'f4');m=np.zeros(S*S,'u1');out[idx]=np.clip(C,0,255);m[idx]=1;out=out.reshape(S,S,3).astype('u1');m=m.reshape(S,S)
for _ in range(6):                                # colours run over the edges of the pieces
    d=cv2.dilate(m,np.ones((3,3),'u1'));w=cv2.blur(m.astype('f4'),(3,3));b=cv2.blur(out.astype('f4')*m[...,None],(3,3))/np.maximum(w,1e-6)[...,None];e=(d>0)&(m==0);out[e]=b[e];m=d
out[m==0]=(150,130,105);cv2.imwrite(f'{z}/atlas.png',out[...,::-1]);print('coloured',round(time.time()-t0))
