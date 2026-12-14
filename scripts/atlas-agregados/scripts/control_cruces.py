import json,statistics,sys
B='/home/user/w/base/datos/'
L=lambda f: json.load(open(B+f+'.json'))
pob,ext,m18,m65=L('pob'),L('ext'),L('m18'),L('m65a')
print('ext indicador:',ext['procedencia']['indicador'])
ip=pob['anios'].index(2024)
def g(D,s,i):
  r=D['valores']['seccion'].get(s) or D['valores'].get('municipio',{}).get(s)
  return r[i][0] if r and r[i][1]=='dato' else None
def wt(grp,s):
  p=g(pob,s,ip);
  if p is None: return None
  if grp=='ext': e=g(ext,s,ip); return None if e is None else p*e/100
  if grp=='esp': e=g(ext,s,ip); return None if e is None else p*(100-e)/100
  a=g(m18,s,ip);b=g(m65,s,ip)
  if a is None or b is None: return None
  return {'a18':p*a/100,'a65':p*b/100,'a1864':p*(100-a-b)/100}[grp]
res={}
for f in sys.argv[1:]:
  D=L(f);i=D['anios'].index(2024);grp=f[-3:] if f.endswith(('esp','ext','a18','a65')) else 'a1864'
  if f.endswith('a18') and not f.endswith('1864'): grp='a18'
  secs=D['valores']['seccion'];bym={}
  for s in secs: bym.setdefault(s[:5],[]).append(s)
  diffs=[];alt=[]
  for m,ss in bym.items():
    vm=D['valores']['municipio'].get(m,[None]*9)[i]
    if not vm or vm[1]!='dato' or len(ss)<2: continue
    ss=[s for s in ss if pob['valores']['seccion'][s][ip][1]!='sin_dato']
    vs=[(D['valores']['seccion'][s][i],wt(grp,s),g(pob,s,ip)) for s in ss]
    if any(v[1]!='dato' or w is None for v,w,p in vs): continue
    est=sum(v[0]*w for v,w,p in vs)/sum(w for v,w,p in vs); est2=sum(v[0]*p for v,w,p in vs)/sum(p for v,w,p in vs)
    diffs.append(abs(est-vm[0]));alt.append(abs(est2-vm[0]))
  print(f,grp,'municipios',len(diffs),'med|dif| ponderador del grupo',round(statistics.median(diffs),3) if diffs else None,'max',round(max(diffs),3) if diffs else None,'| con población total',round(statistics.median(alt),3) if alt else None)
