import sys, pickle, numpy as np, json
from PIL import Image, ImageDraw
alm=pickle.load(open('/tmp/bw/alm.pkl','rb'))
p=np.array(json.loads(sys.argv[1])) if len(sys.argv)>1 else np.array([8.2,0,545540,0,-8.2,4080668])
a,b,c,d,e,f=p; M=np.array([[a,b],[d,e]]); Mi=np.linalg.inv(M)
def inv(x,y):
    v=Mi@np.array([x-c,y-f]); return v
S=2
im=Image.open('/tmp/svgw/z.png').convert('RGB'); dr=ImageDraw.Draw(im)
for k,s in alm.items():
    for g in getattr(s,'geoms',[s]):
        pts=[tuple(inv(x,y)*S) for x,y in g.exterior.coords]
        dr.line(pts,fill=(220,0,0),width=1)
im.save(sys.argv[2] if len(sys.argv)>2 else '/tmp/bw/ov.png')
