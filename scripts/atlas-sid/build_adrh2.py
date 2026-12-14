import json, collections
OUT='/home/user/sid/out/'; Y10=list(range(2015,2025)); CONS='2026-12-06'
LV={'Municipios':'municipio','Distritos':'distrito','Secciones':'seccion'}
def estado(x):
    n=' '.join(t.get('texto','') for t in (x.get('Notas') or []))
    if 'cota inferior' in n: return 'cota_inferior'
    if 'cota superior' in n: return 'cota_superior'
    if 'Se oculta' in n or 'secreto' in n: return 'oculto'
    if x.get('Valor') is None: return 'sin_dato'
    return 'dato'
T={'30843':('/tmp/adrh/a9858a10-30843.json',{'fsal':{'Distribución de la fuente de ingresos':'Fuente de ingreso: salario'},'fpen':{'Distribución de la fuente de ingresos':'Fuente de ingreso: pensiones'},'fdes':{'Distribución de la fuente de ingresos':'Fuente de ingreso: prestaciones por desempleo'},'fopr':{'Distribución de la fuente de ingresos':'Fuente de ingreso: otras prestaciones'},'fotr':{'Distribución de la fuente de ingresos':'Fuente de ingreso: otros ingresos'}}),
 '37680':('/tmp/adrh/5edc0e84-37680.json',{'gini':{'SALDOS CONTABLES':'Índice de Gini'},'p8020':{'SALDOS CONTABLES':'Distribución de la renta P80/P20'}}),
 '30844':('/tmp/adrh/0929e384-30844.json',{f'u{k}':{'Sexo':'Total','Distribución de la renta':f'Población con ingresos por unidad de consumo por debajo de {v} Euros'} for k,v in (('5','5.000'),('75','7.500'),('10','10.000'))}),
 '30847':('/tmp/adrh/0d4ba79b-30847.json',{f'r{p}':{'Sexo':'Total','Distribución de la renta':f'Población con ingresos por unidad de consumo por {"debajo" if p<100 else "encima"} {p}% de la mediana'} for p in (40,50,60,140,160,200)}),
 '30849':('/tmp/adrh/30849.json',{'n60e':{'Sexo':'Total','Nacionalidad':'Española','Distribución de la renta':'Población con ingresos por unidad de consumo por debajo 60% de la mediana'},'n60x':{'Sexo':'Total','Nacionalidad':'Extranjera','Distribución de la renta':'Población con ingresos por unidad de consumo por debajo 60% de la mediana'}})}
geo={}
for lv,gy in (('seccion',2024),('seccion',2026),('distrito',2024),('distrito',2026)):
    geo[(lv,gy)]={f['properties']['c'] for f in json.load(open(OUT+f'geo/{lv}_{gy}.json'))['features']}
mun={f['properties']['c'] for f in json.load(open(OUT+'geo/municipio_lim2026.json'))['features']}
rep={}; files={}
for t,(f,inds) in T.items():
    d=json.load(open(f)); V={k:{l:{} for l in LV.values()} for k in inds}; units=collections.Counter()
    for s in d:
        md=s['MetaData']; l=[m for m in md if m['T3_Variable'] in LV][0]; dims={m['T3_Variable']:m['Nombre'] for m in md if m['T3_Variable'] not in LV}
        for k,want in inds.items():
            if all(dims.get(a)==b for a,b in want.items()):
                units[(k,s['T3_Unidad'])]+=1
                row={x['Anyo']:[x.get('Valor') if estado(x) not in ('oculto',) else None,estado(x)] for x in s['Data']}
                V[k][LV[l['T3_Variable']]][str(l['Codigo'])]=[row.get(y,[None,'sin_dato']) for y in Y10]
    rep[t]={'series_por_indicador':{f'{k}|{u}':n for (k,u),n in units.items()}}
    for k in inds:
        assert V[k]['seccion'], (t,k)
        cov={}
        for y,(lv,gy) in [(2023,('seccion',2024)),(2024,('seccion',2026)),(2023,('distrito',2024)),(2024,('distrito',2026))]+[(y,('municipio',0)) for y in (2015,2024)]:
            G=geo[(lv,gy)] if gy else mun; i=Y10.index(y)
            listed={c for c,r in V[k][lv].items() if r[i][1]!='sin_dato'}
            n=collections.Counter(V[k][lv][c][i][1] if c in V[k][lv] else 'sin_dato' for c in G)
            cov[f'{lv}_{y}']={'dibujadas':len(G),'casadas':len(G&listed),'solo_datos':len(listed-G),**n}
        rep[t][k]=cov
        files[k]=(t,V[k])
json.dump(files,open('/tmp/adrh2_vals.json','w'))
json.dump(rep,open('/home/user/sid/informe_adrh2.json','w'),ensure_ascii=False,indent=1)
for t in rep:
    print(t,rep[t]['series_por_indicador'])
    for k,v in rep[t].items():
        if k!='series_por_indicador': print('  ',k,{a:(b['dibujadas'],b.get('dato',0),b.get('cota_inferior',0),b.get('cota_superior',0),b.get('oculto',0),b.get('sin_dato',0),b['solo_datos']) for a,b in v.items()})
