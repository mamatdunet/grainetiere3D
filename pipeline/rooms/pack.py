import sys,json,numpy as np,cv2,os
d,f,plan=sys.argv[1:4];a=np.load(f'{d}/atlas.npz');V=a['V'].astype('f8');lo=V.min(0);sp=V.max(0)-lo;o=np.zeros(len(V),np.dtype([('p','<u2',3),('x','<u2'),('uv','<u2',2)]));o['p']=np.round((V-lo)/sp*65535);o['uv']=np.round(np.clip(a['uv'],0,1)*65535)
assert o.itemsize==12;o.tofile(f'{d}/v.bin');a['T'].astype('<u4').tofile(f'{d}/i.bin');p=json.loads(plan);p.update(lo=lo.tolist(),sp=sp.tolist());json.dump(p,open(f'{d}/plan.json','w'),ensure_ascii=False)
im=cv2.imread(f'{d}/atlas.png');H=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..');C=H+'/app/src/color/';cv2.imwrite(C+f+'.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,int(sys.argv[4])]);cv2.imwrite(C+f+'-2048.jpg',cv2.resize(im,(max(2048*(im.shape[0]//4096),1536),)*2,interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,80])
os.system(f'cd {H} && node pipeline/encode_room.mjs {os.path.abspath(d)} {f} {os.path.abspath(d)}/plan.json; ls -l {C}{f}*')
