"""Integra en una copia del sitio los ficheros de build_lugar_69108.py y build_ocupados.py: datos, manifiesto,
comprobaciones, datos.js (indicadores y bloques) y metodo.js (lugar y país de nacimiento; ocupados).
Uso: python3 -I integra.py SITIO DIR_LUGAR DIR_OCUPADOS CONTROL_LUGAR CONTROL_OCUPADOS"""
import json, sys, shutil, os
S, DL, DO, CL, CO = sys.argv[1:6]
HOY = '2026-12-14'
LN = ['lnmm', 'lnmp', 'lnpc', 'lnoc']
OC = {'70022': ['coprof', 'coelem'], '70023': ['cragr', 'crind', 'crcon', 'crser'], '70024': ['cspro']}
for k in LN: shutil.copy(f'{DL}/{k}.json', f'{S}/datos/{k}.json')
for t in OC: shutil.copy(f'{DO}/censo_{t}.json', f'{S}/datos/censo_{t}.json')
# ---------- manifiesto
mp = f'{S}/datos/manifiesto.json'; m = json.load(open(mp))
Y6 = [2021, 2022, 2023, 2024, 2025, 2026]; Y4 = [2021, 2022, 2023, 2024]
for k in LN:
    m['ficheros'][k] = {'fuente': 'censo', 'consulta': HOY, 'tabla': '69108', 'agregado_propio': Y6, 'anios': Y6, 'ultimo': 2026, 'aportado': HOY}
for t, ks in OC.items():
    for k in ks: m['ficheros'][k] = {'fuente': 'censo', 'consulta': HOY, 'tabla': t, 'agregado_propio': Y4, 'anios': Y4, 'ultimo': 2024, 'aportado': HOY, 'paquete': f'censo_{t}'}
tb = m['fuentes']['censo']['tablas']
CONT = {'69108': 'sexo y relación entre lugar de nacimiento y de residencia', '70022': 'ocupados por sexo y ocupación (agregada)',
        '70023': 'ocupados por sexo y rama de actividad (CNAE-09)', '70024': 'ocupados por sexo y situación profesional (agregada)'}
for t, ks, yy in [('69108', LN, Y6)] + [(t, ks, Y4) for t, ks in OC.items()]:
    assert not any(x['tabla'] == t for x in tb)
    tb.append({'tabla': t, 'ficheros': ks, 'anios': yy, 'agregado_propio': yy, 'consulta': [HOY], 'aportado': [HOY], 'contenido': CONT[t]})
c = m['fuentes']['censo']; c['consulta'] = sorted(set(c['consulta']) | {HOY}); c['aportado'] = sorted(set(c['aportado']) | {HOY})
json.dump(m, open(mp, 'w'), ensure_ascii=False, separators=(',', ':'))
# ---------- comprobaciones
cp_ = f'{S}/datos/comprobaciones.json'; cp = json.load(open(cp_))
L = json.load(open(CL)); O = json.load(open(CO))
cp['lugar_69108'] = {'tabla': '69108', 'anios': Y6, 'casado': 'códigos de sección idénticos a los de cpob cada año (2021: 463; 2022: 461; 2023: 459; 2024: 462; 2025: 469; 2026: 469)',
    'igual_a_sima_2021_2025': 'los cuatro ficheros reproducen los anteriores (IECA, SIMA) en 4.400 de 4.400 celdas cada uno, valores, estados y recuentos',
    'nacidos_fuera_69108_menos_69107_provincia': {'2021': 122, '2022': 113, '2023': 113, '2024': 108, '2025': 101, '2026': 96},
    'secciones_con_diferencia': {'2021': 72, '2022': 69, '2023': 72, '2024': 67, '2025': 65, '2026': 64},
    'agregados': L['info'], 'fallos_control_agregados': L['fallos_control'], 'totales_provincia': L['totales_provincia'],
    'calculado': f'atlas-censo1412/scripts/build_lugar_69108.py, {HOY}'}
cp['ocupados_70022_70024'] = {'tablas': list(OC), 'anios': Y4, 'casado': 'códigos de sección idénticos a los de cpob cada año (2021: 463; 2022: 461; 2023: 459; 2024: 462)',
    'total_igual_a_66639_ocupados': O['entre_tablas'], 'no_consta_ocupacion_seccion': O['no_consta_ocupacion_seccion'],
    'agregados': O['info'], 'fallos_control_agregados': O['fallos_control'], 'calculado': f'atlas-censo1412/scripts/build_ocupados.py, {HOY}'}
json.dump(cp, open(cp_, 'w'), ensure_ascii=False, separators=(',', ':'))
# ---------- datos.js
p = f'{S}/js/datos.js'; s = open(p).read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:80], s.count(a)); s = s.replace(a, b)
LNT = {'lnmm': ('Población nacida en el mismo municipio en que reside', 'Nacida en el mismo municipio en que reside', 'personas nacidas en el mismo municipio en que residen'),
       'lnmp': ('Población nacida en otro municipio de la provincia', 'Nacida en otro municipio de la provincia', 'personas nacidas en otro municipio de la misma provincia'),
       'lnpc': ('Población nacida en otra provincia de Andalucía', 'Nacida en otra provincia de Andalucía', 'personas nacidas en otra provincia de Andalucía'),
       'lnoc': ('Población nacida en otra comunidad autónoma', 'Nacida en otra comunidad autónoma', 'personas nacidas en otra comunidad autónoma')}
for k, (t, ts, q) in LNT.items():
    a = s.index(f' {k}:{{t:"{t}"'); b = s.index('\n', a)
    s = s[:a] + f" {k}:{{t:'{t}',ts:'{ts}',f:pct,u:'% de la población',src:[C('{k}')],der:`Derivado: {q} entre la población total, por 100 (tabla ${{MF('{k}').tabla}}). ${{ODAP}}`,aviso:LNAV}}," + s[b:]
rep("const ODAP=", "const LNAV='Censo, tabla 69108: relación entre el lugar de nacimiento y el de residencia. De 2021 a 2025 sus recuentos son los mismos que publica el IECA (SIMA). Los nacidos en el extranjero no están aquí: su porcentaje es el del bloque Población (tabla 69107), que no incluye a los nacidos en antiguos territorios españoles.';\nconst COCAV='Censo, ocupados de 16 y más años a 1 de enero. Cuenta personas según su ocupación, rama o situación principal: no es la afiliación a la Seguridad Social (Empleo y pensiones, IECA) ni la Encuesta de Población Activa, y no se compara con ellas.';\nconst ODAP=")
OCD = {
 'coprof': ('Ocupados en dirección, gerencia y ocupaciones profesionales o técnicas', 'Dirección y profesionales', 'ocupados de 16 y más años en la agrupación «Directores/gerentes y profesionales/técnicos de nivel medio o alto» entre el total de ocupados, por 100. La ocupación no consta para un 4 a 5 % de los ocupados de la provincia y para más en algunas secciones; esos ocupados cuentan en el denominador', 'COCAV'),
 'coelem': ('Ocupados en ocupaciones elementales', 'Ocupaciones elementales', 'ocupados de 16 y más años en «Ocupaciones elementales» entre el total de ocupados, por 100. La ocupación no consta para un 4 a 5 % de los ocupados de la provincia y para más en algunas secciones; esos ocupados cuentan en el denominador', 'COCAV'),
 'cragr': ('Ocupados en agricultura, ganadería, silvicultura y pesca', 'Agricultura y pesca', 'ocupados de 16 y más años en la rama «Agricultura, ganadería, silvicultura y pesca» (CNAE-09) entre el total de ocupados, por 100', 'COCAV'),
 'crind': ('Ocupados en la industria', 'Industria', 'ocupados de 16 y más años en la rama «Industria» (CNAE-09) entre el total de ocupados, por 100', 'COCAV'),
 'crcon': ('Ocupados en la construcción', 'Construcción', 'ocupados de 16 y más años en la rama «Construcción» (CNAE-09) entre el total de ocupados, por 100', 'COCAV'),
 'crser': ('Ocupados en los servicios', 'Servicios', 'ocupados de 16 y más años en la rama «Servicios» (CNAE-09) entre el total de ocupados, por 100', 'COCAV'),
 'cspro': ('Ocupados por cuenta propia', 'Cuenta propia', 'ocupados de 16 y más años en la situación «Trabajador por cuenta propia» entre el total de ocupados, por 100; el resto es «Trabajador por cuenta ajena y otra situación»', 'COCAV')}
a = s.index(' caparX:{'); b = s.index('\n', a)
NUEVO = '\n // Ocupados por ocupación, rama y situación profesional (Censo 70022-70024, 2021-2024; atlas-censo1412/scripts/build_ocupados.py)\n' + '\n'.join(
    f" {k}:{{t:'{t}',ts:'{ts}',f:pct,u:'% de los ocupados',src:[C('{k}')],der:`Derivado: {d} (tabla ${{MF('{k}').tabla}}). ${{ODAP}}`,aviso:{av}}}," for k, (t, ts, d, av) in OCD.items())
s = s[:b] + NUEVO + s[b:]
rep("'lnmm','lnmp','lnpc','lnoc','nd228'", "'nd228'")
rep(",['Lugar de nacimiento',['lnmm','lnmp','lnpc','lnoc']]", "")
rep("{k:'segreg',t:'Segregación',ind:['cmar','cafr','clqm','cnoe','cneu'", "{k:'segreg',t:'Segregación',ind:['cmar','cafr','clqm','cnoe','lnmm','lnmp','lnpc','lnoc','cneu'")
rep("['Por lugar de nacimiento',['cneu',", "['Por lugar de nacimiento',['lnmm','lnmp','lnpc','lnoc','cneu',")
rep("'caocuE','caocuX','caparE','caparX'],grupos:", "'caocuE','caocuX','caparE','caparX','coprof','coelem','cragr','crind','crcon','crser','cspro'],grupos:")
rep("['Actividad por sexo y nacionalidad',['caocuM','caocuH','caparM','caparH','caocuE','caocuX','caparE','caparX']]]}",
    "['Actividad por sexo y nacionalidad',['caocuM','caocuH','caparM','caparH','caocuE','caocuX','caparE','caparX']],['Ocupados por ocupación, rama y situación (16 y más años)',['coprof','coelem','cragr','crind','crcon','crser','cspro']]]}")
open(p, 'w').write(s)
# ---------- metodo.js
p = f'{S}/js/metodo.js'; s = open(p).read()
rep('<p><b>Nacionalidad por país y lugar de nacimiento.</b> IECA, SIMA,', '<p><b>Nacionalidad por país.</b> IECA, SIMA,')
rep('; los nacidos en el extranjero de SIMA superan a los del INE en 65 a 72 secciones por año, así que ese indicador sigue siendo el del INE (bloque Población) y de SIMA solo se toman los países y las otras cuatro categorías de lugar de nacimiento.',
    '. De SIMA solo se toman los países; el lugar de nacimiento respecto a la residencia sale de la tabla 69108 del INE, que da los mismos recuentos de 2021 a 2025 y añade 2026 (ver «Lugar y país de nacimiento»).')
rep('<li><a href="#m-pendiente">Pendiente: país de nacimiento detallado</a></li>', '')
rep('<li><a href="#m-llegada">Año de llegada</a></li>', '<li><a href="#m-llegada">Año de llegada</a></li><li><a href="#m-nacimiento">Lugar y país de nacimiento</a></li>')
a = s.index(' <section id="m-pendiente"'); b = s.index('</section>', a) + len('</section>')
s = s[:a] + s[b:]
SEC = r""" <section id="m-nacimiento" aria-labelledby="h-m-nacimiento"><h3 id="h-m-nacimiento" tabindex="-1">Lugar y país de nacimiento: tablas 69107, 69108 y 66474 del Censo</h3><p>Tres tablas del Censo Anual de Población del INE tratan el nacimiento, con secciones, municipios y provincia y sin secreto estadístico. La tabla ${esc(MF(`cnx`).tabla)} separa a los nacidos en España de los nacidos en el extranjero (bloque Población). La tabla ${esc(MF(`lnmm`).tabla)}, a 1 de enero de ${rango(MF(`lnmm`).anios)}, reparte la población en cinco categorías: nacida en el mismo municipio en que reside, en otro municipio de la provincia, en otra provincia de Andalucía, en otra comunidad autónoma, y en el extranjero o en antiguos territorios españoles. Las cuatro primeras son los indicadores de lugar de nacimiento del bloque Segregación. De 2021 a 2025 dan los mismos recuentos que la explotación del IECA (SIMA) que se usaba antes, en todas las secciones, municipios y la provincia; la tabla del INE añade 2026. La quinta categoría no se muestra: supera a los nacidos en el extranjero de la tabla ${esc(MF(`cnx`).tabla)} en la provincia en 122, 113, 113, 108, 101 y 96 personas de 2021 a 2026, repartidas en 64 a 72 secciones cada año, porque incluye a los nacidos en antiguos territorios españoles; el porcentaje de nacidos en el extranjero sigue siendo el de la tabla ${esc(MF(`cnx`).tabla)}. La tabla ${esc(MF(`cneu`).tabla)} da el país o continente de nacimiento: de ella salen los porcentajes de nacidos en otro país de Europa, en África, en América y en Asia, la razón de masculinidad de los nacidos en el extranjero y los índices de disimilitud por nacimiento. Recuentos sumados por unidad y porcentaje después de sumar; distrito y ámbitos propios suman sus secciones con el control de población del resto del Censo. Describen áreas, no personas.</p></section>
"""
rep(' <section id="m-ieca"', SEC + ' <section id="m-ieca"') if s.count(' <section id="m-ieca"') == 1 else None
if 'id="m-nacimiento"' not in s:
    a = s.index('${M.fuentes.epabra?`<section id="m-ieca"'); s = s[:a] + SEC + s[a:]
# ocupados en el apartado de Estudios y actividad
rep('Los datos describen áreas, no personas.</p></section>\n <section id="m-llegada"',
    'Los datos describen áreas, no personas.</p><p>Ocupados. Tablas ${esc(MF(`coprof`).tabla)} (ocupación agregada), ${esc(MF(`cragr`).tabla)} (rama de actividad, CNAE-09) y ${esc(MF(`cspro`).tabla)} (situación profesional) del Censo, a 1 de enero de ${rango(MF(`cragr`).anios)}: el total de ocupados de cada una coincide con el de la tabla ${esc(MF(`caocu`).tabla)} en todas las unidades y años, y sus categorías suman ese total. Cada indicador es el peso de una categoría entre todos los ocupados de 16 y más años. En la ocupación, la categoría «no consta» reúne un 4 a 5 % de los ocupados de la provincia y hasta un 15 % en alguna sección; esos ocupados cuentan en el denominador, así que en esas secciones los porcentajes de ocupación quedan por debajo de los que darían las ocupaciones conocidas. En la rama, «no consta» es casi nulo. El Censo cuenta personas por su ocupación, rama o situación principal: no equivale a la afiliación a la Seguridad Social (Empleo y pensiones, IECA) ni a la Encuesta de Población Activa.</p></section>\n <section id="m-llegada"')
open(p, 'w').write(s)
print('integrado')
