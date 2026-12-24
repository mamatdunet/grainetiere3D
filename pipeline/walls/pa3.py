import numpy as np,cv2,pickle
from pan import PAN
from ouv import OUV
from scipy import ndimage as nd
S=.02
def shape(s0,s1,z0,z1,head,n=20,hh=None):
    w=(s1-s0)/2;c=(s0+s1)/2;P=[(s0,z0),(s1,z0)]
    if head=='flat':return P+[(s1,z1),(s0,z1)]
    if head=='round':h=hh or min(w,(z1-z0)*.9);t=np.linspace(0,np.pi,n);return P+[(c+w*np.cos(a),z1-h+h*np.sin(a)) for a in t]
    if head=='seg':
        h=.24*w;R=(w*w+h*h)/2/h;a=np.arcsin(w/R);t=np.linspace(a,-a,9);return P+[(c+R*np.sin(x),z1-R+R*np.cos(x)) for x in t]
    h=1.05*w;t=np.linspace(0,1,8);return P+[(s1-w*x**1.6,z1-h+h*x**.85) for x in t]+[(s0+w*x**1.6,z1-h+h*x**.85) for x in t[::-1][1:]]
if __name__=='__main__':
    out={}
    for n,L in OUV.items():
        z=np.load(f'pm-{n}.npz');D=z['D'];z1=PAN[n][3];H,W=D.shape;M=np.nan_to_num(D,nan=-1)<-.07;M=nd.binary_closing(np.pad(M,4),iterations=2)[4:-4,4:-4];M=nd.binary_opening(M,iterations=1);C=cv2.imread(f'pm-{n}.png');sc=C.shape[1]//W;C=cv2.resize(C,None,fx=2/sc,fy=2/sc,interpolation=0);o=[]
        for q in L:
            q=dict(q);h=q['z1']-q['z0'];r0,r1=[int((z1-(q['z0']+h*f))/S) for f in(.55,.15)];r0=max(r0,0);c=int((q['s0']+q['s1'])/2/S);a,b=int(q['s0']/S),int(q['s1']/S);l=[];r=[]
            for y in range(r0,min(r1,H)):
                k=M[y,max(a-8,0):a+12];e=np.flatnonzero(np.diff(k.astype(int))==1)
                if len(e):l.append((max(a-8,0)+e[np.abs(e+max(a-8,0)-a).argmin()]+1)*S)
                k=M[y,max(b-12,0):b+8];e=np.flatnonzero(np.diff(k.astype(int))==-1)
                if len(e):r.append((max(b-12,0)+e[np.abs(e+max(b-12,0)-b).argmin()]+1)*S)
            if len(l)>8 and abs(np.median(l)-q['s0'])<.13:q['s0']=float(np.median(l))
            if len(r)>8 and abs(np.median(r)-q['s1'])<.13:q['s1']=float(np.median(r))
            q['P']=shape(q['s0'],q['s1'],q['z0'],q['z1'],q['head'],hh=q.get('h'));
            if 'ring' in q:g=q['ring'];q['P2']=shape(q['s0']+g,q['s1']-g,q['z0']+(.0 if q['use']=='porch' else .03),q['z1']-g,q['head'])
            for k,co in(('P',(0,0,255)),('P2',(255,0,255))):
                if k in q:cv2.polylines(C,[np.array([[s/S*2,(z1-zz)/S*2] for s,zz in q[k]]).astype(int)],1,co,2)
            o.append(q)
        out[n]=o;cv2.imwrite(f'po-{n}.png',C)
    pickle.dump(out,open('ouv.pkl','wb'))
