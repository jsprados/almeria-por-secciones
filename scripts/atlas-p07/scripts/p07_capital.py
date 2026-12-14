"""P07 · Almería capital: estado final de las 135 secciones respecto a los cuatro centros de servicios sociales
comunitarios (zonas SZ01-SZ04 de P06) y nivel «zona de la capital» (40 zonas de la tabla puente).

Uso: python3 -I p07_capital.py PUENTE.csv ASIGNACION_P06.json SITIO_BASE SALIDA_DIR

Decisiones de Juanse (08/12/2026), aplicadas aquí y solo aquí:
  1. Secciones SIN_ZONA_SSC (7): enteras al Centro de SSC Ciudad Jardín-Levante (SZ02).
  2. Secciones REVISAR_MIXTA (9): prorrateo de los recuentos por la cuota de superficie de cada centro;
     los porcentajes y las medias se recalculan después de sumar; el agregado se marca como aproximado.
  3. Fuente de los polígonos: mapa «Centros de Servicios Sociales Comunitarios» (Google My Maps) enlazado desde
     https://almeriaciudad.es/integracion-social/centros-de-servicios-sociales; publicado el 22/04/2025; consultado el 08/12/2026.
Reglas propias (declaradas en Método):
  - ASIGNADA: la sección entera al centro con la mayor cuota (todas >= 0,956 en la fuente); la parte en otros centros
    se declara, no se reparte.
  - Cuota > 1 (5 secciones, todas ASIGNADA y de un solo centro): peso 1.
  - Zona de la capital: cada sección entera a su zona principal (barrio_zona_principal); las 7 SIN_ZONA_SSC quedan
    «sin zona en la fuente». La zona no se prorratea: la tabla puente no da cuotas por zona.
  - Un año se publica para un centro o una zona solo si todas sus secciones con peso > 0 valen en el seccionado de
    ese año (control de contorno de P06, tolerancia 1 %).
"""
import csv, json, sys, os, collections
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

PU, ASG, BASE, OUT = sys.argv[1:5]
os.makedirs(OUT + '/geo', exist_ok=True)
pu = list(csv.DictReader(open(PU, encoding='utf-8')))
A = json.load(open(ASG))
CEN = {'Casco Antiguo': 'SZ01', 'Ciudad Jardín-Levante': 'SZ02', 'Nueva Andalucía': 'SZ03', 'Rambla Belén-Amatisteros': 'SZ04'}
assert {A['zonas'][z]['alias'] for z in CEN.values()} == set(CEN), 'P06 cambió los códigos de los centros'
FUENTE = {
    'poligonos': 'Ayuntamiento de Almería, mapa «Centros de Servicios Sociales Comunitarios» (Google My Maps), enlazado desde '
                 'almeriaciudad.es/integracion-social/centros-de-servicios-sociales',
    'url_pagina': 'https://almeriaciudad.es/integracion-social/centros-de-servicios-sociales',
    'publicado': '2025-04-22', 'consulta': '2026-12-08',
    'puente': 'tabla_puente_secciones_SSC_2025.csv (seccionado INE 2025; códigos idénticos al de 2026), aportada por el responsable del sistema el 2026-12-08',
    'decision': 'responsable del sistema, 2026-12-08: sin zona -> Ciudad Jardín-Levante; mixtas -> prorrateo de recuentos por cuota de superficie'}
assert len(pu) == 135 and len({r['CUSEC'] for r in pu}) == 135 and all(r['CUSEC'][:5] == '04013' for r in pu)

# ---------- población del Censo (control y cifras de Método)
CP = json.load(open(f'{BASE}/datos/cpob.json')); iy = CP['anios'].index(2026)
pob = {c: CP['valores']['seccion'][c][iy][0] for c in (r['CUSEC'] for r in pu)}
assert all(v is not None for v in pob.values())
P_MUN = CP['valores']['municipio']['04013'][iy][0]

def otros(s):
    return {CEN[x.rsplit(' ', 1)[0]]: float(x.rsplit(' ', 1)[1]) for x in s.split('; ')} if s else {}

sec = {}
for r in pu:
    c = r['CUSEC']; e = r['estado']; q = float(r['cuota_centro_sobre_zonificada']) if r['cuota_centro_sobre_zonificada'] else None
    o = otros(r['otros_centros'])
    if e == 'ASIGNADA':
        z = CEN[r['centro_ssc']]; pesos = {z: 1.0}
        regla = 'sección entera al centro con mayor cuota de superficie zonificada (≥ 0,956)'
        if q > 1: regla += f'; cuota de la fuente {q:.3f} > 1, peso 1'
    elif e == 'REVISAR_MIXTA':
        z = CEN[r['centro_ssc']]; raw = {z: q, **o}; t = sum(raw.values())
        pesos = {k: v / t for k, v in raw.items()}
        regla = 'prorrateo de recuentos por cuota de superficie (decisión del responsable del sistema, 08/12/2026); cuotas normalizadas a suma 1 (suma en la fuente ' + f'{t:.3f})'
    elif e == 'SIN_ZONA_SSC':
        assert not r['centro_ssc'] and not o
        z = 'SZ02'; pesos = {'SZ02': 1.0}
        regla = 'sin zona en la fuente; asignada entera a Ciudad Jardín-Levante por decisión del responsable del sistema (08/12/2026)'
    else:
        raise SystemExit('estado desconocido ' + e)
    sec[c] = {'estado_fuente': e, 'centro': z, 'centro_n': A['zonas'][z]['n'], 'pesos': {k: round(v, 6) for k, v in sorted(pesos.items())},
              'cuota_fuente': q, 'otros_centros_fuente': o or None, 'cuota_area_zonificada': float(r['cuota_area_zonificada']),
              'cobertura_parcial': float(r['cuota_area_zonificada']) < 0.9, 'area_m2': int(r['area_m2']), 'regla': regla,
              'zona_fuente': r['barrio_zona_principal'] or None, 'subzona_fuente': r['subzona_ssc'] or None,
              'pob_2026': pob[c]}

# ---------- nivel zona de la capital
zn = sorted({(s['centro'], s['zona_fuente']) for s in sec.values() if s['zona_fuente']})
ZC = {n: f'ZC{i + 1:02d}' for i, (z, n) in enumerate(zn)}
assert len(ZC) == 40 and len({n for z, n in zn}) == 40, 'una zona en dos centros'
zonas = {}
for (z, n) in zn:
    ms = sorted(c for c, s in sec.items() if s['zona_fuente'] == n)
    subz = {sec[c]['subzona_fuente'] for c in ms}; assert len(subz) == 1
    zonas[ZC[n]] = {'n': n, 'zonass': z, 'subzona': subz.pop(), 'secciones': ms, 'sin_nombre_de_barrio': n.startswith('NA - Zona'),
                    'pob_2026': sum(pob[c] for c in ms),
                    'secciones_mixtas': [c for c in ms if sec[c]['estado_fuente'] == 'REVISAR_MIXTA']}
for c, s in sec.items():
    s['zona_capital'] = ZC.get(s['zona_fuente']); s['estado_zona'] = 'zona' if s['zona_capital'] else 'sin_zona_en_la_fuente'

# ---------- años en que vale cada centro y cada zona (control de seccionado de P06)
# códigos de Almería en cada seccionado: una sección del puente que no existe en el seccionado del año tampoco vale ('ausente')
COD_Y = {y: {f['properties']['c'] for f in json.load(open(f'{BASE}/geo/seccion_{y}.json'))['features'] if f['properties']['c'][:5] == '04013'}
         for y in A['seccionado']}
def validos(miembros):
    out = {}
    for y, x in A['seccionado'].items():
        bad = {c: x['no_validas'].get(c, ['ausente', None]) for c in miembros if c in x['no_validas'] or c not in COD_Y[y]}
        out[y] = {'vale': not bad, 'no_validas': bad}
    return out
CENT = {}
for z in CEN.values():
    mm = sorted(c for c, s in sec.items() if s['pesos'].get(z, 0) > 0)
    tot = sum(pob[c] * sec[c]['pesos'][z] for c in mm)
    CENT[z] = {'n': A['zonas'][z]['n'], 'secciones_con_peso': len(mm),
               'secciones_enteras': sum(1 for c in mm if sec[c]['pesos'][z] == 1),
               'secciones_prorrateadas': [c for c in mm if sec[c]['pesos'][z] < 1],
               'pob_2026_prorrateada': round(tot, 3),
               'seccionado': {y: v['vale'] for y, v in validos(mm).items()},
               'seccionado_no_validas': {y: v['no_validas'] for y, v in validos(mm).items() if not v['vale']}}
for k, z in zonas.items():
    v = validos(z['secciones']); z['seccionado'] = {y: x['vale'] for y, x in v.items()}

# ---------- comprobaciones
tot_c = sum(x['pob_2026_prorrateada'] for x in CENT.values())
pz = [z['pob_2026'] for z in zonas.values()]
est = collections.Counter(s['estado_fuente'] for s in sec.values())
pob_e = {e: sum(s['pob_2026'] for s in sec.values() if s['estado_fuente'] == e) for e in est}
otros_mix = sum(s['pob_2026'] * (1 - s['pesos'][s['centro']]) for s in sec.values() if s['estado_fuente'] == 'REVISAR_MIXTA')
otros_asig = sum(s['pob_2026'] * sum((s['otros_centros_fuente'] or {}).values()) for s in sec.values() if s['estado_fuente'] == 'ASIGNADA')
C = {
    'secciones': len(sec), 'con_estado_final': sum(1 for s in sec.values() if s['centro'] and s['regla']),
    'estados_fuente': dict(est), 'pob_2026_por_estado_fuente': pob_e,
    'pob_2026_municipio_censo': P_MUN, 'pob_2026_suma_secciones': sum(pob.values()),
    'pob_2026_centros': {z: x['pob_2026_prorrateada'] for z, x in CENT.items()}, 'pob_2026_no_asignada': 0,
    'pob_2026_centros_mas_no_asignada': round(tot_c, 3),
    'cumple_suma_207195': abs(tot_c - 207195) < 0.5 and P_MUN == 207195,
    'pob_2026_mixtas_a_otro_centro_estimada': round(otros_mix, 2),
    'pob_2026_asignadas_en_otro_centro_no_repartida': round(otros_asig, 2),
    'zonas': len(zonas), 'zonas_sin_nombre_de_barrio': [k for k, z in zonas.items() if z['sin_nombre_de_barrio']],
    'zona_pob_2026_min': min(pz), 'zona_pob_2026_max': max(pz),
    'zona_min': [z['n'] for z in zonas.values() if z['pob_2026'] == min(pz)], 'zona_max': [z['n'] for z in zonas.values() if z['pob_2026'] == max(pz)],
    'secciones_sin_zona_en_la_fuente': sorted(c for c, s in sec.items() if s['estado_zona'] != 'zona'),
    'pob_2026_sin_zona_en_la_fuente': sum(s['pob_2026'] for s in sec.values() if s['estado_zona'] != 'zona'),
    'cuota_mayor_que_1': {c: s['cuota_fuente'] for c, s in sec.items() if s['cuota_fuente'] and s['cuota_fuente'] > 1},
    'cobertura_parcial_menor_90': {c: s['cuota_area_zonificada'] for c, s in sec.items() if s['cobertura_parcial'] and s['estado_fuente'] != 'SIN_ZONA_SSC'},
    'suma_cuotas_fuente_distinta_de_1': {c: round(s['cuota_fuente'] + sum((s['otros_centros_fuente'] or {}).values()), 3)
                                         for c, s in sec.items() if s['cuota_fuente'] and s['otros_centros_fuente']
                                         and abs(s['cuota_fuente'] + sum(s['otros_centros_fuente'].values()) - 1) > 0.0015},
}
assert C['con_estado_final'] == 135 and sum(pob_e.values()) == P_MUN

# ---------- geometría de las zonas (unión de secciones del seccionado 2026)
G = {f['properties']['c']: shape(f['geometry']) for f in json.load(open(f'{BASE}/geo/seccion_2026.json'))['features'] if f['properties']['c'][:5] == '04013'}
assert set(G) == set(sec), set(G) ^ set(sec)
feats = []
for k, z in zonas.items():
    g = unary_union([G[c].buffer(0) for c in z['secciones']])
    feats.append({'type': 'Feature', 'properties': {'c': k, 'n': z['n']}, 'geometry': json.loads(json.dumps(mapping(g.simplify(0, preserve_topology=True))))})
sz = unary_union([G[c].buffer(0) for c in C['secciones_sin_zona_en_la_fuente']])
feats.append({'type': 'Feature', 'properties': {'c': 'SINZONA', 'n': 'Sin zona en la fuente'}, 'geometry': mapping(sz)})
def rnd(o):
    if isinstance(o, float): return round(o, 6)
    if isinstance(o, (list, tuple)): return [rnd(x) for x in o]
    if isinstance(o, dict): return {k: rnd(v) for k, v in o.items()}
    return o
json.dump(rnd({'type': 'FeatureCollection', 'procedencia': {'fuente': 'Unión de las secciones del seccionado INE 2026 por su zona principal en la tabla puente',
            'seccionado': 'Seccionado cedido por el Instituto Nacional de Estadística', **{k: FUENTE[k] for k in ('poligonos', 'publicado', 'consulta')}},
            'features': feats}), open(f'{OUT}/geo/zonacap_2026.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump({'fuente': FUENTE, 'secciones': sec, 'centros': CENT, 'zonas': zonas, 'comprobaciones': C},
          open(f'{OUT}/asignacion_capital_p07.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(C, ensure_ascii=False, indent=1))
for z, x in CENT.items(): print(z, x['n'], x['secciones_con_peso'], x['pob_2026_prorrateada'], [y for y, v in x['seccionado'].items() if v])
print('zonas válidas por año', {y: sum(1 for z in zonas.values() if z['seccionado'][y]) for y in A['seccionado']})
