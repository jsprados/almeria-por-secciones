#!/usr/bin/env python3
"""P12 · e3_andalucia.py <intermedio.json> <id> <fecha> <seccionado> <familias_p12.json> <boja.json|-> <salida> [<ajustes_casado.json>]
Emite datos/elec/<id>.json (esquema de P10, v1.2 + tipo «autonomicas», propuesto como v1.3) desde el intermedio de e3a_leer_siel.py.
Mismo modelo y controles que P11 (atlas-p11/scripts/e4_emitir.py), con estas diferencias, porque la fuente es otra:
- Cada nivel usa el valor que publica el SIEL para ese nivel (sección, distrito, municipio, provincia); la suma de las mesas es control.
- censo = censo del resumen SIEL; votantes = votostotales; nulos, blancos y votos a candidaturas del resumen; validos = votosvalidos.
- Provincia = resumen provincial menos el CERA (resumen/rausentes/provincia); el CERA va en «cera».
- resultado.estado: «definitiva» solo si boja.json trae el total oficial de la circunscripción y cuadra; si no, «sin_cuadre_oficial»."""
import sys, json

I = json.load(open(sys.argv[1]))
cid, fecha, secc, famf, bojaf, out = sys.argv[2:8]
AJ = json.load(open(sys.argv[8])) if len(sys.argv) > 8 else {}
FAM = json.load(open(famf))  # {"pp": ["PP"], ...}: siglas SIEL por familia, solo las que tienen equivalencia declarada
R, E = I['resumen'], I['escrutinio']
CERA_R, CERA_E = R['cera_provincia']['04'], E['cera_provincia']['04']
PR, PE = R['provincia']['04'], E['provincia']['04']

nombres = sorted(PE, key=lambda n: (-PE[n], n))
sig = lambda n: n.split(' - ', 1)[0].strip()
fam_de = {s: f for f, ss in FAM['familias'].items() for s in ss.get(cid, [])}
cand = [{'id': f'c{i+1:02d}', 'nombre': n, 'siglas': sig(n), 'familia': fam_de.get(sig(n))} for i, n in enumerate(nombres)]
assert len({c['siglas'] for c in cand}) == len(cand), 'siglas repetidas'
campos = ['censo', 'votantes', 'nulos', 'blancos', 'votos_candidaturas', 'validos'] + [f"v_{c['id']}" for c in cand]

def fila(r, e):
    assert set(e) <= set(nombres), set(e) - set(nombres)
    v = [r['censo'], r['votostotales'], r['votosnulos'], r['votosblanco'], r['votoscandidatura'], r['votosvalidos']] + [e.get(n, 0) for n in nombres]
    assert v[4] == sum(v[6:]), ('candidaturas', r)
    assert v[5] == v[3] + v[4] and v[1] == v[5] + v[2], ('coherencia', r)
    return v

def menos(a, b):
    return {k: a[k] - (b[k] or 0) for k in ('censo', 'abstenciones', 'votostotales', 'votosnulos', 'votosvalidos', 'votosblanco', 'votoscandidatura')}

pv_r = menos(PR, CERA_R); pv_e = {n: PE[n] - CERA_E.get(n, 0) for n in PE}
valores = {'provincia': {'04': fila(pv_r, pv_e)}}
for lv in ('municipio', 'distrito', 'seccion'):
    valores[lv] = {k: fila(R[lv][k], E[lv][k]) for k in sorted(R[lv])}

# controles: suma de hijos = padre publicado (mesa > sección > distrito > municipio > provincia sin CERA)
def suma(d, n):
    a = {}
    for k, v in d.items(): a.setdefault(k[:n], [0] * len(v)); a[k[:n]] = [x + y for x, y in zip(a[k[:n]], v)]
    return a
mesas = {k: fila(R['mesa'][k], E['mesa'][k]) for k in R['mesa']}
ctl = {}
for hijo, padre, n in ((mesas, 'seccion', 10), (valores['seccion'], 'distrito', 7), (valores['distrito'], 'municipio', 5), (valores['municipio'], 'provincia', 2)):
    s = suma(hijo, n); P = valores[padre]
    dif = [k for k in set(s) | set(P) if s.get(k) != P.get(k)]
    ctl[f'{padre}=suma'] = {'unidades': len(P), 'distintas': sorted(dif)}
    assert not dif, (padre, dif[:5])

boja = None if bojaf == '-' else json.load(open(bojaf))
estado, fte_res = 'sin_cuadre_oficial', 'pendiente de cuadre con el resultado oficial publicado en el BOJA'
if boja:
    # total oficial de la circunscripción = provincia sin CERA + CERA; «Electores» del BOJA incluye o no el CERA según el año (campo censo_incluye_cera)
    o = boja['circunscripcion_almeria']; t = valores['provincia']['04']; c = fila(CERA_R, CERA_E)
    tot = [x + y for x, y in zip(t, c)]
    if not boja['censo_incluye_cera']: tot[0] = t[0]
    dif = {k: tot[campos.index(k)] - o[k] for k in o}
    sv = {cc['siglas']: tot[campos.index('v_' + cc['id'])] for cc in cand}
    dc = {s: sv.get(s, 0) - n for s, n in boja['candidaturas'].items()}
    dc.update({s: v for s, v in sv.items() if s not in boja['candidaturas']})
    ctl['boja'] = {'fuente': boja['fuente'], 'diferencias_totales': dif, 'diferencias_candidaturas': dc,
                   'censo_incluye_cera': boja['censo_incluye_cera']}
    print('BOJA', dif, {s: v for s, v in dc.items() if v})
    if all(v == 0 for v in dif.values()) and all(v == 0 for v in dc.values()): estado, fte_res = 'definitiva', boja['fuente']

res = {
 'esquema': 1.3,
 'convocatoria': {'id': cid, 'tipo': 'autonomicas', 'camara': 'Parlamento de Andalucía', 'fecha': fecha,
                  'resultado': {'estado': estado, 'fuente': fte_res, 'fecha': boja['fecha'] if boja else None}},
 'procedencia': {'fuente': 'Junta de Andalucía, Sistema de Información Electoral de Andalucía (SIEL), API pública https://ws040.juntadeandalucia.es/siel-api/v1, circunscripción de Almería',
                 'ficheros': ['siel_almeria_p12.zip (raw_%s.ndjson.gz)' % I['conv']], 'sha256': 'eba68c23056fab276f4094e0b69bbef5676fabe0452bbad350a2a077d862a7ad',
                 'consulta': '2026-12-08/09', 'aportado': '2026-12-10',
                 'correcciones': [],
                 'censo': 'censo del resumen del SIEL para cada unidad',
                 'niveles': 'sección, distrito, municipio: valor publicado por el SIEL para cada nivel; provincia: resumen provincial menos el CERA; la suma de mesas es control',
                 'cera': 'excluido de todas las unidades territoriales; su total va en «cera»',
                 'casado': {'seccionado': int(secc), **AJ.get('casado', {})}},
 'candidaturas': cand, 'campos': campos, 'valores': valores,
 'origen': {'provincia': 'fuente menos CERA', 'municipio': 'fuente', 'distrito': 'fuente', 'seccion': 'fuente'},
 'cera': {'04': fila(CERA_R, CERA_E)}, 'controles': ctl}
if AJ.get('parciales'): res['parciales'] = AJ['parciales']
if AJ.get('sin_dato'): res['sin_dato'] = AJ['sin_dato']
if AJ.get('no_procede'): res['no_procede'] = AJ['no_procede']  # v1.3 propuesto: unidades del seccionado que no existían el día de la elección
for x in AJ.get('correcciones', []): res['procedencia']['correcciones'].append(x)
json.dump(res, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print(out, estado, 'secciones', len(valores['seccion']), 'distritos', len(valores['distrito']), 'municipios', len(valores['municipio']),
      'candidaturas', len(cand), 'con familia', sum(1 for c in cand if c['familia']))
