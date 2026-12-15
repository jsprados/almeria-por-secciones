"""Lugar de nacimiento respecto a la residencia (INE, Censo Anual de Población, tabla 69108), 1 de enero de 2021 a 2026,
en todos los ámbitos del atlas. Sustituye a la fuente IECA/SIMA de lnmm, lnmp, lnpc y lnoc (decisión de Juanse, 14-12-2026):
los recuentos de 2021 a 2025 son idénticos a los de SIMA en todas las unidades y 69108 añade 2026.
Uso: python3 -I build_lugar_69108.py SITIO FICHERO_69108 SALIDA_DATOS SALIDA_CONTROL
Reglas (las de build_estudios.py): sección, municipio y provincia con el valor del INE; distrito y ámbitos propios suman los
recuentos de sus secciones; porcentaje después de sumar. Pertenencia: datos/unidades.json o, si la sección ya no existe, la de
su municipio. Control por unidad y año: la población (cpob) de las secciones sumadas debe ser igual a la de cpob de la unidad."""
import json, sys, collections
S, SRC, OUT, CTRL = sys.argv[1:5]
HOY = '2026-12-14'
rd = lambda k: json.load(open(f'{S}/datos/{k}.json'))
UJ = rd('unidades'); U = UJ['unidades']
LVS = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
CPOB = rd('cpob'); YC = CPOB['anios']; LEVELS = list(CPOB['valores'])
Y = [2021, 2022, 2023, 2024, 2025, 2026]
CAT = {'t': 'Total', 'mm': 'Mismo municipio al de residencia', 'mp': 'Distinto municipio de la misma provincia',
       'pc': 'Distinta provincia de la misma comunidad', 'oc': 'Distinta comunidad', 'ex': 'Nacido en el extranjero o en antiguos territorios españoles'}
INV = {v: k for k, v in CAT.items()}
R = {}
for s in json.load(open(SRC)):
    md = {m['T3_Variable']: m for m in s['MetaData']}
    assert s['T3_Unidad'] == 'Personas'
    if md['Sexo']['Nombre'] != 'Total': continue
    geo = md.get('Secciones') or md.get('Municipios') or md.get('Provincias')
    k = INV[md['Relacion entre lugar de nacimiento y residencia']['Nombre']]
    for x in s['Data']:
        assert x['Valor'] is not None and not (set(x) - {'Fecha', 'T3_TipoDato', 'T3_Periodo', 'Anyo', 'Valor'})
        R.setdefault((geo['Codigo'], x['Anyo']), {})[k] = x['Valor']
for key, d in R.items():
    assert set(d) == set(CAT), key
    assert abs(sum(d[k] for k in CAT if k != 't') - d['t']) < .5, key
SECS = sorted({c for c, _ in R if len(c) == 10})
def unidad(s, lv):
    if lv == 'seccion': return s
    if lv == 'distrito': return s[:7]
    if lv == 'municipio': return s[:5]
    if lv == 'provincia': return '04'
    k = LVS[lv]['clave']
    if s in U and U[s].get(k): return U[s][k]
    if s in U: return None
    return U.get(s[:5], {}).get(k)
cps = lambda lv, u, y: (CPOB['valores'][lv].get(u) or [[None, 'sin_dato']] * len(YC))[YC.index(y)]
MIEM = {lv: {y: collections.defaultdict(list) for y in Y} for lv in LEVELS}
for y in Y:
    for s in SECS:
        if (s, y) not in R: continue
        for lv in LEVELS:
            u = unidad(s, lv)
            if u: MIEM[lv][y][u].append(s)
INFO = collections.Counter(); DIF = []
NC = [None, 'no_calculable', 'las secciones de la unidad no se pueden asignar en el seccionado de ese año sin prorrateo; este indicador no se prorratea']
def suma(lv, u, y):
    ref = cps(lv, u, y)
    if ref[1] != 'dato': INFO['cpob_no_dato'] += 1; return None, list(ref)
    if lv in ('seccion', 'municipio', 'provincia'):
        d = R.get((u, y))
        if d is None: return None, [None, 'sin_dato']
        if abs(d['t'] - ref[0]) > .5: INFO['ine_distinto_de_cpob'] += 1; DIF.append((lv, u, y, ref[0], d['t']))
        INFO['ine'] += 1; return d, None
    mm = MIEM[lv][y].get(u, [])
    pob = sum(R[(s, y)]['t'] for s in mm)
    if not mm or abs(pob - ref[0]) > .5:
        INFO['control_falla'] += 1; DIF.append((lv, u, y, ref[0], pob)); return None, NC
    d = collections.Counter()
    for s in mm: d.update(R[(s, y)])
    INFO['control_ok'] += 1; return d, None
IND = {'lnmm': ('mm', 'Población nacida en el mismo municipio de residencia', 'Nacida en el mismo municipio de residencia'),
       'lnmp': ('mp', 'Población nacida en otro municipio de la misma provincia', 'Nacida en otro municipio de la misma provincia'),
       'lnpc': ('pc', 'Población nacida en otra provincia de Andalucía', 'Nacida en otra provincia de la misma comunidad (Andalucía)'),
       'lnoc': ('oc', 'Población nacida en otra comunidad autónoma', 'Nacida en otra comunidad autónoma')}
OUT_ = {k: {lv: {} for lv in LEVELS} for k in IND}
for lv in LEVELS:
    for u in CPOB['valores'][lv]:
        rows = {k: [] for k in IND}
        for y in Y:
            d, st = suma(lv, u, y)
            for k, (c, *_) in IND.items():
                if d is None: rows[k].append(st)
                elif not d['t']: rows[k].append([None, 'no_calculable', 'población 0'])
                else: rows[k].append([round(100 * d[c] / d['t'], 2), 'dato', int(d[c])])
        for k in IND:
            if any(r[1] != 'sin_dato' for r in rows[k]): OUT_[k][lv][u] = rows[k]
AGR = ('Sección, municipio y provincia con el valor del INE; distrito y ámbitos propios, suma de los recuentos de sus secciones (agregado propio), y porcentaje después de sumar. '
       'Pertenencia de las secciones: la de datos/unidades.json o, si la sección ya no existe, la de su municipio. Control: la población (cpob) de las secciones sumadas debe ser igual a la publicada en cpob para la unidad y el año; si no, no se calcula (no se prorratea).')
for k, (c, ind, der) in IND.items():
    p = {'fuente': 'INE, Censo Anual de Población (CAP), resultados por secciones censales', 'tabla': '69108',
         'contenido': 'población por sexo y relación entre lugar de nacimiento y de residencia',
         'indicador': ind, 'unidad': 'porcentaje', 'unidad_fichero': 'Personas (recuentos; el indicador es derivado)', 'niveles': LEVELS, 'anios': Y,
         'referencia': '1 de enero de cada año', 'consulta': HOY,
         'fichero_origen': f'69108.json, aportado por el usuario el {HOY} (el fichero no trae fecha de descarga; la consulta se fecha con su entrega; en www.ine.es la tabla muestra 2021 a 2026 el mismo día)',
         'derivado': f'{der} entre población total, por 100; el tercer elemento es el recuento.', 'agregados': AGR,
         'casado': 'El dato a 1 de enero del año t casa con el seccionado del año t; 2025 y 2026 con el de 2026, como el resto del Censo del atlas (códigos idénticos a cpob cada año).',
         'fuente_anterior': 'Hasta el 14-12-2026, IECA, SIMA (consultas BADEA 66699, 80368, 112061, 120397 y 120421), 2021 a 2025: sus recuentos son idénticos a los de 69108 en todas las secciones, municipios y provincia.',
         'calculado': f'atlas-censo1412/scripts/build_lugar_69108.py, {HOY}'}
    json.dump({'procedencia': p, 'anios': Y, 'valores': {lv: dict(sorted(OUT_[k][lv].items())) for lv in LEVELS}},
              open(f'{OUT}/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# control: los cuatro porcentajes más nacidos fuera suman 100; totales provinciales
EST = {k: {lv: [dict(collections.Counter(v[j][1] for v in OUT_[k][lv].values())) for j in range(len(Y))] for lv in ('seccion', 'distrito', 'municipio', 'comarca', 'provincia')} for k in IND}
tot = {y: {k: R[('04', y)][k] for k in CAT} for y in Y}
json.dump({'info': dict(INFO), 'fallos_control': DIF, 'estados': EST, 'totales_provincia': tot}, open(CTRL, 'w'), ensure_ascii=False, indent=1)
print(dict(INFO)); print('fallos', len(DIF), DIF[:5]); print('lnmm secc', EST['lnmm']['seccion']); print(tot[2026])
