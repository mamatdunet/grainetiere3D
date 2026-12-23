import numpy as np
from tgeo import W
def polar(P,cx,cy): d=P[:,:2]-np.array([cx,cy]);return (np.arctan2(d[:,1],d[:,0])/2/np.pi%1*W),np.hypot(*d.T)
def inside(t,h,a,b,lo,hi): return ((t>=a)&(t<=b) if b>a else (t>=a)|(t<=b))&(h>lo)&(h<hi)
PANE={'tour_n0':[(332,390,-2.0,-.8),(664,698,-1.92,-1.15),(966,982,-2.0,-1.1)],'tour_n1':[(1150,1212,2.0,4.6)],'tour_n2':[(402,424,5.55,7.42),(1180,1212,6.28,7.42)]}
