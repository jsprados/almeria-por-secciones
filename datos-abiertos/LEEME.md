# Datos abiertos de *Almería por secciones*

Paquete de datos del atlas para investigar: los mismos valores que muestra la página, en formato largo, con su estado, su origen y su fuente. Lo genera `scripts/atlas-datos-abiertos/` desde `datos/` y `geo/`, sin calcular nada nuevo: cada fila de los CSV es una celda de un fichero de `datos/`, y `comprueba_datos_abiertos.py` lo verifica valor a valor en cada envío al repositorio.

Se sirve desde GitHub Pages, en `https://jsprados.github.io/almeria-por-secciones/datos-abiertos/`, y viaja con cada versión archivada en Zenodo ([10.5281/zenodo.25206360](https://doi.org/10.5281/zenodo.25206360)). La versión de Claude no ofrece descargas.

## Contenido

| Fichero | Qué contiene |
|---|---|
| `datos/<bloque>.csv.gz` | Un CSV por bloque temático de la página (población, estudios, renta, desigualdad, umbrales, segregación, trayectoria, vulnerabilidad, vivienda turística, alquiler, empleo y pensiones, nacionalidad, urbanización, actividad económica y elecciones), comprimido con gzip |
| `datos/poblacion_perfil.csv.gz` | Perfil de cada unidad: población por sexo y grupo quinquenal de edad (tabla 69109) y por nacionalidad (tabla 66475) |
| `diccionario.csv` | Un indicador por fila: título, unidad, definición de la fuente, fórmula de los derivados, fórmula de los agregados propios, motivo por el que no se agrega, niveles, periodos, fuente, tabla y la procedencia completa del fichero |
| `unidades.csv`, `niveles.csv` | Unidades territoriales (código, nombre y unidades que la contienen) y niveles, con el origen de sus valores en cada fuente |
| `casado.csv` | Seccionado con el que casa cada periodo de cada fuente en sección y distrito, y la geometría que le corresponde |
| `candidaturas.csv`, `categorias.csv` | Nombres de las candidaturas de cada convocatoria y de las categorías de los indicadores cualitativos |
| `geo/<nivel>_<año>.geojson` | Geometrías por nivel y año (WGS 84, generalizadas): secciones y distritos de 2016 a 2024 y 2026; el resto de niveles, 2026 |
| `datapackage.json` | Descripción del paquete según Frictionless Data, con esquema, tamaño y huella sha256 de cada fichero |

## Columnas de los CSV

`nivel`, `codigo`, `nombre`, `indicador`, `categoria`, `periodo`, `anio`, `valor`, `cota`, `estado`, `nota`, `origen`, `pob_cubierta_pct`, `unidad`, `fuente`, `tabla`.

- **`codigo` es texto.** Los ceros a la izquierda forman parte del código (`04013` es Almería; `0401301001`, una de sus secciones). Léalo siempre como texto.
- **`valor` solo lleva cifra cuando `estado` es `dato`.** Las cotas del secreto estadístico van en la columna `cota`, nunca en `valor`: `cota_inferior` quiere decir que el valor real es igual o menor que la cota, y `cota_superior`, igual o mayor. No son valores y no deben entrar en medias, tramos ni rankings.
- **`estado`**: `dato`, `cota_inferior`, `cota_superior`, `oculto` (secreto estadístico, sin cifra), `sin_dato`, `no_procede` (la unidad no existe o no se puede asignar en ese periodo) y `no_calculable` (por ejemplo, un cociente con denominador cero). Un vacío no es un cero.
- **`origen`**: `publicado` (el valor que publica el organismo para ese nivel), `suma_de_secciones` o `suma_de_mesas` (suma propia de recuentos publicados), `agregado_propio` (comarca, provincia y demás agrupaciones del atlas, con la fórmula de `diccionario.csv`) y `calculo_propio` (el índice de trayectoria). `no_declarado` solo aparece en filas sin cifra de niveles que la fuente no cubre (por ejemplo, secciones de las europeas de 2024). En los agregados propios, `pob_cubierta_pct` da la población que cubren las unidades con dato; por debajo del 95 % el agregado no se publica.
- **`periodo` y `anio`.** `periodo` es el año, la edición (viviendas turísticas, por ejemplo `vt202402`) o la convocatoria electoral (`g20230723`); `anio` es su año.
- **Elecciones**: recuentos de cada convocatoria (`censo`, `votantes`, `nulos`, `blancos`, `votos_candidaturas`, `validos` y `votos`, con la candidatura en `categoria`). Los porcentajes que muestra la página se calculan desde estos recuentos. El nivel `cera` es el voto de los residentes ausentes de la provincia, que no se asigna a ninguna unidad.
- Un mismo fichero de datos puede aparecer en más de un bloque (Vulnerabilidad reúne indicadores de otros bloques); el identificador `indicador` es el mismo en todos.

## Leerlo

En R, sin paquetes adicionales:

```r
u <- "https://jsprados.github.io/almeria-por-secciones/datos-abiertos/"
f <- tempfile(fileext = ".csv.gz"); download.file(paste0(u, "datos/renta.csv.gz"), f, mode = "wb")
renta <- read.csv(f, colClasses = c(codigo = "character", valor = "character"), encoding = "UTF-8")
rnp <- transform(subset(renta, indicador == "rnp" & nivel == "seccion" & estado == "dato"), valor = as.numeric(valor))
head(reshape(rnp[, c("codigo", "anio", "valor")], idvar = "codigo", timevar = "anio", direction = "wide"))
```

En Python, con pandas:

```python
import pandas as pd
u = "https://jsprados.github.io/almeria-por-secciones/datos-abiertos/"
renta = pd.read_csv(u + "datos/renta.csv.gz", dtype={"codigo": str, "valor": str})
rnp = renta.query("indicador == 'rnp' and nivel == 'seccion' and estado == 'dato'").astype({"valor": float})
print(rnp.pivot(index="codigo", columns="anio", values="valor").head())
```

Las geometrías se leen con cualquier SIG (QGIS) o con `sf::st_read()` y `geopandas.read_file()`; se unen a los datos por `codigo`, con el seccionado que da `casado.csv` para cada fuente y periodo (en el Atlas de renta, el dato de un año casa en general con el seccionado del año siguiente). Un mismo código puede cambiar de contorno de un año a otro.

## Fuentes, mención y licencia

- Seccionado censal, Atlas de distribución de renta de los hogares, Censo Anual de Población y viviendas turísticas: **Instituto Nacional de Estadística (INE)**. **Seccionado cedido por el Instituto Nacional de Estadística.**
- Datos del **Instituto de Estadística y Cartografía de Andalucía (IECA)**, con licencia CC BY 4.0; resultados electorales del **Ministerio del Interior** y de la **Junta de Andalucía** (SIEL); delimitación de barrios de la capital de Wikimedia Commons (Miguillen, 2010, CC BY-SA 3.0). Cada fila lleva su fuente y su tabla, y `diccionario.csv` la procedencia completa con la fecha de consulta.
- El paquete se distribuye con licencia [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es), como los datos del atlas desde la versión 1.2.0; los datos de terceros conservan las condiciones de sus fuentes.

Cómo citar: Fernández-Prados, J. S. (2026). *Almería por secciones: atlas estadístico de la provincia de Almería por sección censal* [Aplicación web y datos]. Zenodo. https://doi.org/10.5281/zenodo.25206360

## Regenerarlo

Desde la raíz del repositorio, con las dependencias de `pruebas/navegador` instaladas (`npm ci`):

```bash
node scripts/atlas-datos-abiertos/extrae_metadatos.mjs --dir . --out /tmp/metadatos.json
python3 scripts/atlas-datos-abiertos/genera_datos_abiertos.py --meta /tmp/metadatos.json
python3 scripts/atlas-datos-abiertos/comprueba_datos_abiertos.py
```

El primer paso abre la página en un navegador sin cabeza para copiar de ella los bloques, los rótulos, las fórmulas y los nombres de las unidades; el segundo escribe el paquete; el tercero lo compara con `datos/` y `geo/`. Cada cambio de `datos/` o de `geo/` exige regenerar el paquete: si no, la comprobación falla.
