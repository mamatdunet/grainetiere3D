import numpy as np,cv2
from multiprocessing import Pool
S=.025;U0,U1,V0,V1=-38,30,-23,34;W,H=int((U1-U0)/S),int((V1-V0)/S);Zs=[(-1.0,-.8),(2.6,2.8),(4.3,4.5)]
def f(k):
    M=np.load(f'all/{k}.npy',mmap_mode='r');I=np.zeros((3,H,W),'u2')
    for s in range(0,len(M),5000000):
        a=np.array(M[s:s+5000000])
        for i,(z0,z1) in enumerate(Zs):
            q=a[(a[:,2]>z0)&(a[:,2]<z1)&(a[:,0]>U0)&(a[:,0]<U1-.1)&(a[:,1]>V0+.1)&(a[:,1]<V1)];np.add.at(I[i],(((V1-q[:,1])/S).astype(int),((q[:,0]-U0)/S).astype(int)),1)
    return I
if __name__=='__main__':
    with Pool(4) as p:I=sum(p.map(f,'abcd'))
    np.save('plan.npy',I);
    for i in range(3):
        C=np.clip(I[i]*40.,0,255).astype('u1');C=cv2.cvtColor(C,cv2.COLOR_GRAY2BGR)
        for u in range(U0,U1):
            x=int((u-U0)/S);cv2.line(C,(x,0),(x,H),(90,60,30) if u%5 else (0,140,200),1)
            if u%2==0:
                for y in range(12,H,600):cv2.putText(C,str(u),(x+2,y),0,.45,(255,255,0))
        for v in range(V0,V1):
            y=int((V1-v)/S);cv2.line(C,(0,y),(W,y),(90,60,30) if v%5 else (0,140,200),1)
            if v%2==0:
                for x in range(2,W,600):cv2.putText(C,str(v),(x,y-2),0,.45,(0,255,255))
        cv2.imwrite(f'plan{i}.png',C)
    print(W,H)
