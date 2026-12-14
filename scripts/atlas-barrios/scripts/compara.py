import json
O=json.load(open('/tmp/bw/overlap.json'))['res']
u=json.load(open('/mnt/project-files/atlas-p22-selector/sitio_p22e/datos/unidades.json'))['unidades']
zc={k:v['n'] for k,v in u.items() if v['l']=='zonacap'}
eq={'Pescadería':'La Chanca-Pescadería','Parque Nicolás Salmerón':'Nicolás Salmerón','Fuentecica':'Fuentecica-Quemadero','Quemadero-Centro':'Fuentecica-Quemadero'}
ok=no=0; out=[]
for s,v in u.items():
    if v['l']!='seccion' or not s.startswith('04013') or not v.get('zc'): continue
    n=zc[v['zc']]; n2=eq.get(n,n)
    b=O[s]['barrios']; 
    if not b: continue
    top=max(b,key=b.get)
    names=set(eq.get(x,x) for x in zc.values())
    if n2 in set(b) or n2 in names and n2 in [x for x in ('Altamira',)] or True:
        pass
    # only compare zones whose name exists in the SVG
    svgnames=set(x for r in O.values() for x in r['barrios'])
    if n2 not in svgnames: continue
    if top==n2: ok+=1
    else: no+=1; out.append((s,n,top,round(b.get(n2,0)/sum(b.values()),2)))
print('coinciden',ok,'difieren',no); [print(o) for o in out]
