import sys;sys.path.insert(0,'stub')
import numpy as np,cv2,time,os,open3d as o3d
from scipy import ndimage
from tgeo import *
z=sys.argv[1];t0=time.time();A,r,t,y,p,lim,op,R,G,zz=run(z);c=CFG[z];zf,zc,cx,cy=L[z];Hh,_=R.shape
if z=='tour_n0':                                   # the niches, as the nearest thing seen beyond the wall : the outside of the tower was scanned too
    P3=A[:,:3];hole=slits(P3,.015)
    for a,b,lo,hi in NICHE:
        k=(t>=a)&(t<=b)&(A[:,2]>lo)&(A[:,2]<hi)&(r>p[t]+(-.06 if a<900 else -1.6))&~hole
        if a==640: d_,x_=local(P3,675);k&=d_<4.76
        if a>900: d_,x_=local(P3,973);k&=((d_>3.55)|(x_>.45))&((A[:,2]<.74)|(d_>4.45))      # above, the sloping ceiling of the shaft is not a wall
        j=y[k]*W+t[k];o=np.lexsort((r[k],j));js=j[o];rs=r[k][o];st=np.flatnonzero(np.r_[True,js[1:]!=js[:-1]]);ct=np.diff(np.r_[st,len(js)]);q=np.ix_((zz>lo)&(zz<hi),span(a,b));B=np.zeros(Hh*W,'f4');B[js[st]]=rs[st+(ct*(.25 if a!=640 else .6)).astype(int)];B=B.reshape(Hh,W)
        s=B[q];s[s==0]=np.nan;med=ndimage.generic_filter(s,np.nanmedian,(5,5),mode='nearest') ;s=np.where(np.abs(s-med)<.08,s,med);R[q]=np.nan_to_num(s)
    w=np.flatnonzero((zz<-1.2)&(zz>-2.03));below=lambda lo,hi:np.nanmedian(np.where(R[(zz>lo)&(zz<hi)]>0,R[(zz>lo)&(zz<hi)],np.nan),0);c0=below(-1.19,-1.09);c1=below(-1.3,-1.2)     # a covered table hides the foot of the first niche : its sides go straight down
    for i in w: s=span(262 if zz[i]<-1.42 else 380,445);R[i,s]=np.where(zz[i]>-1.97,c0[s],R[i,s])
    for i in w[zz[w]<-1.3]:                       # and bicycles, that of the two others
        for a,b in((640,664),(700,765),(944,956),(1000,1045)): s=span(a,b);R[i,s]=c1[s]
if z=='tour_n0':                                   # the arched recess over the mantelpiece : one depth for each height
    d_,x_=local(P3,870);far=np.zeros(Hh);w=np.flatnonzero((zz>-.26)&(zz<.66));f0=np.median(d_[(np.abs(x_)<.6)&(np.abs(x_)>.45)&(A[:,2]>.3)&(A[:,2]<.6)&(r>p[t]-.05)&(r<p[t]+.05)])
    for i in w: k=(y==i)&(np.abs(x_)<.3)&(d_>f0+.1)&(d_<f0+.9);far[i]=np.median(d_[k]) if k.sum()>20 else np.nan
    v=far[w];v=np.interp(np.arange(len(v)),np.flatnonzero(np.isfinite(v)),v[np.isfinite(v)]);v=ndimage.gaussian_filter1d(ndimage.median_filter(v,9),2);print('recess',f0.round(2),v[::6].round(2));s=span(800,945);xs=np.sin((s-870+.5)/W*2*np.pi);co=np.cos((s-870+.5)/W*2*np.pi)
    # its outline : where most of what is seen lies behind the front
    n1=np.zeros((Hh,W));n2=n1.copy();k=np.abs(x_)<.75;b_=k&(d_>f0+.06)&(d_<f0+.9);np.add.at(n1,(y[b_],t[b_]),1);np.add.at(n2,(y[k&(d_>f0-.08)],t[k&(d_>f0-.08)]),1);ar=ndimage.uniform_filter(n1,5)>.5*ndimage.uniform_filter(n2,5)+1e-9
    for i,dv in zip(w,v):
        q=np.flatnonzero(ar[i,s]);ok=np.zeros(len(s),bool)
        if len(q): ok[int(np.quantile(q,.02)):int(np.quantile(q,.98))+1]=True
        R[i,s]=np.where(ok,dv,f0)/co
up=zz>c['top'];good=R>0;prot=(R<p-.07)&~up[:,None]
for a,b,lo,hi in c['keep']: prot[np.ix_((zz>lo)&(zz<hi),span(a,b))]=False
if z=='tour_n0': prot[np.ix_((zz<-1.9),span(790,940))]|=(R<p+.02)[np.ix_((zz<-1.9),span(790,940))]
prot|=(R<p-FRONT[z])&~up[:,None];good&=~ndimage.binary_dilation(prot,iterations=2)
if z!='tour_n2': good[up]=False
if z=='tour_n0': q=np.ix_(up&(zz<1.47),span(950,1034));good[q]=R[q]>0
for a,b,lo,hi,q in c['flat']:
    k=np.ix_((zz>lo)&(zz<hi),span(a,b));v=(R-p)[k][good[k]]
    if len(v):                                      # flat, from one side to the other
        s=span(a,b);v=np.quantile(v,q)-(.25 if (z,a)==('tour_n2',402) else 0);an=(s-s[0]+(s[0]>s[-1])*0.)%W/W*2*np.pi;ra,rb=p[s[0]]+v,p[s[-1]]+v;e=an[-1];R[k]=(ra*rb*np.sin(e)/(ra*np.sin(an)+rb*np.sin(e-an)))[None].repeat(k[0].shape[0],0);good[k]=True
if z=='tour_n1':                                   # the bay goes up to the floor above, the leftover of the wall over it is guessed no more
    pass
for a,b,lo,hi in c['ext']:
    s=span(a,b);v=np.nanmedian(np.where(good[(zz>lo)&(zz<hi)][:,s],R[(zz>lo)&(zz<hi)][:,s],np.nan),axis=0);v=np.where(np.isfinite(v),v,p[s]+.05);k=np.ix_(zz<=lo,s);R[k]=v[None].repeat((zz<=lo).sum(),0);good[k]=True
F=np.where(good,R,np.nan);wall=~op&~good;F[wall]=np.repeat(p[None],Hh,0)[wall]
# in the openings : as the nearest thing seen, along the row first
bad=np.isnan(F);w3=lambda a:np.concatenate([a[:,-200:],a,a[:,:200]],1)
_,(iy,ix)=ndimage.distance_transform_edt(w3(bad),return_indices=True,sampling=(1,.45));F=w3(F)[iy,ix][:,200:-200]
if z!='tour_n2':                                   # what leaned on the walls leaves no print on them
    free=~op.copy()
    for a,b,lo,hi in c['keep']: free[np.ix_((zz>lo)&(zz<hi),span(a,b))]=False
    dd=w3(np.clip(F-p,-.1,.1).astype('f4'));dd=cv2.GaussianBlur(dd,(0,0),9)[:,200:-200];F=np.where(free,p+dd,F)
med=ndimage.median_filter(F,(3,5),mode='wrap');F=np.where(np.abs(F-med)>.05,med,F)
if z=='tour_n2':
    w=zz>8.2;F[w]=np.minimum(F[w],ndimage.median_filter(F[w],(1,121),mode='wrap')+.12)
    k=np.flatnonzero((np.nanmedian(R,1)>.35)&(good.mean(1)>.5))[0];rows=np.arange(k,Hh)
else: rows=np.flatnonzero(zz<c['top']+.8)
print(z,'filled',(~good[~up]).mean().round(3),'top row',zz[rows[0]],time.time()-t0,flush=True)
th=(np.arange(W)+.5)/W*2*np.pi;zr=zz[rows];FF=F[rows];X=cx+FF*np.cos(th);Y=cy+FF*np.sin(th);V=[np.stack([X,Y,np.repeat(zr[:,None],W,1)],-1).reshape(-1,3)];n=len(rows)
V[0][-W:,2]=zf
i,j=np.mgrid[0:n-1,0:W];a=i*W+j;b=i*W+(j+1)%W;d=a+W;e=b+W;Q=np.stack([b,a,e,d],-1).reshape(-1,4)          # seen from inside
if z=='tour_n2':                                   # the window that stands open
    zv=V[0][:,2];iv=np.tile(np.arange(W),n);w=(iv>=1180)&(iv<=1212)&(zv>6.3)&(zv<7.42);Q=Q[~w[Q].all(1)]
if z!='tour_n2':
    g=.02;m=(A[:,2]>c['top'])&(r<(p+.10)[t]);nx=520;H=np.full(nx*nx,-9.,'f4');ax=((A[m,0]-cx)/g+nx/2).astype(int);ay=((A[m,1]-cy)/g+nx/2).astype(int)
    o=np.argsort(A[m,2],kind='stable');H[(ay*nx+ax)[o]]=A[m,2][o];H=H.reshape(nx,nx);gx,gy=np.meshgrid((np.arange(nx)+.5-nx/2)*g,(np.arange(nx)+.5-nx/2)*g);rr=np.hypot(gx,gy);tt=((np.arctan2(gy,gx)/2/np.pi)%1*W).astype(int)%W
    H[H>c['top']+.75]=-9;bad=H<0;iy,ix=ndimage.distance_transform_edt(bad,return_distances=False,return_indices=True);H=H[iy,ix];med=ndimage.median_filter(H,5);H=np.where(np.abs(H-med)>.03,med,H)
    for x0,y0,x1,y1,hw,lw in BEAM[z]:
        e=np.array([x1-x0,y1-y0]);n0=np.hypot(*e);e/=n0;q=A[:,:2]-[cx+x0,cy+y0];s=np.abs(q[:,0]*e[1]-q[:,1]*e[0]);w=(s<hw-.04)&(A[:,2]>lw)&(A[:,2]<c['top']+.1)&(r<(p-.2)[t]);lz=np.median(A[w,2]);s=np.abs((gx-x0)*e[1]-(gy-y0)*e[0]);H[s<hw]=lz;print('beam',lz.round(2),w.sum())
    if z=='tour_n0':                               # over the third niche a sloping shaft climbs to the small opening
        d_,x_=local(np.column_stack([gx.ravel()+cx,gy.ravel()+cy]),973);s=(d_>3.17)&(np.abs(x_)<.95);H=H.ravel();H[s]=np.interp(d_[s],[3.17,3.6,4.,4.42,4.5,4.9],[.79,.87,1.04,1.24,1.47,1.47]);H=H.reshape(nx,nx)
    edge=ndimage.maximum_filter(FF[zr>c['top']-.12].max(0),7,mode='wrap');ins=rr<edge[tt]+.05
    vz=V[0];cxi=((vz[:,0]-cx)/g+nx/2).astype(int).clip(0,nx-1);cyi=((vz[:,1]-cy)/g+nx/2).astype(int).clip(0,nx-1);under=vz[:,2]<H[cyi,cxi]+.03;Q=Q[under[Q].any(1)]
    base=len(vz);V.append(np.column_stack([(gx+cx).ravel(),(gy+cy).ravel(),H.ravel()]));i,j=np.mgrid[0:nx-1,0:nx-1];a=i*nx+j;q=np.stack([a,a+1,a+nx,a+nx+1],-1).reshape(-1,4);q=q[ins.ravel()[q].all(1)];Q=np.concatenate([Q,q+base])
T=np.concatenate([Q[:,[0,2,1]],Q[:,[1,2,3]]]);V=np.concatenate(V)
def fan(ring,cz,flip): 
    global V,T
    k=len(V);V=np.concatenate([V,[[cx,cy,cz]]]);q=np.column_stack([ring,np.roll(ring,-1),np.full(len(ring),k)]);T=np.concatenate([T,q[:,::-1] if flip else q])
fan(np.arange(W)+(n-1)*W,zf,False)
if z=='tour_n2': fan(np.arange(W),zr[0]+.12,True)
m=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(V),o3d.utility.Vector3iVector(T.astype('i4')));m.remove_unreferenced_vertices();m.remove_degenerate_triangles();print('raw',len(m.triangles),flush=True)
m=m.simplify_quadric_decimation(int(sys.argv[2]));m.remove_unreferenced_vertices();import holes;v_,t_,nh=holes.close(np.asarray(m.vertices),np.asarray(m.triangles),3.);print('holes',nh);m=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(v_),o3d.utility.Vector3iVector(np.asarray(t_).astype('i4')));m.compute_vertex_normals();os.makedirs(z,exist_ok=True);o3d.io.write_triangle_mesh(f'{z}/low.ply',m);np.savez(f'{z}/map.npz',F=F,R=R,G=G,good=good,p=p,zz=zz,op=op);print(len(m.triangles),time.time()-t0)
