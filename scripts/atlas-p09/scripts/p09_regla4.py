"""P09 · Recalcula los agregados propios del Atlas (ADRH) con la regla 4 del proyecto: las unidades con cota u oculto no entran.
Uso: python3 -I p09_regla4.py SITIO ASIGNACION_P07.json SALIDA_DIR [--solo-control]

1. Control: con la regla del pipeline (herencia de cotas, funciones agg_sum/agg_mean copiadas de atlas-p06/scripts/p06_agregados.py)
   y la pertenencia de cada nivel (P06: comarca, provincia, arciprestazgo, áreas y zonas; P07: centros con prorrateo y zonas de la
   capital; P08: partidos, distritos sanitarios y zonas básicas), reproduce TODAS las celdas publicadas. Si alguna no coincide, para.
2. Regla 4: recalcula cada celda. Media: entra una unidad solo si su valor y su ponderador (población; para hogares, población y
   tamaño del hogar) son «dato»; la cobertura se mide sobre el ponderador conocido de todas las unidades; por debajo del 95 % no hay
   valor. Recuento: solo si todas las unidades son «dato»; si no, sin valor (el recuento quedaría incompleto). Las celdas no_procede
   se conservan. La densidad sigue a la población (sin valor si la población queda sin valor).
3. Escribe en SALIDA_DIR/datos los ficheros que cambian y un informe con cada celda cambiada."""
import json, sys, os, collections, copy
SITIO, P07, OUT = sys.argv[1:4]; SOLO = '--solo-control' in sys.argv; PESO_LAXO = '--peso-laxo' in sys.argv  # variante de contraste: ponderador en cota admitido
rd = lambda k: json.load(open(f'{SITIO}/datos/{k}.json'))
U = rd('unidades')['unidades']; X = json.load(open(P07))
MUN = sorted(c for c, u in U.items() if u['l'] == 'municipio')
CAP = ['SZ01', 'SZ02', 'SZ03', 'SZ04']
KS = ['pob', 'edad', 'm18', 'm65a', 'thog', 'unip', 'rnp', 'rbp', 'rnh', 'rbh', 'ext', 'u5', 'u75', 'u10']
D = {k: rd(k) for k in KS + ['den']}
Y10 = D['pob']['anios']; assert all(D[k]['anios'] == Y10 for k in KS)
RND = {'pob': 0, 'edad': 1, 'm18': 1, 'm65a': 1, 'thog': 2, 'unip': 1, 'esp': 1, 'rnp': 0, 'rbp': 0, 'rnh': 0, 'rbh': 0, 'u5': 1, 'u75': 1, 'u10': 1}
WGT = {'edad': 'p', 'm18': 'p', 'm65a': 'p', 'esp': 'p', 'thog': 'h', 'unip': 'h', 'rnp': 'p', 'rbp': 'p', 'rnh': 'h', 'rbh': 'h', 'u5': 'p', 'u75': 'p', 'u10': 'p'}
FLIP = {'cota_inferior': 'cota_superior', 'cota_superior': 'cota_inferior'}
def esp_row(r): return [[round(100 - v, 1), FLIP.get(s, s)] if v is not None else [None, s] for v, s, *_ in r]
V = {k: {l: D[k]['valores'][l] for l in ('seccion', 'municipio')} for k in KS if k != 'ext'}
V['esp'] = {l: {c: esp_row(r) for c, r in D['ext']['valores'][l].items()} for l in ('seccion', 'municipio')}
def cell(k, l, c, i):
    r = V[k][l].get(c); return r[i][:2] if r else [None, 'sin_dato']
# ---------- reglas del pipeline (copia literal de p06_agregados.py)
def agg_sum(vals):
    st = {s for v, s in vals}
    if st <= {'dato'}: return [sum(v for v, s in vals), 'dato'], 100.0
    miss = [1 for v, s in vals if v is None]
    cots = {s for v, s in vals if s.startswith('cota')} | ({'cota_superior'} if miss else set())
    if len(cots) == 1: return [sum(v for v, s in vals if v is not None), cots.pop()], None
    return [None, 'sin_dato'], None
def agg_mean(vals, ws):
    inc = [(v, s, w) for (v, s), w in zip(vals, ws) if v is not None and w]
    wt = sum(w for w in ws if w); wi = sum(w for v, s, w in inc)
    if not inc or not wt: return [None, 'sin_dato'], 0
    cov = 100 * wi / wt; cots = {s for v, s, w in inc if s != 'dato'}
    if cov < 95 or len(cots) > 1: return [None, 'sin_dato'], round(cov, 2)
    return [sum(v * w for v, s, w in inc) / wi, cots.pop() if cots else 'dato'], round(cov, 2)
# ---------- regla 4
def sum4(vals):
    if all(s == 'dato' for v, s in vals): return [sum(v for v, s in vals), 'dato'], 100.0
    return [None, 'sin_dato'], None
def mean4(vals, ws, wok):
    inc = [(v, w) for (v, s), w, ok in zip(vals, ws, wok) if v is not None and s == 'dato' and w and ok]
    wt = sum(w for w in ws if w); wi = sum(w for v, w in inc)
    if not inc or not wt: return [None, 'sin_dato'], 0
    cov = 100 * wi / wt
    if cov < 95: return [None, 'sin_dato'], round(cov, 2)
    return [sum(v * w for v, w in inc) / wi, 'dato'], round(cov, 2)
# ---------- pertenencia: lista de (nivel, código, peso)
CLAVE = {'comarca': 'k', 'pjud': 'pj', 'dsalud': 'ds', 'zbs': 'zb', 'areass': 'sa', 'zonass': 'z', 'arciprestazgo': 'a'}
SEC = X['secciones']; ZON = X['zonas']
def miembros(l, c, k, i):
    if l == 'provincia': return [('municipio', m, 1.0) for m in MUN]
    if l == 'zonacap': return [('seccion', s, 1.0) for s in ZON[c]['secciones']]
    if l == 'zonass' and c in CAP: return [('seccion', s, x['pesos'][c]) for s, x in sorted(SEC.items()) if c in x['pesos']]
    if l == 'arciprestazgo':
        if k in ('u5', 'u75', 'u10'): return [('seccion', s, 1.0) for s, u in U.items() if u['l'] == 'seccion' and u.get('a') == c]
        mm = [('municipio', m, 1.0) for m in MUN if U[m].get('a') == c]
        rep_m = [m for m in MUN if 'a' not in U[m]]
        pres = [s for s, r in V['pob']['seccion'].items() if s[:5] in rep_m and r[i][1] != 'sin_dato']
        sin = [s for s in pres if s not in U or 'a' not in U[s]]
        if sin and c in {U[x]['a'] for x in U if U[x]['l'] == 'seccion' and x[:5] in {q[:5] for q in sin} and 'a' in U[x]}: return None
        return mm + [('seccion', s, 1.0) for s in pres if s in U and U[s].get('a') == c]
    return [('municipio', m, 1.0) for m in MUN if U[m].get(CLAVE[l]) == c]
def hog(l, c, i):
    p = cell('pob', l, c, i); t = cell('thog', l, c, i)
    return p[0] / t[0] if p[0] is not None and t[0] else None
def agrega(k, l, c, i, regla):
    mm = miembros(l, c, k, i)
    if mm is None: return [None, 'sin_dato'], {'motivo': 'secciones sin asignar'}
    vals = [cell(k, ml, mc, i) for ml, mc, w in mm]
    if k == 'pob':
        vv = [[v * w if v is not None else None, s] for (v, s), (ml, mc, w) in zip(vals, mm)]
        r, cov = agg_sum(vv) if regla == 'h' else sum4(vv)
    else:
        ws = [((cell('pob', ml, mc, i)[0] if WGT[k] == 'p' else hog(ml, mc, i)) or 0) * w for ml, mc, w in mm]
        if regla == 'h': r, cov = agg_mean(vals, ws)
        else:
            wok = [PESO_LAXO or (cell('pob', ml, mc, i)[1] == 'dato' and (WGT[k] == 'p' or cell('thog', ml, mc, i)[1] == 'dato')) for ml, mc, w in mm]
            r, cov = mean4(vals, ws, wok)
    if r[0] is not None: r = [round(r[0], RND[k]) if RND[k] else int(round(r[0])), r[1]]
    info = {'unidades': len(mm), 'excluidos': [mc for (ml, mc, w), v in zip(mm, vals) if v[0] is None or (regla != 'h' and v[1] != 'dato')],
            'pob_cubierta_pct': cov, 'estado': r[1]}
    return r, info
PROP = ['comarca', 'provincia', 'arciprestazgo', 'areass', 'zonass', 'zonacap', 'pjud', 'dsalud', 'zbs']
AP = lambda k: [str(y) for y in json.load(open(f'{SITIO}/datos/manifiesto.json'))['ficheros'][k]['agregado_propio']]
MF = {k: AP(k) for k in KS}
def calc(k, regla):
    kk = 'esp' if k == 'ext' else k; res = {}
    for l in PROP:
        for c, row in D[k]['valores'][l].items():
            for i, y in enumerate(Y10):
                if str(y) not in MF[k]: continue
                pub = row[i]
                if pub[1] == 'no_procede': continue
                r, info = agrega(kk, l, c, i, regla)
                if k == 'ext' and r[0] is not None: r = [round(100 - r[0], 1), FLIP.get(r[1], r[1])]
                res[(l, c, y)] = (r, info, pub)
    return res
# 1. control
ctl = {}; malos = []
for k in KS:
    res = calc(k, 'h'); n = len(res); d = [(x, r, p) for x, (r, inf, p) in res.items() if [r[0], r[1]] != p[:2]]
    ctl[k] = {'comparadas': n, 'distintas': len(d)}; malos += [(k,) + x for x in d]
print('CONTROL', json.dumps(ctl), 'distintas', len(malos))
for m in malos[:30]: print('  ', m)
if malos: sys.exit('El control no reproduce lo publicado: no se recalcula nada.')
if SOLO: sys.exit(0)
# 2. regla 4
os.makedirs(OUT + '/datos', exist_ok=True)
cambios = []; NEW = {}
for k in KS:
    d = copy.deepcopy(D[k]); res = calc(k, '4')
    for (l, c, y), (r, info, pub) in res.items():
        if [r[0], r[1]] != pub[:2]:
            i = Y10.index(y); d['valores'][l][c][i] = r
            cambios.append({'f': k, 'nivel': l, 'c': c, 'anio': y, 'antes': pub[:2], 'despues': r, 'cobertura': info['pob_cubierta_pct'], 'excluidos': info['excluidos']})
            cob = d.setdefault('cobertura_agregado', {}); inf = {'miembros': info.get('unidades'), 'excluidos': info.get('excluidos', []), 'pob_cubierta_pct': info.get('pob_cubierta_pct'), 'estado': r[1], 'regla': 'regla 4: cotas y ocultos fuera'}
            if k in ('u5', 'u75', 'u10'): cob[c] = {'unidades': inf['miembros'], 'pob_cubierta_pct': inf['pob_cubierta_pct'], 'excluidos': inf['excluidos'], 'estado': r[1], 'regla': inf['regla']}
            else: cob.setdefault(l, {}).setdefault(c, {})[str(y)] = inf
    NEW[k] = d
# densidad: sigue a la población
dd = copy.deepcopy(D['den'])
for ch in [x for x in cambios if x['f'] == 'pob']:
    i = Y10.index(ch['anio']); old = dd['valores'][ch['nivel']][ch['c']][i]
    if old[1] != 'no_procede' and ch['despues'][0] is None:
        dd['valores'][ch['nivel']][ch['c']][i] = [None, 'sin_dato']; cambios.append({'f': 'den', 'nivel': ch['nivel'], 'c': ch['c'], 'anio': ch['anio'], 'antes': old[:2], 'despues': [None, 'sin_dato'], 'motivo': 'la población queda sin valor'})
NEW['den'] = dd
R4 = ('Regla 4 del proyecto (decidida por el responsable, 2026-12-08): las unidades con cota u oculto no entran en el agregado. Media: entra una unidad '
      'solo si su valor y su ponderador (población; para hogares, población y tamaño medio del hogar) son dato; la cobertura se mide sobre el ponderador '
      'conocido de todas las unidades y por debajo del 95 % no hay valor. Recuento: solo si todas las unidades son dato. Recalculado con atlas-p09/scripts/p09_regla4.py.')
FR = [('Ocultos fuera, con la población cubierta declarada (mínimo 95 %); las cotas entran con su valor y el agregado hereda su sentido; con cotas de los dos sentidos queda sin dato',
       'Ocultos y cotas fuera (regla 4), con la población cubierta declarada (mínimo 95 %); un recuento con alguna unidad en cota u oculto queda sin dato'),
      ('Ocultos fuera, con la población cubierta declarada (mínimo 95 %); las cotas entran con su valor y el agregado hereda su sentido', 'Ocultos y cotas fuera (regla 4), con la población cubierta declarada (mínimo 95 %)'),
      ('ocultos fuera con cobertura declarada (mínimo 95 %); las cotas entran con su valor y el agregado hereda su sentido', 'ocultos y cotas fuera (regla 4) con cobertura declarada (mínimo 95 %)')]
for k, d in NEW.items():
    if not any(x['f'] == k for x in cambios): continue
    p = json.dumps(d['procedencia'], ensure_ascii=False)
    for a, b in FR: p = p.replace(a, b)
    assert 'hereda su sentido' not in p, k
    d['procedencia'] = json.loads(p); d['procedencia']['regla_cotas'] = R4
    json.dump(d, open(f'{OUT}/datos/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump({'control_herencia': ctl, 'cambios': cambios}, open(f'{OUT}/cambios_regla4.json', 'w'), ensure_ascii=False, indent=0)
cnt = collections.Counter((x['f'], x['nivel']) for x in cambios); tr = collections.Counter((x['antes'][1], 'valor' if x['despues'][0] is not None else 'sin valor') for x in cambios)
print('CAMBIOS', len(cambios)); print(json.dumps({f'{a}|{b}': v for (a, b), v in sorted(cnt.items())}, ensure_ascii=False)); print(json.dumps({f'{a}->{b}': v for (a, b), v in tr.items()}, ensure_ascii=False))
