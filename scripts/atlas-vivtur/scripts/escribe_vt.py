"""Escribe datos/vt*.json y añade la fuente «vt» al manifiesto y a comprobaciones. Uso: python3 -I escribe_vt.py SITIO_BASE vt_interno.json SALIDA_SITIO"""
import json, sys, copy, collections, hashlib, glob, os
B, INT, OUT = sys.argv[1:4]
d = json.load(open(INT)); O = d['OUTV']; R = d['R']; EXT = d['EXT']
HOY = '2026-12-13'
PER = ['vt202102', 'vt202202', 'vt202302', 'vt202402', 'vt202505', 'vt202605']; NUEVO = PER[3:]
PERD = {'vt202102': ('2021-02', 'Feb. 2021', 'febrero de 2021'), 'vt202202': ('2022-02', 'Feb. 2022', 'febrero de 2022'), 'vt202302': ('2023-02', 'Feb. 2023', 'febrero de 2023'),
        'vt202402': ('2024-02', 'Feb. 2024', 'febrero de 2024'), 'vt202505': ('2025-05', 'May. 2025', 'mayo de 2025'), 'vt202605': ('2026-05', 'May. 2026', 'mayo de 2026')}
FU = 'INE, estadística experimental «Medición del número de viviendas turísticas en España y su capacidad», tabla 5 (distritos y secciones censales)'
ORIG = 'exp_viv_turistica_tabla5_{FEB2021,FEB2022,FEB2023,FEB2024,MAY2025,MAY2026}_almeria.csv, aportados por el usuario el 2026-12-13 (los ficheros no traen fecha de descarga; la consulta se fecha con su entrega)'
CAS = 'Febrero de 2024, mayo de 2025 y mayo de 2026 casan con el seccionado de 2024: 462 de 462 secciones y 144 de 144 distritos. Febrero de 2024 trae además 8 secciones y 5 distritos de códigos extinguidos antes de 2024, todos con 0 viviendas turísticas, que se dejan fuera. Febrero de 2021, 2022 y 2023 usan un seccionado anterior a 2016 (423 secciones; 4 códigos que no están en ningún seccionado cargado y sin Balanegra, segregada de Berja en 2015): no se dibujan por sección ni distrito.'
AGR = 'La tabla 5 no trae municipio ni niveles superiores: son agregados propios. Viviendas y plazas: suma de las secciones (de 2024 a 2026) o de los distritos de cada municipio (de 2021 a 2023, solo municipios enteros; Berja y Balanegra no se separan). Pertenencia de las secciones del seccionado de 2024: la de datos/unidades.json o, si la sección ya no existe, la de su municipio; control: la población del Censo de 2024 de las secciones asignadas debe ser igual a la de la unidad; si no, no se calcula (no se prorratea).'
DEF = {
 'vtp': ('Viviendas turísticas sobre el total de viviendas', 'porcentaje', 'Porcentaje (valor del INE: viviendas turísticas entre el total de viviendas de la unidad, por 100)', None, 'No se agrega: el INE no publica el total de viviendas de la unidad y en las áreas sin viviendas turísticas no se puede deducir. Solo sección y distrito, con el valor del INE.'),
 'vtn': ('Viviendas turísticas', 'viviendas', 'Viviendas', None, AGR),
 'vtpl': ('Plazas en viviendas turísticas', 'plazas', 'Plazas', None, AGR),
 'vtpv': ('Plazas por vivienda turística', 'plazas por vivienda', 'Plazas', 'Sección y distrito: plazas entre viviendas turísticas, como el INE (el cociente de los recuentos coincide con su valor en las 3 ediciones). Agregados: suma de plazas entre suma de viviendas. Sin viviendas turísticas, no procede.', AGR),
 'vtd': ('Viviendas turísticas por km²', 'viviendas por km²', 'Viviendas (recuento; la densidad es derivada)', 'Viviendas turísticas entre la superficie de la unidad (EPSG:3035): sección y distrito, la del seccionado de 2024 con el que casa la tabla; municipio y niveles superiores, la del límite de 2026 (datos/unidades.json).', AGR)}
os.makedirs(f'{OUT}/datos', exist_ok=True)
for k, (ind, uni, ufi, der, agr) in DEF.items():
    pers = NUEVO if k == 'vtp' else PER
    sl = slice(3, 6) if k == 'vtp' else slice(0, 6)
    niv = [lv for lv in O[k] if O[k][lv]]
    pr = {'fuente': FU, 'tabla': '5', 'indicador': ind, 'unidad': uni, 'unidad_fichero': ufi, 'niveles': niv, 'periodos': [{'id': p, 'referencia': PERD[p][2]} for p in pers],
          'consulta': HOY, 'fichero_origen': ORIG, 'casado': CAS, 'agregados': agr, 'calculado': f'atlas-vivtur/scripts/build_vt.py y escribe_vt.py, {HOY}',
          'nota': 'Estadística experimental del INE. Las ediciones de febrero y las de mayo no son del mismo mes: la diferencia entre ellas puede recoger estacionalidad.'}
    if der: pr['derivado'] = der
    if k == 'vtp': pr['secreto'] = 'Secreto estadístico: el INE oculta el porcentaje (no el número de viviendas ni sus plazas) en 8 secciones y 1 distrito en febrero de 2024 y en 7 secciones en mayo de 2025 y de 2026.'
    out = {'procedencia': pr, 'periodos': [{'id': p} for p in pers], 'anios': [], 'valores': {lv: {u: v[sl] for u, v in sorted(O[k][lv].items())} for lv in niv}}
    json.dump(out, open(f'{OUT}/datos/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# manifiesto
M = json.load(open(f'{B}/datos/manifiesto.json'))
for p, (f, c, l) in PERD.items(): M['periodos'][p] = {'fecha': f, 'corta': c, 'larga': l}
for k in DEF:
    pers = NUEVO if k == 'vtp' else PER
    M['ficheros'][k] = {'fuente': 'vt', 'tabla': '5', 'periodos': [{'id': p} for p in pers], 'anios': [], 'agregado_propio': [], 'consulta': HOY, 'aportado': HOY}
cas = {lv: {p: {'seccionado': 2024, 'fichero': f'geo/{lv}_2024.json', 'ratio': 100.0, 'codigos_identicos': True} for p in NUEVO} for lv in ('seccion', 'distrito')}
M['fuentes']['vt'] = {'fuente': FU, 'tablas': [{'tabla': '5', 'ficheros': list(DEF)}], 'periodos': PER, 'consulta': [HOY], 'aportado': [HOY], 'casado': cas,
  'pie': 'Viviendas turísticas: INE, estadística experimental «Medición del número de viviendas turísticas en España y su capacidad», tabla 5 (distritos y secciones), febrero de 2021 a 2024 y mayo de 2025 y 2026, ficheros aportados el 13 de diciembre de 2026',
  'no_casado': {p: 'seccionado anterior a 2016, no cargado' for p in PER[:3]}, 'base_poblacion': 'Censo Anual de Población a 1 de enero: sección y distrito, 2024 (el seccionado de la tabla) en las tres ediciones; municipio y niveles superiores, el año de la edición.'}
json.dump(M, open(f'{OUT}/datos/manifiesto.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# comprobaciones
C = json.load(open(f'{B}/datos/comprobaciones.json'))
C['viv_turistica'] = {'fuente': FU, 'ficheros': ORIG, 'casado': [
   {'periodo': 'vt202102', 'secciones': 423, 'distritos': 147, 'seccionado': 'anterior a 2016 (no cargado)', 'mejor_casado': 'Secciones_2016 a 2021: 419 de 423 (99,05 %); 4 códigos en ningún seccionado cargado (0401301004, 0402902003, 0405305001, 0405305003); 44 secciones de 2021 sin dato; sin Balanegra (04904)'},
   {'periodo': 'vt202202', 'igual_que': 'vt202102'}, {'periodo': 'vt202302', 'igual_que': 'vt202102'},
   {'periodo': 'vt202402', 'secciones': 470, 'distritos': 149, 'seccionado': 2024, 'casadas': 462, 'en_geometria': 462, 'fuera_extinguidos_con_0': EXT['vt202402'], 'distritos_fuera_extinguidos_con_0': EXT['vt202402_distritos'], 'ratio_geometria': 100.0},
   {'periodo': 'vt202505', 'secciones': 462, 'distritos': 144, 'seccionado': 2024, 'casadas': 462, 'ratio': 100.0},
   {'periodo': 'vt202605', 'secciones': 462, 'distritos': 144, 'seccionado': 2024, 'casadas': 462, 'ratio': 100.0, 'nota': 'con el seccionado de 2026 casarían 461 de 462; la tabla usa el de 2024'}],
  'control_secciones_distrito': 'En las 6 ediciones, viviendas y plazas de las secciones suman las de su distrito en todos los distritos.',
  'totales_provincia': {p: {'viviendas': O['vtn']['provincia']['04'][i][0], 'plazas': O['vtpl']['provincia']['04'][i][0]} for i, p in enumerate(PER)},
  'secreto': {p: {'secciones_porcentaje_oculto': sorted(c for c, v in R[p]['sec'].items() if v['pct'] is None), 'distritos_porcentaje_oculto': sorted(c for c, v in R[p]['dis'].items() if v['pct'] is None)} for p in NUEVO},
  'sin_viviendas': {p: {'secciones': sum(1 for v in R[p]['sec'].values() if v['vt'] == 0), 'distritos': sum(1 for v in R[p]['dis'].values() if v['vt'] == 0)} for p in PER}}
json.dump(C, open(f'{OUT}/datos/comprobaciones.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('ok', {k: os.path.getsize(f'{OUT}/datos/{k}.json') for k in DEF})
