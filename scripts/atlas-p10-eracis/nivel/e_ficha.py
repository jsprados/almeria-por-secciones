# ERACIS (copia de atlas-auditoria2/scripts/p6p10/build_ficha.py con la ruta como argumento). P6: extracto para la ficha. Copia literal de las celdas del último periodo que muestra la ficha; no calcula nada.
import json,sys,hashlib
D=sys.argv[2].rstrip('/')+'/'
need=json.load(open(sys.argv[1]))['need']
out={'procedencia':{'contenido':'Extracto de los ficheros de datos para la pestaña Ficha: las celdas (valor, estado y nota) del periodo que la ficha muestra en cada nivel, copiadas sin cambios. No es una fuente nueva: cada fichero conserva su procedencia y sus notas.','derivado':'copia literal; se comprueba celda a celda contra el fichero completo (scripts/build_ficha.py)','ficheros':{}},'ficheros':{}}
for f,ys in sorted(need.items()):
  F=json.load(open(D+f+'.json'));ids=[str(p['id']) for p in F['periodos']] if 'periodos' in F else [str(a) for a in F['anios']]
  ix=[ids.index(y) for y in ys]
  val={lv:{c:[a[i] if i<len(a) else None for i in ix] for c,a in v.items()} for lv,v in F['valores'].items()}
  ca=F.get('cobertura_agregado');cat=None
  if ca:
    cat={}
    for k,v in ca.items():
      if isinstance(v,dict) and v and all(isinstance(x,dict) for x in v.values()) and any(any(y in ys for y in (x.keys())) for x in v.values() if isinstance(x,dict)):
        cat[k]={c:{y:o for y,o in x.items() if y in ys} for c,x in v.items()}
      else: cat[k]=v
  e={'ids':ys,'valores':val}
  if cat is not None:e['cobertura_agregado']=cat
  out['ficheros'][f]=e
  out['procedencia']['ficheros'][f]={'periodos':ys,'sha256_origen':hashlib.sha256(open(D+f+'.json','rb').read()).hexdigest()}
s=json.dumps(out,ensure_ascii=False,separators=(',',':'))
open(D+'ficha.json','w').write(s);print(len(s.encode()))
