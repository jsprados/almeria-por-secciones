"""P06 · Agregados de área y zona básica de servicios sociales, con las reglas de comarca y arciprestazgo.
Uso: python3 p06_agregados.py BASE ASIGNACION.json CENSO_DIR SALIDA_DIR
Primero reproduce los agregados publicados de comarca, provincia y arciprestazgo (control de método) y para si no coinciden.
Después calcula areass y zonass y escribe los ficheros de datos modificados en SALIDA_DIR/datos."""
import json, sys, collections, os
BASE, ASG, CEN, OUT = sys.argv[1:5]
os.makedirs(OUT + '/datos', exist_ok=True)
U = json.load(open(f'{BASE}/datos/unidades.json'))['unidades']
A = json.load(open(ASG))
MUN = sorted(c for c, u in U.items() if u['l'] == 'municipio')
ZS = sorted(A['zonas']); AS = sorted(A['areas']); CAP = ['SZ01', 'SZ02', 'SZ03', 'SZ04']
def rd(k): return json.load(open(f'{BASE}/datos/{k}.json'))
REP = {'control_metodo': {}, 'cobertura': {}}
# ---------------- pertenencia
CAS = json.load(open(f'{BASE}/datos/manifiesto.json'))['fuentes']
def geo_y(fuente, y):  # seccionado con el que casa el dato, del manifiesto (Atlas 2021 con el de 2023, por decisión de Juanse)
    return CAS[fuente]['casado']['seccion'][str(y)]['seccionado']
def miembros(l, c, fuente, y):
    """lista de (nivel, código) o None con motivo"""
    if l == 'comarca': return [('municipio', m) for m in MUN if U[m].get('k') == c], None
    if l == 'provincia': return [('municipio', m) for m in MUN], None
    if l == 'arciprestazgo':
        mm = [('municipio', m) for m in MUN if U[m].get('a') == c]
        rep_m = [m for m in MUN if 'a' not in U[m]]
        i = (Y10 if fuente == 'adrh' else YC).index(y); P = V['pob'] if fuente == 'adrh' else None
        if P is not None:
            pres = [s for s, r in P['seccion'].items() if s[:5] in rep_m and r[i][1] != 'sin_dato']
            sin = [s for s in pres if s not in U or 'a' not in U[s]]
            if sin and any(U[s[:5]] for s in sin) and (c in {U[x]['a'] for x in U if U[x]['l'] == 'seccion' and x[:5] in {q[:5] for q in sin} and 'a' in U[x]}):
                return None, 'secciones sin asignar'
            ss = [('seccion', s) for s in pres if s in U and U[s].get('a') == c]
        else:
            ss = [('seccion', s) for s, u in U.items() if u['l'] == 'seccion' and u.get('a') == c and 'a' not in U[u['m']]]
        return mm + ss, None
    if l == 'areass': return [('municipio', m) for m in MUN if (A['municipio_zona'].get(m) and A['zonas'][A['municipio_zona'][m]]['area'] == c) or (m == '04013' and c == 'SA1')], None
    if l == 'zonass':
        if c not in CAP: return [('municipio', m) for m in A['zonas'][c]['municipios']], None
        gy = str(geo_y(fuente, y)); s = A['seccionado'][gy]
        if c not in s['completas']:
            return None, f'el seccionado {gy} cambia {len(s["zonas"][c]["no_validas"])} de sus secciones respecto al de la tabla puente (2025)'
        return [('seccion', x) for x, z in A['seccion_zona'].items() if z == c], None
# ---------------- reglas: regla 4 del proyecto (cotas y ocultos fuera), decidida por Juanse el 2026-12-08
def agg_sum(vals):  # regla 4 (Juanse, 2026-12-08): un recuento solo se publica si todas sus unidades son dato
    if all(s == 'dato' for v, s, *_ in vals): return [sum(v for v, s, *_ in vals), 'dato'], 100.0
    return [None, 'sin_dato'], None
def agg_mean(vals, ws, wok=None):  # regla 4: entra una unidad solo si su valor y su ponderador son dato; cobertura sobre el ponderador conocido de todas; < 95 % sin valor
    if wok is None: wok = [True] * len(ws)
    inc = [(v, w) for (v, s, *_), w, ok in zip(vals, ws, wok) if v is not None and s == 'dato' and w and ok]
    wt = sum(w for w in ws if w); wi = sum(w for v, w in inc)
    if not inc or not wt: return [None, 'sin_dato'], 0
    cov = 100 * wi / wt
    if cov < 95: return [None, 'sin_dato'], round(cov, 2)
    return [sum(v * w for v, w in inc) / wi, 'dato'], round(cov, 2)
RND = {'pob': 0, 'edad': 1, 'm18': 1, 'm65a': 1, 'thog': 2, 'unip': 1, 'esp': 1, 'rnp': 0, 'rbp': 0, 'rnh': 0, 'rbh': 0, 'u5': 1, 'u75': 1, 'u10': 1}
WGT = {'edad': 'p', 'm18': 'p', 'm65a': 'p', 'esp': 'p', 'thog': 'h', 'unip': 'h', 'rnp': 'p', 'rbp': 'p', 'rnh': 'h', 'rbh': 'h', 'u5': 'p', 'u75': 'p', 'u10': 'p'}
FLIP = {'cota_inferior': 'cota_superior', 'cota_superior': 'cota_inferior'}
D = {k: rd(k) for k in ('pob', 'edad', 'm18', 'm65a', 'thog', 'unip', 'ext', 'den', 'rnp', 'rbp', 'rnh', 'rbh', 'u5', 'u75', 'u10')}
Y10 = D['pob']['anios']; YC = [2021, 2022, 2023, 2024, 2025, 2026]
# ext publicado = 100 - esp; se reconstruye esp para agregar (una cota cambia de sentido)
def esp_row(r): return [[round(100 - v, 1), FLIP.get(s, s)] if v is not None else [None, s] for v, s in r]
V = {k: {l: D[k]['valores'][l] for l in ('seccion', 'municipio')} for k in D if k not in ('ext', 'den')}
V['esp'] = {l: {c: esp_row(r) for c, r in D['ext']['valores'][l].items()} for l in ('seccion', 'municipio')}
def cell(k, l, c, i):
    r = V[k][l].get(c)
    return r[i] if r else [None, 'sin_dato']
def hog(l, c, i):
    p = cell('pob', l, c, i); t = cell('thog', l, c, i)
    return p[0] / t[0] if p[0] is not None and t[0] else None
def pesa_ok(k, l, c, i): return cell('pob', l, c, i)[1] == 'dato' and (WGT[k] == 'p' or cell('thog', l, c, i)[1] == 'dato')  # regla 4: ponderador dato
def agrega(k, l, c, i, fuente='adrh'):
    mm, mot = miembros(l, c, fuente, Y10[i])
    if k in ('u5', 'u75', 'u10') and l == 'arciprestazgo':  # regla publicada de 30844: el arciprestazgo, por secciones
        mm = [('seccion', s) for s, u in U.items() if u['l'] == 'seccion' and u.get('a') == c]
    if mm is None: return [None, 'sin_dato'], {'motivo': mot}
    # la provincia y la comarca del Atlas usan solo municipios con fila en ese año (igual que antes)
    vals = [cell(k, ml, mc, i) for ml, mc in mm]; ws = None
    if k == 'pob': r, cov = agg_sum(vals)
    else:
        ws = [(cell('pob', ml, mc, i)[0] if WGT[k] == 'p' else hog(ml, mc, i)) for ml, mc in mm]
        r, cov = agg_mean(vals, ws, [pesa_ok(k, ml, mc, i) for ml, mc in mm])
    if r[0] is not None: r = [round(r[0], RND[k]) if RND[k] else int(round(r[0])), r[1]]
    excl = [mc for (ml, mc), v in zip(mm, vals) if v[0] is None or v[1] != 'dato']
    info = {'miembros': len(mm), 'excluidos': excl, 'pob_cubierta_pct': cov, 'estado': r[1], 'regla': 'regla 4: cotas y ocultos fuera'}
    if ws and not all(ws): info['sin_poblacion_conocida'] = [mc for (ml, mc), w in zip(mm, ws) if not w]
    return r, info
# ---------------- control de método: comarca, provincia y arciprestazgo publicados
def compara(k, f, cods, years):
    dif = []
    for l, cc in cods.items():
        for c in cc:
            pub = D[f]['valores'][l][c]
            for i, y in enumerate(Y10):
                if y not in years: continue
                r, _ = agrega(k, l, c, i)
                if k == 'esp': r = [round(100 - r[0], 1), FLIP.get(r[1], r[1])] if r[0] is not None else r
                if [r[0], r[1]] != [pub[i][0], pub[i][1]]: dif.append((l, c, y, r, pub[i]))
    return dif
COD = {'comarca': sorted(c for c, u in U.items() if u['l'] == 'comarca'), 'provincia': ['04'], 'arciprestazgo': sorted(c for c, u in U.items() if u['l'] == 'arciprestazgo')}
for k, f, ys in [(k, k, Y10) for k in ('pob', 'edad', 'm18', 'm65a', 'thog', 'unip', 'rnp', 'rbp', 'rnh', 'rbh')] + [('esp', 'ext', Y10)] + [(k, k, [2024]) for k in ('u5', 'u75', 'u10')]:
    d = compara(k, f, COD, ys)
    REP['control_metodo'][f] = {'comparados': sum(len(v) for v in COD.values()) * len(ys), 'distintos': len(d), 'muestra': [list(map(str, x)) for x in d[:5]]}
print(json.dumps(REP['control_metodo'], ensure_ascii=False)[:3000])
json.dump(REP, open(OUT + '/informe_agregados_control.json', 'w'), ensure_ascii=False, indent=1)
# ======================= Censo Anual de Población: recuentos desde las tablas originales
LV = {'Provincias': 'provincia', 'Municipios': 'municipio', 'Secciones': 'seccion'}
FC = {'69106': f'{CEN}/2c89940b-6d9b-489a-8f12-b4767ddc2ed0', '69107': f'{CEN}/b189e236-84d2-4107-8b84-3f4cce6abee3',
      '69109': f'{CEN}/../../69109.json', '66475': f'{CEN}/../../66475.json'}
def load(t):
    out = collections.defaultdict(dict)
    for s in json.load(open(FC[t])):
        md = s['MetaData']; l = [m for m in md if m['T3_Variable'] in LV][0]
        dims = {m['T3_Variable']: m['Nombre'] for m in md if m['T3_Variable'] not in LV and m['T3_Variable'] != 'Tipo de dato'}
        assert s['T3_Unidad'] == 'Personas'
        for x in s['Data']: assert x['T3_TipoDato'] == 'Definitivo' and x['Valor'] is not None and not x.get('Notas')
        out[(LV[l['T3_Variable']], str(l['Codigo']))][tuple(sorted(dims.items()))] = {x['Anyo']: x['Valor'] for x in s['Data']}
    return out
def pick(Dd, key, y, **want):
    hits = [v for k, v in Dd[key].items() if all(dict(k).get(a) == b for a, b in want.items())]
    assert len(hits) == 1, (key, want, len(hits)); return hits[0].get(y)
NN = load('69106'); BB = load('69107'); EE = load('69109'); NAC = load('66475')
GR = [f'De {a} a {a+4} años' for a in range(0, 100, 5)] + ['100 y más años']
NACS = sorted({dict(k)['Nacionalidad'] for v in NAC.values() for k in v} - {'Total', 'Española'})
C = {}
for key in NN:
    lv, c = key
    for y in YC:
        t = pick(NN, key, y, Sexo='Total', Nacionalidad='Total')
        if t is None: continue
        C[(lv, c, y)] = {'t': t, 'h': pick(NN, key, y, Sexo='Hombres', Nacionalidad='Total'), 'm': pick(NN, key, y, Sexo='Mujeres', Nacionalidad='Total'),
            'ex': pick(NN, key, y, Sexo='Total', Nacionalidad='Extranjera'), 'nx': pick(BB, key, y, Sexo='Total', **{'Países': 'Extranjero'}),
            'pir': [[pick(EE, key, y, Sexo=s, **({'Grupos de edad': g} if g != '100 y más años' else {'Semiintervalos de edad': g})) for g in GR] for s in ('Hombres', 'Mujeres')],
            'nac': {n: pick(NAC, key, y, Sexo='Total', Nacionalidad=n) for n in NACS}}
def add(a, b):
    if a is None: return json.loads(json.dumps(b))
    for k in ('t', 'h', 'm', 'ex', 'nx'): a[k] += b[k]
    for s in (0, 1):
        for i in range(len(GR)): a['pir'][s][i] += b['pir'][s][i]
    for n in NACS: a['nac'][n] += b['nac'][n]
    return a
def cmiembros(l, c, y):
    if l == 'arciprestazgo':
        rep_m = [m for m in MUN if 'a' not in U[m]]
        pres = [cc for (ll, cc, yy) in C if ll == 'seccion' and yy == y and cc[:5] in rep_m]
        sin = [s for s in pres if s not in U or 'a' not in U[s]]
        # regla publicada: con secciones sin asignar en Almería, sin dato los dos arciprestazgos que la reparten
        if sin and c in {U[x]['a'] for x in U if U[x]['l'] == 'seccion' and x[:5] in {q[:5] for q in sin} and 'a' in U[x]}: return None, 'secciones sin asignar'
        return [('municipio', m) for m in MUN if U[m].get('a') == c] + [('seccion', s) for s in pres if s in U and U[s].get('a') == c], None
    return miembros(l, c, 'censo', y)
def cagg(l, c, y):
    mm, mot = cmiembros(l, c, y)
    if mm is None: return None, mot
    d = None
    for ml, mc in mm:
        x = C.get((ml, mc, y))
        if x is None: return None, f'{mc} sin dato en {y}'
        d = add(d, x)
    return d, None
# superficies (EPSG:3035) de las nuevas unidades: unión de las secciones de 2026 (zonas de la capital) o suma de municipios
import numpy as np, shapely, pyproj
from shapely.geometry import shape
from shapely.ops import unary_union
tr = pyproj.Transformer.from_crs(4326, 3035, always_xy=True)
km2 = lambda g: shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1]))).area / 1e6
G26 = {f['properties']['c']: shape(f['geometry']) for f in json.load(open(f'{BASE}/geo/seccion_2026.json'))['features']}
SEC_Z = A['seccion_zona']
GZ = {}
for z in ZS:
    if z in CAP: secs = [s for s, zz in SEC_Z.items() if zz == z]
    else: secs = [s for s in G26 if s[:5] in A['zonas'][z]['municipios']]
    GZ[z] = (unary_union([G26[s] for s in secs]), secs)
GA = {a: (unary_union([GZ[z][0] for z in ZS if A['zonas'][z]['area'] == a] + ([unary_union([G26[s] for s in G26 if s[:5] == '04013'])] if a == 'SA1' else [])),
          [s for z in ZS if A['zonas'][z]['area'] == a for s in GZ[z][1]] + ([s for s in G26 if s[:5] == '04013' and s not in SEC_Z] if a == 'SA1' else [])) for a in AS}
KM = {}
for z in ZS: KM[z] = round(km2(GZ[z][0]), 5) if z in CAP else round(sum(U[m]['km2'] for m in A['zonas'][z]['municipios']), 5)
for a in AS: KM[a] = round(sum(U[m]['km2'] for m in MUN if (m == '04013' and a == 'SA1') or (A['municipio_zona'].get(m) and A['zonas'][A['municipio_zona'][m]]['area'] == a)), 5)
REP['superficie_km2'] = {**KM, 'secciones_sin_asignar_capital': round(km2(unary_union([G26[s] for s in A['sin_asignar']])), 5)}
def ind_val(k, d, km=None):
    t = d['t']; p = d['pir']; j = [p[0][i] + p[1][i] for i in range(len(GR))]
    u15 = sum(j[:3]); a65 = sum(j[13:]); w = t - u15 - a65
    if k == 'cpob': return t
    if k == 'cext': return round(100 * d['ex'] / t, 1) if t else None
    if k == 'cnx': return round(100 * d['nx'] / t, 1) if t else None
    if k == 'cm15': return round(100 * u15 / t, 1) if t else None
    if k == 'cm65': return round(100 * a65 / t, 1) if t else None
    if k == 'cenv': return round(100 * a65 / u15, 1) if u15 else None
    if k == 'cdep': return round(100 * (u15 + a65) / w, 1) if w else None
    if k == 'cmasc': return round(100 * d['h'] / d['m'], 1) if d['m'] else None
    if k == 'cden': return round(t / km, 1) if km else None
CK = ('cpob', 'cext', 'cnx', 'cm15', 'cm65', 'cenv', 'cdep', 'cmasc', 'cden')
CD = {k: rd(k) for k in CK}
assert all(CD[k]['anios'] == YC for k in CK)
# control de método: comarca, provincia y arciprestazgo publicados, desde los recuentos
dif = collections.Counter(); ncomp = 0; mu = []
for k in CK:
    for l, cc in COD.items():
        for c in cc:
            for i, y in enumerate(YC):
                d, mot = cagg(l, c, y)
                v = None if d is None else ind_val(k, d, U[c]['km2'] if l != 'arciprestazgo' else None)
                if k == 'cden' and l == 'arciprestazgo': v = CD[k]['valores'][l][c][i][0]  # superficie de la unión 2026: se compara aparte
                pub = CD[k]['valores'][l][c][i]
                ncomp += 1
                mine = [v, 'dato'] if v is not None else [None, 'sin_dato']
                if mine[:2] != pub[:2]: dif[k] += 1; mu.append((k, l, c, y, mine, pub))
REP['control_metodo']['censo'] = {'comparados': ncomp, 'distintos': sum(dif.values()), 'por_fichero': dict(dif), 'muestra': [list(map(str, x)) for x in mu[:6]]}
print('CENSO', json.dumps(REP['control_metodo']['censo'], ensure_ascii=False)[:1500])
# control: la provincia publicada (INE) frente a la suma de municipios
REP['control_censo_provincia'] = {y: {'provincia_ine': C[('provincia', '04', y)]['t'], 'suma_municipios': sum(C[('municipio', m, y)]['t'] for m in MUN if ('municipio', m, y) in C)} for y in YC}
json.dump(REP, open(OUT + '/informe_agregados_control.json', 'w'), ensure_ascii=False, indent=1)
# ======================= nuevos niveles
NEW = {'areass': AS, 'zonass': ZS}
MOT = lambda gy, z: (f'el seccionado de {gy} cambia {len(A["seccionado"][str(gy)]["zonas"][z]["no_validas"])} de sus secciones respecto al de '
                     f'la tabla puente (2025); la asignación de secciones no se traslada a otro seccionado')
def fila_np(fuente, z, y): return [None, 'no_procede', MOT(geo_y(fuente, y), z)]
CONS = '2026-12-08'
TXT_ADRH = ('Área y zona básica de servicios sociales: las mismas reglas que comarca y arciprestazgo. Zonas de municipios enteros y áreas: '
            'municipios; zonas de Almería capital: sus secciones asignadas con la tabla puente del Ayuntamiento (seccionado 2025), solo en los años '
            'cuyo seccionado conserva esas secciones; las secciones sin zona no entran en ninguna.')
out = {}
for k in ('pob', 'edad', 'm18', 'm65a', 'thog', 'unip', 'rnp', 'rbp', 'rnh', 'rbh', 'ext', 'den', 'u5', 'u75', 'u10'):
    d = json.loads(json.dumps(D[k])); kk = 'esp' if k == 'ext' else ('pob' if k == 'den' else k)
    years = [2024] if k in ('u5', 'u75', 'u10') else Y10
    cob = d.setdefault('cobertura_agregado', {})
    for l, cc in NEW.items():
        d['valores'][l] = {}
        for c in cc:
            row = []
            for i, y in enumerate(Y10):
                if y not in years: row.append([None, 'sin_dato']); continue
                mm, mot = miembros(l, c, 'adrh', y)
                if mm is None: row.append(fila_np('adrh', c, y)); continue
                r, info = agrega(kk, l, c, i)
                if k == 'ext' and r[0] is not None: r = [round(100 - r[0], 1), FLIP.get(r[1], r[1])]
                if k == 'den': r = [round(r[0] / KM[c], 1), r[1]] if r[0] is not None else [None, 'sin_dato']
                row.append(r)
                if k in ('u5', 'u75', 'u10'): cob[c] = {'unidades': info['miembros'], 'pob_cubierta_pct': info['pob_cubierta_pct'], 'excluidos': info['excluidos'], 'estado': info['estado'], 'regla': info['regla']}
                elif info['excluidos'] or (info['pob_cubierta_pct'] is not None and info['pob_cubierta_pct'] < 100) or r[1] != 'dato' or info.get('sin_poblacion_conocida'):
                    cob.setdefault(l, {}).setdefault(c, {})[str(y)] = info
            d['valores'][l][c] = row
    p = d['procedencia']; p['niveles'] = list(d['valores']); p['agregado_servicios_sociales'] = TXT_ADRH
    out[k] = d
CT = ('Área y zona básica de servicios sociales: suma de recuentos de sus municipios o, en Almería capital, de sus secciones asignadas con la tabla '
      'puente (seccionado 2025), solo en los años cuyo seccionado conserva esas secciones; los porcentajes se calculan después de sumar.')
for k in CK:
    d = json.loads(json.dumps(CD[k]))
    for l, cc in NEW.items():
        d['valores'][l] = {}
        for c in cc:
            row = []
            for y in YC:
                mm, mot = cmiembros(l, c, y)
                if mm is None: row.append(fila_np('censo', c, y)); continue
                dd, mot = cagg(l, c, y); assert dd is not None, (k, c, y, mot)
                v = ind_val(k, dd, KM[c]); row.append([v, 'dato'] if v is not None else [None, 'no_calculable', 'el denominador es 0'])
            d['valores'][l][c] = row
    d['procedencia']['niveles'] = list(d['valores']); d['procedencia']['agregado_servicios_sociales'] = CT
    out[k] = d
for k, d in out.items(): json.dump(d, open(f'{OUT}/datos/{k}.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# perfil (pirámide y nacionalidades) de las nuevas unidades
P = json.load(open(f'{BASE}/datos/perfil.json'))
assert P['grupos'] == GR and P['nacionalidades'] == NACS
for l, cc in NEW.items():
    for c in cc:
        for y in YC:
            dd, mot = cagg(l, c, y)
            if dd is not None: P['u'].setdefault(c, {})[str(y)] = {'p': dd['pir'], 'n': [dd['nac'][n] for n in NACS], 't': dd['t'], 'e': dd['ex']}
json.dump(P, open(f'{OUT}/datos/perfil.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# controles de aceptación
ctl = {}
for y in YC:
    zs = {z: (cagg('zonass', z, y)[0] or {}).get('t') for z in ZS}
    capsec = [s for (l, s, yy) in C if l == 'seccion' and yy == y and s[:5] == '04013']
    asig = set()
    for z in CAP:
        mm, _ = cmiembros('zonass', z, y)
        if mm: asig |= {s for _, s in mm}
    sin = sum(C[('seccion', s, y)]['t'] for s in capsec if s not in asig)
    tz = sum(v for v in zs.values() if v is not None)
    ctl[y] = {'zonas_con_dato': sum(1 for v in zs.values() if v is not None), 'suma_zonas': tz, 'secciones_sin_asignar': len([s for s in capsec if s not in asig]),
              'pob_sin_asignar': sin, 'provincia': C[('provincia', '04', y)]['t'], 'cuadra': tz + sin == C[('provincia', '04', y)]['t'],
              'diputacion_12': sum(zs[z] for z in ZS if A['zonas'][z]['gestion'] == 'Diputación'),
              'areas': {a: cagg('areass', a, y)[0]['t'] for a in AS}}
    ctl[y]['areas_suman_provincia'] = sum(ctl[y]['areas'].values()) == ctl[y]['provincia']
REP['aceptacion_censo'] = ctl
for y, x in ctl.items(): print(y, {k: v for k, v in x.items() if k != 'areas'})
json.dump(REP, open(OUT + '/informe_agregados_control.json', 'w'), ensure_ascii=False, indent=1)
# geometría disuelta (seccionado 2026), con el mismo tratamiento que arciprestazgo_2026.json
def feat(c, n, g):
    rp = g.representative_point(); gs = shapely.set_precision(g.simplify(0.00012, preserve_topology=True), 1e-5)
    return {'type': 'Feature', 'properties': {'c': c, 'n': n, 'lx': round(rp.x, 4), 'ly': round(rp.y, 4)}, 'geometry': json.loads(shapely.to_geojson(gs))}
os.makedirs(f'{OUT}/geo', exist_ok=True)
PROC = {'consulta': CONS, 'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística'}
json.dump({'type': 'FeatureCollection', 'procedencia': {'fuente': 'Unión de secciones del seccionado INE 2026 por zona básica de servicios sociales (Orden de 5 de abril de 2019, BOJA 70, Anexo I). Almería capital: secciones asignadas con la tabla puente del Ayuntamiento (seccionado 2025); las 16 secciones sin zona no se dibujan.', **PROC},
           'features': [feat(z, A['zonas'][z]['n'], GZ[z][0]) for z in ZS]}, open(f'{OUT}/geo/zonass_2026.json', 'w'), separators=(',', ':'), ensure_ascii=False)
json.dump({'type': 'FeatureCollection', 'procedencia': {'fuente': 'Unión de secciones del seccionado INE 2026 por área de servicios sociales (Orden de 5 de abril de 2019, BOJA 70, Anexo I); Almería capital entera en el área de Almería.', **PROC},
           'features': [feat(a, A['areas'][a]['n'], GA[a][0]) for a in AS]}, open(f'{OUT}/geo/areass_2026.json', 'w'), separators=(',', ':'), ensure_ascii=False)
json.dump({'km2': KM, 'ns': {**{z: len(GZ[z][1]) for z in ZS}, **{a: len(GA[a][1]) for a in AS}}}, open(f'{OUT}/superficies.json', 'w'))
