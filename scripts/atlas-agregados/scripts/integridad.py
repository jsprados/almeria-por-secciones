import json,os,collections
B='/home/user/w/base/datos/';N='/home/user/w/nuevo/datos/'
tot=collections.Counter();cambios=[]
for f in sorted(os.listdir(N)):
  if f in('manifiesto.json','ficha.json'): continue
  a=json.load(open(B+f));b=json.load(open(N+f))
  assert a['anios']==b['anios'],f
  for l,vals in a['valores'].items():
    for c,r in vals.items():
      for i,(x,y) in enumerate(zip(r,b['valores'][l][c])):
        if x is None and y is None: continue
        if x is None or y is None or x[:2]!=y[:2]:
          if x[1]=='sin_dato' and y[1]=='dato' and l not in('seccion','distrito','municipio'): tot['sin_dato→dato (nivel propio)']+=1
          else: cambios.append((f,l,c,a['anios'][i],x,y))
        else: tot['igual']+=1
  for l in b['valores']:
    if l not in a['valores']:
      for r in b['valores'][l].values():
        for y in r: tot['nivel nuevo: '+y[1]]+=1
print(dict(tot)); print('valores publicados que cambian:',len(cambios))
for c in cambios: print(' ',c)
json.dump({'recuento':dict(tot),'cambios':cambios},open('/home/user/w/nuevo/integridad.json','w'),ensure_ascii=False,indent=0)
