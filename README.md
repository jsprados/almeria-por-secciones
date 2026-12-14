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
[![Licencia](https://img.shields.io/badge/licencia-CC_BY--SA_3.0-lightgrey)](LICENSE)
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
| Renta y desigualdad | INE, Atlas de distribución de renta de los hogares (ADRH), tablas 30842 a 30850 y 37680 | 2015-2024 |
| Población | INE, Censo Anual de Población | 2021-2026 |
| Población (series del IECA) | IECA, SIMA: Censo Anual por secciones (2021-2025) y Padrón municipal por secciones (2016-2020) | 2016-2025 |
| Empleo, pensiones y nacionalidad | IECA, Explotación estadística del Padrón y registros administrativos de Andalucía (EPABRA) | 2016-2024 |
| Alquiler | Ministerio de Vivienda y Agenda Urbana, SERPAVI, vía IECA (SIMA) | 2022-2024 |
| Viviendas turísticas | INE, estadística experimental de viviendas turísticas, tabla 5 | 2021-2026 |
| Actividad económica | Agregado propio a partir del Directorio de empresas y establecimientos con actividad económica en Andalucía (IECA) | 2024 |
| Grado de urbanización | Clasificación propia a partir de la malla DEGURBA de 250 m del IECA | 2024 |
| Elecciones generales, municipales y europeas | Ministerio del Interior, resultados por mesa agregados a sección | 2016-2024 |
| Elecciones autonómicas | Junta de Andalucía, Sistema de Información Electoral de Andalucía (SIEL) | 2018, 2022 y 2026 |
| Barrios de la capital | Wikimedia Commons, *Zonas Almería* (Miguillen, 2010) | 2010 |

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
├── js/               # lógica: mapa, fichas, rankings, evolución, elecciones, método
├── datos/            # un .json por indicador + manifiesto.json
├── geo/              # geometrías de cada escala territorial
└── fondo/            # índice y 67 teselas .webp de fondo cartográfico
```

Sin dependencias que instalar ni paso de compilación: Leaflet 1.9.4 se carga desde cdnjs.

## Uso en local

La página lee sus datos con `fetch`, así que hay que servirla desde un servidor web y no abrir `index.html` directamente:

```bash
git clone https://github.com/jsprados/almeria-por-secciones.git
cd almeria-por-secciones
python3 -m http.server 8000
# abre http://localhost:8000
```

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
- Mapa interactivo: [Leaflet](https://leafletjs.com/) (BSD-2-Clause).

## Licencia

El contenido de este repositorio se distribuye con licencia [Creative Commons Reconocimiento-CompartirIgual 3.0](https://creativecommons.org/licenses/by-sa/3.0/deed.es) (CC BY-SA 3.0), la misma que la delimitación de barrios de Wikimedia Commons que incorpora. Texto completo en [`LICENSE`](LICENSE). Los datos de terceros conservan las condiciones de sus fuentes, indicadas arriba.
