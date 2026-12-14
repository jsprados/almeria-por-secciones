"""P08 · Registro (P02), unidades, manifiesto, comprobaciones y polígono «sin zona» del esquema «Salud».
Uso: python3 -I p08_registro.py BASE ASIGNACION_SALUD.json SALIDA_DIR  (SALIDA_DIR ya tiene datos/, geo/ y superficies.json de p08_agregados.py)"""
import json, sys, collections
import shapely
from shapely.geometry import shape
from shapely.ops import unary_union
BASE, ASG, OUT = sys.argv[1:4]
UJ = json.load(open(f'{BASE}/datos/unidades.json')); U = UJ['unidades']
A = json.load(open(ASG)); S = json.load(open(f'{OUT}/superficies.json')); R = json.load(open(f'{OUT}/informe_agregados_control.json'))
ZS = sorted(A['zonas']); DS = sorted(A['distritos']); MZ = A['municipio_zona']
MD = {m: A['zonas'][z]['distrito'] for m, z in MZ.items()}
MUN = sorted(c for c, u in U.items() if u['l'] == 'municipio'); FUERA = sorted(set(MUN) - set(MZ))
assert FUERA == sorted(A['municipios_fuera']) and not A['municipios_repartidos']
PROP = A.get('asignacion_propia', {})
# ---- unidades nuevas
for d in DS:
    x = A['distritos'][d]; u = {'l': 'dsalud', 'n': x['n'], 'km2': S['km2'][d], 'ns': S['ns'][d], 'nm': sum(1 for m in MD.values() if m == d), 'nz': len(x['zonas'])}
    if x['ags']: u['ags'] = x['ags']
    U[d] = u
for z in ZS:
    x = A['zonas'][z]; U[z] = {'l': 'zbs', 'n': x['n'], 'km2': S['km2'][z], 'ns': S['ns'][z], 'nm': len(x['municipios']), 'ds': x['distrito']}
U['ZB08']['alias'] = 'Cuevas del Almanzora'  # grafía del Anexo de 2020
# ---- pertenencia: 'ds' y 'zb' en municipios, distritos y secciones; null en Balanegra (sin zona en la fuente)
for c, u in U.items():
    if u['l'] in ('municipio', 'distrito', 'seccion'):
        m = c if u['l'] == 'municipio' else u['m']
        u['ds'] = MD.get(m); u['zb'] = MZ.get(m)
# ---- registro
ESQ = UJ['esquemas']
def ins(lst, new, before='provincia'):
    lst = [x for x in lst if x not in new]; i = lst.index(before) if before in lst else len(lst); return lst[:i] + new + lst[i:]
for n in ESQ['lista'][0]['niveles']:
    if n['id'] == 'provincia': n['contiene'] = ins(n['contiene'], ['dsalud', 'zbs'], 'municipio')
    if n['id'] in ('municipio', 'distrito', 'seccion'): n['contenido_en'] = ins(n['contenido_en'], ['zbs', 'dsalud'])
F02 = {'organismo': 'Consejería de Salud de la Junta de Andalucía', 'norma': 'Orden', 'fecha': '2002-06-07', 'boletin': 'BOJA 70, de 15 de junio de 2002',
       'consulta': '2026-12-08', 'url': 'https://www.juntadeandalucia.es/boja/2002/70/d6.pdf'}
F20 = {'organismo': 'Consejería de Salud y Familias de la Junta de Andalucía', 'norma': 'Orden', 'fecha': '2020-06-17', 'boletin': 'BOJA 119, de 23 de junio de 2020',
       'consulta': '2026-12-08', 'url': 'https://juntadeandalucia.es/boja/2020/119/BOJA20-119-00008-6488-01_00173857.pdf'}
# cobertura calculada (seccionado 2026 y Censo a 1 de enero de 2026)
yC = max(int(y) for y in R['aceptacion_censo']); ac = R['aceptacion_censo'][str(yC)]
S26 = [c for c, u in U.items() if u['l'] == 'seccion']
sec_asig = sum(1 for c in S26 if U[c]['zb']); sec_fuera = len(S26) - sec_asig
pob_fuera = sum(ac['fuera'].values()); pct = 100 * ac['suma_zonas'] / ac['provincia']
nf = lambda v: f'{int(round(v)):,}'.replace(',', '.')
COB = {'anio_censo': yC, 'municipios': len(MUN), 'municipios_asignados': len(MZ), 'municipios_repartidos': 0, 'municipios_fuera': {m: U[m]['n'] for m in FUERA},
       'secciones_2026': len(S26), 'secciones_asignadas': sec_asig, 'secciones_fuera': sec_fuera,
       'pob_provincia': ac['provincia'], 'pob_asignada': ac['suma_zonas'], 'pob_fuera': pob_fuera, 'pct_pob_asignada': round(pct, 2)}
fn = ', '.join(U[m]['n'] for m in FUERA)
yA = sorted(int(y) for y in R['aceptacion_censo'])
okA = sorted(int(y) for y, x in R['aceptacion_adrh'].items() if not x['zonas_sin_dato'] and x['provincia_publicada'][1] == 'dato'
             and x['suma_zonas'] + sum(v[0] for v in x['fuera'].values()) == x['provincia_publicada'][0])
assert okA == list(range(okA[0], okA[-1] + 1)); rngA = f'{okA[0]} a {okA[-1]}'
METODO = (f'{{Plural}}: {{N}}, en tres distritos de atención primaria. La composición de cada zona es la del Anexo I de la Orden de 7 de junio de 2002 '
          f'de la Consejería de Salud (BOJA 70), en vigor; el distrito de cada zona, el del Anexo de la Orden de 17 de junio de 2020 (BOJA 119), que '
          f'sustituye al Anexo II de 2002. Las zonas son municipios enteros, también en Almería capital, que es una sola zona, así que ningún municipio '
          f'se reparte. Cobertura: {COB["municipios_asignados"]} de los {COB["municipios"]} municipios, {COB["secciones_asignadas"]} de las '
          f'{COB["secciones_2026"]} secciones del seccionado de 2026 y {nf(COB["pob_asignada"])} de {nf(COB["pob_provincia"])} habitantes del Censo '
          f'a 1 de enero de {yC} ({str(round(pct, 2)).replace(".", ",")} %). '
          + (f'Queda fuera {fn} ({sec_fuera} secciones, {nf(pob_fuera)} habitantes en {yC}), '
          f'municipio segregado de Berja en 2015 que ninguna de las dos órdenes nombra: figura como «sin zona básica de salud en la fuente», no como «sin dato». Por eso '
          f'la suma de zonas o de distritos es la de la provincia menos {fn} en todos los años del Censo ({min(yA)} a {yC}) y en los del Atlas en que '
          f'todas las zonas tienen dato ({rngA}). ' if FUERA else
          ''.join(f'{x["n"]}, municipio segregado de Berja en 2015, no figura en ninguna de las dos órdenes; se asigna a la zona de {U[x["zona"]]["n"] if x["zona"] in U else A["zonas"][x["zona"]]["n"]} '
                  f'y al distrito {A["distritos"][A["zonas"][x["zona"]]["distrito"]]["n"]} según la ficha de su consultorio en el {x["fuente"]["organismo"]} '
                  f'(actualizada el {x["fuente"]["actualizacion"][8:]}/{x["fuente"]["actualizacion"][5:7]}/{x["fuente"]["actualizacion"][:4]}, consultada el '
                  f'{x["fuente"]["consulta"][8:]}/{x["fuente"]["consulta"][5:7]}/{x["fuente"]["consulta"][:4]}): es una asignación posterior a la orden, no de la orden. ' for c, x in PROP.items())
          + f'La suma de zonas o de distritos es la de la provincia en todos los años del Censo ({min(yA)} a {yC}) y en los del Atlas en que '
          f'todas las zonas tienen dato ({rngA}). ')
          + f'Los nombres de la orden casan con el código INE '
          f'mediante una tabla de {len(A["alias"])} alias (artículos, tildes y guiones) y ninguno queda sin casar. El mapa de atención primaria del '
          f'Servicio Andaluz de Salud (2003) coincide zona a zona con el Anexo I.')
PARC = lambda t: {'parcial': True, 'sin_unidad': t} if FUERA else {}
ESQ['lista'].append({'id': 'salud', 'nombre': 'Salud: atención primaria (Junta de Andalucía)', 'niveles': [
 {'id': 'dsalud', 'nombre': 'Distrito de atención primaria', 'corto': 'Distrito sanitario', 'plural': 'distritos de atención primaria',
  'plural_corto': 'distritos sanitarios', 'genero': 'm', 'codigo': {'prefijo': 'SD', 'longitud': 3}, 'clave': 'ds',
  'geometria': {'fichero': 'geo/dsalud_2026.json', 'capa': 'distritos de atención primaria'}, 'contenido_en': ['provincia'],
  'contiene': ['zbs', 'municipio', 'distrito', 'seccion'], 'origen': {'adrh': 'propio', 'censo': 'propio'}, **PARC('sin distrito sanitario en la fuente'), 'ranking': True, 'filtro': True,
  'ambito': 'el distrito de atención primaria {n}',
  'definicion': 'Demarcación del Servicio Andaluz de Salud para gestionar la atención primaria; agrupa zonas básicas de salud según la {norma} de {fecha} de la {organismo} ({boletin}).',
  'atributos': {'ags': 'área de gestión sanitaria a la que pertenece el distrito, según la orden', 'nz': 'número de zonas básicas de salud'},
  'fuente': {**F20, 'texto': '{organismo}, {norma} de {fecha}, por la que se actualiza el Mapa de Atención Primaria de Salud de Andalucía ({boletin}), Anexo; zonas según el Anexo I de la Orden de 7 de junio de 2002 (BOJA 70)',
             'pie': 'Mapa de Atención Primaria de Salud de Andalucía, {norma} de {fecha} ({boletin})'},
  'vigencia': {'fecha': '2020-09-23', 'tipo': 'entrada en vigor de la Orden de 17 de junio de 2020, tres meses después de su publicación',
               'fuente': 'Disposición final única de la orden'}},
 {'id': 'zbs', 'nombre': 'Zona básica de salud', 'corto': 'Zona de salud', 'plural': 'zonas básicas de salud', 'plural_corto': 'zonas de salud',
  'genero': 'f', 'codigo': {'prefijo': 'ZB', 'longitud': 4}, 'clave': 'zb',
  'geometria': {'fichero': 'geo/zbs_2026.json', 'capa': 'zonas básicas de salud'}, 'contenido_en': ['dsalud', 'provincia'],
  'contiene': ['municipio', 'distrito', 'seccion'], 'origen': {'adrh': 'propio', 'censo': 'propio'}, **PARC('sin zona básica de salud en la fuente'), 'ranking': True, 'filtro': True,
  'intermedio': 'dsalud', 'ambito': 'la zona básica de salud {n}',
  'definicion': 'Marco territorial de la atención primaria, con uno o varios centros de salud, según el Anexo I de la {norma} de {fecha} de la {organismo} ({boletin}). En Almería está formada por municipios enteros.',
  'metodo': METODO,
  'atributos': {'ds': 'distrito de atención primaria de la zona', 'alias': 'otra grafía del nombre en la Orden de 17 de junio de 2020'},
  'fuente': {**F02, 'texto': '{organismo}, {norma} de {fecha}, por la que se actualiza el Mapa de Atención Primaria de Salud de Andalucía ({boletin}), Anexo I',
             'pie': 'Mapa de Atención Primaria de Salud de Andalucía, {norma} de {fecha} ({boletin}), Anexo I'},
  'vigencia': {'fecha': '2002-06-16', 'tipo': 'entrada en vigor de la Orden de 7 de junio de 2002, el día siguiente al de su publicación',
               'fuente': 'Disposición final tercera de la orden; la Orden de 17 de junio de 2020 sustituye solo su Anexo II'}}]})
UJ['procedencia']['salud'] = ('Junta de Andalucía, Mapa de Atención Primaria de Salud: zonas básicas según el Anexo I de la Orden de 7 de junio de 2002 '
  '(BOJA 70) y distritos según el Anexo de la Orden de 17 de junio de 2020 (BOJA 119). 3 distritos y 20 zonas en Almería, de municipios enteros; '
  + (f'{fn} (segregado de Berja en 2015) no figura en ninguna y su clave vale null.' if FUERA else
     ' '.join(f'{x["n"]} (segregado de Berja en 2015) no figura en ninguna orden: zona y distrito según la ficha de su consultorio en el SAS ({x["fuente"]["url"]}), asignación posterior a la orden.' for x in PROP.values())))
json.dump(UJ, open(f'{OUT}/datos/unidades.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# ---- polígono «sin zona en la fuente» (no es unidad): unión de las secciones de 2026 de los municipios de fuera
G26 = {f['properties']['c']: shape(f['geometry']) for f in json.load(open(f'{BASE}/geo/seccion_2026.json'))['features']}
sinS = [s for s in G26 if s[:5] in FUERA]
if sinS:
    gs = shapely.set_precision(unary_union([G26[s] for s in sinS]).simplify(0.00012, preserve_topology=True), 1e-5)
    for fich, n in (('zbs_2026', 'Sin zona básica de salud en la fuente'), ('dsalud_2026', 'Sin distrito sanitario en la fuente')):
        g = json.load(open(f'{OUT}/geo/{fich}.json'))
        g['features'].append({'type': 'Feature', 'properties': {'c': 'SINSALUD', 'n': n, 'sin': True, 'ns': len(sinS)}, 'geometry': json.loads(shapely.to_geojson(gs))})
        g['procedencia']['sin_zona'] = f'El último polígono (sin: true) no es una unidad: reúne las {len(sinS)} secciones de {fn}, que la orden no asigna.'
        json.dump(g, open(f'{OUT}/geo/{fich}.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# ---- manifiesto
M = json.load(open(f'{BASE}/datos/manifiesto.json'))
M['geometria']['dsalud'] = {'fichero': 'geo/dsalud_2026.json', 'anio': 2026}
M['geometria']['zbs'] = {'fichero': 'geo/zbs_2026.json', 'anio': 2026}
json.dump(M, open(f'{OUT}/datos/manifiesto.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# ---- comprobaciones
CMP = json.load(open(f'{BASE}/datos/comprobaciones.json'))
CMP['salud'] = {
 'fuentes': {'anexo_I_2002': F02['url'], 'anexo_2020': F20['url'],
             'mapa_sas': 'https://www.sspa.juntadeandalucia.es/servicioandaluzdesalud/sites/default/files/sincfiles/wsas-media-pdf_publicacion/2020/MapaAPAlmeria.pdf (aportado el 2026-12-08; creado 2003-09-15)',
             'transcripcion': 'Anexo I de 2002: imagen en el PDF oficial, transcrita a vista; Anexo de 2020 y mapa del SAS: texto extraído'},
 'contraste': A['contraste'], 'alias': A['alias'], 'asignacion_propia': PROP,
 'distritos': A['distritos'], 'composicion': {z: {'n': A['zonas'][z]['n'], 'distrito': A['zonas'][z]['distrito'], 'municipios': A['zonas'][z]['municipios']} for z in ZS},
 'cobertura': COB, 'control_metodo': R['control_metodo'], 'aceptacion_censo': R['aceptacion_censo'], 'aceptacion_adrh': R['aceptacion_adrh'],
 'superficie_km2': R['superficie_km2']}
json.dump(CMP, open(f'{OUT}/datos/comprobaciones.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(json.dumps(COB, ensure_ascii=False)); print(METODO)
print('unidades', collections.Counter(u['l'] for u in U.values()))
print('sin zb', collections.Counter(u['l'] for u in U.values() if u['l'] in ('municipio', 'distrito', 'seccion') and not u.get('zb')))
