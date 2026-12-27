# The paving of the shop seen from above, for porche.py. Run in a folder with sc/ and the open rooms; writes top.npz.
from sec import *
import open3d as o3d
from PIL import Image
A=sys.argv[1]+'/app/src/color/'  # top.py <repository>
r=[s for s in json.load(open('salles.json')) if s['f'] in('boutique','entree-boutique')];out=[]
ims=[];s=o3d.t.geometry.RaycastingScene();T=[]
for k in r:
    v=np.fromfile(k['f']+'.v','u1').reshape(-1,12);q=(v[:,:6].copy().view('<u2')/65535*np.array(k['sp'])+k['lo']).astype('f4');t=v[:,8:].copy().view('<u2')/65535;i=np.fromfile(k['f']+'.i','<u4').reshape(-1,3);s.add_triangles(q,i);T.append((t,i,np.asarray(Image.open(A+k['f']+'.jpg').convert('RGB'))))
x0,x1,y0,y1=-18,-13.5,-11.5,-4.5;g=150;W,H=int((x1-x0)*g),int((y1-y0)*g);X,Y=np.meshgrid(x0+(np.arange(W)+.5)/g,y1-(np.arange(H)+.5)/g)
h=s.cast_rays(np.stack([X,Y,X*0-1.78,X*0,X*0,X*0-1],-1).astype('f4'));t=h['t_hit'].numpy();G=h['geometry_ids'].numpy();P=h['primitive_ids'].numpy();B=h['primitive_uvs'].numpy();im=np.zeros((H,W,3),'u1')+255
for n,(uv,i,a) in enumerate(T):
    k=(G==n)&(t<.3);f=uv[i[P[k]]];b=B[k];w=f[:,0]*(1-b.sum(1))[:,None]+f[:,1]*b[:,:1]+f[:,2]*b[:,1:]
    im[k]=a[np.clip((w[:,1]*a.shape[0]).astype(int),0,a.shape[0]-1),np.clip((w[:,0]*a.shape[1]).astype(int),0,a.shape[1]-1)]
Image.fromarray(im).save('top.png');np.savez('top.npz',im=im,t=t,G=G)
