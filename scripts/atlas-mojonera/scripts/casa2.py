import sys, unicodedata, re, collections, json
sys.path.insert(0,'/mnt/project-files/atlas-mojonera/scripts'); from tfm_calles import B, SIN_LISTA
def nz(s):
    s=unicodedata.normalize('NFD',s.upper()); s=''.join(c for c in s if unicodedata.category(c)!='Mn')
    return re.sub(r'\s+',' ',re.sub(r'[^A-Z0-9 ()-]',' ',s)).strip()
TIPO={'CALLE':'CALLE','AVENIDA':'AVDA','AVDA.':'AVDA','CAMINO':'CMNO','CARRETERA':'CTRA','PLAZA':'PLAZA','TRAVESÍA':'TRVA','CORTIJO':'CRTJO','PARAJE':'PRAJE'}
ALIAS={'Calle Camino Barrio (Del)':'00012','Calle Greco':'00501','Avda. Felix':'00037','Calle Ignacio Zuloaga (De)':'00459','Calle Diego Velázquez (De)':'00458',
 'Camino Finca de los Malagueños':'00023','Carretera Iryda':'00170','Camino Diseminado del Sur':'00033','Carretera al Cosario':'00537','Camino Cuatro Puertas':'00030',
 'Calle Era (La)':'00534','Calle Barcelona':'00011','Calle Cuesta Blanca':'00457','Cortijo Solera':'00027','Calle Solera':'00090','Plaza Libertad de (La)':None,'Cuesta Mojonera San Agustín':'00518','Calle Cactus':'00430','Calle Chumberas':'00447','Avenida España':'00549','Camino Metaleros':'00509','Camino Parrapas':'00149','Cortijo La Calera':'00462','Cortijo Paco Pérez':'00147','Cortijo La Mata':'00402','Cortijo Los Iborras':'00324','Cortijo La Maria':'00061'}
INFER={'Cuesta Mojonera San Agustín'}  # casado por semejanza, no por nombre exacto
V={}
for l in open('/mnt/project-files/atlas-mojonera/salida/vias.txt'):
    m=re.search(r'\d{8} (\d{5})(.{5})(.{50})',l); V[m.group(1)]=(m.group(2).strip(),m.group(3).strip())
T=collections.defaultdict(list)
for l in open('/mnt/project-files/atlas-mojonera/salida/tram.txt'):
    T[l[20:25]].append(dict(sec=l[7:10],par=l[47],ein=int(l[48:52]),esn=int(l[53:57]),nuc=l[135:160].strip()))
def busca(c):
    if c in ALIAS and ALIAS[c]: return [ALIAS[c]]
    w=c.split(' ',1); t=TIPO.get(w[0].upper(),None); n=nz(w[1]) if t else nz(c)
    n=n.replace('RIO ','RIO ')
    r=[cv for cv,(tt,nn) in V.items() if nz(nn)==n and (t is None or tt==t)]
    if not r: r=[cv for cv,(tt,nn) in V.items() if nz(nn)==n]
    return r
out={}; resumen={}
for b,calles in B.items():
    tot=collections.Counter(); filas=[]
    for c in calles:
        cv=busca(c)
        if c=='Plaza Libertad de (La)': cv=[k for k,(t,n) in V.items() if 'LIBERTAD' in n]
        tr=[x for k in cv for x in T.get(k,[])]
        sc=collections.Counter(x['sec'] for x in tr); tot.update(sc)
        filas.append(dict(calle=c,via=[f'{k} {V[k][0]} {V[k][1]}' for k in cv],casado=('inferencia' if c in INFER else ('exacto' if len(cv)==1 else ('sin_casar' if not cv else 'ambiguo'))),
            tramos=[f"s{x['sec']} {'impar' if x['par']=='1' else 'par'} {x['ein']}-{x['esn']}" for x in tr]))
    out[b]=filas; resumen[b]=dict(sorted(tot.items()))
    st=collections.Counter(f['casado'] for f in filas)
    print(f"{b:26s} calles {len(calles):2d} {dict(st)} tramos/sección {resumen[b]}")
    for f in filas:
        if f['casado']!='exacto': print('    ',f['casado'],f['calle'],f['via'])

SEC=collections.defaultdict(collections.Counter)
for b,fs in out.items():
    for f in fs:
        for t in f['tramos']: SEC[t[1:4]][b]+=1
print('\nPor sección: tramos citados por unidad del TFM')
for s_ in sorted(SEC): print(' ',s_,dict(SEC[s_].most_common()))
json.dump(dict(barrios=out,resumen=resumen),open('/mnt/project-files/atlas-mojonera/salida/casado.json','w'),ensure_ascii=False,indent=1)
# calles compartidas entre unidades
use=collections.defaultdict(list)
for b,fs in out.items():
    for f in fs:
        for v in f['via']: use[v].append(b)
print('\nVías en más de una unidad del TFM:')
for v,bs in use.items():
    if len(bs)>1: print('  ',v,bs)
# vías del callejero no citadas en ninguna tabla
citadas={v.split()[0] for v in use}
nc=[k for k in V if k not in citadas and T.get(k)]
print('\nVías con tramos no citadas en las tablas:',len(nc),'de',sum(1 for k in V if T.get(k)))
sc=collections.Counter(x['sec'] for k in nc for x in T[k]); print('  tramos no citados por sección',dict(sorted(sc.items())))
