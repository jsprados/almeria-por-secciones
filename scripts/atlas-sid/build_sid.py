import json, collections, openpyxl
from shapely.geometry import shape
from shapely.ops import unary_union, transform
import pyproj
PF='/mnt/project-files/'; OUT='/home/user/sid/out/'
tr=pyproj.Transformer.from_crs(4326,3035,always_xy=True).transform
km2=lambda g: transform(tr,g).area/1e6
rep={}
# --- membership from INE 2026 seccionado (unsimplified)
fs=json.load(open(PF+'secciones_almeria_2026.geojson'))['features']
sec=[f for f in fs if f['properties']['CSEC']!='000']
assert len(sec)==469
wb=openpyxl.load_workbook(PF+'atlas-menu/fuentes/Agrupaciones_territoriales_Almeria.xlsx',data_only=True)
mc={str(r[0]).zfill(5):r[2] for r in wb['Municipios'].iter_rows(min_row=2,values_only=True) if r[0]}
mc['04904']='Poniente Almeriense'   # supuesto declarado y decidido por el usuario 2026-12-05
com=json.load(open(OUT+'geo/comarca_lim2026.json')); CC={f['properties']['n']:f['properties']['c'] for f in com['features']}
NM=json.load(open(OUT+'datos/nombres.json'))
G={}; U={}
for f in sec:
    p=f['properties']; g=shape(f['geometry']); c=p['CUSEC']; m=p['CUMUN']; d=p['CUDIS']; k=CC[mc[m]]
    G[c]=g
    U[c]={'l':'seccion','n':f"{p['NMUN']} {p['CDIS']}-{p['CSEC']}",'m':m,'d':d,'k':k}
    U.setdefault(d,{'l':'distrito','n':f"{p['NMUN']}, distrito {p['CDIS']}",'m':m,'k':k,'s':[]})['s'].append(c)
    U.setdefault(m,{'l':'municipio','n':p['NMUN'],'k':k,'s':[]})['s'].append(c)
    U.setdefault(k,{'l':'comarca','n':mc[m],'s':[],'mm':set()})['s'].append(c); U[k]['mm'].add(m)
    U.setdefault('04',{'l':'provincia','n':'Provincia de Almería','s':[],'mm':set()})['s'].append(c); U['04']['mm'].add(m)
for c,u in U.items():
    geoms=[G[x] for x in u.get('s',[c])]
    u['km2']=round(km2(unary_union(geoms) if len(geoms)>1 else geoms[0]),5)
    if 's' in u: u['ns']=len(u.pop('s'))
    if 'mm' in u: u['nm']=len(u.pop('mm'))
rep['unidades']=collections.Counter(u['l'] for u in U.values())
rep['superficie_provincia_km2']=U['04']['km2']
rep['suma_superficie_municipios_km2']=round(sum(u['km2'] for u in U.values() if u['l']=='municipio'),1)
# control: densidad publicada en den.json vs pob/km2 recomputada
pob=json.load(open(OUT+'datos/pob.json'))['valores']; den=json.load(open(OUT+'datos/den.json'))['valores']
dif=[]
for lv in ('seccion','distrito','municipio','comarca','provincia'):
    for c,a in den[lv].items():
        if a[0][0] is not None: dif.append(abs(pob[lv][c][0][0]/U[c]['km2']-a[0][0])/a[0][0])
rep['densidad_max_dif_rel']=round(max(dif),5)
json.dump({'procedencia':{'fuente':'Seccionado INE 2026 (SU.VectorStatisticalUnit), sin simplificar; comarcas según Orden de 14/03/2003 (BOJA 59) con Balanegra en Poniente Almeriense','superficie':'km², ETRS89-LAEA (EPSG:3035)','consulta':'2026-12-05','mencion':'Seccionado cedido por el Instituto Nacional de Estadística'},'unidades':U},open(OUT+'datos/unidades.json','w'),ensure_ascii=False,separators=(',',':'))
# --- renta por persona agregada a comarca y provincia (2024), excluyendo cotas y ocultos, con cobertura de población
P24={c:pob['municipio'][c][0] for c in pob['municipio']}
for k in ('rnp','rbp'):
    f=OUT+f'datos/{k}.json'; d=json.load(open(f)); i=d['anios'].index(2024); cov={}
    for lv,codes in (('comarca',[c for c in U if U[c]['l']=='comarca']),('provincia',['04'])):
        d['valores'][lv]={}
        for c in codes:
            ms=[m for m in P24 if (U[m]['k']==c or c=='04')]
            ok=[m for m in ms if d['valores']['municipio'][m][i][1]=='dato' and P24[m][1]=='dato']
            pt=sum(P24[m][0] for m in ms); po=sum(P24[m][0] for m in ok)
            row=[[None,'sin_dato'] for _ in d['anios']]
            row[i]=[round(sum(d['valores']['municipio'][m][i][0]*P24[m][0] for m in ok)/po),'dato']
            d['valores'][lv][c]=row
            cov[c]={'municipios':len(ms),'con_dato':len(ok),'excluidos':[m for m in ms if m not in ok],'pob_cubierta_pct':round(100*po/pt,2)}
    d['procedencia']['niveles']=list(d['valores'])
    d['procedencia']['comarca']=None; d['procedencia'].pop('comarca')
    d['procedencia']['agregado']='Comarca y provincia, solo 2024: media de los valores municipales publicados ponderada por la población municipal de 2024 (tabla 30850). Los municipios con cota u oculto no entran; la cobertura de población se declara por unidad.'
    d['cobertura_agregado']=cov
    json.dump(d,open(f,'w'),ensure_ascii=False,separators=(',',':'))
    rep['agregado_'+k]={c:(d['valores'][lv][c][i][0],v['pob_cubierta_pct'],v['excluidos']) for c,v in cov.items() for lv in ['provincia' if c=='04' else 'comarca']}
print(json.dumps(rep,ensure_ascii=False,indent=1,default=str))
json.dump(rep,open('/home/user/sid/informe_sid.json','w'),ensure_ascii=False,indent=1,default=str)
