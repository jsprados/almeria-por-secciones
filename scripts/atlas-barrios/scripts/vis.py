import json, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
lab=np.load('/tmp/bw/lab.npy'); zone=np.load('/tmp/bw/zone.npy'); S=4
n=lab.max(); sizes=ndimage.sum(np.ones_like(lab),lab,range(1,n+1))
big=[i+1 for i,s in enumerate(sizes) if s>1000]
rng=np.random.default_rng(1); col=np.zeros((n+1,3),np.uint8)
for i in big: col[i]=rng.integers(60,255,3)
img=Image.fromarray(col[lab]); d=ImageDraw.Draw(img)
regs={}
for i in big:
    ys,xs=np.nonzero(lab==i); cy,cx=ys.mean(),xs.mean()
    # interior point: pixel with max distance transform
    regs[i]=dict(size=int(sizes[i-1]),zone=str(zone[ys[0],xs[0]]),c=(cx/S,cy/S))
    d.text((cx,cy),f"{i}{zone[ys[0],xs[0]]}",fill=(0,0,0))
img=img.resize((img.width//2,img.height//2)); img.save('/tmp/bw/regs.png')
json.dump(regs,open('/tmp/bw/regs.json','w')); print(len(big))
