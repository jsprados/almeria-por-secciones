import json, sys, collections, math
from shapely.geometry import shape, mapping
from shapely.ops import unary_union, transform
from shapely import set_precision
import pyproj
PF='/mnt/project-files/'; OUT='/home/user/atlas/'
CONSULTA='2026-12-05'
rep=collections.OrderedDict()
def estado(x):
    n=' '.join(t.get('texto','') for t in (x.get('Notas') or []))
    if 'cota inferior' in n: return 'cota_inferior'
    if 'cota superior' in n: return 'cota_superior'
    if 'Se oculta' in n or 'secreto' in n: return 'oculto'
    if x.get('Valor') is None: return 'sin_dato'
    return 'dato'
YEARS=list(range(2015,2025))
LV={'Secciones':'seccion','Distritos':'distrito','Municipios':'municipio'}
IND={'Renta neta media por persona':'rnp','Renta neta media por hogar':'rnh','Media de la renta por unidad de consumo':'ruc','Mediana de la renta por unidad de consumo':'mduc','Renta bruta media por persona':'rbp','Renta bruta media por hogar':'rbh'}
# ---------- 30842
raw=json.load(open(PF+'30842.json'))
R={k:{l:{} for l in LV.values()} for k in IND.values()}
names={}
unit_warn=collections.Counter(); nonstd=collections.Counter()
for s in raw:
    md=s['MetaData']
    t=[m for m in md if m['T3_Variable'] in LV]; assert len(t)==1
    lv=LV[t[0]['T3_Variable']]; code=str(t[0]['Codigo']); names[code]=t[0]['Nombre']
    ind=[m['Nombre'] for m in md if m['T3_Variable'] not in LV and m['T3_Variable']!='Tipo de dato']; assert len(ind)==1
    k=IND[ind[0]]
    if s['T3_Unidad']!='Euros': unit_warn[(ind[0],s['T3_Unidad'])]+=1
    row={}
    for x in s['Data']:
        assert x['T3_Periodo']=='A'
        if x['T3_TipoDato']!='Definitivo': nonstd[x['T3_TipoDato']]+=1
        e=estado(x); v=x.get('Valor')
        if e=='oculto': v=None
        row[x['Anyo']]=[v,e]
    R[k][lv][code]=[row.get(y,[None,'sin_dato']) for y in YEARS]
rep['aviso_unidad_30842']={f'{a} rotulada {b}':n for (a,b),n in unit_warn.items()}
rep['tipodato_no_definitivo']=dict(nonstd)
# ---------- geometry
def load(f):
    return json.load(open(PF+f))['features']
tr=pyproj.Transformer.from_crs(4326,3035,always_xy=True).transform
def km2(g): return transform(tr,g).area/1e6
def simp(g): return set_precision(g.simplify(0.00012,preserve_topology=True),1e-5)
GEO={}; AREA={}
for yr,f in ((2024,'secciones_almeria_2024.geojson'),(2026,'secciones_almeria_2026.geojson')):
    fs=load(f)
    sec=[x for x in fs if x['properties']['CSEC']!='000']; dis=[x for x in fs if x['properties']['CSEC']=='000']
    assert len({x['properties']['CUSEC'] for x in sec})==len(sec)
    GEO[('seccion',yr)]={x['properties']['CUSEC']:(shape(x['geometry']),x['properties']) for x in sec}
    GEO[('distrito',yr)]={x['properties']['CUDIS']:(shape(x['geometry']),x['properties']) for x in dis}
    bym=collections.defaultdict(list)
    for x in sec: bym[x['properties']['CUMUN']].append(x)
    GEO[('municipio',yr)]={m:(unary_union([shape(x['geometry']) for x in v]),{'CUMUN':m,'NMUN':v[0]['properties']['NMUN']}) for m,v in bym.items()}
    rep[f'geometria_{yr}']={'secciones':len(sec),'poligonos_distrito':len(dis),'municipios':len(bym)}
# district polygon vs union of its sections
for yr in (2024,2026):
    by=collections.defaultdict(list)
    for c,(g,p) in GEO[('seccion',yr)].items(): by[p['CUDIS']].append(g)
    rat=[km2(GEO[('distrito',yr)][d][0])/km2(unary_union(v)) for d,v in by.items()]
    rep[f'distrito_vs_union_secciones_{yr}']={'distritos_con_secciones':len(by),'distritos_poligono':len(GEO[('distrito',yr)]),'razon_min':round(min(rat),4),'razon_max':round(max(rat),4)}
# municipal stability 2024 vs 2026
m24,m26=GEO[('municipio',2024)],GEO[('municipio',2026)]
d=[abs(km2(m26[m][0])/km2(m24[m][0])-1) for m in m26 if m in m24]
rep['municipios_2024_vs_2026']={'comunes':len(set(m24)&set(m26)),'solo2024':sorted(set(m24)-set(m26)),'solo2026':sorted(set(m26)-set(m24)),'max_dif_superficie_pct':round(100*max(d),3)}
# write geometry
for (lv,yr),D in GEO.items():
    if lv=='municipio' and yr==2024: continue
    feats=[]
    for c,(g,p) in sorted(D.items()):
        AREA[(lv,yr,c)]=km2(g)
        props={'c':c,'m':p['CUMUN'] if 'CUMUN' in p else c[:5],'n':p['NMUN']}
        if lv=='municipio':
            rp=g.representative_point(); props['lx']=round(rp.x,4); props['ly']=round(rp.y,4)
        feats.append({'type':'Feature','properties':props,'geometry':mapping(simp(g))})
    name=f"{lv}_{yr if lv!='municipio' else 'lim2026'}"
    json.dump({'type':'FeatureCollection','procedencia':{'fuente':'INE, seccionado censal, API Features','coleccion':('Secciones_2024' if yr==2024 else 'SU.VectorStatisticalUnit (Secciones_2026)'),'nivel':lv,'nota':('poligonos TIPO DISTRITO (CSEC 000)' if lv=='distrito' else 'disolucion de las secciones por CUMUN' if lv=='municipio' else 'secciones, sin poligonos CSEC 000'),'simplificacion':'Douglas-Peucker 0,00012 grados, 5 decimales','consulta':CONSULTA,'mencion':'Seccionado cedido por el Instituto Nacional de Estadística'},'features':feats},open(OUT+f'geo/{name}.json','w'),separators=(',',':'),ensure_ascii=False)
# ---------- union: data year t with seccionado t+1 (only 2023->2024 and 2024->2026 loaded)
GEOFOR={2023:2024,2024:2026}
union={}
for lv in ('seccion','distrito','municipio'):
    for y in YEARS:
        i=YEARS.index(y)
        listed={c for c,r in R['rnp'][lv].items() if r[i][1]!='sin_dato'}
        allc=set(R['rnp'][lv])
        gy = GEOFOR.get(y) if lv!='municipio' else 2026
        if gy is None: union[f'{lv}_{y}']={'geometria':None,'con_registro':len(listed)}; continue
        G=set(GEO[(lv,gy)])
        union[f'{lv}_{y}']={'geometria':gy,'en_geometria':len(G),'con_registro':len(listed),'casadas':len(G&listed),'solo_datos':sorted(listed-G),'solo_geometria':sorted(G-listed),'ratio':round(100*len(G&listed)/len(G),2),'listadas_sin_registro_en_geom':sorted((allc-listed)&G)}
rep['union_30842']=union
# ---------- demografia 2024 (datos.json, tabla 30850, seccion)
dj=json.load(open(PF+'datos.json'))
st=collections.Counter((v['ep'],v['ee']) for v in dj.values()); rep['estados_datos_json']={f'{a}/{b}':n for (a,b),n in st.items()}
G26=GEO[('seccion',2026)]
rep['union_demografia_2024']={'datos':len(dj),'geom':len(G26),'casadas':len(set(dj)&set(G26)),'solo_datos':sorted(set(dj)-set(G26)),'solo_geom':sorted(set(G26)-set(dj))}
DEM={'pob':{},'ext':{},'den':{}}
def put(lv,c,pob,ext,ep,ee,area):
    DEM['pob'].setdefault(lv,{})[c]=[pob,ep]
    DEM['ext'].setdefault(lv,{})[c]=[None if ext is None else round(ext,1),ee]
    DEM['den'].setdefault(lv,{})[c]=[None if pob is None else round(pob/area,1),ep]
for c,v in dj.items():
    ee='oculto' if v['ee']=='oculto_secreto' else v['ee']; ep='oculto' if v['ep']=='oculto_secreto' else v['ep']
    put('seccion',c,v['pob'],v['ext'],ep,ee,AREA[('seccion',2026,c)])
def agg(key):
    g=collections.defaultdict(list)
    for c in dj: g[key(c)].append(dj[c])
    return g
for lv,key in (('distrito',lambda c:c[:7]),('municipio',lambda c:c[:5]),('provincia',lambda c:'04')):
    for k,rows in agg(key).items():
        okp=all(r['ep']=='dato' for r in rows); oke=all(r['ee']=='dato' for r in rows)
        pob=sum(r['pob'] for r in rows) if okp else None
        ext=(sum(r['pob']*r['ext'] for r in rows)/pob) if (okp and oke) else None
        area=AREA[(lv,2026,k)] if lv!='provincia' else sum(AREA[('municipio',2026,m)] for m in GEO[('municipio',2026)])
        put(lv,k,pob,ext,'dato' if okp else 'sin_dato','dato' if (okp and oke) else 'sin_dato',area)
rep['control_pob_2024']={lv:sum(v[0] for v in DEM['pob'][lv].values() if v[0]) for lv in DEM['pob']}
rep['n_unidades_dem']={lv:len(v) for lv,v in DEM['pob'].items()}
dis26=set(GEO[('distrito',2026)]); rep['union_dem_distrito']={'agregados':len(DEM['pob']['distrito']),'geom':len(dis26),'casados':len(dis26&set(DEM['pob']['distrito']))}
# ---------- names
NM={}
for (lv,yr),D in GEO.items():
    for c,(g,p) in D.items(): NM.setdefault(c,p['NMUN'])
for c,n in names.items(): NM.setdefault(c,n)
# ---------- write data files
def meta(tabla,ind,unidad,derivado=None,anios=None):
    m={'fuente':'INE, Atlas de distribución de renta de los hogares (ADRH)','tabla':tabla,'indicador':ind,'unidad':unidad,'niveles':None,'anios':anios,'consulta':CONSULTA,'fichero_origen':None}
    if derivado: m['derivado']=derivado
    return m
LAB={'rnp':'Renta neta media por persona','rnh':'Renta neta media por hogar','ruc':'Media de la renta por unidad de consumo','mduc':'Mediana de la renta por unidad de consumo','rbp':'Renta bruta media por persona','rbh':'Renta bruta media por hogar'}
for k,lab in LAB.items():
    m=meta('30842',lab,'euros',anios=YEARS); m['niveles']=['municipio','distrito','seccion']; m['fichero_origen']='30842.json (DATOS_TABLA/30842?tip=AM), aportado por el usuario'
    if k=='rbp': m['aviso_unidad']='El fichero del INE rotula esta serie como Porcentaje en sus 731 series; los valores son euros.'
    json.dump({'procedencia':m,'anios':YEARS,'valores':R[k]},open(OUT+f'datos/{k}.json','w'),separators=(',',':'),ensure_ascii=False)
for k,(ind,uni,der) in {'pob':('Población','personas','Suma de las secciones en distrito, municipio y provincia'),'ext':('Población extranjera','porcentaje','100 menos «Porcentaje de población española» (30850) en cada sección; en niveles superiores, media de las secciones ponderada por su población'),'den':('Densidad de población','habitantes por km²','Población (30850) dividida entre la superficie calculada sobre el seccionado de 2026 (ETRS89-LAEA, EPSG:3035)')}.items():
    m=meta('30850',ind,uni,derivado=der,anios=[2024]); m['niveles']=list(DEM[k]); m['fichero_origen']='datos.json de la página publicada (sección, 2024)'
    json.dump({'procedencia':m,'anios':[2024],'valores':{lv:{c:[v] for c,v in d.items()} for lv,d in DEM[k].items()}},open(OUT+f'datos/{k}.json','w'),separators=(',',':'),ensure_ascii=False)
json.dump(NM,open(OUT+'datos/nombres.json','w'),separators=(',',':'),ensure_ascii=False)
# coverage per indicator/level/year against drawn units (or listed units without geometry)
cov={}
for k in list(LAB)+['pob','ext','den']:
    src=R[k] if k in LAB else {lv:{c:[v] for c,v in d.items()} for lv,d in DEM[k].items()}
    ys=YEARS if k in LAB else [2024]
    for lv,d in src.items():
        for i,y in enumerate(ys):
            gy=(2026 if lv in ('municipio','provincia') else GEOFOR.get(y))
            if lv=='provincia': gy=None
            n=collections.Counter(r[i][1] for c,r in d.items() if (gy is None or c in GEO[(lv,gy)]))
            base=len(GEO[(lv,gy)]) if gy else sum(n.values())
            cov[f'{k}|{lv}|{y}']={'dibujadas' if gy else 'listadas':base,**n}
json.dump({'union':union,'cobertura':cov},open(OUT+'datos/comprobaciones.json','w'),ensure_ascii=False,indent=0)
json.dump(rep,open('/home/user/build/informe.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(rep,ensure_ascii=False,indent=1)[:6000])

# ---------- COMARCA (Junta 2003; Balanegra -> Poniente Almeriense, supuesto declarado)
import openpyxl
wb=openpyxl.load_workbook('/mnt/project-files/atlas-menu/fuentes/Agrupaciones_territoriales_Almeria.xlsx',data_only=True)
mc={}
for r in wb['Municipios'].iter_rows(min_row=2,values_only=True):
    if r[0]: mc[str(r[0]).zfill(5)]=r[2]
assert mc['04904']=='No figura en la fuente'; mc['04904']='Poniente Almeriense'
coms=sorted(set(mc.values())); CC={n:f'C{i+1:02d}' for i,n in enumerate(coms)}
mun26=GEO[('municipio',2026)]; assert set(mc)==set(mun26)
feats=[]
for n in coms:
    g=unary_union([mun26[m][0] for m in mc if mc[m]==n]); rp=g.representative_point(); AREA[('comarca',2026,CC[n])]=km2(g)
    feats.append({'type':'Feature','properties':{'c':CC[n],'n':n,'lx':round(rp.x,4),'ly':round(rp.y,4)},'geometry':mapping(simp(g))})
json.dump({'type':'FeatureCollection','procedencia':{'fuente':'Union de municipios (seccionado INE 2026) segun Orden de 14/03/2003, BOJA 59 (comarcas de Andalucia); Balanegra (04904, segregado de Berja en 2015) asignado a Poniente Almeriense','consulta':CONSULTA,'mencion':'Seccionado cedido por el Instituto Nacional de Estadística'},'features':feats},open(OUT+'geo/comarca_lim2026.json','w'),separators=(',',':'),ensure_ascii=False)
for n,c in CC.items(): NM[c]=n
json.dump(NM,open(OUT+'datos/nombres.json','w'),separators=(',',':'),ensure_ascii=False)
# demografia
pm={m:DEM['pob']['municipio'][m] for m in mc}; em=DEM['ext']['municipio']
for k in ('pob','ext','den'):
    f=OUT+f'datos/{k}.json'; d=json.load(open(f)); d['valores']['comarca']={}
    for n,c in CC.items():
        ms=[m for m in mc if mc[m]==n]; pob=sum(pm[m][0] for m in ms)
        if k=='pob': v=[pob,'dato']
        elif k=='ext': v=[round(sum(pm[m][0]*em[m][0] for m in ms)/pob,1),'dato']
        else: v=[round(pob/AREA[('comarca',2026,c)],1),'dato']
        d['valores']['comarca'][c]=[v]
    d['procedencia']['niveles']=list(d['valores'])
    json.dump(d,open(f,'w'),separators=(',',':'),ensure_ascii=False)
# renta por persona 2024, ponderada por poblacion 2024 (30850)
ctl={}
for k in ('rnp','rbp'):
    f=OUT+f'datos/{k}.json'; d=json.load(open(f)); i=YEARS.index(2024); d['valores']['comarca']={}
    for n,c in CC.items():
        ms=[m for m in mc if mc[m]==n]; rs=[d['valores']['municipio'].get(m,[[None,'sin_dato']]*10)[i] for m in ms]
        row=[[None,'sin_dato'] for _ in YEARS]
        if all(r[1]=='dato' for r in rs):
            row[i]=[round(sum(r[0]*pm[m][0] for r,m in zip(rs,ms))/sum(pm[m][0] for m in ms)),'dato']
        else: ctl[(k,n)]=[(m,r[1]) for r,m in zip(rs,ms) if r[1]!='dato']
        d['valores']['comarca'][c]=row
    d['procedencia']['niveles']=list(d['valores']); d['procedencia']['comarca']='Solo 2024: media de los municipios ponderada por su poblacion de 2024 (30850). Comarca sin dato si algun municipio no tiene dato.'
    json.dump(d,open(f,'w'),separators=(',',':'),ensure_ascii=False)
print('comarcas',{n:(c,sum(1 for m in mc if mc[m]==n)) for n,c in CC.items()}); print('sin renta',ctl)
print('pob comarcas',sum(json.load(open(OUT+'datos/pob.json'))['valores']['comarca'][c][0][0] for c in CC.values()))
