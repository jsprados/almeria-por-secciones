import json, pickle, numpy as np
from shapely.geometry import box, LineString
from shapely.ops import unary_union
from scipy import ndimage, optimize
from PIL import Image, ImageDraw
alm=pickle.load(open('/tmp/bw/alm.pkl','rb'))
x0,y0,x1,y1=545500,4073000,552500,4081000; R=5
W,H=int((x1-x0)/R),int((y1-y0)/R)
img=Image.new('L',(W,H),0); d=ImageDraw.Draw(img)
def px(x,y): return ((x-x0)/R,(y1-y)/R)
for s in alm.values():
    for p in getattr(s,'geoms',[s]):
        d.line([px(*c) for c in p.exterior.coords],fill=255,width=1)
B=np.asarray(img)>0
DT=ndimage.distance_transform_edt(~B)*R   # metres
np.save('/tmp/bw/DT.npy',DT)
# SVG sample points: boundary pixels between labelled regions & outer zone boundary
lab=np.load('/tmp/bw/lab.npy'); S=4
regs=json.load(open('/tmp/bw/regs.json')); big=np.array([int(k) for k in regs if regs[k]['size']>3000])
m=np.isin(lab,big)
edge=m & ~ndimage.binary_erosion(m,iterations=1)
ys,xs=np.nonzero(edge); 
P=np.c_[xs/S,ys/S]
rng=np.random.default_rng(0); P=P[rng.choice(len(P),min(6000,len(P)),replace=False)]
np.save('/tmp/bw/P.npy',P)
def warp(p,P):
    a,b,c,dd,e,f=p
    return np.c_[a*P[:,0]+b*P[:,1]+c, dd*P[:,0]+e*P[:,1]+f]
def cost(p):
    Q=warp(p,P); cx=(Q[:,0]-x0)/R; cy=(y1-Q[:,1])/R
    ok=(cx>=0)&(cx<W-1)&(cy>=0)&(cy<H-1)
    v=np.full(len(Q),300.0); v[ok]=ndimage.map_coordinates(DT,[cy[ok],cx[ok]],order=1)
    return np.mean(np.minimum(v,60)**1)
best=None
for sc in np.linspace(5.5,8.5,7):
  for tx in np.linspace(546300,547300,6):
    for ty in np.linspace(4079500,4080700,6):
        p0=[sc,0,tx,0,-sc,ty]
        r=optimize.minimize(cost,p0,method='Powell',options=dict(maxiter=3000,xtol=1e-3,ftol=1e-4))
        if best is None or r.fun<best.fun: best=r; print(round(r.fun,2),np.round(r.x,3),flush=True)
np.save('/tmp/bw/affine.npy',best.x)
