# Servidores de la vigilancia de fuentes

Qué servidores consulta `herramientas/vigila_fuentes.py`, cuáles respondieron en las pruebas y qué queda sin vigilar. Pruebas del 18 de diciembre de 2026.

## Pruebas

| Entorno | INE (www.ine.es) | IECA (www.juntadeandalucia.es) | Cambios | Duración |
|---|---|---|---:|---|
| Entorno de trabajo de Claude (con proxy de salida) | 37 de 37 peticiones correctas | 361 de 361 correctas, todas con la huella SHA-256 de la procedencia | 0 | 47 min |
| GitHub Actions (`ubuntu-latest`, ejecución de la PR 17) | 37 de 37 correctas | 361 de 361 correctas | 0 | 43 min |

Las 37 peticiones al INE son 2 a `TABLAS_OPERACION`, 28 a `DATOS_TABLA/<tabla>?nult=1` y 7 a la tabla 5 de viviendas turísticas (página de descarga y cabeceras de 6 ficheros). En las 28 tablas Tempus, el último año publicado y la fecha de última modificación cuadran con `datos/`: ninguna tabla se modificó después de su consulta (ADRH, 15-10-2026; Censo Anual, 29-04-2026 y 24-11-2026).

El IECA tarda entre 1 y 10 segundos por petición: de ahí la duración. Las respuestas de BADEA a una misma petición son idénticas byte a byte de un día a otro, lo que permite comparar huellas.

## Servidores

| Servidor | Uso | Responde desde el entorno de trabajo | Responde desde GitHub |
|---|---|---|---|
| `www.ine.es/wstempus/js/ES/` | Tempus: `TABLAS_OPERACION/353` (ADRH), `TABLAS_OPERACION/463` (Censo de Población) y `DATOS_TABLA/<tabla>?nult=1` | Sí | Sí |
| `www.ine.es/experimental/viv_turistica/` | Página de descarga y ficheros de la tabla 5 | Sí | Sí |
| `www.juntadeandalucia.es/institutodeestadisticaycartografia/intranet/admin/rest/v1.0/` | BADEA: `consulta/metainfo/<id>` y `consulta/<id>?<filtros>` | Sí | Sí |
| `servicios.ine.es` | Tempus en su dirección habitual | No: el proxy del entorno lo rechaza (403). No hace falta: `www.ine.es/wstempus` sirve lo mismo | No probado |
| `www.cert.fnmt.es` | Intermedio FNMT «AC Componentes Informáticos», solo si la verificación TLS de www.ine.es falla por la cadena incompleta | No: bloqueado | No hizo falta: la ejecución de b791acb, que anota cuándo se carga, no lo cargó y verificó www.ine.es en 37 de 37 peticiones |
| `api.github.com` | Abrir o comentar incidencias (solo en la tarea programada o a mano con la casilla marcada) | No se usa desde aquí | No probado en la PR, que se ejecuta sin abrir incidencias |

## Qué no se vigila

- **Años nuevos del IECA.** Cada año de EPABRA y de SIMA llega como una consulta BADEA nueva, con otro identificador. El vigilante repite las consultas conocidas y detecta sus revisiones, pero no descubre consultas nuevas. Cuando se incorpore un año, sus consultas se añaden a la referencia regenerándola (`python3 herramientas/vigila_fuentes.py referencia --cache-ieca <caché>`).
- **Jerarquías de BADEA** (listas de secciones de cada seccionado, de unos 2 MB): no se repiten.
- **Ficheros descargados del IECA**: el directorio de empresas y establecimientos (`est`) y la malla DEGURBA de 250 m (`degurba`) no vienen de consultas BADEA.
- **Elecciones** (Ministerio del Interior y SIEL) y **barrios** (Wikimedia Commons): no son series que se actualicen.
- **Revisiones de años anteriores en el INE** que no cambien la fecha de última modificación de la tabla: la huella cubre solo el último año publicado. La fecha de `TABLAS_OPERACION` cubre la tabla entera.

## Referencia

`referencia.json` guarda, para cada tabla, lo que se compara cada semana. Para el IECA, las huellas son las de las respuestas con las que se construyó `datos/` (campo `sha256_crudos` de la procedencia o índice de la caché de descarga del proyecto), con su origen anotado en cada petición. Para el INE, la procedencia no guarda huella de las descargas, así que la referencia es el estado del servidor el día en que se generó, comprobado contra los años y fechas de `datos/`. La vigilancia no actualiza la referencia: se regenera a mano cuando se incorporan los datos nuevos.
