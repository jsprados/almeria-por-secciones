# Cadena reproducible de `datos/`

Con una sola orden descarga las tablas de origen, regenera con ellas los ficheros de `datos/` que cubre y los compara con los publicados, valor a valor y estado a estado. Cubre 374 de los 461 indicadores de la página, con todas sus fuentes (407 series): los del Atlas de distribución de renta de los hogares (ADRH), los del Censo Anual de Población y los del Padrón continuo, las densidades, el índice de nivel y trayectoria, el índice de precios del alquiler (IPVA), los alquileres de la base SERPAVI, las viviendas turísticas y, del IECA, el empleo y las pensiones (EPABRA) y la nacionalidad por país (SIMA). Lo demás se cargó una sola vez (ver «Lo que no cubre»).

`todo.py` no toca `datos/` ni la página: escribe en una carpeta de salida. `actualiza.py` lleva a `datos/` lo que cambia, y el flujo *Actualización de datos* lo hace en una rama con su pull request. Todo funciona con la biblioteca estándar de Python 3; solo los scripts que calculan con polígonos, en `scripts/atlas-auditoria5/`, necesitan shapely, pyproj y pyshp.

```
python3 construir/todo.py --crudos <carpeta> [--descargar [--forzar]] [--salida <carpeta>] [--esperadas <informe.json>] [--ieca <años>]
python3 construir/actualiza.py --salida <carpeta> [--escribe] [--informe <ruta sin extensión>]
```

- `--crudos`: las tablas del INE en JSON, con su número como nombre (`30842.json`…), la base SERPAVI (`serpavi.xlsx`), un libro por edición de viviendas turísticas (`vt_MAY2026.xlsx`…) y, del IECA, un fichero por fuente y año con las respuestas de sus consultas (`ieca_epabra_2025.json`, `ieca_sima_2025.json`). Con `--descargar` baja lo que falte y, con `--forzar`, todo. En esa carpeta queda `registro.json` con la dirección, la fecha, los bytes y la huella sha256 de cada fichero. Ni los ficheros de origen ni el registro van al repositorio.
- `--salida` (por omisión `salida_construir/`): los `datos/` generados, `informe_diferencias.md` e `informe_diferencias.json` y, si hacen falta, `pendientes.md` y `fallo.txt`.
- `--esperadas`: informe con diferencias ya presentadas al responsable; la orden termina con error solo si aparece otra. Sin el argumento, cualquier diferencia es error. La CI usa `construir/diferencias_presentadas.json`.
- `--ieca`: años anteriores de EPABRA y SIMA que hay que rehacer, separados por comas. Sin él, la cadena rehace el último y los que falten: el servidor tarda de dos a seis minutos por año si no atiende nada más, y bastante más si hay otra descarga a la vez. Los pasa la vigilancia cuando detecta una revisión.

| Código de salida de `todo.py` | Qué significa | Qué hace el flujo de GitHub |
|---:|---|---|
| 0 | Nada cambia | Nada, o renueva la referencia de la vigilancia |
| 1 | Hay diferencias con `datos/` | `actualiza.py`, comprobador y pull request en borrador |
| 3 | No ha podido terminar: falta una tabla, el INE ha cambiado una etiqueta o una estructura. El motivo, en `fallo.txt` | Incidencia y ejecución en rojo |
| 4 | Nada cambia, pero hay datos nuevos que no entran solos. Qué falta, en `pendientes.md` | Incidencia |

Resultado del 23-12-2026: 407 series, 1.562.556 celdas comparadas, 1.562.556 iguales.

## Qué entra solo y qué no

- **Una revisión** de valores ya publicados entra sola. El informe dice cuántos cambian, cuántos se quedan sin valor y en qué indicadores más.
- **Un año nuevo** del ADRH o del Censo entra solo si lo traen todas las tablas que cubren la serie, el seccionado que le corresponde ya está en `geo/` y, en cada una de esas tablas, los códigos con el año completo casan uno a uno con los dibujados en sección, distrito y municipio (`altas.py`). Si falla una condición, se queda fuera con su motivo y sus recuentos. Un valor oculto cuenta como publicado: si el año trae menos valores que el anterior, el informe lo dice y la decisión es de quien lo revisa.
- **Lo que no se reconoce para la cadena** (código 3): una etiqueta, una nota de secreto o de cota o una unidad que no es de las conocidas en `ine.py`, `adrh.py`, `censo.py` y `censo_seccion.py`, o unos recuentos del Censo que no suman el total. No se adivina: se mira qué ha cambiado el INE y se dice en el módulo.
- **Una edición nueva** de viviendas turísticas entra sola si sus códigos casan con un solo seccionado, sus secciones suman lo que el INE publica por distrito, municipio y provincia y el porcentaje municipal sigue saliendo de las viviendas del Censo de 2021 (`turisticas.py`).
- **Un año nuevo de SERPAVI** entra solo si sus códigos y sus sumas cuadran (`serpavi.py`).
- **Un año nuevo del IECA** llega como una consulta con otro número, que la cadena busca en el índice de cada actividad (`ieca.py`). El de EPABRA entra solo si trae todos los indicadores y sus secciones casan una a una con el seccionado de ese año, que tiene que estar cargado; sus topes se reconocen con las secciones de toda Andalucía. El de SIMA, si los países suman el total en cada sección y la población y la nacionalidad española son las del Censo Anual del INE, que tiene que haber entrado antes. Si un país que la página no da pasa de 1.000 residentes, el año entra igual y se avisa.
- **El Padrón continuo** no trae años nuevos: el INE dejó de publicarlo con los datos a 1 de enero de 2022. Sus recuentos por sección están en `insumos/padron.json` y la cadena no los vuelve a descargar; se rehacen los indicadores, porque la composición de un barrio o de una zona sí puede cambiar.
- El IPVA, SERPAVI, las viviendas turísticas, EPABRA y SIMA van aparte: si una de estas fuentes falla, sus ficheros se quedan como están, se dice en `pendientes.md` y el resto sigue.
- **Nada se borra.** `actualiza.py` se para sin escribir si lo generado no trae un nivel, una unidad o un año que está publicado, o si trae un indicador que `datos/` no tiene: uno nuevo entra a mano, con su método.

`actualiza.py` conserva la procedencia publicada (método, casado, notas) y cambia solo años, niveles, fechas, huellas, valores y cobertura. Después rehace lo que depende de los datos: el manifiesto, los controles que enseña Método (`datos/comprobaciones.json`), los ámbitos propios de las fuentes que no se vuelven a descargar y los compendios `ficha.json`, `extremos.json` y `zona.json`.

El flujo `.github/workflows/actualiza-datos.yml` hace las dos órdenes con ficheros recién descargados, pasa el comprobador y, si algo cambia, abre una pull request en borrador desde una rama `datos/actualizacion-<fecha>-<huella>` con el informe y lanza sobre ella Comprobaciones, Navegador y Cadena. Una sola a la vez. Lo lanza la vigilancia semanal (`vigila-fuentes.yml`) cuando detecta cambios, a mano o el día 3 de cada mes. Ni el flujo ni la fusión republican la página de claude.ai. `.github/workflows/cadena.yml` ejecuta `todo.py` en cada cambio de `construir/`, `datos/` o `geo/`, con los ficheros de origen en caché.

## Ficheros de origen

| Origen | Contenido | Ficheros de `datos/` |
|---|---|---|
| 30842 | ADRH: renta media y mediana | rnp, rnh, rbp, rbh, ruc, mduc; derivado rrh |
| 30843 | ADRH: fuentes de ingreso | fsal, fpen, fdes, fopr, fotr |
| 30844 | ADRH: umbrales fijos por sexo | u5, u75, u10 y sus versiones H y M |
| 30845, 30846 | ADRH: umbrales fijos por sexo y edad; por sexo y nacionalidad | cruces xu* |
| 30847 | ADRH: umbrales relativos | r40, r50, r60, r140, r160, r200 |
| 30848, 30849 | ADRH: umbrales relativos por sexo y edad; por sexo y nacionalidad | cruces xr*, n60e, n60x; derivados bpn, bps |
| 30850 | ADRH: indicadores demográficos | pob, edad, m18, m65a, thog, unip, ext (100 menos el % de población española); derivado den |
| 37680 | ADRH: índice de Gini y P80/P20 | gini, p8020 |
| 53688, 53689, 53690, 53776 | ADRH: resultados nacionales, por comunidades y provincias | valor de la provincia, cuando el INE lo publica |
| 69106, 69107, 69109 | Censo Anual: población por sexo y nacionalidad, país de nacimiento y edad | cpob, cext, cmasc, cnx, cm15, cm65, cenv, cdep; derivado cden; `perfil.json` |
| 66474, 66475 | Censo Anual: país de nacimiento y de nacionalidad | grupos de nacionalidad, segregación y cocientes de localización |
| 69108 | Censo Anual: lugar de nacimiento respecto a la residencia | ln* |
| 70513 | Censo Anual: año de llegada a España | cl* |
| 66637 a 66640 | Censo Anual: estudios y relación con la actividad | ced*, ca* |
| 70022 a 70024 | Censo Anual: ocupación, rama y situación profesional | coprof, coelem, cr*, cspro |
| Tablas PC-Axis 0401, 0402, 0403, 0405 y 0406 de cada año, de 2011 a 2022 (no se vuelven a descargar) | Padrón continuo por secciones: edad, nacionalidad, lugar y país de nacimiento | pd* (29 series en 10 paquetes `padron_*`) |
| 59058, 59060, 59061 | IPVA | ipva, ipvav |
| Base SERPAVI (xlsx) | Ministerio de Vivienda: alquiler de vivienda habitual | alqc_*, alqu_* |
| 39363, 39366 y tabla 5 (un xlsx por edición) | Viviendas turísticas, estadística experimental del INE | vtn, vtpl, vtpv, vtp, vtd |
| EPABRA (cuatro consultas BADEA por año) | IECA: empleo registrado, desempleo, pensiones y estudios por sección | ides, idld, iemp… (15) |
| SIMA (una consulta BADEA por año) | IECA: Censo Anual por sección y país de nacionalidad | np*, nd*, ni*, nq* (104) |

## Módulos

| Módulo | Qué hace |
|---|---|
| `todo.py` | La orden completa: descarga, construcción, comparación e informe |
| `actualiza.py` | Lleva a `datos/` lo que cambia, con salvaguardas |
| `ine.py` | Descarga con reintentos y huella; lectura de series; los cinco estados desde el campo Notas; códigos como texto |
| `libro.py` | Lectura de libros xlsx grandes sin cargarlos enteros |
| `altas.py` | Años ya casados y años nuevos: condiciones para que entren solos |
| `agregados.py`, `grupos.py` | Ámbitos propios: pertenencia de cada año, regla 4 (cotas y ocultos fuera, 95 % de cobertura; por debajo, «≤» o «≥» si todas las unidades que pesan tienen dato o una cota del mismo signo) y ponderadores; `grupos.py`, la población de cada grupo de sexo, edad o nacionalidad, del Padrón o del Censo |
| `adrh.py`, `derivados.py` | ADRH y sus derivados (rrh, bpn, bps) |
| `censo.py`, `censo_seccion.py` | Censo Anual: población y los demás bloques; perfil demográfico |
| `padron.py` | Padrón continuo, 2011-2022, con las fórmulas del Censo Anual, y su distancia con el Censo en 2021 |
| `densidad.py` | den, cden y pdden, con la superficie de cada seccionado: en barrios, zonas de la capital y zonas ERACIS, la de sus secciones enteras |
| `trayectoria.py` | Índice propio de nivel y trayectoria, en todos los niveles |
| `ipva.py`, `serpavi.py`, `turisticas.py`, `ieca.py` | Las fuentes que van aparte. `ieca.py --fuente epabra --anios 2016-2025 --descargar --crudos <carpeta>` comprueba además que años ya cargados se rehacen sin diferencias |
| `epabra.py` | Agregados propios de EPABRA, que el IECA publica solo por sección y como tasas: cada una, con la población de su grupo como peso |
| `urbanizacion.py` | Grado de urbanización en los ámbitos que reúnen secciones, con la población de la malla y la regla de Eurostat |
| `censo_medida.py` | Consultas a medida del Censo de 2021: umbrales propios y suma de los ámbitos propios |
| `ambitos.py` | Ámbitos propios de las fuentes que se cargaron una sola vez, a partir de los recuentos por sección de `datos/`: nacionalidad por país y pirámide de población del Padrón, establecimientos, consultas a medida del Censo de 2021 (hogares, residencia, empleo y vivienda) y elecciones |
| `controles.py`, `compendios.py` | Controles que enseña Método; `ficha.json`, `extremos.json` y `zona.json` (lo que necesita la zona a medida: superficies de cada seccionado y equivalencia de sus secciones con las de hoy) |
| `manifiesto.py` | Entradas del manifiesto de las fuentes de la cadena |
| `escritura.py`, `compara.py` | Procedencia y paquetes; comparación con `datos/` e informe |
| `d4_no_calculable.py` | Comprobación suelta del estado `no_calculable` en los cocientes del Censo |

Los scripts con los que se construyó cada fichero la primera vez están archivados en [`scripts/`](../scripts/LEEME.md).

## Insumos territoriales

No salen de las tablas; la cadena los lee del repositorio.

| Fichero | Contenido | Lo escribe |
|---|---|---|
| `datos/unidades.json` | Pertenencia de cada sección y municipio a los ámbitos propios, con el seccionado de 2026, y superficie | Fases territoriales; superficies, `scripts/atlas-auditoria5/superficies_unidades.py` |
| `datos/manifiesto.json` | Seccionado con el que casa cada año de cada fuente | La cadena, al dar de alta un año |
| `geo/seccion_anual.json`, `geo/distrito_anual.json`, `geo/seccion_2026.json` | Códigos y contornos de cada seccionado cargado (2011 a 2024 y 2026) | `scripts/atlas-auditoria5/geometria_anual.py` |
| `insumos/territorio_anual.json` | Por seccionado, las secciones que componen cada barrio, zona de la capital, zona ERACIS, centro de servicios sociales y arciprestazgo partido; las que cruzan un límite, con la población que queda a cada lado, y la equivalencia de cada sección con las de 2026 | `scripts/atlas-auditoria5/territorio_anual.py` |
| `insumos/superficies.json` | Superficie de secciones y distritos en cada seccionado, sin simplificar | `scripts/atlas-auditoria5/superficies.py` |
| `insumos/contorno_2016_2026.json` | Superficie común de cada unidad de 2026 con la de 2016 | `scripts/atlas-auditoria5/contorno_2016_2026.py` |
| `insumos/asignacion_capital_p07.json` | Secciones de los cuatro centros de servicios sociales de la capital, con su peso de superficie, y su validez por seccionado (fuente: Ayuntamiento de Almería) | Fase P07 |
| `insumos/padron_grupos.json` | Población por sexo y grupos quinquenales de edad de cada sección en el Padrón de 2022, el año que no está en `datos/perfil_padron.json` | `scripts/atlas-agregados-pendientes/padron_grupos.py` |
| `insumos/degurba_2024.json` | Población de cada sección por tipo de celda de la malla DEGURBA de 250 m (IECA) | `scripts/atlas-agregados-pendientes/degurba_secciones.py` |
| `insumos/padron.json` | Los 22 recuentos por sección y año del Padrón continuo, contrastados con las tablas municipales del INE | `scripts/atlas-auditoria5/padron_recuentos.py` |
| `insumos/censo_medida_2021.json` | Recuentos por municipio y sección de las consultas a medida del Censo de 2021 (hogares, personas, ocupados y viviendas) | `scripts/atlas-auditoria5/carga_censo_medida.py` |
| `insumos/viviendas_2011.json` | Viviendas familiares del Censo de 2011 por municipio (tabla 9mun04), denominador de la vivienda turística hasta febrero de 2023 | `scripts/atlas-agregados-pendientes/viviendas_2011.py` |
| `insumos/vivienda_2021.json` | Viviendas familiares del Censo de 2021 por sección, de la consulta a medida del INE | `scripts/atlas-auditoria5/vivienda_2021.py` |

## Un seccionado nuevo

El INE publica un seccionado cada año y la vigilancia avisa cuando está. Las secciones nuevas o partidas hay que mirarlas antes de que entre ningún dato que las use, así que este paso no es automático. Con los zip del seccionado nuevo y de los ya cargados en una carpeta (`https://www.ine.es/prodyser/cartografia/seccionado_<año>.zip`):

1. `geometria_anual.py CARPETA . AÑO`: añade el año a `geo/` y al manifiesto.
2. `superficies.py CARPETA construir/insumos/superficies.json AÑO`.
3. `territorio_anual.py CARPETA . 2026 AÑO`: dice qué barrios y zonas se siguen componiendo con secciones enteras y, si alguna cruza un límite, a qué unidad va y cuánta población queda del otro lado. Conserva los años ya calculados, salvo que haya cambiado una delimitación o el seccionado de referencia: entonces pide pasarlos todos.
4. `python3 construir/todo.py …`: los años que esperaban ese seccionado entran con su propio casado.

Los tres scripts están en `scripts/atlas-auditoria5/`. Si además el seccionado nuevo pasa a ser el de referencia del mapa, hay que rehacer `datos/unidades.json` (asignación de las secciones nuevas a barrio, zona de servicios sociales, zona ERACIS y arciprestazgo), los cambios de contorno (`scripts/atlas-series-robustas`) y el callejero (`scripts/atlas-callejero/genera_callejero.py`). Esa asignación es una decisión, no un cálculo.

## Lo que no cubre

- **Otras series del IECA**: la nacionalidad por país del Padrón (SIMA, 2011-2020) y el grado de urbanización, que están cerradas, y los establecimientos, que salen de situar cada empresa del Directorio en su sección (`scripts/atlas-ieca/`). La vigilancia repite las consultas de las dos primeras y avisa cuando el Directorio cumple un año sin revisar. `ambitos.py` sí rehace sus ámbitos propios.
- **Consultas a medida del Censo de 2021** (vivienda, hogares, estado civil, residencia anterior, empleo temporal y lugar de trabajo; 25 indicadores): el INE redondea al azar cada ejecución, así que se publica una sola, archivada; no cambian. Los 21 últimos los bajan y cargan `baja_censo_medida.py` y `carga_censo_medida.py`, en `scripts/atlas-auditoria5/`; `censo_medida.py` forma sus ámbitos propios.
- **Elecciones**: cada convocatoria se carga una vez (`scripts/atlas-p10` a `atlas-p12`; municipales de 2027, en preparación).
- La procedencia se escribe, pero no entra en la comparación.
