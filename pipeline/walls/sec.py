# Sections through the big model and the open rooms: used by top.py and to check the doors.
import numpy as np,json,sys,glob
from PIL import Image,ImageDraw
sc=json.load(open('sc/scene.json'));LO,SP=np.array(sc['LO']),np.array(sc['SP'])
def scene():
    o=[]
    for p in sc['parts']:
        n=p['n'];v=np.fromfile(f'sc/{n}.v','u1').reshape(-1,16);q=v[:,:6].copy().view('<u2')/65535*SP+LO;i=np.fromfile(f'sc/{n}.i','<u4').reshape(-1,3);o.append(q[i])
    o=np.concatenate(o);C,D=.94552,.32556;return np.stack([o[...,0]*C-o[...,1]*D,o[...,0]*D+o[...,1]*C,o[...,2]],-1)
def rooms():
    r={}
    for s in json.load(open('salles.json')):
        v=np.fromfile(s['f']+'.v','u1').reshape(-1,12);q=v[:,:6].copy().view('<u2')/65535*np.array(s['sp'])+s['lo'];r[s['f']]=q[np.fromfile(s['f']+'.i','<u4').reshape(-1,3)]
    return r
def cut(T,ax,c):
    d=T[:,:,ax]-c;k=(d.min(1)<0)&(d.max(1)>=0);T,d=T[k],d[k];o=[]
    for a,b in((0,1),(1,2),(2,0)):
        m=(d[:,a]<0)!=(d[:,b]<0);t=np.where(m,d[:,a]/np.where(m,d[:,a]-d[:,b],1),0)[:,None];o.append((m,T[:,a]+t*(T[:,b]-T[:,a])))
    S=np.zeros((len(T),2,3));n=np.zeros(len(T),int)
    for m,p in o:
        j=np.where(m)[0];S[j,np.minimum(n[j],1)]=p[j];n[j]+=1
    return S
def plot(f,sets,ax,c,box,scale=110,pts=None):
    a,b=[i for i in(0,1,2) if i!=ax];x0,x1,y0,y1=box;W,H=int((x1-x0)*scale),int((y1-y0)*scale);im=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(im);X=lambda p:((p[0]-x0)*scale,H-(p[1]-y0)*scale)
    for g in range(int(np.ceil(x0*2)),int(x1*2)+1):d.line([X((g/2,y0)),X((g/2,y1))],fill=(225,225,225) if g%2 else (185,185,185));g%2 or d.text(X((g/2,y1)),str(g//2),fill='black')
    for g in range(int(np.ceil(y0*2)),int(y1*2)+1):d.line([X((x0,g/2)),X((x1,g/2))],fill=(225,225,225) if g%2 else (185,185,185));g%2 or d.text(X((x0,g/2)),str(g//2),fill='black')
    if pts is not None:
        for p in pts[np.abs(pts[:,ax]-c)<.03][:,[a,b]]:
            q=X(p)
            if 0<q[0]<W and 0<q[1]<H:im.putpixel((int(q[0]),int(q[1])),(0,150,0))
    for T,col in sets:
        for s in cut(T,ax,c)[:,:,[a,b]]:
            if max(s[:,0])>x0 and min(s[:,0])<x1 and max(s[:,1])>y0 and min(s[:,1])<y1:d.line([X(s[0]),X(s[1])],fill=col,width=2)
    im.save(f)
