import numpy as np,cv2,sys
from scipy.optimize import least_squares
from pano import *
G={'tour1':(-31.2,-16,2.8),'tour2':(-31.2,-16.3,6.9),'capitulaire':(17.7,9.2,-.4),'boutique':(-16.6,-8.6,-.4)}
X={'boutique':[(1007,382,200,350),(1067,392,319,352),(1064,430,319,418),(1007,425,203,416),(1208,305,553,250),(1207,425,553,415),(1312,290,717,238),(1312,418,717,412),(1430,293,865,262),(1430,420,865,415),(1240,410,614,390),(985,290,165,228),(1088,300,352,238),(520,412,1568,418),(549,470,1601,470),(145,300,1335,330)],
 # on the model's picture -> on the photograph, both 1800 x 900
'tour1':[(487,408,305,438),(561,408,366,436),(755,440,498,440),(1182,343,875,372),(1260,346,945,372),(1260,498,945,478),(1183,497,875,480),(1425,411,1128,423),(1464,412,1185,425),(1464,490,1185,538),(1425,489,1128,535),(1488,262,1201,188),(1705,250,1565,182),(1100,255,738,278),(1132,262,768,284),(1541,398,1305,460),(1650,398,1455,460)],
'tour2':[(371,417,1519,427),(396,417,1551,427),(396,535,1551,508),(371,535,1519,508),(434,433,1586,450),(476,433,1635,452),(1180,413,447,433),(1228,413,512,433),(1228,492,512,502),(1180,492,447,502),(1537,400,817,432),(1690,400,983,432),(1537,577,826,622),(1690,577,988,622)],
'capitulaire':[(257,392,683,406),(690,407,1172,409),(1077,404,1617,413),(1522,389,225,406),(690,600,1172,628),(1077,605,1617,622),(868,366,1368,364),(901,366,1404,364),(901,450,1404,460),(742,378,1233,375),(761,378,1256,375),(761,472,1256,477),(996,380,1503,378),(1015,380,1521,378),(1015,473,1521,478),(367,440,828,440),(551,440,1020,440),(1222,438,1738,440),(1408,438,110,438),(473,258,925,262),(887,268,1394,268)]}
def solve(n,extra=()):
    P=np.load(f'pn-{n}.npy');a=np.array(X[n],float);p=P[a[:,1].astype(int),a[:,0].astype(int)].astype('f8');k=np.linalg.norm(p-np.array(G[n]),axis=1)>.3;a,p=a[k],p[k]
    x=(a[:,2]+.5)/1800*2*np.pi-np.pi;y=np.pi/2-(a[:,3]+.5)/900*np.pi;d=np.stack([np.cos(y)*np.cos(x),-np.cos(y)*np.sin(x),np.sin(y)],-1);best=None
    f=lambda q:(((lambda e:e/np.linalg.norm(e,axis=1,keepdims=True))((p-q[3:])@cv2.Rodrigues(q[:3])[0].T)-d)*900/np.pi).ravel()
    for yaw in np.arange(-3,3.2,.5):
        r=least_squares(f,np.r_[0,0,yaw,G[n]],loss='soft_l1',f_scale=3)
        if best is None or r.cost<best.cost:best=r
    e=np.hypot(*f(best.x).reshape(-1,3).T[:2]) if 0 else np.linalg.norm(f(best.x).reshape(-1,3),axis=1)
    print(n,'place',best.x[3:].round(3),'turn',np.degrees(best.x[:3]).round(2),'errors px',e.round(1));return best.x
if __name__=='__main__':
    n=sys.argv[1];q=solve(n);np.save(f'gm/{n}.pose.npy',q);M=Model(DIR[n]);R=cv2.Rodrigues(q[:3])[0];im,P,t,nn=M.look(q[3:],1800,R)
    g=np.where(np.isfinite(t),t,30).astype('f4');e=((cv2.dilate(g,np.ones((3,3)))-cv2.erode(g,np.ones((3,3))))>.12)
    c=cv2.Canny(cv2.cvtColor(im,6),60,140)>0;ph=cv2.resize(cv2.imread(f'gm/{n}.jpg'),(1800,900),interpolation=3);ph[c]=(0,220,255);ph[e]=(0,0,255);cv2.imwrite(f'po-{n}.jpg',ph);cv2.imwrite(f'pm-{n}.jpg',im)
