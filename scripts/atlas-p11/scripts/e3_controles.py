#!/usr/bin/env python3
"""P11 · e3_controles.py <intermedio.json> <geo_dir> <año_conv>: casado (año y año+1), sumas sección->distrito->municipio->provincia, CERA."""
import sys, json, collections, os
I = json.load(open(sys.argv[1])); G = sys.argv[2]; Y = int(sys.argv[3])
S = I['secciones']; out = {}
K = ('censo_ine','censo_esc','blancos','nulos','vcand')
# casado
cas = {}
for y in (Y, Y+1):
    p = f'{G}/seccion_{y}.json'
    if not os.path.exists(p): cas[str(y)] = None; continue
    g = {f['properties']['c'] for f in json.load(open(p))['features']}
    d = set(S); m = d & g
    cas[str(y)] = dict(datos=len(d), geo=len(g), casadas=len(m), solo_datos=sorted(d-g), solo_geo=sorted(g-d), ratio=round(100*len(m)/len(d|g),2))
out['casado'] = cas
# municipio y distrito: suma de secciones frente a 05
def suma(keys):
    a = collections.Counter(); v = collections.Counter()
    for k in keys:
        for f in K: a[f] += S[k][f]
        v.update(S[k]['votos'])
    return a, v
dif = []
byM = collections.defaultdict(list); byD = collections.defaultdict(list)
for k in S: byM[k[2:5]].append(k); byD[k[2:7]].append(k)
for key, r in I['municipios_05'].items():
    mun, dis = key.split('|')
    keys = byM[mun] if dis == '99' else byD[mun+dis]
    a, v = suma(keys)
    for f in K:
        if a[f] != r[f]: dif.append(f'{mun}|{dis} {f}: secciones {a[f]} vs 05 {r[f]}')
    for c, n in r['votos'].items():
        if v.get(c, 0) != n: dif.append(f'{mun}|{dis} cand {c}: secciones {v.get(c,0)} vs 06 {n}')
mun99 = {k.split('|')[0] for k in I['municipios_05'] if k.endswith('|99')}
out['municipios'] = dict(en_05=len(mun99), con_secciones=len(byM), sin_secciones=sorted(mun99-set(byM)), solo_secciones=sorted(set(byM)-mun99),
                         registros_05=len(I['municipios_05']), diferencias=dif[:50], n_diferencias=len(dif),
                         no_oficiales_05=[k for k, r in I['municipios_05'].items() if r['oficial'] != 'S'])
# provincia: secciones + CERA vs 07/08
a, v = suma(list(S)); P = I['provincia_07']; c = I['cera']
cera = collections.Counter(); cv = collections.Counter()
for r in c.values():
    for f in K: cera[f] += r[f]
    cv.update(r['votos'])
pd = []
for f in K:
    if a[f] + cera[f] != P[f]: pd.append(f'{f}: secciones {a[f]} + CERA {cera[f]} = {a[f]+cera[f]} vs 07 {P[f]}')
for cc, n in P['votos'].items():
    if v.get(cc,0)+cv.get(cc,0) != n: pd.append(f'cand {cc}: {v.get(cc,0)}+{cv.get(cc,0)} vs 08 {n}')
out['provincia'] = dict(secciones=dict(a), cera=dict(cera), total_07={f: P[f] for f in K}, escanos=P['escanos'], oficial=P['oficial'], diferencias=pd,
                        votos_secciones={cc: v.get(cc,0) for cc in P['votos']}, votos_cera={cc: cv.get(cc,0) for cc in P['votos']}, votos_08=P['votos'])
out['candidaturas'] = {cc: I['candidaturas'][cc]['siglas'] + ' | ' + I['candidaturas'][cc]['nombre'] for cc in P['votos']}
out['mesas'] = I['n_mesas']; out['anomalias_lectura'] = I['anomalias']
print(json.dumps(out, ensure_ascii=False, indent=1)[:6000])
json.dump(out, open(sys.argv[1].replace('.json','_ctl.json'),'w'), ensure_ascii=False, indent=1)
