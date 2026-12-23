import numpy as np,cv2,sys,json
from pview import shot
L=dict(C1=(16.42,10.80,.03),C2=(19.69,10.96,.03),C3=(16.57,7.54,.03),C4=(19.82,7.68,.03),S1=(16.70,4.38,-.24),S2=(19.98,4.52,-.26),E1=(23.0,7.86,-.2),E2=(22.75,11.1,-.26),X=(23.07,8.41,.30),NW=(24.0,12.8,1.52),SW=(24.35,6.65,1.43),B3=(16.57,7.54,-1.9),B4=(19.82,7.68,-1.9),K1=(15.0,5.88,2.1),SE=(23.05,4.62,-.2))
A={'6672':(1.2755,dict(C2=(928,1048),E2=(547,1172),E1=(1378,1162),X=(1243,1022),NW=(35,690),SW=(1507,828))),
'6670':(2.5,dict(C3=(272,517),S2=(95,592),S1=(516,583),B3=(275,965),K1=(705,85))),
'6669':(2.5,dict(C4=(102,537),C3=(673,568),S1=(300,622),B4=(105,1075))),
'6671':(2.5,dict(C1=(212,472),C4=(302,552),S2=(617,606),C3=(790,535),SW=(60,425))),
'6667':(3.5724,dict(C4=(337,228),S2=(500,277),C3=(830,130),SE=(212,273))),
'6668':(3.5724,dict(C4=(338,152),S2=(505,198),C3=(822,18),SE=(218,197)))}
F=28/23.7*3008
from scipy.optimize import least_squares
def proj(q,X,w,h):
    R,_=cv2.Rodrigues(q[:3]);c=(X-q[3:6])@R.T;x,y=c[:,0]/c[:,2],c[:,1]/c[:,2];r=x*x+y*y;d=1+q[7]*r+q[8]*r*r
    return np.c_[x*d*q[6]+w/2,y*d*q[6]+h/2],c[:,2]
if __name__=='__main__':
    from pview import look
    out={}
    for k,(s,pts) in A.items():
        im=cv2.imread(f'cap/{k}.jpg');h,w=im.shape[:2];X=np.array([L[n] for n in pts],float);x=np.array(list(pts.values()),float)*s
        best=None
        for u in (13.6,15,17,19,21.5):
            for v in (6,8.8,10,12,13.3):
                for yaw in range(0,360,45):
                    q0=np.r_[cv2.Rodrigues(look(yaw,8))[0][:,0],u,v,-.4]
                    def e(q):
                        p,z=proj(np.r_[q,F,-.08,0],X,w,h);return np.r_[np.where(z>.3,1,1)[:,None]*(p-x)/10+np.where(z<.3,50-10*z,0)[:,None]*np.ones((1,2)),[[ (q[5]+.35)*6,0]]].ravel()
                    r=least_squares(e,q0,max_nfev=40,loss='soft_l1')
                    if best is None or r.cost<best.cost:best=r
        q=best.x;p,z=proj(np.r_[q,F,-.08,0],X,w,h);print(k,q[3:].round(2),round(best.cost,2),dict(zip(pts,(p-x).round().tolist())),z.round(1),flush=True);out[k]=q.tolist()
    json.dump(out,open('cap/pose0.json','w'))
