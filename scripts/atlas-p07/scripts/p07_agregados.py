"""P07 · Agregados de los cuatro centros de Almería capital (SZ01-SZ04, con prorrateo) y del nivel «zona de la capital» (ZC01-ZC40).
Uso: python3 -I p07_agregados.py P06_AGREGADOS.py BASE ASIGNACION_P06.json CENSO_DIR P07_ASIGNACION.json SALIDA_DIR

Ejecuta primero p06_agregados.py tal cual (mismas reglas, mismos controles de método) con SALIDA_DIR como salida y, sobre
su resultado, sustituye las filas de SZ01-SZ04 y añade el nivel zonacap. Reglas:
  - Recuentos (pob ADRH; recuentos del Censo): suma de los de cada sección por su peso (1 o la cuota de superficie de la
    sección mixta). Porcentajes, razones y densidad: después de sumar los recuentos ponderados.
  - Medias del ADRH: media ponderada con el ponderador de P06 (población u hogares del mismo año) multiplicado por el peso;
    ocultos fuera, cobertura mínima 95 %, cotas fuera (regla 4, reglas de P06).
  - Un centro o una zona solo tiene fila en los años cuyo seccionado conserva todas sus secciones con peso > 0; en los
    demás, no_procede con su motivo.
  - Centros: valores aproximados (prorrateo). Zonas de la capital: aproximación por secciones (sección entera a su zona).
"""
import json, sys, os, runpy, collections
P06, BASE, ASG, CEN, P07, OUT = sys.argv[1:7]
sys.argv = [P06, BASE, ASG, CEN, OUT]
g = runpy.run_path(P06, run_name='p06')
X = json.load(open(P07))
SEC, CENT, ZON = X['secciones'], X['centros'], X['zonas']
CAP = ['SZ01', 'SZ02', 'SZ03', 'SZ04']; ZCS = sorted(ZON)
Y10, YC, geo_y, V, cell, hog, agg_sum, agg_mean = (g[k] for k in ('Y10', 'YC', 'geo_y', 'V', 'cell', 'hog', 'agg_sum', 'agg_mean'))
RND, WGT, FLIP, C, ind_val, GR, NACS, km2, G26, feat = (g[k] for k in ('RND', 'WGT', 'FLIP', 'C', 'ind_val', 'GR', 'NACS', 'km2', 'G26', 'feat'))
import shapely
from shapely.ops import unary_union
# ---------- miembros con peso
def miembros(l, c):
    if l == 'zonass': return [(s, x['pesos'][c]) for s, x in sorted(SEC.items()) if c in x['pesos']]
    return [(s, 1.0) for s in ZON[c]['secciones']]
def vale(l, c, fuente, y):
    gy = str(geo_y(fuente, y)); ok = (CENT if l == 'zonass' else ZON)[c]['seccionado'][gy]
    if ok: return True, None
    nv = [s for s, w in miembros(l, c) if s in g['A']['seccionado'][gy]['no_validas']]
    return False, (f'el seccionado de {gy} cambia {len(nv)} de sus secciones respecto al de la tabla puente (2025); '
                   'la asignación de secciones no se traslada a otro seccionado')
# ---------- superficies: centros, suma de la superficie de cada sección por su peso; zonas, unión de sus secciones
KS = {s: km2(G26[s]) for s in SEC}
KM = {**{z: round(sum(KS[s] * w for s, w in miembros('zonass', z)), 5) for z in CAP},
      **{z: round(km2(unary_union([G26[s] for s in ZON[z]['secciones']])), 5) for z in ZCS}}
# ---------- ADRH
def agrega(k, l, c, i):
    mm = miembros(l, c)
    vals = [cell(k, 'seccion', s, i) for s, w in mm]
    if k == 'pob':
        r, cov = agg_sum([[v * w if v is not None else None, st] for (v, st), (s, w) in zip(vals, mm)])
    else:
        ws = [((cell('pob', 'seccion', s, i)[0] if WGT[k] == 'p' else hog('seccion', s, i)) or 0) * w for s, w in mm]
        r, cov = agg_mean(vals, ws, [g['pesa_ok'](k, 'seccion', s, i) for s, w in mm])
    if r[0] is not None: r = [round(r[0], RND[k]) if RND[k] else int(round(r[0])), r[1]]
    return r, {'miembros': len(mm), 'excluidos': [s for (s, w), v in zip(mm, vals) if v[0] is None or v[1] != 'dato'], 'pob_cubierta_pct': cov, 'estado': r[1], 'regla': 'regla 4: cotas y ocultos fuera'}
REP = {'adrh': collections.Counter(), 'censo': collections.Counter()}
TXT = {'zonass': ('Centros de Almería capital (P07): las 135 secciones; las 9 mixtas se prorratean por cuota de superficie y las 7 sin zona en la fuente '
                  'van a Ciudad Jardín-Levante. Recuentos por peso; porcentajes y medias después de sumar. Valores aproximados.'),
       'zonacap': ('Zona de la capital: aproximación por secciones (cada sección entera a su zona principal en la tabla puente); '
                   'mismas reglas que comarca y arciprestazgo; solo en los años cuyo seccionado conserva todas sus secciones.')}
DEN_NP = ('la superficie de la zona es la de sus secciones enteras, y en varias de ellas el mapa municipal solo zonifica una parte; '
          'la densidad no describe la zona')
def fila(l, c, fuente, y, fn, k=None):
    if l == 'zonacap' and k in ('den', 'cden'): return [None, 'no_procede', DEN_NP]
    ok, mot = vale(l, c, fuente, y)
    if not ok: return [None, 'no_procede', mot]
    return fn()
for k in ('pob', 'edad', 'm18', 'm65a', 'thog', 'unip', 'rnp', 'rbp', 'rnh', 'rbh', 'ext', 'den', 'u5', 'u75', 'u10'):
    p = f'{OUT}/datos/{k}.json'; d = json.load(open(p)); kk = 'esp' if k == 'ext' else ('pob' if k == 'den' else k)
    years = [2024] if k in ('u5', 'u75', 'u10') else Y10
    cob = d.setdefault('cobertura_agregado', {}); d['valores'].setdefault('zonacap', {})
    for l, cc in (('zonass', CAP), ('zonacap', ZCS)):
        for c in cc:
            row = []
            for i, y in enumerate(Y10):
                if y not in years: row.append([None, 'sin_dato']); continue
                def calc():
                    r, info = agrega(kk, l, c, i)
                    if k == 'ext' and r[0] is not None: r = [round(100 - r[0], 1), FLIP.get(r[1], r[1])]
                    if k == 'den': r = [round(r[0] / KM[c], 1), r[1]] if r[0] is not None else [None, 'sin_dato']
                    if k in ('u5', 'u75', 'u10'): cob[c] = {'unidades': info['miembros'], 'pob_cubierta_pct': info['pob_cubierta_pct'], 'excluidos': info['excluidos'], 'estado': info['estado'], 'regla': info['regla']}
                    elif info['excluidos'] or (info['pob_cubierta_pct'] is not None and info['pob_cubierta_pct'] < 100) or r[1] != 'dato':
                        cob.setdefault(l, {}).setdefault(c, {})[str(y)] = info
                    else: cob.get(l, {}).get(c, {}).pop(str(y), None)
                    return r
                r = fila(l, c, 'adrh', y, calc, k); row.append(r); REP['adrh'][(l, r[1])] += 1
            d['valores'][l][c] = row
    pr = d['procedencia']; pr['niveles'] = list(d['valores']); pr['agregado_capital_p07'] = TXT
    pr['aproximado'] = {'zonass': CAP, 'zonacap': 'todas'}
    json.dump(d, open(p, 'w'), separators=(',', ':'), ensure_ascii=False)
# ---------- Censo
def cagg(l, c, y):
    acc = None
    for s, w in miembros(l, c):
        x = C.get(('seccion', s, y))
        if x is None: return None, f'{s} sin dato en {y}'
        if acc is None: acc = {'t': 0, 'h': 0, 'm': 0, 'ex': 0, 'nx': 0, 'pir': [[0] * len(GR), [0] * len(GR)], 'nac': {n: 0 for n in NACS}}
        for q in ('t', 'h', 'm', 'ex', 'nx'): acc[q] += x[q] * w
        for a in (0, 1):
            for j in range(len(GR)): acc['pir'][a][j] += x['pir'][a][j] * w
        for n in NACS: acc['nac'][n] += x['nac'][n] * w
    return acc, None
for k in ('cpob', 'cext', 'cnx', 'cm15', 'cm65', 'cenv', 'cdep', 'cmasc', 'cden'):
    p = f'{OUT}/datos/{k}.json'; d = json.load(open(p)); d['valores'].setdefault('zonacap', {})
    for l, cc in (('zonass', CAP), ('zonacap', ZCS)):
        for c in cc:
            row = []
            for y in YC:
                def calc():
                    dd, mot = cagg(l, c, y); assert dd is not None, (k, c, y, mot)
                    v = ind_val(k, dd, KM[c])
                    if k == 'cpob': v = int(round(v))
                    return [v, 'dato'] if v is not None else [None, 'no_calculable', 'el denominador es 0']
                r = fila(l, c, 'censo', y, calc, k); row.append(r); REP['censo'][(l, r[1])] += 1
            d['valores'][l][c] = row
    pr = d['procedencia']; pr['niveles'] = list(d['valores']); pr['agregado_capital_p07'] = TXT; pr['aproximado'] = {'zonass': CAP, 'zonacap': 'todas'}
    json.dump(d, open(p, 'w'), separators=(',', ':'), ensure_ascii=False)
# ---------- perfil (pirámide y nacionalidades); los centros llevan recuentos prorrateados redondeados a la unidad
P = json.load(open(f'{OUT}/datos/perfil.json'))
for l, cc in (('zonass', CAP), ('zonacap', ZCS)):
    for c in cc:
        P['u'].pop(c, None)
        for y in YC:
            if not vale(l, c, 'censo', y)[0]: continue
            dd, _ = cagg(l, c, y)
            P['u'].setdefault(c, {})[str(y)] = {'p': [[int(round(v)) for v in s] for s in dd['pir']], 'n': [int(round(dd['nac'][n])) for n in NACS],
                                                't': int(round(dd['t'])), 'e': int(round(dd['ex']))}
json.dump(P, open(f'{OUT}/datos/perfil.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# ---------- geometría: centros, unión de las secciones de su centro principal (las 135); zonas, unión de sus secciones
os.makedirs(f'{OUT}/geo', exist_ok=True)
gz = json.load(open(f'{OUT}/geo/zonass_2026.json'))
for f in gz['features']:
    c = f['properties']['c']
    if c in CAP:
        nf = feat(c, f['properties']['n'], unary_union([G26[s] for s, x in SEC.items() if x['centro'] == c])); f.clear(); f.update(nf)
gz['procedencia']['fuente'] = gz['procedencia']['fuente'].split(' Almería capital:')[0] + (
    ' Almería capital: las 135 secciones por su centro principal en la tabla puente del Ayuntamiento (seccionado 2025); las 7 sin zona en la fuente, '
    'en Ciudad Jardín-Levante por decisión del responsable; las 9 mixtas se dibujan en su centro principal y sus recuentos se prorratean.')
json.dump(gz, open(f'{OUT}/geo/zonass_2026.json', 'w'), separators=(',', ':'), ensure_ascii=False)
json.dump({'type': 'FeatureCollection', 'procedencia': {'fuente': 'Unión de secciones del seccionado INE 2026 por zona principal de la tabla puente del Ayuntamiento de Almería '
           '(seccionado 2025; mapa municipal de centros de servicios sociales comunitarios, publicado el 22/04/2025, consultado el 08/12/2026). Aproximación por secciones.',
           'consulta': '2026-12-08', 'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística'},
           'features': [feat(z, ZON[z]['n'], unary_union([G26[s] for s in ZON[z]['secciones']])) for z in ZCS]},
          open(f'{OUT}/geo/zonacap_2026.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# ---------- controles
ctl = {}
for y in YC:
    t = {z: (cagg('zonass', z, y)[0] or {}).get('t') for z in CAP}
    ok = all(vale('zonass', z, 'censo', y)[0] for z in CAP)
    ctl[y] = {'centros_validos': [z for z in CAP if vale('zonass', z, 'censo', y)[0]], 'suma_centros': round(sum(t.values()), 3) if ok else None,
              'municipio': C[('municipio', '04013', y)]['t'], 'cuadra': ok and abs(sum(t.values()) - C[('municipio', '04013', y)]['t']) < 0.5,
              'zonas_validas': sum(1 for z in ZCS if vale('zonacap', z, 'censo', y)[0]),
              'suma_zonas_mas_sin_zona': (sum(cagg('zonacap', z, y)[0]['t'] for z in ZCS) + sum(C[('seccion', s, y)]['t'] for s, x in SEC.items() if not x['zona_capital']))
              if all(vale('zonacap', z, 'censo', y)[0] for z in ZCS) else None}
sup = json.load(open(f'{OUT}/superficies.json'))
sup['km2'].update(KM); sup['ns'].update({**{z: CENT[z]['secciones_con_peso'] for z in CAP}, **{z: len(ZON[z]['secciones']) for z in ZCS}})
json.dump(sup, open(f'{OUT}/superficies.json', 'w'))
# aceptación del Censo con la asignación de P07 (misma estructura que la de P06)
ACE = json.loads(json.dumps(g['REP']['aceptacion_censo'], default=str))
ZS = g['ZS']
for y in YC:
    zt = {}
    for z in ZS:
        if z in CAP: zt[z] = cagg('zonass', z, y)[0]['t'] if vale('zonass', z, 'censo', y)[0] else None
        else: zt[z] = (g['cagg']('zonass', z, y)[0] or {}).get('t')
    capsec = [s for (l, s, yy) in C if l == 'seccion' and yy == y and s[:5] == '04013']
    wv = lambda s: sum(w for z, w in SEC[s]['pesos'].items() if zt[z] is not None) if s in SEC else 0
    sin = sum(C[('seccion', s, y)]['t'] * (1 - wv(s)) for s in capsec)
    tz = sum(v for v in zt.values() if v is not None); prov = C[('provincia', '04', y)]['t']
    a = ACE[str(y)] if str(y) in ACE else ACE[y]
    a.update({'zonas_con_dato': sum(1 for v in zt.values() if v is not None), 'suma_zonas': round(tz, 3),
              'secciones_sin_asignar': sum(1 for s in capsec if wv(s) < 1), 'pob_sin_asignar': round(sin, 3), 'provincia': prov,
              'cuadra': abs(tz + sin - prov) < 0.5})
R = {'aceptacion_censo': ACE, 'filas_adrh': {f'{l}|{s}': n for (l, s), n in REP['adrh'].items()}, 'filas_censo': {f'{l}|{s}': n for (l, s), n in REP['censo'].items()},
     'control_censo_capital': ctl, 'km2': KM}
json.dump(R, open(f'{OUT}/informe_p07_agregados.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(R, ensure_ascii=False, indent=1)[:4000])
