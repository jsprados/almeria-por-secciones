import json, numpy as np
from scipy import ndimage, optimize
DT=np.load('/tmp/bw/DT.npy'); P=np.load('/tmp/bw/P.npy')
x0,y0,x1,y1=545500,4073000,552500,4081000; R=5; H,W=DT.shape
def warp(p,Q): a,b,c,d,e,f=p; return np.c_[a*Q[:,0]+b*Q[:,1]+c, d*Q[:,0]+e*Q[:,1]+f]
def samp(Q):
    cx=(Q[:,0]-x0)/R; cy=(y1-Q[:,1])/R; ok=(cx>=0)&(cx<W-1)&(cy>=0)&(cy<H-1)
    v=np.full(len(Q),400.0); v[ok]=ndimage.map_coordinates(DT,[cy[ok],cx[ok]],order=1); return v
def cost(p,T=40): return np.mean(np.minimum(samp(warp(p,P)),T))
p0=np.array([8.2,0,545540,0,-8.2,4080668])
print('inicial',cost(p0), np.median(samp(warp(p0,P))))
r=optimize.minimize(cost,p0,method='Powell',options=dict(maxiter=20000,xtol=1e-4,ftol=1e-6))
print('afin',r.fun,np.round(r.x,4), np.median(samp(warp(r.x,P))))
# similarity only
def sim(q): s,th,c,f=q; return [s*np.cos(th),s*np.sin(th),c,s*np.sin(th),-s*np.cos(th),f]
r2=optimize.minimize(lambda q:cost(sim(q)),[8.2,0,545540,4080668],method='Powell',options=dict(maxiter=20000))
print('semejanza',r2.fun,np.round(sim(r2.x),4),np.median(samp(warp(sim(r2.x),P))))
json.dump(dict(afin=list(r.x),sim=list(sim(r2.x)),p0=list(p0)),open('/tmp/bw/ajustes.json','w'))
for nm,p in [('p0',p0),('afin',r.x),('sim',sim(r2.x))]:
    v=samp(warp(p,P)); print(nm,'pct<=10m',np.mean(v<=10).round(3),'<=25',np.mean(v<=25).round(3),'p90',np.percentile(v,90).round(1))
