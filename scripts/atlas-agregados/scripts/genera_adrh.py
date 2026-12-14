"""Genera agregados propios (regla 4) para indicadores ADRH que la página no agregaba.
Uso: python3 -I genera_adrh.py SALIDA_DIR"""
import sys,json,copy,collections
sys.path.insert(0,'/home/user/scripts')
from motor import *
OUT=sys.argv[1]
pob=L('pob'); rbp=L('rbp'); plantilla=L('rnp'); M=L('manifiesto'); ext=L('ext'); m18=L('m18'); m65=L('m65a')
YP=pob['anios']
SPEC={ # fichero: (ponderador, decimales)
 'u5':('p',1),'u75':('p',1),'u10':('p',1),
 'r40':('p',1),'r50':('p',1),'r60':('p',1),'r140':('p',1),'r160':('p',1),'r200':('p',1),
 'fsal':('rb',1),'fpen':('rb',1),'fdes':('rb',1),'fopr':('rb',1),'fotr':('rb',1),
 'ruc':('p',0)}
# cruces de 2024 con el total de sexos: el ponderador es la población del grupo (30850: población por % de extranjeros, % menores de 18, % de 65 y más)
for u in ['u5','u75','u10','r40','r50','r60','r140','r160','r200']:
  for g in ['a18','a1864','a65','esp','ext']: SPEC[f'x{u}T{g}']=(g,1)
if len(sys.argv)>2: SPEC={k:v for k,v in SPEC.items() if k in sys.argv[2:]}
REGLA='regla 4: cotas y ocultos fuera'
def peso(modo,ml,mc,ip):
  p=cel(pob,ml,mc,ip)
  if modo=='p': return p[0],p[1]=='dato'
  if modo in ('esp','ext'):
    e=cel(ext,ml,mc,ip)
    if p[0] is None or e[0] is None: return None,False
    return p[0]*(e[0] if modo=='ext' else 100-e[0])/100, p[1]=='dato' and e[1]=='dato'
  if modo in ('a18','a65','a1864'):
    a=cel(m18,ml,mc,ip); b=cel(m65,ml,mc,ip)
    if p[0] is None or a[0] is None or b[0] is None: return None,False
    f={'a18':a[0],'a65':b[0],'a1864':100-a[0]-b[0]}[modo]
    return p[0]*f/100, p[1]=='dato' and a[1]=='dato' and b[1]=='dato'
  r=cel(rbp,ml,mc,ip)
  return (p[0]*r[0] if p[0] is not None and r[0] is not None else None), p[1]=='dato' and r[1]=='dato'
informe={}
for k,(modo,nd) in SPEC.items():
  D=L(k); Y=D['anios']; assert all(y in YP for y in Y),k
  N=copy.deepcopy(D); N.setdefault('cobertura_agregado',{})
  cnt=collections.Counter(); covs=[]
  for l in PROP:
    N['valores'][l]={}; N['cobertura_agregado'][l]={}
    for c in unidades_nivel(l):
      row=[];cob={}
      for i,y in enumerate(Y):
        it=YP.index(y); t=cel(plantilla,l,c,it); tr=plantilla['valores'][l][c][it]
        if t[1]=='no_procede':
          row.append(list(tr)); cnt['no_procede']+=1; continue
        ip=it
        secs=[s for s,r in pob['valores']['seccion'].items() if r[ip][1]!='sin_dato']
        mm=miembros(l,c,secs)
        if mm is None:
          row.append([None,'sin_dato']); cnt['sin_asignar']+=1
          cob[str(y)]={'miembros':None,'excluidos':[],'pob_cubierta_pct':None,'estado':'sin_dato','regla':REGLA,'motivo':'secciones sin asignar en el seccionado del año'}; continue
        vals=[cel(D,ml,mc,i) for ml,mc,w in mm]
        ww=[peso(modo,ml,mc,ip) for ml,mc,w in mm]
        v,cov=media4(vals,[(a or 0)*w for (a,ok),(ml,mc,w) in zip(ww,mm)],[ok for a,ok in ww])
        exc=[mc for (ml,mc,w),(vv,s),(a,ok) in zip(mm,vals,ww) if vv is None or s!='dato' or not ok]
        if v is None: row.append([None,'sin_dato']); cnt['sin_dato_cobertura']+=1
        else: row.append([round(v,nd) if nd else int(round(v)),'dato']); cnt['dato']+=1; covs.append(cov)
        cob[str(y)]={'miembros':len(mm),'excluidos':exc,'pob_cubierta_pct':cov,'estado':row[-1][1],'regla':REGLA}
      N['valores'][l][c]=row; N['cobertura_agregado'][l][c]=cob
  # años con al menos un agregado publicado en provincia o comarca
  ay=[y for i,y in enumerate(Y) if any(N['valores'][l][c][i][1]=='dato' for l in PROP for c in N['valores'][l])]
  p=N['procedencia']; p['niveles']=list(dict.fromkeys(p.get('niveles',[])+PROP))
  G={'esp':'española','ext':'extranjera','a18':'menor de 18 años','a65':'de 65 y más años','a1864':'de 18 a 64 años'}
  W={'p':f"la población del mismo año (tabla {M['ficheros']['pob']['tabla']})",**{g:f"la población {G[g]} del mismo año (población por el porcentaje del grupo, tabla {M['ficheros']['pob']['tabla']})" for g in G},'rb':f"la renta bruta total de cada unidad del mismo año (renta bruta media por persona, tabla 30842, por población, tabla {M['ficheros']['pob']['tabla']})"}[modo]
  p['agregado']=(f"Agregado propio ({', '.join(PROP)}), {ay[0] if len(ay)==1 else str(ay[0])+' a '+str(ay[-1])}: media de los municipios (o de las secciones, en las unidades que parten un municipio) ponderada por {W}. "
                 "Cotas y ocultos fuera (regla 4), con la población cubierta declarada (mínimo 95 %). Control: la misma fórmula aplicada a las secciones reproduce el valor que publica el INE para el municipio con la precisión del redondeo (atlas-agregados/control_municipal.json).")
  p['agregado_script']='atlas-agregados/scripts/genera_adrh.py'
  N['procedencia']=p
  json.dump(N,open(f'{OUT}/datos/{k}.json','w'),ensure_ascii=False,separators=(',',':'))
  informe[k]={'celdas':dict(cnt),'anios_con_agregado':ay,'cobertura_min':min(covs) if covs else None}
  print(k,dict(cnt),'años',ay[0] if ay else None,'-',ay[-1] if ay else None,'cob min',min(covs) if covs else None)
json.dump(informe,open(f'{OUT}/informe_adrh.json','w'),ensure_ascii=False,indent=1)
