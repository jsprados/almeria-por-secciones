<div align="center">

# 🗺️ Almería por secciones

**Atlas estadístico interactivo de la provincia de Almería, de la sección censal a la provincia**

Renta, desigualdad, población, empleo, alquiler, actividad económica y resultados electorales,<br>
con datos oficiales del INE, el IECA, el Ministerio del Interior y la Junta de Andalucía.

[![Abrir el atlas](https://img.shields.io/badge/▶_Abrir_el_atlas-GitHub_Pages-2ea44f?style=for-the-badge)](https://jsprados.github.io/almeria-por-secciones/)
[![Versión en Claude](https://img.shields.io/badge/versión_en-Claude-D97757?style=for-the-badge)](https://claude.ai/artifact/NjNt88iHum4RrimKnrkp6g)

![Leaflet](https://img.shields.io/badge/Leaflet-1.9.4-199900?logo=leaflet&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-sin_compilación-E34F26?logo=html5&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-vanilla-F7DF1E?logo=javascript&logoColor=black)
![Datos](https://img.shields.io/badge/datos-INE_·_IECA_·_Interior_·_SIEL-1f6feb)
[![Licencia de los datos](https://img.shields.io/badge/datos-CC_BY--SA_4.0-lightgrey)](LICENSE) [![Licencia del código](https://img.shields.io/badge/código-MIT-lightgrey)](LICENSE-CODIGO)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25206360.svg)](https://doi.org/10.5281/zenodo.25206360)

</div>

---

## Qué es

*Almería por secciones* es un sistema web estático de datos territoriales, pensado como un anuario estadístico que se consulta sobre el mapa. Reúne en una sola página los indicadores que las estadísticas oficiales publican por **sección censal** y los agrega a escalas superiores, para que cualquier persona pueda comparar barrios, pueblos y comarcas de la provincia de Almería con la misma vara de medir.

Se elige una **unidad territorial** y un **bloque temático**, y la página muestra:

| | |
|---|---|
| 🧾 **Ficha** | los valores de la unidad elegida, con su fuente y su año |
| 🗺️ **Mapa coroplético** | la distribución del indicador en el territorio, sobre ortofoto o imagen de satélite |
| 🏆 **Ranking** | la posición de cada unidad frente al resto |
| 📈 **Evolución** | la serie temporal disponible para el indicador |

## Escalas territoriales

- **Sección censal** y **distrito**, la malla más fina que publica el INE.
- **Municipio**, **comarca** y **provincia**.
- Agrupaciones propias: **arciprestazgos**, **zonas de servicios sociales**, **partidos judiciales**, **distritos sanitarios y zonas básicas de salud**, y **barrios de la capital**.

## Bloques temáticos y fuentes

| Bloque | Fuente | Periodo |
|---|---|---|
| Renta, Desigualdad y Umbrales | INE, Atlas de distribución de renta de los hogares (ADRH), tablas 30842 a 30850 y 37680; la provincia lleva el valor que publica el INE en sus tablas por provincias (53688, 53689 y 53690) en las rentas media y mediana, el índice de Gini, la razón P80/P20 y los umbrales fijos de ambos sexos | 2015-2024 |
| Población | INE, ADRH (tabla 30850; la provincia, de la tabla 53776) y Censo Anual de Población (tablas 69106, 69107 y 69109) | 2015-2024 y 2021-2026 |
| Estudios y actividad | INE, Censo Anual de Población, tablas 66637 a 66640 y 70022 a 70024 (ocupados por ocupación, rama y situación profesional) | 2021-2024 |
| Segregación | INE, Censo Anual de Población, tablas 66474, 66475 y 69108 (lugar de nacimiento respecto a la residencia) (2021-2026) y 70513 (2021-2025) | 2021-2026 |
| Trayectoria | Índice propio de nivel y trayectoria por sección (2015-2017 frente a 2022-2024) a partir de la renta por persona, la población bajo el 60 % de la mediana (ADRH) y la tasa de desempleo registrado (IECA, EPABRA) | 2015-2024 |
| Vulnerabilidad | Selección de indicadores de los bloques anteriores (ADRH, Censo) | según indicador |
| Vivienda turística | INE, estadística experimental de viviendas turísticas, tabla 5 | 2021-2026 |
| Alquiler de vivienda | Ministerio de Vivienda y Agenda Urbana, SERPAVI, vía IECA (SIMA) | 2022-2024 |
| Empleo y pensiones | IECA, Explotación estadística del Padrón y registros administrativos de Andalucía (EPABRA) | 2016-2025 |
| Nacionalidad por país | IECA, SIMA: Censo Anual por secciones (2021-2025) y Padrón municipal por secciones (2016-2020), sin encadenar | 2016-2025 |
| Grado de urbanización | Por sección, clasificación propia a partir de la malla DEGURBA de 250 m del IECA; por municipio y provincia, la clasificación oficial del IECA (consultas BADEA 6803, 83338, 19824 y 19825) | 2024 (municipio, también 2002) |
| Actividad económica | Agregado propio a partir del Directorio de empresas y establecimientos con actividad económica en Andalucía (IECA) | 2024 |
| Elecciones | Ministerio del Interior, resultados por mesa agregados a sección: generales (Congreso y Senado) de 2016, abril y noviembre de 2019 y 2023, municipales de 2019 y 2023 y europeas de 2019 y 2024 | 2016-2024 |
| Elecciones autonómicas | Junta de Andalucía, Sistema de Información Electoral de Andalucía (SIEL) | 2018, 2022 y 2026 |
| Barrios de la capital | Wikimedia Commons, *Zonas Almería* (Miguillen, 2010) | 2010 |

Además de los bloques temáticos, la pestaña **Buscar** filtra unidades por valores de los indicadores, **Zona a medida** agrega las secciones que se elijan con las mismas reglas que los agregados propios, y **Método** documenta fuentes, reglas de agregación, secreto estadístico y controles.

El detalle completo de cada indicador (tabla de origen, años, fecha de consulta y si es dato publicado o agregado propio) está en [`datos/manifiesto.json`](datos/manifiesto.json).

## Criterios de calidad

- **Solo datos publicados.** Cada valor procede de una tabla oficial identificada; los agregados a escalas superiores se marcan como *agregado propio*.
- **Secreto estadístico explícito.** Cuando el INE no publica un dato para proteger la confidencialidad, la página lo muestra como *oculto*, nunca como cero ni como valor estimado.
- **Trazabilidad.** Cada fichero de `datos/` lleva su procedencia; el manifiesto registra fuentes, periodos y fechas de consulta.
- **Integridad del fondo.** Las 67 teselas de ortofoto e imagen de satélite de `fondo/` tienen la misma huella sha256 que las de la página publicada.

## Estructura del repositorio

```
almeria-por-secciones/
├── index.html        # la página
├── estilos.css       # estilos
├── salida.css        # herramientas de salida y hoja de impresión
├── js/               # lógica: mapa, fichas, rankings, evolución, elecciones, método y salida (imprimir, enlace, CSV, imagen del mapa y de los gráficos) e informe de barrio y de sección
├── datos/            # un .json por indicador + manifiesto.json
├── geo/              # geometrías de cada escala territorial
├── fondo/            # índice y 67 teselas .webp de fondo cartográfico
├── vendor/           # Leaflet 1.9.4 y tipografía Schibsted Grotesk, alojados en el repositorio
├── datos-abiertos/   # paquete de datos abiertos: CSV largos por bloque, diccionario, geometrías y datapackage.json (no lo usa la página)
├── herramientas/     # comprobaciones de integridad (no las usa la página)
└── scripts/          # scripts de construcción archivados por fase (no los usa la página)
```

Sin dependencias que instalar ni paso de compilación. Leaflet 1.9.4 y la tipografía van en [`vendor/`](vendor/LEEME.md), así que la página no pide nada a otros sitios.

## Uso en local

La página lee sus datos con `fetch`, así que hay que servirla desde un servidor web y no abrir `index.html` directamente:

```bash
git clone https://github.com/jsprados/almeria-por-secciones.git
cd almeria-por-secciones
python3 -m http.server 8000
# abre http://localhost:8000
```

## Datos abiertos

Para investigar, [`datos-abiertos/`](datos-abiertos/LEEME.md) ofrece los mismos valores que muestra la página en formato largo: un CSV por bloque (comprimido con gzip), con una fila por unidad, indicador y periodo y las columnas `nivel`, `codigo` (texto), `nombre`, `indicador`, `periodo`, `anio`, `valor`, `cota`, `estado`, `origen`, `unidad`, `fuente` y `tabla`; un diccionario de indicadores con la definición y la fórmula de los derivados y de los agregados propios; las geometrías por nivel y año en GeoJSON, con la mención del seccionado cedido por el INE, y un `datapackage.json` de [Frictionless Data](https://datapackage.org/). Las cotas del secreto estadístico van en su propia columna, nunca en `valor`. Se descarga desde [GitHub Pages](https://jsprados.github.io/almeria-por-secciones/datos-abiertos/) y viaja con cada versión de Zenodo. En R:

```r
u <- "https://jsprados.github.io/almeria-por-secciones/datos-abiertos/"
f <- tempfile(fileext = ".csv.gz"); download.file(paste0(u, "datos/renta.csv.gz"), f, mode = "wb")
renta <- read.csv(f, colClasses = c(codigo = "character", valor = "character"), encoding = "UTF-8")
rnp <- transform(subset(renta, indicador == "rnp" & nivel == "seccion" & estado == "dato"), valor = as.numeric(valor))
head(reshape(rnp[, c("codigo", "anio", "valor")], idvar = "codigo", timevar = "anio", direction = "wide"))
```

En Python:

```python
import pandas as pd
u = "https://jsprados.github.io/almeria-por-secciones/datos-abiertos/"
renta = pd.read_csv(u + "datos/renta.csv.gz", dtype={"codigo": str, "valor": str})
rnp = renta.query("indicador == 'rnp' and nivel == 'seccion' and estado == 'dato'").astype({"valor": float})
print(rnp.pivot(index="codigo", columns="anio", values="valor").head())
```

`scripts/atlas-datos-abiertos/comprueba_datos_abiertos.py` comprueba en cada envío (`.github/workflows/datos-abiertos.yml`) que el paquete reproduce `datos/` y `geo/` valor a valor, y la misma tarea lo regenera para confirmar que está al día.

## Comprobaciones

`herramientas/comprueba_repositorio.py` (Python 3, sin dependencias) revisa que el repositorio es coherente consigo mismo: que todos los `.json` se leen, que cada fichero del manifiesto existe, que las geometrías, los módulos y las teselas a los que se remite están en su sitio, que cada indicador declara su procedencia, que cada valor lleva uno de los estados admitidos (`dato`, `cota_inferior`, `cota_superior`, `oculto`, `sin_dato`, `no_procede`, `no_calculable`) y que ningún agregado propio se publica con menos del 95 % de la población cubierta. Además avisa, sin dar error, de las tablas del manifiesto que este README no cita y de los scripts que `datos/` nombra y no están en el repositorio. Se ejecuta en cada envío y en cada *pull request* (`.github/workflows/comprobaciones.yml`); en local:

```bash
python3 herramientas/comprueba_repositorio.py
```

Los scripts con los que se construyeron `datos/` y `geo/` están archivados en [`scripts/`](scripts/LEEME.md), por fases y con su huella; todavía no forman una cadena que regenere el sitio con una sola orden.

## Autoría

**Juan Sebastián Fernández-Prados**, catedrático de Sociología, Universidad de Almería.
[ORCID 0000-0002-7419-3998](https://orcid.org/0000-0002-7419-3998) · [Página personal](https://w3.ual.es/~jsprados/)

### Cómo citar

> Fernández-Prados, J. S. (2026). *Almería por secciones: atlas estadístico de la provincia de Almería por sección censal* [Aplicación web]. Zenodo. https://doi.org/10.5281/zenodo.25206360

El DOI anterior apunta siempre a la última versión; cada versión tiene además su propio DOI en [Zenodo](https://doi.org/10.5281/zenodo.25206360). GitHub ofrece la cita en APA y BibTeX en el botón *Cite this repository*.

## Créditos y licencias de los datos

- Seccionado censal, ADRH, Censo Anual de Población y viviendas turísticas: **Instituto Nacional de Estadística (INE)**, cesión según la Ley 12/1989 de la Función Estadística Pública.
- Datos del **Instituto de Estadística y Cartografía de Andalucía (IECA)**: licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es).
- Resultados electorales: **Ministerio del Interior** (infoelectoral) y **Junta de Andalucía** (SIEL).
- Delimitación de barrios de la capital: Miguillen, Wikimedia Commons, licencia [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/deed.es).
- Imágenes de fondo del mapa (`fondo/`): ortofoto PNOA máxima actualidad cedida por © **Instituto Geográfico Nacional (IGN)** e imagen Sentinel-2 de verano de 2026 (contiene datos Copernicus Sentinel-2 modificados, © IGN), tomadas del WMS del IGN el 14 de diciembre de 2026.
- Mapa interactivo: [Leaflet](https://leafletjs.com/) (BSD-2-Clause). Tipografía: Schibsted Grotesk (SIL Open Font License 1.1). Las dos, alojadas en [`vendor/`](vendor/LEEME.md).

## Licencia

Desde la versión 1.2.0, los datos, la geometría, los textos y la documentación se distribuyen con licencia [Creative Commons Reconocimiento-CompartirIgual 4.0 Internacional](https://creativecommons.org/licenses/by-sa/4.0/deed.es) (CC BY-SA 4.0); texto completo en [`LICENSE`](LICENSE). La versión 4.0 cubre expresamente los derechos *sui generis* sobre bases de datos (sección 4 de la licencia), que protegen en la Unión Europea la extracción de partes sustanciales de las tablas y capas. Las versiones 1.0.0 y 1.1.0 se publicaron con CC BY-SA 3.0 y conservan esa licencia. La delimitación de barrios de Wikimedia Commons que incorpora el atlas mantiene su licencia de origen, CC BY-SA 3.0, cuya sección 4(b) permite distribuir adaptaciones con una versión posterior de la misma licencia. El código (`index.html`, `estilos.css`, `salida.css`, `js/`, `herramientas/` y `scripts/`) se distribuye desde la versión 1.1.0 con licencia MIT, en [`LICENSE-CODIGO`](LICENSE-CODIGO). `vendor/` conserva las licencias de sus autores. Los datos de terceros conservan las condiciones de sus fuentes, indicadas arriba.
