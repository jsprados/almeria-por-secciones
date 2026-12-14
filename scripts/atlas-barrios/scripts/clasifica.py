import json
O=json.load(open('/tmp/bw/overlap.json')); R=O['res']
pob=json.load(open('/mnt/project-files/atlas-p22-selector/sitio_p22e/datos/cpob.json'))['valores']['seccion']
rows=[]
for c,x in R.items():
    cov=sum(x['barrios'].values()); A=x['area']
    b=sorted(x['barrios'].items(),key=lambda t:-t[1])
    p=pob[c][-1][0]
    fc=cov/A
    top,ta=(b[0] if b else (None,0))
    sh=ta/cov if cov else 0
    rows.append((c,round(fc,3),top,round(sh,3),[(n,round(a/A,3)) for n,a in b[:3]],p,round(A/1e4,1)))
rows.sort()
import collections
cat=collections.Counter()
for r in rows:
    c,fc,top,sh,b,p,ha=r
    k='fuera' if fc<0.5 else ('entera' if sh>=0.9 else 'mixta')
    cat[k]+=1
    print(k.ljust(6),c,f'cob={fc:.2f}',f'pob={p:.0f}',f'{ha}ha',top,f'{sh:.2f}',b)
print(cat)
