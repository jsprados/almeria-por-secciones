import sys,json,collections; sys.path.insert(0,'/tmp/w/scr'); from carga import carga
S='/tmp/w/s45'
E,_=carga('66637','/tmp/w/src/66637.json'); A,_=carga('66639','/tmp/w/src/66639.json')
g=json.load(open(f'{S}/geo/seccion_anual.json'));feat=g['features']
G={int(y):set(feat[i]['properties']['c'] for i in a['f']) for y,a in g['anios'].items()}
print('seccionados',sorted(G))
# 69109 edades
P=collections.defaultdict(float); TOT={}
for s in json.load(open('/mnt/project-files/69109.json')):
    md={m['T3_Variable']:m for m in s['MetaData']}
    if md['Sexo']['Nombre']!='Total' or md['Nacionalidad']['Nombre']!='Total': continue
    geo=(md.get('Secciones') or md.get('Municipios') or md.get('Provincias'))['Codigo']
    ed=(md.get('Grupos de edad') or md.get('Totales de edad') or md.get('Semiintervalos de edad'))['Nombre']
    for x in s['Data']:
        if ed in('De 0 a 4 años','De 5 a 9 años','De 10 a 14 años'): P[(geo,x['Anyo'],'m15')]+=x['Valor']
        if ed=='De 15 a 19 años': P[(geo,x['Anyo'],'g1519')]=x['Valor']
        if ed=='Todas las edades': P[(geo,x['Anyo'],'tot')]=x['Valor']
out=[]
for y in [2021,2022,2023,2024]:
    T=lambda R,c: R.get((c,y,'Total','Total','Total'))
    secs={k[0] for k in E if k[1]==y and len(k[0])==10}
    secA={k[0] for k in A if k[1]==y and len(k[0])==10}
    mun={k[0] for k in E if k[1]==y and len(k[0])==5}
    r=dict(anio=y,secciones_dato=len(secs),mismas_secciones_actividad=secs==secA,seccionado=y,secciones_geo=len(G[y]),casadas=len(secs&G[y]),solo_dato=sorted(secs-G[y]),solo_geo=sorted(G[y]-secs))
    r['mun_distinto_suma_secc_estudios']=[m for m in mun if abs(sum(T(E,s) for s in secs if s[:5]==m)-T(E,m))>0.5]
    r['mun_distinto_suma_secc_actividad']=[m for m in mun if abs(sum(T(A,s) for s in secs if s[:5]==m)-T(A,m))>0.5]
    r['prov_estudios']=T(E,'04'); r['suma_mun_estudios']=sum(T(E,m) for m in mun)
    r['prov_actividad']=T(A,'04'); r['suma_mun_actividad']=sum(T(A,m) for m in mun)
    # 15+ = total - menores de 15 (69109)
    f15=[c for c in secs|mun|{'04'} if (c,y,'tot') in P and abs(P[(c,y,'tot')]-P[(c,y,'m15')]-T(E,c))>0.5]
    nop=[c for c in secs|mun|{'04'} if (c,y,'tot') not in P]
    r['15mas_distinto_69109']=f15; r['sin_69109']=nop
    # 16+: 0 <= 15+ - 16+ <= grupo 15-19
    f16=[c for c in secs|mun|{'04'} if not (0<=T(E,c)-T(A,c)<=P.get((c,y,'g1519'),1e9))]
    r['16mas_fuera_de_cota']=f16
    r['de15_exacto_prov']=T(E,'04')-T(A,'04')
    out.append(r); print({k:(v if not isinstance(v,list) or len(v)<8 else f'{len(v)}: {v[:5]}') for k,v in r.items()})
json.dump(out,open('/tmp/w/control_censo_estudios.json','w'),ensure_ascii=False,indent=1)
