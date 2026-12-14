"""Motor de agregados propios (regla 4) para Almería por secciones.
Pertenencia: unidades.json (seccionado 2026) + asignacion_capital_p07.json (pesos de centros de la capital).
Validez por año/seccionado: se toma de un fichero plantilla ya publicado de la misma fuente (no_procede estructural se copia)."""
import json
B='/home/user/w/base/datos/'
P07='/mnt/project-files/atlas-p07/salida/asignacion_capital_p07.json'
L=lambda k: json.load(open(B+k+'.json'))
U=L('unidades')['unidades']; X=json.load(open(P07))
MUN=sorted(c for c,u in U.items() if u['l']=='municipio')
SEC26=sorted(c for c,u in U.items() if u['l']=='seccion')
CAP=['SZ01','SZ02','SZ03','SZ04']
CLAVE={'comarca':'k','pjud':'pj','dsalud':'ds','zbs':'zb','areass':'sa','zonass':'z','arciprestazgo':'a','zonacap':'zc','barrio':'ba'}
PROP=['comarca','provincia','arciprestazgo','areass','zonass','zonacap','pjud','dsalud','zbs','barrio']
def unidades_nivel(l): return sorted(c for c,u in U.items() if u['l']==l)
def miembros(l,c,secs_anio):
  """lista (nivel, código, peso). secs_anio: secciones con fila ese año en el fichero de pesos."""
  if l=='provincia': return [('municipio',m,1.0) for m in MUN]
  if l=='zonacap': return [('seccion',s,1.0) for s in X['zonas'][c]['secciones']]
  if l=='barrio': return [('seccion',s,1.0) for s in SEC26 if U[s].get('ba')==c]
  if l=='zonass' and c in CAP: return [('seccion',s,x['pesos'][c]) for s,x in sorted(X['secciones'].items()) if c in x['pesos']]
  if l=='arciprestazgo':
    mm=[('municipio',m,1.0) for m in MUN if U[m].get('a')==c]
    rep=[m for m in MUN if 'a' not in U[m]]
    pres=[s for s in secs_anio if s[:5] in rep]
    sin=[s for s in pres if s not in U or 'a' not in U[s]]
    if sin and c in {U[x]['a'] for x in U if U[x]['l']=='seccion' and x[:5] in {q[:5] for q in sin} and 'a' in U[x]}: return None
    return mm+[('seccion',s,1.0) for s in pres if s in U and U[s].get('a')==c]
  return [('municipio',m,1.0) for m in MUN if U[m].get(CLAVE[l])==c]
def cel(D,l,c,i):
  r=D['valores'].get(l,{}).get(c)
  if not r or i>=len(r) or r[i] is None: return [None,'sin_dato']
  return r[i][:2]
def media4(vals,ws,wok):
  inc=[(v,w) for (v,s),w,ok in zip(vals,ws,wok) if v is not None and s=='dato' and w and ok]
  wt=sum(w for w in ws if w); wi=sum(w for v,w in inc)
  if not inc or not wt: return None,0.0
  cov=100*wi/wt
  if cov<95: return None,round(cov,2)
  return sum(v*w for v,w in inc)/wi,round(cov,2)
def suma4(vals,pesos):
  if all(s=='dato' for v,s in vals): return sum(v*p for (v,s),p in zip(vals,pesos)),100.0
  return None,None
def cociente4(nums,dens,pesos_ok):
  """Proporción con denominador conocido: Σnum/Σden; unidades con cota u oculto fuera; cobertura sobre el denominador."""
  inc=[(n,d) for n,d,ok in zip(nums,dens,pesos_ok) if n is not None and d is not None and ok]
  dt=sum(d for d in dens if d is not None)
  if not inc or not dt: return None,0.0
  di=sum(d for n,d in inc); cov=100*di/dt
  if cov<95: return None,round(cov,2)
  return sum(n for n,d in inc)/di*100 if False else sum(n for n,d in inc)/di,round(cov,2)
