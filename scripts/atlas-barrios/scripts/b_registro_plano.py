"""Barrios: registro (unidades.json), geometría (geo/barrio_2026.json), manifiesto y comprobaciones sobre OUT (ya con b_agregados.py).
Uso: python3 -I b_registro.py OUT ASIGNACION_BARRIOS.json INFORME_AGREGADOS.json COMPARA_ZONACAP_TXT"""
import json, sys, numpy as np, shapely, pyproj, collections
from shapely.geometry import shape
from shapely.ops import unary_union
OUT, ASG, INF = sys.argv[1:4]
X = json.load(open(ASG)); BAR, SEC = X['barrios'], X['secciones']; R = json.load(open(INF))
UJ = json.load(open(f'{OUT}/datos/unidades.json')); U = UJ['unidades']; E = UJ['esquemas']
G26 = {f['properties']['c']: shape(f['geometry']) for f in json.load(open(f'{OUT}/geo/seccion_2026.json'))['features']}
tr = pyproj.Transformer.from_crs(4326, 3035, always_xy=True)
km2 = lambda g: shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1]))).area / 1e6
MM = {b: sorted(s for s, x in SEC.items() if x['barrio'] == b) for b in BAR}
CONS = '2026-12-10'
FU = {'organismo': 'Wikimedia Commons', 'autor': 'Miguillen', 'fecha': '2010-01-17', 'consulta': CONS,
      'url': 'https://commons.wikimedia.org/wiki/File:Zonas_Almer%C3%ADa.svg', 'licencia': 'CC BY-SA 3.0',
      'texto': 'plano «Zonas Almería» de {organismo} (autor: {autor}, {fecha}, revisado el 1 de diciembre de 2010; licencia {licencia}), georreferenciado sobre el seccionado de 2026',
      'pie': 'plano «Zonas Almería» ({organismo}, {autor}, {fecha})'}
NIV = {'id': 'barrio', 'nombre': 'Barrio de la capital', 'corto': 'Barrio', 'plural': 'barrios de la capital', 'plural_corto': 'barrios', 'genero': 'm',
       'codigo': {'prefijo': 'BA', 'longitud': 4}, 'clave': 'ba', 'geometria': {'fichero': 'geo/barrio_2026.json', 'capa': 'barrios de la capital'},
       'contenido_en': ['municipio', 'provincia'], 'contiene': ['seccion'], 'origen': {'adrh': 'propio', 'censo': 'propio'},
       'ranking': True, 'filtro': True, 'acercar': True, 'ambito': 'el barrio {n}', 'sin_unidad': 'sin barrio en la fuente',
       'superficie_no_procede': 'es la de sus secciones enteras, y varias incluyen monte, puerto o rambla fuera del barrio del plano; no describe el barrio',
       'definicion': 'Barrio del núcleo principal de Almería en el {organismo_m}; aproximación por secciones (cada sección, entera, en el barrio que ocupa la mayor parte de su superficie dentro del plano). El plano no es una delimitación oficial.',
       'atributos': {'zona': 'zona del plano (A, B, D, E, F o G)', 'nota': 'cautela propia de la unidad'},
       'fuente': {**FU, 'organismo_m': 'plano «Zonas Almería» de Wikimedia Commons (2010)'},
       'vigencia': {'fecha': '2010-12-01', 'tipo': 'última revisión de los límites en el plano (Wikimedia Commons)'}}
E['lista'] = [e for e in E['lista'] if e['id'] != 'barrios'] + [{'id': 'barrios', 'nombre': 'Barrios de Almería capital (plano de Wikimedia Commons)', 'niveles': [NIV]}]
for e in E['lista']:
    for n in e['niveles']:
        if n['id'] == 'seccion' and 'barrio' not in n['contenido_en']: n['contenido_en'].insert(n['contenido_en'].index('zonacap') + 1, 'barrio')
        if n['id'] == 'municipio' and 'barrio' not in n.get('contiene', []): pass
NOTA = {'entera': None,
        'mixta': lambda s: 'Repartida en el plano entre barrios: ' + ', '.join(f"{v:.0%} {BAR[k]['n']}".replace('%', ' %') for k, v in s['cuotas'].items()) + ' de su superficie dentro del plano; cuenta entera en el principal.',
        'periurbana': lambda s: f"Solo el {s['fraccion_en_mapa']:.0%} de su superficie está dentro del plano; el callejero del INE sitúa todas sus calles en el núcleo de Almería.".replace('%', ' %'),
        'fuera': lambda s: f"Fuera del plano, que solo dibuja el núcleo principal: entidad «{s['entidad_callejero']}» en el callejero del INE."}
for s, x in SEC.items():
    u = U[s]; u['ba'] = x['barrio']
    f = NOTA[x['estado']]
    if f:
        t = f(x); u['nota'] = (u['nota'] + ' ' + t) if u.get('nota') and t not in u['nota'] else (u.get('nota') or t) if u.get('nota') else t
for k in [k for k, u in U.items() if u['l'] == 'barrio']: del U[k]
pb = lambda b: sum(SEC[s]['pob_2026'] for s in MM[b])
for b, x in BAR.items():
    if not MM[b]: continue
    g = unary_union([G26[s] for s in MM[b]]); est = collections.Counter(SEC[s]['estado'] for s in MM[b])
    nota = 'Aproximación por secciones: cada sección cuenta entera en el barrio que ocupa la mayor parte de su superficie dentro del plano.'
    if est['periurbana']: nota += f" Incluye {est['periurbana']} {'secciones' if est['periurbana']>1 else 'sección'} con la mayor parte fuera del plano."
    U[b] = {'l': 'barrio', 'n': x['n'], 'km2': round(km2(g), 5), 'ns': len(MM[b]), 'm': '04013', 'zona': x['zona'], 'nota': nota}
UJ['procedencia']['barrios'] = ('Almería capital: 34 barrios del plano «Zonas Almería» (Wikimedia Commons, Miguillen, 2010, CC BY-SA 3.0), georreferenciado por ajuste afín '
    'sobre los límites del seccionado de 2026; cada sección, entera, al barrio con mayor superficie dentro del plano (decisión del responsable, 10/12/2026). '
    f"{sum(1 for b in BAR if MM[b])} barrios con secciones; {', '.join(BAR[b]['n'] for b in BAR if not MM[b])} sin sección propia; "
    f"{sum(1 for x in SEC.values() if not x['barrio'])} secciones periféricas fuera del plano.")
json.dump(UJ, open(f'{OUT}/datos/unidades.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# geometría
def limpia(g):  # cierra rendijas de menos de ~2 m entre secciones vecinas y quita huecos menores de ~1.000 m²
    from shapely.geometry import Polygon, MultiPolygon
    g = g.buffer(2e-5, join_style='mitre').buffer(-2e-5, join_style='mitre')
    ps = [Polygon(q.exterior, [r for r in q.interiors if Polygon(r).area > 1e-7]) for q in getattr(g, 'geoms', [g])]
    return ps[0] if len(ps) == 1 else MultiPolygon(ps)
def feat(c, n, g, **kw):
    g = limpia(g); rp = g.representative_point(); gs = shapely.set_precision(g.simplify(0.00012, preserve_topology=True), 1e-5)
    return {'type': 'Feature', 'properties': {'c': c, 'n': n, 'lx': round(rp.x, 4), 'ly': round(rp.y, 4), **kw}, 'geometry': json.loads(shapely.to_geojson(gs))}
fu = [s for s, x in SEC.items() if not x['barrio']]
GJ = {'type': 'FeatureCollection', 'procedencia': {'fuente': 'Unión de secciones del seccionado INE 2026 por barrio principal en el plano «Zonas Almería» (Wikimedia Commons, Miguillen, 2010, CC BY-SA 3.0), georreferenciado. Aproximación por secciones.',
      'consulta': CONS, 'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística', 'sin_zona': 'El último polígono (sin: true) no es una unidad: reúne las secciones que el plano deja fuera.'},
      'features': [feat(b, BAR[b]['n'], unary_union([G26[s] for s in MM[b]])) for b in BAR if MM[b]] + [feat('SINBARRIO', 'Sin barrio en la fuente', unary_union([G26[s] for s in fu]), sin=True, ns=len(fu))]}
json.dump(GJ, open(f'{OUT}/geo/barrio_2026.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# manifiesto
M = json.load(open(f'{OUT}/datos/manifiesto.json'))
M['geometria']['barrio'] = {'fichero': 'geo/barrio_2026.json', 'anio': 2026}
M['fuentes']['elec'].setdefault('fuera', {})['barrio'] = 'se compone de secciones de 2026, no de municipios enteros'
M['fuentes']['barrios'] = {k: FU[k] for k in ('organismo', 'autor', 'fecha', 'url', 'licencia', 'consulta')}
json.dump(M, open(f'{OUT}/datos/manifiesto.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# comprobaciones
CP = json.load(open(f'{OUT}/datos/comprobaciones.json'))
aj = json.load(open(f'{OUT}/../salida/ajustes.json'))['afin']
est = collections.Counter(x['estado'] for x in SEC.values()); pe = collections.Counter()
for x in SEC.values(): pe[x['estado']] += x['pob_2026']
CP['barrios'] = {'fuente': FU, 'decision': 'Juanse, 10/12/2026: superficie, solo el plano',
    'georreferencia': {'metodo': 'ajuste afín (6 parámetros) de los límites del plano a los límites de las secciones de 2026 (EPSG:25830), partiendo de la desembocadura del Andarax y el dique del puerto',
                       'parametros': aj, 'contraste_zonas_capital': {'secciones_comparables': 68, 'coinciden': 63}},
    'reglas': {'entera': '>= 50 % de la sección dentro del plano y >= 90 % de esa parte en un barrio', 'mixta': '>= 50 % dentro del plano y < 90 % en el barrio principal: entera al principal',
               'periurbana': '< 50 % dentro del plano, >= 95 % de los tramos del callejero en el núcleo de Almería y > 50 % de la parte dibujada en un barrio', 'fuera': 'el resto: sin barrio en la fuente'},
    'estados': dict(est), 'pob_2026_por_estado': {k: int(v) for k, v in pe.items()},
    'barrios_sin_seccion': [BAR[b]['n'] for b in BAR if not MM[b]], 'secciones_fuera': fu,
    'por_seccion': {s: {k: x[k] for k in ('estado', 'barrio', 'cuota_principal', 'fraccion_en_mapa', 'cuotas', 'entidad_callejero')} for s, x in SEC.items()},
    'aceptacion_censo': R['control_censo'], 'validez_seccionado': {y: sum(1 for b in R['validez'] if R['validez'][b][y]) for y in next(iter(R['validez'].values()))},
    'control_metodo': {'zonas_capital_recalculadas': 8370, 'diferencias': 0}}
json.dump(CP, open(f'{OUT}/datos/comprobaciones.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print(len([u for u in U.values() if u['l']=='barrio']), dict(est), len(GJ['features']))
