# Scripts de construcción

Esta carpeta reúne los scripts con los que se construyeron `datos/` y `geo/` desde el 5 de diciembre de 2026, por fases. La página no los usa.

**Estado: archivo.** Los datos que se actualizan (Atlas de renta, Censo Anual, Padrón, densidades, trayectoria, índice de precios del alquiler, alquileres, viviendas turísticas, empleo y pensiones, y nacionalidad por país: 374 de los 461 indicadores) los regenera con una orden la cadena de [`construir/`](../construir/LEEME.md), que reescribe sin rutas absolutas lo que estos scripts hacían. Lo demás se cargó una vez con el script de su fase. Cada script está tal como se ejecutó, en una carpeta con el nombre de su fase (`atlas-sid`, `atlas-p06`…); muchos escriben sobre una copia del sitio de la fase anterior y 53 de los 200 llevan rutas absolutas del entorno en que se ejecutaron. Los que se siguen usando son los de `atlas-auditoria5` (territorio y superficies, al cargar un seccionado nuevo), `atlas-series-robustas`, `atlas-callejero` y `atlas-p14`.

`INDICE.json` da, para cada script, su huella sha256, su primera línea de descripción y los ficheros de `datos/` y `geo/` que nombra. Que un script nombre un fichero no prueba que lo genere: puede solo leerlo. Se rehace con `python3 herramientas/indice_scripts.py --escribe`, y el comprobador avisa (regla A06) cuando no está al día.

Las tablas originales del INE, del IECA, del Ministerio del Interior y del SIEL no están en el repositorio por su tamaño. Los scripts las leen con el nombre con que se aportaron, por ejemplo `30842.json` (tabla 30842 del INE, descarga `DATOS_TABLA/30842?tip=AM`). La procedencia de cada fichero de `datos/` da la tabla, la fecha de consulta y, si existe, la huella de los crudos (`sha256_crudos`).

## Fases, en el orden en que se aplicaron

| Carpeta | Qué construye |
|---|---|
| `atlas-menu` | Primer borrador: renta 30842 por sección, municipio y distrito (sustituido por `atlas-sid`) |
| `atlas-sid` | Base del sitio: ADRH (30842, 30843, 30844, 30847, 30849, 30850, 37680), Censo Anual (69106, 69107, 69109, 66475), comarca y arciprestazgo, agregados propios, seccionados anuales 2016-2024 (`build_geo_hist.py`) |
| `atlas-p05` | Contrato de datos: esquemas JSON, `valida_datos.py` y partición de la página en módulos JS (`partir.mjs`, `izado.mjs`) |
| `atlas-p06`, `atlas-p07` | Áreas y zonas de servicios sociales; centros y zonas de Almería capital |
| `atlas-p08`, `atlas-p08-salud` | Partidos judiciales; distritos sanitarios y zonas básicas de salud |
| `atlas-p09` | Regla 4 (cotas y ocultos fuera de los agregados, cobertura mínima del 95 %); `pipeline_herencia/` guarda las copias parcheadas de los scripts anteriores |
| `atlas-p10`, `atlas-p11`, `atlas-p12` | Elecciones: generales (IECA y después Interior por mesa), municipales y europeas, autonómicas (SIEL) |
| `atlas-barrios` | Barrios de Almería capital desde el plano de Wikimedia Commons: georreferencia, asignación sección-barrio y agregados |
| `atlas-p22-selector` | Extremos garantizados por cota (excepción D2) |
| `atlas-auditoria`, `atlas-auditoria2` | Correcciones de las auditorías: almacén anual de geometría (`t02_almacen.py`), controles y `ficha.json` |
| `atlas-oda` | Vulnerabilidad y riesgo de pobreza (`rrh`) |
| `atlas-mojonera` | Segregación por nacionalidad (66475) |
| `atlas-llegada` | Año de llegada a España (70513) |
| `atlas-vivtur` | Viviendas turísticas (INE, tabla 5) |
| `atlas-ieca` | IECA: cliente BADEA, EPABRA (empleo y pensiones), SERPAVI (alquiler), SIMA (nacionalidad), Directorio de establecimientos (actividad) |
| `atlas-estudios` | Estudios y actividad (Censo 66637 a 66640), empaquetados en `censo_666xx.json` |
| `atlas-censo1412` | Lugar de nacimiento del INE (69108, con 2026) y ocupados (70022 a 70024), empaquetados en `censo_700xx.json` |
| `atlas-agregados` | Agregados ampliados en niveles propios (umbrales, fuentes de ingreso, cruces, segregación) y `manifiesto_nuevo.py` |
| `atlas-github` | Grado de urbanización oficial del IECA por municipio y provincia (`dgm1`, `dgm2`, `dgmcu`, `dgmau`, `dgmru`), con el contraste frente a la clasificación propia por sección y frente a Eurostat (LAU 2024); y `empaqueta_cruces.py`, que agrupa los 135 cruces `x*.json` en 27 paquetes `cruce_<umbral><sexo>.json` para no pasar de 512 ficheros en el artefacto |
| `atlas-umbrales-sexo` | Umbrales fijos por sexo (tabla 30844; provincia, 53690), con el control de que el total reproduce los ficheros de ambos sexos |
| `atlas-trayectoria` | Índice de nivel y trayectoria por sección (`itniv`, `itdif`, `ittipo`) |
| `atlas-cambios` | Cambios de contorno de secciones y distritos entre seccionados (`cambios_seccionado.json`), que marca el gráfico de evolución |
| `atlas-provincia` | Provincia publicada por el INE en el Atlas (tablas 53688, 53689, 53690 y 53776): índice de Gini, razón P80/P20 y renta mediana por unidad de consumo, que la página no agrega, y, con `--sustituye-agregados`, las rentas medias, los indicadores demográficos y los umbrales fijos (el agregado propio anterior queda en la procedencia); regenera `ficha.json`. Se puede repetir con los mismos ficheros |
| `atlas-p08-vivienda` | Vivienda (Censo de Población y Viviendas 2021, consulta a medida del INE): viviendas no principales y régimen de tenencia de las principales (`vnp`, `vprop`, `valq`, `votr`) en `censo_viv21.json`. Las consultas archivadas no están en el repositorio; su huella sha256 va en la procedencia |
| `atlas-p09-vulnerabilidad` | Capa histórica del Catálogo de Barrios Vulnerables 2011 y de Barrios de Inmigración 2011 (Ministerio de Vivienda y Agenda Urbana, OVU) en `geo/bbvv_2011.json`: secciones de cada área extraídas de los PDF de Andalucía y unidas sobre el seccionado del Censo 2011. Los PDF no están en el repositorio; su enlace y su sha256 van en la procedencia |
| `atlas-p10-eracis` | Zonas desfavorecidas de la ERACIS (Junta de Andalucía): `build_eracis.py` genera `datos/agrupaciones_desactivadas.json` (11 zonas, planes locales y motivo de que el nivel esté desactivado); `roquetas_eracis.py` casa las 15 secciones del plan de Roquetas de Mar con el seccionado 2018. `INFORME_P10_ERACIS.md` resume la búsqueda |

| `atlas-p10-eracis/nivel` | Nivel zona ERACIS: secciones de cada una de las 11 zonas con el callejero del INE (`e_asignacion.py`), agregados, registro y ficha |
| `atlas-p14` | Glosario único `datos/glosario.json`: los términos y sus definiciones se escriben en `glosario_fuente.py` |
| `atlas-series-robustas` | Cambios de contorno de cada sección y distrito con los seccionados sin simplificar (`cambios_seccionado.json`) y tablas de `datos-abiertos/`; sustituye a `atlas-cambios` |
| `atlas-desfase-censo` | Control, sin datos: población del Atlas del año t frente al Censo a 1 de enero de t+1 |
| `atlas-auditoria4` | Zona ERACIS en todos los indicadores que llegan a barrio, elecciones en los ámbitos propios que parten municipios e índice de precios del alquiler (IPVA) |
| `atlas-callejero` | Callejero del Censo Electoral del INE para «Buscar la sección de una calle» (`callejero.json`) |
| `atlas-auditoria5` | Seccionados completos de 2011 a 2026: contornos, superficies sin simplificar y pertenencia anual a barrio, zona de la capital, zona ERACIS y arciprestazgo; alquiler desde 2011; Padrón continuo de 2011 a 2022; empleo, pensiones y nacionalidad por país del IECA dentro de la cadena; nombres de lugar. Lo que hace cada script, en su [`LEEME.md`](atlas-auditoria5/LEEME.md) |
| `atlas-agregados-pendientes` | Revisión de lo que no se agregaba: viviendas de 2011 por municipio, población del Padrón de 2022 por edad, malla del grado de urbanización, europeas de 2024 por sección, textos de procedencia y control del mínimo de 100 personas en segregación. Lo que hace cada script, en su [`LEEME.md`](atlas-agregados-pendientes/LEEME.md) |

`atlas-ieca/tests/test_badea.py` son las ocho pruebas del cliente BADEA contra la API real. Piden `pytest`, `PyYAML`, red y el catálogo de su fase: `config/ieca_consultas_p1.yaml`, copiado como `config/ieca_consultas.yaml`.

## Lo que falta

- Grado de urbanización por sección, clasificación propia (`ideg1`, `ideg2`, `idgau`, `idgcu`, `idgru`): no hay script en el proyecto. El municipal oficial sí (`atlas-github`).
- `scripts/manifiesto.py`, con el que se hizo el primer manifiesto: no se conservó. `construir/manifiesto.py` rehace las entradas de los indicadores de la cadena; las de las demás fuentes se escribieron en su fase y no cambian solas.
- Las 67 láminas de `fondo/` y su `indice.json`: no hay script.
- `d4_no_calculable.py`: reconstruido en `construir/d4_no_calculable.py` (comprobado con la tabla 69109 en cm15, cm65, cdep y cenv; cmasc, cext y cnx necesitan 69106 y 69107).
- `comprobar_clases.cjs`, citado en fases anteriores: no está.

El control vigente del repositorio es `herramientas/comprueba_repositorio.py`, que avisa (regla A04) de cada script que `datos/` nombra y no está en `scripts/`, `herramientas/` ni `construir/`. Los `valida_datos.py` de esta carpeta son las versiones de cada fase, con esquemas anteriores a los niveles y estados añadidos después.
