"""P06 · Registro (P02), unidades, manifiesto y comprobaciones del ámbito «Servicios sociales».
Uso: python3 p06_registro.py BASE ASIGNACION.json SALIDA_DIR  (SALIDA_DIR ya tiene datos/ y superficies.json de p06_agregados.py)"""
import json, sys, collections
BASE, ASG, OUT = sys.argv[1:4]
UJ = json.load(open(f'{BASE}/datos/unidades.json')); U = UJ['unidades']
A = json.load(open(ASG)); S = json.load(open(f'{OUT}/superficies.json'))
ZS = sorted(A['zonas']); AS = sorted(A['areas'])
AYTO = {'0401001101': 'Almería', '0401001102': 'Almería', '0401001103': 'Almería', '0401001104': 'Almería', '0403100122': 'Níjar', '0403510119': 'Adra',
        '0403700120': 'El Ejido', '0403738123': 'Vícar', '0403740121': 'Roquetas de Mar', '0402002110': 'Huércal-Overa'}
# ---- unidades nuevas
for a in AS:
    ms = [m for m, z in A['municipio_zona'].items() if A['zonas'][z]['area'] == a] + (['04013'] if a == 'SA1' else [])
    U[a] = {'l': 'areass', 'n': A['areas'][a]['n'], 'km2': S['km2'][a], 'ns': S['ns'][a], 'nm': len(ms), 'cod': A['areas'][a]['boja']}
for z in ZS:
    x = A['zonas'][z]
    u = {'l': 'zonass', 'n': x['n'], 'km2': S['km2'][z], 'ns': S['ns'][z], 'nm': len(x['municipios']), 'sa': x['area'], 'cod': x['boja'],
         'g': x['gestion'], 'ent': 'Diputación Provincial de Almería' if x['gestion'] == 'Diputación' else 'Ayuntamiento de ' + AYTO[x['boja']]}
    if x.get('alias') and x['alias'] != x['n']: u['alias'] = x['alias']
    if x.get('sede'): u['sede'] = x['sede']
    U[z] = u
# ---- pertenencia: 'sa' (área) y 'z' (zona básica); Almería se reparte por secciones
area_m = {m: A['zonas'][z]['area'] for m, z in A['municipio_zona'].items()}; area_m['04013'] = 'SA1'
for c, u in list(U.items()):
    if u['l'] in ('municipio', 'distrito', 'seccion'):
        m = c if u['l'] == 'municipio' else u['m']
        u['sa'] = area_m[m]
        if m != '04013': u['z'] = A['municipio_zona'][m]
        elif u['l'] == 'seccion' and c in A['seccion_zona']: u['z'] = A['seccion_zona'][c]
for c, u in U.items():
    if u['l'] == 'distrito' and u['m'] == '04013':
        zz = {U[s].get('z') for s in U if U[s]['l'] == 'seccion' and U[s]['d'] == c}
        if len(zz) == 1 and None not in zz: u['z'] = zz.pop()
# ---- registro
ESQ = UJ['esquemas']
for n in ESQ['lista'][0]['niveles']:  # división administrativa: sus niveles quedan contenidos también en el nuevo esquema
    if n['id'] == 'provincia': n['contiene'] = ['comarca', 'arciprestazgo', 'areass', 'zonass', 'municipio', 'distrito', 'seccion']
    if n['id'] in ('municipio', 'distrito', 'seccion'): n['contenido_en'] = [x for x in n['contenido_en'] if x != 'provincia'] + ['zonass', 'areass', 'provincia']
F = {'organismo': 'Junta de Andalucía', 'norma': 'Orden', 'fecha': '2019-04-05', 'boletin': 'BOJA 70, de 11 de abril de 2019',
     'consulta': '2026-12-08', 'url': 'https://juntadeandalucia.es/eboja/2019/70/BOJA19-070-00032-5178-01_00153553.pdf'}
VIG = {'fecha': '2019-04-05', 'tipo': 'fecha de la orden que aprueba el Mapa de Servicios Sociales de Andalucía',
       'gestion': 'Gestión de cada zona según el Anexo I, salvo Huércal Overa: Ayuntamiento de Huércal-Overa, que consta como entidad perceptora propia en la Orden de 24 de julio de 2025 (BOJA 145/2025); fecha de inicio no localizada.',
       'modificaciones': 'La Orden de 15 de febrero de 2022 (BOJA 35/2022) modifica solo el Anexo II; no se ha localizado ninguna modificación del Anexo I para Almería.'}
ESQ['lista'].append({'id': 'sociales', 'nombre': 'Servicios sociales (Junta de Andalucía)', 'niveles': [
 {'id': 'areass', 'nombre': 'Área de servicios sociales', 'corto': 'Área', 'plural': 'áreas de servicios sociales', 'plural_corto': 'áreas', 'genero': 'f',
  'articulo': 'el', 'indefinido': 'un', 'codigo': {'prefijo': 'SA', 'longitud': 3}, 'clave': 'sa',
  'geometria': {'fichero': 'geo/areass_2026.json', 'capa': 'áreas de servicios sociales'}, 'contenido_en': ['provincia'],
  'contiene': ['zonass', 'municipio', 'distrito', 'seccion'], 'origen': {'adrh': 'propio', 'censo': 'propio'}, 'ranking': True, 'filtro': True, 'control_censo': True,
  'ambito': 'el área de servicios sociales {n}',
  'definicion': 'Agrupación de zonas básicas de servicios sociales de la {norma} de {fecha} de la {organismo} ({boletin}).',
  'fuente': {**F, 'texto': '{organismo}, {norma} de {fecha}, Mapa de Servicios Sociales de Andalucía ({boletin}), Anexo I'},
  'vigencia': VIG},
 {'id': 'zonass', 'nombre': 'Zona básica de servicios sociales', 'corto': 'Zona básica', 'plural': 'zonas básicas de servicios sociales', 'plural_corto': 'zonas básicas',
  'genero': 'f', 'codigo': {'prefijo': 'SZ', 'longitud': 4}, 'clave': 'z',
  'geometria': {'fichero': 'geo/zonass_2026.json', 'capa': 'zonas básicas de servicios sociales'}, 'contenido_en': ['areass', 'provincia'],
  'contiene': ['municipio', 'distrito', 'seccion'], 'origen': {'adrh': 'propio', 'censo': 'propio'}, 'reparte': 'municipio', 'ranking': True, 'filtro': True,
  'intermedio': 'areass', 'ambito': 'la zona básica de servicios sociales {n}',
  'definicion': 'Ámbito de un centro de servicios sociales comunitarios según la {norma} de {fecha} de la {organismo} ({boletin}). Almería capital se reparte por secciones con la tabla puente del Ayuntamiento.',
  'atributos': {'g': 'gestión (Diputación o Ayuntamiento)', 'ent': 'entidad que gestiona la zona', 'sede': 'sede del centro (Excel de la Diputación)', 'alias': 'nombre del centro cuando difiere del oficial', 'cod': 'código de la zona en el Anexo I'},
  'fuente': {**F, 'texto': '{organismo}, {norma} de {fecha}, Mapa de Servicios Sociales de Andalucía ({boletin}), Anexo I; centros de la Diputación de Almería (Excel aportado el 8 de diciembre de 2026); Almería capital: tabla puente sección-centro del Ayuntamiento (seccionado 2025)',
             'pie': 'Mapa de Servicios Sociales de Andalucía, {norma} de {fecha} ({boletin})'},
  'vigencia': VIG}]})
ESQ['campos']['articulo'] = 'artículo determinado del nivel cuando no es el del género (el área)'
ESQ['campos']['indefinido'] = 'artículo indeterminado del nivel cuando no es el del género (un área)'
ESQ['campos']['atributos'] = 'campos propios de las unidades del nivel, con su significado'
UJ['procedencia']['servicios_sociales'] = ('Junta de Andalucía, Orden de 5 de abril de 2019 (BOJA 70), Anexo I: 3 áreas y 22 zonas básicas en Almería. '
  'Municipios enteros, salvo Almería, repartida por secciones con la tabla puente del Ayuntamiento (119 secciones asignadas; 16 sin asignar hasta P07). '
  'Gestión de Huércal Overa según la Orden de 24 de julio de 2025 (BOJA 145).')
json.dump(UJ, open(f'{OUT}/datos/unidades.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# ---- manifiesto
M = json.load(open(f'{BASE}/datos/manifiesto.json'))
M['geometria']['areass'] = {'fichero': 'geo/areass_2026.json', 'anio': 2026}
M['geometria']['zonass'] = {'fichero': 'geo/zonass_2026.json', 'anio': 2026}
json.dump(M, open(f'{OUT}/datos/manifiesto.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# ---- comprobaciones
CMP = json.load(open(f'{BASE}/datos/comprobaciones.json'))
R = json.load(open(f'{OUT}/informe_agregados_control.json'))
CMP['servicios_sociales'] = {
 'fuentes': {'anexo_i': F['url'], 'gestion_huercal_overa': 'https://www.juntadeandalucia.es/boja/2025/145/BOJA25-145-00020-10695-01_00324293.pdf',
             'diputacion': 'Centros de Servicios Sociales Comunitarios de Almería Diputación.xlsx (aportado el 2026-12-08)',
             'capital': 'tabla_puente_secciones_SSC_2025.csv (aportada el 2026-12-08)'},
 'composicion': {z: {'cod': A['zonas'][z]['boja'], 'municipios': A['zonas'][z]['municipios']} for z in ZS},
 'contraste_excel': {'zonas_diputacion': 12, 'iguales': 12, 'nombres_distintos': {'SZ09': ['Filabres', 'Filabres-Alhamilla'], 'SZ14': ['Nacimiento', 'Río Nacimiento'], 'SZ05': ['Alpujarra (Almería)', 'Alpujarra']},
                     'gestion_distinta': {'SZ10': ['D.P. ALMERÍA en el Anexo I', 'Ayuntamiento de Huércal-Overa (BOJA 145/2025)']}},
 'capital': {'asignadas': len(A['seccion_zona']), 'sin_asignar': A['sin_asignar'],
             'por_zona': dict(collections.Counter(A['seccion_zona'].values()))},
 'seccionado': {y: {'secciones_almeria': x['n'], 'zonas_completas': x['completas'], 'secciones_que_cambian': x['no_validas']} for y, x in A['seccionado'].items()},
 'tolerancia_contorno': A['tolerancia_contorno'],
 'control_metodo': R['control_metodo'], 'aceptacion_censo': R['aceptacion_censo'], 'superficie_km2': R['superficie_km2']}
json.dump(CMP, open(f'{OUT}/datos/comprobaciones.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('unidades', collections.Counter(u['l'] for u in U.values()))
print('sin z (municipio/distrito/seccion)', collections.Counter(u['l'] for u in U.values() if u['l'] in ('municipio', 'distrito', 'seccion') and 'z' not in u))
