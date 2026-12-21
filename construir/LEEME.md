# Cadena reproducible de `datos/`

Regenera los ficheros de `datos/` desde las tablas de origen con una sola orden y los compara con los publicados valor a valor y estado a estado. **Fase 1: el Atlas de distribución de renta de los hogares (ADRH) del INE. Fase 2: el bloque de población del Censo Anual de Población (tablas 69106, 69107 y 69109).** `todo.py` no toca `datos/` ni la página: escribe en una carpeta de salida. `actualiza.py` lleva a `datos/` lo que cambia, y el flujo *Actualización de datos* lo hace en una rama con su pull request.

```
python3 construir/todo.py --crudos <carpeta> [--descargar] [--salida <carpeta>] [--esperadas <informe.json>]
```

- `--crudos`: tablas del INE en JSON, con su número como nombre (`30842.json`…). Con `--descargar`, la orden baja las que falten de `https://www.ine.es/jaxiT3/files/t/es/json/<id>.json`. En esa carpeta queda `registro.json` con la URL, la fecha, los bytes y la huella sha256 de cada tabla. Ni las tablas ni el registro van al repositorio.
- `--salida` (por omisión `salida_construir/`): `datos/` generados (175 indicadores en 67 ficheros, con los cruces en sus 27 paquetes `cruce_*`), `informe_diferencias.md` e `informe_diferencias.json`.
- `--esperadas`: informe con diferencias ya presentadas al responsable; la orden termina con error solo si aparece otra. Sin el argumento, cualquier diferencia es error. La CI usa `construir/diferencias_presentadas.json`.
- Códigos de salida: 0 sin diferencias, 1 diferencias, 4 años nuevos en las tablas de origen que la cadena no conoce (hay que casarlos antes con su seccionado; la cadena no los añade sola).

Resultado del 21-12-2026 sobre main f165483 (página v 1797662485-97b3): 183 indicadores, 453.288 celdas comparadas, 453.112 iguales. Las 176 diferencias están todas en la zona ERACIS de los umbrales fijos `u5`, `u75` y `u10`: la fase P10 los dejó solo con valor en 2024 y con `sin_dato` en los años en que el seccionado no conserva la zona; la cadena aplica la regla de barrio y comarca (valor en 2015-2023 si el seccionado conserva la zona y la cobertura llega al 95 %; `no_procede` si no la conserva). Están en `diferencias_presentadas.json` y corregirlas en la página necesita el sí del responsable.

## Actualizar `datos/`

```
python3 construir/todo.py --crudos <carpeta> --descargar --forzar --salida salida_construir
python3 construir/actualiza.py --salida salida_construir [--escribe]
```

`actualiza.py` conserva la procedencia publicada (textos de método, casado, notas) y cambia solo años, niveles, fecha de consulta, fichero de origen y huellas, los valores y la cobertura; en el manifiesto, años, último año y consulta. No escribe nada si lo generado borraría un nivel o una unidad publicada, o si trae un indicador que `datos/` no tiene (eso entra a mano, con su método).

El flujo `.github/workflows/actualiza-datos.yml` hace las dos órdenes con tablas recién descargadas, pasa el comprobador y, si algo cambia, abre una pull request en borrador desde una rama `datos/actualizacion-<fecha>` con el informe, y lanza sobre ella Comprobaciones y Navegador. Una sola PR de datos abierta a la vez. Lo lanza la vigilancia semanal (`vigila-fuentes.yml`) cuando detecta cambios, a mano o el día 3 de cada mes. Con un año nuevo o una salvaguarda, abre una incidencia y no escribe. Ni el flujo ni la fusión republican la página de claude.ai.

La CI (`.github/workflows/cadena-adrh.yml`) ejecuta la orden con las tablas en caché o descargadas y sube el informe y el registro como artefacto.

## Tablas

| Tabla | Contenido | Ficheros |
|---|---|---|
| 30842 | Renta media y mediana | rnp, rnh, rbp, rbh, ruc, mduc; derivado rrh |
| 30843 | Fuentes de ingreso | fsal, fpen, fdes, fopr, fotr |
| 30844 | Umbrales fijos por sexo | u5, u75, u10 y sus versiones H y M |
| 30845, 30846 | Umbrales fijos por sexo y edad; por sexo y nacionalidad | cruces xu* (2024) |
| 30847 | Umbrales relativos | r40, r50, r60, r140, r160, r200 |
| 30848, 30849 | Umbrales relativos por sexo y edad; por sexo y nacionalidad | cruces xr* (2024), n60e, n60x; derivados bpn, bps |
| 30850 | Indicadores demográficos | pob, edad, m18, m65a, thog, unip, ext (100 menos el % de población española) |
| 37680 | Índice de Gini y P80/P20 | gini, p8020 |
| 69106 | Censo Anual: población por sexo y nacionalidad | cpob, cext, cmasc |
| 69107 | Censo Anual: población por sexo y país de nacimiento | cnx |
| 69109 | Censo Anual: población por sexo y edad | cm15, cm65, cenv, cdep |
| 53688, 53689, 53690, 53776 | Resultados nacionales, por comunidades y provincias | valor de la provincia de Almería, cuando el INE lo publica |

## Módulos

| Módulo | Qué hace | Sustituye a |
|---|---|---|
| `ine.py` | Descarga con reintentos y huella; lectura de series; cinco estados desde el campo Notas; códigos como texto | `load30850.py`, `estado()` de `build_adrh2.py` y `cruces_explore.py` |
| `adrh.py` | Catálogo fichero → tabla y filtro; niveles que publica el INE (sección, distrito, municipio) y provincia de las tablas nacionales; aviso si la etiqueta de unidad del INE contradice la definición; retirada de Darrícal (04039), que el INE lista sin ningún dato | `atlas-sid/build_30850.py`, `build_adrh2.py`, `build_cruces.py`, `atlas-provincia/integra_provincia.py`, `derivados_provincia.py` (ext) |
| `censo.py` | Bloque de población del Censo Anual: recuentos de sección, municipio y provincia del INE, distrito como suma de secciones, ámbitos propios sumando recuentos y cociente después; denominador 0 como `no_calculable` | `atlas-sid/build_censo.py` y las partes de población del Censo de las fases de agregados |
| `actualiza.py` | Lleva a `datos/` lo regenerado que cambia, con salvaguardas | — |
| `agregados.py` | Agregados propios con la regla 4 en los once ámbitos propios (zona ERACIS incluida, con la validez por seccionado de `datos/cambios_seccionado.json`); el ADRH llega a ERACIS solo en los 14 indicadores que publica la página (`ERACIS_PUBLICADO` en `todo.py`); validez por seccionado de las unidades que parten Almería capital | `atlas-sid/build_adrh2_write.py`, `build_arc_adrh.py`, `atlas-p09/p09_regla4.py` y `pipeline_herencia/`, `atlas-agregados/motor.py` y `genera_adrh.py`, las partes ADRH de `atlas-p06`, `atlas-p07`, `atlas-p08` y `atlas-barrios` |
| `derivados.py` | rrh, bpn, bps | `atlas-oda/build_oda.py`, `build_rrh.py` |
| `escritura.py` | Procedencia, paquetes de cruces | `atlas-github/empaqueta_cruces.py` |
| `compara.py` | Comparación con `datos/` e informe | — |
| `manifiesto.py` | Entradas del manifiesto de la fuente adrh, comparadas con las de main | `scripts/manifiesto.py`, que no se conservó |
| `d4_no_calculable.py` | Estado `no_calculable` en los cocientes del Censo con denominador 0 | `scripts/d4_no_calculable.py`, que no se conservó |

Los scripts de `scripts/atlas-sid` que no tratan el ADRH (`build_sid.py`, `build_censo.py`, `build_geo_hist.py`) son de fases posteriores de la cadena: unidades y superficies, Censo y seccionados.

## Insumos territoriales

No salen de las tablas del ADRH; la cadena los lee del repositorio:

- `datos/unidades.json`: pertenencia de cada sección y municipio a los ámbitos propios (seccionado de 2026).
- `datos/manifiesto.json`: casado de cada año del Atlas con su seccionado (el dato del año t con el seccionado t+1; 2021 y 2022 con el de 2023; 2024 con el de 2026).
- `geo/seccion_anual.json` y `geo/seccion_2026.json`: códigos de sección de cada seccionado.
- `construir/insumos/asignacion_p06.json`: zonas y áreas de servicios sociales (BOJA) y, por seccionado, las secciones de Almería capital que no conservan su contorno respecto a la tabla puente de 2025 (tolerancia 1 %). Copia de la salida de la fase P06.
- `construir/insumos/asignacion_capital_p07.json`: secciones de los cuatro centros de servicios sociales de Almería capital, con sus pesos de prorrateo por superficie, y de las 40 zonas de la capital, con su validez por seccionado. Copia de la salida de la fase P07; fuente citada en el propio fichero (Ayuntamiento de Almería).

## Fuera de esta fase

- Del Censo Anual: densidad (`cden`), país de nacimiento y de nacionalidad (66474, 66475), lugar de nacimiento (69108), año de llegada (70513), estudios y actividad (66637 a 66640), ocupados (70022 a 70024) y `perfil`.
- IECA (EPABRA, SIMA, SERPAVI, Directorio), viviendas turísticas, elecciones y DEGURBA.
- `den` (densidad): necesita la superficie de cada unidad en el seccionado de cada año, sin simplificar; `geo/` guarda polígonos simplificados.
- `itniv`, `itdif`, `ittipo`: combinan el ADRH con EPABRA (IECA).
- `perfil`, `ficha`, `extremos`, `comprobaciones`: compendios de varios ficheros.
- La procedencia y la cobertura de los agregados se escriben, pero no entran en la comparación: en main tienen formas distintas según la fase que las escribió.
