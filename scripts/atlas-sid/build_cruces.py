import json,collections,sys
sys.argv=['x']; exec(open('/home/user/sid/cruces_explore.py').read().split("if __name__")[0].replace("if t!='30846' else NA[md['Nacionalidad']['Nombre']]","if 'Nacionalidad' not in md else NA[md['Nacionalidad']['Nombre']]"))
OUT='/home/user/sid/out/'; CONS='2026-12-06'; i24=Y10.index(2024)
G26={f['properties']['c'] for f in json.load(open(OUT+'geo/seccion_2026.json'))['features']}
D26={f['properties']['c'] for f in json.load(open(OUT+'geo/distrito_2026.json'))['features']}
M={f['properties']['c'] for f in json.load(open(OUT+'geo/municipio_lim2026.json'))['features']}
GR={'m18':'a18','1864':'a1864','65':'a65','esp':'esp','ext':'ext'}
rep={'union':{},'cobertura_2024':{},'unidades_porcentaje_fuera_de_rango':[],'cobertura_anterior_max':{}}
idx=[]
for t in ('30845','30846','30848','30849'):
    V=load(t)
    for (u,sx,g),lvd in V.items():
        k=f'x{u}{sx}{GR[g]}'
        vals={}
        for lv in ('seccion','distrito','municipio'):
            dd=lvd.get(lv,{}); vals[lv]={c:[r[i24]] for c,r in dd.items() if r[i24][1]!='sin_dato'}
            for c,r in vals[lv].items():
                if r[0][0] is not None and not (0<=r[0][0]<=100): rep['unidades_porcentaje_fuera_de_rango'].append((k,lv,c,r[0][0]))
            ref={'seccion':G26,'distrito':D26,'municipio':M}[lv]; dc=set(vals[lv])
            rep['union'][f'{k}|{lv}']=(len(dc),len(ref),len(dc&ref),sorted(dc-ref),len(ref-dc))
            rep['cobertura_2024'][f'{k}|{lv}']=f"{sum(1 for r in vals[lv].values() if r[0][1]=='dato')}/{len(ref)}"
            prev=max(sum(1 for r in dd.values() if r[j][1]=='dato') for j in range(9)) if dd else 0
            rep['cobertura_anterior_max'][f'{k}|{lv}']=prev
        pro={'fuente':'INE, Atlas de distribución de renta de los hogares (ADRH)','tabla':t,'umbral':u,'sexo':sx,'grupo':g,'unidad':'porcentaje de la población del grupo','niveles':list(vals),'anios':[2024],'consulta':CONS,
             'fichero_origen':f'{t}.json (DATOS_TABLA/{t}?tip=AM) aportado por el usuario el 2026-12-06','cobertura':'Solo 2024: antes de 2024 tienen valor, como mucho, 50 de unas 460 secciones, 44 de unos 149 distritos y 35 de 103 municipios, por secreto estadístico.','agregado':'No se agrega.'}
        json.dump({'procedencia':pro,'anios':[2024],'valores':vals},open(OUT+f'datos/{k}.json','w'),separators=(',',':'),ensure_ascii=False)
        idx.append(k)
rep['n_ficheros']=len(idx); rep['claves']=sorted(idx)
json.dump(rep,open('/home/user/sid/informe_cruces.json','w'),ensure_ascii=False,indent=1)
u=rep['union']; print(len(idx),'ficheros')
print('solo_datos', {k:v[3] for k,v in u.items() if v[3]})
print('fuera de rango',rep['unidades_porcentaje_fuera_de_rango'][:5])
import statistics
for lv in ('seccion','distrito','municipio'):
    xs=[int(v.split('/')[0]) for k,v in rep['cobertura_2024'].items() if k.endswith(lv)]
    ps=[v for k,v in rep['cobertura_anterior_max'].items() if k.endswith(lv)]
    print(lv,'2024 min/max',min(xs),max(xs),'antes max',max(ps))
