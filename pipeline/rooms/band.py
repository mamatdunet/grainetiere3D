import sys,cv2
n,y0,y1=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);im=cv2.resize(cv2.imread(f'gm/{n}.jpg'),(3600,1800),interpolation=3)[y0*2:y1*2]
for x in range(0,1800,50):
    cv2.line(im,(x*2,0),(x*2,6 if x%100 else 14),(0,255,255),1)
    for y in range((y0+49)//50*50,y1,50):
        c=(x*2,(y-y0)*2);cv2.line(im,(c[0]-4,c[1]),(c[0]+4,c[1]),(0,255,255),1);cv2.line(im,(c[0],c[1]-4),(c[0],c[1]+4),(0,255,255),1)
        if x%100==0:cv2.putText(im,f'{x},{y}',(c[0]+3,c[1]-3),0,.38,(0,255,255),1)
for i in(0,1):cv2.imwrite(f'bd-{n}-{i}.jpg',im[:,i*1800:i*1800+1800])
