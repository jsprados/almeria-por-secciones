#!/usr/bin/env python3
"""P10 · e2_modelo.py: de trabajo/e1_ieca.json al modelo de datos (esquema_elec.md v1.1) y al aporte del manifiesto.

Uso: python3 -I e2_modelo.py <atlas-p10>
Escribe aporte/datos/elec/g20160626.json, aporte/datos/elec/g20191110.json, aporte/familias.json,
aporte/elec_manifiesto.json, aporte/elec_origen.json y trabajo/e2_control.json.
"""
import json, sys
from collections import Counter
from pathlib import Path

R = Path(sys.argv[1])
E1 = json.loads((R / 'trabajo/e1_ieca.json').read_text(encoding='utf-8'))
UJ = json.loads((R / 'base/datos/unidades.json').read_text(encoding='utf-8'))
UNI, RES, FUE = E1['unidades'], E1['resultados'], E1['fuerzas']
CONSULTA = '2026-12-08'

CONV = {
    '2016': {'id': 'g20160626', 'fecha': '2016-06-26', 'seccionado': 2016, 'corta': 'Generales 2016', 'larga': 'las elecciones generales del 26 de junio de 2016'},
    '2019': {'id': 'g20191110', 'fecha': '2019-11-10', 'seccionado': 2019, 'corta': 'Generales nov. 2019', 'larga': 'las elecciones generales del 10 de noviembre de 2019'},
}
# tabla de candidaturas: nombre literal de la fuente -> id de candidatura y familia (None = no se compara: «Resto» agrupa varias)
CAND = {'PP': ('pp', 'pp'), 'PSOE': ('psoe', 'psoe'), 'UNIDOS PODEMOS': ('up', 'up'), 'UNIDAS PODEMOS': ('up', 'up'),
        'CIUDADANOS': ('cs', 'cs'), 'VOX': ('vox', 'vox'), 'MÁS PAÍS-ANDALUCÍA': ('mp', 'mp'), 'Resto': ('resto', None)}
FAM = [
    {'id': 'pp', 'nombre': 'PP', 'sigla': 'PP'},
    {'id': 'psoe', 'nombre': 'PSOE', 'sigla': 'PSOE'},
    {'id': 'vox', 'nombre': 'VOX', 'sigla': 'VOX'},
    {'id': 'up', 'nombre': 'Unidos Podemos / Unidas Podemos', 'sigla': 'UP'},
    {'id': 'cs', 'nombre': 'Ciudadanos', 'sigla': 'Cs'},
    {'id': 'mp', 'nombre': 'Más País-Andalucía', 'sigla': 'Más País'},
]
# estado de cada familia en cada convocatoria cuando no tiene columna propia o no concurrió
NOTAS_FAM = {
    ('vox', 'g20160626'): ('en_resto', 'la exportación del IECA de 2016 no trae VOX como columna propia: sus votos, si los hubo, están en «Resto»'),
    ('mp', 'g20160626'): ('no_concurrio', 'no concurrió'),
    ('mp', 'g20191110'): ('no_concurrio', 'no concurrió en Almería: 0 votos en las 711 unidades de la exportación'),
}

# ---------- distritos que el IECA publica sin sus secciones comparativas
ordin = {u['c'] for u in UNI if u['l'] == 'seccion'}
falta = {}
for a, cv in CONV.items():
    g = {f['properties']['c'] for f in json.loads((R / f'base/geo/seccion_{cv["seccionado"]}.json').read_text())['features']}
    if ordin - g: sys.exit(f'PARADA: secciones del IECA sin geometría en {cv["seccionado"]}: {sorted(ordin - g)}')
    falta[a] = sorted(g - ordin)
parciales = {a: sorted({s[:7] for s in falta[a]}) for a in CONV}

# ---------- municipios por nivel propio: solo niveles que no parten municipios y en los que todo municipio tiene clave
mun = {c: x for c, x in UJ['unidades'].items() if x['l'] == 'municipio'}
niveles = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
origen, fuera = {'provincia': 'fuente', 'municipio': 'fuente', 'distrito': 'fuente', 'seccion': 'fuente'}, {}
for l, n in niveles.items():
    if l in origen: continue
    if n.get('reparte'): fuera[l] = 'parte municipios por secciones de 2026; el seccionado electoral es otro'; continue
    if 'municipio' not in n.get('contiene', []) and not any('municipio' == x for x in n.get('contiene', [])):
        # zonacap y demás niveles que solo se componen de secciones
        if not all(x.get(n['clave']) for x in mun.values()):
            fuera[l] = 'se compone de secciones de 2026, no de municipios enteros'; continue
    if not all(x.get(n['clave']) for x in mun.values()):
        fuera[l] = 'algún municipio no tiene unidad de este nivel'; continue
    origen[l] = 'suma'

def fila(a, c, cand_ids):
    r = RES[a][c]
    return [r['censo'], r['votantes'], r['nulos'], r['blancos'], r['candidaturas']] + [FUE[a][c].get(n, None) for n in cand_ids]

ctrl = {}
for a, cv in CONV.items():
    nombres = list(FUE[a]['04'].keys())
    cands = [{'id': CAND[n][0], 'nombre': n, 'familia': CAND[n][1], **({'agregado': True} if n == 'Resto' else {})} for n in nombres
             if not (n == 'MÁS PAÍS-ANDALUCÍA')]
    cand_lit = [x['nombre'] for x in cands]
    campos = ['censo', 'votantes', 'nulos', 'blancos', 'votos_candidaturas'] + ['v_' + x['id'] for x in cands]
    val = {'provincia': {}, 'municipio': {}, 'distrito': {}, 'seccion': {}, 'comparativa': {}}
    for u in UNI:
        lv = {'seccion_comparativa': 'comparativa', 'distrito_comparativo': 'comparativa'}.get(u['l'], u['l'])
        val[lv][u['c']] = fila(a, u['c'], cand_lit)
    # agregados propios: suma de los recuentos de sus municipios (sin secreto estadístico: cobertura 100 %)
    for l, o in origen.items():
        if o != 'suma': continue
        k = niveles[l]['clave']; V = val.setdefault(l, {})
        for c, x in mun.items():
            t = V.setdefault(x[k], [0] * len(campos))
            for i, v in enumerate(val['municipio'][c]): t[i] += v
    # control: las sumas propias suman la provincia
    for l, o in origen.items():
        if o == 'suma':
            s = [sum(v[i] for v in val[l].values()) for i in range(len(campos))]
            if s != val['provincia']['04']: sys.exit(f'PARADA: {l} {a} no suma la provincia')
    D = {
        'esquema': '1.1',
        'convocatoria': {'id': cv['id'], 'tipo': 'generales', 'camara': 'Congreso', 'fecha': cv['fecha'],
                         'resultado': {'estado': 'definitiva', 'fuente': 'IECA', 'fecha': None}},
        'procedencia': {
            'fuente': 'Instituto de Estadística y Cartografía de Andalucía (IECA), resultados de elecciones generales por seccionado comparativo, Almería',
            'ficheros': ['ieca_export (1).txt (resultados generales)', 'ieca_export (2).txt (fuerzas políticas)'],
            'aportado': CONSULTA,
            'correcciones': ['La primera fila «2016;Resto» de cada una de las 711 unidades del fichero de fuerzas políticas es de 2019: '
                             'reetiquetada; solo así suman las fuerzas «Votos a candidaturas» de 2019 en las 711 unidades.',
                             'El fichero no trae censo ni votantes: votantes = votos a candidaturas + blancos + nulos; censo = votantes + abstenciones.',
                             'Las columnas «Diferencia» y «Diferencia (%)» del IECA se ignoran.'],
            'cera': 'El total provincial del IECA excluye el voto de residentes ausentes (CERA), que no se asigna a secciones; no hay total CERA en el fichero.',
            'casado': {'seccionado': cv['seccionado'], 'probados': ({'2016': 100.0} if a == '2016' else {'2019': 100.0, '2020': 100.0}),
                       'nota': '450 de 450 secciones ordinarias' + ('; los seccionados de 2019 y 2020 tienen el mismo conjunto de códigos' if a == '2019' else '')},
        },
        'candidaturas': cands,
        'campos': campos,
        'valores': val,
        'origen': {**{l: o for l, o in origen.items()}, 'comparativa': 'fuente'},
        'parciales': {'distrito': {d: f'el IECA publica este distrito sin sus secciones comparativas ({", ".join(s for s in falta[a] if s[:7] == d)})' for d in parciales[a]}},
        'comparativas': {u['c']: {'nombre': u['n'], 'municipio': u['m'], 'secciones': None if u['l'] == 'seccion_comparativa' else [],
                                   'tipo': u['l'], 'composicion': 'pendiente (P11, censos por mesa)'} for u in UNI if u['m']},
        'secciones_en_comparativas': falta[a],
    }
    out = R / 'aporte/datos/elec' / f'{cv["id"]}.json'
    out.write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    # control de criterios
    fz = Counter()
    for c in ordin:
        x = {k: v for k, v in FUE[a][c].items() if k != 'Resto'}; m = max(x.values()); t = [k for k, v in x.items() if v == m]
        fz['empate' if len(t) > 1 else t[0]] += 1
    p = RES[a]['04']
    ctrl[cv['id']] = {'censo': p['censo'], 'participacion': round(100 * p['votantes'] / p['censo'], 2), 'fuerza_secciones': dict(fz),
                      'base_pequena_secciones': sum(1 for c in ordin if RES[a][c]['censo'] < 500), 'censo_min_seccion': min(RES[a][c]['censo'] for c in ordin),
                      'censo_comparativas': sum(RES[a][u['c']]['censo'] for u in UNI if u['l'] == 'seccion_comparativa'),
                      'secciones_en_comparativas': falta[a], 'distritos_parciales': parciales[a], 'casadas': len(ordin), 'bytes': out.stat().st_size}

# ---------- familias y aporte al manifiesto
ids = {a: CONV[a]['id'] for a in CONV}
fams = []
for f in FAM:
    nombres, estados = [], {}
    for a, cid in ids.items():
        lit = [n for n in FUE[a]['04'] if CAND.get(n, (None, None))[1] == f['id']]
        if (f['id'], cid) in NOTAS_FAM: estados[cid] = dict(zip(('estado', 'nota'), NOTAS_FAM[(f['id'], cid)]))
        elif lit: nombres.append({'conv': cid, 'nombre': lit[0]})
        else: sys.exit(f'PARADA: familia {f["id"]} sin nombre ni estado en {cid}')
    fams.append({**f, 'nombres': nombres, 'estados': estados})
(R / 'aporte/familias.json').write_text(json.dumps(fams, ensure_ascii=False, indent=1), encoding='utf-8')

virt = ['epar', 'eabs', 'eblc', 'enul', 'ecen', 'efue'] + ['ep' + f['id'] for f in FAM]
per = [{'id': CONV[a]['id']} for a in CONV]
fich = {k: {'fuente': 'elec', 'virtual': 'elec', 'tabla': 'IECA', 'periodos': per, 'anios': [], 'agregado_propio': [], 'consulta': CONSULTA, 'aportado': CONSULTA,
            **({'escala': 'categorica', 'categorias': [{'id': f['id'], 'nombre': f['sigla']} for f in FAM]} if k == 'efue' else {})} for k in virt}
ap = {
    'fuente': {
        'fuente': 'Instituto de Estadística y Cartografía de Andalucía (IECA), resultados de las elecciones generales (Congreso) por seccionado comparativo, provincia de Almería, ficheros aportados el 8 de diciembre de 2026',
        'pie': 'Elecciones: IECA, generales de 2016 y de noviembre de 2019 por seccionado comparativo, sin voto CERA',
        'notas': [
            'En la exportación de fuerzas políticas del IECA, la primera fila «2016;Resto» de cada unidad pertenece a 2019; se ha reetiquetado porque solo así las fuerzas suman los votos a candidaturas de 2019 en las 711 unidades.',
            'El IECA no publica el censo ni los votantes: se obtienen como votos a candidaturas más blancos más nulos (votantes) y votantes más abstenciones (censo).',
            'El total provincial excluye el voto de residentes ausentes (CERA), que no se asigna a secciones; por eso no coincide con el escrutinio oficial de la circunscripción.',
            'El IECA agrupa en «secciones comparativas» las secciones que no puede comparar entre convocatorias: 5 en Almería capital y 1 en El Ejido. Sus votos cuentan en el municipio y en los niveles superiores, pero no en ninguna sección ni en su distrito; las secciones que agrupan figuran como «no procede», con su motivo. Su composición por secciones está pendiente: se deducirá igualando censos con los resultados por mesa.',
            'Por la misma razón, los distritos 01-06, 01-07 y 01-08 de Almería y 01 de El Ejido se publican sin las secciones comparativas: no casan con el contorno del distrito y figuran como «no procede».',
            '«Resto» agrupa candidaturas sin columna propia: no compite como fuerza más votada ni se compara entre convocatorias.',
            'Niveles propios: suma de los recuentos de sus municipios. Arciprestazgos, zonas de servicios sociales y zonas de la capital no se ofrecen porque parten municipios con el seccionado de 2026.',
        ],
        'convocatorias': [{'id': CONV[a]['id'], 'tipo': 'generales', 'fecha': CONV[a]['fecha'], 'fichero': f'datos/elec/{CONV[a]["id"]}.json',
                           'fuente_fichero': 'IECA, ieca_export (1) y (2)', 'aportado': CONSULTA, 'seccionado': CONV[a]['seccionado'],
                           'casado_txt': f'450 de 450 secciones ordinarias casadas; {len(falta[a])} secciones del seccionado en comparativas'} for a in CONV],
        'familias': fams,
        'fuera': fuera,
        'casado': {lv: {CONV[a]['id']: {'seccionado': CONV[a]['seccionado'], 'fichero': f'geo/{lv}_{CONV[a]["seccionado"]}.json', 'ratio': 100.0}
                        for a in CONV} for lv in ('seccion', 'distrito')},
    },
    'periodos': {CONV[a]['id']: {'fecha': CONV[a]['fecha'], 'corta': CONV[a]['corta'], 'larga': CONV[a]['larga']} for a in CONV},
    'ficheros': fich,
}
(R / 'aporte/elec_manifiesto.json').write_text(json.dumps(ap, ensure_ascii=False, indent=1), encoding='utf-8')
(R / 'aporte/elec_origen.json').write_text(json.dumps({l: ('ine' if o == 'fuente' else 'propio') for l, o in origen.items()}, ensure_ascii=False), encoding='utf-8')
(R / 'trabajo/e2_control.json').write_text(json.dumps({'criterios': ctrl, 'origen': origen, 'fuera': fuera}, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps({'criterios': ctrl, 'origen': origen, 'fuera': fuera}, ensure_ascii=False, indent=1))
