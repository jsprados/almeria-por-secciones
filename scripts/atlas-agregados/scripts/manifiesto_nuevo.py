"""Actualiza datos/manifiesto.json para los ficheros regenerados: agregado_propio (años con algún valor en ámbitos propios),
periodos_sin_valor (por ámbito, años sin ningún valor) y el agregado_propio de cada tabla en fuentes.*.tablas."""
import json,os,sys
sys.path.insert(0,'/home/user/scripts')
from motor import PROP
B='/home/user/w/base/datos/';N='/home/user/w/nuevo/datos/'
M=json.load(open(B+'manifiesto.json'))
chg=sorted(f[:-5] for f in os.listdir(N) if f.endswith('.json') and f!='manifiesto.json')
for k in chg:
  D=json.load(open(N+k+'.json')); Y=D['anios']; F=M['ficheros'][k]
  ay=[y for i,y in enumerate(Y) if any(r[i][1]=='dato' for l in PROP if l in D['valores'] for r in D['valores'][l].values())]
  F['agregado_propio']=ay
  psv={l:[str(y) for i,y in enumerate(Y) if not any(r[i][1]=='dato' for r in D['valores'][l].values())] for l in PROP if l in D['valores']}
  psv={l:v for l,v in psv.items() if v}
  if psv: F['periodos_sin_valor']=psv
  else: F.pop('periodos_sin_valor',None)
for fu in M['fuentes'].values():
  for t in fu.get('tablas',[]):
    t['agregado_propio']=sorted({y for f in t['ficheros'] if f in M['ficheros'] for y in M['ficheros'][f].get('agregado_propio',[])})
M['pagina']['agregados_ampliados']={'fecha':'2026-12-14','script':'atlas-agregados/scripts/','ficheros':chg}
json.dump(M,open(N+'manifiesto.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(chg),'ficheros;',{k:M['ficheros'][k].get('periodos_sin_valor') for k in ['u5','xr60Text','cidm','bpn']})
