import json,collections
VARN={'66637':'Nivel de formación alcanzado','66638':'Nivel de formación alcanzado','66639':'Relación con la actividad','66640':'Relación con la actividad'}
def carga(t,path):
    R={}  # (cod, anio, cat, sexo, pais) -> valor
    meta=collections.Counter()
    for s in json.load(open(path)):
        md={m['T3_Variable']:m for m in s['MetaData']}
        geo=md.get('Secciones') or md.get('Municipios') or md.get('Provincias')
        assert s['T3_Unidad']=='Personas'
        k=(md[VARN[t]]['Nombre'],md['Sexo']['Nombre'],md['Países']['Nombre'])
        for x in s['Data']:
            extra=set(x)-{'Fecha','T3_TipoDato','T3_Periodo','Anyo','Valor'}
            if extra: meta['extra']+=1
            meta[x['T3_TipoDato']]+=1
            if x['Valor'] is None: meta['null']+=1
            key=(geo['Codigo'],x['Anyo'])+k
            assert key not in R; R[key]=x['Valor']
    return R,meta
