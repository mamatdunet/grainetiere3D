import numpy as np
F='../depot/app/src/color/ground.bin';W,H,X0,Y0,ST=500,475,-49.9,-39.9,.2
G=np.dtype([('h','<u2'),('a','u1',3),('b','u1',3),('k','u1')])
def ground(): 
    b=np.fromfile(F,'u1');return b[:W*H*9].view(G).reshape(H,W).copy(),b[W*H*9:]
def height(g,xw,yw):
    import cv2
    h=g['h'].astype('f4')/65535*16-8;return cv2.remap(h,((xw-X0)/ST).astype('f4').reshape(-1,1),((yw-Y0)/ST).astype('f4').reshape(-1,1),1,borderMode=cv2.BORDER_REPLICATE).ravel() if len(xw)<32000 else np.concatenate([height(g,xw[i:i+30000],yw[i:i+30000]) for i in range(0,len(xw),30000)])
