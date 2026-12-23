import sys
from back import *
class M2:
    def __init__(s,V,T,uv,im):s.V,s.T,s.uv,s.im=V,T,uv,im;s.sc=o3d.t.geometry.RaycastingScene(nthreads=3);s.sc.add_triangles(TC(V.astype('f4')),TC(T.astype('u4')))
b=np.load('shop/atlas.npz');w=np.load('shop/wallt.npz');ms=[M2(b['V'],np.load('shop/kept.npz')['T'],b['uv'],cv2.imread('shop/new.png')),M2(w['V'],w['T'],w['uv'],cv2.imread('shop/wall.png')),Model('meus')]
VW=[((-15.44,-10.3,-.45),98,2),((-18.4,-10.6,-.3),62,2),((-14.0,-8.0,-.3),140,5),((-17.4,-6.9,-.3),-80,0),((-16.2,-6.2,-.4),-100,0),((-17.8,-9.9,1.3),70,-8)]
cv2.imwrite('g-shop.jpg',np.vstack([np.hstack([view(ms,*v) for v in VW[i:i+2]]) for i in(0,2,4)]))
