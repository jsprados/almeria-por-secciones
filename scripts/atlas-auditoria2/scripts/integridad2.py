# Compara valores y estados de todos los ficheros de datos entre dos copias del sitio
import json,sys,os,glob
A,B=sys.argv[1],sys.argv[2];n=dv=ds=0;rep={}
for p in sorted(glob.glob(A+'/datos/*.json')):
    q=B+p[len(A):];a=json.load(open(p));b=json.load(open(q))
    if not isinstance(a,dict) or 'valores' not in a:continue
    f=os.path.basename(p)
    for lv in set(a['valores'])|set(b['valores']):
        for c in set(a['valores'].get(lv,{}))|set(b['valores'].get(lv,{})):
            x=a['valores'].get(lv,{}).get(c);y=b['valores'].get(lv,{}).get(c)
            if x is None or y is None:rep.setdefault(f,[]).append(('unidad',lv,c));continue
            for r,s in zip(x,y):
                if not isinstance(r,list):continue
                n+=1
                if r[0]!=s[0]:dv+=1;rep.setdefault(f+' valor',[]).append((lv,c))
                if r[1:]!=s[1:]:ds+=1;rep.setdefault(f+' estado',[]).append((lv,c,r[1],s[1]))
print('celdas',n,'valores distintos',dv,'estados o notas distintos',ds)
for k,v in rep.items():print(k,len(v),v[:3])
