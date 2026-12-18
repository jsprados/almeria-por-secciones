"""Viviendas familiares por régimen de tenencia y uso (principal o no principal), Censos de Población y Viviendas 2021 del INE,
consulta de tablas a medida, en todos los ámbitos del atlas. Cuatro porcentajes (decisión de Juanse, 18-12-2026: tenencia y
viviendas no principales; publicar una consulta archivada con umbral de 100 viviendas principales). Universo: viviendas familiares
convencionales; «No consta» (alojamientos) queda fuera.
Uso: python3 -I build_viv21.py SITIO DIR_FUENTES CSV_59525 SALIDA_DATOS SALIDA_CONTROL
Reglas: sección (primera de cinco consultas archivadas), distrito y municipio con el valor de su consulta del INE; provincia, la fila
Total de la consulta de secciones; ámbitos propios, suma de los recuentos de sus secciones con el control de población del Censo
(cpob 2021) y porcentaje después de sumar. Umbral propio: con menos de 100 viviendas principales no se calculan los tres
porcentajes de tenencia (no_calculable); el de no principales se calcula siempre (denominador mínimo, 117 viviendas)."""
import json, sys, csv, collections, statistics, hashlib, os
S, SRC, C59525, OUT, CTRL = sys.argv[1:6]
HOY = '2026-12-18'
UMB = 100
rd = lambda k: json.load(open(f'{S}/datos/{k}.json'))
UJ = rd('unidades'); U = UJ['unidades']
LVS = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
CPOB = rd('cpob'); YC = CPOB['anios']; LEVELS = list(CPOB['valores']); Y = 2021; iy = YC.index(Y)
HUE = {f: hashlib.sha256(open(f'{SRC}/{f}', 'rb').read()).hexdigest() for f in sorted(os.listdir(SRC)) if f.endswith('.json')}
SEC5 = json.load(open(f'{SRC}/censo2021_tenencia_seccion_5consultas.json'))['consultas']
SEC = SEC5[0]
DIS = json.load(open(f'{SRC}/censo2021_tenencia_distrito_consulta1.json'))['consulta']
MUN = json.load(open(f'{SRC}/censo2021_tenencia_municipio_consulta1.json'))['consulta']
COL = ['t', 'np', 'prop', 'alq', 'otr', 'nc']
cnt = lambda a: dict(zip(COL, a))
INE = {'seccion': {c: cnt(a) for c, a in SEC.items() if c != 'T'}, 'distrito': {c: cnt(a) for c, a in DIS.items() if c != 'T'},
       'municipio': {c: cnt(a) for c, a in MUN.items() if c != 'T'}, 'provincia': {'04': cnt(SEC['T'])}}
CHK = {}
# categorías que suman el total
CHK['suma_categorias'] = {lv: sum(1 for d in v.values() if d['np'] + d['prop'] + d['alq'] + d['otr'] + d['nc'] == d['t']) for lv, v in INE.items()}
CHK['unidades'] = {lv: len(v) for lv, v in INE.items()}
# casado con cpob 2021 (mismos códigos que el seccionado de 2021)
CHK['casado_cpob_2021'] = {}
for lv in ('seccion', 'distrito', 'municipio'):
    ref = {u for u, f in CPOB['valores'][lv].items() if f[iy][1] == 'dato'}
    d = set(INE[lv]); CHK['casado_cpob_2021'][lv] = {'datos': len(d), 'cpob': len(ref), 'casadas': len(d & ref), 'solo_datos': sorted(d - ref), 'solo_cpob': sorted(ref - d)}
# municipio frente a la tabla predefinida 59525 (sin redondeo aleatorio)
T59 = {}
for r in csv.reader(open(C59525, encoding='utf-8-sig'), delimiter=';'):
    if len(r) > 3 and r[1][:2] == '04' and r[3]:
        T59.setdefault(r[1][:5], {})[r[2]] = int(r[3].replace('.', ''))
dt = [MUN[m][0] - T59[m]['Total'] for m in T59]; dn = [MUN[m][1] - T59[m]['Vivienda no principal'] for m in T59]
CHK['municipio_frente_59525'] = {'municipios': len(T59), 'total_dif_abs_max': max(map(abs, dt)), 'total_iguales': sum(x == 0 for x in dt),
    'no_principales_dif_abs_max': max(map(abs, dn)), 'no_principales_iguales': sum(x == 0 for x in dn),
    'provincia_59525': {'total': sum(v['Total'] for v in T59.values()), 'no_principales': sum(v['Vivienda no principal'] for v in T59.values())},
    'provincia_consulta_secciones': {'total': SEC['T'][0], 'no_principales': SEC['T'][1]}}
# secciones sumadas frente al municipio y al distrito de su propia consulta
def sdif(lv, k):
    s = collections.Counter()
    for c, d in INE['seccion'].items(): s[c[:k]] += d['t']
    x = [s[u] - INE[lv][u]['t'] for u in INE[lv]]
    return {'unidades': len(x), 'iguales': sum(v == 0 for v in x), 'dif_abs_max': max(map(abs, x)), 'dif_abs_media': round(statistics.mean(map(abs, x)), 1)}
CHK['secciones_sumadas_frente_a'] = {'distrito': sdif('distrito', 7), 'municipio': sdif('municipio', 5)}
# variación entre las cinco consultas de secciones
def rng(f):
    out = []
    for c in INE['seccion']:
        v = [f(cnt(q[c])) for q in SEC5]
        v = [x for x in v if x is not None]
        if v: out.append(max(v) - min(v))
    out.sort(); return {'mediana': round(out[len(out) // 2], 2), 'p90': round(out[int(.9 * len(out))], 2), 'max': round(out[-1], 2), 'mas_de_1_punto': sum(x > 1 for x in out)}
pr = lambda d: d['prop'] + d['alq'] + d['otr']
cv = lambda d: d['np'] + d['prop'] + d['alq'] + d['otr']
CHK['variacion_5_consultas_puntos'] = {
    'celdas_que_cambian': sum(1 for c in INE['seccion'] for j in range(6) if len({q[c][j] for q in SEC5}) > 1), 'celdas': 6 * len(INE['seccion']),
    'cambio_max_viviendas': max(max(q[c][j] for q in SEC5) - min(q[c][j] for q in SEC5) for c in INE['seccion'] for j in range(6)),
    'vnp': rng(lambda d: 100 * d['np'] / cv(d)),
    'valq_todas': rng(lambda d: 100 * d['alq'] / pr(d)),
    'valq_con_umbral': rng(lambda d: 100 * d['alq'] / pr(d) if pr(d) >= UMB else None),
    'vprop_con_umbral': rng(lambda d: 100 * d['prop'] / pr(d) if pr(d) >= UMB else None),
    'votr_con_umbral': rng(lambda d: 100 * d['otr'] / pr(d) if pr(d) >= UMB else None)}
# agregados propios
def unidad(s, lv):
    if lv == 'seccion': return s
    if lv == 'distrito': return s[:7]
    if lv == 'municipio': return s[:5]
    if lv == 'provincia': return '04'
    k = LVS[lv]['clave']
    if s in U and U[s].get(k): return U[s][k]
    if s in U: return None
    return U.get(s[:5], {}).get(k)
cps = lambda lv, u: (CPOB['valores'][lv].get(u) or [[None, 'sin_dato']] * len(YC))[iy]
MIEM = {lv: collections.defaultdict(list) for lv in LEVELS}
for s in INE['seccion']:
    for lv in LEVELS:
        u = unidad(s, lv)
        if u: MIEM[lv][u].append(s)
NC = [None, 'no_calculable', 'las secciones de la unidad no se pueden asignar en el seccionado de ese año sin prorrateo; este indicador no se prorratea']
INFO = collections.Counter(); DIF = []
def suma(lv, u):
    ref = cps(lv, u)
    if lv in INE:
        d = INE[lv].get(u)
        if d is None: INFO['sin_dato_ine'] += 1; return None, [None, 'sin_dato']
        INFO['ine'] += 1; return d, None
    if ref[1] != 'dato': INFO['cpob_no_dato'] += 1; return None, list(ref)
    mm = MIEM[lv].get(u, [])
    pob = sum(cps('seccion', s)[0] or 0 for s in mm)
    if not mm or abs(pob - ref[0]) > .5 or any(cps('seccion', s)[1] != 'dato' for s in mm):
        INFO['control_falla'] += 1; DIF.append((lv, u, ref[0], pob)); return None, NC
    d = collections.Counter()
    for s in mm: d.update(INE['seccion'][s])
    INFO['control_ok'] += 1; return dict(d), None
UMBM = [None, 'no_calculable', f'menos de {UMB} viviendas principales en la unidad: umbral propio de fiabilidad por el redondeo aleatorio del INE (base 3)']
def pten(cat):
    def f(d):
        p = pr(d)
        if p < UMB: return list(UMBM)
        return [round(100 * d[cat] / p, 1), 'dato']
    return f
IND = {
 'vnp': ('Viviendas no principales', 'Viviendas familiares convencionales no principales (secundarias o vacías) entre el total de viviendas familiares convencionales, por 100. El total es la suma de las categorías de la consulta (no principales y principales en propiedad, alquiler u otro régimen), porque el INE redondea cada celda por separado.', lambda d: [round(100 * d['np'] / cv(d), 1), 'dato'] if cv(d) else [None, 'no_calculable', 'la unidad no tiene viviendas']),
 'vprop': ('Viviendas principales en propiedad', 'Viviendas principales convencionales en propiedad entre el total de viviendas principales convencionales (suma de propiedad, alquiler y otro régimen), por 100.', pten('prop')),
 'valq': ('Viviendas principales en alquiler', 'Viviendas principales convencionales en alquiler entre el total de viviendas principales convencionales (suma de propiedad, alquiler y otro régimen), por 100.', pten('alq')),
 'votr': ('Viviendas principales en otro régimen de tenencia', 'Viviendas principales convencionales en otro régimen de tenencia (ni propiedad ni alquiler) entre el total de viviendas principales convencionales (suma de propiedad, alquiler y otro régimen), por 100.', pten('otr')),
}
VAL = {k: {lv: {} for lv in LEVELS} for k in IND}
for lv in LEVELS:
    for u in CPOB['valores'][lv]:
        d, st = suma(lv, u)
        for k, (_, _, fn) in IND.items(): VAL[k][lv][u] = [fn(d) if d else st]
AGR = ('Sección, distrito y municipio con el valor que da la consulta del INE para cada nivel (una consulta archivada por nivel); provincia, la fila Total de la consulta de secciones. '
       'Ámbitos propios: suma de los recuentos de sus secciones y porcentaje después de sumar; pertenencia de datos/unidades.json o, si la sección ya no existe, la de su municipio. '
       'Control: la población del Censo (cpob, 2021) de las secciones sumadas debe ser igual a la de la unidad; si no, no se calcula (no se prorratea).')
REDO = ('El INE aplica un redondeo aleatorio a múltiplos de 3 en cada ejecución de la consulta: la misma consulta repetida da cifras distintas (en cinco ejecuciones cambiaron '
        f"{CHK['variacion_5_consultas_puntos']['celdas_que_cambian']} de {CHK['variacion_5_consultas_puntos']['celdas']} celdas, como mucho en 3 viviendas). Se publica la primera de las cinco, archivada con su huella.")
ALOJ = {m: MUN[m][5] for m in MUN if m != 'T' and MUN[m][5]}
CHK['no_consta_alojamientos'] = {'municipios': ALOJ, 'provincia': SEC['T'][5],
    'comprobado': 'consulta municipal cruzada con «Clase de vivienda familiar» el 2026-12-18: «No consta» son viviendas familiares no convencionales (alojamientos); El Ejido 657, Níjar 93, La Mojonera 30',
    'total_menos_no_consta_frente_59525_dif_abs_max': max(abs(MUN[m][0] - MUN[m][5] - T59[m]['Total']) for m in T59)}
NCV = ('«No consta» en la tenencia reúne las viviendas familiares no convencionales (alojamientos): ' + str(SEC['T'][5]) + ' en la provincia, en El Ejido, Níjar y La Mojonera. '
       'No entran en estos indicadores, como en las tablas predefinidas del INE de viviendas convencionales (59525 y 59529); sin ellas, el total municipal coincide con el de la tabla 59525 con una diferencia máxima de '
       + str(CHK['no_consta_alojamientos']['total_menos_no_consta_frente_59525_dif_abs_max']) + ' viviendas.')
P = {}
for k, (ind, der, _) in IND.items():
    p = {'fuente': 'INE, Censos de Población y Viviendas 2021, consulta de tablas a medida (viviendas familiares)', 'tabla': 'a medida',
         'contenido': 'viviendas familiares por régimen de tenencia de la vivienda (con «No aplicable por ser vivienda no principal»)',
         'indicador': ind, 'unidad': 'porcentaje', 'unidad_fichero': 'Viviendas (recuentos; el indicador es derivado)', 'niveles': LEVELS, 'anios': [Y],
         'referencia': '1 de enero de 2021 (fecha de referencia de los Censos 2021); seccionado a 1 de enero de 2021', 'consulta': HOY,
         'enlace': 'https://www.ine.es/Censo2021/Inicio.do',
         'fichero_origen': 'consulta a medida del INE (ámbito inframunicipal, Almería; colectivo viviendas familiares; filas sección, distrito o municipio; columnas régimen de tenencia; número de viviendas), copiada de la página de resultados el ' + HOY + '; las consultas brutas se guardan fuera del repositorio, con estas huellas sha256', 'huellas_sha256': HUE,
         'derivado': der + (f' Con menos de {UMB} viviendas principales no se calcula (umbral propio).' if k != 'vnp' else ''), 'agregados': AGR, 'redondeo': REDO, 'no_convencionales': NCV,
         'casado': 'Las secciones casan con el seccionado de 2021 (463/463), los distritos (149/149) y los municipios (103/103), códigos idénticos a los de cpob 2021.',
         'control': (f"Por el redondeo de cada celda, las categorías suman exactamente el total publicado en {CHK['suma_categorias']['seccion']} de 463 secciones, {CHK['suma_categorias']['distrito']} de 149 distritos y {CHK['suma_categorias']['municipio']} de 103 municipios. "
                     f"Municipio frente a la tabla 59525 (sin redondeo aleatorio): diferencia máxima de {CHK['no_consta_alojamientos']['total_menos_no_consta_frente_59525_dif_abs_max']} viviendas en el total sin alojamientos y {CHK['municipio_frente_59525']['no_principales_dif_abs_max']} en las no principales."),
         'calculado': f'atlas-p08-vivienda/scripts/build_viv21.py, {HOY}'}
    P[k] = {'procedencia': p, 'anios': [Y], 'valores': {lv: dict(sorted(VAL[k][lv].items())) for lv in LEVELS}}
pr_ = {'contenido': 'Paquete de los indicadores de vivienda del Censo de Población y Viviendas 2021 (INE, consulta a medida). Cada indicador conserva su procedencia completa dentro de «indicadores»; el paquete solo reduce el número de ficheros servidos.',
       'tabla': 'a medida', 'indicadores': sorted(IND), 'calculado': f'atlas-p08-vivienda/scripts/build_viv21.py, {HOY}'}
json.dump({'procedencia': pr_, 'indicadores': P}, open(f'{OUT}/censo_viv21.json', 'w'), ensure_ascii=False, separators=(',', ':'))
EST = {k: {lv: dict(collections.Counter(v[0][1] for v in VAL[k][lv].values())) for lv in LEVELS} for k in IND}
prov = {k: VAL[k]['provincia']['04'][0][0] for k in IND}
json.dump({'info': dict(INFO), 'fallos_control': DIF, 'estados': EST, 'provincia': prov, **CHK}, open(CTRL, 'w'), ensure_ascii=False, indent=1)
print(dict(INFO)); print('fallos', len(DIF)); print(json.dumps(CHK, ensure_ascii=False)[:2500]); print(prov); print(json.dumps(EST['valq'], ensure_ascii=False))
