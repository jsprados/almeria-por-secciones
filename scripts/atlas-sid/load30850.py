import json,collections
LV={'Municipios':'municipio','Distritos':'distrito','Secciones':'seccion'}
Y10=list(range(2015,2025))
def estado(x):
    n=' '.join(t.get('texto','') for t in (x.get('Notas') or []))
    if 'cota inferior' in n: return 'cota_inferior'
    if 'cota superior' in n: return 'cota_superior'
    if 'Se oculta' in n or 'secreto' in n: return 'oculto'
    if x.get('Valor') is None: return 'sin_dato'
    return 'dato'
K={'Edad media de la población':'edad','Porcentaje de población menor de 18 años':'m18','Porcentaje de población de 65 y más años':'m65a','Tamaño medio del hogar':'thog','Porcentaje de hogares unipersonales':'unip','Población':'pob','Porcentaje de población española':'esp'}
def load():
    V={k:{l:{} for l in LV.values()} for k in K.values()}; warn=collections.Counter()
    for s in json.load(open('/tmp/adrh/30850.json')):
        md=s['MetaData']; l=[m for m in md if m['T3_Variable'] in LV][0]
        n=[m['Nombre'] for m in md if m['T3_Variable']=='Conceptos demógraficos'][0]; k=K[n]
        if s['T3_Unidad']=='Porcentaje' and not n.startswith('Porcentaje'): warn[(n,str(l['Codigo']))]+=1
        row={x['Anyo']:[x.get('Valor') if estado(x)!='oculto' else None,estado(x)] for x in s['Data']}
        V[k][LV[l['T3_Variable']]][str(l['Codigo'])]=[row.get(y,[None,'sin_dato']) for y in Y10]
    return V,warn
if __name__=='__main__':
    V,w=load(); print('etiquetas erroneas',dict(w))
    for k in V:
        for l in V[k]:
            c=collections.Counter((y,r[1]) for rr in V[k][l].values() for y,r in zip(Y10,rr) if r[1]!='dato')
            if c: print(k,l,dict(sorted(c.items())))
    p=V['pob']['municipio']; print('mun pob no dato',{c:[ (y,r[1]) for y,r in zip(Y10,rr) if r[1]!='dato'] for c,rr in p.items() if any(r[1]!='dato' for r in rr)})
    for y in Y10:
        i=Y10.index(y); print(y,'sum mun',sum(r[i][0] for r in p.values() if r[i][1]=='dato'),'sum sec',sum(r[i][0] for r in V['pob']['seccion'].values() if r[i][1]=='dato'),'n sec',sum(1 for r in V['pob']['seccion'].values() if r[i][1]=='dato'))
