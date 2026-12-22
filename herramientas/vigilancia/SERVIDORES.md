# Servidores de la vigilancia de fuentes

Qué servidores consulta `herramientas/vigila_fuentes.py`, cuáles respondieron en las pruebas y qué queda sin vigilar.

## Pruebas

| Fecha y entorno | INE (www.ine.es) | Ministerio de Vivienda (mivau.gob.es) | IECA (www.juntadeandalucia.es) | Cambios |
|---|---|---|---|---:|
| 18-12-2026, entorno de trabajo de Claude (con proxy de salida) | 37 de 37 peticiones correctas | no se consultaba | 361 de 361, todas con la huella SHA-256 de la procedencia; 47 min | 0 |
| 18-12-2026, GitHub Actions (`ubuntu-latest`) | 37 de 37 | no se consultaba | 361 de 361; 43 min | 0 |
| 22-12-2026, entorno de trabajo de Claude, versión 1.5.0 | 220 de 220: 51 de tablas y viviendas turísticas y 169 del catálogo, el seccionado y el callejero | 2 de 2 | 338 de 338, todas con su huella | 0 |

Las 51 peticiones al INE son 4 a `TABLAS_OPERACION`, 33 a `DATOS_TABLA/<tabla>?nult=1` y 14 a la tabla 5 de viviendas turísticas (la página de descarga y las cabeceras de sus 13 libros). El último año publicado y la fecha de última modificación de las 33 tablas cuadran con `datos/`: ninguna se modificó después de su consulta. El catálogo, el seccionado y el callejero del año siguiente se comprueban aparte, en la misma ejecución.

El IECA tarda entre 1 y 10 segundos por petición: de ahí la duración. Las respuestas de BADEA a una misma petición son idénticas byte a byte de un día a otro, lo que permite comparar huellas. Las 23 consultas del alquiler que se hacían al IECA ya no se repiten: desde la versión 1.5.0 el alquiler sale de la base del Ministerio.

## Servidores

| Servidor | Uso | Entorno de trabajo | GitHub |
|---|---|---|---|
| `www.ine.es/wstempus/js/ES/` | Tempus: `TABLAS_OPERACION/353` (Atlas de renta), `463` (Censo de Población), `432` (índice de precios del alquiler) y `410` (viviendas turísticas); `DATOS_TABLA/<tabla>?nult=1`; catálogo de operaciones y tablas | Sí | Sí, 353 y 463; 432 y 410, sin probar |
| `www.ine.es/jaxiT3/files/t/es/json/` | Descarga de las tablas para la cadena | Sí | Sí |
| `www.ine.es/experimental/viv_turistica/` | Página de descarga y libros de la tabla 5 | Sí | Sí |
| `www.ine.es/prodyser/` | Seccionado (`cartografia/seccionado_<año>.zip`) y callejero (`callejero/caj_esp/`) del año siguiente: solo la cabecera | Sí | Sin probar |
| `www.mivau.gob.es`, `cdn.mivau.gob.es` | Página y fichero de la base SERPAVI. La página responde 404 a los agentes que no llevan la forma habitual de los robots (`Mozilla/5.0 (compatible; …)`) | Sí | Sin probar |
| `www.juntadeandalucia.es/institutodeestadisticaycartografia/intranet/admin/rest/v1.0/` | BADEA: `consulta/metainfo/<id>` y `consulta/<id>?<filtros>` | Sí | Sí |
| `servicios.ine.es` | Tempus en su dirección habitual | No: el proxy del entorno lo rechaza (403). No hace falta: `www.ine.es/wstempus` sirve lo mismo | No probado |
| `www.cert.fnmt.es` | Intermedio FNMT «AC Componentes Informáticos», solo si la verificación TLS de www.ine.es falla por la cadena incompleta | No: bloqueado | No ha hecho falta |
| `api.github.com` | Abrir o comentar incidencias (solo en la tarea programada o a mano con la casilla marcada) | No se usa | Sin probar hasta la primera ejecución programada |

Las filas «sin probar» se confirman en la primera ejecución del flujo en la *pull request* o en la tarea del lunes: su informe (`vigilancia.md`) da las peticiones correctas de cada servidor.

## Qué no se vigila

- **Años nuevos del IECA.** Cada año de EPABRA y de SIMA llega como una consulta BADEA nueva, con otro número. El vigilante repite las consultas conocidas y detecta sus revisiones, pero no descubre las nuevas: cuando hace un año de la última carga, avisa de que toca buscarlas a mano. Al incorporar un año, sus consultas se añaden a la referencia con `python3 herramientas/vigila_fuentes.py referencia --cache-ieca <caché>`.
- **Jerarquías de BADEA** (listas de secciones de cada seccionado, de unos 2 MB): no se repiten.
- **Ficheros descargados del IECA**: el directorio de empresas y establecimientos (`est`) y la malla DEGURBA de 250 m (`degurba`) no vienen de consultas BADEA. Del directorio se avisa cuando hace un año de la carga.
- **Elecciones** (Ministerio del Interior y SIEL) y **barrios** (Wikimedia Commons): no son series que se actualicen.
- **Revisiones de años anteriores en el INE** que no cambien la fecha de última modificación de la tabla: la huella cubre solo el último año publicado. La fecha de `TABLAS_OPERACION` cubre la tabla entera.

## Referencia

`referencia.json` guarda, para cada tabla, lo que se compara cada semana.

- **INE y SERPAVI**: la procedencia no guarda huella de cada descarga, así que la referencia es el estado del servidor el día en que se generó, comprobado contra los años y fechas de `datos/`. La renueva el flujo *Actualización de datos* en la misma *pull request* que lleva los cambios (`referencia-cadena`); hasta que se fusiona, la vigilancia repite el aviso.
- **IECA**: las huellas son las de las respuestas con las que se construyó `datos/` (campo `sha256_crudos` de la procedencia o índice de la caché de descarga del proyecto), con su origen anotado en cada petición. Se regenera a mano cuando se incorporan consultas nuevas.
- **Catálogo**: las 1.337 tablas del INE con datos por sección o distrito revisadas el 21 de diciembre de 2026. Por sección de Almería solo hay las del Atlas de renta y el Censo Anual, y todas se usan.
