# Registro de cambios

## 1.3.0, 19 de diciembre de 2026

Página pública: versión del artefacto PENDIENTE (commit de esta entrada). Recoge las PR 18 y 20 a 34, publicadas después de la 1.2.0 (commit 70eedc1, que aún no tiene etiqueta). Las PR 15, 16, 17, 19, 24, 31 y 32 siguen abiertas y no entran.

### Datos
- Vivienda (P08 del plan de mejora): bloque nuevo con el Censo de Población y Viviendas 2021 por sección (INE, consulta de tablas a medida): porcentaje de viviendas no principales y régimen de tenencia de las principales (propiedad, alquiler, otra forma), en `datos/censo_viv21.json`. Casado con el seccionado de 2021: 463 de 463 secciones. Con menos de 100 viviendas principales no se calcula el porcentaje (11 secciones), porque la consulta redondea al azar a múltiplos de 3 (PR 21).
- Vulnerabilidad (P09 del plan de mejora): capa histórica del Catálogo de Barrios Vulnerables 2011 y de Barrios de Inmigración 2011 del Ministerio de Vivienda y Agenda Urbana, en `geo/bbvv_2011.json`: 14 áreas vulnerables (77 secciones) y 20 de inmigración (69 secciones) de Almería, Roquetas de Mar y El Ejido, como unión de sus secciones del seccionado de 2011, con un mapa y una tabla propios. No se pasa a las secciones actuales (PR 22).
- Zonas desfavorecidas de la ERACIS (P10 del plan de mejora): registro `datos/agrupaciones_desactivadas.json` con las 11 zonas de Almería (Orden de 15 de noviembre de 2023) y sus planes locales. La división territorial aparece desactivada con su motivo, porque solo el plan de Roquetas de Mar lista secciones (PR 23).
- Series robustas por sección (P07 del plan de mejora): `datos/cambios_seccionado.json` se rehace con los seccionados del INE de 2014 a 2026 sin simplificar (antes, los simplificados de la página, sin 2015 ni 2025) y cuatro clases por año: igual, cambio, nueva y suprimida. Criterio: 1 menos el índice de Jaccard de superficies (EPSG:25830) menor que 1e-5, umbral situado en el hueco entre redondeo y retoques reales. Series robustas: 322 de 469 secciones y 119 de 143 distritos. Tablas `datos-abiertos/series_seccionado.csv` y `datos-abiertos/equivalencias_seccionado.csv`.

### Página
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
