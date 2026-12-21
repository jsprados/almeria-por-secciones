import json,sys,collections as C
sys.path.insert(0,'/tmp/w2/ieca/scripts'); from agrega import Agregador
S='/tmp/w2/sitio'; A=Agregador(S)
R=C.defaultdict(lambda: C.defaultdict(dict))
for x in json.load(open('/tmp/crudos2/66475.json')):
    md={m['T3_Variable']:(m['Nombre'],m.get('Codigo')) for m in x['MetaData']}
    if md['Sexo'][0]!='Total' or md.get('Totales de edad',('Todas las edades',))[0]!='Todas las edades': continue
    nac=md['Nacionalidad'][0]
    if nac not in ('Total','Marruecos','Otros países de África'): continue
    if 'Secciones' in md:
        for o in x['Data']: R[o['Anyo']][md['Secciones'][1]][nac]=o['Valor']
Y=A.YC
IND={'cmar':'Marruecos','cafr':'Otros países de África'}
out={k:{lv:{} for lv in A.LEVELS} for k in IND}
for y in Y:
    cnt={s:{'t':v.get('Total',0),'cmar':v.get('Marruecos',0),'cafr':v.get('Otros países de África',0)} for s,v in R[y].items()}
    ag=A.agrega(cnt,y)
    for lv,uu in ag.items():
        for u,t in uu.items():
            for k in IND:
                if t[0] is None: cel=t[1]
                else: d=t[0]; cel=[round(100*d[k]/d['t'],1),'dato'] if d['t'] else [None,'no_calculable','el denominador es 0']
                out[k][lv].setdefault(u,[]).append(cel)
for k in IND:
    m=json.load(open(f'{S}/datos/{k}.json'))
    json.dump({'procedencia':m['procedencia'],'anios':Y,'valores':out[k]},open(f'/tmp/w2/out/c75/{k}.json','w'),ensure_ascii=False)
