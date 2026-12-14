# Control: ¿reproduce la media ponderada de las secciones el valor publicado del municipio?
import json,sys,statistics
B='/home/user/w/base/datos/'
L=lambda f: json.load(open(B+f+'.json'))
pob=L('pob');rbp=L('rbp');rnp=L('rnp')
def w_pob(s,i): return pob['valores']['seccion'].get(s,[None]*10)[i]
def ser(D,lv,c,i):
  x=D['valores'][lv].get(c);
  if not x or i>=len(x) or x[i] is None or x[i][1]!='dato' or x[i][0] is None: return None
  return x[i][0]
def test(f,mode):
  D=L(f);an=D['anios'];out=[]
  secs=D['valores']['seccion']
  for i,y in enumerate(an):
    ip=pob['anios'].index(y)
    bym={}
    for s in secs: bym.setdefault(s[:5],[]).append(s)
    diffs=[]
    for m,ss in bym.items():
      vm=ser(D,'municipio',m,i)
      if vm is None or len(ss)<2: continue
      # solo secciones que existen ese año (con pob dato)
      num=den=0;ok=True;n=0
      for s in ss:
        p=ser(pob,'seccion',s,ip)
        if p is None:
          if pob['valores']['seccion'].get(s) and pob['valores']['seccion'][s][ip][1] not in ('sin_dato',): ok=False
          continue
        v=ser(D,'seccion',s,i)
        if v is None: ok=False;break
        if mode=='pob': w=p
        elif mode=='renta_bruta': 
          r=ser(rbp,'seccion',s,ip); 
          if r is None: ok=False;break
          w=p*r
        elif mode=='renta_neta':
          r=ser(rnp,'seccion',s,ip)
          if r is None: ok=False;break
          w=p*r
        elif mode=='uc':
          r=ser(rnp,'seccion',s,ip)
          if r is None: ok=False;break
          w=p*r/v; num+=p*r; den+=w; n+=1; continue
        num+=v*w;den+=w;n+=1
      if not ok or n<2 or den==0: continue
      est=num/den
      diffs.append((abs(est-vm),m,round(est,2),vm))
    if diffs:
      d=[x[0] for x in diffs]
      out.append((y,len(d),round(statistics.median(d),3),round(max(d),3),max(diffs)[1:]))
  return out
for f,mode in [(a.split(':')[0],a.split(':')[1]) for a in sys.argv[1:]]:
  r=test(f,mode)
  print(f,mode, [(y,n,med,mx) for y,n,med,mx,_ in r])
