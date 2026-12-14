# Reproduce los agregados publicados de rnp, m65a, ext, edad, u5 (2024) con el motor: si no coincide, el motor no vale.
import sys,json,collections
sys.path.insert(0,'/home/user/scripts')
from motor import *
pob=L('pob'); thog=L('thog')
def calc(k,rnd,wt='p',yrs=None):
  D=L(k); Y=D['anios']; res=[];
  for l in PROP:
    for c,row in D['valores'].get(l,{}).items():
      for i,y in enumerate(Y):
        if yrs and y not in yrs: continue
        pub=row[i]
        if pub[1]=='no_procede': continue
        ip=pob['anios'].index(y)
        secs=[s for s,r in pob['valores']['seccion'].items() if r[ip][1]!='sin_dato']
        mm=miembros(l,c,secs)
        if mm is None: v=None
        else:
          vals=[cel(D,ml,mc,i) for ml,mc,w in mm]
          def W(ml,mc):
            p=cel(pob,ml,mc,ip)
            if wt=='p': return (p[0], p[1]=='dato')
            t=cel(thog,ml,mc,ip)
            return ((p[0]/t[0]) if p[0] is not None and t[0] else None, p[1]=='dato' and t[1]=='dato')
          ww=[W(ml,mc) for ml,mc,w in mm]
          v,cov=media4(vals,[(a or 0)*w for (a,ok),(ml,mc,w) in zip(ww,mm)],[ok for a,ok in ww])
        if v is not None: v=round(v,rnd) if rnd else int(round(v))
        res.append(((l,c,y),v,pub[0],pub[1]))
  bad=[r for r in res if r[1]!=r[2]]
  cnt=collections.Counter(r[0][0] for r in bad)
  print(k,'celdas',len(res),'distintas',len(bad),dict(cnt)); 
  for b in bad[:6]: print('   ',b)
calc('rnp',0); calc('rbp',0); calc('m65a',1); calc('edad',1); calc('u5',1,yrs=[2024]); calc('rnh',0,'h'); calc('unip',1,'h')
