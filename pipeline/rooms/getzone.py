import sys,json,gzip,numpy as np,urllib.request,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
from concurrent.futures import ThreadPoolExecutor
from coarse_points import node_box,load_manifest
S='pts/';os.makedirs(S,exist_ok=True);D='https://earmm4k9vwqulmnw.public.blob.vercel-storage.com/abbaye'
z=sys.argv[1]
def get(u):
    for t in range(4):
        try: return urllib.request.urlopen(u,timeout=100).read()
        except Exception as e: err=e
    raise err
m=json.loads(gzip.decompress(get(f'{D}/{z}/metadata.json.gz')))
C,Q=.94552,.32556
json.dump([[s['name'],s['position'][0]*C-s['position'][1]*Q,s['position'][0]*Q+s['position'][1]*C,s['position'][2]] for s in m['stations']],open(S+z+'.stations.json','w'))
by={}
for n in m['nodes']: by.setdefault(n[2],[]).append(n)
def low(k):
    c=np.array([-256.]*3);s=512.
    for d in k:
        s/=2;d=int(d);c+=[s*(d&1),s*(d>>1&1),s*(d>>2&1)]
    return c,s
P=[];I=[]
def chunk(c):
    b=get(f'{D}/{z}/chunks/{c}.bin');p=[];q=[]
    for k,n,_,o,l in by[c]:
        r=gzip.decompress(b[o:o+l]);x=np.frombuffer(r,'<u2',3*n).reshape(3,n).T;lo,s=low(k)
        w=lo+x/65535*s;p.append(np.stack([w[:,0]*C-w[:,1]*Q,w[:,0]*Q+w[:,1]*C,w[:,2]],1).astype('f4'));q.append(np.frombuffer(r,'u1',n,6*n))
    return np.concatenate(p),np.concatenate(q)
with ThreadPoolExecutor(3) as e:
    for p,q in e.map(chunk,by): P.append(p);I.append(q)
P=np.concatenate(P);I=np.concatenate(I);np.save(S+z+'.p.npy',P);np.save(S+z+'.i.npy',I)
print(z,len(P),np.percentile(P,[1,50,99],axis=0).round(1).tolist(),np.percentile(I,[5,50,95]))
