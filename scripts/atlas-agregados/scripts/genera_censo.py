"""Agregados propios de porcentajes del Censo/IECA que solo llegaban a comarca y provincia.
Control: reproduce comarca y provincia publicadas; plantilla de validez por seccionado: cext (mismo Censo, mismos años)."""
import sys,json,copy,collections,re
sys.path.insert(0,'/home/user/scripts')
from motor import *
OUT=sys.argv[1]; FS=sys.argv[2:]
cpob=L('cpob'); T=L('cext'); YP=cpob['anios']
REGLA='regla 4: cotas y ocultos fuera'
def calc(D,l,c,i,y):
  ip=YP.index(y)
  secs=[s for s,r in cpob['valores']['seccion'].items() if r[ip][1]!='sin_dato']
  mm=miembros(l,c,secs)
  if mm is None: return [None,'sin_dato'],{'miembros':None,'excluidos':[],'pob_cubierta_pct':None,'estado':'sin_dato','regla':REGLA,'motivo':'secciones sin asignar en el seccionado del año'}
  vals=[cel(D,ml,mc,i) for ml,mc,w in mm]; ww=[cel(cpob,ml,mc,ip) for ml,mc,w in mm]
  v,cov=media4(vals,[(p[0] or 0)*w for p,(ml,mc,w) in zip(ww,mm)],[p[1]=='dato' for p in ww])
  exc=[mc for (ml,mc,w),(vv,s),p in zip(mm,vals,ww) if vv is None or s!='dato' or p[1]!='dato']
  r=[round(v,1),'dato'] if v is not None else [None,'sin_dato']
  return r,{'miembros':len(mm),'excluidos':exc,'pob_cubierta_pct':cov,'estado':r[1],'regla':REGLA}
inf={}
for k in FS:
  D=L(k); Y=D['anios']; N=copy.deepcopy(D); N.setdefault('cobertura_agregado',{})
  # control sobre lo publicado
  ctl=collections.Counter()
  for l in ('comarca','provincia'):
    for c,row in D['valores'].get(l,{}).items():
      for i,y in enumerate(Y):
        if row[i][1] not in ('dato','sin_dato'): continue
        r,_=calc(D,l,c,i,y); ctl['igual' if r[:2]==row[i][:2] else 'distinta']+=1
  cnt=collections.Counter()
  for l in PROP:
    if l in D['valores']: continue
    N['valores'][l]={}; N['cobertura_agregado'][l]={}
    for c in unidades_nivel(l):
      row=[];cob={}
      for i,y in enumerate(Y):
        it=T['anios'].index(y); tr=T['valores'][l][c][it]
        if tr[1]=='no_procede' and not re.match('menos de',str(tr[2] if len(tr)>2 else '')): row.append(list(tr)); cnt['no_procede']+=1; continue
        r,cb=calc(D,l,c,i,y); row.append(r); cob[str(y)]=cb; cnt[r[1]]+=1
      N['valores'][l][c]=row; N['cobertura_agregado'][l][c]=cob
  p=N['procedencia']; p['niveles']=list(dict.fromkeys(p.get('niveles',[])+[l for l in PROP if l in N['valores']]))
  p['agregado']=('Agregado propio: media de los municipios (o de las secciones, en las unidades que parten un municipio) ponderada por la población del Censo del mismo año (tabla 69106). '
                 'Cotas y ocultos fuera (regla 4), con la población cubierta declarada (mínimo 95 %). Comarca y provincia, como ya se publicaban; el resto de ámbitos, atlas-agregados/scripts/genera_censo.py.')
  json.dump(N,open(f'{OUT}/datos/{k}.json','w'),ensure_ascii=False,separators=(',',':'))
  inf[k]={'control_comarca_provincia':dict(ctl),'celdas_nuevas':dict(cnt)}
  print(k,dict(ctl),dict(cnt))
json.dump(inf,open(f'{OUT}/informe_censo.json','w'),ensure_ascii=False,indent=1)
