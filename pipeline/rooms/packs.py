# the shop's files : the first model recoloured, then the entrance wall and its furniture as one more model
import numpy as np,cv2,os,json
R='/home/user/grainetiere3D/';C=R+'app/src/color/'
def out(d,f,V,T,uv,im,plan,q):
    os.makedirs(d,exist_ok=True);V=V.astype('f8');lo=V.min(0);sp=V.max(0)-lo;o=np.zeros(len(V),np.dtype([('p','<u2',3),('x','<u2'),('uv','<u2',2)]));o['p']=np.round((V-lo)/sp*65535);o['uv']=np.round(np.clip(uv,0,1)*65535);o.tofile(d+'/v.bin');T.astype('<u4').tofile(d+'/i.bin');json.dump({**plan,'lo':lo.tolist(),'sp':sp.tolist()},open(d+'/plan.json','w'),ensure_ascii=False)
    cv2.imwrite(C+f+'.jpg',im,[1,q]);cv2.imwrite(C+f+'-2048.jpg',cv2.resize(im,(im.shape[1]//2,im.shape[0]//2),interpolation=cv2.INTER_AREA),[1,80]);os.system(f'cd {R} && node pipeline/encode_room.mjs {os.path.abspath(d)} {f} {os.path.abspath(d)}/plan.json; ls -l {C}{f}*')
p=next(p for p in json.load(open(C+'salles.json')) if p['f']=='boutique');b=np.load('shop/atlas.npz');T=np.load('shop/kept.npz')['T'];k,T2=np.unique(T,return_inverse=True);out('shop/a','boutique',b['V'][k],T2.reshape(-1,3),b['uv'][k],cv2.imread('shop/new.png'),{x:p[x] for x in('nom','sol','depart','regard')},84)
w=np.load('shop/wallt.npz');m=np.load('meus/atlas.npz');out('shop/b','entree-boutique',np.concatenate([w['V'],m['V']]),np.concatenate([w['T'],m['T']+len(w['V'])]),np.concatenate([w['uv']*[.5,1],m['uv']*[.5,1]+[.5,0]]),np.hstack([cv2.imread('shop/wall.png'),cv2.imread('meus/atlas.png')]),{'nom':'Entrée de la boutique','avec':'boutique'},86)
