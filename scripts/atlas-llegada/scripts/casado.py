import json,collections,sys
S=sys.argv[1]; SRC=sys.argv[2]
g=json.load(open(f'{S}/geo/seccion_anual.json'));feat=g['features']
G={y:set(feat[i]['properties']['c'] for i in a['f']) for y,a in g['anios'].items()}
g26=json.load(open(f'{S}/geo/seccion_2026.json')); G['2026']=set(f['properties']['c'] for f in g26['features'])
R=collections.defaultdict(lambda: collections.defaultdict(dict))
for x in json.load(open(SRC)):
  md={mm['T3_Variable']:mm for mm in x['MetaData']}
  geo=md.get('Secciones') or md.get('Municipios') or md.get('Provincias')
  k=(md['Sexo']['Nombre'],md['Año de llegada a España']['Nombre'])
  for o in x['Data']:
    assert k not in R[geo['Codigo']][o['Anyo']]
    R[geo['Codigo']][o['Anyo']][k]=o['Valor']
cp=json.load(open(f'{S}/datos/cpob.json')); YC=cp['anios']
T=lambda c,y: sum(R[c][y].values())
out=[]
for y in [2021,2022,2023,2024,2025]:
  i=YC.index(y); Sx={c for c in R if len(c)==10 and R[c].get(y)}
  inc=sorted(c for c in Sx if len(R[c][y])!=10)
  gy='2026' if y==2025 else str(y)
  cps={c:v[i][0] for c,v in cp['valores']['seccion'].items() if v[i][1]=='dato'}
  dif=sorted(c for c in Sx if c not in cps or abs(T(c,y)-cps[c])>0.5)
  mun={c for c in R if len(c)==5 and R[c].get(y)}
  mdif=sorted(mm for mm in mun if abs(sum(T(c,y) for c in Sx if c[:5]==mm)-T(mm,y))>0.5)
  mcp=sorted(mm for mm in mun if abs(T(mm,y)-cp['valores']['municipio'][mm][i][0])>0.5)
  r=dict(anio=y,seccionado=int(gy),secciones_dato=len(Sx),secciones_geo=len(G[gy]),casadas=len(Sx&G[gy]),solo_dato=sorted(Sx-G[gy]),solo_geo=sorted(G[gy]-Sx),
    series_incompletas=inc,total_distinto_cpob=dif,solo_cpob=sorted(set(cps)-Sx),municipios=len(mun),municipio_distinto_suma_secciones=mdif,municipio_distinto_cpob=mcp,
    provincia=T('04',y),provincia_cpob=cp['valores']['provincia']['04'][i][0],suma_municipios=sum(T(mm,y) for mm in mun),
    despues2020=sum(v for c in Sx for k,v in R[c][y].items() if k[1]=='Después de 2020'), ceros_despues2020_secc=sum(1 for c in Sx if R[c][y][('Hombres','Después de 2020')]+R[c][y][('Mujeres','Después de 2020')]==0))
  out.append(r); print({k:(v if not isinstance(v,list) or len(v)<8 else f'{len(v)} p.ej. {v[:5]}') for k,v in r.items()})
json.dump(out,open(sys.argv[3],'w'),ensure_ascii=False,indent=1)
