import json, collections, numpy as np, shapely, pyproj
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
OUT='/home/user/sid/out/'; CONS='2026-12-06'
tr=pyproj.Transformer.from_crs(4326,3035,always_xy=True)
km2=lambda g: shapely.transform(g,lambda c: np.column_stack(tr.transform(c[:,0],c[:,1]))).area/1e6
simp=lambda g: json.loads(shapely.to_geojson(shapely.set_precision(g.simplify(0.00012,preserve_topology=True),1e-5)))
rep={'geometria':{}}; AR={}
for gy in range(2016,2024):
    fs=[f for f in json.load(open(f'/tmp/secc/s{gy}.json'))['features'] if f['properties']['CPRO']=='04']
    sec=[f for f in fs if f['properties']['CSEC']!='000']; dis=[f for f in fs if f['properties']['CSEC']=='000']
    assert all(f['properties']['TIPO']=='SECCIONADO' for f in sec) and all(f['properties']['TIPO']=='DISTRITO' for f in dis)
    assert all(len(f['properties']['CUSEC'])==10 for f in sec)
    G={f['properties']['CUSEC']:shape(f['geometry']) for f in sec}; assert len(G)==len(sec)
    byd=collections.defaultdict(list)
    for c,g in G.items(): AR[('seccion',gy,c)]=km2(g); byd[c[:7]].append(g)
    for d,gs in byd.items(): AR[('distrito',gy,d)]=km2(unary_union(gs))
    dd={f['properties']['CUDIS'] for f in dis}
    rep['geometria'][gy]={'secciones':len(sec),'distritos_poligono':len(dis),'distritos_por_secciones':len(byd),'distritos_iguales':dd==set(byd),'municipios':len({f['properties']['CUMUN'] for f in sec}),
        'superficie_total_km2':round(sum(AR[('seccion',gy,c)] for c in G),1)}
    for lv,ff,key in (('seccion',sec,'CUSEC'),('distrito',dis,'CUDIS')):
        P={'fuente':'INE, seccionado censal, API Features','coleccion':f'Secciones_{gy}','nivel':lv,'nota':'secciones, sin poligonos CSEC 000' if lv=='seccion' else 'poligonos TIPO DISTRITO (CSEC 000)','simplificacion':'Douglas-Peucker 0,00012 grados, 5 decimales','consulta':CONS,'fichero_origen':f'Secciones_{gy}.json aportado por el usuario','mencion':'Seccionado cedido por el Instituto Nacional de Estadística'}
        if lv=='seccion': feats=[{'type':'Feature','properties':{'c':f['properties'][key],'m':f['properties']['CUMUN'],'n':f['properties']['NMUN']},'geometry':simp(shape(f['geometry']))} for f in sorted(ff,key=lambda f:f['properties'][key])]
        else:
            P['nota']='distritos como union de sus secciones (en Secciones_2022 falta el poligono DISTRITO 0405902 y 0405901 aparece dos veces)'
            nmun={f['properties']['CUMUN']:f['properties']['NMUN'] for f in sec}
            feats=[{'type':'Feature','properties':{'c':d,'m':d[:5],'n':nmun[d[:5]]},'geometry':simp(unary_union(gs))} for d,gs in sorted(byd.items())]
        json.dump({'type':'FeatureCollection','procedencia':P,'features':feats},open(OUT+f'geo/{lv}_{gy}.json','w'),separators=(',',':'),ensure_ascii=False)
# also 2024/2026 areas (unsimplified)
PF='/mnt/project-files/'
for gy,fn in ((2024,'secciones_almeria_2024.geojson'),(2026,'secciones_almeria_2026.geojson')):
    G={f['properties']['CUSEC']:shape(f['geometry']) for f in json.load(open(PF+fn))['features'] if f['properties']['CSEC']!='000'}
    byd=collections.defaultdict(list)
    for c,g in G.items(): AR[('seccion',gy,c)]=km2(g); byd[c[:7]].append(g)
    for d,gs in byd.items(): AR[('distrito',gy,d)]=km2(unary_union(gs))
GSET=lambda lv,gy: {c for (l,y,c) in AR if l==lv and y==gy}
GADRH=lambda y: 2023 if y==2021 else (y+1 if y+1<=2024 else 2026)  # 2021: decidido por el usuario 2026-12-06 (el seccionado 2022 tiene 3 secciones que el Atlas 2021 ya publica unidas)
GCEN=lambda y: y if y<=2024 else 2026
# densities for all years
def setden(name,popname,cen):
    d=json.load(open(OUT+f'datos/{name}.json')); p=json.load(open(OUT+f'datos/{popname}.json'))
    for lv in ('seccion','distrito'):
        for c,r in p['valores'][lv].items():
            row=d['valores'][lv].setdefault(c,[[None,'sin_dato'] for _ in d['anios']])
            for i,y in enumerate(d['anios']):
                v,s=r[i]; a=None if (not cen and y==2021 and c=='0406603001') else AR.get((lv,GCEN(y) if cen else GADRH(y),c))
                row[i]=[round(v/a,1),s] if (v is not None and a) else [None,'sin_dato' if v is not None else s]
    json.dump(d,open(OUT+f'datos/{name}.json','w'),separators=(',',':'),ensure_ascii=False)
setden('den','pob',False); setden('cden','cpob',True)
for name in ('den','cden'):
    d=json.load(open(OUT+f'datos/{name}.json'))
    d['procedencia']['derivado']=('Población entre la superficie (EPSG:3035) de cada unidad en el seccionado con el que casa el dato: '+('Censo a 1 de enero del año t con el seccionado t (2025 y 2026 con el de 2026)' if name=='cden' else 'Atlas del año t con el seccionado t+1 (2024 con el de 2026)')+'. Municipio y niveles superiores: superficie del límite de 2026.')
    json.dump(d,open(OUT+f'datos/{name}.json','w'),separators=(',',':'),ensure_ascii=False)
# unions: every ADRH and Censo file
def present(row,i): return row[i][1]!='sin_dato'
un={}
for f in sorted(__import__('os').listdir(OUT+'datos')):
    if f in ('unidades.json','comprobaciones.json','perfil.json'): continue
    d=json.load(open(OUT+'datos/'+f)); k=f[:-5]; cen=k.startswith('c')
    for lv in ('seccion','distrito'):
        V=d['valores'].get(lv)
        if not V: continue
        for i,y in enumerate(d['anios']):
            dc={c for c,r in V.items() if present(r,i)}
            if not dc: continue
            gy=GCEN(y) if cen else GADRH(y); gc=GSET(lv,gy)
            un[f'{k}|{lv}|{y}']={'seccionado':gy,'datos':len(dc),'geometria':len(gc),'casadas':len(dc&gc),'solo_datos':sorted(dc-gc),'solo_geometria':sorted(gc-dc),'ratio':round(100*len(dc&gc)/len(gc),2)}
rep['union_min']=min(v['ratio'] for v in un.values())
rep['union_no_100']={k:v for k,v in un.items() if v['ratio']<100 or v['solo_datos']}
rep['n_uniones']=len(un)
json.dump({'union':un,**rep},open('/home/user/sid/informe_geo_hist.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(rep['geometria'][2022]),rep['union_min'])
for k,v in rep['union_no_100'].items(): print(k,v['seccionado'],v['datos'],v['geometria'],v['casadas'],v['ratio'],v['solo_datos'][:8],v['solo_geometria'][:8])
