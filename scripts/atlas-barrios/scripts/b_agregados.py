"""Barrios de Almería capital: agregados propios por barrio (ADRH, Censo, perfil) sobre el sitio base.
Uso: python3 -I b_agregados.py BASE ASIGNACION_P06.json CENSO_DIR ASIGNACION_BARRIOS.json OUT [--control]
Reglas (las de comarca, arciprestazgo y zona de la capital; funciones copiadas de atlas-p06/scripts/p06_agregados.py):
  - Recuento (pob ADRH, recuentos del Censo): suma; solo si todas sus secciones son dato (regla 4).
  - Medias del ADRH: ponderadas por la población (p) o por los hogares = pob/thog (h) del mismo año; entra una sección solo si
    su valor y su ponderador son dato; cobertura < 95 % del ponderador: sin valor. ext = 100 - %españoles agregado.
  - Censo: porcentajes y razones después de sumar los recuentos.
  - Densidad y superficie: no proceden (secciones enteras, varias con monte, puerto o rambla fuera del barrio).
  - Un barrio solo tiene fila en los años cuyo seccionado conserva todas sus secciones (control de contorno de P06, tolerancia 1 %).
--control: recalcula con las mismas funciones las 40 zonas de la capital (zonacap) y compara con los valores publicados.
"""
import json, sys, os, collections
BASE, ASGP06, CEN, ASGB, OUT = sys.argv[1:6]; CONTROL = '--control' in sys.argv
U = json.load(open(f'{BASE}/datos/unidades.json'))['unidades']
A = json.load(open(ASGP06)); X = json.load(open(ASGB))
CAS = json.load(open(f'{BASE}/datos/manifiesto.json'))['fuentes']
def rd(k): return json.load(open(f'{BASE}/datos/{k}.json'))
def geo_y(fuente, y): return CAS[fuente]['casado']['seccion'][str(y)]['seccionado']
# ---------- reglas (copiadas de p06_agregados.py)
def agg_sum(vals):
    if all(s == 'dato' for v, s, *_ in vals): return [sum(v for v, s, *_ in vals), 'dato'], 100.0
    return [None, 'sin_dato'], None
def agg_mean(vals, ws, wok=None):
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
KA = ('pob', 'edad', 'm18', 'm65a', 'thog', 'unip', 'ext', 'den', 'rnp', 'rbp', 'rnh', 'rbh', 'u5', 'u75', 'u10')
D = {k: rd(k) for k in KA}
Y10 = D['pob']['anios']; YC = [2021, 2022, 2023, 2024, 2025, 2026]
def esp_row(r): return [[round(100 - v, 1), FLIP.get(s, s)] if v is not None else [None, s] for v, s in r]
V = {k: D[k]['valores']['seccion'] for k in D if k not in ('ext', 'den')}
V['esp'] = {c: esp_row(r) for c, r in D['ext']['valores']['seccion'].items()}
def cell(k, c, i):
    r = V[k].get(c); return r[i] if r else [None, 'sin_dato']
def hog(c, i):
    p = cell('pob', c, i); t = cell('thog', c, i)
    return p[0] / t[0] if p[0] is not None and t[0] else None
def pesa_ok(k, c, i): return cell('pob', c, i)[1] == 'dato' and (WGT[k] == 'p' or cell('thog', c, i)[1] == 'dato')
def agrega(k, mm, i):
    vals = [cell(k, s, i) for s in mm]
    if k == 'pob': r, cov = agg_sum(vals)
    else:
        ws = [(cell('pob', s, i)[0] if WGT[k] == 'p' else hog(s, i)) for s in mm]
        r, cov = agg_mean(vals, ws, [pesa_ok(k, s, i) for s in mm])
    if r[0] is not None: r = [round(r[0], RND[k]) if RND[k] else int(round(r[0])), r[1]]
    return r, {'miembros': len(mm), 'excluidos': [s for s, v in zip(mm, vals) if v[0] is None or v[1] != 'dato'], 'pob_cubierta_pct': cov, 'estado': r[1], 'regla': 'regla 4: cotas y ocultos fuera'}
# ---------- validez por seccionado (como p07_capital.py)
COD_Y = {y: {f['properties']['c'] for f in json.load(open(f'{BASE}/geo/seccion_{y}.json'))['features'] if f['properties']['c'][:5] == '04013'} for y in A['seccionado']}
def validos(mm):
    out = {}
    for y, x in A['seccionado'].items():
        bad = {c: x['no_validas'].get(c, ['ausente', None]) for c in mm if c in x['no_validas'] or c not in COD_Y[y]}
        out[y] = {'vale': not bad, 'no_validas': bad}
    return out
# ---------- Censo (copiado de p06_agregados.py)
LV = {'Provincias': 'provincia', 'Municipios': 'municipio', 'Secciones': 'seccion'}
FC = {'69106': f'{CEN}/2c89940b-6d9b-489a-8f12-b4767ddc2ed0', '69107': f'{CEN}/b189e236-84d2-4107-8b84-3f4cce6abee3',
      '69109': f'{CEN}/../../69109.json', '66475': f'{CEN}/../../66475.json'}
def load(t):
    out = collections.defaultdict(dict)
    for s in json.load(open(FC[t])):
        md = s['MetaData']; l = [m for m in md if m['T3_Variable'] in LV][0]
        if LV[l['T3_Variable']] != 'seccion' or not str(l['Codigo']).startswith('04013'): continue
        dims = {m['T3_Variable']: m['Nombre'] for m in md if m['T3_Variable'] not in LV and m['T3_Variable'] != 'Tipo de dato'}
        assert s['T3_Unidad'] == 'Personas'
        for x in s['Data']: assert x['T3_TipoDato'] == 'Definitivo' and x['Valor'] is not None and not x.get('Notas')
        out[str(l['Codigo'])][tuple(sorted(dims.items()))] = {x['Anyo']: x['Valor'] for x in s['Data']}
    return out
def pick(Dd, key, y, **want):
    hits = [v for k, v in Dd[key].items() if all(dict(k).get(a) == b for a, b in want.items())]
    assert len(hits) == 1, (key, want, len(hits)); return hits[0].get(y)
NN = load('69106'); BB = load('69107'); EE = load('69109'); NAC = load('66475')
GR = [f'De {a} a {a+4} años' for a in range(0, 100, 5)] + ['100 y más años']
P = json.load(open(f'{BASE}/datos/perfil.json')); NACS = P['nacionalidades']; assert P['grupos'] == GR
C = {}
for c in NN:
    for y in YC:
        t = pick(NN, c, y, Sexo='Total', Nacionalidad='Total')
        if t is None: continue
        C[(c, y)] = {'t': t, 'h': pick(NN, c, y, Sexo='Hombres', Nacionalidad='Total'), 'm': pick(NN, c, y, Sexo='Mujeres', Nacionalidad='Total'),
            'ex': pick(NN, c, y, Sexo='Total', Nacionalidad='Extranjera'), 'nx': pick(BB, c, y, Sexo='Total', **{'Países': 'Extranjero'}),
            'pir': [[pick(EE, c, y, Sexo=s, **({'Grupos de edad': g} if g != '100 y más años' else {'Semiintervalos de edad': g})) for g in GR] for s in ('Hombres', 'Mujeres')],
            'nac': {n: pick(NAC, c, y, Sexo='Total', Nacionalidad=n) for n in NACS}}
def cagg(mm, y):
    d = None
    for s in mm:
        x = C.get((s, y))
        if x is None: return None, f'{s} sin dato en {y}'
        if d is None: d = json.loads(json.dumps(x)); continue
        for k in ('t', 'h', 'm', 'ex', 'nx'): d[k] += x[k]
        for a in (0, 1):
            for j in range(len(GR)): d['pir'][a][j] += x['pir'][a][j]
        for n in NACS: d['nac'][n] += x['nac'][n]
    return d, None
def ind_val(k, d):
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
CK = ('cpob', 'cext', 'cnx', 'cm15', 'cm65', 'cenv', 'cdep', 'cmasc', 'cden')
CD = {k: rd(k) for k in CK}
# ---------- motor común: filas de una unidad formada por secciones enteras
def filas(mm, np_den, motivo_fn):
    val = validos(mm); out = {}
    for k in KA:
        years = [2024] if k in ('u5', 'u75', 'u10') else Y10; kk = 'esp' if k == 'ext' else k; row = []; cob = {}
        for i, y in enumerate(Y10):
            if k == 'den': row.append([None, 'no_procede', np_den]); continue
            if y not in years: row.append([None, 'sin_dato']); continue
            gy = str(geo_y('adrh', y))
            if not val[gy]['vale']: row.append([None, 'no_procede', motivo_fn(gy, val[gy]['no_validas'])]); continue
            r, info = agrega(kk, mm, i)
            if k == 'ext' and r[0] is not None: r = [round(100 - r[0], 1), FLIP.get(r[1], r[1])]
            if info['excluidos'] or (info['pob_cubierta_pct'] is not None and info['pob_cubierta_pct'] < 100) or r[1] != 'dato': cob[str(y)] = info
            row.append(r)
        out[k] = (row, cob)
    for k in CK:
        row = []
        for y in YC:
            if k == 'cden': row.append([None, 'no_procede', np_den]); continue
            gy = str(geo_y('censo', y))
            if not val[gy]['vale']: row.append([None, 'no_procede', motivo_fn(gy, val[gy]['no_validas'])]); continue
            dd, mot = cagg(mm, y); assert dd is not None, (k, y, mot)
            v = ind_val(k, dd)
            if k == 'cpob': v = int(round(v))
            row.append([v, 'dato'] if v is not None else [None, 'no_calculable', 'el denominador es 0'])
        out[k] = (row, {})
    perf = {}
    for y in YC:
        if not val[str(geo_y('censo', y))]['vale']: continue
        dd, _ = cagg(mm, y)
        perf[str(y)] = {'p': [[int(round(v)) for v in s] for s in dd['pir']], 'n': [int(round(dd['nac'][n])) for n in NACS], 't': int(round(dd['t'])), 'e': int(round(dd['ex']))}
    return out, perf, val
MOT = lambda gy, nv: (f'el seccionado de {gy} cambia {len(nv)} de sus secciones respecto al de 2025-2026 con el que se asignaron los barrios; '
                      'la asignación no se traslada a otro seccionado')
# ---------- control: zonas de la capital publicadas
if CONTROL:
    ZC = sorted(c for c, u in U.items() if u['l'] == 'zonacap'); dif = []; n = 0
    pub = {**{k: rd(k) for k in KA}, **CD}; Ppub = P['u']
    for z in ZC:
        mm = sorted(s for s, u in U.items() if u['l'] == 'seccion' and u.get('zc') == z)
        out, perf, _ = filas(mm, 'x', lambda gy, nv: 'x')
        for k, (row, _) in out.items():
            for i, (a, b) in enumerate(zip(row, pub[k]['valores']['zonacap'][z])):
                if a[1] in ('no_procede',) and b[1] == 'no_procede': n += 1; continue
                n += 1
                if a[:2] != b[:2]: dif.append((k, z, i, a, b))
        for y, x in perf.items():
            n += 1
            if Ppub.get(z, {}).get(y) != x: dif.append(('perfil', z, y))
    print('CONTROL zonacap: comparadas', n, 'distintas', len(dif)); [print(d) for d in dif[:30]]
    sys.exit(0 if not dif else 1)
# ---------- barrios
BAR = X['barrios']; SEC = X['secciones']
MM = {b: sorted(s for s, x in SEC.items() if x['barrio'] == b) for b in BAR}
NP_DEN = ('la superficie del barrio es la de sus secciones enteras, que en varias incluye monte, puerto, rambla o suelo rústico; '
          'la densidad no describe el barrio')
RES = {}; PERF = {}; VAL = {}
for b, mm in MM.items():
    if not mm: continue
    RES[b], PERF[b], VAL[b] = filas(mm, NP_DEN, MOT)
TXT = ('Barrio de Almería capital: agregado propio de sus secciones enteras (plano «Zonas Almería», Wikimedia Commons, georreferenciado '
       'sobre el seccionado de 2026; fuera del plano, unidades periféricas por entidad singular del callejero del INE a 31-12-2024). Mismas reglas que comarca, arciprestazgo y zona de la capital; solo en los años cuyo seccionado conserva todas sus secciones.')
for k in KA + CK:
    p = f'{OUT}/datos/{k}.json'; d = json.load(open(p)); d['valores']['barrio'] = {}
    for b in RES:
        row, cob = RES[b][k]; d['valores']['barrio'][b] = row
        if cob: d.setdefault('cobertura_agregado', {}).setdefault('barrio', {})[b] = cob
    pr = d['procedencia']; pr['niveles'] = list(d['valores']); pr['agregado_barrios'] = TXT
    if isinstance(pr.get('aproximado'), dict): pr['aproximado']['barrio'] = 'todas'
    else: pr['aproximado'] = {'barrio': 'todas'}
    json.dump(d, open(p, 'w'), separators=(',', ':'), ensure_ascii=False)
Pp = json.load(open(f'{OUT}/datos/perfil.json'))
for b, x in PERF.items(): Pp['u'][b] = x
json.dump(Pp, open(f'{OUT}/datos/perfil.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# controles de aceptación (Censo): barrios + sin barrio = municipio
ctl = {}
for y in YC:
    gy = str(geo_y('censo', y)); ok = [b for b in RES if VAL[b][gy]['vale']]
    tb = sum(cagg(MM[b], y)[0]['t'] for b in ok)
    sin = sum(C[(s, y)]['t'] for s, x in SEC.items() if not x['barrio'] and (s, y) in C)
    otros = sum(C[(s, y)]['t'] for b in RES if b not in ok for s in MM[b] if (s, y) in C)
    mun = sum(v['t'] for (s, yy), v in C.items() if yy == y)
    ajenas = {s: v['t'] for (s, yy), v in C.items() if yy == y and s not in SEC}
    ctl[y] = {'barrios_validos': len(ok), 'suma_barrios_validos': tb, 'barrios_no_validos_pob': otros, 'sin_barrio': sin,
              'secciones_del_anio_ausentes_en_2026': ajenas, 'suma_secciones_municipio': mun,
              'cuadra': abs(tb + otros + sin + sum(ajenas.values()) - mun) < 0.5}
R = {'control_censo': ctl, 'validez': {b: {y: v['vale'] for y, v in VAL[b].items()} for b in VAL},
     'no_validas': {b: {y: v['no_validas'] for y, v in VAL[b].items() if not v['vale']} for b in VAL}}
json.dump(R, open(f'{OUT}/../salida/informe_agregados_barrios.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(ctl, ensure_ascii=False, indent=1)); print({y: sum(1 for b in VAL if VAL[b][y]['vale']) for y in A['seccionado']})
