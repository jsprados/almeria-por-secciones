import svgelements as se, json
from PIL import Image, ImageDraw
svg=se.SVG.parse('/tmp/svgw/z.svg')
groups=[]
for e in svg.elements():
    if isinstance(e,se.Group) and e.id and e.id.startswith('text'):
        bb=e.bbox()
        if bb: groups.append((e.id,bb))
json.dump(groups,open('/tmp/bw/textos.json','w'))
im=Image.open('/tmp/svgw/z.png').convert('RGB');d=ImageDraw.Draw(im)
for i,(gid,bb) in enumerate(groups):
    x0,y0,x1,y1=[v*2 for v in bb]; d.rectangle([x0,y0,x1,y1],outline=(255,0,0)); d.text((x0,y0-10),str(i),fill=(255,0,0))
im.save('/tmp/bw/textos.png'); print(len(groups))
for i,(g,bb) in enumerate(groups): print(i,g,[round(v) for v in bb])
