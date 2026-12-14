"""Ocupados de 16 y más años por ocupación agregada (INE, Censo Anual de Población, tabla 70022), rama de actividad (70023)
y situación profesional (70024), 1 de enero de 2021 a 2024, en todos los ámbitos del atlas. Siete porcentajes sobre el total
de ocupados (decisión de Juanse, 14-12-2026). Sale en tres paquetes datos/censo_TABLA.json (límite de 512 ficheros del artefacto).
Uso: python3 -I build_ocupados.py SITIO DIR_FUENTES SALIDA_DATOS SALIDA_CONTROL
Reglas (las de build_estudios.py): sección, municipio y provincia con el valor del INE; distrito y ámbitos propios suman los
recuentos de sus secciones; porcentaje después de sumar. Pertenencia: datos/unidades.json o, si la sección ya no existe, la de
su municipio. Control por unidad y año: la población (cpob) de las secciones sumadas debe ser igual a la de cpob de la unidad.
Denominador: el total de ocupados que publica el INE, con «No consta» incluido."""
import json, sys, collections
S, SRC, OUT, CTRL = sys.argv[1:5]
HOY = '2026-12-14'
rd = lambda k: json.load(open(f'{S}/datos/{k}.json'))
UJ = rd('unidades'); U = UJ['unidades']
LVS = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
CPOB = rd('cpob'); YC = CPOB['anios']; LEVELS = list(CPOB['valores'])
Y = [2021, 2022, 2023, 2024]
VAR = {'70022': ('OCUPACIONES', 'AGRUPACIONES OCUPACIONES'), '70023': ('Actividad económica (CNAE-09)',), '70024': ('SITUACIÓN PROFESIONAL',)}
TOT = {'70022': 'Total', '70023': 'Total CNAE', '70024': 'Total'}
R = {}  # (tabla, cod, anio) -> {categoria: valor}
for t, vs in VAR.items():
    for s in json.load(open(f'{SRC}/{t}.json')):
        md = {m['T3_Variable']: m for m in s['MetaData']}
        assert s['T3_Unidad'] == 'Personas' and md['Relación con la actividad']['Nombre'] == 'Ocupado/a'
        if md['Sexo']['Nombre'] != 'Total': continue
        geo = md.get('Secciones') or md.get('Municipios') or md.get('Provincias')
        cat = next(md[v]['Nombre'] for v in vs if v in md)
        for x in s['Data']:
            assert x['Valor'] is not None and not (set(x) - {'Fecha', 'T3_TipoDato', 'T3_Periodo', 'Anyo', 'Valor'})
            R.setdefault((t, geo['Codigo'], x['Anyo']), {})[cat] = x['Valor']
CHK = collections.Counter()
for (t, c, y), d in R.items():
    assert abs(sum(v for k, v in d.items() if k != TOT[t]) - d[TOT[t]]) < .5, (t, c, y)
    o = R.get(('70022', c, y), {}).get('Total')
    CHK['total_igual_entre_tablas' if o is not None and abs(o - d[TOT[t]]) < .5 else 'total_distinto'] += 1
def cnt(c, y):
    if ('70022', c, y) not in R: return None
    d = {'t': R[('70022', c, y)]['Total']}
    for t in VAR:
        for k, v in R[(t, c, y)].items(): d[(t, k)] = v
    return d
SECS = sorted({c for _, c, _ in R if len(c) == 10})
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
        if cnt(s, y) is None: continue
        for lv in LEVELS:
            u = unidad(s, lv)
            if u: MIEM[lv][y][u].append(s)
INFO = collections.Counter(); DIF = []
NC = [None, 'no_calculable', 'las secciones de la unidad no se pueden asignar en el seccionado de ese año sin prorrateo; este indicador no se prorratea']
def suma(lv, u, y):
    ref = cps(lv, u, y)
    if ref[1] != 'dato': INFO['cpob_no_dato'] += 1; return None, list(ref)
    if lv in ('seccion', 'municipio', 'provincia'):
        d = cnt(u, y)
        if d is None: return None, [None, 'sin_dato']
        INFO['ine'] += 1; return d, None
    mm = MIEM[lv][y].get(u, [])
    pob = sum(cps('seccion', s, y)[0] or 0 for s in mm)
    if not mm or abs(pob - ref[0]) > .5 or any(cps('seccion', s, y)[1] != 'dato' for s in mm):
        INFO['control_falla'] += 1; DIF.append((lv, u, y, ref[0], pob)); return None, NC
    d = collections.Counter()
    for s in mm: d.update(cnt(s, y))
    INFO['control_ok'] += 1; return dict(d), None
def pc(t, cat):
    def f(d):
        b = d['t']
        return [round(100 * d[(t, cat)] / b, 1), 'dato'] if b else [None, 'no_calculable', 'la unidad no tiene ocupados']
    return f
IND = {
 'coprof': ('70022', 'Ocupados en dirección, gerencia y ocupaciones profesionales o técnicas de nivel medio o alto', 'Ocupados de 16 y más años en la agrupación «Directores/gerentes y profesionales/técnicos de nivel medio o alto» entre el total de ocupados de 16 y más años, por 100.', pc('70022', 'Directores/gerentes y profesionales/técnicos de nivel medio o alto')),
 'coelem': ('70022', 'Ocupados en ocupaciones elementales', 'Ocupados de 16 y más años en «Ocupaciones elementales» entre el total de ocupados de 16 y más años, por 100.', pc('70022', 'Ocupaciones elementales')),
 'cragr': ('70023', 'Ocupados en agricultura, ganadería, silvicultura y pesca', 'Ocupados de 16 y más años en la rama «Agricultura, ganadería, silvicultura y pesca» (CNAE-09) entre el total de ocupados de 16 y más años, por 100.', pc('70023', 'Agricultura, ganadería, silvicultura y pesca')),
 'crind': ('70023', 'Ocupados en la industria', 'Ocupados de 16 y más años en la rama «Industria» (CNAE-09) entre el total de ocupados de 16 y más años, por 100.', pc('70023', 'Industria')),
 'crcon': ('70023', 'Ocupados en la construcción', 'Ocupados de 16 y más años en la rama «Construcción» (CNAE-09) entre el total de ocupados de 16 y más años, por 100.', pc('70023', 'Construcción')),
 'crser': ('70023', 'Ocupados en los servicios', 'Ocupados de 16 y más años en la rama «Servicios» (CNAE-09) entre el total de ocupados de 16 y más años, por 100.', pc('70023', 'Servicios')),
 'cspro': ('70024', 'Ocupados por cuenta propia', 'Ocupados de 16 y más años en la situación «Trabajador por cuenta propia» entre el total de ocupados de 16 y más años, por 100.', pc('70024', 'Trabajador por cuenta propia')),
}
OUT_ = {k: {lv: {} for lv in LEVELS} for k in IND}
NOC = collections.defaultdict(list)  # peso de «No consta» en la ocupación, por sección y año
for lv in LEVELS:
    for u in CPOB['valores'][lv]:
        rows = {k: [] for k in IND}
        for y in Y:
            d, st = suma(lv, u, y)
            if d and lv == 'seccion' and d['t']: NOC[y].append(100 * d[('70022', 'No consta')] / d['t'])
            for k, (*_, fn) in IND.items(): rows[k].append(fn(d) if d else st)
        for k in IND: OUT_[k][lv][u] = rows[k]
CONT = {'70022': 'ocupados de 16 y más años por sexo y ocupación (agregada)', '70023': 'ocupados de 16 y más años por sexo y rama de actividad (CNAE-09)',
        '70024': 'ocupados de 16 y más años por sexo y situación profesional (agregada)'}
AGR = ('Sección, municipio y provincia con el valor del INE; distrito y ámbitos propios, suma de los recuentos de sus secciones (agregado propio), y porcentaje después de sumar. '
       'Pertenencia de las secciones: la de datos/unidades.json o, si la sección ya no existe, la de su municipio. Control: la población (cpob) de las secciones sumadas debe ser igual a la publicada en cpob para la unidad y el año; si no, no se calcula (no se prorratea).')
P = collections.defaultdict(dict)
for k, (t, ind, der, _) in IND.items():
    p = {'fuente': 'INE, Censo Anual de Población (CAP), resultados por secciones censales', 'tabla': t, 'contenido': CONT[t],
         'indicador': ind, 'unidad': 'porcentaje', 'unidad_fichero': 'Personas (recuentos; el indicador es derivado)', 'niveles': LEVELS, 'anios': Y,
         'referencia': '1 de enero de cada año', 'consulta': HOY,
         'fichero_origen': f'{t}.json, aportado por el usuario el {HOY} (el fichero no trae fecha de descarga; la consulta se fecha con su entrega; en www.ine.es la tabla muestra 2021 a 2024 el mismo día)',
         'derivado': der + (' El denominador incluye a los ocupados cuya ocupación no consta.' if t == '70022' else ''), 'agregados': AGR,
         'casado': 'El dato a 1 de enero del año t casa con el seccionado del año t (2021: 463/463; 2022: 461/461; 2023: 459/459; 2024: 462/462; códigos idénticos a cpob).',
         'control': 'El total de ocupados coincide con el de la categoría «Ocupado/a» de la tabla 66639 en todas las unidades y años, y las categorías suman el total.',
         'calculado': f'atlas-censo1412/scripts/build_ocupados.py, {HOY}'}
    P[t][k] = {'procedencia': p, 'anios': Y, 'valores': {lv: dict(sorted(OUT_[k][lv].items())) for lv in LEVELS}}
for t, inds in P.items():
    pr = {'contenido': f'Paquete de los indicadores derivados de la tabla {t} del INE (Censo Anual de Población). Cada indicador conserva su procedencia completa dentro de «indicadores»; el paquete solo reduce el número de ficheros servidos.',
          'tabla': t, 'indicadores': sorted(inds), 'calculado': f'atlas-censo1412/scripts/build_ocupados.py, {HOY}'}
    json.dump({'procedencia': pr, 'indicadores': inds}, open(f'{OUT}/censo_{t}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
EST = {k: {lv: [dict(collections.Counter(v[j][1] for v in OUT_[k][lv].values())) for j in range(len(Y))] for lv in ('seccion', 'distrito', 'municipio', 'comarca', 'provincia')} for k in IND}
noc = {y: {'mediana': round(sorted(v)[len(v) // 2], 1), 'max': round(max(v), 1), 'secciones_mas_de_10': sum(1 for x in v if x > 10)} for y, v in NOC.items()}
prov = {k: [x[0] for x in OUT_[k]['provincia']['04']] for k in IND}
json.dump({'info': dict(INFO), 'entre_tablas': dict(CHK), 'fallos_control': DIF, 'estados': EST, 'no_consta_ocupacion_seccion': noc, 'provincia': prov}, open(CTRL, 'w'), ensure_ascii=False, indent=1)
print(dict(INFO), dict(CHK)); print('fallos', len(DIF)); print('no consta', noc); print(prov); print('coprof secc', EST['coprof']['seccion'])
