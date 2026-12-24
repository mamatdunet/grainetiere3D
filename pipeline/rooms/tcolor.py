# the materials of a room of the tower, tints taken from the photographs
import sys,numpy as np,cv2,time
from tmap import L
from tgeo import CFG,BEAM,W,SLIT,DAY,local,slits,day
from tbake_lib import polar,inside,PANE
z=sys.argv[1];t0=time.time();zf,zc,cx,cy=L[z];top=CFG[z]['top'];S=4096;a=np.load(f'{z}/tex.npz');idx,P,N,Lt,I,pn=(a[k] for k in('idx','P','N','L','I','pane'));t,r=polar(P,cx,cy);h=P[:,2];M=np.load(f'{z}/map.npz');p=M['p'];rel=r-p[t.astype(int)%W];n=len(P);rng=np.random.default_rng(3)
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
plaster=col(214,202,176)*(1+.10*big[:,None])*(1+.05*mid[:,None]+.04*fine[:,None])+np.outer(big,[4,-2,-10]);C[:]=plaster;kind=np.zeros(n,'u1');gain=np.full(n,.55,'f4')
def granite(k):                                   # dressed stones, courses of about thirty centimetres
    cr=np.floor((h-zf)/.31);jt=np.minimum((h-zf)%.31,.31-(h-zf)%.31);q=np.random.default_rng(9).random((64,3)).astype('f4')[(cr.astype(int)*7+np.floor(arc/.6).astype(int)*3)%64]
    c=col(158,143,122)*(.9+.2*q[:,:1])*(1+.12*big[:,None]+.16*mid[:,None]+.28*fine[:,None])+(q[:,1:2]-.5)*[10,4,-6];c=np.where((jt<.007)[:,None],col(176,162,140),c);put(k,c);gain[k]=.9;kind[k]=1
def wood(k,c,along):                              # fibres run along
    c0=np.array(c);w=noise(np.stack([along*.35,(u*.8+v*.6)*6,h*6],1),.12,7)+.6*noise(np.stack([along*.2,(u*.6-v*.8)*14,h*14],1),.12,8);put(k,col(*c)*(1+.32*w[:,None]+.10*fine[:,None]));gain[k]=.8;kind[k]=2
wall=(h>zf+.02)&(h<top)
# openings and the band of stone around them
def band(a,b,lo,hi,e=.24):
    if z!='tour_n0':return wall&inside(t,h,a,b,lo,hi)&((rel>.1)|(z=='tour_n2'))
    d=np.where(inside(t,h,a,b,-99,99),0,np.minimum(np.abs((t-a+W/2)%W-W/2),np.abs((t-b+W/2)%W-W/2))/W*2*np.pi*p[t.astype(int)%W]);q=e+.09*((np.floor((h-zf)/.31)%2)-.5);return wall&(d<q)&(h>lo)&(h<hi+e)
FR={'tour_n0':[(100,206,zf,-.45)],'tour_n1':[(94,174,zf,3.55),(240,318,zf,3.15),(1140,1220,1.9,4.7)],'tour_n2':[(398,429,5.45,7.5),(1176,1216,6.2,7.5)]}[z]
for q in FR:granite(band(*q))
if z=='tour_n0':                                  # the slits are cut in a few big stones ; the niches around them are plastered
    for t0,xs,zh,rh,zx,zt,zb,far in SLIT:
        d_,x_=local(P,t0);granite(wall&(d_>far-.22)&(np.abs(x_-xs)<.17+.05*(np.floor((h-zf)/.31)%2))&(h>zb-.02)&(h<zt+.10))
CH={'tour_n0':(800,940),'tour_n1':(805,990),'tour_n2':(780,960)}[z]
if z=='tour_n2':
    k=inside(t,h,*CH,zf,7.75)&(((t<815)|(t>925))|(h>7.45));granite(k);b=inside(t,h,806,932,zf,9.3)&((h<7.45)|(h>7.75))&(rel<.12);cr=np.floor(h/.065);ux=arc/.23+.5*(cr%2);jt=(h%.065<.011)|(ux%1<.05);q=np.random.default_rng(5).random(4096).astype('f4')[(cr.astype(int)*131+np.floor(ux).astype(int)*17)%4096]
    put(b,np.where(jt[:,None],col(186,170,146),col(150,102,80)*(.82+.36*q[:,None])*(1+.2*fine[:,None])));gain[b]=.8;kind[b]=3
else:
    granite(inside(t,h,*CH,zf,top));f=(858,946,zf,3.43);k=(inside(t,h,*f)&(rel>.2)) if z=='tour_n1' else np.zeros(n,bool);cr=np.floor(h/.055);ux=arc/.24+.5*(cr%2);jt=(h%.055<.012)|(ux%1<.05);put(k,np.where(jt[:,None],col(116,104,92),col(98,72,60)*(1+.4*big[:,None]+.3*mid[:,None]))*(.55+.45*np.clip((h-zf)/1.6,0,1))[:,None]);gain[k]=.6;kind[k]=5
    k=inside(t,h,848,962,3.78,4.9)&(rel>.25) if z=='tour_n1' else (inside(t,h,828,924,-.30,.66)|inside(t,h,826,920,zf,-.46))&(rel>.12);C[k]=plaster[k]*.93;gain[k]=.0
    if z=='tour_n0':kind[k]=0
DOOR={'tour_n0':[(101,205,zf,-.62)],'tour_n1':[(97,171,zf,3.1),(243,315,zf,3.12)],'tour_n2':[(338,374,zf,7.2),(150,206,zf,7.25)]}[z]
for q in DOOR:
    k=inside(t,h,*q)&((rel>.25) if z!='tour_n2' else (np.abs(rel)<.3));g_=noise(np.stack([h*.35,arc*7,arc*0],1),.12,7)+.6*noise(np.stack([h*.2,arc*16,arc*0],1),.12,8);put(k,col(112,74,46)*(1+.32*g_[:,None]+.08*fine[:,None]));gain[k]=.5;kind[k]=6;s=(arc%.17)<.008;C[k&s]*=.45
    if q[0]==338:C[k]=C[k].mean(1,keepdims=True)*np.array([.62,.74,.70],'f4');kind[k]=5+2*(h[k]<6.2)-3*(h[k]>=6.2)
if z=='tour_n2':
    k=inside(t,h,455,690,zf+.03,7.4)&(rel<-.12)&(N[:,2]>.9)&(h>zf+.35);put(k,col(150,140,124)*(1+.3*mid[:,None]+.3*fine[:,None]));kind[k]=1
# ceilings
if z=='tour_n2':
    k=(h>8.12)&~(inside(t,h,806,932,0,9.3)&(rel<.12));wood(k,(158,122,86),r)
    from scipy import ndimage;F=M['F'];zz=M['zz'];pr=ndimage.maximum_filter(F,(1,45),mode='wrap')-F;pr=ndimage.median_filter(pr,(17,3));yy=np.clip(((zz[0]-h)/(zz[0]-zz[1])+.5).astype(int),0,len(zz)-1);j=k&(pr[yy,t.astype(int)%W]>.04)&(h<9.7)&(h>8.3);C[j]*=.85
else:
    k=((h>=top)&(r<p[t.astype(int)%W]+.02))|((h>top-.36)&(r<p[t.astype(int)%W]-.12));
    if z=='tour_n0':d_,x_=local(P,973);sh=(d_>3.12)&(np.abs(x_)<.95)&(h>top-.36);k&=~sh;C[sh]=plaster[sh];kind[sh]=0;gain[sh]=.55
    wood(k,(136,100,66),u);hi=np.quantile(h[k],.9);j=k&(h<hi-.07)&(h>top);C[j]*=.82
    for x0,y0,x1,y1,hw,lw in BEAM[z]:
        e=np.array([x1-x0,y1-y0]);e/=np.hypot(*e);s=np.abs((u-x0)*e[1]-(v-y0)*e[0]);l=(u-x0)*e[0]+(v-y0)*e[1];wood(k&(s<hw+.02),(104,72,46),l)
# floor : square terracotta tiles
k=(h<zf+.02)&(N[:,2]>.5);d=.112;ca,sa=np.cos(np.radians(32)),np.sin(np.radians(32));x,y=u*ca+v*sa,v*ca-u*sa;i=np.floor(x/d);y=y+.5*d*(i%2);j=np.floor(y/d);q=np.random.default_rng(4).random((4096,2)).astype('f4')[(i.astype(int)*61+j.astype(int)*1009)%4096];jt=np.minimum(np.minimum(x%d,d-x%d),np.minimum(y%d,d-y%d))<.0028
c=col(158,98,70)*(.90+.17*q[:,:1]-.16*(q[:,1:]>.97))*(1+.14*mid[:,None]+.10*fine[:,None]+.10*big[:,None])+(q[:,1:]-.5)*[10,8,3];put(k,np.where(jt[:,None],col(166,122,92),c));gain[k]=.35;kind[k]=4
hl=2.3 if z!='tour_n2' else 1.9
if 1:gain[(gain==np.float32(.55))]*=.25+.75*np.clip((h[gain==np.float32(.55)]-zf-hl)/.3,0,1)     # what hung or leaned there leaves no trace
C*=(1+gain*g)[:,None]
C*=np.clip(Lt,.5,1.28)[:,None]*col(1,.985,.95)
m_=C.max(1);q=np.where(m_>205,205+32*(1-np.exp(-np.clip(m_-205,0,None)/32)),m_);C*=(q/np.maximum(m_,1))[:,None]      # bright, never burnt : no colour of its own
# the 360° pictures : what they show is taken as it is ; the rest takes their tints from the nearest places of the same kind
PH={'tour_n1':'tour1','tour_n2':'tour2'}.get(z);import json,os
from scipy import ndimage
lin=lambda c:(np.clip(c,0,255)/255)**2.2+.002
if PH:
    from psee import see
    j,c,w=see(PH,P,N,edge=8.,shape=f'meu{z[-1]}/shape.npz');k=pn[j]|(kind[j]!=9);j,c,w=j[k],c[k],w[k];w=w*w*(3-2*w);w=w*np.where(kind[j]==4,np.clip((252-c.max(1).astype('f4'))/40,0,1),1);f=np.log(lin(C));d=np.log(lin(c.astype('f4')))-f[j];lo_=P.min(0)-.1;G=.12;sh=tuple(((P.max(0)-lo_)/G).astype(int)+2);tint={}
    for q in range(5):
        a=kind==q;b=kind[j]==q
        if not a.any():continue
        if b.sum()<3000:continue
        cj=((P[j[b]]-lo_)/G).astype(int);fl=np.ravel_multi_index(cj.T,sh);wt=np.clip(w[b]*2-1,0,1)*(c[b].max(1)<246)*~pn[j[b]];m0=(d[b]*wt[:,None]).sum(0)/wt.sum();tint[q]=m0.tolist();den=ndimage.gaussian_filter(np.bincount(fl,wt,minlength=np.prod(sh)).reshape(sh).astype('f4'),4.5);x=((P[a]-lo_)/G-.5).T
        for e in range(3):
            num=ndimage.gaussian_filter(np.bincount(fl,wt*(d[b,e]-m0[e]),minlength=np.prod(sh)).reshape(sh).astype('f4'),4.5);f[a,e]+=m0[e]+ndimage.map_coordinates(num/(den+.05*den.max()/3),x,order=1,mode='nearest')
    json.dump(tint,open(f'{z}/tint.json','w'));print('seen',(w>.5).sum()/n,{k:np.exp(v).round(2).tolist() for k,v in tint.items()})
    C=(np.clip(np.exp(f)-.002,0,1)**(1/2.2)*255).astype('f4');C[j]=C[j]*(1-w[:,None])+c*w[:,None];ww=np.zeros(n,'f4');ww[j]=w
    from kit import shade
    C*=(1-(1-shade(P,N,f'meu{z[-1]}/shape.npz'))*(1-ww))[:,None]
elif os.path.exists('tour_n1/tint.json'):         # no picture of this room : the tints of the one above
    tint=json.load(open('tour_n1/tint.json'));f=np.log(lin(C))
    for q,v in tint.items():f[kind==int(q)]+=np.array(v)*(.8)
    C=(np.clip(np.exp(f)-.002,0,1)**(1/2.2)*255).astype('f4')
if z=='tour_n0':                                  # daylight ; around the small opening, its wooden frame
    k=slits(P);C[k]=col(232,239,241);C[slits(P,.012)&~k]*=.6;C[day(P,.055)&(h<top+.8)]=col(112,82,58);C[day(P)]=col(226,234,238)
for a_,b_,lo,hi in PANE[z]:                       # daylight, and the wood of the frames
    k=pn&inside(t,h,a_-3,b_+3,lo-.05,hi+.05)&((ww<.5) if PH else True);x=((t-a_)%W)/((b_-a_)%W);y=(h-lo)/(hi-lo);big_=(b_-a_)*(hi-lo)>40;fr=(x<.06)|(x>.94)|(y<.03)|(y>.97)|(big_&((np.abs(x-.5)<.035)|(np.abs((y*3)%1-.5)>.485)));C[k]=np.where(fr[k,None],col(96,68,46),col(246,249,250))
k=C.max(1)>235;out=np.zeros((S*S,3),'f4');m=np.zeros(S*S,'u1');out[idx]=np.clip(C,0,255);m[idx]=1;out=out.reshape(S,S,3).astype('u1');m=m.reshape(S,S)
for _ in range(6):                                # colours run over the edges of the pieces
    d=cv2.dilate(m,np.ones((3,3),'u1'));w=cv2.blur(m.astype('f4'),(3,3));b=cv2.blur(out.astype('f4')*m[...,None],(3,3))/np.maximum(w,1e-6)[...,None];e=(d>0)&(m==0);out[e]=b[e];m=d
out[m==0]=(150,130,105);cv2.imwrite(f'{z}/atlas.png',out[...,::-1]);print('coloured',round(time.time()-t0))
