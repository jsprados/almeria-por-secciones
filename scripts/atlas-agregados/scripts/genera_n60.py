"""n60e y n60x son el mismo dato que xr60Tesp y xr60Text (comprobado: 0 diferencias en municipio, distrito y sección con valor):
sus agregados propios se copian de los cruces. bpn = n60x - n60e en cada ámbito propio, solo si los dos son dato."""
import json,sys,copy
sys.path.insert(0,'/home/user/scripts')
from motor import *
OUT=sys.argv[1]
N2=lambda k: json.load(open(f'{OUT}/datos/{k}.json'))
for a,b in (('n60e','xr60Tesp'),('n60x','xr60Text')):
  D=L(a); X=N2(b); N=copy.deepcopy(D)
  for l in ('seccion','distrito','municipio'):
    for c,r in D['valores'][l].items():
      x=X['valores'][l].get(c)
      assert (x is None and r[0][1]=='sin_dato') or x[0][:2]==r[0][:2],(a,l,c)
  for l in PROP: N['valores'][l]=X['valores'][l]
  N['cobertura_agregado']=X['cobertura_agregado']
  N['procedencia']['niveles']=X['procedencia']['niveles']; N['procedencia']['agregado']=X['procedencia']['agregado'].replace('Control:','Copiado de '+b+'.json, que es el mismo dato. Control:')
  json.dump(N,open(f'{OUT}/datos/{a}.json','w'),ensure_ascii=False,separators=(',',':'))
E=N2('n60e');Xx=N2('n60x');B=L('bpn');N=copy.deepcopy(B);n=0
for l in PROP:
  N['valores'][l]={}
  for c in E['valores'][l]:
    e=E['valores'][l][c][0];x=Xx['valores'][l][c][0]
    if e[1]=='dato' and x[1]=='dato': N['valores'][l][c]=[[round(x[0]-e[0],1),'dato']];n+=1
    elif 'no_procede' in (e[1],x[1]): N['valores'][l][c]=[list(e if e[1]=='no_procede' else x)]
    else: N['valores'][l][c]=[[None,'sin_dato']]
p=N['procedencia'];p['niveles']=p['niveles']+PROP
p['derivado']=p['derivado'].replace('No se agrega: el umbral relativo no se agrega.','En los ámbitos propios, diferencia de los dos agregados propios (n60x menos n60e), solo si los dos tienen valor.')
json.dump(N,open(f'{OUT}/datos/bpn.json','w'),ensure_ascii=False,separators=(',',':'))
print('bpn celdas propias con valor',n)
