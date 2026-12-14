"""Extiende el bloque Segregación (Censo 66475) a todos los ámbitos propios, con el mismo método de build_segreg.py
(recuentos de secciones; ID y aislamiento con >=5 secciones y >=100 personas del grupo).
Pertenencia de secciones: unidades.json (seccionado 2026) y pesos de centros de la capital (P07).
Validez por año en ámbitos de la capital (zonas, barrios): la del fichero cext publicado (mismo Censo y seccionado).
Uso: python3 -I genera_segreg.py 66475.json SALIDA_DIR"""
import json,sys,collections,copy
sys.path.insert(0,'/home/user/scripts')
from motor import *
SRC,OUT=sys.argv[1:3]
Y=[2021,2022,2023,2024,2025,2026]
T=L('cext'); cpob=L('cpob')
R=collections.defaultdict(lambda: collections.defaultdict(dict))
for x in json.load(open(SRC)):
  md={m['T3_Variable']:(m['Nombre'],m.get('Codigo')) for m in x['MetaData']}
  if md['Sexo'][0]!='Total' or md['Totales de edad'][0]!='Todas las edades': continue
  nac=md['Nacionalidad'][0]
  if nac not in ('Total','Española','Marruecos','Otros países de África'): continue
  if 'Secciones' in md:
    for o in x['Data']: R[md['Secciones'][1]][nac][o['Anyo']]=o['Valor']
def secs(y): return sorted(c for c in R if R[c]['Total'].get(y) is not None)
def g(c,n,y): return R[c][n].get(y) or 0.0
GR={'Marruecos':lambda c,y:g(c,'Marruecos',y),'ext':lambda c,y:g(c,'Total',y)-g(c,'Española',y),'afr':lambda c,y:g(c,'Otros países de África',y)}
def miembros_s(l,c,y):
  """secciones del año (código, peso) o None si no se puede asignar sin prorrateo/seccionado distinto."""
  S=secs(y)
  if l=='provincia': return [(s,1.0) for s in S]
  if l in ('zonacap','barrio') or (l=='zonass' and c in CAP):
    mm=miembros(l,c,S)
    if any(s not in R or R[s]['Total'].get(y) is None for s,_ in [(m[1],m[2]) for m in mm]): return None
    return [(m[1],m[2]) for m in mm]
  if l=='arciprestazgo':
    mm=miembros(l,c,S)
    if mm is None: return None
    out=[]
    for ml,mc,w in mm:
      out+= [(s,1.0) for s in S if s[:5]==mc] if ml=='municipio' else [(mc,1.0)]
    return out
  k=CLAVE[l]; mun={m for m in MUN if U[m].get(k)==c}
  return [(s,1.0) for s in S if s[:5] in mun]
VAL={k:{} for k in ['cmar','cafr','cidm','cidx','cism']}
for l in PROP:
  for k in VAL: VAL[k][l]={}
  for c in unidades_nivel(l):
    rows={k:[] for k in VAL}
    for j,y in enumerate(Y):
      tr=T['valores'][l][c][T['anios'].index(y)]
      estruct = tr[1]=='no_procede'
      mm=None if estruct else miembros_s(l,c,y)
      if mm is None:
        x=list(tr) if estruct else [None,'sin_dato']
        for k in VAL: rows[k].append(x)
        continue
      Tt=sum(g(s,'Total',y)*w for s,w in mm)
      for k,n in (('cmar','Marruecos'),('cafr','afr')):
        rows[k].append([round(100*sum(GR[n](s,y)*w for s,w in mm)/Tt,1),'dato'] if Tt else [None,'no_calculable','población 0'])
      prorr=any(w<1 for s,w in mm)
      cs=[s for s,w in mm]
      for k,n in (('cidm','Marruecos'),('cidx','ext')):
        X=sum(GR[n](s,y) for s in cs); E=sum(g(s,'Española',y) for s in cs)
        if prorr: rows[k].append([None,'no_procede','la unidad reparte secciones entre centros por superficie; el índice necesita secciones enteras'])
        elif len(cs)<5: rows[k].append([None,'no_procede',f'{len(cs)} secciones (mínimo 5)'])
        elif X<100: rows[k].append([None,'no_procede',f'{X:.0f} personas del grupo (mínimo 100)'])
        else: rows[k].append([round(0.5*sum(abs(GR[n](s,y)/X-g(s,'Española',y)/E) for s in cs),3),'dato'])
      X=sum(g(s,'Marruecos',y) for s in cs)
      if prorr: rows['cism'].append([None,'no_procede','la unidad reparte secciones entre centros por superficie; el índice necesita secciones enteras'])
      elif len(cs)<5: rows['cism'].append([None,'no_procede',f'{len(cs)} secciones (mínimo 5)'])
      elif X<100: rows['cism'].append([None,'no_procede',f'{X:.0f} marroquíes (mínimo 100)'])
      else: rows['cism'].append([round(sum(g(s,'Marruecos',y)/X*g(s,'Marruecos',y)/g(s,'Total',y) for s in cs if g(s,'Total',y)),3),'dato'])
    for k in VAL: VAL[k][l][c]=rows[k]
# control: comarca y provincia publicadas = recalculadas
inf={}
for k in VAL:
  D=L(k); N=copy.deepcopy(D); ctl=collections.Counter(); cnt=collections.Counter()
  for l in PROP:
    if l in D['valores']:
      for c,row in D['valores'][l].items():
        for a,b in zip(row,VAL[k][l][c]): ctl['igual' if a[:2]==b[:2] else 'distinta']+=1
    else:
      N['valores'][l]=VAL[k][l]
      for r in VAL[k][l].values():
        for x in r: cnt[x[1]]+=1
  N['procedencia']['niveles']=[l for l in ['provincia','comarca','arciprestazgo','municipio','distrito','seccion','areass','zonass','zonacap','pjud','dsalud','zbs','barrio'] if l in N['valores']]
  N['procedencia']['ambitos_propios']=('Arciprestazgo, áreas y zonas de servicios sociales, zonas de la capital, partidos judiciales, distritos y zonas básicas de salud y barrios: '
     'el mismo cálculo con las secciones de cada unidad (unidades.json; centros de la capital con las cuotas de superficie de P07, solo para los porcentajes). '
     'En la capital, solo los años cuyo seccionado conserva las secciones asignadas. atlas-agregados/scripts/genera_segreg.py.')
  json.dump(N,open(f'{OUT}/datos/{k}.json','w'),ensure_ascii=False,separators=(',',':'))
  inf[k]={'control_comarca_provincia':dict(ctl),'celdas_nuevas':dict(cnt)}; print(k,dict(ctl),dict(cnt))
json.dump(inf,open(f'{OUT}/informe_segreg.json','w'),ensure_ascii=False,indent=1)
