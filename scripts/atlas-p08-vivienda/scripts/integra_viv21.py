"""Integra en una copia del sitio el paquete datos/censo_viv21.json de build_viv21.py: manifiesto, comprobaciones,
datos.js (fuente, indicadores, bloque Vivienda y pie) y metodo.js (apartado «Vivienda (Censo 2021)»).
Uso: python3 -I integra_viv21.py SITIO PAQUETE CONTROL"""
import json, sys, shutil
S, PQ, CT = sys.argv[1:4]
HOY = '2026-12-18'
K = ['vnp', 'vprop', 'valq', 'votr']
shutil.copy(PQ, f'{S}/datos/censo_viv21.json')
C = json.load(open(CT))
V5 = C['variacion_5_consultas_puntos']
nf = lambda x: f'{x:,}'.replace(',', '.')
dec = lambda x: str(x).replace('.', ',')
# ---------- manifiesto
mp = f'{S}/datos/manifiesto.json'; m = json.load(open(mp))
for k in K:
    assert k not in m['ficheros']
    m['ficheros'][k] = {'fuente': 'censo', 'consulta': HOY, 'tabla': 'a medida', 'agregado_propio': [2021], 'anios': [2021], 'ultimo': 2021, 'aportado': None, 'paquete': 'censo_viv21'}
assert 'cpv21' not in m['fuentes']
m['fuentes']['cpv21'] = {
    'fuente': 'INE, Censos de Población y Viviendas 2021, consulta de tablas a medida (viviendas familiares por régimen de tenencia)',
    'enlace': 'https://www.ine.es/Censo2021/Inicio.do', 'ficheros': K, 'anios': [2021], 'consulta': [HOY],
    'casado': {'seccion': {'2021': {'seccionado': 2021, 'fichero': 'geo/seccion_2021.json', 'ratio': 100.0, 'codigos_identicos': True}},
               'distrito': {'2021': {'seccionado': 2021, 'fichero': 'geo/distrito_2021.json', 'ratio': 100.0, 'codigos_identicos': True}}},
    'pie': f'Vivienda: INE, Censos de Población y Viviendas 2021, consulta de tablas a medida (viviendas familiares por régimen de tenencia), consulta del 18 de diciembre de 2026; el INE redondea al azar cada consulta'}
json.dump(m, open(mp, 'w'), ensure_ascii=False, separators=(',', ':'))
# ---------- comprobaciones
cp_ = f'{S}/datos/comprobaciones.json'; cp = json.load(open(cp_))
assert 'vivienda_censo2021' not in cp
cp['vivienda_censo2021'] = {'fuente': m['fuentes']['cpv21']['fuente'], 'consulta': HOY, 'casado': C['casado_cpob_2021'], 'suma_categorias': C['suma_categorias'],
    'municipio_frente_59525': C['municipio_frente_59525'], 'no_consta_alojamientos': C['no_consta_alojamientos'], 'secciones_sumadas_frente_a': C['secciones_sumadas_frente_a'],
    'variacion_5_consultas_puntos': V5, 'umbral_viviendas_principales': 100, 'agregados': C['info'], 'fallos_control_agregados': C['fallos_control'], 'estados': C['estados'],
    'provincia': C['provincia'], 'calculado': f'atlas-p08-vivienda/scripts/build_viv21.py, {HOY}'}
json.dump(cp, open(cp_, 'w'), ensure_ascii=False, separators=(',', ':'))
# ---------- datos.js
p = f'{S}/js/datos.js'; s = open(p).read()
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:80], s.count(a)); s = s.replace(a, b)
rep("const C=f=>({f,tabla:MF(f).tabla,anios:MF(f).anios,per:perF(f),niv:ALL,g:'censo',fu:'Censo Anual de Población'});",
    "const C=f=>({f,tabla:MF(f).tabla,anios:MF(f).anios,per:perF(f),niv:ALL,g:'censo',fu:'Censo Anual de Población'});\n"
    "// P08: vivienda del Censo de Población y Viviendas 2021 (consulta a medida del INE); se trata como Censo para la población de referencia (cpob 2021)\n"
    "const CV=f=>({...C(f),fu:'Censo de Población y Viviendas 2021'});")
rep("${M.fuentes.vt?' '+M.fuentes.vt.pie+'.':''}", "${M.fuentes.vt?' '+M.fuentes.vt.pie+'.':''}${M.fuentes.cpv21?' '+M.fuentes.cpv21.pie+'.':''}")
AV = ("const VVAV='Censo de Población y Viviendas 2021, viviendas familiares convencionales a 1 de enero de 2021. El INE redondea al azar a múltiplos de 3 cada celda en cada consulta: "
      "se publica una consulta archivada y, repetida, la misma sección puede variar unas décimas. No se compara con la vivienda turística ni con el alquiler del IECA.';\n")
rep("const ODAP=", AV + "const ODAP=")
D = {
 'vnp': ('Viviendas no principales', 'No principales', '% de las viviendas', 'viviendas familiares convencionales no principales (secundarias o vacías) entre el total de viviendas familiares convencionales, por 100. El total es la suma de las categorías de la consulta, porque el INE redondea cada celda por separado'),
 'vprop': ('Viviendas principales en propiedad', 'En propiedad', '% de las viviendas principales', 'viviendas principales convencionales en propiedad entre el total de viviendas principales convencionales (propiedad, alquiler y otro régimen), por 100. Con menos de 100 viviendas principales no se calcula'),
 'valq': ('Viviendas principales en alquiler', 'En alquiler', '% de las viviendas principales', 'viviendas principales convencionales en alquiler entre el total de viviendas principales convencionales (propiedad, alquiler y otro régimen), por 100. Con menos de 100 viviendas principales no se calcula'),
 'votr': ('Viviendas principales en otro régimen de tenencia', 'Otro régimen', '% de las viviendas principales', 'viviendas principales convencionales en otro régimen de tenencia, ni propiedad ni alquiler, entre el total de viviendas principales convencionales, por 100. Con menos de 100 viviendas principales no se calcula'),
}
a = s.index(' vtp:{');
NUEVO = ' // Vivienda (Censo de Población y Viviendas 2021, consulta a medida; atlas-p08-vivienda/scripts/build_viv21.py)\n' + ''.join(
    f" {k}:{{t:'{t}',ts:'{ts}',f:pct,u:'{u}',src:[CV('{k}')],der:`Derivado: {d}. ${{ODAP}}`,aviso:VVAV}},\n" for k, (t, ts, u, d) in D.items())
s = s[:a] + NUEVO + s[a:]
rep(" {k:'vtur',t:'Vivienda turística',ind:['vtp','vtd','vtn','vtpl','vtpv']},",
    " {k:'vivienda',t:'Vivienda',ind:['vnp','vprop','valq','votr'],grupos:[['Uso de las viviendas',['vnp']],['Régimen de tenencia de las viviendas principales',['vprop','valq','votr']]]},\n {k:'vtur',t:'Vivienda turística',ind:['vtp','vtd','vtn','vtpl','vtpv']},")
open(p, 'w').write(s)
# ---------- metodo.js
p = f'{S}/js/metodo.js'; s = open(p).read()
rep('<li><a href="#m-estudios">Estudios y actividad</a></li>', '<li><a href="#m-estudios">Estudios y actividad</a></li>${M.fuentes.cpv21?`<li><a href="#m-vivienda">Vivienda (Censo 2021)</a></li>`:\'\'}')
rep("${pal(['adrh','censo','vt'].filter(k=>M.fuentes[k]).length,true)} estadísticas del INE", "${pal(['adrh','censo','cpv21','vt'].filter(k=>M.fuentes[k]).length,true)} estadísticas del INE")
rep("${M.fuentes.vt?`${esc(M.fuentes.vt.fuente)}, con el detalle en el apartado <a href=\"#m-vtur\">Vivienda turística</a>. `:''}",
    "${M.fuentes.cpv21?`${esc(M.fuentes.cpv21.fuente)}, con el detalle en el apartado <a href=\"#m-vivienda\">Vivienda (Censo 2021)</a>. `:''}${M.fuentes.vt?`${esc(M.fuentes.vt.fuente)}, con el detalle en el apartado <a href=\"#m-vtur\">Vivienda turística</a>. `:''}")
MU = C['municipio_frente_59525']; SC = C['suma_categorias']; NC = C['no_consta_alojamientos']
SEC = (' <section id="m-vivienda" aria-labelledby="h-m-vivienda"><h3 id="h-m-vivienda" tabindex="-1">Vivienda (Censo 2021): uso y régimen de tenencia de la consulta a medida del INE</h3>'
 '<p>INE, Censos de Población y Viviendas 2021, consulta de tablas a medida (colectivo viviendas familiares, columnas régimen de tenencia de la vivienda, número de viviendas), a 1 de enero de 2021, con el seccionado de esa fecha: 463 secciones, 149 distritos y 103 municipios, códigos idénticos a los de la población del Censo de 2021. '
 'Es la única fuente del INE con vivienda por sección: las tablas predefinidas del Censo 2021 llegan al municipio y el Censo Anual no trata la vivienda. Sección, distrito y municipio llevan el valor de su consulta; la provincia, el total de la consulta de secciones; los ámbitos propios suman los recuentos de sus secciones con el control de población del resto del Censo y calculan el porcentaje después de sumar.</p>'
 f"<p>Redondeo aleatorio. El INE redondea al azar a múltiplos de 3 cada celda en cada ejecución de la consulta. Repetida cinco veces el 18 de diciembre de 2026, cambiaron {nf(V5['celdas_que_cambian'])} de {nf(V5['celdas'])} celdas, como mucho en 3 viviendas; la página publica la primera; las consultas se guardan con su huella sha256, que consta en la procedencia del fichero. "
 f"Entre las cinco, el porcentaje de viviendas en alquiler de una sección varía una mediana de {dec(V5['valq_con_umbral']['mediana'])} puntos y como mucho {dec(V5['valq_con_umbral']['max'])}, y el de propiedad una mediana de {dec(V5['vprop_con_umbral']['mediana'])} y como mucho {dec(V5['vprop_con_umbral']['max'])}. "
 f"Como cada celda se redondea por separado, las categorías suman exactamente el total publicado solo en {SC['seccion']} de 463 secciones; por eso los denominadores son la suma de las categorías, y las secciones sumadas difieren del distrito o del municipio en unas pocas viviendas. "
 'Con menos de 100 viviendas principales los tres porcentajes de tenencia no se calculan: es un umbral propio de fiabilidad, no secreto del INE, que deja fuera 11 secciones, 11 distritos y 11 municipios pequeños.</p>'
 f"<p>Universo. Los indicadores cuentan viviendas familiares convencionales, como las tablas predefinidas del INE. La consulta incluye además {nf(NC['provincia'])} viviendas familiares no convencionales (alojamientos), que figuran con régimen «no consta», en El Ejido, Níjar y La Mojonera; quedan fuera. Sin ellas, el total de viviendas de cada municipio coincide con el de la tabla 59525 con una diferencia máxima de {NC['total_menos_no_consta_frente_59525_dif_abs_max']} viviendas, y las no principales con una de {MU['no_principales_dif_abs_max']}. "
 'Vivienda no principal es la que no es residencia habitual de nadie a 1 de enero de 2021 (secundaria o vacía). Otro régimen de tenencia reúne la cesión gratuita o a bajo precio y las demás formas que no son propiedad ni alquiler. Solo hay un año: no hay serie. Los datos describen áreas, no personas.</p></section>\n')
rep(' ${metodoVT()}', SEC + ' ${metodoVT()}')
open(p, 'w').write(s)
print('integrado')
