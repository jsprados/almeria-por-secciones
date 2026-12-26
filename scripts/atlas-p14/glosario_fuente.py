# Almería por secciones · fase P14 (plan de mejora del 18-12-2026)
# Escribe datos/glosario.json, el glosario único de la página: lo leen el apartado «Glosario» de Método
# y los botones «?» que hay junto a cada indicador, cada sello de fuente y cada estado.
# Los textos se escriben aquí a mano. Cada término declara de dónde sale su definición (campo f):
#   pagina  -> textos de método y fórmulas que la página ya publicaba (js/datos.js, js/metodo.js) a 19-12-2026
#   adrh    -> INE, metodología del Atlas de distribución de renta de los hogares (metodologia_adrh.pdf)
#   censo21 -> INE, glosario de la consulta de tablas a medida del Censo de 2021 y metodología del Censo Anual
#   robinson, fotheringham -> las dos cautelas de lectura que acompañan a cada mapa (H15, Auditoría 6)
# Uso: python3 scripts/atlas-p14/glosario_fuente.py   (desde la raíz del repositorio)
# El glosario se cambia aquí, no en el JSON: el comprobador avisa (A06) si no coinciden.
import json, os, sys

FUENTES = {
    'pagina': {'cita': 'Textos de método y fórmulas de los indicadores que la propia página publica (js/datos.js y js/metodo.js), versión del 18 de diciembre de 2026',
               'url': 'https://github.com/jsprados/atlasalmeria.es'},
    'adrh': {'cita': 'INE, Atlas de distribución de renta de los hogares (ADRH), metodología: población objeto de estudio y periodo de referencia (apartados 2.1 y 2.3), variables de estudio y anexo I, cuadro de rentas',
             'url': 'https://www.ine.es/metodologia/metodologia_adrh.pdf', 'consulta': '2026-12-19'},
    'censo21': {'cita': 'INE, Censos de Población y Viviendas 2021, glosario de la consulta de tablas a medida, y Censo de Población Anual, metodología (variables de la operación)',
                'url': 'https://www.ine.es/Censo2021/Glosario.do?reqCode=sacarGlosario', 'consulta': '2026-12-22'},
    'robinson': {'cita': 'W. S. Robinson (1950), «Ecological correlations and the behavior of individuals», American Sociological Review 15(3), 351-357',
                 'url': 'https://doi.org/10.2307/2087176', 'consulta': '2026-12-26'},
    'fotheringham': {'cita': 'A. S. Fotheringham y D. W. S. Wong (1991), «The modifiable areal unit problem in multivariate statistical analysis», Environment and Planning A 23(7), 1025-1044',
                     'url': 'https://doi.org/10.1068/a231025', 'consulta': '2026-12-26'},
}

# id, término, definición corta (la del botón «?», dos líneas), definición larga (Método; si falta, la corta), fuente
# Las diez primeras son, palabra por palabra, las que Método ya publicaba; {propios} y {base} los rellena la página.
T = [
 ('atlas', 'Atlas (ADRH)', 'Atlas de distribución de renta de los hogares del INE: renta, indicadores demográficos y umbrales por sección censal, distrito y municipio. Renta del año t; población en viviendas familiares a 1 de enero de t+1, sin establecimientos colectivos.', None, 'adrh'),
 ('censo', 'Censo Anual de Población', 'Estadística del INE con la población residente a 1 de enero, por sexo, edad, nacionalidad y país de nacimiento.', None, 'pagina'),
 ('padron', 'Padrón continuo', 'Estadística del INE con la población inscrita en los municipios a 1 de enero, por sexo, edad, nacionalidad y lugar de nacimiento. Terminó con los datos de 2022. Aquí da los años que no tienen ni el Atlas ni el Censo, y no se encadena con ellos.', None, 'pagina'),
 ('seccion', None, None, None, 'nivel'),
 ('distrito', None, None, None, 'nivel'),
 ('seccionado', 'Seccionado', 'El mapa de secciones de un año. El Atlas del año t casa con el seccionado del año t+1, porque su población es la de 1 de enero de t+1; el Censo a 1 de enero del año t, con el del año t.', None, 'pagina'),
 ('contorno_corregido', 'Contorno corregido', 'En catorce grupos de secciones, el seccionado del INE de algún año da a un código un contorno que no es el suyo. El Atlas, el Padrón y las elecciones, que cuentan por código, se dibujan con el de un seccionado posterior; las demás fuentes, con el del INE.',
  'En catorce grupos de secciones de nueve municipios, los seccionados del INE de 2011 a 2022 dan a un código el contorno de la sección vecina o ponen la linde en otro sitio, y uno posterior lo arregla: los portales que el INE da a cada código caen fuera de su contorno de ese año y dentro del posterior. El Atlas de renta, el Padrón y las mesas electorales asignan la población por el código: su dato se dibuja, y su densidad se calcula, con el contorno que el propio INE publica después. El Censo Anual, el alquiler, la vivienda turística y la EPABRA la asignan por el contorno y van con el del INE de su año. No cambia ningún código ni ningún dato publicado. La lista, el criterio y la prueba están en Método, «Contornos corregidos».', 'pagina'),
 ('niveles', None, None, None, 'niveles'),
 ('agregado_propio', 'Agregado propio', 'Valor que la página calcula a partir de los publicados por la fuente, con la regla de la tabla de fuentes; no lo publica la fuente.',
  'Valor de {propios} que calcula la página a partir de los publicados, con la regla de la tabla de fuentes.', 'pagina'),
 ('unidad_consumo', 'Unidad de consumo', 'Escala de la OCDE modificada: 1 para el primer adulto, 0,5 para cada otro miembro de 14 o más años y 0,3 para cada menor de 14. La renta del hogar se divide entre esas unidades.',
  'Para comparar hogares de distinto tamaño, el INE pondera a sus miembros con la escala de la OCDE modificada: 1 para el primer adulto, 0,5 para cada otro miembro de 14 o más años y 0,3 para cada menor de 14. La renta del hogar dividida entre esas unidades se asigna a cada uno de sus miembros (metadatos del Atlas en el INE).', 'adrh'),
 ('mediana', 'Mediana', 'Valor que deja a la mitad de la población por debajo y a la otra mitad por encima.', None, 'pagina'),
 ('gini', 'Índice de Gini', 'Desigualdad de la renta de 0 a 100: 0 si todos tienen la misma renta, 100 si una persona la concentra toda. El Atlas lo calcula sin el 1,5 % de rentas más bajas y más altas.',
  'Mide la desigualdad de la renta en una escala de 0 a 100: 0 si todos tienen la misma renta y 100 si una persona la concentra toda. El INE lo rotula como porcentaje; en el Atlas se calcula sin el 1,5 % de rentas más bajas y más altas.', 'adrh'),
 ('p8020', 'Razón P80/P20', 'Cociente entre la renta que deja por debajo al 80 % de la población y la que deja por debajo al 20 %.', None, 'adrh'),
 ('cota', 'Cota (≤ o ≥)', 'Límite que publica el INE en lugar del valor: el valor real es igual o menor (≤), o igual o mayor (≥). En un agregado propio, la cota se deduce de las de sus unidades.', None, 'pagina'),
 ('oculto', 'Oculto', 'Valor que el INE no publica por secreto estadístico.', None, 'pagina'),
 ('no_calculable', 'No calculable', 'Cociente cuyo denominador es 0.', None, 'pagina'),
 ('base_pequena', 'Base pequeña', 'Unidad de menos de {base} habitantes: su valor puede cambiar mucho de un año a otro.', None, 'pagina'),
 # términos nuevos (P14)
 ('renta_bruta', 'Renta bruta', 'Suma de las rentas del trabajo, del capital mobiliario, del arrendamiento de inmuebles, de actividades económicas y otras rentas, antes de impuestos y cotizaciones.', None, 'adrh'),
 ('renta_neta', 'Renta neta', 'Renta bruta menos el impuesto sobre la renta, el impuesto sobre el patrimonio y las cotizaciones sociales de empleados y parados.', None, 'adrh'),
 ('fuentes_ingreso', 'Fuentes de ingreso', 'Peso de cada fuente en la renta bruta media de la unidad, en porcentaje. Las cinco fuentes del INE cubren toda la renta: salarios, pensiones, prestaciones por desempleo, otras prestaciones y otros ingresos.', None, 'adrh'),
 ('renta_relativa', 'Renta relativa al municipio', 'Renta neta media por hogar de la unidad entre la de su municipio, por 100: 100 es igual que el municipio; 50, la mitad.', None, 'pagina'),
 ('umbral_fijo', 'Umbral fijo de renta', 'Porcentaje de la población con ingresos por unidad de consumo por debajo de 5.000, 7.500 o 10.000 €.', None, 'adrh'),
 ('umbral_relativo', 'Umbral relativo de renta', 'Porcentaje de la población con ingresos por unidad de consumo por debajo del 40, 50 o 60 % de la mediana, o por encima del 140, 160 o 200 %. Desde la edición de 2023 del Atlas, la mediana de referencia es la nacional.', None, 'adrh'),
 ('cruces', 'Cruces por sexo, edad y nacionalidad', 'Desglose de un umbral de renta por sexo, por edad (menores de 18, de 18 a 64 y de 65 y más años) o por nacionalidad (española o extranjera), y de sexo con edad o con nacionalidad.', None, 'adrh'),
 ('brecha_pobreza', 'Brecha de pobreza relativa', 'Porcentaje bajo el 60 % de la mediana de un grupo menos el de otro (extranjeros menos españoles; mujeres menos hombres de 18 a 64 años), en puntos. Positiva: el primer grupo está más por debajo.', None, 'pagina'),
 ('demografia_atlas', 'Indicadores demográficos del Atlas', 'El INE los elabora con el Censo Anual de Población para las mismas unidades que la renta: población, edad media, menores de 18, 65 y más años, tamaño medio del hogar, hogares unipersonales y población española.', None, 'adrh'),
 ('densidad', 'Densidad de población', 'Población entre la superficie de la unidad en el seccionado con el que casa el dato, en habitantes por km². Es la densidad bruta: cuenta toda la superficie, también el suelo sin viviendas.', None, 'pagina'),
 ('indice_envejecimiento', 'Índice de envejecimiento', 'Población de 65 y más años entre la de 0 a 14, por 100.', None, 'pagina'),
 ('tasa_dependencia', 'Tasa de dependencia', 'Población de 0 a 14 y de 65 y más años entre la de 15 a 64, por 100.', None, 'pagina'),
 ('razon_masculinidad', 'Razón de masculinidad', 'Hombres entre mujeres, por 100.', None, 'pagina'),
 ('nacionalidad', 'Nacionalidad', 'Nacionalidad de la persona en el Censo o en el Padrón, española o extranjera, por país o continente. No es el lugar de nacimiento.', None, 'pagina'),
 ('lugar_nacimiento', 'Lugar de nacimiento', 'Municipio, provincia, comunidad, país o continente en que nació la persona, según el Censo o el Padrón. No es la nacionalidad.', None, 'pagina'),
 ('anio_llegada', 'Año de llegada a España', 'Cinco tramos del Censo que suman la población, según el año de llegada a España. El tramo «después de 2020» se ensancha cada año: no es una tasa anual de llegadas.', None, 'pagina'),
 ('nacionalidad_sima', 'Nacionalidad por país (IECA)', 'Personas con esa nacionalidad entre la población, por 100: Censo por secciones desde 2021 y Padrón de 2011 a 2020 (IECA, SIMA). Las dos fuentes no se encadenan.', None, 'pagina'),
 ('disimilitud', 'Índice de disimilitud', 'Parte de un grupo que tendría que cambiar de sección para repartirse como el otro, de 0 a 1 (Duncan y Duncan, 1955). Solo en unidades con 2 o más secciones y 100 o más personas del grupo.', None, 'pagina'),
 ('aislamiento', 'Índice de aislamiento', 'Proporción media del grupo en la sección donde vive una persona del grupo, de 0 a 1 (Lieberson); se lee frente al peso del grupo en la unidad.', None, 'pagina'),
 ('cociente_localizacion', 'Cociente de localización', 'Porcentaje del grupo en la unidad entre el de su municipio: 1 es igual que el municipio; 2, el doble.', None, 'pagina'),
 ('nivel_formacion', 'Nivel de formación (Censo)', 'Nivel de formación alcanzado por la población de 15 y más años, con las categorías del INE. No es comparable con «Estudios superiores» del IECA, que mide la población de 25 a 64 años.', None, 'pagina'),
 ('actividad_censo', 'Relación con la actividad (Censo)', 'Ocupados, parados e inactivos de 16 y más años a 1 de enero, con registros administrativos. Tasa de actividad: ocupados más parados entre el total; tasa de paro: parados entre ocupados más parados. No es la Encuesta de Población Activa.', None, 'pagina'),
 ('ocupados_censo', 'Ocupación, rama y situación profesional (Censo)', 'Ocupados de 16 y más años a 1 de enero según su ocupación, su rama de actividad (CNAE-09) o su situación profesional. No es la afiliación a la Seguridad Social ni la Encuesta de Población Activa.', None, 'pagina'),
 ('epabra', 'EPABRA (IECA)', 'Estadísticas de Población de Andalucía Basadas en Registros Administrativos: indicadores por sección a 1 de enero, publicados sin numerador ni denominador. El empleo registrado cuenta afiliaciones, no personas.', None, 'pagina'),
 ('tope_ieca', 'Tope del IECA (≤ o ≥)', 'El IECA sustituye los valores extremos por los percentiles 0,5 y 99,5 de Andalucía: esas secciones llevan «≤» o «≥» y no entran en tramos ni medias.', None, 'pagina'),
 ('trayectoria', 'Índice de nivel y trayectoria', 'Posición de la unidad, de 0 a 100, entre las secciones de la provincia en renta neta por persona, población bajo el 60 % de la mediana y desempleo registrado; compara 2015-2017 con 2022-2024. Es una posición relativa.', None, 'pagina'),
 ('cpv21', 'Censo de Población y Viviendas 2021', 'Censo del INE a 1 de enero de 2021. Los hogares, el estado civil, la residencia y las viviendas por sección salen de consultas a medida, en las que el INE redondea al azar cada celda a múltiplos de 3.', None, 'pagina'),
 ('hogar', 'Hogar', 'Conjunto de personas que residen en la misma vivienda familiar, según el Censo de 2021 (INE). Se clasifican por tamaño y por edad, sexo y parentesco de sus miembros.', None, 'censo21'),
 ('estado_civil', 'Estado civil', 'Condición legal de la persona en relación con su situación matrimonial (INE). Quien convive con otra persona sin haberse casado cuenta con su estado legal. Población de 16 y más años.', None, 'censo21'),
 ('residencia_anterior', 'Residencia anterior', 'Compara el municipio de residencia a 1 de enero de 2021 con el de diez años o un año antes. Las mudanzas dentro del mismo municipio no cuentan.', None, 'censo21'),
 ('empleo_temporal', 'Empleo temporal (Censo de 2021)', 'Trabajadores por cuenta ajena con empleo temporal entre todos los trabajadores por cuenta ajena, fijos o temporales. No incluye a quienes trabajan por cuenta propia.', None, 'censo21'),
 ('lugar_trabajo', 'Lugar de trabajo registrado', 'Lugar de trabajo que consta en los registros, en relación con el municipio de residencia (INE). Puede no ser aquel al que la persona acude cada día.', None, 'censo21'),
 ('superficie_vivienda', 'Superficie de la vivienda', 'Superficie útil, medida dentro de los muros exteriores, sin sótanos, desvanes, trasteros ni terrazas abiertas (INE). Por ocupante: superficie útil entre los miembros del hogar.', None, 'censo21'),
 ('edificio_vivienda', 'Tipo de edificio y año de construcción', 'Datos del edificio en que está cada vivienda familiar del Censo de 2021, principal o no. Unifamiliar: en un edificio residencial con una sola vivienda.', None, 'censo21'),
 ('vivienda_principal', 'Vivienda principal y no principal', 'Viviendas familiares convencionales del Censo de 2021. No principal: secundaria o vacía. Las principales se dividen por régimen de tenencia: propiedad, alquiler u otro régimen.', None, 'pagina'),
 ('vivienda_turistica', 'Viviendas turísticas (INE)', 'Estadística experimental del INE con las viviendas turísticas y sus plazas, de la sección a la provincia, en varias ediciones al año desde agosto de 2020. El porcentaje cambia de censo en agosto de 2023: el de antes no se compara con el de después.', None, 'pagina'),
 ('alquiler_serpavi', 'Renta del alquiler (SERPAVI)', 'Mediana de los alquileres de vivienda habitual de personas físicas (IRPF y Catastro), del Ministerio de Vivienda y Agenda Urbana. Con menos de 10 inmuebles no se publica.', None, 'pagina'),
 ('degurba', 'Grado de urbanización (DEGURBA)', 'Clasificación de Eurostat en malla estadística: celdas de centro urbano, agrupación urbana o rurales según densidad, contigüidad y tamaño. Por municipio es la oficial del IECA; en los demás niveles, clasificación propia con la misma regla.', None, 'pagina'),
 ('establecimientos', 'Directorio de establecimientos (IECA)', 'Establecimientos de personas jurídicas (sin autónomos) del Directorio del IECA a 1 de enero de 2024, contados en la sección que los contiene. Es un agregado propio.', None, 'pagina'),
 ('sima', 'SIMA (IECA)', 'Sistema de Información Multiterritorial de Andalucía del IECA: de él sale la nacionalidad por país.', None, 'pagina'),
 ('elecciones', 'Resultados electorales', 'Recuentos oficiales por mesa (Ministerio del Interior; autonómicas, Junta de Andalucía) sumados por sección y por ámbito.', None, 'pagina'),
 ('participacion', 'Participación y abstención', 'Participación: votantes entre censo electoral, por 100. Abstención: censo menos votantes, entre censo, por 100.', None, 'pagina'),
 ('voto_valido', 'Voto válido', 'Votos en blanco más votos a candidaturas. El voto a cada candidatura y el voto en blanco se miden sobre él; el voto nulo, sobre los votantes.', None, 'pagina'),
 ('censo_electoral', 'Censo electoral', 'Electores del censo de la convocatoria, sin residentes ausentes (CERA).', None, 'pagina'),
 ('fuerza_votada', 'Fuerza más votada', 'Candidatura con más votos en la unidad. Si dos o más empatan en el máximo, la unidad se marca como empate.', None, 'pagina'),
 ('suma_secciones', 'Suma de secciones', 'Valor que la página obtiene sumando los recuentos de las secciones de la unidad, porque la fuente no lo publica para ese nivel.', None, 'pagina'),
 ('sin_dato', 'Sin dato', 'La fuente no trae valor para esa unidad y ese año en el fichero cargado. No es un cero ni un valor oculto.', None, 'pagina'),
 ('no_procede', 'No procede', 'El indicador no se aplica a la unidad: por ejemplo, un índice de segregación donde solo hay una sección, o plazas por vivienda donde no hay viviendas turísticas. No entra en ordenaciones ni recuentos.', None, 'pagina'),
 ('cobertura_95', 'Agregado sin valor por cobertura', 'Un agregado propio solo se publica si las unidades con valor publicado cubren al menos el 95 % de su población; las cotas y los ocultos no entran. Si no llegan, lleva «≤» o «≥» cuando todas tienen valor o una cota del mismo signo.', None, 'pagina'),
 ('ipva', 'Índice de Precios de Vivienda en Alquiler (INE)', 'Índice del INE que mide la evolución del precio de la vivienda alquilada como residencia habitual, con fuentes tributarias; base 2015 = 100. Mide cuánto ha subido el precio desde 2015, no cuál es más caro.', 'Índice del INE (estadística experimental, anual) que mide la evolución del precio de la vivienda alquilada como residencia habitual, a partir de fuentes tributarias; base 2015 = 100, fórmula de Paasche encadenada. Mide cuánto ha cambiado el precio desde 2015, no su nivel: un índice de 120 no indica un alquiler más caro que uno de 110, sino una subida mayor.', 'pagina'),
 ('falacia_ecologica', 'Falacia ecológica', 'Atribuir a cada persona lo que solo se ha medido en su área. Que una sección tenga la renta media más baja no dice cuánto gana cada vecino, y que dos mapas se parezcan no prueba que los dos rasgos coincidan en las mismas personas.', 'Atribuir a cada persona lo que solo se ha medido en el área donde vive. El valor de una sección resume a todos sus habitantes y dentro puede haber situaciones muy distintas. Tampoco que dos indicadores suban juntos de una sección a otra prueba que vayan juntos en las mismas personas: para saberlo hacen falta datos individuales, que esta página no tiene. Referencia: W. S. Robinson (1950), American Sociological Review 15(3), doi 10.2307/2087176.', 'robinson'),
 ('unidad_espacial', 'Efecto de la unidad espacial', 'Los mismos datos dan otro mapa según las áreas en que se repartan: de secciones a distritos o municipios cambian los extremos, los puestos y la relación entre dos indicadores. En inglés, MAUP (modifiable areal unit problem).', 'Los mismos datos dan otro resultado según las áreas en que se repartan. Al pasar de secciones a distritos o municipios, las diferencias internas se compensan: cambian los extremos, los puestos y la relación entre dos indicadores. También cuenta por dónde pasan los límites, y los del seccionado se mueven de un año a otro. Por eso conviene mirar un indicador en más de un nivel antes de sacar una conclusión. En inglés, modifiable areal unit problem (MAUP). Referencia: A. S. Fotheringham y D. W. S. Wong (1991), Environment and Planning A 23(7), doi 10.1068/a231025.', 'fotheringham'),
]

# Indicador -> términos (el primero es el que da la definición del botón). Por orden: gana la primera expresión que casa.
IND = [
 (r'^(rnp|rnh)$', ['renta_neta']), (r'^(rbp|rbh)$', ['renta_bruta']), (r'^ruc$', ['unidad_consumo']), (r'^mduc$', ['mediana', 'unidad_consumo']),
 (r'^rrh$', ['renta_relativa']), (r'^f(sal|pen|des|opr|otr)$', ['fuentes_ingreso']), (r'^gini$', ['gini']), (r'^p8020$', ['p8020']),
 (r'^u\d+[HM]?$', ['umbral_fijo']), (r'^r\d+$', ['umbral_relativo']), (r'^n60[ex]$', ['umbral_relativo', 'cruces']), (r'^xr\d+[THM]', ['cruces', 'umbral_relativo']), (r'^xu\d+[THM]', ['cruces', 'umbral_fijo']),
 (r'^bp[ns]$', ['brecha_pobreza']), (r'^den$', ['densidad']),
 (r'^(pob|ext)$', ['censo', 'demografia_atlas']), (r'^(edad|m18|thog|unip)$', ['demografia_atlas']), (r'^cm(65|15)$', ['censo']),
 (r'^cenv$', ['indice_envejecimiento']), (r'^cdep$', ['tasa_dependencia']), (r'^cm(asc|nx)$', ['razon_masculinidad']),
 (r'^ced', ['nivel_formacion']), (r'^ca(ocu|act|par|pen|est|ina)', ['actividad_censo']), (r'^(co(prof|elem)|cr(agr|ind|con|ser)|cspro)$', ['ocupados_censo']),
 (r'^cl(r|1120|0110|a01|sv)$', ['anio_llegada']), (r'^cid', ['disimilitud']), (r'^cism$', ['aislamiento']), (r'^clqm$', ['cociente_localizacion']),
 (r'^(cmar|cafr|cnoe)$', ['nacionalidad']), (r'^(cnx|cne[u]|cna[fms]|ln[a-z]+)$', ['lugar_nacimiento']),
 (r'^nd\d+$', ['disimilitud', 'nacionalidad_sima']), (r'^ni\d+$', ['aislamiento', 'nacionalidad_sima']), (r'^nq\d+$', ['cociente_localizacion', 'nacionalidad_sima']), (r'^(np|pp)\d+$', ['nacionalidad_sima']),
 (r'^it', ['trayectoria']), (r'^v(np|prop|alq|otr)$', ['vivienda_principal', 'cpv21']), (r'^hg', ['hogar', 'cpv21']), (r'^ec(sol|cas|viu|sep)$', ['estado_civil', 'cpv21']),
 (r'^rd(esp|ext|ano)$', ['residencia_anterior', 'cpv21']), (r'^octem$', ['empleo_temporal', 'cpv21']), (r'^ocotr$', ['lugar_trabajo', 'cpv21']),
 (r'^vs(60|120|ocu)$', ['superficie_vivienda', 'cpv21']), (r'^v(uni|a60|a80|a01)$', ['edificio_vivienda', 'cpv21']), (r'^vt', ['vivienda_turistica']), (r'^alq', ['alquiler_serpavi']),
 (r'^ipva', ['ipva']), (r'^(ideg|idg|dgm)', ['degurba']), (r'^i[a-z]+\d*$', ['epabra']), (r'^e(st|mil|10p|serv|com|con|agr|adm|hos|ind|tra|ban|inf)$', ['establecimientos']),
 (r'^e(par|abs)$', ['participacion']), (r'^e(blc|nul)$', ['voto_valido']), (r'^efue$', ['fuerza_votada']), (r'^ecen$', ['censo_electoral']), (r'^ep[a-z]+$', ['voto_valido']),
]

# Sello de fuente (grupo de la fuente en js/datos.js) -> término
FU = {'adrh': 'atlas', 'censo': 'censo', 'padron': 'padron', 'cpv21': 'cpv21', 'vt': 'vivienda_turistica', 'epabra': 'epabra', 'alq': 'alquiler_serpavi', 'sima': 'nacionalidad_sima',
      'simap': 'nacionalidad_sima', 'est': 'establecimientos', 'degurba': 'degurba', 'degurbam': 'degurba', 'indice': 'trayectoria', 'elec': 'elecciones', 'ipva': 'ipva'}

def texto():
    """Contenido de datos/glosario.json."""
    terminos = []
    for i, t, c, d, f in T:
        if f == 'nivel':
            terminos.append({'id': i, 'nivel': i, 'f': 'unidades'})
        elif f == 'niveles':
            terminos.append({'id': i, 'niveles': 'resto', 'f': 'unidades'})
        else:
            e = {'id': i, 't': t, 'c': c, 'f': f}
            if d: e['d'] = d
            terminos.append(e)
    ids = {e['id'] for e in terminos}
    for _, g in IND:
        for x in g: assert x in ids, x
    for x in FU.values(): assert x in ids, x
    J = {
        'procedencia': {
            'descripcion': 'Glosario único de la página (fase P14). Lo leen el apartado «Glosario» de Método y los botones «?» junto a cada indicador, sello de fuente y estado. Los términos de nivel territorial (sección, distrito y los demás) toman nombre y definición de datos/unidades.json, que ya cita su fuente.',
            'fuentes': FUENTES,
            'campos': {'id': 'clave del término', 't': 'término', 'c': 'definición corta, la del botón «?»', 'd': 'definición larga de Método, si difiere de la corta', 'f': 'fuente de la definición (clave de «fuentes»; «unidades» = datos/unidades.json)',
                       'reglas': 'expresión regular sobre la clave del indicador y términos que lo explican; gana la primera que casa', 'sellos': 'grupo de fuente del sello -> término'},
            'script': 'scripts/atlas-p14/glosario_fuente.py',
            'fecha': '2026-12-19',
        },
        'terminos': terminos,
        'reglas': [{'re': r, 'g': g} for r, g in IND],
        'sellos': FU,
    }
    return json.dumps(J, ensure_ascii=False, indent=1) + '\n'


def main():
    R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    with open(os.path.join(R, 'datos', 'glosario.json'), 'w', encoding='utf-8') as fh:
        fh.write(texto())
    print(len(T), 'términos;', len(IND), 'reglas de indicador;', len(FU), 'sellos')

if __name__ == '__main__':
    main()
