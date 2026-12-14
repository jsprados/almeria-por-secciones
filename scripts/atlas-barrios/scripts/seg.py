import re, json, numpy as np, cairosvg
from PIL import Image
from scipy import ndimage
s=open('/tmp/svgw/z.svg',encoding='utf8').read()
# remove text groups: <g ... id="textNNNN" ...> ... </g> (non-nested)
s2=re.sub(r'<g\b[^>]*?id="text\d+"[^>]*>.*?</g>','',s,flags=re.S)
print(len(s),len(s2), s2.count('<g'))
S=4
cairosvg.svg2png(bytestring=s2.encode('utf8'),write_to='/tmp/bw/notext.png',scale=S)
a=np.asarray(Image.open('/tmp/bw/notext.png').convert('RGB')).astype(int)
dark=a.sum(2)<380
# region pixels = colors of zone fills
cols={'A':(0xd5,0xff,0xe6),'B':(0xf4,0xd7,0xd7),'D':(0xee,0xff,0xaa),'E':(0xe5,0xd5,0xff),'F':(0xe3,0xf4,0xd7),'G':(0xf4,0xe3,0xd7)}
zone=np.zeros(a.shape[:2],dtype='U1')
inside=np.zeros(a.shape[:2],bool)
for z,c in cols.items():
    m=(np.abs(a-np.array(c)).sum(2)<40)&~dark
    zone[m]=z; inside|=m
lab,n=ndimage.label(inside)
sizes=ndimage.sum(np.ones_like(lab),lab,range(1,n+1))
print(n, sorted(sizes)[-50:])
np.save('/tmp/bw/lab.npy',lab); np.save('/tmp/bw/zone.npy',zone)
