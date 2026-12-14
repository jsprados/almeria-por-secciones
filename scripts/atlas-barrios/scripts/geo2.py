import json, pickle, numpy as np
from shapely.ops import unary_union
from shapely.geometry import box
from scipy import ndimage, optimize
from PIL import Image, ImageDraw
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
alm=pickle.load(open('/tmp/bw/alm.pkl','rb'))
x0,y0,x1,y1=545500,4073000,552500,4081000; R=5; W,H=int((x1-x0)/R),int((y1-y0)/R)
U=unary_union(list(alm.values())).buffer(0.5).buffer(-0.5)
coast=U.boundary.intersection(box(545500,4073500,552000,4077600))
img=Image.new('L',(W,H),0); d=ImageDraw.Draw(img)
def px(x,y): return ((x-x0)/R,(y1-y)/R)
for g in getattr(coast,'geoms',[coast]): d.line([px(*c) for c in g.coords],fill=255,width=1)
DTc=ndimage.distance_transform_edt(~(np.asarray(img)>0))*R
P={o['id']:o for o in json.load(open('/tmp/bw/paths.json'))}
land=np.array(P['path3218']['polys'][0])
# densify
pts=[]
for a,b in zip(land[:-1],land[1:]):
    n=max(1,int(np.hypot(*(b-a))/2)); pts+= [a+(b-a)*t for t in np.linspace(0,1,n,endpoint=False)]
pts=np.array(pts); C=pts[(pts[:,1]>440)&(pts[:,0]>2)&(pts[:,0]<697)&(pts[:,1]<812)]
print(len(C))
def warp(p,Q):
    s,th,tx,ty=p; c,sn=np.cos(th),np.sin(th)
    return np.c_[s*(c*Q[:,0]-sn*Q[:,1])+tx, -s*(sn*Q[:,0]+c*Q[:,1])+ty]
def samp(DT,Q):
    cx=(Q[:,0]-x0)/R; cy=(y1-Q[:,1])/R; ok=(cx>=0)&(cx<W-1)&(cy>=0)&(cy<H-1)
    v=np.full(len(Q),400.0); v[ok]=ndimage.map_coordinates(DT,[cy[ok],cx[ok]],order=1); return v
def cost(p): return np.mean(np.minimum(samp(DTc,warp(p,C)),150))
best=None
for s in np.linspace(5,9,9):
  for th in np.radians([-8,-4,0,4,8]):
    for tx in np.linspace(545800,547200,8):
      for ty in np.linspace(4079000,4081500,8):
        f=cost([s,th,tx,ty])
        if best is None or f<best[0]: best=(f,[s,th,tx,ty])
print(best)
r=optimize.minimize(cost,best[1],method='Nelder-Mead',options=dict(maxiter=4000,xatol=1e-4,fatol=1e-4))
print(r.fun,r.x, np.degrees(r.x[1]))
np.save('/tmp/bw/sim.npy',r.x)
Q=warp(r.x,C)
fig,ax=plt.subplots(figsize=(10,10))
for g in getattr(coast,'geoms',[coast]): ax.plot(*g.xy,'k',lw=.6)
ax.plot(Q[:,0],Q[:,1],'r.',ms=1); ax.set_aspect('equal'); plt.savefig('/tmp/bw/fitc.png',dpi=80)
