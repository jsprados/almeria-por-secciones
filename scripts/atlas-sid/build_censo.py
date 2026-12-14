import json, collections, openpyxl, numpy as np
from shapely.geometry import shape
from shapely.ops import unary_union
import shapely, pyproj
PF='/mnt/project-files/'; OUT='/home/user/sid/out/'; CONS='2026-12-06'
tr=pyproj.Transformer.from_crs(4326,3035,always_xy=True)
def km2(g): return shapely.transform(g,lambda c: np.column_stack(tr.transform(c[:,0],c[:,1]))).area/1e6
rep={}
F={'69106':'/tmp/censo/2c89940b-69106.json','69107':'/tmp/censo/b189e236-69107.json','69109':PF+'69109.json','66475':PF+'66475.json'}
LV={'Provincias':'provincia','Municipios':'municipio','Secciones':'seccion'}
Y=[2021,2022,2023,2024,2025,2026]
def load(t):
    out=collections.defaultdict(dict)
    for s in json.load(open(F[t])):
        md=s['MetaData']; l=[m for m in md if m['T3_Variable'] in LV][0]
        dims={m['T3_Variable']:m['Nombre'] for m in md if m['T3_Variable'] not in LV and m['T3_Variable']!='Tipo de dato'}
        assert s['T3_Unidad']=='Personas'
        for x in s['Data']:
            assert x['T3_TipoDato']=='Definitivo' and x['Valor'] is not None and not x.get('Notas')
        out[(LV[l['T3_Variable']],str(l['Codigo']))][tuple(sorted(dims.items()))]={x['Anyo']:x['Valor'] for x in s['Data']}
    return out
def pick(D,key,y,**want):
    hits=[v for k,v in D[key].items() if all(dict(k).get(a)==b for a,b in want.items())]
    assert len(hits)==1,(key,want,len(hits)); return hits[0].get(y)
N=load('69106'); B=load('69107'); E=load('69109'); NAC=load('66475')
GR=[f'De {a} a {a+4} años' for a in range(0,100,5)]+['100 y más años']
NACS=sorted({dict(k)['Nacionalidad'] for v in NAC.values() for k in v} - {'Total','Española'})
rep['nacionalidades']=NACS
# base counts at published levels
C={}  # (lv,code,y) -> dict
for key in N:
    lv,c=key
    for y in Y:
        t=pick(N,key,y,Sexo='Total',Nacionalidad='Total')
        if t is None: continue
        d={'t':t,'h':pick(N,key,y,Sexo='Hombres',Nacionalidad='Total'),'m':pick(N,key,y,Sexo='Mujeres',Nacionalidad='Total'),
           'ex':pick(N,key,y,Sexo='Total',Nacionalidad='Extranjera'),'nx':pick(B,key,y,Sexo='Total',**{'Países':'Extranjero'}),
           'pir':[[pick(E,key,y,Sexo=s,**({'Grupos de edad':gname} if gname!='100 y más años' else {'Semiintervalos de edad':gname})) for gname in GR] for s in ('Hombres','Mujeres')],
           'nac':{n:pick(NAC,key,y,Sexo='Total',Nacionalidad=n) for n in NACS}}
        C[(lv,c,y)]=d
# controls on published levels
ctl={}
for y in Y:
    S=[d for (l,c,yy),d in C.items() if l=='seccion' and yy==y]; M=[d for (l,c,yy),d in C.items() if l=='municipio' and yy==y]; P=C[('provincia','04',y)]
    ctl[y]={'secciones':len(S),'suma_secciones':sum(d['t'] for d in S),'suma_municipios':sum(d['t'] for d in M),'provincia':P['t'],
            'h+m=t':all(d['h']+d['m']==d['t'] for d in S+M+[P]),'piramide=t':all(sum(map(sum,d['pir']))==d['t'] for d in S+M+[P]),
            'nac_ext_suma':all(abs(sum(d['nac'].values())-d['ex'])<1e-6 for d in S+M+[P])}
    # section->municipio sums
    bym=collections.Counter()
    for (l,c,yy),d in C.items():
        if l=='seccion' and yy==y: bym[c[:5]]+=d['t']
    ctl[y]['municipios_que_no_suman']=[m for m in bym if bym[m]!=C[('municipio',m,y)]['t']]
rep['control']=ctl
# ---------- arciprestazgo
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
    m=c[:5]
    if m in arc_m: return arc_m[m]
    e=ent.get(c)
    if e is None: return None
    if m=='04013': return 'Campo de Níjar' if e in CAMPO else CIUDAD
    if m=='04035': return 'Los Vélez/Huércal-Overa' if e=='Guazamara' else 'Vera'
    if m=='04060': return 'Vera' if e.startswith('Lucainena') else 'Campo de Níjar'
    if m=='04089': return 'Río Almanzora' if e=='Taberno' else 'Los Vélez/Huércal-Overa'
    if m=='04902': return 'Roquetas de Mar' if e=='San Agustín' else 'El Ejido-Alpujarra'
asg={c:arc_sec(c) for c in ent}
assert all(asg.values()), [c for c,v in asg.items() if not v]
ARCS=sorted(set(asg.values())); AC={n:f'A{i+1:02d}' for i,n in enumerate(ARCS)}
rep['arciprestazgos']={n:(AC[n],sum(1 for v in asg.values() if v==n)) for n in ARCS}
rep['secciones_reasignadas']={c:(ent[c],asg[c]) for c in asg if c[:5] in split and not (c[:5]=='04013' and asg[c]==CIUDAD) and not (c[:5]=='04902' and asg[c]=='El Ejido-Alpujarra')}
rep['almeria_campo_de_nijar']=sorted(c for c in asg if c[:5]=='04013' and asg[c]=='Campo de Níjar')
# geometry of arciprestazgos (2026 sections)
fs=[f for f in json.load(open(PF+'secciones_almeria_2026.geojson'))['features'] if f['properties']['CSEC']!='000']
G26={f['properties']['CUSEC']:shape(f['geometry']) for f in fs}
assert set(G26)==set(asg)
feats=[];AREA_A={}
for n in ARCS:
    g=unary_union([G26[c] for c in asg if asg[c]==n]); rp=g.representative_point(); AREA_A[AC[n]]=km2(g)
    gs=shapely.set_precision(g.simplify(0.00012,preserve_topology=True),1e-5)
    feats.append({'type':'Feature','properties':{'c':AC[n],'n':n,'lx':round(rp.x,4),'ly':round(rp.y,4)},'geometry':json.loads(shapely.to_geojson(gs))})
json.dump({'type':'FeatureCollection','procedencia':{'fuente':'Union de secciones del seccionado INE 2026 por arciprestazgo (Diocesis de Almeria, portal de transparencia). Municipios repartidos entre arciprestazgos: asignacion por la entidad singular principal de cada seccion (callejero INE); los arciprestazgos urbanos de Almeria se unen en uno porque sus limites son parroquiales','consulta':'2026-12-05','mencion':'Seccionado cedido por el Instituto Nacional de Estadística'},'features':feats},open(OUT+'geo/arciprestazgo_2026.json','w'),separators=(',',':'),ensure_ascii=False)
# ---------- areas by geometry year
fs24=[f for f in json.load(open(PF+'secciones_almeria_2024.geojson'))['features'] if f['properties']['CSEC']!='000']
G24={f['properties']['CUSEC']:shape(f['geometry']) for f in fs24}
AR={}
for gy,G in ((2024,G24),(2026,G26)):
    for c,g in G.items(): AR[('seccion',gy,c)]=km2(g)
    byd=collections.defaultdict(list)
    for c,g in G.items(): byd[c[:7]].append(g)
    for d,gs in byd.items(): AR[('distrito',gy,d)]=km2(unary_union(gs))
U=json.load(open(OUT+'datos/unidades.json'))
for c,u in U['unidades'].items():
    if u['l'] in ('municipio','comarca','provincia'): AR[(u['l'],0,c)]=u['km2']
for n,c in AC.items(): AR[('arciprestazgo',0,c)]=AREA_A[c]
GEOY={2021:None,2022:None,2023:None,2024:2024,2025:2026,2026:2026}  # censo a 1 de enero de t -> seccionado t (2025: codigos identicos a 2026)
# ---------- aggregate counts to distrito, comarca, arciprestazgo
def add(a,b):
    if a is None: return json.loads(json.dumps(b))
    for k in ('t','h','m','ex','nx'): a[k]+=b[k]
    for s in (0,1):
        for i in range(len(GR)): a['pir'][s][i]+=b['pir'][s][i]
    for n in NACS: a['nac'][n]+=b['nac'][n]
    return a
mc={}
for r in wb['Municipios'].iter_rows(min_row=2,values_only=True):
    if r[0]: mc[str(r[0]).zfill(5)]=r[2]
mc['04904']='Poniente Almeriense'
CC={u['n']:c for c,u in U['unidades'].items() if u['l']=='comarca'}
arc_cov={}
for y in Y:
    agg={}
    for (l,c,yy),d in list(C.items()):
        if yy!=y: continue
        if l=='seccion': agg[('distrito',c[:7])]=add(agg.get(('distrito',c[:7])),d)
        if l=='municipio':
            agg[('comarca',CC[mc[c]])]=add(agg.get(('comarca',CC[mc[c]])),d)
            if c in arc_m: agg[('arciprestazgo',AC[arc_m[c]])]=add(agg.get(('arciprestazgo',AC[arc_m[c]])),d)
    # split municipios via sections
    miss=collections.Counter()
    for (l,c,yy),d in list(C.items()):
        if yy==y and l=='seccion' and c[:5] in split:
            a=asg.get(c)
            if a is None: miss[c[:5]]+=1; continue
            agg[('arciprestazgo',AC[a])]=add(agg.get(('arciprestazgo',AC[a])),d)
    bad={AC[x] for m in miss for x in split[m].split(' | ') if x in AC} | ({AC[CIUDAD],AC['Campo de Níjar']} if '04013' in miss else set())
    arc_cov[y]={'secciones_sin_asignar':dict(miss),'arciprestazgos_sin_dato':sorted(bad)}
    for (l,c),d in agg.items():
        if l=='arciprestazgo' and c in bad: continue
        C[(l,c,y)]=d
rep['arciprestazgo_por_anio']=arc_cov
for y in Y:
    for l in ('comarca','arciprestazgo','distrito'):
        s=sum(d['t'] for (ll,c,yy),d in C.items() if ll==l and yy==y)
        rep.setdefault('control_agregados',{}).setdefault(y,{})[l]=s
# ---------- indicators
def ind_val(k,d,l,c,y):
    t=d['t']; p=d['pir']; j=[p[0][i]+p[1][i] for i in range(len(GR))]
    u15=sum(j[:3]); a65=sum(j[13:]); w=t-u15-a65
    if k=='cpob': return t
    if k=='cext': return round(100*d['ex']/t,1) if t else None
    if k=='cnx': return round(100*d['nx']/t,1) if t else None
    if k=='cm15': return round(100*u15/t,1) if t else None
    if k=='cm65': return round(100*a65/t,1) if t else None
    if k=='cenv': return round(100*a65/u15,1) if u15 else None
    if k=='cdep': return round(100*(u15+a65)/w,1) if w else None
    if k=='cmasc': return round(100*d['h']/d['m'],1) if d['m'] else None
    if k=='cden':
        gy=0 if l in ('municipio','comarca','provincia','arciprestazgo') else GEOY[y]
        if gy is None: return None
        a=AR.get((l,gy,c)); return round(t/a,1) if a else None
META={'cpob':('Población','personas','69106','Recuento publicado; distrito, comarca y arciprestazgo: suma.'),
 'cext':('Población de nacionalidad extranjera','porcentaje','69106','Extranjeros entre población total, por 100, calculado con los recuentos.'),
 'cnx':('Población nacida en el extranjero','porcentaje','69107','Nacidos en el extranjero entre población total, por 100.'),
 'cm15':('Población menor de 15 años','porcentaje','69109','Suma de los grupos de 0 a 14 años entre población total, por 100.'),
 'cm65':('Población de 65 y más años','porcentaje','69109','Suma de los grupos de 65 y más entre población total, por 100.'),
 'cenv':('Índice de envejecimiento','por 100 menores de 15','69109','Población de 65 y más entre población de 0 a 14 años, por 100.'),
 'cdep':('Tasa de dependencia','por 100 de 15 a 64','69109','Población de 0 a 14 y de 65 y más entre población de 15 a 64, por 100.'),
 'cmasc':('Razón de masculinidad','hombres por 100 mujeres','69106','Hombres entre mujeres, por 100.'),
 'cden':('Densidad de población','habitantes por km²','69106','Población entre superficie calculada sobre el seccionado del mismo año (EPSG:3035); sin seccionado cargado, sin dato.')}
LEVS=('provincia','comarca','arciprestazgo','municipio','distrito','seccion')
for k,(t,u,tab,der) in META.items():
    vals={l:{} for l in LEVS}
    for (l,c,y),d in C.items():
        v=ind_val(k,d,l,c,y)
        row=vals[l].setdefault(c,[[None,'sin_dato'] for _ in Y])
        if v is not None: row[Y.index(y)]=[v,'dato']
    pro={'fuente':'INE, Censo Anual de Población (CAP), resultados por secciones censales','tabla':tab,'indicador':t,'unidad':u,'niveles':list(LEVS),'anios':Y,'referencia':'1 de enero de cada año','consulta':CONS,'derivado':der,
         'agregados':'Distrito, comarca y arciprestazgo: suma de recuentos de las unidades publicadas; los porcentajes se calculan después de sumar.',
         'casado':'El dato a 1 de enero del año t casa con el seccionado del año t.'}
    json.dump({'procedencia':pro,'anios':Y,'valores':vals},open(OUT+f'datos/{k}.json','w'),separators=(',',':'),ensure_ascii=False)
# perfil: piramide y nacionalidades (todas las unidades y años)
perf={}
for (l,c,y),d in C.items():
    perf.setdefault(c,{})[y]={'p':d['pir'],'n':[d['nac'][n] for n in NACS],'t':d['t'],'e':d['ex']}
json.dump({'procedencia':{'fuente':'INE, Censo Anual de Población','tablas':{'piramide':'69109 (sexo y grupos quinquenales de edad)','nacionalidades':'66475 (sexo y nacionalidad)'},'anios':Y,'consulta':CONS},'grupos':GR,'nacionalidades':NACS,'u':perf},open(OUT+'datos/perfil.json','w'),separators=(',',':'),ensure_ascii=False)
# unidades: add arciprestazgo
UU=U['unidades']
for n,c in AC.items():
    secs=[s for s in asg if asg[s]==n]
    UU[c]={'l':'arciprestazgo','n':n,'km2':round(AREA_A[c],5),'ns':len(secs),'nm':len({s[:5] for s in secs})}
for s,a in asg.items(): UU[s]['a']=AC[a]
for d,u in UU.items():
    if u['l']=='distrito':
        aa={asg[s] for s in asg if s[:7]==d}
        if len(aa)==1: u['a']=AC[aa.pop()]
    if u['l']=='municipio' and d in arc_m: u['a']=AC[arc_m[d]]
U['procedencia']['arciprestazgo']='Diócesis de Almería, portal de transparencia (9 arciprestazgos). Los dos arciprestazgos urbanos de Almería se presentan unidos; las secciones de municipios repartidos se asignan por su entidad singular principal.'
json.dump(U,open(OUT+'datos/unidades.json','w'),ensure_ascii=False,separators=(',',':'))
# union report per year
geo24={f['properties']['c'] for f in json.load(open(OUT+'geo/seccion_2024.json'))['features']}; geo26={f['properties']['c'] for f in json.load(open(OUT+'geo/seccion_2026.json'))['features']}
un={}
for y in Y:
    s={c for (l,c,yy) in C if l=='seccion' and yy==y}; gy=GEOY[y]
    if gy: G=geo24 if gy==2024 else geo26; un[f'seccion_{y}']={'geometria':gy,'en_geometria':len(G),'con_registro':len(s),'casadas':len(G&s),'solo_datos':sorted(s-G),'solo_geometria':sorted(G-s),'ratio':round(100*len(G&s)/len(G),2)}
    else: un[f'seccion_{y}']={'geometria':None,'con_registro':len(s)}
rep['union_censo']=un
cmp=json.load(open(OUT+'datos/comprobaciones.json')); cmp['union_censo']=un; cmp['control_censo']=ctl; cmp['arciprestazgo']={'asignacion':rep['arciprestazgos'],'reasignadas':rep['secciones_reasignadas'],'por_anio':arc_cov}
json.dump(cmp,open(OUT+'datos/comprobaciones.json','w'),ensure_ascii=False)
json.dump(rep,open('/home/user/sid/informe_censo.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(rep,ensure_ascii=False,indent=1)[:7000])
