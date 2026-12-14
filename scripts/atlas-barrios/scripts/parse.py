import svgelements as se, json
svg=se.SVG.parse('/tmp/svgw/z.svg')
out=[]
for e in svg.elements():
    if not isinstance(e,se.Path): continue
    fill=str(e.fill) if e.fill is not None and e.fill.value is not None else 'none'
    polys=[];cur=[]
    for seg in e.segments():
        if isinstance(seg,se.Move):
            if len(cur)>2: polys.append(cur)
            cur=[(seg.end.x,seg.end.y)]
        elif isinstance(seg,se.Close):
            if len(cur)>2: polys.append(cur)
            cur=[]
        elif isinstance(seg,se.Line):
            cur.append((seg.end.x,seg.end.y))
        else:
            for i in range(1,11):
                p=seg.point(i/10); cur.append((p.x,p.y))
    if len(cur)>2: polys.append(cur)
    bb=e.bbox()
    out.append(dict(id=e.id,fill=fill,sw=e.stroke_width,bbox=bb,polys=polys))
json.dump(out,open('/tmp/bw/paths.json','w'))
for o in out:
    i=o['id']; n=int(i[4:]) if i[4:].isdigit() else 0
    if not (7800<n<9000 or 9960<n<10020):
        print(i,o['fill'],round(o['sw'] or 0,2),[round(v) for v in o['bbox']] if o['bbox'] else None,len(o['polys']),[len(p) for p in o['polys']][:5])
