<div align="center">

# 🗺️ ATLAS ALMERÍA: Estadísticas interactivas por sección censal

**Atlas estadístico interactivo de la provincia de Almería, de la sección censal a la provincia**

Renta, desigualdad, población, empleo, alquiler, actividad económica y resultados electorales,<br>
con datos oficiales del INE, el IECA, los ministerios del Interior y de Vivienda y la Junta de Andalucía.

[![Abrir el atlas](https://img.shields.io/badge/▶_Abrir_el_atlas-atlasalmeria.es-2ea44f?style=for-the-badge)](https://atlasalmeria.es/)
[![Versión en Claude](https://img.shields.io/badge/versión_en-Claude-D97757?style=for-the-badge)](https://claude.ai/artifact/NjNt88iHum4RrimKnrkp6g)

![Leaflet](https://img.shields.io/badge/Leaflet-1.9.4-199900?logo=leaflet&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-sin_compilación-E34F26?logo=html5&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-vanilla-F7DF1E?logo=javascript&logoColor=black)
![Datos](https://img.shields.io/badge/datos-INE_·_IECA_·_Interior_·_Vivienda_·_SIEL-1f6feb)
[![Licencia de los datos](https://img.shields.io/badge/datos-CC_BY--SA_4.0-lightgrey)](LICENSE) [![Licencia del código](https://img.shields.io/badge/código-MIT-lightgrey)](LICENSE-CODIGO)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25206360-1682D4)](https://doi.org/10.5281/zenodo.25206360)

</div>

---

## Qué es

*ATLAS ALMERÍA* es un sistema web estático de datos territoriales, pensado como un anuario estadístico que se consulta sobre el mapa. Reúne en una sola página los indicadores que las estadísticas oficiales publican por **sección censal** y los agrega a escalas superiores, para que cualquier persona pueda comparar barrios, pueblos y comarcas de la provincia de Almería con la misma vara de medir.

Se elige una **unidad territorial** y un **bloque temático**, y la página muestra:

| | |
|---|---|
| 🧾 **Ficha** | los valores de la unidad elegida, con su fuente y su año, y su comparación con otra unidad de cualquier nivel |
| 🗺️ **Mapa coroplético** | la distribución del indicador en el territorio, sobre ortofoto o imagen de satélite |
| 🏆 **Ranking** | la posición de cada unidad frente al resto |
| 📈 **Evolución** | la serie temporal disponible para el indicador |

### In English

A minimal English version is available with the ES/EN selector in the header or by adding `?lang=en` to the address ([open in English](https://atlasalmeria.es/?lang=en)). It translates the group and block titles, the start page, a summary of the method and how to cite; indicator names, data, place names and the full method notes stay in Spanish, and indicator names keep their official name in the source table. *ATLAS ALMERÍA* is a static web atlas of official statistics for the province of Almería (Spain) by census tract, aggregated to census district, municipality, comarca and province.

## Escalas territoriales

- **Sección censal** y **distrito**, la malla más fina que publica el INE.
- **Municipio**, **comarca** y **provincia**.
- Agrupaciones propias: **arciprestazgos**, **zonas de servicios sociales**, **partidos judiciales**, **distritos sanitarios y zonas básicas de salud**, **barrios de la capital** y **zonas desfavorecidas de la ERACIS** (11 zonas reconstruidas por secciones desde la Estrategia de 2018 y los planes locales, con la regla y el control de cada una). Los indicadores que llegan a barrio llegan también a zona ERACIS, y las elecciones llegan a todas las agrupaciones propias, cada convocatoria con su seccionado.

Las agrupaciones que parten un municipio (barrios, zonas de servicios sociales de la capital, zonas ERACIS y algún arciprestazgo) se forman cada año con las secciones de su propio seccionado que componen el mismo territorio. La sección que cruza un límite va entera a la unidad donde vive la mayoría de su población, y la página avisa, ese año, de qué parte de la población contada vive fuera y qué parte de la propia falta. Un agregado propio es un valor si sus unidades con dato reúnen al menos el 95 % de la población. Si no llegan y la fuente solo acota las demás, todas hacia el mismo lado, el agregado se publica como cota, con «≤» o «≥» (por ejemplo, la renta por persona de La Chanca-Pescadería en 2024). Se queda sin valor solo cuando algo lo impide, y la página dice qué: hay unidades ocultas o acotadas en los dos sentidos, el indicador no se puede agregar (medianas, índice de Gini, razón P80/P20) o la fuente no da uno de sus términos.

## Bloques temáticos y fuentes

| Bloque | Fuente | Periodo |
|---|---|---|
| Renta, Desigualdad y Umbrales | INE, Atlas de distribución de renta de los hogares (ADRH), tablas 30842 a 30850 y 37680; la provincia lleva el valor que publica el INE en sus tablas por provincias (53688, 53689 y 53690) en las rentas media y mediana, el índice de Gini, la razón P80/P20 y los umbrales fijos de ambos sexos | 2015-2024 |
| Población | INE, ADRH (tabla 30850; la provincia, de la tabla 53776), Censo Anual de Población (tablas 69106, 69107 y 69109) y Padrón continuo por secciones (tablas PC-Axis 0401, 0402, 0403, 0405 y 0406 de cada año), sin encadenar | 2015-2024, 2021-2026 y 2011-2022 |
| Hogares y residencia | INE, Censos de Población y Viviendas 2021, consulta de tablas a medida: tamaño y tipo de hogar, estado civil y municipio de residencia diez años y un año antes | 2021 |
| Estudios y actividad | INE, Censo Anual de Población, tablas 66637 a 66640 y 70022 a 70024 (ocupados por ocupación, rama y situación profesional); empleo temporal y lugar de trabajo, de la consulta a medida del Censo de 2021 | 2021-2024; consulta a medida, 2021 |
| Segregación | INE, Censo Anual de Población, tablas 66474, 66475 y 69108 (lugar de nacimiento respecto a la residencia) (2021-2026) y 70513 (2021-2025); Padrón continuo por secciones (2011-2022), sin encadenar | 2011-2026 |
| Trayectoria | Índice propio de nivel y trayectoria (2015-2017 frente a 2022-2024) a partir de la renta por persona, la población bajo el 60 % de la mediana (ADRH) y la tasa de desempleo registrado (IECA, EPABRA) | 2015-2024 |
| Vulnerabilidad | Selección de indicadores de los bloques anteriores (ADRH, Censo); capa histórica del Catálogo de Barrios Vulnerables 2011 y de Barrios de Inmigración 2011 del Ministerio de Vivienda y Agenda Urbana (Observatorio de la Vulnerabilidad Urbana), por áreas de secciones del Censo 2011 en Almería, Roquetas de Mar y El Ejido; zonas desfavorecidas de la ERACIS (Junta de Andalucía), con sus planes locales y como división territorial propia reconstruida por secciones | según indicador; catálogo, 2011 |
| Vivienda | INE, Censos de Población y Viviendas 2021, consulta de tablas a medida: viviendas familiares por uso, régimen de tenencia, superficie, tipo de edificio y año de construcción | 2021 |
| Vivienda turística | INE, estadística experimental de viviendas turísticas: tabla 5 (distritos y secciones) y tablas 39363 y 39366 (provincia y municipios); denominador de los agregados propios, las viviendas familiares del Censo de 2011 (tabla 9mun04) o del de 2021, según la edición | 2020-2026 |
| Alquiler de vivienda | Ministerio de Vivienda y Agenda Urbana, base de datos del Sistema Estatal de Referencia del Precio del Alquiler de Vivienda (SERPAVI), con datos del IRPF y del Catastro; evolución del precio: INE, Índice de Precios de Vivienda en Alquiler (IPVA, base 2015), tablas 59058 (provincia), 59060 (municipios de más de 10.000 habitantes) y 59061 (distritos de Almería capital) | 2011-2024; índice, 2015-2024 |
| Empleo y pensiones | IECA, Estadísticas de Población de Andalucía Basadas en Registros Administrativos (EPABRA) | 2016-2025 |
| Nacionalidad por país | IECA, SIMA: Censo Anual por secciones (2021-2025) y Padrón municipal por secciones (2011-2020), sin encadenar | 2011-2025 |
| Grado de urbanización | Por sección y en los ámbitos que reúnen secciones, clasificación propia a partir de la malla DEGURBA de 250 m del IECA; por municipio y provincia, la clasificación oficial del IECA (consultas BADEA 6803, 83338, 19824 y 19825) | 2024 (municipio, también 2002) |
| Actividad económica | Agregado propio a partir del Directorio de empresas y establecimientos con actividad económica en Andalucía (IECA) | 2024 |
| Elecciones | Ministerio del Interior, resultados por mesa agregados a sección: generales (Congreso y Senado) de 2016, abril y noviembre de 2019 y 2023, municipales de 2019 y 2023 y europeas de 2019 y 2024 | 2016-2024 |
| Elecciones autonómicas | Junta de Andalucía, Sistema de Información Electoral de Andalucía (SIEL) | 2018, 2022 y 2026 |
| Barrios de la capital | Wikimedia Commons, *Zonas Almería* (Miguillen, 2010) | 2010 |
| Zonas ERACIS | Estrategia Regional Andaluza para la Cohesión e Inclusión Social (2018, anexo I), Orden de 15 de noviembre de 2023 (BOJA extraordinario 25), planes locales de intervención y callejero del INE a 31-12-2025 | 2018-2024 |

La dirección sin más, [atlasalmeria.es](https://atlasalmeria.es/), abre una portada con el mapa de la provincia; el botón y la propia imagen llevan a *Empieza aquí* con la provincia elegida. Una dirección que ya lleva su vista (las que da «Copiar enlace», por ejemplo) entra directamente en ella.

Las pestañas se agrupan en un menú de dos niveles: **Inicio** (*Empieza aquí*, con recorridos para investigar, enseñar y curiosear, tres recorridos guiados de seis o siete vistas enlazadas, y la Ficha), **Población y hogares**, **Renta y desigualdad**, **Trabajo y economía**, **Vivienda y territorio**, **Elecciones** y **Herramientas**.

Cada indicador, sello de fuente y estado lleva un botón **«?»** con su definición, que sale del glosario único [`datos/glosario.json`](datos/glosario.json); el mismo fichero da el Glosario de Método.

Además de los bloques temáticos, la pestaña **Buscar** filtra unidades con condiciones «indicador, operador, valor» combinables (todas o alguna), con los filtros en una columna fija y el resultado al lado; bajo cada mapa, **Ver como tabla** da las mismas unidades en texto (nombre, código, valor, estado y tramo, ordenable); **Buscar la sección de una calle** (bajo el buscador de unidades) da la sección de una dirección (municipio, vía y número) con el Callejero del Censo Electoral del INE de enero de 2026, que casa con el seccionado de 2026, sin enviar la dirección fuera de la página; **Zona a medida** agrega las secciones que se elijan con las mismas reglas que los agregados propios, y **Método** documenta fuentes, reglas de agregación, secreto estadístico y controles.

El detalle completo de cada indicador (tabla de origen, años, fecha de consulta y si es dato publicado o agregado propio) está en [`datos/manifiesto.json`](datos/manifiesto.json).

## Criterios de calidad

- **Solo datos publicados.** Cada valor procede de una tabla oficial identificada; los agregados a escalas superiores se marcan como *agregado propio*.
- **Secreto estadístico explícito.** Cuando el INE no publica un dato para proteger la confidencialidad, la página lo muestra como *oculto*, nunca como cero ni como valor estimado.
- **Trazabilidad.** Cada fichero de `datos/` lleva su procedencia; el manifiesto registra fuentes, periodos y fechas de consulta.
- **Series sobre el mismo territorio.** Cada sección y cada distrito se clasifica en cada seccionado del INE de 2015 a 2026 (mismo contorno, contorno cambiado, código nuevo o suprimido) con los polígonos sin simplificar; son *series robustas* 322 de las 469 secciones de 2026 y 119 de los 143 distritos. Evolución distingue la serie robusta de la que cruza un cambio y no reparte valores entre secciones. Criterio, umbral y tablas: [`datos-abiertos/series_seccionado.md`](datos-abiertos/series_seccionado.md).
- **Integridad del fondo.** Las 67 teselas de ortofoto e imagen de satélite de `fondo/` tienen la misma huella sha256 que las de la página publicada.

## Estructura del repositorio

```
atlasalmeria.es/
├── index.html        # la página, con su portada de entrada
├── estilos.css       # estilos
├── salida.css        # herramientas de salida y hoja de impresión
├── portada*.webp     # el mapa de la portada, para tema claro y para tema oscuro
├── js/               # lógica: portada de entrada (portada.js), mapa, fichas, rankings, evolución, elecciones, método y salida (imprimir, enlace, CSV, imagen del mapa y de los gráficos), informe de barrio, de zona ERACIS y de sección, fuentes del pie (fuentes.js) y versión mínima en inglés (idioma.js)
├── datos/            # un .json por indicador + manifiesto.json
├── geo/              # geometrías de cada escala territorial
├── fondo/            # índice y 67 teselas .webp de fondo cartográfico
├── vendor/           # Leaflet 1.9.4 y tipografía Schibsted Grotesk, alojados en el repositorio
├── compartir.png     # imagen de la vista previa al compartir el enlace
├── 404.html          # página de atlasalmeria.es para una dirección que no existe
├── robots.txt        # para los buscadores: qué se rastrea y dónde está sitemap.xml
├── sitemap.xml       # la portada y una dirección por unidad (?u=código), en español y en inglés; lo escribe herramientas/sitemap/
├── datos-abiertos/   # tablas CSV: series por sección y equivalencias entre seccionados
├── construir/        # cadena que regenera los datos desde las fuentes con una orden
├── herramientas/     # comprobador de integridad, comprobador de los enlaces a las fuentes, vigilancia de las fuentes y generador de las imágenes de la portada y de compartir
├── pruebas/          # pruebas de la página en el navegador y de la cadena con tablas de ejemplo
├── scripts/          # scripts con los que se hizo cada fase, archivados con su huella
└── .github/          # comprobaciones, vigilancia semanal y actualización de datos
```

La página solo usa las nueve primeras entradas; `404.html`, `robots.txt` y `sitemap.xml` solo sirven en atlasalmeria.es y no hacen falta en otra copia. Sin dependencias que instalar ni paso de compilación. Leaflet 1.9.4 y la tipografía van en [`vendor/`](vendor/LEEME.md), así que la página no pide nada a otros sitios.

## Uso en local

La página lee sus datos con `fetch`, así que hay que servirla desde un servidor web y no abrir `index.html` directamente:

```bash
git clone https://github.com/jsprados/atlasalmeria.es.git
cd atlasalmeria.es
python3 -m http.server 8000
# abre http://localhost:8000
```

## Comprobaciones

`herramientas/comprueba_repositorio.py` (Python 3, sin dependencias) revisa que el repositorio es coherente consigo mismo: que todos los `.json` se leen, que cada fichero del manifiesto existe, que las geometrías, los módulos y las teselas a los que se remite están en su sitio, que cada indicador declara su procedencia, que cada valor lleva uno de los estados admitidos (`dato`, `cota_inferior`, `cota_superior`, `oculto`, `sin_dato`, `no_procede`, `no_calculable`), que ningún agregado propio se publica como valor con menos del 95 % de la población cubierta, que el que lleva «≤» o «≥» nombra las unidades acotadas que lo justifican, que los recuentos de personas de cada ámbito propio son la suma de sus secciones y que los ficheros que repiten o resumen datos están al día. Además avisa, sin dar error, de las tablas del manifiesto que este README no cita, de los scripts que `datos/` nombra y no están en el repositorio y del índice de `scripts/` desfasado. Se ejecuta en cada envío y en cada *pull request* (`.github/workflows/comprobaciones.yml`); en local:

```bash
python3 herramientas/comprueba_repositorio.py
```

El comprobador cuenta 482 series y la página ofrece 461 indicadores. Las dos cifras cuadran: 448 indicadores tienen fichero propio, 29 de ellos con dos o tres fuentes (33 series más), y `ppob` es un denominador del Padrón que no se enseña (448 + 33 + 1 = 482). Los otros 13 son los de elecciones, que se calculan en el navegador desde los recuentos de `datos/elec/` (448 + 13 = 461).

Las pruebas de [`pruebas/navegador/`](pruebas/navegador/LEEME.md) abren la página en Chromium en cada cambio (`.github/workflows/navegador.yml`): 109 vistas fijas cuya leyenda tiene que sumar las unidades dibujadas, portada de entrada, accesibilidad (axe-core, WCAG 2.2 AA), ayuda, tablas, versión en inglés, recorridos guiados, buscador de calles, fuentes del pie, que cada indicador se ofrece en todos los niveles para los que hay datos y que una zona a medida da las cifras publicadas de los ámbitos que se pueden formar así.

Las de [`pruebas/cadena/`](pruebas/cadena/pruebas.py) (Python 3, sin dependencias, menos de un segundo) comprueban con tablas de ejemplo que la cadena se para, y no da una cifra falsa, si el INE cambia una etiqueta, una nota o una unidad o publica un año a medias, y que la vigilancia sigue con las demás fuentes si una contesta mal:

```bash
python3 pruebas/cadena/pruebas.py
```

Los enlaces de las fuentes que enseña el pie de la página están en [`datos/enlaces.json`](datos/enlaces.json), con lo que tiene que decir cada página de destino. `herramientas/comprueba_enlaces.py` (Python 3, sin dependencias; lee los PDF si `pdftotext` está instalado) los abre uno a uno y lo comprueba, para detectar tanto el enlace roto como el que ya lleva a otra página:

```bash
python3 herramientas/comprueba_enlaces.py
```

El flujo **Enlaces de las fuentes** (`enlaces.yml`) hace ese repaso cada lunes y, si alguno falla, abre una incidencia con la lista.

## Actualización de los datos

La cadena de [`construir/`](construir/LEEME.md) descarga las tablas de origen y regenera con una orden 374 de los 461 indicadores: los del Atlas de renta y el Censo Anual, las densidades, el índice de trayectoria, el índice de precios del alquiler, los alquileres, las viviendas turísticas, el empleo y las pensiones, y la nacionalidad por país. Son 407 series, porque hay indicadores con más de una fuente (Atlas, Censo o Padrón). Los 87 restantes no tienen serie que actualizar (elecciones, consultas a medida del Censo de 2021, Padrón por país, grado de urbanización) o llegan como un fichero que hay que tratar aparte (establecimientos). Dos flujos de GitHub la ejecutan sin intervención hasta el momento de revisar:

1. **Vigilancia de datos nuevos** (cada lunes, `vigila-fuentes.yml`) compara las fuentes con la última referencia y, si algo cambia, abre una incidencia con el motivo, las fechas y los recuentos. Si una fuente contesta mal, las demás se comprueban igual; si una comprobación falla por otra causa, la ejecución queda en rojo y abre una incidencia.
2. **Actualización de datos** (`actualiza-datos.yml`; la lanza la vigilancia y, por si acaso, el día 3 de cada mes) regenera los ficheros, los comprueba y abre una *pull request* en borrador con el informe de lo que cambia. Un dato revisado o un año nuevo completo entran solos en esa propuesta. Un año incompleto, una etiqueta cambiada o un código que no casa con el mapa se quedan fuera, con una incidencia que dice por qué.

Nada se publica sin revisión. Cada lunes se repasa lo que han encontrado esos dos flujos y el de los enlaces. Lo claro y sencillo (un año nuevo o un dato revisado que entra solo en la propuesta, un documento que ha cambiado de dirección) se publica si pasa todas las comprobaciones, a la vez en la versión de Claude y en `main`, y el autor recibe el aviso de lo que cambia. Lo complejo, lo dudoso y lo que da algún problema espera su decisión.

Para abrir la *pull request*, el segundo flujo necesita que esté activada, en *Settings → Actions → General → Workflow permissions*, la opción *Allow GitHub Actions to create and approve pull requests* ([documentación](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository)). Si no lo está, deja la rama preparada y abre una incidencia que lo dice.

La vigilancia (`herramientas/vigila_fuentes.py`, Python 3 sin dependencias) mira:

- **INE, tablas del Atlas de renta, el Censo Anual, el índice de precios del alquiler y las viviendas turísticas** (33): último año publicado, fecha de modificación y huella SHA-256 del último año.
- **INE, catálogo de tablas**: si aparece alguna tabla por sección o distrito que nadie ha revisado.
- **INE, seccionado y callejero** del año siguiente: si ya se pueden descargar.
- **INE, viviendas turísticas por sección (tabla 5)**: ediciones de la página de descarga y fecha y tamaño de cada fichero.
- **Ministerio de Vivienda, base SERPAVI**: enlace, fecha y tamaño del fichero.
- **IECA, índices de consultas** de EPABRA (empleo y pensiones) y de SIMA (nacionalidad por país): cada año es una consulta con otro número; si aparece uno nuevo, lanza la actualización. También avisa de las tablas por sección que no estaban.
- **IECA, consultas BADEA** que usa la página: repite las peticiones con las que se hicieron los datos y compara sus huellas. Las del último año, cada semana; las de años anteriores, repartidas en turnos de cuatro semanas, porque su servidor las atiende de una en una.
- **IECA, ficheros que se descargan** (establecimientos geolocalizados y malla del grado de urbanización): si su página ofrece ya una edición posterior a la cargada.
- **BOJA**: normas nuevas sobre los mapas de servicios sociales, de atención primaria o de comarcas, sobre las zonas desfavorecidas de la ERACIS o por las que se cree un municipio en Almería, porque pueden cambiar la composición de un ámbito.

El Padrón continuo no se vigila: el INE dejó de publicarlo con los datos de 2022 y sus recuentos por sección están en el repositorio ([`construir/insumos/padron.json`](construir/insumos/)).

GitHub desactiva las tareas programadas de un repositorio público cuando pasan 60 días sin actividad en él ([documentación](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)). Si ocurre, se vuelven a activar con un botón en la pestaña *Actions* de cada flujo.

Las huellas de referencia están en [`herramientas/vigilancia/referencia.json`](herramientas/vigilancia/referencia.json) y los servidores que responden, con sus límites, en [`herramientas/vigilancia/SERVIDORES.md`](herramientas/vigilancia/SERVIDORES.md). En local: `python3 herramientas/vigila_fuentes.py` (informe en `vigilancia.md`).

Los scripts con los que se construyó cada fichero la primera vez están archivados en [`scripts/`](scripts/LEEME.md), por fases y con su huella.

## Autoría

**Juan Sebastián Fernández-Prados**, catedrático de Sociología, Universidad de Almería.
[ORCID 0000-0002-7419-3998](https://orcid.org/0000-0002-7419-3998) · [Página personal](https://w3.ual.es/~jsprados/)

### Cómo citar

> Fernández-Prados, J. S. (2026). *ATLAS ALMERÍA: Estadísticas interactivas por sección censal* [Aplicación web]. Zenodo. https://doi.org/10.5281/zenodo.25206360

El DOI anterior apunta siempre a la última versión; cada versión tiene además su propio DOI en [Zenodo](https://doi.org/10.5281/zenodo.25206360). Hasta la versión 1.4.0 el atlas se llamó *Almería por secciones*: las citas de esas versiones conservan ese título. El repositorio se llamaba `almeria-por-secciones` y la página estaba en `jsprados.github.io/almeria-por-secciones`: los enlaces antiguos llevan a los nuevos. GitHub ofrece la cita en APA y BibTeX en el botón *Cite this repository*.

## Créditos y licencias de los datos

- Atlas de renta, Censo Anual de Población, Padrón continuo, Censo de 2021, índice de precios del alquiler, viviendas turísticas y Callejero del Censo Electoral: elaboración propia con datos extraídos del sitio web del INE: [www.ine.es](https://www.ine.es/), según las condiciones de su [aviso legal](https://www.ine.es/dyngs/AYU/index.htm?cid=125). Seccionado cedido por el **Instituto Nacional de Estadística (INE)**. La fecha de la última consulta de cada tabla está en [`datos/manifiesto.json`](datos/manifiesto.json). El INE no participa en este atlas ni lo patrocina o apoya.
- Datos del **Instituto de Estadística y Cartografía de Andalucía (IECA)**, incluidos los nombres de las entidades de población (Datos Espaciales de Referencia de Andalucía, DERA): licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es).
- Alquileres (base SERPAVI) y Catálogo de Barrios Vulnerables: **Ministerio de Vivienda y Agenda Urbana**, según su [aviso legal](https://www.mivau.gob.es/ministerio/aviso-legal).
- Resultados electorales: **Ministerio del Interior** (infoelectoral) y **Junta de Andalucía** (SIEL).
- Delimitación de barrios de la capital: Miguillen, Wikimedia Commons, licencia [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/deed.es).
- Imágenes de fondo del mapa (`fondo/`): ortofoto PNOA máxima actualidad cedida por © **Instituto Geográfico Nacional (IGN)** e imagen Sentinel-2 de verano de 2026 (contiene datos Copernicus Sentinel-2 modificados, © IGN), tomadas del WMS del IGN el 14 de diciembre de 2026.
- Mapa interactivo: [Leaflet](https://leafletjs.com/) (BSD-2-Clause). Tipografía: Schibsted Grotesk (SIL Open Font License 1.1). Las dos, alojadas en [`vendor/`](vendor/LEEME.md).

## Licencia

Desde la versión 1.2.0, los datos, la geometría, los textos y la documentación se distribuyen con licencia [Creative Commons Reconocimiento-CompartirIgual 4.0 Internacional](https://creativecommons.org/licenses/by-sa/4.0/deed.es) (CC BY-SA 4.0); texto completo en [`LICENSE`](LICENSE). La versión 4.0 cubre expresamente los derechos *sui generis* sobre bases de datos (sección 4 de la licencia), que protegen en la Unión Europea la extracción de partes sustanciales de las tablas y capas. Las versiones 1.0.0 y 1.1.0 se publicaron con CC BY-SA 3.0 y conservan esa licencia. La delimitación de barrios de Wikimedia Commons que incorpora el atlas mantiene su licencia de origen, CC BY-SA 3.0, cuya sección 4(b) permite distribuir adaptaciones con una versión posterior de la misma licencia. El código (`index.html`, `estilos.css`, `salida.css`, `js/`, `herramientas/` y `scripts/`) se distribuye desde la versión 1.1.0 con licencia MIT, en [`LICENSE-CODIGO`](LICENSE-CODIGO). `vendor/` conserva las licencias de sus autores. Los datos de terceros conservan las condiciones de sus fuentes, indicadas arriba.
