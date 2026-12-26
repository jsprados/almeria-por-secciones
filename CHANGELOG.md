# Registro de cambios

## Después de la 1.5.1

Correcciones de la Auditoría 6 (25 y 26 de diciembre de 2026), cada una en su commit y con una prueba que falla con la 1.5.1. No cambia ningún valor de los datos ni ningún método. Lo que sí cambia de cifra es la diferencia entre dos brechas, que se escribía mal (H27), y la diferencia entre dos porcentajes de nacionalidad, que pasa a puntos (H39).

### En la página
- **Brechas en puntos (H27).** La diferencia entre dos brechas de pobreza o de estudios se daba en porcentaje relativo y, con una referencia negativa, con el signo al revés: El Ejido Centro (1,9 puntos) salía «−337,5 %» respecto a El Ejido (−0,8). Pasaba en 801 de las 35.750 comparaciones de brechas que escribe la página; ahora se restan y se dan en puntos («+2,7 puntos»). El eje del índice de precios del alquiler (2015 = 100) ya no dice «%».
- **Porcentajes de nacionalidad en puntos (H39).** La página dice que los porcentajes se comparan en puntos, y 52 de 304 se comparaban en porcentaje: «20,07 %, un 131,2 % superior al de la provincia». Ahora dice «11,39 puntos por encima del de la provincia».
- **Signo doble (H37).** La diferencia entre dos trayectorias se escribía con dos signos, «−+8,5 puntos», en 5.195 comparaciones.
- **Barras del ranking con valores negativos (H38).** Salían enteras: −4,7 puntos se veía como 1,9. Ahora la barra parte del cero, marcado con una raya. Eran 906 filas de 53 clasificaciones.
- **Electores, no habitantes (H40).** En Elecciones, el rótulo del mapa y la tarjeta de base pequeña llamaban habitantes a los electores: «Almería · 66,9 % · 144.881 habitantes». Ahora dicen «144.881 electores». Eran 13 indicadores y 44.785 rótulos.
- **Imagen del mapa (H02).** Las categorías, las cotas y los ocultos salían sin color al guardar el mapa como imagen, y su leyenda en gris. Ahora llevan su trama.
- **Teclado y lectores de pantalla (H03, H10, H19).** Hacían falta 473 pulsaciones del tabulador para salir de un mapa por sección; ahora, 4. Hay un enlace «Saltar al contenido», los botones dicen a un lector de pantalla lo mismo que se ve y las tablas que no caben se desplazan con las flechas.
- **Saltos al cargar (H07).** La página reserva el alto de lo que va a llegar: el desplazamiento acumulado (CLS) baja de 1,26 a menos de 0,05 en la peor vista medida.
- **Título de cada vista (H08).** La pestaña, el historial y los marcadores dicen el indicador, el año y la unidad.
- **Avisos.** Un enlace a una unidad, un indicador o un bloque que no existe lo dice (H11). La participación o la abstención imposibles por un error del escrutinio llevan una nota: Senado de 2016, Almería 04-006, 679 votantes con 678 electores (H12). Cada mapa recuerda que un área no describe a cada persona que vive en ella y que otro nivel da otro mapa; el glosario explica la falacia ecológica y el efecto de la unidad espacial (H15).
- **Textos.** Seis umbrales por sexo dicen «% de los hombres» o «% de las mujeres» y no «% de la población» (H22). Las frases generadas ya no escriben «NaN %», «1 personas», «barrio Barrio Alto» ni un guion por signo menos, y los números negativos del informe que se descarga en CSV llegan a la hoja de cálculo como números (H16). El resumen en inglés de Método describe bien cuándo una cota entra en un agregado (H26). El informe de sección no cuenta como «fuera» secciones que ya no existen (H21).
- **Móvil y pantallas estrechas.** Las tablas de categorías caben desde 320 px (H18), los nombres del ranking no se cortan entre 1.100 y 1.440 px (H25), escribir en «Unidad» no mueve la página (H17) y los enlaces de «Empieza aquí» llevan al principio de la vista (H20).
- **Carga (H24).** Los módulos se piden a la vez que los datos y no después y de uno en uno.
- **Una dirección por unidad.** `https://atlasalmeria.es/?u=<código>` abre la Ficha de esa unidad, con su título, su descripción y su dirección canónica, en español y con `&lang=en` en inglés. Es la dirección que puede guardar un buscador, que no distingue lo que va detrás de `#`. `sitemap.xml` pasa de 2 a 1.546 direcciones: la portada y las 772 unidades de provincia, comarcas, municipios, distritos, secciones, barrios y zonas ERACIS, en los dos idiomas. Las demás agrupaciones tienen Ficha pero no entran en el mapa del sitio. Al pasar a otra unidad, `?u=` desaparece de la dirección. Las direcciones con `#` siguen valiendo igual.
- **Buscadores (H09).** `robots.txt`, `sitemap.xml`, página 404 propia y direcciones alternativas para la versión en inglés. Solo sirven en atlasalmeria.es.

### En la cadena y la vigilancia
- **Etiquetas y unidades de la fuente (H05).** Una categoría renombrada, una nota desconocida o un cambio de euros a miles paran la actualización con su motivo. De 14 cambios simulados, antes pasaban 6 sin aviso; ahora 5 se paran y el sexto, dos etiquetas permutadas, sale en el informe.
- **Año incompleto (H06).** Un año nuevo que llega sin secciones o sin distritos queda pendiente, y el informe de la actualización tiene un apartado con lo ya publicado que cambia.
- **Vigilancia (H04).** Si una fuente contesta con una página de error o un fichero cortado, las demás se siguen comprobando; un fallo imprevisto deja la ejecución en rojo y abre incidencia.

### En las pruebas y el repositorio
- `herramientas/sitemap/genera_sitemap.py` escribe `sitemap.xml` desde `datos/unidades.json`; Comprobaciones falla si no coinciden. `pruebas/navegador/unidades_u.mjs`, nueva, con su paso en Navegador.
- `pruebas/navegador/auditoria6.mjs` y `pruebas/cadena/pruebas.py`, nuevas, con un paso en los flujos.
- Una sola versión de Node en los flujos, la 22: la 20 no tiene soporte desde abril de 2026 (H23).
- Archivadas la prueba del cliente del IECA y su configuración, que `datos/comprobaciones.json` nombraba y no estaban (H14).
- El README explica por qué hay 461 indicadores y el comprobador cuenta 482 series (H13).
- La prueba de la portada no sirve los datos hasta que se ha pulsado «Entrar en el atlas». Antes esperaba dos segundos y, con la máquina cargada, el resultado dependía de lo que tardara el clic (H24).

## 1.5.1, 23 de diciembre de 2026

Página pública: versión del artefacto que publica esta entrada (su número va en el mensaje del commit). Recoge lo publicado después de la etiqueta v1.5.0 (commit 087d630), en las PR 45 a 48. Entre todos los niveles hay 1.532.426 valores publicados donde había 1.417.373, sin contar elecciones. No se pierde ninguno, y de los que había cambian 49: 28 recuentos de viviendas alquiladas, que pasan a enteros, y 21 cotas que se redondeaban hacia el lado contrario.

### Agregados que la fuente solo acota: «≤» y «≥»
Un agregado cuyas unidades con dato no llegan al 95 % de la población quedaba sin valor. Ahora, si el INE o el IECA acotan las demás hacia el mismo lado y se conoce el peso de todas, lleva la cota que resulta: en 2024, la renta neta media por persona de La Chanca-Pescadería es ≤ 7.326 €. Son 5.252 cotas: 3.364 del Atlas de renta (604 con «≤» y 2.760 con «≥») y 1.888 de empleo y pensiones (1.207 y 681). Por ámbitos, 1.272 en zonas de la capital, 908 en zonas ERACIS, 858 en barrios, 626 en zonas de servicios sociales, 590 en distritos, 465 en municipios y 533 en los demás. Ninguna cifra publicada sin signo cambia.

- No son estimaciones. La cota entra en la suma o en la media como si fuera el valor, de modo que el agregado real queda a ese lado de la cifra, y el resultado se redondea hacia el lado en el que la desigualdad sigue siendo cierta.
- Sigue sin valor el agregado que tiene alguna unidad oculta o sin dato, cotas de los dos signos o un peso que no se conoce.
- El tamaño medio del hogar está en su propio peso (los hogares son la población entre ese tamaño). La media sube y baja con él, así que su cota también sirve. Un ámbito de una sola sección lleva la cota de su sección.
- Se tratan como las cotas de la fuente: van con trama en la clase extrema del mapa y en su extremo del ranking si todas las de ese indicador, nivel y año están con certeza en él; si no, aparte y con aviso. No entran en tramos, medias, diferencias ni filtros de «Buscar». La Ficha, el informe del barrio y la zona a medida dicen qué unidades acota la fuente y qué parte de la población reúnen las demás.
- Brechas de pobreza relativa: llevan signo si sus dos tasas empujan hacia el mismo lado; con dos cotas del mismo signo, «no calculable».
- 21 cotas que ya estaban publicadas (15 de densidad de población y 6 de renta relativa al municipio) se redondeaban hacia el lado contrario, por menos de media décima. Cambian en una décima.
- La fuente que va bajo el mapa, en su tabla, en la imagen que se guarda y en el ranking que se copia añade «agregado propio» cuando lo es. Hasta ahora solo lo decían la tarjeta y la nota del ranking, y una tabla copiada parecía toda del INE.
- Comprobador: regla E17, que cada «≤» o «≥» de un agregado propio nombre las unidades acotadas que lo justifican. El banco de regresión pasa a 109 vistas y `zona.mjs` compara también el signo.

### Superficie, densidad y agregados que faltaban
Revisión de todo lo que la página dejaba sin agregar. Entre todos los niveles hay 1.527.174 valores publicados donde había 1.417.373, sin contar elecciones: en barrios, de 47.457 a 68.261; en zonas de la capital, de 48.629 a 71.084; en zonas ERACIS, de 12.911 a 18.306; en zonas de servicios sociales, de 27.879 a 38.573; en distritos, de 228.684 a 251.470; en municipios, de 152.146 a 166.870. No falta ninguna cifra de las que había y no cambia ninguna, salvo 28 recuentos de viviendas alquiladas en el centro de servicios sociales Rambla Belén-Amatisteros, que pasan a enteros.

- Superficie y densidad: barrios, zonas de la capital y zonas ERACIS las tienen en todos los años, también la densidad de viviendas turísticas, salvo El Barranquete (Níjar): hasta el seccionado de 2022, ninguna sección tiene dentro de la zona la mayoría de su población. Son las de sus secciones enteras, que pueden incluir monte, puerto, rambla o suelo rústico, y la página lo advierte. Antes ponía «no procede».
- Años que faltaban: si una sección cruzaba el límite de un barrio o de una zona, la unidad quedaba sin dato ese año. Ahora la sección cuenta entera en la unidad donde vive la mayoría de su población, y la página dice qué parte de la población contada vive fuera y qué parte de la propia falta. Barrios con dato en el Padrón: de 22 a 38 de 38 en 2011, de 29 a 38 en 2016 y de 35 a 38 en 2022. Los cuatro centros de servicios sociales de la capital, que comparten secciones, se reparten las que tienen en común y dan también todos los años.
- Empleo y pensiones (IECA, EPABRA), que el IECA publica solo por sección y como tasas: llegan a distrito, municipio, provincia y todos los ámbitos propios, cada una ponderada por la población de su denominador. Son agregados del atlas, rotulados como tales.
- Llegan también a los ámbitos propios los umbrales de renta por sexo y sus cruces con la edad y la nacionalidad, la brecha de riesgo por sexo, el índice de nivel y trayectoria y el grado de urbanización.
- Segregación: el índice se da desde dos secciones (antes, cinco). Se mantiene el mínimo de 100 personas del grupo: con menos, la mitad de los índices por nacionalidad de 2025 no se distingue de un reparto al azar; con 100 o más, el 3 % (`scripts/atlas-agregados-pendientes/umbral_segregacion.py`).
- Población del Atlas de 2015 a 2019 en los ámbitos con algún municipio sin dato, si los demás reúnen al menos el 95 % de los habitantes.
- Elecciones: europeas de 2024 por sección y distrito (casan 469 de las 470 secciones con mesa; la que sobra se unió a otra y sus votos van con ella), y las 15 convocatorias completas en barrios, zonas de la capital, zonas de servicios sociales y arciprestazgos.
- Viviendas turísticas: el porcentaje sobre las viviendas, hasta febrero de 2023, en los ámbitos que reúnen municipios enteros, con las viviendas del Censo de 2011 por municipio (fuente nueva: INE, tabla 9mun04, con su enlace en el pie).
- Un ámbito de una sola sección toma el dato de su sección aunque el ponderador sea una cota: no hay nada que ponderar.
- Lo que sigue sin valor dice por qué: las secciones con dato no llegan al 95 % de la población porque el INE oculta o acota las demás, el indicador no se puede agregar (medianas, Gini, P80/P20), no describe esa unidad o ese año no hay con qué. El motivo sale en la leyenda del mapa, en su tabla y en la Ficha.
- Balanegra, de 2011 a 2015, pasa de «sin dato» a «no procede»: el Padrón la cuenta dentro de Berja.
- Zona a medida: aplica las mismas reglas y añade densidad, porcentajes del Censo y todos los años. Los 130 ámbitos que se pueden formar como zona dan sus 42.380 cifras publicadas. La tabla cabe en el móvil.
- Las tablas 66638 y 66640 del INE cruzan por país de nacimiento, no por nacionalidad, y EPABRA lleva su nombre oficial.

### Cadena y pruebas de esos agregados
- `construir/` regenera 1.562.556 celdas (antes, 1.479.780), todas iguales a `datos/`. Módulos nuevos: `epabra.py`, `grupos.py` y `urbanizacion.py`. `compendios.py` escribe además `datos/zona.json`, con lo que necesita la zona a medida.
- `pruebas/navegador/zona.mjs`, nueva: compara la zona a medida con los ámbitos publicados. Paso nuevo en `navegador.yml`.
- `scripts/atlas-agregados-pendientes/`, con lo que se ejecuta una sola vez.

### Fuentes del pie: plegadas, una por guion y con sus enlaces
- El pie de la página era un solo párrafo con 24 fuentes y seis enlaces. Ahora queda a la vista la mención del INE y, debajo, «Fuentes (clic para saber más)», plegado: al abrirlo hay un guion por fuente, en letra pequeña, con el mismo texto de antes y sus enlaces. Las tablas del INE van una a una, y cada número lleva a su tabla. Al imprimir, sale desplegado.
- 116 enlaces a 108 direcciones, abiertas y comprobadas una a una: 33 tablas del INE, las del Padrón de Almería de 2011 a 2022, las consultas del IECA, las normas en el BOJA y el BOE, los resultados electorales, SERPAVI y los planes locales de la ERACIS que están publicados.
- Entran tres fuentes que la página usa y el pie no citaba: el índice de precios del alquiler (IPVA), el Callejero del Censo Electoral y el Catálogo de Barrios Vulnerables de 2011.
- `datos/enlaces.json`, nuevo, guarda los enlaces y lo que tiene que decir cada página de destino. `herramientas/comprueba_enlaces.py`, nuevo, los abre y lo comprueba. `pruebas/navegador/fuentes.mjs`, nueva: que no falte ninguna fuente, que cada texto esté entero y que cada tabla tenga su enlace.

### Vigilancia de los lunes: enlaces, normas y ficheros del IECA
- `enlaces.yml`, flujo nuevo: cada lunes abre los enlaces de las fuentes del pie y, si alguno ya no lleva a su fuente, abre una incidencia con la lista. También se ejecuta en una *pull request* que toque el registro.
- La vigilancia de datos nuevos mira además si el BOJA publica una norma que pueda cambiar un ámbito (mapas de servicios sociales, de atención primaria y de comarcas, ERACIS, municipio nuevo en Almería) y si el IECA ofrece ya otra edición de los establecimientos geolocalizados o de la malla del grado de urbanización. Antes solo recordaba, al año de la carga, que tocaba mirar los establecimientos.
- El README explica la revisión de los lunes: lo claro que pasa todas las comprobaciones se publica con aviso al autor; lo demás espera su decisión.

### Metadatos
- Versión 1.5.1 en `CITATION.cff`, `.zenodo.json` y el JSON-LD de `index.html`.

## 1.5.0, 22 de diciembre de 2026

Página pública: versión del artefacto que publica esta entrada (su número va en el mensaje del commit). Recoge la auditoría 5: la cadena automática cubre 374 de los 461 indicadores de la página (antes, 180 de 440), entran el Padrón continuo por secciones de 2011 a 2022 y 21 indicadores del Censo de 2021, los barrios y las zonas ERACIS ganan años e indicadores y se corrigen los fallos que siguen. Entre todos los niveles hay 1.417.373 valores publicados donde había 958.439, sin contar elecciones: en barrios, de 21.965 a 47.457; en zonas ERACIS, de 6.512 a 12.911; en secciones, de 595.979 a 821.342.

### Segunda publicación, el mismo 22 de diciembre
- Nombre nuevo: el atlas pasa a llamarse «ATLAS ALMERÍA: Estadísticas interactivas por sección censal». Cambia en la cabecera (en español y en inglés), en la pestaña del navegador, en la cita, en las imágenes que se exportan, en la imagen para compartir y en los metadatos de `CITATION.cff`, `.zenodo.json` y `index.html`, que guardan «Almería por secciones» como nombre alternativo. No cambian el repositorio, su dirección ni el DOI, y las versiones 1.0.0 a 1.4.0 conservan su título.
- Tres tablas no cabían en su hueco porque un texto largo iba en una sola línea, y había que desplazarlas para leer las últimas columnas: la de la Ficha (en 17 de las 97 zonas ERACIS, barrios, zonas de la capital y arciprestazgos), la del informe de la sección y la de las zonas ERACIS en Vulnerabilidad. Ya pasaba en la 1.4.0. Ahora caben en escritorio, y la de la Ficha también en tableta. Ninguna cifra cambia.
- Zonas ERACIS: el control de población de seis zonas llevaba puntos donde van comas («88.7 %», «padrón municipal. enero de 2024»). Las cifras eran correctas.
- Imágenes exportadas: en pantallas estrechas, la dirección de la vista salía cortada por la derecha; ahora sigue en la línea siguiente.
- El banco de regresión comprueba que esas tablas caben en su hueco y pasa a 102 vistas.
- `actualiza-datos.yml`: si la cadena no terminaba, si quedaban datos pendientes o si iba a borrar lo publicado, el flujo seguía adelante y podía abrir una propuesta que decía que nada había cambiado; y si se pasaba de tiempo o fallaba al abrir la propuesta, no avisaba. No llegó a ocurrir: lo mostró la primera ejecución real, que terminó bien. Ahora solo propone cuando la cadena termina, y cualquier fallo abre una incidencia con su motivo.

### Dirección propia: atlasalmeria.es
- El atlas pasa a `https://atlasalmeria.es/`. La dirección cambia en los metadatos de la página, en `README.md`, `CITATION.cff` y `.zenodo.json`, y en los enlaces que la página da cuando se abre dentro de Claude («Imprimir o descargar» y «Copiar enlace»). `CNAME` la declara para GitHub Pages.
- Las zonas a medida y las unidades recientes se guardan en el navegador de cada visitante para cada dirección: las de la dirección anterior no pasan a la nueva.

### Nombre del repositorio: atlasalmeria.es
- El repositorio pasa de `jsprados/almeria-por-secciones` a `jsprados/atlasalmeria.es`. GitHub lleva los enlaces antiguos del repositorio al nombre nuevo.
- La dirección antigua de la página, `jsprados.github.io/almeria-por-secciones`, no entra en esa redirección de GitHub. Como la citan las versiones anteriores en Zenodo, la mantiene el repositorio `jsprados/jsprados.github.io`, que lleva a la misma vista en `atlasalmeria.es`.

### En la misma publicación que la dirección nueva
- Los ficheros que se descargan (tablas en CSV y mapa en JPG) empiezan por `atlas-almeria_`, con el nombre nuevo.
- Ranking: en ventanas de entre 861 y 1.004 píxeles de ancho (media pantalla de un monitor de 1.920, por ejemplo), la columna del valor se salía de la página hasta 50 píxeles y el nombre de las secciones se cortaba antes del número. Ya pasaba en la 1.4.0. Ahora mapa y ranking se reparten el ancho a partes iguales y el nombre baja a una segunda línea.
- El banco de regresión pasa a 104 vistas, dos de ellas a 960 píxeles, y comprueba que ninguna se sale de la página.

### Portada de entrada
- `https://atlasalmeria.es/`, sin ninguna vista en la dirección, abre una portada con el mapa de la provincia: la imagen de la vista previa, con el mapa aparte para que el texto se lea en el móvil, en español y en inglés, y con el mapa en sus dos versiones, para tema claro y para tema oscuro. El botón «Entrar en el atlas» y la propia imagen llevan a «Empieza aquí» con la provincia. Antes se entraba en esa pestaña con el municipio de Almería.
- Las direcciones que ya llevan su vista entran directamente en ella, como hasta ahora. Una dirección que no se puede leer (una unidad que ya no existe, por ejemplo) abre la Ficha de la provincia; antes, la del municipio de Almería.
- El mapa y las cifras de la portada salen de la propia página: los escribe `herramientas/compartir/genera_imagen.mjs`, el mismo programa que hace `compartir.png`, que no cambia.
- Con la provincia elegida, la cabecera repetía «Provincia de Almería» debajo del nombre. Y el aviso de un indicador sin dato provincial decía «los 469 secciones censales»: ahora, «las».
- `pruebas/navegador/portada.mjs`, nueva: a dónde llevan el botón y la imagen, el botón Atrás, los enlaces directos, el idioma, el tema, trece tamaños de ventana, la accesibilidad (axe) y que las cifras y el mapa de la portada son los de los datos publicados.

### Correcciones
- Superficie y densidad de 2024 y 2026: se calculaban sobre contornos ya simplificados, con un error de hasta el 8,6 % en una sección (04003 01 001) y de más del 1 % en 96 de las 469. Ahora salen de los polígonos del INE sin simplificar. Cambian 2.719 densidades (`den`, `cden`) y, con ellas, la densidad de viviendas turísticas.
- Zonas ERACIS en la Ficha: el porcentaje de población bajo el 60 % de la mediana (`r60`) salía «sin dato» en las siete zonas que lo tienen en 2024.
- Zonas ERACIS en los mapas: cinco indicadores (`rrh`, `cidn`, `cida`, `cidmn`, `cidam`) tenían 137 valores calculados que la página no ofrecía.
- Extremos garantizados por cota: `datos/extremos.json` registraba 381 combinaciones de indicador, nivel y año de las 587 que hay.
- Viviendas turísticas: provincia y municipios llevan el dato que publica el INE (tablas 39363 y 39366) en vez de la suma de sus secciones, y con él el porcentaje sobre el total de viviendas, que la página decía que no se publicaba. Los recuentos coinciden en los 103 municipios. La densidad deja de darse en barrios y zonas de la capital, donde la superficie no describe la unidad.
- Alquiler: la página decía que la fuente eran depósitos de fianzas e IRPF; son el IRPF y el Catastro.
- Vivienda por distrito: la tarjeta decía «Suma de secciones», pero es el valor de la consulta del INE para el distrito, y la ayuda «?» describía el Censo Anual en vez del Censo de 2021. Las cifras eran correctas.
- La sigla ERACIS salía en minúsculas en los títulos de los mapas y de las tablas.
- Evolución: con un paso de 2,5 o de 0,25 el eje redondeaba sus marcas, y 22,5 % se leía 23 %.
- Informes de barrio y de sección: el cambio de la población, de los extranjeros y de los mayores de 65 años se medía desde 2025, aunque el Censo tiene dato desde 2021. Ahora parte del primer año con dato de la misma fuente.
- Cobertura de los agregados propios: en 433 casos de diez indicadores de renta y demografía, la nota «sin …» no nombraba algún municipio que queda fuera porque su población es una cota. El porcentaje cubierto ya era correcto. La cadena compara ahora también la cobertura declarada.

### Datos
- Padrón continuo del INE por secciones censales, de 2011 a 2022 (fuente nueva): 29 indicadores que la página ya tenía con el Atlas o el Censo (población y densidad, edades, nacionalidad, país y lugar de nacimiento y segregación) ganan esa serie en todos los niveles, barrios y zonas ERACIS incluidos: 224.474 valores, 118.242 de ellos en secciones. Cada año se casa con su seccionado: todas las secciones hasta 2021 y 458 de 459 en 2022. Los 22 recuentos de los que salen, sumados por municipios, son los que publica el INE en sus tablas municipales (27.346 de 27.346). No se encadena con el Censo: Método da la distancia entre las dos fuentes en 2021, el año que comparten con las mismas secciones (0,19 % de la población de la provincia; 1,1 % de mediana por sección).
- Pirámide de población y nacionalidades extranjeras de 2011 a 2020 en el bloque Población, con el Padrón, para secciones, barrios, zonas ERACIS y los demás ámbitos (antes, solo desde 2021: con un año anterior la página enseñaba la pirámide de 2026). Los 77.625 recuentos por edad, sexo y nacionalidad de los municipios y la provincia son los que publica el INE.
- Censo de 2021, 21 indicadores nuevos de una consulta a medida del INE, en la pestaña nueva «Hogares y residencia», en «Estudios y actividad» y en «Vivienda»: tamaño y tipo de hogar, estado civil, municipio de residencia diez años y un año antes, empleo temporal, lugar de trabajo, y superficie, tipo de edificio y año de construcción de las viviendas. Llegan a entre 279 y 462 de las 463 secciones y, sumados, a entre 13 y 33 barrios y entre 4 y 8 zonas ERACIS: el INE suprime las unidades pequeñas y redondea al azar cada celda a un múltiplo de 3. Salvo ese redondeo, la población, los ocupados, el estado civil, la residencia un año antes y el lugar de trabajo son los de las tablas anuales del INE. No se publican las mudanzas dentro del municipio: dan una por cada cuatro personas en España en un solo año.
- Seccionados de 2012 a 2015 en `geo/`, para dibujar esos años con sus propios contornos.
- Alquiler de vivienda de 2011 a 2024 (antes, de 2022 a 2024), de la base de datos SERPAVI del Ministerio de Vivienda; municipios y provincia, con todos los años (antes, solo 2024). El número de inmuebles alquilados se suma a barrios, zonas ERACIS y los demás ámbitos. Los 17.184 valores que ya se publicaban no cambian.
- Viviendas turísticas: 13 ediciones, de agosto de 2020 a mayo de 2026 (antes, 6), dibujadas con su seccionado, y porcentaje sobre las viviendas en los barrios y zonas en que se puede calcular.
- Ámbitos propios que parten un municipio: cada año se forman con las secciones de su seccionado que componen el mismo territorio, aunque hayan cambiado de código. Barrios que se pueden calcular: de 22 a 29 de 38 en 2016 y de 29 a 35 en 2022; cuando una sección cruza el límite, la unidad sigue como «no procede», con su motivo.
- Nacionalidad por país del Padrón (IECA, SIMA): de 2011 a 2020 (antes, de 2016 a 2020). En cada sección, los países suman el total, y la población y la nacionalidad española son las que publica el INE.
- Llegan a barrio, zona de la capital, zona ERACIS y demás ámbitos propios esas 26 nacionalidades (las del Censo ya llegaban) y los índices de segregación por país; los cocientes de localización, a barrio, zona de la capital y zona ERACIS.
- Elecciones: 141 resultados más en ámbitos propios, con el seccionado de cada convocatoria.
- Nombre de lugar de 122 secciones de 23 municipios (antes, 26): la entidad singular con más tramos de calle en la sección, según el callejero del INE.

### Automatización
- `construir/` regenera con una orden 407 series de 374 de los 461 indicadores (antes, 183 series de 180): se añaden los demás bloques del Censo Anual, el índice de precios del alquiler, las densidades, el índice de trayectoria, los alquileres, las viviendas turísticas, el Padrón y los datos del IECA. Resultado sobre esta versión: 1.479.780 de 1.479.780 valores iguales.
- Entran en la cadena el empleo y las pensiones (EPABRA) y la nacionalidad por país (SIMA) del IECA, 119 indicadores que había que actualizar a mano: cada año llega como una consulta con otro número, que ahora se busca en el índice de la actividad. Rehechos desde las consultas originales todos los años publicados, no cambia ningún valor; solo las notas de algunos topes pierden un residuo decimal («65.5059999999999» por 65.506). Los 104 ficheros de nacionalidad por país pasan de 29,6 a 10,8 MB, porque ya no repiten la dirección de cada petición.
- Un año o una edición nuevos entran solos si los traen todas sus tablas y sus códigos casan uno a uno con el mapa. Si no, se quedan fuera y una incidencia dice qué falta. Nada se borra sin intervención.
- Si GitHub no deja que el flujo abra la *pull request*, los cambios quedan en una rama y en una incidencia, una sola vez, y la siguiente ejecución con permiso la abre desde esa rama. Los cambios de una propuesta que se cerró sin fusionar no se repiten.
- Las consultas del IECA de años anteriores se repasan por turnos de cuatro semanas, porque su servidor las atiende de una en una y todas juntas rondan las dos horas.
- La vigilancia semanal busca también tablas por sección que el INE o el IECA añadan a su catálogo, los años nuevos del IECA, el seccionado y el callejero del año siguiente, la base de alquileres del Ministerio y las fuentes que llevan un año sin revisar.
- `actualiza-datos.yml` rehace además los ámbitos propios de las fuentes que se cargaron una sola vez, `ficha.json`, `extremos.json` y el manifiesto.

### Página
- Evolución dibuja hasta tres líneas, una por fuente (Atlas, Censo y Padrón), sin unirlas, y bajo el selector de año se dice qué años da cada una. El recorrido guiado sobre los municipios del interior incorpora la serie del Padrón de Bacares.
- Método: apartados nuevos o rehechos sobre el Padrón, pertenencia anual, superficies, viviendas turísticas, alquiler y nombres de lugar; las fuentes citan IECA, SERPAVI e IPVA; un enlace interno abre el apartado al que lleva aunque esté plegado.
- Informe de zona ERACIS en la Ficha, con los mismos datos que el de los barrios. El de sección dice a qué barrio y a qué zona pertenece.
- La superficie se escribe con coma decimal.

### Repositorio y pruebas
- Prueba nueva `pruebas/navegador/niveles.mjs`: cada indicador se ofrece en todos los niveles para los que hay valores. El banco de regresión pasa de 73 a 100 vistas, comprueba el año y la fuente de la pirámide de población, y la pasada de accesibilidad incluye el informe de una zona ERACIS.
- Comprobador: E14 a E16 (sumas de secciones, compendios y ámbitos propios al día) y aviso A06 (ficheros que ya no salen de su script).
- `scripts/atlas-p14/glosario_fuente.py` vuelve a escribir el glosario publicado: le faltaban tres correcciones y el término del índice de precios del alquiler.
- La cadena se ejecuta una vez por envío en las ramas con pull request (antes, dos a la vez, que se estorbaban al descargar). Las acciones de GitHub pasan a sus versiones sobre Node 24.
- README, `construir/LEEME.md`, `scripts/LEEME.md` y `herramientas/vigilancia/SERVIDORES.md`, al día; créditos del INE según su aviso legal.
- Versión 1.5.0 en `CITATION.cff`, `.zenodo.json` y el JSON-LD de `index.html`.

## 1.4.0, 21 de diciembre de 2026

Página pública: versión del artefacto que publica esta entrada (su número va en el mensaje del commit). Recoge las PR 37 y 38, publicadas después de la 1.3.0 (commit 40176c7), y la herramienta «Buscar la sección de una calle».

### Página
- Buscar la sección de una calle: bajo el buscador de unidades, un panel pide municipio, vía y número y da la sección (o las secciones) del tramo de numeración que lo contiene, con su entidad singular, su núcleo y su código postal, y un botón que abre la sección en la página. Sin número, da todas las secciones que cruza la vía; con «s/n», los tramos sin numeración. Si el número cae en tramos de dos secciones que el INE separa por la letra del portal, da las dos y no elige. La búsqueda se hace en el navegador y `datos/callejero.json` (1,8 MB) se carga solo al abrir el panel. Método: apartado «Buscar por calle».

### Datos
- `datos/callejero.json`: Callejero del Censo Electoral del INE, fichero nacional de enero de 2026 (referencia 31-12-2025, `caj_esp_012026.zip`), provincia 04: 103 municipios, 18.794 vías con tramos y 34.690 tramos. Casado con el seccionado de 2026: 469 de 469 secciones. El callejero de julio de 2026 trae tres secciones nuevas (04013 06 044, 04013 08 011 y 04902 01 052, 74 tramos), del seccionado de 2027, y no se usa. Lo genera `scripts/atlas-callejero/genera_callejero.py`, que falla si un tramo numerado no tiene la paridad de su tipo de numeración, si el número inferior supera al superior, si una vía de TRAM falta en VIAS o si alguna sección no casa con `geo/seccion_2026.json`. Control: los 34.690 tramos del fichero del INE están en el JSON, uno a uno.
- Auditoría 4, fases 1 y 2 (PR 38): actualización automática de `datos/` (cadena del ADRH y del Censo, vigilancia semanal de fuentes y `actualiza-datos.yml`); ERACIS en los 187 indicadores que llegan a barrio y corrección de u5, u75 y u10 en ERACIS (ponían «sin dato» donde toca «no procede»); elecciones en todos los ámbitos propios; Índice de Precios de Vivienda en Alquiler del INE (tablas 59058, 59060 y 59061).
- Nivel ERACIS (PR 37): las 11 zonas desfavorecidas de Almería reconstruidas por secciones.

### Pruebas
- `pruebas/navegador/calle.mjs`: 120 direcciones de una muestra fija dan la sección de su tramo; una vía de varias secciones las da todas sin número; «s/n» da su sección; el botón abre la sección; Escape cierra el panel y devuelve el foco; axe-core sin fallos con el panel y sus resultados; sin errores de consola ni peticiones fuera del sitio. Paso nuevo en `.github/workflows/navegador.yml`.
- El comprobador del repositorio cuenta `datos/callejero.json` como fichero auxiliar.
- Versión 1.4.0 en `CITATION.cff`, `.zenodo.json` y el JSON-LD de `index.html`.

## 1.3.0, 19 de diciembre de 2026

Página pública: versión del artefacto 1797654693-b56f (commit de esta entrada). Recoge las PR 18 y 20 a 34, publicadas después de la 1.2.0 (commit 70eedc1, que aún no tiene etiqueta). Incluye también la PR 36 (población del Atlas frente al Censo). Las PR 15, 16, 17, 19, 24, 31 y 32 siguen abiertas y no entran.

### Datos
- Vivienda (P08 del plan de mejora): bloque nuevo con el Censo de Población y Viviendas 2021 por sección (INE, consulta de tablas a medida): porcentaje de viviendas no principales y régimen de tenencia de las principales (propiedad, alquiler, otra forma), en `datos/censo_viv21.json`. Casado con el seccionado de 2021: 463 de 463 secciones. Con menos de 100 viviendas principales no se calcula el porcentaje (11 secciones), porque la consulta redondea al azar a múltiplos de 3 (PR 21).
- Vulnerabilidad (P09 del plan de mejora): capa histórica del Catálogo de Barrios Vulnerables 2011 y de Barrios de Inmigración 2011 del Ministerio de Vivienda y Agenda Urbana, en `geo/bbvv_2011.json`: 14 áreas vulnerables (77 secciones) y 20 de inmigración (69 secciones) de Almería, Roquetas de Mar y El Ejido, como unión de sus secciones del seccionado de 2011, con un mapa y una tabla propios. No se pasa a las secciones actuales (PR 22).
- Zonas desfavorecidas de la ERACIS (P10 del plan de mejora): registro `datos/agrupaciones_desactivadas.json` con las 11 zonas de Almería (Orden de 15 de noviembre de 2023) y sus planes locales. La división territorial aparece desactivada con su motivo, porque solo el plan de Roquetas de Mar lista secciones (PR 23).
- Series robustas por sección (P07 del plan de mejora): `datos/cambios_seccionado.json` se rehace con los seccionados del INE de 2014 a 2026 sin simplificar (antes, los simplificados de la página, sin 2015 ni 2025) y cuatro clases por año: igual, cambio, nueva y suprimida. Criterio: 1 menos el índice de Jaccard de superficies (EPSG:25830) menor que 1e-5, umbral situado en el hueco entre redondeo y retoques reales. Series robustas: 322 de 469 secciones y 119 de 143 distritos. Tablas `datos-abiertos/series_seccionado.csv` y `datos-abiertos/equivalencias_seccionado.csv`.

### Página
- Población del Atlas frente al Censo: Método («Fuentes») comparaba el Atlas de 2024 con el Censo a 1 de enero de 2024. Según la metodología del INE (ADRH, apartados 2.1 y 2.3), la población del Atlas del año t es la residente en viviendas familiares a 1 de enero de t+1, sin establecimientos colectivos, enlazada con la renta del año t (desde la edición de 2023, del Censo Anual; antes, del Fichero Precensal). Ahora compara el Atlas de 2024 (757.644) con el Censo a 1 de enero de 2025 (770.554) y da la diferencia, 12.910 personas (1,7 %), como población que el Atlas no cuenta. Las notas de los ocho indicadores demográficos del Atlas, «Casado de códigos» y el glosario (Atlas, Seccionado) lo dicen. Ninguna cifra cambia. Control: `scripts/atlas-desfase-censo/control_poblacion_atlas_censo.py`; con t+1, de 2022 a 2024 ningún municipio y en 2023 y 2024 ninguna sección tiene más población en el Atlas que en el Censo.
- Imagen para compartir (P21 del plan de mejora): `compartir.png`, de 1.200 × 630 px, con el mapa de la renta neta media por persona de 2024 por sección (INE, tabla 30842, quintiles del año, cortes leídos de la leyenda de la página) y la mención «Seccionado cedido por el Instituto Nacional de Estadística». `index.html` la declara como `og:image` (con su tamaño y su texto alternativo) y pasa la tarjeta de Twitter/X a `summary_large_image`; la misma imagen es la miniatura del enlace de la versión en Claude (`artifact-thumbnail`). La genera `herramientas/compartir/genera_imagen.mjs`, que falla si la leyenda no suma 469 unidades o no cita la tabla 30842.
- Recorridos guiados (P19 del plan de mejora): la portada «Empieza aquí» tiene una caja «Recorridos guiados» con tres recorridos plegados de seis o siete pasos (renta y desigualdad, del Poniente a la capital; envejecimiento de los municipios del interior, entendido como las cuatro comarcas sin municipios costeros; alquiler y vivienda turística en la costa). Cada paso abre una vista enlazada (bloque, indicador, unidad, año y, si hace falta, el ámbito del ranking) con una frase que describe lo que muestra, con su año y su tabla, sin inferencias causales ni sobre personas. Un paso cuya vista deja de existir no se ofrece. Versión inglesa con los mismos enlaces. Prueba nueva: `pruebas/navegador/recorridos.mjs`, que abre los 19 pasos y comprueba que cada cifra de la frase sale en la vista o, si es calculada (razones, recuentos), que se obtiene igual desde `datos/`; si un dato cambia, falla.
- Evolución: con un solo seccionado, la nota de serie robusta dice «en el seccionado de 2021» en vez de «en los seccionados de 2021 a 2021».
- Versión mínima en inglés (P17 del plan de mejora): selector ES/EN en la cabecera, `?lang=en` o el sufijo `~lang=en` de la dirección, que la página añade para que una vista compartida se abra en inglés también dentro del visor de Claude. Traduce los títulos de los grupos y de los bloques, la portada «Empieza aquí» (con las mismas vistas enlazadas), un resumen de Método en inglés con enlaces a los apartados españoles y la forma de citar (APA, con el título original y su traducción entre corchetes). Los indicadores citados en inglés conservan entre paréntesis su nombre oficial en la tabla de origen; los datos, los nombres de lugar y el resto de la página siguen en español, y así se avisa. El documento sigue declarado en español y cada texto traducido lleva `lang="en"`. En español la página no cambia: banco P05, 69 de 69 casos sin diferencias. Prueba nueva: `pruebas/navegador/idioma.mjs`, con axe en la portada y en Método en inglés.
- Tabla accesible y Buscar compacto (P16 del plan de mejora). Bajo la leyenda de cada mapa, «Ver como tabla» abre la tabla de las unidades dibujadas (unidad, código, valor, estado y tramo del mapa), ordenable por cualquier columna, con la leyenda en texto, el método de clasificación, la fuente y «Copiar tabla»: es la alternativa textual del mapa (WCAG 1.1.1). Al ordenar por valor, las cotas que pasan la comprobación de extremos van en su extremo y las demás cotas, los ocultos y los que no tienen dato, al final. Buscar pone los filtros en una columna fija y el resultado al lado, en un cuadro desplazable con la cabecera fija, y cambia los límites mínimo y máximo por un constructor de condiciones «indicador, operador, valor» (al menos, como mucho, más de, menos de, igual a, entre) que se combinan con «todas» o «alguna»; los límites por comarca, municipio y demás divisiones se pliegan. Cada condición se cumple, no se cumple o no se puede evaluar: solo cuentan los valores publicados y las unidades que quedan sin decidir se cuentan aparte. Alto de Buscar a 1.280 × 900 px con los 103 municipios: de 7.250 a 1.769 px; con las 469 secciones, de 27.380 a 1.769 px (`pruebas/navegador/mide_buscar.mjs`). Prueba nueva: `pruebas/navegador/tabla.mjs`; axe pasa también con la tabla abierta y con tres condiciones aplicadas.
- Comparar dos unidades cualesquiera (P15 del plan de mejora): la Ficha tiene una caja «Comparar con otra unidad» que pone en columnas paralelas la unidad elegida y otra de cualquier nivel (por ejemplo, una sección de Roquetas de Mar y el municipio de Níjar), con los nueve indicadores titulares. Para cada indicador se toma el último periodo que las dos tienen en la misma tabla. Solo se restan valores publicados: con una cota o un valor oculto se dice cuál de las dos lo tiene y no se resta. Para la población se da el peso de cada una en la provincia y, si una contiene a la otra, su parte. La unidad comparada es la misma que la Evolución dibuja en morado y viaja en la dirección (`~v=código`). Banco de regresión: 7 casos nuevos (69) y una comprobación que falla si el comparador resta una cota o un valor no publicado o da una diferencia de un recuento; axe pasa también por la Ficha con el comparador abierto. La tabla del informe de sección, desplazable, se puede recorrer con el teclado (fallo de axe `scrollable-region-focusable` que aparecía al pasar por una sección).
- Cabecera: el «?» de los sellos «Atlas» y «Censo» de la población ya no baja solo a otra línea entre 930 y 1.320 px de ancho.
- Ayuda «?» donde aparece cada término (P14 del plan de mejora): glosario único en `datos/glosario.json` (57 términos; los 23 que ya tenía Método, con el mismo texto, y 42 nuevos, de los textos de método de la página y de la metodología del Atlas del INE). Botón «?» junto al indicador del mapa y a cada indicador de la Ficha, a cada sello de fuente (cabecera, selector de año, tarjetas y Ficha) y a cada estado de la leyenda (cota o tope, oculto, sin dato, no calculable, no procede, agregado sin cobertura) y a la base pequeña. Abre una definición de dos líneas con enlace al término en el Glosario de Método; se usa con el teclado (Intro, Escape, tabulador) y el lector de pantalla lo anuncia como diálogo con su título. Los 438 indicadores tienen término. Método genera su Glosario desde el mismo fichero; las exportaciones (imagen del mapa, CSV) no llevan el «?». Prueba nueva: `pruebas/navegador/ayuda.mjs`.
- Cabecera compacta (P13 del plan de mejora): el título va en una línea y el subtítulo, plegado tras «Qué contiene y de qué fuentes»; en la información básica, las unidades a las que pertenece y las notas de la unidad se pliegan tras un resumen con su número; las tarjetas de comparación muestran la unidad, los dos ámbitos que la contienen y la provincia, y las demás tras «Ver N ámbitos más», también en pantallas anchas (antes, solo por debajo de 700 px). Por debajo de 900 px la información básica es una rejilla sin desplazamiento horizontal. A 1.366 × 900, la cabecera pasa de 114 a 64 px, la información básica de 359 a 111 px y el mapa sube entre 268 y 687 px según el bloque (`pruebas/navegador/mide_cabecera.mjs`). A 390 px, la tira deja de medir 875 px de ancho.
- Navegación (P12 del plan de mejora): las 20 pestañas se agrupan en un menú de dos niveles (Inicio; Población y hogares; Renta y desigualdad; Trabajo y economía; Vivienda y territorio; Elecciones; Herramientas). Nueva portada «Empieza aquí» antes de la Ficha, con tres recorridos (investigar, enseñar y curiosear) que abren vistas concretas. Sin dirección se abre la portada; las claves de las pestañas no cambian y las direcciones antiguas abren la misma vista (banco P05: 62 de 62 casos sin diferencias). `pruebas/navegador/accesibilidad.mjs` recorre los grupos para pasar axe por todas las pestañas.
- Evolución: la serie de una sección o un distrito se rotula «serie robusta» o «cruza un cambio de contorno»; el tramo que cruza el cambio se dibuja discontinuo. Un año anterior a 2026 que se dibuja con el seccionado de 2026 se compara con el de 2025, con el que casa. Método: apartado «Series robustas» en Casado de códigos.
- Pruebas en navegador (P05 del plan de mejora): banco de regresión y pasada de axe-core (WCAG 2.0, 2.1 y 2.2, A y AA) en cada cambio, en `pruebas/navegador/` y `.github/workflows/navegador.yml`. Zona a medida corrige dos fallos de accesibilidad (`aria-prohibited-attr` y `scrollable-region-focusable`) (PR 18).
- Versión 1.3.0 en `CITATION.cff`, `.zenodo.json` y el JSON-LD de `index.html`.

## 1.2.0, 18 de diciembre de 2026

Página pública: versión del artefacto 1797408030-c905 (commit f9c7c40). Recoge las PR 11 a 13, publicadas después de la etiqueta v1.1.0 (commit 037ea3f).

### Corrección de datos
- Empleo y pensiones (IECA, EPABRA): la regla de topes se corrige. Si el mínimo andaluz es 0 y lo comparten menos de 15 secciones, el tope inferior es el menor valor positivo que comparten 15 o más. **39 celdas de 2016 a 2024 pasan de dato a cota inferior** (indicadores ianc, idld, ipld e ifes) y salen de tramos, medias y rankings. Página 1797404914-a532 (PR 12).

### Datos
- EPABRA 2025 por sección: 15 indicadores de empleo y pensiones con el año 2025 (IECA, consultas BADEA 128003 a 128006, 1 de enero de 2025), casados con el seccionado de 2025 del INE (469 de 469 secciones); 22 celdas de 2025 son cota inferior. Página 1797404914-a532 (PR 12).

### Página
- Informe de sección en la Ficha: valores publicados de la sección, su distrito, su municipio y la provincia, puesto en el municipio y en la provincia y cambio entre años con valor publicado. Página 1797319626-86d5 (PR 11).
- Dentro del visor de artefactos, «Imprimir o descargar» abre la misma vista en GitHub Pages; «Ver como imagen» en el mapa y en los gráficos. Página 1797319626-86d5 (PR 11).
- Barra de pestañas en varias líneas desde 700 px de ancho. Página 1797408030-c905 (PR 13).

### Licencia
- Datos, geometría, textos y documentación pasan a CC BY-SA 4.0 Internacional (`LICENSE`), que cubre los derechos *sui generis* sobre bases de datos. Las versiones 1.0.0 y 1.1.0 conservan CC BY-SA 3.0. El código sigue con MIT (`LICENSE-CODIGO`, ahora con el texto MIT sin añadidos para que GitHub lo reconozca).

### Repositorio
- Versión 1.2.0 en `CITATION.cff`, `.zenodo.json` y el JSON-LD de `index.html`; el comprobador falla (E13) si esas versiones y la última entrada de este registro no coinciden.

## 1.1.0, 15 de diciembre de 2026

### Datos
- Provincia con el valor que publica el INE (tablas 53688, 53689, 53690 y 53776) en Gini, P80/P20, rentas media y mediana, indicadores demográficos y umbrales fijos; población extranjera y densidad de la provincia, derivadas de esos valores. El agregado propio anterior queda en la procedencia de cada fichero.
- Umbrales fijos por sexo (5.000, 7.500 y 10.000 €) por sección, distrito, municipio y provincia (tablas 30844 y 53690).
- Índice propio de nivel y trayectoria por sección, en el bloque Trayectoria.

### Página
- Informe de barrio en la Ficha de cada barrio de la capital.
- Marca en el gráfico de evolución del año en que una sección o un distrito cambia de contorno.
- Descarga del mapa en JPG y de las tablas en CSV; botones de copiar enlace e imprimir; impresión sin cortes.
- Tarjetas de ámbito plegadas en el móvil.
- Leaflet y la tipografía, alojados en el repositorio; icono y metadatos para buscadores.
- Corrección del rótulo del eje en el gráfico de evolución.

### Licencia
- El código pasa a licencia MIT (`LICENSE-CODIGO`); datos y textos siguen con CC BY-SA 3.0.

### Publicadas en la página antes de la etiqueta v1.1.0 (commit 037ea3f)
- Cruces por edad y nacionalidad en 27 paquetes y, dentro del visor de artefactos, sin impresión ni descargas. Página 1797300668-f220 (PR 9).
- Trayectoria sin cotas en posiciones y medias, con rótulos de posición; el informe de barrio explica por qué falta un valor; README cita las tablas 69108 y 70022 a 70024. Página 1797302349-ac23 (PR 10).

## 1.0.0, 14 de diciembre de 2026
- Primera versión publicada.
