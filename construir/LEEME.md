# Cadena reproducible de `datos/`

Regenera los ficheros de `datos/` desde las tablas de origen con una sola orden y los compara con los publicados valor a valor y estado a estado. **Fase 1: el Atlas de distribución de renta de los hogares (ADRH) del INE.** No toca `datos/` ni la página: escribe en una carpeta de salida.

```
python3 construir/todo.py --crudos <carpeta> [--descargar] [--salida <carpeta>] [--esperadas <informe.json>]
```

- `--crudos`: tablas del INE en JSON, con su número como nombre (`30842.json`…). Con `--descargar`, la orden baja las que falten de `https://www.ine.es/jaxiT3/files/t/es/json/<id>.json`. En esa carpeta queda `registro.json` con la URL, la fecha, los bytes y la huella sha256 de cada tabla. Ni las tablas ni el registro van al repositorio.
- `--salida` (por omisión `salida_construir/`): `datos/` generados (175 indicadores en 67 ficheros, con los cruces en sus 27 paquetes `cruce_*`), `informe_diferencias.md` e `informe_diferencias.json`.
- `--esperadas`: informe con diferencias ya presentadas al responsable; la orden termina con error solo si aparece otra. Sin el argumento (como en la CI), cualquier diferencia es error. Resultado del 18-12-2026: 408.980 de 408.980 celdas iguales.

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
| 53688, 53689, 53690, 53776 | Resultados nacionales, por comunidades y provincias | valor de la provincia de Almería, cuando el INE lo publica |

## Módulos

| Módulo | Qué hace | Sustituye a |
|---|---|---|
| `ine.py` | Descarga con reintentos y huella; lectura de series; cinco estados desde el campo Notas; códigos como texto | `load30850.py`, `estado()` de `build_adrh2.py` y `cruces_explore.py` |
| `adrh.py` | Catálogo fichero → tabla y filtro; niveles que publica el INE (sección, distrito, municipio) y provincia de las tablas nacionales; aviso si la etiqueta de unidad del INE contradice la definición; retirada de Darrícal (04039), que el INE lista sin ningún dato | `atlas-sid/build_30850.py`, `build_adrh2.py`, `build_cruces.py`, `atlas-provincia/integra_provincia.py`, `derivados_provincia.py` (ext) |
| `agregados.py` | Agregados propios con la regla 4 en los diez ámbitos propios; validez por seccionado de las unidades que parten Almería capital | `atlas-sid/build_adrh2_write.py`, `build_arc_adrh.py`, `atlas-p09/p09_regla4.py` y `pipeline_herencia/`, `atlas-agregados/motor.py` y `genera_adrh.py`, las partes ADRH de `atlas-p06`, `atlas-p07`, `atlas-p08` y `atlas-barrios` |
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

- `den` (densidad): necesita la superficie de cada unidad en el seccionado de cada año, sin simplificar; `geo/` guarda polígonos simplificados.
- `itniv`, `itdif`, `ittipo`: combinan el ADRH con EPABRA (IECA).
- `perfil`, `ficha`, `extremos`, `comprobaciones`: compendios de varios ficheros.
- La procedencia y la cobertura de los agregados se escriben, pero no entran en la comparación: en main tienen formas distintas según la fase que las escribió.
