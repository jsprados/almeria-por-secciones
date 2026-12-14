"""Barrios de Almería capital: asignación sección -> barrio (seccionado INE 2026).
Entrada: /tmp/bw/overlap.json (asigna.py: cruce de las 135 secciones con los 34 recintos del SVG georreferenciado),
Agrupaciones_territoriales_Almeria.xlsx (hoja Secciones: entidad singular principal y % de tramos del callejero INE), cpob.json.
Reglas:
  entera   : >= 50 % de la superficie de la sección dentro del mapa y >= 90 % de esa parte en un barrio -> ese barrio.
  mixta    : >= 50 % dentro del mapa y < 90 % en el barrio principal -> barrio con mayor superficie (sección entera).
  periurbana: < 50 % dentro del mapa, >= 95 % de los tramos del callejero en el núcleo «Almeria» y > 50 % de la parte cartografiada
             en un barrio -> ese barrio (la parte fuera del mapa es monte, puerto o rambla; el callejero sitúa sus calles en el núcleo).
  fuera    : el resto (sin barrio en la fuente).
"""
import json, csv, collections, openpyxl
O=json.load(open('/tmp/bw/overlap.json')); R=O['res']; Z=O['zona']
pobd=json.load(open('/mnt/project-files/atlas-p22-selector/sitio_p22e/datos/cpob.json'))['valores']['seccion']
wb=openpyxl.load_workbook('/mnt/project-files/atlas-menu/fuentes/Agrupaciones_territoriales_Almeria.xlsx',read_only=True)
CAL={r[0]:(r[5],r[6],r[7]) for r in wb['Secciones'].iter_rows(values_only=True) if r[0] and str(r[0]).startswith('04013')}
names=sorted({n for r in R.values() for n in r['barrios']}, key=lambda n:(Z[n],n))
code={n:f'BA{i+1:02d}' for i,n in enumerate(names)}
sec={}
for c,x in sorted(R.items()):
    A=x['area']; cov=sum(x['barrios'].values()); b=sorted(x['barrios'].items(),key=lambda t:-t[1])
    fc=min(cov/A,1); top,ta=(b[0] if b else (None,0)); sh=ta/cov if cov else 0
    ent,pct,otras=CAL.get(c,(None,None,None))
    if fc>=0.5: est='entera' if sh>=0.9 else 'mixta'
    elif ent=='Almeria' and (pct or 0)>=0.95 and sh>0.5: est='periurbana'
    else: est='fuera'
    asg=est!='fuera'
    sec[c]=dict(estado=est,barrio=code[top] if asg else None,barrio_n=top if asg else None,cuota_principal=round(sh,3),
        fraccion_en_mapa=round(fc,3),cuotas={code[n]:round(a/cov,3) for n,a in b if cov and a/cov>=0.005},
        entidad_callejero=ent,tramos_entidad=pct,otras_entidades=otras,pob_2026=pobd[c][-1][0],area_ha=round(A/1e4,2))
json.dump(dict(barrios={code[n]:dict(n=n,zona=Z[n]) for n in names},secciones=sec),
          open('/mnt/project-files/atlas-barrios/salida/asignacion_barrios.json','w'),ensure_ascii=False,indent=1)
with open('/mnt/project-files/atlas-barrios/salida/tabla_secciones_barrios.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['CUSEC','barrio_codigo','barrio','zona_mapa','estado','cuota_barrio_principal','fraccion_seccion_dentro_del_mapa','otros_barrios','entidad_singular_callejero','pct_tramos_entidad','poblacion_censo_2026','superficie_ha'])
    for c,s in sec.items():
        w.writerow([c,s['barrio'] or '',s['barrio_n'] or '',Z[s['barrio_n']] if s['barrio_n'] else '',s['estado'],s['cuota_principal'],s['fraccion_en_mapa'],
                    '; '.join(f"{names[int(k[2:])-1]} {v:.0%}" for k,v in s['cuotas'].items() if k!=s['barrio']),s['entidad_callejero'],s['tramos_entidad'],int(s['pob_2026']),s['area_ha']])
cnt=collections.Counter(s['estado'] for s in sec.values()); pop=collections.Counter()
for s in sec.values(): pop[s['estado']]+=s['pob_2026']
print(dict(cnt),dict(pop),sum(pop.values()))
pb=collections.defaultdict(lambda:[0,0])
for s in sec.values():
    if s['barrio']: pb[s['barrio']][0]+=1; pb[s['barrio']][1]+=s['pob_2026']
for k in sorted(code.values()): print(k,names[int(k[2:])-1],Z[names[int(k[2:])-1]],pb[k])
print('periurbanas',[(c,s['barrio_n']) for c,s in sec.items() if s['estado']=='periurbana'])
print('fuera',[(c,s['entidad_callejero']) for c,s in sec.items() if s['estado']=='fuera'])
