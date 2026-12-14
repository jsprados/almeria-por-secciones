import json, collections, openpyxl, sys
sys.argv=['x']; exec(open('/home/user/sid/load30850.py').read().split("if __name__")[0])
PF='/mnt/project-files/'; OUT='/home/user/sid/out/'; CONS='2026-12-06'
V,warn=load()
UU=json.load(open(OUT+'datos/unidades.json')); U=UU['unidades']
MUN=[c for c,u in U.items() if u['l']=='municipio']; COM=[c for c,u in U.items() if u['l']=='comarca']; ARC=[c for c,u in U.items() if u['l']=='arciprestazgo']
rep={'etiquetas_unidad_erroneas':{f'{k[0]}|{k[1]}':n for k,n in warn.items()}}
# --- arciprestazgo: same assignment as build_censo
wb=openpyxl.load_workbook(PF+'atlas-menu/fuentes/Agrupaciones_territoriales_Almeria.xlsx',data_only=True)
arc_m={}; split={}
for r in wb['Municipios'].iter_rows(min_row=2,values_only=True):
    if not r[0]: continue
    m=str(r[0]).zfill(5)
    if '|' in r[5]: split[m]=r[5]
    else: arc_m[m]=r[5]
ent={str(r[0]):r[5] for r in wb['Secciones'].iter_rows(min_row=2,values_only=True) if r[0]}
CAMPO={'Cabo De Gata','Costacabana','Cuevas De Los Medinas','Alquian (El)','Cañada De San Urbano (La)','Llanos De La Cañada (Los)','Retamar'}
CIUDAD='Almería ciudad (Virgen del Mar y Mártir Diego Ventaja)'
def arc_sec(c):
    m=c[:5]; e=ent.get(c)
    if e is None: return None
    if m=='04013': return 'Campo de Níjar' if e in CAMPO else CIUDAD
    if m=='04035': return 'Los Vélez/Huércal-Overa' if e=='Guazamara' else 'Vera'
    if m=='04060': return 'Vera' if e.startswith('Lucainena') else 'Campo de Níjar'
    if m=='04089': return 'Río Almanzora' if e=='Taberno' else 'Los Vélez/Huércal-Overa'
    if m=='04902': return 'Roquetas de Mar' if e=='San Agustín' else 'El Ejido-Alpujarra'
AC={u['n']:c for c,u in U.items() if u['l']=='arciprestazgo'}
AC['Virgen del Mar (Almería Oeste)']=AC['Mártir Diego Ventaja (Almería Este)']=AC[CIUDAD]
assert set(arc_m.values())|{x for v in split.values() for x in v.split(' | ')}<=set(AC), 'nombres de arciprestazgo'
# --- per-year membership
def members(y):
    i=Y10.index(y); G=collections.defaultdict(list); bad=collections.defaultdict(list)
    for m in MUN:
        G[('comarca',U[m]['k'])].append(('municipio',m)); G[('provincia','04')].append(('municipio',m))
        if m in arc_m: G[('arciprestazgo',AC[arc_m[m]])].append(('municipio',m))
    for s,row in V['pob']['seccion'].items():
        if s[:5] in split and row[i][1]!='sin_dato':
            a=arc_sec(s)
            if a is None:
                for x in split[s[:5]].split(' | '): bad[AC[x]].append(s)
                if s[:5]=='04013': bad[AC[CIUDAD]].append(s); bad[AC['Campo de Níjar']].append(s)
            else: G[('arciprestazgo',AC[a])].append(('seccion',s))
    return G,bad
cell=lambda k,l,c,i: (V[k][l].get(c) or [[None,'sin_dato']]*10)[i]
def hog(l,c,i):
    p=cell('pob',l,c,i); t=cell('thog',l,c,i)
    return p[0]/t[0] if p[0] is not None and t[0] else None
def agg_sum(vals):  # regla 4 (Juanse, 2026-12-08): un recuento solo se publica si todas sus unidades son dato
    if all(s == 'dato' for v, s, *_ in vals): return [sum(v for v, s, *_ in vals), 'dato'], 100.0
    return [None, 'sin_dato'], None
def agg_mean(vals, ws, wok=None):  # regla 4: entra una unidad solo si su valor y su ponderador son dato; cobertura sobre el ponderador conocido de todas; < 95 % sin valor
    if wok is None: wok = [True] * len(ws)
    inc = [(v, w) for (v, s, *_), w, ok in zip(vals, ws, wok) if v is not None and s == 'dato' and w and ok]
    wt = sum(w for w in ws if w); wi = sum(w for v, w in inc)
    if not inc or not wt: return [None, 'sin_dato'], 0
    cov = 100 * wi / wt
    if cov < 95: return [None, 'sin_dato'], round(cov, 2)
    return [sum(v * w for v, w in inc) / wi, 'dato'], round(cov, 2)
pesa_ok=lambda k,l,c,i: cell('pob',l,c,i)[1]=='dato' and (WGT[k]=='p' or cell('thog',l,c,i)[1]=='dato')  # regla 4
RND={'pob':0,'edad':1,'m18':1,'m65a':1,'thog':2,'unip':1,'esp':1,'rnp':0,'rbp':0,'rnh':0,'rbh':0}
WGT={'edad':'p','m18':'p','m65a':'p','esp':'p','thog':'h','unip':'h','rnp':'p','rbp':'p','rnh':'h','rbh':'h'}
R={}
for k in ('rnp','rbp','rnh','rbh'):
    d=json.load(open(OUT+f'datos/{k}.json')); assert d['anios']==Y10
    V[k]={l:d['valores'][l] for l in ('seccion','distrito','municipio')}; R[k]=d
AGG={k:{l:{} for l in ('comarca','provincia','arciprestazgo')} for k in RND}; COV={k:{} for k in RND}
arc_sin={}
for i,y in enumerate(Y10):
    G,bad=members(y); arc_sin[y]={a:len(v) for a,v in bad.items()}
    for (l,c),mm in G.items():
        for k in RND:
            vals=[cell(k,ml,mc,i) for ml,mc in mm]
            ws=None
            if k=='pob': r,cov=agg_sum(vals)
            else:
                ws=[(cell('pob',ml,mc,i)[0] if WGT[k]=='p' else hog(ml,mc,i)) for ml,mc in mm]
                r,cov=agg_mean(vals,ws,[pesa_ok(k,ml,mc,i) for ml,mc in mm])
            if l=='arciprestazgo' and c in bad: r,cov=[None,'sin_dato'],None
            if r[0] is not None: r=[round(r[0],RND[k]) if RND[k] else int(round(r[0])),r[1]]
            AGG[k][l].setdefault(c,[None]*10)[i]=r
            excl=[mc for (ml,mc),v in zip(mm,vals) if v[0] is None or v[1]!='dato']
            if excl or (ws and not all(ws)) or (cov is not None and cov<100) or r[1]!='dato': COV[k].setdefault(l,{}).setdefault(c,{})[y]={'miembros':len(mm),'excluidos':excl,'pob_cubierta_pct':cov,'estado':r[1],**({'sin_poblacion_conocida':[mc for (ml,mc),w in zip(mm,ws) if not w]} if ws and not all(ws) else {})}
rep['arciprestazgo_secciones_sin_asignar']={y:v for y,v in arc_sin.items() if v}
# --- control: sums
rep['control_pob']={y:{'municipios':sum(r[i][0] for r in V['pob']['municipio'].values() if r[i][0] is not None),'provincia':AGG['pob']['provincia']['04'][i],
  'comarcas':sum(AGG['pob']['comarca'][c][i][0] or 0 for c in COM),'arciprestazgos':sum(AGG['pob']['arciprestazgo'][c][i][0] or 0 for c in ARC)} for i,y in enumerate(Y10)}
# --- areas: seccion/distrito only where the geometry year matches (ADRH t -> seccionado t+1)
import numpy as np, shapely, pyproj
from shapely.geometry import shape; from shapely.ops import unary_union
tr=pyproj.Transformer.from_crs(4326,3035,always_xy=True)
km2=lambda g: shapely.transform(g,lambda c: np.column_stack(tr.transform(c[:,0],c[:,1]))).area/1e6
AR={}
for gy,fn,dy in ((2024,'secciones_almeria_2024.geojson',2023),(2026,'secciones_almeria_2026.geojson',2024)):
    G={f['properties']['CUSEC']:shape(f['geometry']) for f in json.load(open(PF+fn))['features'] if f['properties']['CSEC']!='000'}
    byd=collections.defaultdict(list)
    for c,g in G.items(): AR[('seccion',dy,c)]=km2(g); byd[c[:7]].append(g)
    for d_,gs in byd.items(): AR[('distrito',dy,d_)]=km2(unary_union(gs))
    for l in ('seccion','distrito'):
        dc={c for c,r in V['pob'][l].items() if r[Y10.index(dy)][1]!='sin_dato'}; gc={c for (ll,yy,c) in AR if ll==l and yy==dy}
        rep.setdefault('union',{})[f'{l}_{dy}_seccionado{gy}']={'datos':len(dc),'geometria':len(gc),'casadas':len(dc&gc),'solo_datos':sorted(dc-gc),'solo_geometria':sorted(gc-dc),'ratio':round(100*len(dc&gc)/len(gc),2)}
# --- write
PROC=lambda ind,uni,extra: {'fuente':'INE, Atlas de distribución de renta de los hogares (ADRH)','tabla':'30850','indicador':ind,'unidad':uni,'anios':Y10,'consulta':CONS,
  'fichero_origen':'30850.json (DATOS_TABLA/30850?tip=AM), aportado por el usuario el 2026-12-06',**extra,
  'agregados':'Comarca, provincia y arciprestazgo (municipios enteros más las secciones de los municipios repartidos, asignadas por su entidad singular principal): recuentos sumados; porcentajes y medias ponderados por población (tamaño del hogar y % de hogares unipersonales, por número de hogares = población / tamaño medio del hogar). Ocultos y cotas fuera (regla 4), con la población cubierta declarada (mínimo 95 %); un recuento con alguna unidad en cota u oculto queda sin dato.'}
FLIP={'cota_inferior':'cota_superior','cota_superior':'cota_inferior'}
def rows(k,l):
    src=V[k][l] if l in ('seccion','distrito','municipio') else AGG[k][l]
    return {c:[list(x) for x in r] for c,r in src.items() if c in U or l in ('seccion','distrito','municipio')}
def write(name,ind,uni,valfn,extra={}):
    vals={}
    for l in ('seccion','distrito','municipio','comarca','provincia','arciprestazgo'): vals[l]=valfn(l)
    d={'procedencia':{**PROC(ind,uni,extra),'niveles':list(vals)},'anios':Y10,'valores':vals}
    if name in COVK: d['cobertura_agregado']=COV[COVK[name]]
    json.dump(d,open(OUT+f'datos/{name}.json','w'),separators=(',',':'),ensure_ascii=False)
COVK={'pob':'pob','edad':'edad','m18':'m18','m65a':'m65a','thog':'thog','unip':'unip','ext':'esp','den':'pob'}
write('pob','Población','personas',lambda l: rows('pob',l))
write('edad','Edad media de la población','años',lambda l: rows('edad',l))
write('m18','Población menor de 18 años','porcentaje',lambda l: rows('m18',l))
write('m65a','Población de 65 y más años','porcentaje',lambda l: rows('m65a',l))
write('thog','Tamaño medio del hogar','personas por hogar',lambda l: rows('thog',l))
write('unip','Hogares unipersonales','porcentaje de hogares',lambda l: rows('unip',l))
def extrows(l):
    return {c:[[round(100-v,1),FLIP.get(s,s)] if v is not None else [None,s] for v,s in r] for c,r in rows('esp',l).items()}
write('ext','Población extranjera','porcentaje',extrows,{'derivado':'100 menos «Porcentaje de población española»; una cota se invierte de sentido'})
def denrows(l):
    out={}
    for c,r in rows('pob',l).items():
        rr=[]
        for i,(v,s) in enumerate(r):
            a=AR.get((l,Y10[i],c)) if l in ('seccion','distrito') else (U[c]['km2'] if c in U else None)
            rr.append([round(v/a,1),s] if v is not None and a else [None,'sin_dato' if v is not None else s])
        out[c]=rr
    return out
write('den','Densidad de población','habitantes por km²',denrows,{'derivado':'Población entre la superficie (EPSG:3035). Secciones y distritos: solo 2023 y 2024, con el seccionado que casa (2024 y 2026). Municipio y superiores: superficie del límite de 2026 para todos los años.'})
for k in ('rnp','rbp','rnh','rbh'):
    d=R[k]
    for l in ('comarca','provincia','arciprestazgo'): d['valores'][l]=AGG[k][l]
    d['cobertura_agregado']=COV[k]
    d['procedencia']['niveles']=list(d['valores'])
    for x in ('agregado','agregado_arciprestazgo'): d['procedencia'].pop(x,None)
    d['procedencia']['agregado']=('Comarca, provincia y arciprestazgo, 2015 a 2024: media de los municipios (o de las secciones de los municipios repartidos entre arciprestazgos) ponderada por '+('la población' if WGT[k]=='p' else 'el número de hogares (población / tamaño medio del hogar)')+' del mismo año (tabla 30850). Ocultos y cotas fuera (regla 4), con la población cubierta declarada (mínimo 95 %).')
    json.dump(d,open(OUT+f'datos/{k}.json','w'),separators=(',',':'),ensure_ascii=False)
# coverage per indicator/level/year
cv={}
for k in ('pob','edad','m18','m65a','thog','unip','ext','den','rnp','rbp','rnh','rbh'):
    d=json.load(open(OUT+f'datos/{k}.json'))
    for l,vv in d['valores'].items():
        cv.setdefault(k,{})[l]={y:sum(1 for r in vv.values() if r[i][0] is not None) for i,y in enumerate(Y10)}
rep['unidades_con_valor']=cv
rep['agregados_no_dato']={k:{l:{c:{y:v['estado']+(f" {v['pob_cubierta_pct']}%" if v['pob_cubierta_pct'] is not None else '') for y,v in yy.items() if v['estado']!='dato'} for c,yy in ll.items()} for l,ll in COV[k].items()} for k in ('pob','edad','thog','rnp','rnh')}
json.dump(rep,open('/home/user/sid/informe_30850.json','w'),ensure_ascii=False,indent=1)
print(json.dumps({k:rep[k] for k in ('etiquetas_unidad_erroneas','arciprestazgo_secciones_sin_asignar','control_pob','union')},ensure_ascii=False))
