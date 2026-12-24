import sys;sys.path.insert(0,'stub')
import numpy as np,json
S='';C,Q=.94552,.32556
VT=np.dtype([('p','<u2',3),('n','i1',3),('m','u1'),('a','u1',3),('b','u1',3)])
def plan(d='s3'): return json.load(open(S+d+'/scene.json'))
def load(d='s3',near=True):
    P=plan(d);LO=np.array(P['LO'],'f8');SP=np.array(P['SP'],'f8');o={}
    for p in P['parts']:
        if near and p['n']=='far':continue
        v=np.fromfile(f"{S}{d}/{p['n']}.v",VT);i=np.fromfile(f"{S}{d}/{p['n']}.i",'<u4').reshape(-1,3);o[p['n']]=(v,i)
    return P,LO,SP,o
def uv(w): return np.stack([w[...,0]*C-w[...,1]*Q,w[...,0]*Q+w[...,1]*C,w[...,2]],-1)
def xy(w): return np.stack([w[...,0]*C+w[...,1]*Q,-w[...,0]*Q+w[...,1]*C,w[...,2]],-1)
def merged(d='s3'):
    P,LO,SP,o=load(d);V=[];T=[];D=[];K=[];n=0
    for k,(v,i) in o.items(): V.append(uv(LO+v['p']/65535*SP));T.append(i+n);D.append(v);K+=[k]*len(v);n+=len(v)
    return np.concatenate(V),np.concatenate(T),np.concatenate(D),np.array(K)
