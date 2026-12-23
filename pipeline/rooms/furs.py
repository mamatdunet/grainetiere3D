# the shop's furniture by its door : stairs, cabinet, counter, showcase, shelves
from kit import *
k=Kit('boutique','shopa',-1.97);t=k.tint;zf=-1.97;k.Z=cv2.erode(np.load('shop/Z.npy'),np.ones((3,3)))
def bx(u0,u1,v0,v1,z0,z1,mat,tint,photo=0,skip=''):k.box((0,0),(0,1),-u1,-u0,v0,v1,z0-zf,z1-zf,mat,tint,photo,skip)
def beam(u0,z0,u1,z1,h,v0,v1,mat,tint):          # leaning, h high
    B=[(u0,v0,z0),(u1,v0,z1),(u1,v1,z1),(u0,v1,z0)];k.hexa([np.array(p,'f8') for p in B],[np.array(p,'f8')+[0,0,h] for p in B],mat,tint)
ST=(66,48,44)
k.new('escalier')
for i in range(13):z=.80-.22*i;u=-17.35-.172*i;bx(u-.10,u+.12,-6.37,-5.72,z-.035,z,'wood',ST)
for v in(-6.42,-5.74):beam(-19.52,-1.97,-17.30,.86,.27,v,v+.045,'wood',ST)
for a,b in((-.76,1.74),(-1.13,1.24)):beam(-19.45,a,-17.32,b+.06,.10,-6.47,-6.43,'wood',ST)
bx(-19.49,-19.41,-6.47,-6.42,-1.97,-.62,'wood',ST);bx(-18.40,-18.32,-6.47,-6.42,-.75,.62,'wood',ST)
bx(-17.36,-16.42,-6.40,-5.56,1.0,1.045,'wood',ST);[bx(u,u+.07,-6.40,-5.56,.80,1.0,'wood',ST) for u in(-17.30,-16.92,-16.50)]
bx(-17.32,-17.23,-6.47,-6.38,.48,2.16,'wood',ST);bx(-16.49,-16.40,-6.47,-6.38,.74,2.16,'wood',ST)
for z in(1.07,1.38,1.69,2.0):bx(-17.24,-16.48,-6.45,-6.41,z,z+.085,'wood',ST);bx(-16.46,-16.42,-6.40,-5.58,z,z+.085,'wood',ST)
CB=(74,44,38)
k.new('armoire');bx(-17.86,-16.60,-6.16,-5.60,-1.93,.02,'wood',CB,1);bx(-17.90,-16.56,-6.19,-5.60,.02,.05,'wood',CB);k.new('icones')
for x0,x1 in((1464.5,1476),(1481,1492)):
    d=[(lambda e:k.g.q[3:]+e*((-6.0-k.g.q[4])/e[1]))(k.g.ray(x,410)) for x in(x0,x1)];bx(min(d[0][0],d[1][0]),max(d[0][0],d[1][0]),-6.0,-5.97,.05,d[0][2]+.05,'plain',(120,100,80),1)
k.new('comptoir');bx(-14.97,-13.14,-6.16,-5.58,-1.97,-.95,'wood',t(1650,505),1);bx(-15.0,-13.12,-6.19,-5.58,-.95,-.92,'wood',(118,70,46));k.new('vitrine');bx(-14.70,-13.62,-5.86,-5.58,-.92,-.24,'plain',(120,120,110),1)
k.new('etagere');G_=(120,116,112);bx(-18.95,-17.70,-6.98,-6.54,-1.97,.03,'plain',G_,1)
# the door leaf, folded a little further back than it was that day : the way must stay free
k.new('porte');a,b=(-16.545,-5.98),(-16.475,-4.80);bx_=(170,166,146);k.box(((a[0]+b[0])/2,(a[1]+b[1])/2),(b[1]-a[1],a[0]-b[0]),-.59,.59,-.045,0,.02,2.02,'plain',bx_)
k.new('porte haute');bx(-17.56,-16.50,-4.98,-4.93,1.05,3.05,'wood',(104,62,40));k.new('passage');k.quad((-20.5,-8.0,.6),(-20.5,-6.1,.6),(-20.5,-6.1,3.3),(-20.5,-8.0,3.3),'wood',(56,42,34),1)
k.new('seuil');k.quad((-16.56,-7.0,-1.94),(-15.02,-7.0,-1.94),(-15.02,-4.62,-1.94),(-16.56,-4.62,-1.94),'plain',(170,158,140),1)
if __name__=='__main__':
    k.bake('meus',2048,1.);im=seen(k,'meus','shopa',3600);cv2.imwrite('b.jpg',im[400:1240,2580:3440])
