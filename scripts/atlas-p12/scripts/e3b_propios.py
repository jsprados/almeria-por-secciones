#!/usr/bin/env python3
"""P12 · e3b_propios.py <convocatoria.json> <unidades.json> <referencia_P10.json>
Añade los agregados propios (comarca y demás niveles que no parten municipios) como suma de los recuentos de sus municipios,
con la misma regla y los mismos niveles que P10 (e2_modelo.py): se toman los niveles con origen «suma» del fichero de referencia de P10.
Control: cada nivel propio suma la provincia sin CERA. Idempotente."""
import sys, json
f, uf, ref = sys.argv[1:4]
D = json.load(open(f)); UJ = json.load(open(uf)); R = json.load(open(ref))
mun = {c: x for c, x in UJ['unidades'].items() if x['l'] == 'municipio'}
niveles = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
props = [l for l, o in R['origen'].items() if o == 'suma']
V = D['valores']; n = len(D['campos'])
assert set(V['municipio']) == set(mun), (set(V['municipio']) ^ set(mun))
for l in props:
    k = niveles[l]['clave']; A = {}
    for c, x in mun.items():
        t = A.setdefault(x[k], [0] * n)
        for i, v in enumerate(V['municipio'][c]): t[i] += v
    s = [sum(v[i] for v in A.values()) for i in range(n)]
    assert s == V['provincia']['04'], ('no suma la provincia', l)
    V[l] = dict(sorted(A.items())); D['origen'][l] = 'suma'
D['procedencia']['niveles'] += '; ' + ', '.join(props) + ': suma de los recuentos de sus municipios (agregado propio, como P10)'
D['procedencia']['niveles'] = D['procedencia']['niveles'].split('; ' + ', '.join(props))[0] + '; ' + ', '.join(props) + ': suma de los recuentos de sus municipios (agregado propio, como P10)'
json.dump(D, open(f, 'w'), ensure_ascii=False, separators=(',', ':'))
print(f, {l: len(V[l]) for l in props})
