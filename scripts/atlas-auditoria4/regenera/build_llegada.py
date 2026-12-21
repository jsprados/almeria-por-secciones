"""Año de llegada a España (Censo Anual de Población, tabla 70513, 1 de enero 2021-2025), en todos los ámbitos del atlas.
Uso: python3 -I build_llegada.py SITIO 70513.json SALIDA
Recuentos: Hombres + Mujeres (la tabla no trae «Total» de sexo) y los cinco tramos suman la población.
Reglas (las de build_oda.py): recuentos sumados por unidad y porcentaje después de sumar; municipio y provincia con el valor del INE;
pertenencia de cada sección: datos/unidades.json o, si la sección ya no existe, la de su municipio; control por unidad y año:
la población sumada debe ser igual a cpob publicado; si no, no se calcula (no se prorratea). Si cpob no es dato, se copia su estado.
2021 en «después de 2020»: no procede (a 1 de enero de 2021 el tramo está vacío por definición; el INE publica 0 en todas las unidades)."""
import json, sys, collections
S, SRC, OUT = sys.argv[1:4]
rd = lambda k: json.load(open(f'{S}/datos/{k}.json'))
UJ = rd('unidades'); U = UJ['unidades']
LVS = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
CPOB = rd('cpob'); YC = CPOB['anios']; LEVELS = list(CPOB['valores'])
Y = [2021, 2022, 2023, 2024, 2025]
TR = {'d20': 'Después de 2020', 't1120': '2011-2020', 't0110': '2001-2010', 'a01': 'Antes de 2001', 'sv': 'No aplicable: siempre ha vivido en España'}
R = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(float)))  # R[cod][anio][tramo]
for s in json.load(open(SRC)):
    md = {m['T3_Variable']: m for m in s['MetaData']}
    geo = md.get('Secciones') or md.get('Municipios') or md.get('Provincias')
    if md['Sexo']['Nombre'] == 'Total' or md['Año de llegada a España']['Nombre'] not in TR.values(): continue  # la tabla del INE trae ahora también los totales
    assert md['Sexo']['Nombre'] in ('Hombres', 'Mujeres') and s['T3_Unidad'] == 'Personas'
    t = [k for k, v in TR.items() if v == md['Año de llegada a España']['Nombre']][0]
    for x in s['Data']:
        assert x['Valor'] is not None and not x.get('Notas') and x['T3_TipoDato'] == 'Definitivo'
        R[geo['Codigo']][x['Anyo']][t] += x['Valor']
def cnt(c, y):
    d = R.get(c, {}).get(y)
    if not d: return None
    d = dict(d); d['t'] = sum(d[k] for k in TR); return d
SECS = sorted(c for c in R if len(c) == 10)
def unidad(s, lv):
    if lv == 'seccion': return s
    if lv == 'distrito': return s[:7]
    if lv == 'municipio': return s[:5]
    if lv == 'provincia': return '04'
    k = LVS[lv]['clave']
    if s in U and U[s].get(k): return U[s][k]
    if s in U: return None
    return U.get(s[:5], {}).get(k)
MIEM = {lv: {y: collections.defaultdict(list) for y in Y} for lv in LEVELS}
for y in Y:
    for s in SECS:
        if cnt(s, y) is None: continue
        for lv in LEVELS:
            u = unidad(s, lv)
            if u: MIEM[lv][y][u].append(s)
INFO = collections.Counter(); DIF = []
def suma(lv, u, y):
    ref = CPOB['valores'][lv].get(u, [None] * len(YC))[YC.index(y)]
    if not ref or ref[1] != 'dato': INFO['cpob_no_dato'] += 1; return None, (ref or [None, 'sin_dato'])
    if lv in ('municipio', 'provincia'): d = cnt(u, y)
    else:
        d = None
        for s in MIEM[lv][y].get(u, []):
            x = cnt(s, y); d = dict(x) if d is None else {k: d[k] + x[k] for k in d}
    if d is None or abs(d['t'] - ref[0]) > 0.5:
        INFO['control_falla'] += 1; DIF.append((lv, u, y, ref[0], d and d['t']))
        return None, [None, 'no_calculable', 'las secciones de la unidad no se pueden asignar en el seccionado de ese año sin prorrateo; este indicador no se prorratea']
    INFO['control_ok'] += 1
    return d, None
F = {'clr': 'd20', 'cl1120': 't1120', 'cl0110': 't0110', 'cla01': 'a01', 'clsv': 'sv'}
NP21 = [None, 'no_procede', 'a 1 de enero de 2021 nadie ha llegado después de 2020: el tramo está vacío por definición']
OUT_ = {k: {lv: {} for lv in LEVELS} for k in F}
for lv in LEVELS:
    for u in CPOB['valores'][lv]:
        rows = {k: [] for k in F}
        for y in Y:
            d, st = suma(lv, u, y)
            for k, t in F.items():
                if k == 'clr' and y == 2021:
                    if d: assert d['d20'] == 0, (lv, u)
                    rows[k].append(NP21 if d else st); continue
                if not d: rows[k].append(st); continue
                rows[k].append([round(100 * d[t] / d['t'], 1), 'dato'] if d['t'] else [None, 'no_calculable', 'el denominador es 0'])
        for k in F: OUT_[k][lv][u] = rows[k]
HOY = '2026-12-12'
BASE = 'Porcentaje sobre la población total de la unidad (suma de los cinco tramos de año de llegada, hombres más mujeres, igual a la población del Censo).'
DESC = {
 'clr': ('Población llegada a España después de 2020', 'Llegados a España después de 2020 (tramo del INE) entre población total, por 100. El tramo se ensancha cada año: a 1 de enero de 2022 recoge las llegadas de 2021; a 1 de enero de 2025, las de 2021 a 2024. 2021 no se ofrece: el tramo está vacío por definición.'),
 'cl1120': ('Población llegada a España entre 2011 y 2020', 'Llegados a España entre 2011 y 2020 entre población total, por 100.'),
 'cl0110': ('Población llegada a España entre 2001 y 2010', 'Llegados a España entre 2001 y 2010 entre población total, por 100.'),
 'cla01': ('Población llegada a España antes de 2001', 'Llegados a España antes de 2001 entre población total, por 100.'),
 'clsv': ('Población que siempre ha vivido en España', 'Población con año de llegada «No aplicable: siempre ha vivido en España» entre población total, por 100. No equivale a nacida en España: quien nació aquí y vivió fuera tiene año de llegada.'),
}
for k, (ind, der) in DESC.items():
    d = {'procedencia': {'fuente': 'INE, Censo Anual de Población (CAP), resultados por secciones censales', 'tabla': '70513',
         'indicador': ind, 'unidad': 'porcentaje', 'unidad_fichero': 'Personas (recuentos; el porcentaje es derivado)', 'niveles': LEVELS, 'anios': Y,
         'referencia': '1 de enero de cada año', 'consulta': HOY,
         'fichero_origen': '70513.json, aportado por el usuario el 2026-12-12 (el fichero no trae fecha de descarga; la consulta se fecha con su entrega)',
         'derivado': der + ' ' + BASE,
         'agregados': 'Recuentos sumados por unidad y cociente después de sumar; municipio y provincia con el valor del INE. Pertenencia de las secciones: la de datos/unidades.json o, si la sección ya no existe, la de su municipio. Control: la población sumada debe ser igual a la publicada en cpob para la unidad y el año; si no, no se calcula (no se prorratea).',
         'casado': 'El dato a 1 de enero del año t casa con el seccionado del año t; 2025 se dibuja con el seccionado de 2026 (códigos idénticos, 469 de 469).',
         'calculado': 'atlas-llegada/scripts/build_llegada.py, ' + HOY},
         'anios': Y, 'valores': {lv: dict(sorted(OUT_[k][lv].items())) for lv in LEVELS}}
    if k == 'clr':  # 2021 vacío por definición: el fichero empieza en 2022
        d['anios'] = d['procedencia']['anios'] = Y[1:]
        d['valores'] = {lv: {u: v[1:] for u, v in d['valores'][lv].items()} for lv in LEVELS}
        d['procedencia']['nota_2021'] = 'A 1 de enero de 2021 el tramo «después de 2020» vale 0 en todas las unidades por definición; no se ofrece ese año.'
    json.dump(d, open(f'{OUT}/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# resumen
print(dict(INFO)); print('fallos de control', len(DIF), collections.Counter((a, c) for a, b, c, *_ in DIF))
for k in F:
    for lv in LEVELS:
        c = [collections.Counter(v[j][1] for v in OUT_[k][lv].values()) for j in range(len(Y))]
        print(k, lv, len(OUT_[k][lv]), [dict(x) for x in c] if lv in ('seccion', 'zonacap', 'barrio', 'comarca') else '')
# suma de tramos = 100 por unidad (control de redondeo)
mx = 0
for lv in LEVELS:
    for u in CPOB['valores'][lv]:
        for j, y in enumerate(Y):
            vs = [OUT_[k][lv][u][j] for k in F]
            if all(v[1] in ('dato', 'no_procede') for v in vs) and vs[1][1] == 'dato':
                mx = max(mx, abs(sum(v[0] or 0 for v in vs) - 100))
print('desviación máxima de la suma de tramos respecto a 100 (redondeo):', round(mx, 2))
json.dump({'info': dict(INFO), 'fallos_control': DIF}, open(f'{OUT}/control_agregados_70513.json', 'w'), ensure_ascii=False, indent=1)
