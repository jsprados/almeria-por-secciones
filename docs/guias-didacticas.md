# Almería por secciones: guías didácticas

Versión del 19 de diciembre de 2026, comprobada sobre la versión 1797647731-c6fe del atlas (commit ede98f9).

## Presentación

Tres guías para usar el atlas en clase: Secundaria y Bachillerato (Geografía), grado (Sociología, Trabajo Social, Geografía) y máster o metodología. Cada una tiene objetivos, de cinco a seis actividades con enlace a una vista concreta, preguntas, soluciones y criterios de evaluación.

Cifras comprobadas el 19 de diciembre de 2026 en la versión publicada del atlas (versión del artefacto 1797647731-c6fe, idéntica a la rama main del repositorio, commit ede98f9), abriendo cada vista en el navegador y leyendo su frase de resumen, su leyenda y su ranking. Las pocas cifras que la página no muestra directamente (las correlaciones de la guía C y algunos cocientes) se calcularon con los mismos ficheros que lee la página y así se indica.

- **Enlaces.** Llevan a la copia del atlas en GitHub Pages, que es la que da el botón «Enlace» de la propia página. La dirección de cada vista sigue el patrón `#bloque-indicador-nivel-código-año`: se puede cambiar el código o el año a mano.
- **Euros corrientes.** Las rentas del Atlas de distribución de renta de los hogares (ADRH) no descuentan la inflación.
- **Áreas, no personas.** Los datos describen secciones, distritos y municipios. Ninguna actividad permite afirmar nada de una persona concreta, ni califica barrios.
- **Secreto estadístico.** Cuando el INE no publica un valor o publica solo un tope, la página lo dice y lo dibuja aparte. No se estima nunca.

## Guía A. Secundaria y Bachillerato, Geografía: leer un mapa de coropletas y comparar municipios

**Objetivos.** Leer la leyenda de un mapa temático (qué mide, de qué fuente y año, cómo se forman los tramos); situar un municipio en un ranking y entender el efecto del tamaño de la población; distinguir un recuento de una tasa o una densidad; comparar años con la misma escala.

**Duración orientativa.** Dos sesiones de 50 minutos, en parejas.

### A1. Leer la leyenda

[Abrir la vista: renta neta media por persona, municipios, 2024](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-municipio-04013-2024)

1. ¿Qué indicador muestra el mapa, de qué tabla sale y de qué año es?
2. ¿Cuántos tramos de color hay y cómo se han formado?
3. ¿Cuántos municipios están dibujados y cuántos tienen valor? ¿Por qué uno no tiene color?

**Solución.** Renta neta media por persona, ADRH del INE, tabla 30842, año 2024. Cinco tramos por quintiles del año, de 9.650 € a 16.437 €, con 20, 20, 21, 20 y 21 municipios. Hay 103 municipios dibujados y 102 con valor (99,0 %): Benitagla aparece como «Oculto por secreto estadístico», porque el INE no publica su dato.

### A2. El ranking y el tamaño de los municipios

[Abrir la vista: el mismo ranking, sin filtro](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-municipio-04013-2024) · [con el filtro de 5.000 habitantes o más](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-municipio-04013-2024~r=provincia.5000)

1. ¿Qué tienen en común los diez municipios de renta más alta? Fíjate en la columna de habitantes y en el asterisco.
2. ¿Qué puesto ocupa Almería capital sin filtro y con el filtro de 5.000 habitantes o más?
3. ¿Por qué conviene mirar los dos rankings?

**Solución.** Los diez primeros tienen menos de 500 habitantes y llevan asterisco, «base pequeña»: Olula de Castro encabeza con 16.437 € y 175 habitantes. Almería capital ocupa el puesto 14 de 102; con el filtro queda primera de 21 municipios, y La Mojonera es la última (9.650 €). En una población pequeña, pocos hogares mueven mucho la media, y la página avisa de que ese valor puede cambiar mucho de un año a otro.

### A3. Comparar un municipio con las unidades que lo contienen

[Abrir la vista](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-municipio-04013-2024): bloque de comparación sobre el mapa.

1. ¿Cuánto más alta es la renta por persona de Almería capital que la de su comarca y la de la provincia?
2. ¿Qué quiere decir que el valor de la comarca sea un «agregado propio»?

**Solución.** Almería capital, 14.136 €; comarca de Almería, 13.347 € (+5,9 %); provincia, 12.244 € (+15,5 %). El INE no publica comarcas: el atlas calcula ese valor como media de sus municipios ponderada por la población del mismo año. El de la provincia sí lo publica el INE.

### A4. Población o densidad

[Abrir la vista: población](https://jsprados.github.io/almeria-por-secciones/#poblacion-pob-municipio-04013-2024) · [densidad](https://jsprados.github.io/almeria-por-secciones/#poblacion-den-municipio-04013-2024)

1. Con el indicador Población, ¿qué muestra el mapa? Lee la nota bajo el título.
2. ¿Qué puesto ocupa Almería capital por población y por densidad? ¿Qué municipios le adelantan en densidad?
3. ¿Por qué un mapa de colores no debe pintar el número de habitantes?

**Solución.** La página avisa: «Un recuento absoluto no se pinta en coropleta: el mapa muestra la densidad». Almería capital tiene 202.045 habitantes (2024, tabla 30850), el 26,7 % de la provincia y el puesto 1. En densidad, 682,0 hab./km², ocupa el puesto 4 de 103, tras Roquetas de Mar, Garrucha y Huércal de Almería. Un municipio grande en superficie destacaría aunque estuviera poco poblado: la densidad compara a todos con la misma vara.

### A5. Interior y costa: el envejecimiento

[Abrir la vista: población de 65 y más años, municipios, 2026](https://jsprados.github.io/almeria-por-secciones/#poblacion-cm65-municipio-04019-2026)

1. ¿Dónde se concentran los porcentajes más altos de 65 y más años? Describe el patrón del mapa.
2. Busca en la ficha de comparación el valor de la comarca de Los Vélez y el del Poniente Almeriense (cambia la unidad en la barra superior).

**Solución.** Censo Anual de Población, tabla 69109, a 1 de enero de 2026. El primer municipio es Bacares, con 46,4 % (provincia, 16,7 %). Los valores altos se reparten por el interior: Los Vélez 26,6 %, Filabres-Tabernas 26,4 %, Alpujarra Almeriense 26,1 %, Valle del Almanzora 25,8 %; el Poniente Almeriense tiene 12,4 % y el municipio más bajo es Huércal de Almería (8,7 %). Los valores de comarca son agregados propios: suma de personas de sus municipios.

### A6. Comparar dos años con la misma escala

[Abrir 2015](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-municipio-04013-2015) · [Abrir 2024](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-municipio-04013-2024). En los dos, elige en «Tramos» la opción «Tramos fijos 2015-2024, para comparar años».

1. ¿Cuántos municipios caen en el tramo más bajo en 2015 y cuántos en el más alto en 2024?
2. ¿Por qué no sirven los quintiles de cada año para comparar?
3. ¿Significa eso que la población puede comprar un 52 % más?

**Solución.** Con tramos fijos, en 2015 hay 64 municipios en el tramo más bajo (5.438 € a menos de 8.295 €); en 2024 hay 73 en el más alto (11.499 € a 16.437 €). Los quintiles de cada año siempre reparten los municipios en cinco grupos parecidos, así que el mapa parecería igual aunque todos hubieran subido. La renta de la provincia pasa de 8.029 € a 12.244 € (+52,5 %), pero en euros corrientes: no descuenta la subida de los precios.

### Criterios de evaluación de la guía A

| Criterio | Logrado | En proceso |
| --- | --- | --- |
| Lectura de la leyenda | Cita indicador, tabla, año, método de tramos y unidades sin valor | Describe colores sin fuente ni año |
| Ranking | Relaciona el puesto con el tamaño de la población | Da el puesto sin interpretarlo |
| Recuento y densidad | Explica por qué el mapa usa densidad | Confunde población con densidad |
| Comparación temporal | Usa tramos fijos y advierte de los euros corrientes | Compara colores de quintiles de años distintos |
| Lenguaje | Habla de municipios y áreas | Atribuye rasgos a las personas que viven allí |

## Guía B. Grado en Sociología, Trabajo Social o Geografía: desigualdad de renta, nivel territorial y secreto estadístico

**Objetivos.** Medir cuánto cambia la desigualdad territorial al bajar del municipio a la sección; distinguir la desigualdad entre áreas (diferencias de medias) de la desigualdad dentro de un área (Gini, P80/P20); saber qué indicadores se pueden agregar y cuáles no; leer e interpretar el secreto estadístico (cotas y ocultos) en un ranking.

**Duración orientativa.** Una práctica de tres horas, con informe breve.

### B1. El nivel territorial cambia la dispersión

[Municipios](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-municipio-04013-2024) · [distritos](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-distrito-0401303-2024) · [secciones](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-seccion-0401306021-2024)

1. Anota el valor más alto y el más bajo publicados de la renta neta media por persona de 2024 en cada nivel, con «Ver como tabla» o con las diez más altas y más bajas.
2. Calcula el cociente entre el máximo y el mínimo de cada nivel. ¿Qué pasa al bajar de nivel? ¿Por qué?

**Solución.** Tabla 30842, 2024, solo valores publicados. Municipio: 16.437 € (Olula de Castro) y 9.650 € (La Mojonera), cociente 1,70. Distrito: 21.615 € (Almería, distrito 02) y 8.750 € (Almería, distrito 03), cociente 2,47. Sección: 25.901 € (Almería 07-033) y 5.850 € (Almería 06-021), cociente 4,43. Cada nivel superior promedia áreas distintas y suaviza los extremos: la desigualdad territorial depende de la malla con que se mide. Los cocientes los calcula el alumnado; la página da los extremos.

### B2. Desigualdad dentro de un municipio

[Abrir la sección Almería 06-021](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-seccion-0401306021-2024)

1. ¿Cuánto se separa esta sección de su distrito, de su municipio y de la provincia?
2. ¿Entre qué valores se mueven los ocho distritos de Almería capital?

**Solución.** Almería 06-021, 5.850 €: −52,9 % frente a su distrito (12.408 €), −58,6 % frente al municipio (14.136 €) y −52,2 % frente a la provincia (12.244 €); puesto 464 de 468 secciones. Los distritos de la capital van de 8.750 € (distrito 03) a 21.615 € (distrito 02). Un municipio con renta por encima de la provincia contiene áreas muy por debajo.

### B3. El índice de Gini no se agrega

[Gini por municipio: Bédar](https://jsprados.github.io/almeria-por-secciones/#desig-gini-municipio-04022-2024) · [Gini de Almería capital](https://jsprados.github.io/almeria-por-secciones/#desig-gini-municipio-04013-2024) · [Gini por sección: Almería 01-001](https://jsprados.github.io/almeria-por-secciones/#desig-gini-seccion-0401301001-2024)

1. En la comparación de Bédar, ¿qué aparece en la fila de la comarca? ¿Por qué?
2. Compara el Gini de Almería capital con el de sus secciones. ¿Cómo puede el municipio ser más desigual que la mayoría de sus secciones?

**Solución.** Tabla 37680, 2024. Bédar tiene el Gini más alto de los municipios, 37,5 (puesto 1 de 102; provincia, 31,7); la comarca muestra «No se agrega», porque un Gini no se obtiene promediando Ginis: hace falta la distribución completa de rentas. Almería capital tiene 33,5 (puestos 5–6, empatada). Sus 135 secciones van de 24,5 a 35,4, y 116 están por debajo de 33,5 (recuento hecho con los ficheros de la página). El Gini del municipio recoge también las diferencias entre secciones, que ninguna sección ve por separado.

### B4. Secreto estadístico en un ranking

[Renta por sección, 2024](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-seccion-0401306021-2024) · [Población bajo el 60 % de la mediana, por sección, 2024](https://jsprados.github.io/almeria-por-secciones/#umbrales-r60-seccion-0490201018-2024)

1. En la leyenda de la renta por sección, ¿qué significa la trama del primer tramo? ¿Cuántas secciones la llevan?
2. Lee la nota bajo el ranking. ¿Qué puestos ocupan las secciones con «≤»? ¿Por qué pueden ordenarse pero no entrar en una media?
3. En el indicador de umbral, ¿qué pasa en el extremo alto?

**Solución.** Renta (tabla 30842): de 469 secciones dibujadas, 468 tienen valor; 4 llevan cota inferior del INE (≤ 5.828 €) y una está oculta. Como 5.828 € es menor que el mínimo publicado (5.850 €), esas 4 están con certeza en el tramo más bajo y empatan en los puestos 465–468. No entran en medias ni en cortes de tramos porque su valor real se desconoce: solo se sabe que no supera el tope. Umbral del 60 % (tabla 30847): 8 secciones tienen cota superior (≥ 58,8 %), por encima del máximo publicado (58,6 %), y empatan en los puestos 1–8; El Ejido 01-018, con 58,6 %, queda en el puesto 9.

### B5. Valor publicado y agregado propio

[Renta de Almería capital y su comarca](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-municipio-04013-2024); pestaña Método, apartado de agregados propios.

1. ¿Qué niveles publica el INE y cuáles calcula el atlas?
2. ¿Con qué se pondera la media comarcal de la renta por persona? ¿Qué pasa con las unidades ocultas?

**Solución.** El INE publica sección, distrito, municipio y provincia; comarca, área de servicios sociales y otras agrupaciones son agregados propios. La renta por persona de la comarca es la media de sus municipios ponderada por la población del mismo año; las unidades con cota u oculto quedan fuera y la ficha declara la cobertura: el área de servicios sociales de Almería cubre el 99,98 % de la población, sin Benitagla. Por debajo del 95 % de cobertura el agregado no se publica.

### Criterios de evaluación de la guía B

| Criterio | Logrado | En proceso |
| --- | --- | --- |
| Efecto del nivel | Calcula los cocientes y explica el suavizado | Da los extremos sin compararlos |
| Entre y dentro | Distingue diferencias de medias de Gini o P80/P20 | Usa el Gini como si fuera una media |
| Agregación | Justifica qué se agrega y con qué ponderador | Promedia indicadores que no se agregan |
| Secreto estadístico | Interpreta cotas y empates sin estimar valores | Trata la cota como valor exacto o como cero |
| Redacción | Describe áreas, con tabla y año en cada cifra | Generaliza sobre los residentes o califica barrios |

## Guía C. Máster o metodología: falacia ecológica, unidad espacial modificable y cambios de seccionado

**Objetivos.** Comprobar con datos reales que una asociación entre áreas cambia con la escala y con la zonificación (problema de la unidad espacial modificable, MAUP); explicar por qué esa asociación no autoriza conclusiones sobre individuos (falacia ecológica); evaluar si una serie temporal por sección se refiere siempre al mismo territorio.

**Material.** Las vistas enlazadas y los ficheros de datos del repositorio ([datos/](https://github.com/jsprados/almeria-por-secciones/tree/main/datos)): `rnp.json` (tabla 30842), `ext.json` (tabla 30850) y `cambios_seccionado.json`. «Ver como tabla» bajo cada mapa da los mismos valores para copiarlos a una hoja de cálculo. Las correlaciones de las soluciones las calculó el autor de la guía con esos ficheros: la página no calcula correlaciones.

### C1. La misma asociación a tres escalas

[Extranjeros por sección](https://jsprados.github.io/almeria-por-secciones/#poblacion-ext-seccion-0401306021-2024) · [por distrito](https://jsprados.github.io/almeria-por-secciones/#poblacion-ext-distrito-0401303-2024) · [por municipio](https://jsprados.github.io/almeria-por-secciones/#poblacion-ext-municipio-04017-2024) · [renta por sección](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-seccion-0401306021-2024)

1. Reúne, para 2024, el porcentaje de población extranjera y la renta neta media por persona de todas las secciones, distritos y municipios con valor publicado en ambos.
2. Calcula el coeficiente de correlación de Pearson en cada nivel. ¿Cambia el signo? ¿Y la intensidad?
3. ¿Qué parte del cambio se debe al número de unidades y qué parte a cómo se agrupan?

**Solución.** Con las unidades dibujadas en el seccionado de 2026 y solo valores «dato»: sección, r = −0,533 (464 secciones); distrito, r = −0,318 (142); municipio, r = −0,343 (102). El signo se mantiene y la intensidad cambia con la escala. Al agrupar, se pierde la variación dentro de cada unidad y el resultado depende de dónde caen los límites. Además, 66 de los 103 municipios tienen una sola sección: en ellos sección, distrito y municipio son la misma área, de modo que la muestra de cada nivel no es independiente de la otra.

### C2. La misma escala, otra zonificación

[Renta por sección en Almería capital](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-seccion-0401306021-2024): limita el ranking a «Su municipio» o a «Su comarca».

1. Repite la correlación de C1 a nivel de sección, pero solo con las secciones de Almería capital y luego solo con las del Poniente Almeriense.
2. ¿Qué te dice comparar estos coeficientes con el provincial?

**Solución.** Almería capital, r = −0,649 (131 secciones con ambos valores); Poniente Almeriense, r = −0,655 (150 secciones); provincia, r = −0,533 (464). El ámbito que se elige para medir cambia el resultado tanto como la escala.

### C3. Lo que la asociación no dice

Sin enlace nuevo: discusión sobre los resultados de C1 y C2.

1. Formula una afirmación correcta sobre las áreas y otra incorrecta sobre las personas a partir de r = −0,533.
2. ¿Qué datos harían falta para hablar de las rentas de las personas extranjeras? ¿Los publica el ADRH por sección?

**Solución.** Correcta: «en 2024, las secciones con mayor porcentaje de población extranjera tienden a tener menor renta media por persona». Incorrecta: cualquier afirmación sobre la renta de las personas extranjeras o de las españolas, porque una media de área mezcla a todos sus residentes. Haría falta la distribución de renta por nacionalidad: el ADRH la ofrece solo como cruces de umbrales de renta (tablas 30846 y 30849), y, según la comprobación del proyecto en las tablas de umbrales fijos, con cobertura parcial a nivel de sección en 2024 y casi nula antes. La correlación tampoco establece una causa.

### C4. Series por sección y cambios de contorno

[Abrir la sección Vícar 01-011 y bajar a Evolución](https://jsprados.github.io/almeria-por-secciones/#renta-rnp-seccion-0410201011-2024)

1. ¿Qué avisa la página bajo el gráfico de evolución? ¿Qué parte de la línea va en trazo discontinuo?
2. ¿Con qué seccionado se casa el dato de cada año? Busca la regla en Método.
3. ¿Por qué la página no reparte valores entre la sección antigua y la nueva?

**Solución.** La página dice: «2021: contorno distinto en el seccionado de 2023 (comparte el 0 % de la superficie con el anterior)» y recomienda el distrito o el municipio para una evolución sobre el mismo territorio. El código se mantiene pero el área es otra. Método dice que el Atlas del año t casa con el seccionado del año t+1, y el Censo a 1 de enero del año t, con el del año t; la leyenda de cada mapa nombra el seccionado usado, y en dos años no es t+1: 2021 casa con el de 2023 (lo dice el aviso de Vícar) y 2024 con el de 2026 (lo dice la leyenda del mapa de 2024). Repartir un valor por superficie o por población sería estimarlo, y el atlas solo muestra valores publicados.

### C5. ¿Cuántas series son robustas? La sensibilidad al umbral

[Fichero cambios\_seccionado.json](https://github.com/jsprados/almeria-por-secciones/blob/main/datos/cambios_seccionado.json) y [nota de criterio](https://github.com/jsprados/almeria-por-secciones/blob/main/datos-abiertos/series_seccionado.md)

1. ¿Cómo se decide que el contorno de una sección no ha cambiado entre dos seccionados?
2. ¿Cuántas de las secciones de 2026 tienen una serie robusta de 2015 a 2026? ¿Y con umbrales más laxos?
3. ¿Qué año tuvo más secciones con cambio de contorno?

**Solución.** Se compara el polígono de un mismo código en dos seccionados seguidos por el índice de Jaccard (superficie común entre superficie de la unión): es «igual» si 1 − IoU < 0,00001. De 469 secciones vigentes en 2026, 322 son series robustas (482 códigos distintos en el periodo); en distritos, 119 de 143. Con umbral 0,001 serían 338; con 0,01, 362; con 0,1, 395. El seccionado de 2018 tuvo más cambios: 46 secciones. El umbral elegido cae en un hueco de los datos (ningún par queda entre la millonésima y la cienmilésima), lo que lo hace defendible frente a uno arbitrario.

### Criterios de evaluación de la guía C

| Criterio | Logrado | En proceso |
| --- | --- | --- |
| Reproducibilidad | Documenta fichero, año, seccionado, estados excluidos y n de cada cálculo | Da coeficientes sin n ni criterio de inclusión |
| MAUP | Separa efecto de escala y de zonificación con ejemplos propios | Lo menciona sin medirlo |
| Falacia ecológica | Formula inferencias solo sobre áreas y nombra el dato individual que faltaría | Pasa de la correlación de áreas a las personas |
| Seccionado | Comprueba el contorno antes de leer una serie y justifica el nivel elegido | Lee la serie de una sección como si el área fuera fija |
| Secreto estadístico | Excluye cotas y ocultos y lo declara | Imputa o pone a cero los valores no publicados |

## Fuentes y notas de método

| Indicador | Tabla y organismo | Año usado | Guías |
| --- | --- | --- | --- |
| Renta neta media por persona | INE, ADRH, tabla 30842 | 2015 y 2024 | A, B, C |
| Índice de Gini | INE, ADRH, tabla 37680 | 2024 | B |
| Población bajo el 60 % de la mediana | INE, ADRH, tabla 30847 | 2024 | B |
| Población, densidad y población extranjera | INE, ADRH, tabla 30850 | 2024 | A, C |
| Población de 65 y más años | INE, Censo Anual de Población, tabla 69109 | 2026 (1 de enero) | A |
| Cambios de contorno | INE, seccionado censal 2014 a 2026 (API Features) | 2015 a 2026 | C |

- Seccionado cedido por el Instituto Nacional de Estadística.
- Cita del atlas: la que da la portada «Empieza aquí» de la página, con su DOI de Zenodo ([10.5281/zenodo.25206360](https://doi.org/10.5281/zenodo.25206360)). Datos y textos con licencia CC BY-SA 4.0.
- Comprobación: cada vista enlazada se abrió el 19 de diciembre de 2026 sobre la versión 1797647731-c6fe del atlas (rama main, commit ede98f9, 439 de 439 ficheros con la misma huella sha256 que la versión publicada), sin errores de consola. Las cifras de las soluciones salen de su texto, leyenda y ranking, salvo los cocientes de B1, el recuento de B3 y las correlaciones de C1 y C2, calculados con los ficheros `datos/rnp.json`, `datos/gini.json` y `datos/ext.json` de esa versión.
- Si el atlas se actualiza con datos nuevos, los enlaces siguen funcionando, pero las cifras de las soluciones pueden cambiar: conviene repasarlas antes de cada curso.
- Referencia de diseño del atlas: el Sistema Integrado de Datos Municipales (SIDAMUN) del Ministerio para la Transición Ecológica y el Reto Demográfico.
