"""ERACIS: registro del nivel (unidades.json), geometría (geo/eracis_2026.json), manifiesto, comprobaciones y registro de la Estrategia
(datos/agrupaciones_desactivadas.json, que pasa a llevar solo la tabla de zonas y planes) sobre SITIO, ya con e_agregados.py.
Uso: python3 -I e_registro.py SITIO ASIGNACION_ERACIS.json INFORME_AGREGADOS.json SHA_CALLEJERO"""
import json, sys, collections, numpy as np, shapely, pyproj
from shapely.geometry import shape
from shapely.ops import unary_union
OUT, ASG, INF, SHA = sys.argv[1:5]
A = json.load(open(ASG)); Z = A['zonas']; R = json.load(open(INF))
UJ = json.load(open(f'{OUT}/datos/unidades.json')); U = UJ['unidades']; E = UJ['esquemas']
G26 = {f['properties']['c']: shape(f['geometry']) for f in json.load(open(f'{OUT}/geo/seccion_2026.json'))['features']}
tr = pyproj.Transformer.from_crs(4326, 3035, always_xy=True)
km2 = lambda g: shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1]))).area / 1e6
CONS = '2026-12-19'
# población del anexo I de la Estrategia (documento final aprobado por Acuerdo de 28-8-2018): Padrón a 1-1-2016 del área estadística
POB16 = {'ZD040134': 10161, 'ZD040132': 14989, 'ZD040133': 13258, 'ZD040131': 10511, 'ZD040661': 10641, 'ZD040791': 14924,
         'ZD041021': 9838, 'ZD049021': 12509, 'ZD049022': 17979, 'ZD049031': 8721, 'ZD049023': 6768}
FU = {'organismo': 'Junta de Andalucía', 'organismo_m': 'plan local de intervención en zonas desfavorecidas de cada municipio (ERACIS)',
      'fecha': '2024-06-28', 'consulta': CONS,
      'norma': 'Orden de 15 de noviembre de 2023, BOJA extraordinario 25 de 16-11-2023, anexo I',
      'texto': 'zonas desfavorecidas de la Estrategia Regional Andaluza para la Cohesión e Inclusión Social (ERACIS, {organismo}; Orden de 15 de noviembre de 2023, anexo I), con el ámbito de los planes locales de 2018 a 2024, reconstruidas sobre el seccionado de 2026 con el callejero del INE a 31-12-2025',
      'pie': 'zonas ERACIS ({organismo}) según los planes locales'}
NIV = {'id': 'eracis', 'nombre': 'Zona desfavorecida (ERACIS)', 'corto': 'Zona ERACIS', 'plural': 'zonas desfavorecidas de la ERACIS', 'plural_corto': 'zonas ERACIS', 'genero': 'f',
       'codigo': {'prefijo': 'ZD', 'longitud': 8}, 'clave': 'zd', 'geometria': {'fichero': 'geo/eracis_2026.json', 'capa': 'zonas ERACIS'},
       'contenido_en': ['municipio', 'provincia'], 'contiene': ['seccion'], 'origen': {'adrh': 'propio', 'censo': 'propio'}, 'parcial': True,
       'ranking': True, 'filtro': True, 'acercar': True, 'ambito': 'la zona ERACIS {n}', 'sin_unidad': 'fuera de las zonas desfavorecidas',
       'superficie_no_procede': 'es la de sus secciones enteras, que pueden incluir suelo rústico o barrios fuera de la zona; no describe la zona',
       'definicion': 'Zona desfavorecida de la Estrategia Regional Andaluza para la Cohesión e Inclusión Social (ERACIS+, Orden de 15 de noviembre de 2023), con el ámbito que le da el {organismo_m}; aproximación por secciones enteras del seccionado de 2026. La Junta no publica las secciones de cada zona: es una reconstrucción propia, zona a zona, con la fuente y la regla de cada una en Método. No es el área estadística con que la Estrategia identificó la zona, que es más amplia.',
       'atributos': {'fuente_zona': 'documento del que sale el ámbito de la zona', 'regla': 'cómo se pasó a secciones', 'pob_2016_area': 'población del área estadística de la Estrategia (Padrón a 1-1-2016, anexo I)', 'control': 'población de la zona según su plan y la de sus secciones en el Censo Anual del mismo año', 'nota': 'cautela propia de la unidad'},
       'fuente': FU, 'vigencia': {'fecha': '2023-11-15', 'tipo': 'Orden de 15 de noviembre de 2023 (ERACIS+), anexo I: zonas vigentes'}}
E['lista'] = [e for e in E['lista'] if e['id'] != 'eracis'] + [{'id': 'eracis', 'nombre': 'Zonas desfavorecidas de la ERACIS (Junta de Andalucía, planes locales)', 'niveles': [NIV]}]
for e in E['lista']:
    for n in e['niveles']:
        if n['id'] == 'seccion' and 'eracis' not in n['contenido_en']: n['contenido_en'].insert(n['contenido_en'].index('barrio') + 1, 'eracis')
for k in [k for k, u in U.items() if u['l'] == 'eracis']: del U[k]
for u in U.values(): u.pop('zd', None)
mil = lambda n: f'{int(n):,}'.replace(',', '.')  # solo el número: la frase lleva sus propias comas
def ctl_txt(z):
    c = z['control']
    if not c: return None
    if c.get('cap') is not None:
        return f"{c['fuente']}: {mil(c['valor'])} personas; sus secciones suman {mil(c['cap'])} en el Censo Anual a 1 de enero de {c['anio_cap']} ({str(c['ratio_pct']).replace('.', ',')} %)."
    if c.get('cubierta_por_mayoria'):
        return f"{c['fuente']}: {mil(c['valor'])} personas en la zona, {mil(c['cubierta_por_mayoria'])} en las secciones donde es mayoría."
for cod, z in Z.items():
    mm = sorted(z['secciones']); g = unary_union([G26[s] for s in mm])
    for s, x in z['secciones'].items():
        u = U[s]; u['zd'] = cod
        t = f"Zona ERACIS {z['zona']}: {x['regla']}."
        u['nota'] = (u['nota'] + ' ' + t) if u.get('nota') and t not in u['nota'] else (u.get('nota') or t)
    nota = f"Reconstrucción propia: {z['regla']}."
    if z['fuera']: nota += f" Queda fuera: {z['fuera']['texto']}."
    if z['nota']: nota += ' ' + z['nota']
    ct = ctl_txt(z)
    if ct: nota += ' Control: ' + ct
    U[cod] = {'l': 'eracis', 'n': z['zona'], 'km2': round(km2(g), 5), 'ns': len(mm), 'm': z['municipio'], 'k': U[z['municipio']].get('k'),
              'fuente_zona': z['fuente'], 'regla': z['regla'], 'pob_2016_area': POB16[cod], 'control': ct, 'nota': nota}
UJ['procedencia']['eracis'] = ('Zonas desfavorecidas de la ERACIS (11 en Almería, Orden de 15-11-2023, anexo I): reconstrucción por secciones del seccionado de 2026 '
    'desde los planes locales (decisión del responsable, 19/12/2026): Almería capital por los barrios del atlas, Roquetas de Mar por la lista de secciones del I Plan (2018), '
    'El Ejido por los mapas del II Plan (2024) y el callejero del INE, Níjar, Vícar y La Mojonera por la entidad singular del callejero del INE a 31-12-2025. '
    f"{sum(len(z['secciones']) for z in Z.values())} secciones en zona.")
json.dump(UJ, open(f'{OUT}/datos/unidades.json', 'w'), separators=(',', ':'), ensure_ascii=False)
def limpia(g):
    from shapely.geometry import Polygon, MultiPolygon
    g = g.buffer(2e-5, join_style='mitre').buffer(-2e-5, join_style='mitre')
    ps = [Polygon(q.exterior, [r for r in q.interiors if Polygon(r).area > 1e-7]) for q in getattr(g, 'geoms', [g])]
    return ps[0] if len(ps) == 1 else MultiPolygon(ps)
def feat(c, n, g, **kw):
    g = limpia(g); rp = g.representative_point(); gs = shapely.set_precision(g.simplify(0.00012, preserve_topology=True), 1e-5)
    return {'type': 'Feature', 'properties': {'c': c, 'n': n, 'lx': round(rp.x, 4), 'ly': round(rp.y, 4), **kw}, 'geometry': json.loads(shapely.to_geojson(gs))}
GJ = {'type': 'FeatureCollection', 'procedencia': {'fuente': 'Unión de secciones del seccionado INE 2026 de cada zona desfavorecida de la ERACIS, según la reconstrucción propia desde los planes locales (ver datos/comprobaciones.json, clave eracis). Aproximación por secciones.',
      'consulta': CONS, 'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística'},
      'features': [feat(c, z['zona'], unary_union([G26[s] for s in z['secciones']])) for c, z in Z.items()]}
json.dump(GJ, open(f'{OUT}/geo/eracis_2026.json', 'w'), separators=(',', ':'), ensure_ascii=False)
M = json.load(open(f'{OUT}/datos/manifiesto.json'))
M['geometria']['eracis'] = {'fichero': 'geo/eracis_2026.json', 'anio': 2026}
M['fuentes']['elec'].setdefault('fuera', {})['eracis'] = 'se compone de secciones de 2026, no de municipios enteros'
M['fuentes']['eracis'] = {'organismo': FU['organismo'], 'norma': FU['norma'], 'consulta': CONS,
    'callejero': {'fuente': A['callejero'], 'url': 'https://www.ine.es/prodyser/callejero/caj_esp/caj_esp_012026.zip', 'sha256': SHA, 'consulta': CONS}}
json.dump(M, open(f'{OUT}/datos/manifiesto.json', 'w'), separators=(',', ':'), ensure_ascii=False)
CP = json.load(open(f'{OUT}/datos/comprobaciones.json'))
CP['eracis'] = {'decision': 'Juanse, 19/12/2026: reconstruir las 11 zonas por secciones', 'callejero': M['fuentes']['eracis']['callejero'],
    'reglas': {'entera': 'cada sección entra entera o no entra', 'partida': 'entra si la zona reúne la mayoría de su población (si la fuente la da), de su superficie en el mapa del plan o de sus tramos del callejero, por ese orden',
               'fuera': 'lo que la fuente incluye y no cae en una sección mayoritaria queda declarado'},
    'zonas': {c: {'zona': z['zona'], 'municipio': z['municipio'], 'fuente': z['fuente'], 'regla': z['regla'], 'secciones': z['secciones'], 'fuera': z['fuera'],
                  'control': z['control'], 'pob_censo_anual': z['pob_cap'], 'pob_2016_area_estrategia': POB16[c]} for c, z in Z.items()},
    'validez_seccionado': R['validez'], 'no_validas': R['no_validas']}
json.dump(CP, open(f'{OUT}/datos/comprobaciones.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# registro de la Estrategia: deja de estar desactivado; población del anexo I corregida
AD = json.load(open(f'{OUT}/datos/agrupaciones_desactivadas.json'))
ag = AD['agrupaciones'][0]; assert ag['id'] == 'eracis'
ag['estado'] = 'activo'; ag['nivel'] = 'eracis'
ag['motivo'] = 'La Junta de Andalucía no publica qué secciones forman cada zona: el nivel es una reconstrucción propia desde los planes locales, zona a zona.'
ag['regla'] = 'Cada sección entra entera o no entra, por mayoría de población, de superficie en el mapa del plan o de tramos del callejero del INE; lo que queda fuera se declara.'
for z in ag['zonas']:
    c = 'ZD' + z['codigo']; z.pop('pob_censo2011', None); z['pob_2016_area'] = POB16[c]; z['nivel'] = c; z['secciones'] = len(Z[c]['secciones'])
    z['delimitacion'] = {'04013': 'barrios', '04079': 'secciones', '04902': 'mapa', '04066': 'mapa', '04102': 'entidad', '04903': 'entidad'}[z['municipio']]
pr = AD['procedencia']
pr['fuentes'] = [f for f in pr['fuentes'] if not f.startswith('Planes locales')] + [
    'Planes locales: Almería 2024-2027; El Ejido II Plan 2024; Níjar ERACIS+ 2024-2028 (10-5-2024); Roquetas de Mar I Plan (15-11-2018) y II Plan 2024-2028; Vícar 2018 y reformulación ERACIS+ (28-6-2024)',
    A['callejero']]
pr['nota'] = 'Población de cada zona en la Estrategia: la del área estadística (Padrón a 1-1-2016, anexo I del documento final de 2018), que la propia Estrategia declara más amplia que la zona. No se pinta ni se agrega: el nivel usa la población de sus secciones.'
pr['consulta'] = CONS; pr['generado_por'] = 'scripts/atlas-p10-eracis/nivel/e_registro.py'
for p in ag['planes']:
    if p['municipio'] == '04102':
        p.update(plan='Plan local ERACIS 2018-2022 y reformulación ERACIS+ «La Gangosa-Vistasol» (28-6-2024)', url=None, delimitacion='entidad',
                 nota='Sin contorno: nombra la zona y da los datos de la entidad singular La Gangosa (10.167 personas, nomenclátor 2024). Documentos aportados por el responsable el 19-12-2026.')
    if p['municipio'] == '04079':
        p['nota'] += ' El II Plan 2024-2028 (aportado el 19-12-2026) describe la zona con texto; el fichero no trae sus anexos 3 y 4.'
json.dump(AD, open(f'{OUT}/datos/agrupaciones_desactivadas.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print(len([u for u in U.values() if u['l'] == 'eracis']), len(GJ['features']), sum(1 for u in U.values() if u.get('zd')))
