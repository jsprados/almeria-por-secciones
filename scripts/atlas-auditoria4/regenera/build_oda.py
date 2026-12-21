"""Indicadores nuevos de los informes V y VI del Observatorio de Desigualdad de Andalucía (A1 a A5), en todos los ámbitos.
Uso: python3 -I build_oda.py SITIO DIR_TABLAS   (DIR_TABLAS con 66474.json y 66475.json del INE)
Reglas: recuentos del Censo sumados por unidad y porcentajes después de sumar; municipio y provincia con el valor del INE;
pertenencia de cada sección: datos/unidades.json (sección vigente) o, si la sección ya no existe, la de su municipio;
control por unidad y año: la suma de la población de las secciones asignadas debe ser igual a cpob publicado; si no, no se calcula.
Si cpob no es dato en esa unidad y año, se copia su estado (no procede, sin dato)."""
import json, sys, os, collections
S, T = sys.argv[1:3]
def rd(k):
    if os.path.exists(f'{S}/datos/{k}.json'): return json.load(open(f'{S}/datos/{k}.json'))
    import glob  # indicadores empaquetados después de esta fase (cruce_*)
    for p in glob.glob(f'{S}/datos/cruce_*.json'):
        d = json.load(open(p))
        if k in d['indicadores']: return d['indicadores'][k]
    raise FileNotFoundError(k)
UJ = rd('unidades'); U = UJ['unidades']
LVS = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
CPOB = rd('cpob'); YC = CPOB['anios']; LEVELS = list(CPOB['valores'])
# ---------- tablas del Censo por sección, municipio y provincia
def load(t):
    out = collections.defaultdict(dict)  # (codigo) -> (sexo, pais) -> {anio: valor}
    for s in json.load(open(f'{T}/{t}.json')):
        md = {m['T3_Variable']: m for m in s['MetaData']}
        geo = md.get('Secciones') or md.get('Municipios') or md.get('Provincias')
        pais = (md.get('Países') or md.get('Nacionalidad'))['Nombre']
        for x in s['Data']:
            assert x['Valor'] is not None and not x.get('Notas'), s['Nombre']
        out[geo['Codigo']][(md['Sexo']['Nombre'], pais)] = {x['Anyo']: x['Valor'] for x in s['Data']}
    return out
NAC = load('66475'); NX = load('66474')
EUR = {'Francia', 'Reino Unido', 'Rumanía', 'Ucrania', 'Otros países de Europa'}
AF = {'Marruecos', 'Otros países de África'}
AM = {'Argentina', 'Bolivia', 'Colombia', 'Cuba', 'Ecuador', 'Otros países de América', 'Perú', 'República Dominicana', 'Venezuela'}
AS = {'China', 'Otros países de Asia'}
def g(D, c, y, pais, sexo='Total'): return D[c].get((sexo, pais), {}).get(y)
def cnt(c, y):
    """recuentos de una sección, municipio o provincia en el año y (None si no existe)"""
    t = g(NX, c, y, 'Total')
    if t is None: return None
    tn = g(NAC, c, y, 'Total')
    sm = lambda D, ps, sx='Total': sum(g(D, c, y, p, sx) or 0 for p in ps)
    return {'t': t, 'tn': tn, 'noe': sm(NAC, AF | AM | AS | {'Oceanía'}),
            'eu': sm(NX, EUR), 'af': sm(NX, AF), 'am': sm(NX, AM), 'as': sm(NX, AS), 'mar': g(NX, c, y, 'Marruecos') or 0,
            'fx': t - g(NX, c, y, 'España'),
            'fxh': g(NX, c, y, 'Total', 'Hombres') - g(NX, c, y, 'España', 'Hombres'), 'fxm': g(NX, c, y, 'Total', 'Mujeres') - g(NX, c, y, 'España', 'Mujeres')}
SECS = sorted(c for c in NX if len(c) == 10)
# ---------- pertenencia
def unidad(s, lv):
    if lv == 'seccion': return s
    if lv == 'distrito': return s[:7]
    if lv == 'municipio': return s[:5]
    if lv == 'provincia': return '04'
    k = LVS[lv]['clave']
    if s in U and U[s].get(k): return U[s][k]
    if s in U: return None
    return U.get(s[:5], {}).get(k)
MIEM = {lv: {y: collections.defaultdict(list) for y in YC} for lv in LEVELS}
for y in YC:
    for s in SECS:
        if cnt(s, y) is None: continue
        for lv in LEVELS:
            u = unidad(s, lv)
            if u: MIEM[lv][y][u].append(s)
# ---------- unidad x año: recuentos, con control
INFO = collections.Counter(); DIF = []
def suma(lv, u, y):
    ref = CPOB['valores'][lv].get(u, [None] * len(YC))[YC.index(y)]
    if not ref or ref[1] != 'dato': return None, (ref or [None, 'sin_dato'])
    if lv in ('municipio', 'provincia'):
        d = cnt(u, y)
    else:
        mm = MIEM[lv][y].get(u, [])
        d = None
        for s in mm:
            x = cnt(s, y)
            d = dict(x) if d is None else {k: d[k] + x[k] for k in d}
    if d is None or abs(d['t'] - ref[0]) > 0.5 or abs(d['tn'] - ref[0]) > 0.5:
        INFO['control_falla'] += 1; DIF.append((lv, u, y, ref[0], d and d['t']))
        return None, [None, 'no_calculable', 'las secciones de la unidad no se pueden asignar en el seccionado de ese año sin prorrateo; este indicador no se prorratea']
    INFO['control_ok'] += 1
    return d, None
def pct(a, b): return [round(100 * a / b, 1), 'dato'] if b else [None, 'no_calculable', 'el denominador es 0']
F = {'cnoe': lambda d: pct(d['noe'], d['tn']), 'cneu': lambda d: pct(d['eu'], d['t']), 'cnaf': lambda d: pct(d['af'], d['t']),
     'cnam': lambda d: pct(d['am'], d['t']), 'cnas': lambda d: pct(d['as'], d['t']),
     'cmnx': lambda d: [round(100 * d['fxh'] / d['fxm'], 1), 'dato'] if d['fxm'] else [None, 'no_calculable', 'el denominador es 0']}
OUT = {k: {lv: {} for lv in LEVELS} for k in F}
for lv in LEVELS:
    for u in CPOB['valores'][lv]:
        rows = {k: [] for k in F}
        for y in YC:
            d, st = suma(lv, u, y)
            for k, f in F.items(): rows[k].append(f(d) if d else st)
        for k in F: OUT[k][lv][u] = rows[k]
# ---------- índices de disimilitud (grupo frente al resto), unidades de 5 o más secciones y 100 o más del grupo
GID = {'cidn': 'fx', 'cida': 'af', 'cidmn': 'mar', 'cidam': 'am'}
LID = [lv for lv in LEVELS if lv != 'seccion']
for k in GID: OUT[k] = {lv: {} for lv in LID}
for lv in LID:
    for u in CPOB['valores'][lv]:
        rows = {k: [] for k in GID}
        for y in YC:
            d, st = suma(lv, u, y)
            mm = [s for s in SECS if unidad(s, lv) == u and cnt(s, y) is not None] if lv in ('municipio', 'provincia') else MIEM[lv][y].get(u, [])
            for k, gk in GID.items():
                if not d: rows[k].append(st); continue
                G = sum(cnt(s, y)[gk] for s in mm); Tt = sum(cnt(s, y)['t'] for s in mm); R = Tt - G
                if len(mm) < 5: rows[k].append([None, 'no_procede', 'menos de 5 secciones en el seccionado del año']); continue
                if G < 100: rows[k].append([None, 'no_procede', 'menos de 100 personas del grupo']); continue
                if R <= 0: rows[k].append([None, 'no_calculable', 'el denominador es 0']); continue
                idv = 0.5 * sum(abs(cnt(s, y)[gk] / G - (cnt(s, y)['t'] - cnt(s, y)[gk]) / R) for s in mm)
                rows[k].append([round(idv, 3), 'dato'])
        for k in GID: OUT[k][lv][u] = rows[k]
# ---------- A1 ampliado: renta por hogar relativa al municipio en las unidades que son parte de un municipio
RNH = rd('rnh'); YA = RNH['anios']; V = RNH['valores']
def submun(lv, u):
    mm = [s for s, x in U.items() if x['l'] == 'seccion' and unidad(s, lv) == u]
    ms = {s[:5] for s in mm}
    if len(ms) != 1: return None
    m = ms.pop(); tot = [s for s, x in U.items() if x['l'] == 'seccion' and s[:5] == m]
    return m if len(mm) < len(tot) else None
RRH = {}
for lv in V:
    if lv in ('municipio', 'provincia'): continue
    RRH[lv] = {}
    n_por_mun = [collections.Counter(c[:5] for c, a in V[lv].items() if a[i] and a[i][1] != 'sin_dato') for i in range(len(YA))] if lv in ('seccion', 'distrito') else None
    for c, a in V[lv].items():
        m = c[:5] if lv in ('seccion', 'distrito') else submun(lv, c)
        fila = []
        for i, r in enumerate(a):
            mv = V['municipio'].get(m, [None] * len(YA))[i] if m else None
            if not r or r[1] in ('sin_dato', 'no_procede'): fila.append(r if r and r[1] == 'no_procede' else [None, 'sin_dato'])
            elif m is None: fila.append([None, 'no_procede', 'la unidad no es una parte de un municipio'])
            elif n_por_mun and n_por_mun[i][m] < 2: fila.append([None, 'no_procede', 'municipio de una sola sección' if lv == 'seccion' else 'municipio de un solo distrito'])
            elif r[1] == 'oculto' or r[0] is None: fila.append([None, 'oculto'])
            elif not mv or mv[1] != 'dato': fila.append([None, 'no_calculable', 'la renta del municipio no está publicada como valor (cota u oculto)'])
            else: fila.append([round(100 * r[0] / mv[0], 1), r[1]])
        RRH[lv][c] = fila
# ---------- A5: brechas de pobreza relativa (2024, niveles del INE)
def brecha(a, b):
    """a menos b, con cotas: a ≤ x da diferencia ≤; b ≤ y da diferencia ≥"""
    if not a or not b or a[1] == 'sin_dato' or b[1] == 'sin_dato': return [None, 'sin_dato']
    if a[0] is None or b[0] is None: return [None, 'no_calculable', 'uno de los dos valores está oculto por secreto estadístico']
    sa, sb = a[1], b[1]
    if sa != 'dato' and sb != 'dato': return [None, 'no_calculable', 'los dos valores son cotas del INE']
    v = round(a[0] - b[0], 1)
    if sa == 'dato' and sb == 'dato': return [v, 'dato']
    st = sa if sa != 'dato' else {'cota_inferior': 'cota_superior', 'cota_superior': 'cota_inferior'}[sb]
    return [v, st]
BR = {}
for k, (fa, fb) in {'bpn': ('n60x', 'n60e'), 'bps': ('xr60Ma1864', 'xr60Ha1864')}.items():
    A_, B_ = rd(fa), rd(fb); BR[k] = {lv: {c: [brecha(A_['valores'][lv].get(c, [None])[0], B_['valores'][lv].get(c, [None])[0])] for c in set(A_['valores'][lv]) | set(B_['valores'][lv])} for lv in ('seccion', 'distrito', 'municipio')}
# ---------- escribir
HOY = '2026-12-12'; SC = 'atlas-oda/scripts/build_oda.py, ' + HOY
DESC = {
 'cnoe': ('66475', 'Población de nacionalidad no europea', 'porcentaje', 'Nacionalidad de África, América, Asia u Oceanía entre población total, por 100 (sin apátridas). Sustituye a «no comunitaria» del V informe: el Censo agrupa en «Otros países de Europa» países de la UE y de fuera.'),
 'cneu': ('66474', 'Población nacida en Europa (sin España)', 'porcentaje', 'Nacidos en Francia, Reino Unido, Rumanía, Ucrania y otros países de Europa entre población total, por 100.'),
 'cnaf': ('66474', 'Población nacida en África', 'porcentaje', 'Nacidos en Marruecos y otros países de África entre población total, por 100.'),
 'cnam': ('66474', 'Población nacida en América', 'porcentaje', 'Nacidos en países de América entre población total, por 100.'),
 'cnas': ('66474', 'Población nacida en Asia', 'porcentaje', 'Nacidos en China y otros países de Asia entre población total, por 100.'),
 'cmnx': ('66474', 'Razón de masculinidad de la población nacida en el extranjero', 'hombres por 100 mujeres', 'Hombres nacidos fuera de España entre mujeres nacidas fuera, por 100 (VI informe, figura 2.3).'),
 'cidn': ('66474', 'Índice de disimilitud de la población nacida en el extranjero', 'índice de 0 a 1', 'ID = ½ Σ |g_i/G − r_i/R|: nacidos fuera de España frente al resto de la población, sobre las secciones de la unidad (VI informe, tablas 3.2 y 3.6).'),
 'cida': ('66474', 'Índice de disimilitud de la población nacida en África', 'índice de 0 a 1', 'ID de los nacidos en África frente al resto de la población.'),
 'cidmn': ('66474', 'Índice de disimilitud de la población nacida en Marruecos', 'índice de 0 a 1', 'ID de los nacidos en Marruecos frente al resto de la población.'),
 'cidam': ('66474', 'Índice de disimilitud de la población nacida en América', 'índice de 0 a 1', 'ID de los nacidos en América frente al resto de la población.')}
M = json.load(open(f'{S}/datos/manifiesto.json'))
def escribe(k, valores, proc):
    json.dump({'procedencia': proc, 'anios': proc['anios'], 'valores': valores}, open(f'{S}/datos/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
for k, (tab, ind, un, der) in DESC.items():
    vals = OUT[k]
    escribe(k, vals, {'fuente': 'INE, Censo Anual de Población (CAP), resultados por secciones censales', 'tabla': tab, 'indicador': ind, 'unidad': un,
        'niveles': list(vals), 'anios': YC, 'referencia': '1 de enero de cada año', 'consulta': '2026-12-06', 'fichero_origen': f'{tab}.json, aportado por el usuario',
        'derivado': der, 'agregados': 'Recuentos sumados por unidad y cociente después de sumar; municipio y provincia con el valor del INE. Pertenencia de las secciones: la de datos/unidades.json o, si la sección ya no existe, la de su municipio. Control: la población sumada debe ser igual a la publicada en cpob para la unidad y el año; si no, no se calcula (no se prorratea).' + (' Solo unidades con 5 o más secciones en el seccionado del año y 100 o más personas del grupo.' if k.startswith('cid') else ''),
        'casado': 'El dato a 1 de enero del año t casa con el seccionado del año t.', 'calculado': SC})
    M['ficheros'][k] = {'fuente': 'censo', 'consulta': '2026-12-06', 'tabla': tab, 'agregado_propio': YC, 'anios': YC, 'ultimo': YC[-1], 'aportado': None}
r0 = {'procedencia': {'fuente': 'INE, Atlas de distribución de renta de los hogares (ADRH)', 'tabla': '30842',
    'indicador': 'Renta neta media por hogar relativa al municipio', 'unidad': 'índice, municipio = 100', 'consulta': M['ficheros']['rnh']['consulta'],
    'fichero_origen': 'datos/rnh.json (tabla 30842)',
    'motivo': 'Propuesta A1 del análisis de los informes V (2023) y VI (2025) del Observatorio de Desigualdad de Andalucía: lee la posición relativa de cada unidad sin depender del crecimiento nominal de la renta.'}}
escribe('rrh', RRH, {**(r0['procedencia'] if r0 else {}), 'niveles': list(RRH), 'anios': YA,
    'derivado': 'Renta neta media por hogar de la unidad entre la de su municipio, por 100. Sección y distrito: valores que publica el INE. Barrio, zona de la capital y zona básica de servicios sociales dentro de un municipio: agregado propio de la unidad (ponderado por hogares) entre el valor del INE para el municipio. Una cota da una cota con el mismo signo; con la renta del municipio en cota u oculta, no se calcula. No procede en municipios de una sola sección o de un solo distrito, ni en unidades que no son parte de un municipio.', 'calculado': SC})
M['ficheros']['rrh'] = {'fuente': 'adrh', 'consulta': M['ficheros']['rnh']['consulta'], 'tabla': '30842', 'agregado_propio': [y for y in YA], 'anios': YA, 'ultimo': YA[-1], 'aportado': None}
for k, (tab, ind, a, b) in {'bpn': ('30849', 'Brecha de pobreza relativa por nacionalidad', 'n60x', 'n60e'), 'bps': ('30848', 'Brecha de pobreza relativa por sexo, de 18 a 64 años', 'xr60Ma1864', 'xr60Ha1864')}.items():
    escribe(k, BR[k], {'fuente': 'INE, Atlas de distribución de renta de los hogares (ADRH)', 'tabla': tab, 'indicador': ind, 'unidad': 'puntos porcentuales',
        'niveles': ['seccion', 'distrito', 'municipio'], 'anios': [2024], 'consulta': '2026-12-06', 'fichero_origen': f'datos/{a}.json y datos/{b}.json',
        'derivado': f'Porcentaje bajo el 60 % de la mediana de {a} menos el de {b}, en puntos. Con una cota en uno de los dos, la brecha es una cota (signo según cuál); con dos cotas o un oculto, no se calcula. No se agrega: el umbral relativo no se agrega.', 'calculado': SC})
    M['ficheros'][k] = {'fuente': 'adrh', 'consulta': '2026-12-06', 'tabla': tab, 'agregado_propio': [], 'anios': [2024], 'ultimo': 2024, 'aportado': None}
for t in M['fuentes']['adrh']['tablas']:
    add = {'30842': ['rrh'], '30849': ['bpn'], '30848': ['bps']}.get(t['tabla'], [])
    t['ficheros'] += [f for f in add if f not in t['ficheros']]
tabs = M['fuentes']['censo']['tablas']
if not any(t['tabla'] == '66474' for t in tabs):
    tabs.append({'tabla': '66474', 'ficheros': [], 'anios': YC, 'agregado_propio': YC, 'consulta': ['2026-12-06'], 'aportado': []})
for t in tabs:
    add = [k for k, v in DESC.items() if v[0] == t['tabla']]
    t['ficheros'] += [f for f in add if f not in t['ficheros']]
json.dump(M, open(f'{S}/datos/manifiesto.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# ---------- informe
rep = {'control': dict(INFO), 'control_falla_ejemplos': DIF[:15]}
for k in list(DESC) + ['rrh', 'bpn', 'bps']:
    d = rd(k); rep[k] = {lv: dict(collections.Counter(r[1] for v in vals.values() for r in v)) for lv, vals in d['valores'].items()}
json.dump(rep, open(f'{S}/../informe_oda.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(rep, ensure_ascii=False)[:6000])
