# the roofs : planes z=a u+b v+c, and footprints
import numpy as np
from shapely.geometry import Polygon,Point,box as Box
from shapely.ops import unary_union
from shapely import affinity
G=(-.4254,-.0153,-2.4905)
B={
 'gallery':dict(foot=[(-22.85,29.0),(-22.45,6.6),(-22.02,6.6),(-21.15,-3.9),(-21.02,-9),(-15.0,-9),(-15.3,-3.8),(-16.25,22.4),(-16.35,26.12),(-21.42,26.12),(-21.42,29.0)],planes=[G]),
 'nw':dict(foot=[(-21.6,22.4),(-14.32,22.4),(-14.42,31.17),(-21.52,31.17)],planes=[(.0055,-.4013,16.56),(.0055,.3698,-3.602)]),
 'sw':dict(foot=[(-21.02,-14.95),(-11.5,-14.85),(-11.75,-3.55),(-21.02,-3.85)],planes=[(-.03,.3701,9.80),(-.0012,-.3757,3.3029),(-.61,-.0122,-2.2659)]),
 'east':dict(foot=[(10.82,20.62),(12.02,-3.0),(12.9,-13.2),(22.05,-13.2),(25.72,-10.2),(25.0,20.4)],planes=[(.4208,.0293,.1549),(-.4299,.004,15.7749)]),
 'south':dict(foot=[(2.95,-2.95),(3.3,-14.4),(13.,-14.25),(18.7,-13.2),(18.4,-3.0)],planes=[(-.0187,.3342,9.9491),(.0124,-.3863,3.59),(.4468,.0177,3.7028)]),
 'shed':dict(foot=[(-28.68,21.05),(-22.85,21.05),(-22.85,29.3),(-28.75,29.3)],planes=[(.388,.0055,11.1593)]),
}
big=300
def half(a,b,c): # region a u+b v+c>=0
    n=np.hypot(a,b)
    if n<1e-9:return Polygon([(-big,-big),(big,-big),(big,big),(-big,big)]) if c>=0 else Polygon()
    a,b,c=a/n,b/n,c/n;p=np.array([-a*c,-b*c]);t=np.array([-b,a]);m=np.array([a,b]);return Polygon([p-t*big,p+t*big,p+t*big+m*big,p-t*big+m*big])
cells={}
for n,d in B.items():
    F=Polygon(d['foot']);
    for i,p in enumerate(d['planes']):
        r=F
        for j,q in enumerate(d['planes']):
            if j!=i:r=r.intersection(half(*(np.array(q)-p)))
        cells[n,i]=(np.array(p),r)
def region(n,i):
    p,r=cells[n,i]
    for (m,j),(q,s) in cells.items():
        if m!=n and 'shed' not in(m,n):r=r.difference(s.intersection(half(*(q-p))))
    return r
def polys(g): return [x for x in(g.geoms if hasattr(g,'geoms') else [g]) if x.geom_type=='Polygon' and x.area>.02]
R={k:(cells[k][0],region(*k)) for k in cells}
if __name__=='__main__':
    for k,(p,r) in R.items():print(k,round(r.area,1),[[tuple(np.round(c,2)) for c in q.exterior.coords[:-1]] for q in polys(r)])
