#!/usr/bin/env python3
"""P12 · e3a_leer_siel.py <raw_AAAAMM.ndjson.gz> <salida_intermedio.json>
Lee el crudo de la API SIEL (Junta de Andalucía) descargado por siel_descarga.py y deja un intermedio por nivel.
Códigos INE: provincia 04; municipio = 04 + clave SIEL a 3 cifras; distrito = municipio + clave a 2 cifras;
sección = distrito + últimas 3 cifras del valor de sección (SIEL da 4 cifras: '0001'); mesa = sección + letra.
Solo se toman respuestas HTTP 200. Si una unidad tiene más de una respuesta válida, deben ser idénticas (se comprueba)."""
import sys, gzip, json

src, out = sys.argv[1], sys.argv[2]
CAMPOS = ('censo', 'abstenciones', 'votostotales', 'votosnulos', 'votosvalidos', 'votosblanco', 'votoscandidatura', 'nummesas')
res = {'resumen': {}, 'escrutinio': {}, 'nombres': {'municipio': {}, 'distrito': {}}, 'fallidas': [], 'conv': None}

def codigo(nivel, p):
    m = f"04{int(p['municipio']):03d}" if 'municipio' in p else None
    if nivel in ('provincia', 'cera_provincia'): return '04'
    if nivel == 'municipio': return m
    d = f"{m}{int(p['distrito']):02d}"
    if nivel == 'distrito': return d
    s = str(p['seccion'])
    assert len(s) == 4 and s[0] == '0' and s.isdigit(), s
    sc = d + s[1:]
    if nivel == 'seccion': return sc
    if nivel == 'mesa': return sc + str(p['mesa'])
    raise ValueError(nivel)

for linea in gzip.open(src, 'rt', encoding='utf-8'):
    r = json.loads(linea)
    et = r['etiqueta']
    if r['http'] != 200:
        res['fallidas'].append({'etiqueta': et, 'parametros': r['parametros'], 'http': r['http']}); continue
    tipo, _, nivel = et.partition('_')
    if tipo not in ('resumen', 'escrutinio'): continue
    p = r['parametros']
    res['conv'] = p['fconvocatoria']
    cuerpo = json.loads(r['cuerpo']) if isinstance(r['cuerpo'], str) else r['cuerpo']
    k = codigo(nivel, p)
    ide = cuerpo['idescrutinio']
    if nivel == 'municipio': res['nombres']['municipio'][k] = ide['municipio']['valor']
    if nivel == 'distrito': res['nombres']['distrito'][k] = ide['distrito']['valor']
    if tipo == 'resumen':
        v = {c: cuerpo.get(c) for c in CAMPOS}
    else:
        v = {}
        for x in cuerpo['votos']:
            assert x['conjunto'] not in v, (k, x['conjunto'])
            v[x['conjunto']] = x['numvotos']
    d = res[tipo].setdefault(nivel, {})
    if k in d: assert d[k] == v, ('respuestas distintas', et, k)
    d[k] = v

json.dump(res, open(out, 'w'), ensure_ascii=False, indent=0)
print(out, {t: {n: len(x) for n, x in res[t].items()} for t in ('resumen', 'escrutinio')}, 'fallidas', len(res['fallidas']))
