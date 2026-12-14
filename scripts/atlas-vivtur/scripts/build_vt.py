"""Viviendas turísticas (INE, estadística experimental «Medición del número de viviendas turísticas en España y su capacidad», tabla 5: distritos y secciones censales), Almería.
Uso: python3 -I build_vt.py SITIO DIR_CSV SALIDA
Periodos: feb. 2021, feb. 2022, feb. 2023, feb. 2024, may. 2025, may. 2026.
Casado (comprobado): 2024, 2025 y 2026 con el seccionado de 2024 (462 de 462 secciones y 144 de 144 distritos; feb. 2024 trae además 8 códigos extinguidos en 2022-2023 con 0 viviendas, que se dejan fuera).
2021-2023 usan un seccionado anterior a 2016 (no cargado; sin Balanegra, que figura dentro de Berja): no se dibujan por sección ni distrito; solo municipio (salvo Berja y Balanegra) y ámbitos de municipios enteros.
Estados: recuentos (viviendas, plazas) siempre publicados; porcentaje oculto en las secciones con secreto; plazas por vivienda «no procede» sin viviendas turísticas.
Agregados propios (municipio y superiores; la tabla 5 no trae municipio): suma de viviendas y plazas; plazas por vivienda = suma de plazas / suma de viviendas; densidad = viviendas / km².
El porcentaje no se agrega: el INE no publica el total de viviendas de la unidad y en las áreas sin viviendas turísticas no se puede deducir."""
import json, sys, csv, glob, collections
from pyproj import Transformer
from shapely.geometry import shape
from shapely import transform as _t
import numpy as np
S, UD, OUT = sys.argv[1:4]
rd = lambda k: json.load(open(f'{S}/datos/{k}.json'))
UJ = rd('unidades'); U = UJ['unidades']
LVS = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
CPOB = rd('cpob'); YC = CPOB['anios']; LEVELS = list(CPOB['valores'])
PER = ['vt202102', 'vt202202', 'vt202302', 'vt202402', 'vt202505', 'vt202605']
P2C = {'2021M02': 'vt202102', '2022M02': 'vt202202', '2023M02': 'vt202302', '2024M02': 'vt202402', '2025M05': 'vt202505', '2026M05': 'vt202605'}
NUEVO = ['vt202402', 'vt202505', 'vt202605']; VIEJO = ['vt202102', 'vt202202', 'vt202302']
# seccionado 2024
g = json.load(open(f'{S}/geo/seccion_anual.json'))
S24 = {g['features'][i]['properties']['c']: g['features'][i] for i in g['anios']['2024']['f']}
tr = Transformer.from_crs(4326, 3035, always_xy=True).transform
def transform(f, geom): return _t(geom, lambda a: np.column_stack(f(a[:, 0], a[:, 1])))
AREA = {c: transform(tr, shape(f['geometry'])).area / 1e6 for c, f in S24.items()}
# lectura
R = {}; INFO = collections.Counter(); EXT = {}
for f in glob.glob(f'{UD}/*viv_turistica_tabla5*'):
    rows = list(csv.DictReader(open(f, encoding='utf-8')))
    per = P2C[rows[0]['PERIODO']]; assert len({r['PERIODO'] for r in rows}) == 1
    d = R[per] = {'sec': {}, 'dis': {}}
    for r in rows:
        assert r['PROV'] == '04' and r['CODIGO'].startswith(r['MUN']) and (r['UNIDAD1'], r['UNIDAD2'], r['UNIDAD3'], r['UNIDAD4']) == ('Viviendas', 'Plazas', 'Plazas', 'Porcentaje')
        assert not r['NOTA1'] and not r['NOTA2']
        vt, pl = int(r['VIVIENDA TURISTICA']), int(r['PLAZAS'])
        if vt == 0: assert pl == 0 and r['NOTA3'].startswith('Área sin viviendas turísticas') and r['PLAZAS POR VIVIENDA TURISTICA'] == ''
        else: assert not r['NOTA3'] and abs(float(r['PLAZAS POR VIVIENDA TURISTICA']) - pl / vt) < 1e-9
        pct = r['PORCENTAJE VIVIENDA TURISTICA']
        if r['NOTA4']: assert r['NOTA4'].startswith('Dato protegido por secreto estadístico') and pct == ''; pct = None; INFO[f'oculto_{per}_{r["NIVEL"]}'] += 1
        else: pct = float(pct); assert (pct == 0) == (vt == 0)
        k = 'sec' if r['NIVEL'] == 'Secciones' else 'dis'; assert len(r['CODIGO']) == (10 if k == 'sec' else 7)
        d[k][r['CODIGO']] = {'vt': vt, 'pl': pl, 'pct': pct, 'mun': r['MUN']}
    # control: secciones suman el distrito
    for dc, x in d['dis'].items():
        ss = [v for c, v in d['sec'].items() if c[:7] == dc]
        assert sum(v['vt'] for v in ss) == x['vt'] and sum(v['pl'] for v in ss) == x['pl'], (per, dc)
    assert {c[:7] for c in d['sec']} == set(d['dis'])
    if per in NUEVO:
        ext = sorted(set(d['sec']) - set(S24)); EXT[per] = ext
        for c in ext: assert d['sec'][c]['vt'] == 0; del d['sec'][c]
        assert set(d['sec']) == set(S24), per
        extd = sorted(set(d['dis']) - {c[:7] for c in S24}); EXT[per + '_distritos'] = extd
        for c in extd: assert d['dis'][c]['vt'] == 0; del d['dis'][c]
        assert {c[:7] for c in S24} == set(d['dis'])
assert set(R) == set(PER)
# pertenencia de cada sección de 2024 (como build_llegada.py) y control con la población del Censo de 2024 en el seccionado de 2024
iy = YC.index(2024)
def cp(lv, u): x = CPOB['valores'][lv].get(u); return x[iy] if x else None
def unidad(s, lv):
    if lv == 'seccion': return s
    if lv == 'distrito': return s[:7]
    if lv == 'municipio': return s[:5]
    if lv == 'provincia': return '04'
    k = LVS[lv]['clave']
    if s in U and U[s].get(k): return U[s][k]
    if s in U: return None
    return U.get(s[:5], {}).get(k)
MIEM = {lv: collections.defaultdict(list) for lv in LEVELS}
for s in S24:
    for lv in LEVELS:
        u = unidad(s, lv)
        if u: MIEM[lv][u].append(s)
NOC = [None, 'no_calculable', 'las secciones de la unidad no se pueden asignar en el seccionado de 2024, el de la tabla, sin prorrateo; este indicador no se prorratea']
VALIDO = {}
for lv in LEVELS:
    for u in CPOB['valores'][lv]:
        ref = cp(lv, u)
        if not ref or ref[1] != 'dato': VALIDO[(lv, u)] = ref if ref and ref[1] in ('no_procede', 'no_calculable') else NOC; INFO['cpob2024_no_dato_' + lv] += 1; continue
        ss = MIEM[lv].get(u, [])
        sp = sum((cp('seccion', s) or [0])[0] or 0 for s in ss)
        if not ss or abs(sp - ref[0]) > 0.5: VALIDO[(lv, u)] = NOC; INFO['control_falla_' + lv] += 1; continue
        VALIDO[(lv, u)] = ss; INFO['control_ok'] += 1
# periodos antiguos: solo unidades hechas de municipios enteros (pertenencia de datos/unidades.json); Berja y Balanegra, juntos o nada
SEC26 = [c for c, v in U.items() if v['l'] == 'seccion']
def muni_entero(lv, u):
    if lv == 'municipio': return [u]
    if lv == 'provincia': return sorted({c[:5] for c in SEC26})
    if lv in ('seccion', 'distrito'): return None
    k = LVS[lv]['clave']; mm = {c[:5] for c in SEC26 if U[c].get(k) == u}
    for m in mm:
        if any(U[c].get(k) != u for c in SEC26 if c[:5] == m): return None
    return sorted(mm)
NPV = {'seccion': [None, 'no_procede', 'la tabla de 2021 a 2023 usa un seccionado anterior a 2016 que no está cargado: no se dibuja por sección'],
       'distrito': [None, 'no_procede', 'la tabla de 2021 a 2023 usa un seccionado anterior a 2016 que no está cargado: no se dibuja por distrito']}
NPB = [None, 'no_procede', 'de 2021 a 2023 la tabla no trae Balanegra (segregada de Berja en 2015) y usa un seccionado anterior a 2016: Berja y Balanegra no se pueden separar']
NPM = [None, 'no_calculable', 'la unidad parte municipios: de 2021 a 2023 solo se agregan municipios enteros']
def cnt(per, lv, u):
    """recuentos de la unidad en el periodo o el estado que la sustituye"""
    d = R[per]
    if per in NUEVO:
        if lv == 'seccion': x = d['sec'].get(u); return (x, None) if x else (None, [None, 'sin_dato'])
        if lv == 'distrito': x = d['dis'].get(u); return (x, None) if x else (None, [None, 'sin_dato'])
        v = VALIDO.get((lv, u))
        if not isinstance(v, list) or (v and v[0] is None and isinstance(v[1], str)): return None, v
        xs = [d['sec'][s] for s in v]
    else:
        if lv in NPV: return None, NPV[lv]
        mm = muni_entero(lv, u)
        if mm is None: return None, NPM
        if ('04029' in mm) != ('04904' in mm): return None, NPB
        xs = [x for x in d['dis'].values() if x['mun'] in mm]
        if not xs: return None, [None, 'sin_dato']
    return {'vt': sum(x['vt'] for x in xs), 'pl': sum(x['pl'] for x in xs)}, None
def area(lv, u):
    if lv == 'seccion': return AREA[u]
    if lv == 'distrito': return sum(a for c, a in AREA.items() if c[:7] == u)
    if lv == 'provincia': return sum(U[c]['km2'] for c in SEC26)
    return U[u]['km2']
OUTV = {k: {lv: {} for lv in LEVELS} for k in ('vtn', 'vtpl', 'vtpv', 'vtd', 'vtp')}
for lv in LEVELS:
    units = sorted(set(CPOB['valores'][lv]) | (set(S24) if lv == 'seccion' else set()) | ({c[:7] for c in S24} if lv == 'distrito' else set()))
    for u in units:
        if lv in ('seccion', 'distrito') and (u not in S24 and u not in {c[:7] for c in S24}): continue
        rows = {k: [] for k in OUTV}
        for per in PER:
            x, st = cnt(per, lv, u)
            if x is None:
                for k in ('vtn', 'vtpl', 'vtpv', 'vtd'): rows[k].append(st)
            else:
                rows['vtn'].append([x['vt'], 'dato']); rows['vtpl'].append([x['pl'], 'dato'])
                rows['vtpv'].append([round(x['pl'] / x['vt'], 2), 'dato'] if x['vt'] else [None, 'no_procede', 'área sin viviendas turísticas: el INE no da el dato por carecer de sentido'])
                rows['vtd'].append([round(x['vt'] / area(lv, u), 2), 'dato'])
            if lv in ('seccion', 'distrito'):
                if per in VIEJO: rows['vtp'].append(NPV[lv]); continue
                y = R[per]['sec' if lv == 'seccion' else 'dis'][u]
                rows['vtp'].append([round(y['pct'], 2), 'dato'] if y['pct'] is not None else [None, 'oculto', 'el INE protege el porcentaje por secreto estadístico; publica el número de viviendas turísticas y sus plazas'])
        for k in OUTV:
            if k == 'vtp' and lv not in ('seccion', 'distrito'): continue
            OUTV[k][lv][u] = rows[k]
        # el INE da plazas por vivienda en sección y distrito: el cociente de los recuentos coincide
        if lv in ('seccion', 'distrito'):
            for j, per in enumerate(PER):
                if per in VIEJO: continue
                y = R[per]['sec' if lv == 'seccion' else 'dis'][u]
                if y['vt']: assert abs(rows['vtpv'][j][0] - y['pl'] / y['vt']) < 0.006
json.dump({'OUTV': OUTV, 'INFO': dict(INFO), 'EXT': EXT, 'AREA24': AREA, 'R': R}, open(f'{OUT}/vt_interno.json', 'w'), ensure_ascii=False)
print(dict(INFO)); print('extinguidos fuera', EXT)
for k in OUTV:
    for lv in OUTV[k]:
        if not OUTV[k][lv]: continue
        print(k, lv, len(OUTV[k][lv]), [dict(collections.Counter(v[j][1] for v in OUTV[k][lv].values())) for j in range(len(PER))])
