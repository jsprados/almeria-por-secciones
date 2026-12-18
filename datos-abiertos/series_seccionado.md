# Series robustas por sección: clases y equivalencias entre seccionados

Seccionado cedido por el Instituto Nacional de Estadística. Fuente: INE, seccionado censal, API Features (`https://www.ine.es/geoserver/ogc/features/v1/collections/WMS_INE_SECCIONES_G01:<colección>`), colecciones `Secciones_2014` a `Secciones_2025` y `SU.VectorStatisticalUnit` (2026), polígonos sin simplificar, sin los polígonos de tipo DISTRITO como secciones. Fecha de consulta, número de páginas y SHA-256 de cada página: `procedencia.colecciones` de [`datos/cambios_seccionado.json`](../datos/cambios_seccionado.json). Los crudos no se guardan en el repositorio. Script: [`scripts/atlas-series-robustas/scripts/`](../scripts/atlas-series-robustas/scripts/).

## Criterio

Para cada código (sección `CUSEC` o distrito `CUDIS`) y cada seccionado de 2015 a 2026, respecto al del año anterior (el de 2015, respecto al de 2014):

| Clase | Regla |
| --- | --- |
| `igual` | 1 − IoU < 0,00001 |
| `cambio` | 1 − IoU ≥ 0,00001 |
| `nueva` | el código no estaba en el seccionado anterior |
| `suprimida` | el código estaba en el seccionado anterior y ya no está |

IoU (índice de Jaccard) = superficie común / superficie de la unión, en ETRS89 / UTM 30N (EPSG:25830). El umbral cae en un hueco de los datos: de los 720 pares de polígonos de un mismo código que no son idénticos coordenada a coordenada, 543 difieren en menos de una millonésima (redondeo de coordenadas) y 177 en una cienmilésima o más (retoques del límite); ninguno queda entre ambos valores. El script se detiene si el hueco deja de existir.

**Serie robusta**: la unidad está en los doce seccionados de 2015 a 2026 y es `igual` en todos los años de 2016 a 2026 (la clase de 2015 frente a 2014 no cuenta). Recuento en `resumen` de `datos/cambios_seccionado.json`, también con criterios menos estrictos (0,1 %, 1 % y 10 %) como sensibilidad.

## Ficheros

- `series_seccionado.csv`: una fila por nivel, código y seccionado en que el código existe o acaba de desaparecer. Columnas: `nivel` (seccion, distrito), `codigo`, `seccionado`, `clase`, `iou` (vacío en nueva y suprimida), `diferencia_m2` (superficie de la unión menos la común, en m²), `serie_robusta_2015_2026` (si, no).
- `equivalencias_seccionado.csv`: para cada par de seccionados seguidos, cada pareja de códigos (anterior, nuevo) cuyos polígonos comparten 1 m² o más, cuando al menos uno de los dos es `cambio`, `nueva` o `suprimida`. Columnas: `nivel`, `seccionado_anterior`, `seccionado`, `codigo_anterior`, `codigo`, `superficie_comun_m2`, `cuota_del_anterior` y `cuota_del_nuevo` (superficie común entre la del polígono anterior o la del nuevo).

## Cautelas

- Las cuotas son de superficie. No sirven para repartir población ni ningún otro valor entre secciones: hacerlo sería estimar, y la población no se reparte dentro de una sección como la superficie.
- Qué seccionado casa con cada año del dato: el Atlas de renta del año t, con el del año t+1; el Censo a 1 de enero del año t, con el del año t (pestaña Método, Casado de códigos). La página dibuja con el de 2026 lo que casa con el de 2025, que no carga; entre ambos cambian tres contornos de sección, en El Ejido.
