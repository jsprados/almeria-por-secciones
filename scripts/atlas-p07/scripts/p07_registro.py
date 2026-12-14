"""P07 · Registro, unidades, manifiesto, comprobaciones y ficheros finales sobre el sitio de P06.
Uso: python3 -I p07_registro.py SITIO_P06 RUN_P07 P07_ASIGNACION.json SALIDA_SITIO
RUN_P07: salida de p07_agregados.py (datos/, geo/, superficies.json, informe_p07_agregados.json)."""
import json, sys, shutil, os, collections
S06, RUN, P07, OUT = sys.argv[1:5]
if os.path.exists(OUT): shutil.rmtree(OUT)
shutil.copytree(S06, OUT)
X = json.load(open(P07)); SEC, CENT, ZON, FU, CK = X['secciones'], X['centros'], X['zonas'], X['fuente'], X['comprobaciones']
R = json.load(open(f'{RUN}/informe_p07_agregados.json')); SUP = json.load(open(f'{RUN}/superficies.json'))
CAP = ['SZ01', 'SZ02', 'SZ03', 'SZ04']; ZCS = sorted(ZON)
# ---------- datos y geometría
for f in os.listdir(f'{RUN}/datos'): shutil.copy(f'{RUN}/datos/{f}', f'{OUT}/datos/{f}')
shutil.copy(f'{RUN}/geo/zonass_2026.json', f'{OUT}/geo/zonass_2026.json')
gz = json.load(open(f'{RUN}/geo/zonacap_2026.json'))
gp = json.load(open('/mnt/project-files/atlas-p07/salida/geo/zonacap_2026.json'))
sinf = [f for f in gp['features'] if f['properties']['c'] == 'SINZONA'][0]
sinf['properties'] = {'c': 'SINZONA', 'n': 'Sin zona en la fuente', 'sin': True, 'ns': len(CK['secciones_sin_zona_en_la_fuente'])}
gz['features'].append(sinf)
gz['procedencia']['sin_zona'] = 'El último polígono (sin: true) no es una unidad: reúne las secciones sin zona en el mapa municipal.'
json.dump(gz, open(f'{OUT}/geo/zonacap_2026.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# ---------- unidades y registro
UJ = json.load(open(f'{OUT}/datos/unidades.json')); U = UJ['unidades']; ESQ = UJ['esquemas']
pct = lambda v: (f'{round(100 * v):d} %' if v >= 0.01 else f'{100 * v:.1f} %'.replace('.', ','))
for z in CAP:
    U[z]['km2'] = SUP['km2'][z]; U[z]['ns'] = sum(1 for s in SEC.values() if s['centro'] == z)  # secciones con el centro como principal (clave z)
    U[z]['nota'] = ('Valores aproximados: suma de sus secciones, con las secciones repartidas entre centros prorrateadas por superficie.')
for z in ZCS:
    x = ZON[z]
    U[z] = {'l': 'zonacap', 'n': x['n'], 'km2': SUP['km2'][z], 'ns': len(x['secciones']), 'z': x['zonass'], 'm': '04013', 'sa': 'SA1',
            'nota': 'Aproximación por secciones: cada sección cuenta entera en la zona que ocupa la mayor parte de su superficie zonificada.'}
    if x['subzona']: U[z]['subzona'] = x['subzona']
for c, s in SEC.items():
    u = U[c]; u['z'] = s['centro']; u['zc'] = s['zona_capital']  # None = sin zona en la fuente
    if s['estado_fuente'] == 'REVISAR_MIXTA':
        u['nota'] = ('Repartida entre centros de servicios sociales según el mapa municipal: ' +
                     ', '.join(f"{pct(w)} {U[k]['alias'] if U[k].get('alias') else U[k]['n']}" for k, w in sorted(s['pesos'].items(), key=lambda kv: -kv[1])) +
                     ' de su superficie zonificada; sus recuentos se prorratean y en el mapa figura en el centro principal.')
    elif s['estado_fuente'] == 'SIN_ZONA_SSC':
        u['nota'] = 'Sin zona en el mapa municipal: se asigna entera al centro Ciudad Jardín-Levante por decisión del responsable del sistema.'
for c, u in U.items():
    if u['l'] == 'distrito' and u['m'] == '04013':
        ss = [s for s in SEC if U[s]['d'] == c]
        zz = {SEC[s]['centro'] for s in ss}; ent = all(len(SEC[s]['pesos']) == 1 for s in ss)
        if len(zz) == 1 and ent: u['z'] = zz.pop()
        else: u.pop('z', None)
soc = [e for e in ESQ['lista'] if e['id'] == 'sociales'][0]
zn = [n for n in soc['niveles'] if n['id'] == 'zonass'][0]
zn['definicion'] = ('Ámbito de un centro de servicios sociales comunitarios según la {norma} de {fecha} de la {organismo} ({boletin}). Almería capital se '
                    'reparte por secciones con el mapa municipal de centros; las secciones repartidas entre centros se prorratean.')
zn['fuente']['texto'] = zn['fuente']['texto'].replace('tabla puente sección-centro del Ayuntamiento (seccionado 2025)',
    'mapa municipal de centros de servicios sociales comunitarios (publicado el 22 de abril de 2025, consultado el 8 de diciembre de 2026), cruzado con el seccionado de 2025')
zn['atributos']['nota'] = 'cautela propia de la unidad (valores aproximados)'
soc['niveles'].append({
    'id': 'zonacap', 'nombre': 'Zona de la capital (servicios sociales)', 'corto': 'Zona de la capital', 'plural': 'zonas de la capital',
    'plural_corto': 'zonas de la capital', 'genero': 'f', 'codigo': {'prefijo': 'ZC', 'longitud': 4}, 'clave': 'zc',
    'geometria': {'fichero': 'geo/zonacap_2026.json', 'capa': 'zonas de la capital'}, 'contenido_en': ['zonass', 'municipio', 'areass', 'provincia'],
    'contiene': ['seccion'], 'origen': {'adrh': 'propio', 'censo': 'propio'}, 'ranking': True, 'filtro': True, 'acercar': True,
    'ambito': 'la zona de la capital {n}', 'sin_unidad': 'sin zona en la fuente',
    'superficie_no_procede': ('es la de sus secciones enteras, y en varias de ellas el mapa municipal solo zonifica una parte; '
                              'no describe la zona'),
    'definicion': ('Zona de un centro de servicios sociales comunitarios de Almería capital en el {organismo_m}; aproximación por secciones (cada sección, entera, '
                   'en la zona que ocupa la mayor parte de su superficie). No son barrios oficiales.'),
    'atributos': {'subzona': 'subzona del centro en el mapa municipal (Ciudad Jardín o Levante)', 'nota': 'cautela propia de la unidad'},
    'fuente': {'organismo_m': 'mapa municipal publicado el 22 de abril de 2025', 'organismo': 'Ayuntamiento de Almería', 'fecha': FU['publicado'], 'consulta': FU['consulta'],
               'url': FU['url_pagina'],
               'texto': '{organismo}, mapa «Centros de Servicios Sociales Comunitarios» (Google My Maps enlazado desde la página municipal de centros de servicios sociales), publicado el {fecha}, cruzado con el seccionado de 2025',
               'pie': '{organismo}, mapa de centros de servicios sociales comunitarios ({fecha})'},
    'vigencia': {'fecha': FU['publicado'], 'tipo': 'fecha de publicación del mapa municipal'}})
ESQ['campos']['superficie_no_procede'] = 'motivo por el que la superficie de las unidades del nivel no se muestra (figura como «no procede»)'
ESQ['campos']['sin_unidad'] = 'texto para las secciones que la fuente deja fuera de toda unidad del nivel (su clave vale null); no es «sin dato»'
for e in ESQ['lista']:
    for n in e['niveles']:
        if n['id'] == 'seccion' and 'zonacap' not in n['contenido_en']:
            i = n['contenido_en'].index('zonass'); n['contenido_en'].insert(i, 'zonacap')
UJ['procedencia']['servicios_sociales'] = UJ['procedencia']['servicios_sociales'].replace(
    'repartida por secciones con la tabla puente del Ayuntamiento (119 secciones asignadas; 16 sin asignar hasta P07).',
    'repartida por sus 135 secciones con el mapa municipal de centros (tabla puente sobre el seccionado de 2025): 119 enteras en un centro, 9 prorrateadas entre centros y 7 sin zona en la fuente asignadas a Ciudad Jardín-Levante. Dentro de la capital, 40 zonas del mapa municipal, aproximadas por secciones.')
assert 'Ciudad Jardín-Levante' in UJ['procedencia']['servicios_sociales']
json.dump(UJ, open(f'{OUT}/datos/unidades.json', 'w'), ensure_ascii=False, separators=(',', ':'))
M = json.load(open(f'{OUT}/datos/manifiesto.json'))
M['geometria']['zonacap'] = {'fichero': 'geo/zonacap_2026.json', 'anio': 2026}
json.dump(M, open(f'{OUT}/datos/manifiesto.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# ---------- comprobaciones
CMP = json.load(open(f'{OUT}/datos/comprobaciones.json')); SS = CMP['servicios_sociales']
SS['fuentes']['capital'] = FU['puente']; SS['fuentes']['capital_poligonos'] = FU
SS['capital'] = {
    'reglas': {'ASIGNADA': 'sección entera al centro con mayor cuota de superficie zonificada (todas ≥ 0,956)',
               'REVISAR_MIXTA': 'prorrateo de recuentos por cuota de superficie; porcentajes y medias después de sumar (decisión del responsable del sistema, 2026-12-08)',
               'SIN_ZONA_SSC': 'entera a Ciudad Jardín-Levante (decisión del responsable del sistema, 2026-12-08); en el nivel zona de la capital, sin zona en la fuente',
               'cuota_mayor_que_1': 'peso 1 (sección de un solo centro)', 'zona_capital': 'sección entera a su zona principal; sin prorrateo'},
    'fuente': FU, 'estados_fuente': CK['estados_fuente'], 'pob_2026_por_estado_fuente': CK['pob_2026_por_estado_fuente'],
    'asignadas': CK['estados_fuente']['ASIGNADA'], 'por_zona': dict(collections.Counter(s['centro'] for s in SEC.values())),
    'centros': {z: {k: v for k, v in x.items() if k != 'seccionado_no_validas'} for z, x in CENT.items()},
    'secciones': {c: {k: s[k] for k in ('estado_fuente', 'centro', 'pesos', 'cuota_fuente', 'otros_centros_fuente', 'cuota_area_zonificada', 'regla',
                                         'zona_capital', 'estado_zona', 'pob_2026')} | {'fuente': 'tabla puente sobre el mapa municipal (22/04/2025)'}
                  for c, s in sorted(SEC.items())},
    'zonas': {z: {'n': x['n'], 'zonass': x['zonass'], 'secciones': x['secciones'], 'pob_2026': x['pob_2026'], 'sin_nombre_de_barrio': x['sin_nombre_de_barrio'],
                  'secciones_mixtas': x['secciones_mixtas'], 'seccionado': x['seccionado']} for z, x in ZON.items()},
    'comprobaciones': CK, 'control_censo_capital': R['control_censo_capital']}
SS['aceptacion_censo'] = R['aceptacion_censo']
SS['superficie_km2'].update(R['km2']); SS['superficie_km2'].pop('secciones_sin_asignar_capital', None)
json.dump(CMP, open(f'{OUT}/datos/comprobaciones.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('unidades', collections.Counter(u['l'] for u in U.values() if u['l'] in ('zonass', 'zonacap')))
print('secciones capital con z', sum(1 for c in SEC if U[c].get('z')), 'con zc', sum(1 for c in SEC if U[c]['zc']), 'zc null', sum(1 for c in SEC if U[c]['zc'] is None))
print('distritos capital con z', [c for c, u in U.items() if u['l'] == 'distrito' and u['m'] == '04013' and 'z' in u])
