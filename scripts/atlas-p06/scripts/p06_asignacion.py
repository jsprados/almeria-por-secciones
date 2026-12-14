"""P06 · Asignación del ámbito «Servicios sociales» (áreas y zonas básicas).
Uso: python3 p06_asignacion.py BASE FUENTES SALIDA.json
BASE: copia del sitio publicado (datos/, geo/). FUENTES: atlas-p06/fuentes.
Produce la asignación municipio/sección -> zona -> área, con la comprobación de seccionado por año."""
import json, csv, sys, re, unicodedata, collections, openpyxl
from shapely.geometry import shape
BASE, FU, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
U = json.load(open(f'{BASE}/datos/unidades.json'))['unidades']
B = json.load(open(f'{FU}/boja70_2019_anexoI_almeria.json'))
def N(s):
    s = unicodedata.normalize('NFD', s.upper()); s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    m = re.match(r'^(.*) \((LAS|LOS|LA|EL)\)$', s)
    if m: s = m.group(2) + ' ' + m.group(1)
    return ' '.join(re.sub(r'[^A-Z ]', ' ', s).split())
def NU(n):
    m = re.match(r'^(.*), (Los|Las|La|El)$', n); return N(m.group(2) + ' ' + m.group(1)) if m else N(n)
IDX = {NU(v['n']): k for k, v in U.items() if v['l'] == 'municipio'}
# formas abreviadas o con otra grafía, comprobadas una a una (BOJA y Excel de la Diputación)
ALIAS = {'SANTA CRUZ': 'SANTA CRUZ DE MARCHENA', 'ARMUNA': 'ARMUNA DE ALMANZORA', 'ALCUDIA': 'ALCUDIA DE MONTEAGUD',
         'CASTRO DE LOS FILABRES': 'CASTRO DE FILABRES', 'LAUJAR': 'LAUJAR DE ANDARAX', 'PATERNA': 'PATERNA DEL RIO',
         'SANTA FE': 'SANTA FE DE MONDUJAR'}
def cod(n):
    k = IDX.get(ALIAS.get(N(n), N(n)))
    if k is None: raise SystemExit('municipio sin código: ' + n)
    return k
# nombres de presentación: los del BOJA con mayúsculas de oración y tildes ortográficas (el literal del BOJA se guarda aparte)
NOMBRE = {'0401001101': 'Casco Antiguo (Almería)', '0401001102': 'Ciudad Jardín-Levante', '0401001103': 'Nueva Andalucía',
 '0401001104': 'Rambla Belén Amatisteros', '0402002105': 'Alpujarra (Almería)', '0402002106': 'Alto Andarax', '0402002107': 'Alto Almanzora',
 '0402002108': 'Bajo Andarax', '0402002109': 'Filabres', '0402002110': 'Huércal Overa', '0402002111': 'Levante Norte', '0402002112': 'Levante Sur',
 '0402002113': 'Mármol', '0402002114': 'Nacimiento', '0402002116': 'Poniente', '0402002117': 'Saliente', '0402002118': 'Los Vélez',
 '0403100122': 'Níjar', '0403510119': 'Adra', '0403700120': 'El Ejido', '0403738123': 'Vícar', '0403740121': 'Roquetas de Mar'}
AREA = {'ALMER04': ('SA1', 'Almería'), 'PONIE04': ('SA2', 'Poniente de Almería'), 'LEVAN04': ('SA3', 'Levante-Alto Almanzora')}
zonas = sorted(B['zonas'], key=lambda z: z[0])
ZC = {z[0]: f'SZ{i+1:02d}' for i, z in enumerate(zonas)}
# Diputación: Excel de centros (alias y sede)
wb = openpyxl.load_workbook(f'{FU}/Centros_SSC_Almeria_Diputacion.xlsx', data_only=True)
pc = {}; sede = {}
for r in wb['Por centro'].iter_rows(min_row=2, values_only=True):
    if isinstance(r[0], int): pc[r[1]] = {cod(m) for m in r[3].split(', ')}; sede[r[1]] = (r[4], r[5])
pm = {cod(r[0]): r[1] for r in wb['Por municipio'].iter_rows(min_row=2, values_only=True) if r[0]}
assert {m for c, s in pc.items() for m in s} == set(pm) and all(m in pc[c] for m, c in pm.items()), 'hojas del Excel incoherentes'
GA = B.get('gestion_actual', {})
zon = {}; mun_z = {}
for z in zonas:
    ms = sorted({cod(m) for m in z[4]})
    ent = z[2]; g = 'Diputación' if ent.startswith('D.P.') else 'Ayuntamiento'
    if z[0] in GA: g = GA[z[0]]['gestion']
    alias = [c for c, s in pc.items() if s == set(ms)]
    if g == 'Diputación': assert len(alias) == 1, ('zona de la Diputación sin centro en el Excel', z[0])
    else: assert not alias, ('zona municipal en el Excel', z[0])
    zon[ZC[z[0]]] = {'boja': z[0], 'n': NOMBRE[z[0]], 'n_boja': z[1], 'area': AREA[z[3]][0], 'gestion': g,
                    'entidad_boja': ent.replace('EL EL', 'EL'), 'municipios': ms,
                    **({'alias': alias[0], 'sede': sede[alias[0]][0], 'direccion': sede[alias[0]][1]} if alias else {})}
    for m in ms:
        if m != '04013': assert m not in mun_z; mun_z[m] = ZC[z[0]]
assert len(mun_z) == 102 and '04013' not in mun_z
assert sum(1 for z in zon.values() if z['gestion'] == 'Diputación') == 12
# capital: tabla puente (seccionado 2025)
pu = list(csv.DictReader(open(f'{FU}/tabla_puente_secciones_SSC_2025.csv', encoding='utf-8')))
CAPN = {'Casco Antiguo': 'SZ01', 'Ciudad Jardín-Levante': 'SZ02', 'Nueva Andalucía': 'SZ03', 'Rambla Belén-Amatisteros': 'SZ04'}
assert [zon[v]['boja'] for v in CAPN.values()] == ['0401001101', '0401001102', '0401001103', '0401001104']
sec_z = {}; sin = {}
for r in pu:
    assert r['CUSEC'][:5] == '04013' and r['anio_seccionado'] == '2025'
    if r['estado'] == 'ASIGNADA': sec_z[r['CUSEC']] = CAPN[r['centro_ssc']]
    else: sin[r['CUSEC']] = {'estado': r['estado'], 'centro_mayoritario': r['centro_ssc'] or None, 'cuota': r['cuota_centro_sobre_zonificada'],
                             'otros': r['otros_centros'] or None, 'cuota_area_zonificada': r['cuota_area_zonificada']}
assert len(sec_z) == 119 and len(sin) == 16
for c, z in CAPN.items(): zon[z]['alias'] = c
# comprobación del seccionado por año: una sección del puente vale en otro seccionado si existe con el mismo código y su contorno
# difiere menos del 1 % de su superficie del de 2026 (el seccionado 2025 no está cargado; sus códigos de Almería son los de 2026)
G = {}
for y in (2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2026):
    G[y] = {f['properties']['c']: shape(f['geometry']) for f in json.load(open(f'{BASE}/geo/seccion_{y}.json'))['features'] if f['properties']['c'][:5] == '04013'}
TOL = 0.01
def valido(y):
    """secciones de Almería del seccionado y: asignación válida o motivo"""
    out = {}
    for c, g in G[y].items():
        if c not in G[2026]: out[c] = ('sin_puente', None); continue
        d = g.symmetric_difference(G[2026][c]).area / G[2026][c].area
        if d > TOL: out[c] = ('contorno', round(d, 3)); continue
        out[c] = ('ok', round(d, 4))
    return out
SECC = {}
for y in G:
    v = valido(y); zon_ok = {}
    for z in CAPN.values():
        mine = [c for c, zz in sec_z.items() if zz == z]
        bad = [c for c in mine if v.get(c, ('ausente',))[0] != 'ok']
        zon_ok[z] = {'secciones': len(mine), 'no_validas': {c: (v[c][0] if c in v else 'ausente') for c in bad}}
    SECC[y] = {'n': len(v), 'no_validas': {c: x for c, x in v.items() if x[0] != 'ok'}, 'zonas': zon_ok,
               'completas': [z for z, x in zon_ok.items() if not x['no_validas']]}
json.dump({'zonas': zon, 'areas': {v[0]: {'n': v[1], 'boja': k} for k, v in AREA.items()}, 'municipio_zona': mun_z,
           'seccion_zona': sec_z, 'sin_asignar': sin, 'seccionado': {str(k): v for k, v in SECC.items()}, 'tolerancia_contorno': TOL},
          open(OUT, 'w'), ensure_ascii=False, indent=1)
for y, x in SECC.items(): print(y, x['n'], 'completas', x['completas'], {z: list(v['no_validas'].items())[:4] for z, v in x['zonas'].items() if v['no_validas']})
