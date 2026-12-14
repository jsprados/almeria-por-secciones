import json,collections,sys
d=json.load(open('/mnt/project-files/66475.json'))
R=collections.defaultdict(dict)
for x in d:
    md={m['T3_Variable']:(m['Nombre'],m.get('Codigo')) for m in x['MetaData']}
    terr=[(k,v) for k,v in md.items() if k in('Municipios','Secciones','Distritos')]
    if not terr: continue
    k,(n,c)=terr[0]
    if not (c or '').startswith('04903'): continue
    if md['Sexo'][0]!='Total' or md.get('Totales de edad',('',))[0]!='Todas las edades': continue
    nac=md['Nacionalidad'][0]
    for o in x['Data']: R[(k,c,nac)][o['Anyo']]=o['Valor']
json.dump({'|'.join(k):v for k,v in R.items()},open('/mnt/project-files/atlas-mojonera/salida/c66475_mojonera.json','w'),ensure_ascii=False,indent=0)
unid=sorted({(k,c) for k,c,_ in R}); print(unid)
nacs=sorted({n for _,_,n in R}); print(nacs)
anios=range(2021,2027)
secs=[c for k,c in unid if k=='Secciones']
def g(c,n,a,k='Secciones'): return R.get((k,c,n),{}).get(a)
print('\nsección año total española marruecos otros_africa')
for a in anios:
    for c in secs: print(c,a,g(c,'Total',a),g(c,'Española',a),g(c,'Marruecos',a),g(c,'Otros países de África',a))
    print('mun',a,g('04903','Total',a,'Municipios'),g('04903','Española',a,'Municipios'),g('04903','Marruecos',a,'Municipios'),g('04903','Otros países de África',a,'Municipios'))
def ID(gm,a):
    X=sum(g(c,gm,a) for c in secs); Y=sum(g(c,'Española',a) for c in secs)
    return 0.5*sum(abs(g(c,gm,a)/X-g(c,'Española',a)/Y) for c in secs), X, Y
print('\nÍndice de disimilitud frente a nacionalidad española (5 secciones)')
for a in anios:
    try:
        i1,x1,y=ID('Marruecos',a); i2,x2,_=ID('Otros países de África',a)
        print(a,f'Marruecos ID={i1:.4f} (n={x1:.0f})  Otros África ID={i2:.4f} (n={x2:.0f})  españoles={y:.0f}')
    except TypeError as e: print(a,'falta',e)
