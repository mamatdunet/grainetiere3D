# where a point of the photograph (on the 1800-wide picture) falls on a level z
import numpy as np,cv2
from pano import *
from pbend import load
class G:
    def __init__(s,n): s.q,s.B=load(n);s.R=cv2.Rodrigues(s.q[:3])[0]
    def ray(s,x,y):
        t=np.array([[x*1.,y*1.]]);p=t.copy()
        for _ in range(12):
            a=p[:,0]/1800*2*np.pi-np.pi;b=np.pi/2-p[:,1]/900*np.pi;d=np.stack([np.cos(b)*np.cos(a),-np.cos(b)*np.sin(a),np.sin(b)],-1);p=t-sum(f(d) for f in s.B)*1800
        return (d@s.R)[0]
    def at(s,x,y,z): d=s.ray(x,y);return s.q[3:5]+d[:2]*(z-s.q[5])/d[2]
    def px(s,P): d=(np.asarray(P,'f8')-s.q[3:])@s.R.T;return pix(d,1800,900)+sum(b(d) for b in s.B)*1800
if __name__=='__main__':
    T={'tour1':(1.27,dict(miroir=[(48,632),(205,650),(30,612),(235,632)],prie=[(251,635),(303,630)],pied=[(460,760),(880,757),(445,742),(885,740)],chevN=[(530,616),(575,622)],divan=[(905,612),(950,660),(1000,685),(1095,697)],cube=[(1090,766),(1232,772)],armoire=[(1580,655),(1590,668),(1725,652)],chaise=[(1738,648),(1793,630)],chevS=[(797,612)])),
    'tour2':(5.42,dict(armoire=[(113,661),(305,667)],bahut=[(318,640),(424,628)],lit1=[(437,680),(470,708),(655,782),(690,757),(715,700)],chev=[(732,642),(778,646)],lit2=[(1285,672),(1345,705),(1500,748),(1640,748),(1670,688)],chev2=[(1171,658),(1214,658)],chaise=[(1645,655),(1692,663)])),
    'capitulaire':(-1.975,dict(pupitre=[(1297,606)],cierge=[(1478,632)],estrade=[(1318,612),(1334,621),(1452,620)],pied=[(1345,590),(1361,590)],autel=[(1440,586)],bancS1=[(1650,765),(1610,740)],bancN1=[(1140,785),(1210,738)],bancN2=[(810,790)],bancW=[(265,745),(330,710)],bancS2=[(40,785),(200,770)],fauteuil=[(1200,690),(1235,665)],ch1=[(623,690),(668,725),(712,688)],ch2=[(712,660),(757,695),(788,658)],b3=[(367,640),(400,575)],b4=[(572,645),(538,585)]))}
    for n,(z,D) in T.items():
        g=G(n);print(n)
        for k,l in D.items():print(' ',k,[tuple(g.at(*p,z).round(2).tolist()) for p in l])
        g1=g
        if n=='tour1':
            for z in(1.35,1.40):print('  atre',z,[tuple(g.at(*p,z).round(2).tolist()) for p in((1301,658),(1354,658),(1416,660),(1482,656))])
