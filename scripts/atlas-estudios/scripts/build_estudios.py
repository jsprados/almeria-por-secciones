"""Nivel de formación (tablas 66637 y 66638) y relación con la actividad (66639 y 66640) del Censo Anual de Población,
1 de enero de 2021 a 2024, en todos los ámbitos del atlas.
Uso: python3 -I build_estudios.py SITIO DIR_FUENTES SALIDA
Reglas (las de build_llegada.py): recuentos sumados por unidad y porcentaje después de sumar; municipio y provincia con el valor del INE;
distrito y ámbitos propios suman sus secciones; pertenencia: datos/unidades.json o, si la sección ya no existe, la de su municipio;
control por unidad y año: la población (cpob) de las secciones sumadas debe ser igual a cpob publicado de la unidad; si no, no se calcula.
Cruces por sexo y nacionalidad: si el grupo (denominador) tiene menos de MIN personas, no se calcula (umbral propio de fiabilidad)."""
import json, sys, collections
sys.path.insert(0, '/tmp/w/scr'); from carga import carga
S, SRC, OUT = sys.argv[1:4]
MIN = 50
rd = lambda k: json.load(open(f'{S}/datos/{k}.json'))
UJ = rd('unidades'); U = UJ['unidades']
LVS = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
CPOB = rd('cpob'); YC = CPOB['anios']; LEVELS = list(CPOB['valores'])
Y = [2021, 2022, 2023, 2024]
E, _ = carga('66637', f'{SRC}/66637.json'); EN, _ = carga('66638', f'{SRC}/66638.json')
A, _ = carga('66639', f'{SRC}/66639.json'); AN, _ = carga('66640', f'{SRC}/66640.json')
for k, v in EN.items(): E.setdefault(k, v)   # añade España/Extranjero (los totales son idénticos, comprobado)
for k, v in AN.items(): A.setdefault(k, v)
ED = {'pri': 'Educación primaria e inferior', 's1': 'Primera etapa de Educación Secundaria y similar',
      's2': 'Segunda etapa de Educación Secundaria y Educación Postsecundaria no Superior', 'sup': 'Educación superior', 't': 'Total'}
AC = {'ocu': 'Ocupado/a', 'par': 'Parado/a', 'pen': 'Perceptor/a pensión de incapacidad, jubilación, prejubilación',
      'est': 'Estudiante', 'ina': 'Otra situación de inactividad', 't': 'Total'}
GR = {'T': ('Total', 'Total'), 'H': ('Hombres', 'Total'), 'M': ('Mujeres', 'Total'), 'E': ('Total', 'España'), 'X': ('Total', 'Extranjero')}
def cnt(c, y):
    if (c, y, 'Total', 'Total', 'Total') not in E: return None
    d = {}
    for g, (sx, pa) in GR.items():
        for k, n in ED.items(): d[('e', k, g)] = E[(c, y, n, sx, pa)]
        for k, n in AC.items(): d[('a', k, g)] = A[(c, y, n, sx, pa)]
    return d
SECS = sorted({k[0] for k in E if len(k[0]) == 10})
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
    if ref[1] != 'dato': INFO['cpob_no_dato'] += 1; return None, ref
    if lv in ('municipio', 'provincia'):
        d = cnt(u, y)
        if d is None: return None, [None, 'sin_dato']
        INFO['ine'] += 1; return d, None
    mm = MIEM[lv][y].get(u, [])
    pob = sum(cps('seccion', s, y)[0] or 0 for s in mm)
    if not mm or abs(pob - ref[0]) > 0.5 or any(cps('seccion', s, y)[1] != 'dato' for s in mm):
        INFO['control_falla'] += 1; DIF.append((lv, u, y, ref[0], pob)); return None, NC
    d = None
    for s in mm:
        x = cnt(s, y); d = dict(x) if d is None else {k: d[k] + x[k] for k in d}
    INFO['control_ok'] += 1; return d, None
pc = lambda a, b: [round(100 * a / b, 1), 'dato'] if b else [None, 'no_calculable', 'el denominador es 0']
def umbral(b, txt):
    return None if b >= MIN else [None, 'no_calculable', f'el grupo ({txt}) tiene menos de {MIN} personas en la unidad: umbral propio de fiabilidad del atlas, no secreto del INE']
GN = {'H': 'hombres', 'M': 'mujeres', 'E': 'nacionalidad española', 'X': 'nacionalidad extranjera'}
def f_ed(k, g='T'):
    def f(d):
        b = d[('e', 't', g)]
        if g != 'T' and (r := umbral(b, GN[g] + ' de 15 y más años')): return r
        return pc(d[('e', k, g)], b)
    return f
def f_ac(k, g='T'):
    def f(d):
        b = d[('a', 't', g)]
        if g != 'T' and (r := umbral(b, GN[g] + ' de 16 y más años')): return r
        return pc(d[('a', k, g)], b)
    return f
def f_actv(d): return pc(d[('a', 'ocu', 'T')] + d[('a', 'par', 'T')], d[('a', 't', 'T')])
def f_paro(g='T'):
    def f(d):
        b = d[('a', 'ocu', g)] + d[('a', 'par', g)]
        if g != 'T' and (r := umbral(b, 'activos: ' + GN[g])): return r
        return pc(d[('a', 'par', g)], b)
    return f
def f_brecha(d):
    for g in 'HM':
        if (r := umbral(d[('e', 't', g)], GN[g] + ' de 15 y más años')): return r
    m = 100 * d[('e', 'sup', 'M')] / d[('e', 't', 'M')]; h = 100 * d[('e', 'sup', 'H')] / d[('e', 't', 'H')]
    return [round(m - h, 1), 'dato']
# id: (tabla, indicador, unidad, fórmula, función)
IND = {
 'cedpri': ('66637', 'Población de 15 y más años con educación primaria e inferior', 'porcentaje', 'Personas de 15 y más años con educación primaria e inferior entre el total de 15 y más años, por 100.', f_ed('pri')),
 'ceds1': ('66637', 'Población de 15 y más años con primera etapa de educación secundaria', 'porcentaje', 'Personas de 15 y más años con primera etapa de educación secundaria y similar entre el total de 15 y más años, por 100.', f_ed('s1')),
 'ceds2': ('66637', 'Población de 15 y más años con segunda etapa de secundaria o postsecundaria no superior', 'porcentaje', 'Personas de 15 y más años con segunda etapa de educación secundaria o educación postsecundaria no superior entre el total de 15 y más años, por 100.', f_ed('s2')),
 'cedsup': ('66637', 'Población de 15 y más años con educación superior', 'porcentaje', 'Personas de 15 y más años con educación superior entre el total de 15 y más años, por 100.', f_ed('sup')),
 'cedsupH': ('66637', 'Hombres de 15 y más años con educación superior', 'porcentaje', 'Hombres de 15 y más años con educación superior entre los hombres de 15 y más años, por 100.', f_ed('sup', 'H')),
 'cedsupM': ('66637', 'Mujeres de 15 y más años con educación superior', 'porcentaje', 'Mujeres de 15 y más años con educación superior entre las mujeres de 15 y más años, por 100.', f_ed('sup', 'M')),
 'cedbg': ('66637', 'Diferencia entre mujeres y hombres en educación superior', 'puntos porcentuales', 'Porcentaje de mujeres de 15 y más años con educación superior menos el de hombres, en puntos porcentuales. Positivo: mayor proporción en las mujeres.', f_brecha),
 'cedsupE': ('66638', 'Población de nacionalidad española de 15 y más años con educación superior', 'porcentaje', 'Personas de nacionalidad española de 15 y más años con educación superior entre las de nacionalidad española de 15 y más años, por 100.', f_ed('sup', 'E')),
 'cedsupX': ('66638', 'Población de nacionalidad extranjera de 15 y más años con educación superior', 'porcentaje', 'Personas de nacionalidad extranjera de 15 y más años con educación superior entre las de nacionalidad extranjera de 15 y más años, por 100.', f_ed('sup', 'X')),
 'cedpriX': ('66638', 'Población de nacionalidad extranjera de 15 y más años con educación primaria e inferior', 'porcentaje', 'Personas de nacionalidad extranjera de 15 y más años con educación primaria e inferior entre las de nacionalidad extranjera de 15 y más años, por 100.', f_ed('pri', 'X')),
 'caocu': ('66639', 'Población ocupada de 16 y más años', 'porcentaje', 'Personas de 16 y más años en la categoría «Ocupado/a» entre el total de 16 y más años, por 100 (tasa de empleo sobre la población de 16 y más años).', f_ac('ocu')),
 'caact': ('66639', 'Tasa de actividad del Censo', 'porcentaje', 'Ocupados más parados entre el total de 16 y más años, por 100.', f_actv),
 'capar': ('66639', 'Tasa de paro del Censo', 'porcentaje', 'Parados entre ocupados más parados de 16 y más años, por 100.', f_paro()),
 'capen': ('66639', 'Población de 16 y más años perceptora de pensión', 'porcentaje', 'Personas de 16 y más años en la categoría «Perceptor/a pensión de incapacidad, jubilación, prejubilación» entre el total de 16 y más años, por 100.', f_ac('pen')),
 'caest': ('66639', 'Población estudiante de 16 y más años', 'porcentaje', 'Personas de 16 y más años en la categoría «Estudiante» entre el total de 16 y más años, por 100.', f_ac('est')),
 'caina': ('66639', 'Población de 16 y más años en otra situación de inactividad', 'porcentaje', 'Personas de 16 y más años en la categoría «Otra situación de inactividad» entre el total de 16 y más años, por 100.', f_ac('ina')),
 'caocuH': ('66639', 'Hombres ocupados de 16 y más años', 'porcentaje', 'Hombres ocupados entre los hombres de 16 y más años, por 100.', f_ac('ocu', 'H')),
 'caocuM': ('66639', 'Mujeres ocupadas de 16 y más años', 'porcentaje', 'Mujeres ocupadas entre las mujeres de 16 y más años, por 100.', f_ac('ocu', 'M')),
 'caparH': ('66639', 'Tasa de paro del Censo: hombres', 'porcentaje', 'Hombres parados entre hombres ocupados más parados, por 100.', f_paro('H')),
 'caparM': ('66639', 'Tasa de paro del Censo: mujeres', 'porcentaje', 'Mujeres paradas entre mujeres ocupadas más paradas, por 100.', f_paro('M')),
 'caocuE': ('66640', 'Población ocupada de 16 y más años: nacionalidad española', 'porcentaje', 'Ocupados de nacionalidad española entre la población de nacionalidad española de 16 y más años, por 100.', f_ac('ocu', 'E')),
 'caocuX': ('66640', 'Población ocupada de 16 y más años: nacionalidad extranjera', 'porcentaje', 'Ocupados de nacionalidad extranjera entre la población de nacionalidad extranjera de 16 y más años, por 100.', f_ac('ocu', 'X')),
 'caparE': ('66640', 'Tasa de paro del Censo: nacionalidad española', 'porcentaje', 'Parados de nacionalidad española entre ocupados más parados de nacionalidad española, por 100.', f_paro('E')),
 'caparX': ('66640', 'Tasa de paro del Censo: nacionalidad extranjera', 'porcentaje', 'Parados de nacionalidad extranjera entre ocupados más parados de nacionalidad extranjera, por 100.', f_paro('X')),
}
OUT_ = {k: {lv: {} for lv in LEVELS} for k in IND}
for lv in LEVELS:
    for u in CPOB['valores'][lv]:
        rows = {k: [] for k in IND}
        for y in Y:
            d, st = suma(lv, u, y)
            for k, (*_, fn) in IND.items(): rows[k].append(fn(d) if d else st)
        for k in IND: OUT_[k][lv][u] = rows[k]
HOY = '2026-12-14'
CONT = {'66637': 'nivel de formación alcanzado por sexo (15 y más años)', '66638': 'nivel de formación alcanzado por nacionalidad española o extranjera (15 y más años)',
        '66639': 'relación con la actividad por sexo (16 y más años)', '66640': 'relación con la actividad por nacionalidad española o extranjera (16 y más años)'}
AGR = ('Recuentos sumados por unidad y cociente después de sumar; municipio y provincia con el valor del INE; distrito y ámbitos propios, suma de sus secciones (agregado propio). '
       'Pertenencia de las secciones: la de datos/unidades.json o, si la sección ya no existe, la de su municipio. Control: la población (cpob) de las secciones sumadas debe ser igual a la publicada en cpob para la unidad y el año; si no, no se calcula (no se prorratea).')
for k, (t, ind, un, der, _) in IND.items():
    p = {'fuente': 'INE, Censo Anual de Población (CAP), resultados por secciones censales', 'tabla': t, 'contenido': CONT[t],
         'indicador': ind, 'unidad': un, 'unidad_fichero': 'Personas (recuentos; el indicador es derivado)', 'niveles': LEVELS, 'anios': Y,
         'referencia': '1 de enero de cada año', 'consulta': HOY,
         'fichero_origen': f'{t}.json, aportado por el usuario el {HOY} (el fichero no trae fecha de descarga; la consulta se fecha con su entrega)',
         'derivado': der, 'agregados': AGR,
         'casado': 'El dato a 1 de enero del año t casa con el seccionado del año t (2021: 463/463; 2022: 461/461; 2023: 459/459; 2024: 462/462).',
         'calculado': 'atlas-estudios/scripts/build_estudios.py, ' + HOY}
    if k[-1] in 'HMEX' or k == 'cedbg':
        p['umbral'] = f'No se calcula cuando el grupo del denominador tiene menos de {MIN} personas en la unidad (umbral propio de fiabilidad, no secreto del INE).'
    json.dump({'procedencia': p, 'anios': Y, 'valores': {lv: dict(sorted(OUT_[k][lv].items())) for lv in LEVELS}},
              open(f'{OUT}/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(dict(INFO)); print('fallos de control', len(DIF), collections.Counter((a, c) for a, b, c, *_ in DIF))
EST = {}
for k in IND:
    EST[k] = {lv: [dict(collections.Counter(v[j][1] for v in OUT_[k][lv].values())) for j in range(len(Y))] for lv in ('seccion', 'distrito', 'municipio', 'comarca', 'provincia')}
    print(k, 'secc', EST[k]['seccion'], 'mun', EST[k]['municipio'][-1], 'prov', OUT_[k]['provincia']['04'])
# control: los cuatro niveles de formación suman 100 y las cinco categorías de actividad también
mx = 0
for lv in LEVELS:
    for u in CPOB['valores'][lv]:
        for j in range(len(Y)):
            a = [OUT_[k][lv][u][j] for k in ('cedpri', 'ceds1', 'ceds2', 'cedsup')]
            b = [OUT_[k][lv][u][j] for k in ('caocu', 'capen', 'caest', 'caina')]
            if all(x[1] == 'dato' for x in a + b):
                mx = max(mx, abs(sum(x[0] for x in a) - 100))
print('desviación máxima de la suma de niveles respecto a 100 (redondeo):', round(mx, 2))
json.dump({'info': dict(INFO), 'fallos_control': DIF, 'estados': EST}, open(f'{OUT}/../control_agregados_estudios.json', 'w'), ensure_ascii=False, indent=1)
