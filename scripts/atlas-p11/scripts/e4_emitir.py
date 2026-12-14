#!/usr/bin/env python3
"""P11 · e4_emitir.py <intermedio.json> <ctl.json> <id> <fecha> <seccionado> <fichero_zip> <sha256> <salida> <fecha_ficheros>
Emite datos/elec/<id>.json en el esquema v1.1 de P10 (atlas-p10/esquema_elec.md).
censo = censo del INE (coherente entre mesas, municipio y provincia, y el que usa el IECA; el de escrutinio difiere en 3 municipios); votantes = blancos + nulos + votos a candidaturas (Congreso: sin CERE).
Sección: suma de mesas (CUSEC). Distrito: suma de secciones (el Interior no publica distrito censal). Municipio: fichero 05/06 (valor publicado).
Provincia: fichero 07/08 menos CERA (CERA fuera de toda unidad territorial; su total va en «cera»)."""
import sys, json
I = json.load(open(sys.argv[1])); C = json.load(open(sys.argv[2]))
cid, fecha, secc, zipn, sha, out, ffich = sys.argv[3:10]
P = I['provincia_07']
cands = sorted(P['votos'], key=lambda c: -P['votos'][c])
cand = [{'id': f'c{c}', 'nombre': I['candidaturas'][c]['nombre'], 'siglas': I['candidaturas'][c]['siglas'], 'codigo_interior': c, 'familia': None} for c in cands]
campos = ['censo', 'votantes', 'nulos', 'blancos', 'votos_candidaturas', 'validos'] + [f'v_c{c}' for c in cands]
def fila(r):
    v = [r['censo_ine'], r['blancos'] + r['nulos'] + r['vcand'], r['nulos'], r['blancos'], r['vcand'], r['blancos'] + r['vcand']] + [r['votos'].get(c, 0) for c in cands]
    assert v[4] == sum(v[6:]) and v[5] == v[1] - v[2], r
    return v
def suma(rs):
    a = {k: 0 for k in ('censo_ine', 'blancos', 'nulos', 'vcand')}; vv = {}
    for r in rs:
        for k in a: a[k] += r[k]
        for c, n in r['votos'].items(): vv[c] = vv.get(c, 0) + n
    a['votos'] = vv; return a
S = I['secciones']
sec = {k: fila(v) for k, v in S.items()}
dis = {}
for k in S: dis.setdefault(k[:7], []).append(S[k])
dis = {k: fila(suma(v)) for k, v in dis.items()}
mun = {'04' + k.split('|')[0]: fila(v) for k, v in I['municipios_05'].items() if k.endswith('|99')}
cera = suma(I['cera'].values())
pv = {k: P[k] - cera[k] for k in ('censo_ine', 'blancos', 'nulos', 'vcand')}; pv['votos'] = {c: P['votos'][c] - cera['votos'].get(c, 0) for c in P['votos']}
res = {
 'esquema': 1.1,
 'convocatoria': {'id': cid, 'tipo': 'generales', 'camara': 'Congreso', 'fecha': fecha,
                  'resultado': {'estado': 'definitiva' if P['oficial'] == 'S' else 'provisional',
                                'fuente': f'Ministerio del Interior, resultados por mesa, {zipn} (campo «Datos oficiales» = {P["oficial"]}; fecha de los ficheros en el ZIP)', 'fecha': ffich}},
 'procedencia': {'fuente': 'Ministerio del Interior, Área de descargas de infoelectoral: Congreso, resultados por mesa',
                 'ficheros': [zipn], 'sha256': sha, 'aportado': '2026-12-10',
                 'correcciones': [],
                 'censo': 'censo del INE por mesa (campo 24-30 del fichero 09); el censo de escrutinio no se usa',
                 'niveles': 'sección = suma de mesas; distrito = suma de secciones (agregado propio, el Interior no publica distrito censal); municipio = fichero 05/06; provincia = fichero 07/08 menos CERA',
                 'cera': 'excluido de todas las unidades territoriales; su total va en «cera»',
                 'casado': {'seccionado': int(secc), 'probados': {y: (v['ratio'] if v else None) for y, v in C['casado'].items()}}},
 'candidaturas': cand, 'campos': campos,
 'valores': {'provincia': {'04': fila(pv)}, 'municipio': mun, 'distrito': dis, 'seccion': sec},
 'origen': {'provincia': 'fuente', 'municipio': 'fuente', 'distrito': 'suma de secciones', 'seccion': 'suma de mesas'},
 'cera': {'04': fila(cera)}}
import os
fam = os.environ.get('FAMILIAS'); cmp_ = os.environ.get('COMPARATIVAS')
if fam:
    F = json.load(open(fam)).get(cid, {})
    for c in res['candidaturas']: c['familia'] = F.get(c['id'])
if cmp_:
    X = json.load(open(cmp_))
    if X.get('composicion'):
        res['comparativas'] = {sc: {'nombre': f'Sección comparativa {sc[2:]} del IECA', 'municipio': '04' + v[0][2:5], 'secciones': list(v), 'composicion': 'deducida'} for sc, v in X['composicion'].items()}
json.dump(res, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print(out, 'secciones', len(sec), 'distritos', len(dis), 'municipios', len(mun), 'candidaturas', len(cand))
