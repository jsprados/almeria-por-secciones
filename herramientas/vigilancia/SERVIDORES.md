# Servidores de la vigilancia de fuentes

Qué servidores consultan `herramientas/vigila_fuentes.py` y `herramientas/comprueba_enlaces.py`, cuáles respondieron en las pruebas y qué queda sin vigilar.

## Pruebas

| Fecha y entorno | INE (www.ine.es) | Ministerio de Vivienda (mivau.gob.es) | IECA (www.juntadeandalucia.es) | Cambios |
|---|---|---|---|---:|
| 18-12-2026, entorno de trabajo de Claude (con proxy de salida) | 37 de 37 peticiones correctas | no se consultaba | 361 de 361, todas con la huella SHA-256 de la procedencia; 47 min | 0 |
| 18-12-2026, GitHub Actions (`ubuntu-latest`) | 37 de 37 | no se consultaba | 361 de 361; 43 min | 0 |
| 22-12-2026, entorno de trabajo de Claude, versión 1.5.0 | 220 de 220: 51 de tablas y viviendas turísticas y 169 del catálogo, el seccionado y el callejero | 2 de 2 | 338 de 338, todas con su huella | 0 |
| 22-12-2026, GitHub Actions, versión 1.5.0 (`9ccd4da` y `108e829`) | Todas respondieron | Todas respondieron | Todas respondieron; 49 y 80 min en total | No consta en la ejecución |
| 23-12-2026, GitHub Actions, con las ediciones del IECA y las normas del BOJA (`bc34a35`) | 220 de 220 | 2 de 2 | 50 de 50: 43 del IECA (17 de sus 59 consultas, el turno de la semana), 2 de sus páginas y 5 búsquedas en el BOJA; 19 min en total | 0 |

Las 51 peticiones al INE son 4 a `TABLAS_OPERACION`, 33 a `DATOS_TABLA/<tabla>?nult=1` y 14 a la tabla 5 de viviendas turísticas (la página de descarga y las cabeceras de sus 13 libros). El último año publicado y la fecha de última modificación de las 33 tablas cuadran con `datos/`: ninguna se modificó después de su consulta. El catálogo, el seccionado y el callejero del año siguiente se comprueban aparte, en la misma ejecución.

El IECA atiende las peticiones de una en una. Medido el 22 de diciembre: entre 4 y 20 minutos por año de EPABRA, que pide todas las secciones andaluzas para reconocer los topes; minuto y medio por año de SIMA, y entre 2 y 6 minutos por año del Padrón por país. Repetirlo todo rondaría las dos horas, cerca del límite de la ejecución. Por eso la vigilancia repite cada semana el último año y reparte los anteriores en turnos de cuatro semanas; con `--completa`, o marcando esa casilla al lanzar el flujo a mano, los repite todos. Las respuestas de BADEA a una misma petición son idénticas byte a byte de un día a otro, lo que permite comparar huellas. Las 23 consultas del alquiler que se hacían al IECA ya no se repiten: desde la versión 1.5.0 el alquiler sale de la base del Ministerio.

## Servidores

| Servidor | Uso | Entorno de trabajo | GitHub |
|---|---|---|---|
| `www.ine.es/wstempus/js/ES/` | Tempus: `TABLAS_OPERACION/353` (Atlas de renta), `463` (Censo de Población), `432` (índice de precios del alquiler) y `410` (viviendas turísticas); `DATOS_TABLA/<tabla>?nult=1`; catálogo de operaciones y tablas | Sí | Sí |
| `www.ine.es/jaxiT3/files/t/es/json/` | Descarga de las tablas para la cadena | Sí | Sí |
| `www.ine.es/experimental/viv_turistica/` | Página de descarga y libros de la tabla 5 | Sí | Sí |
| `www.ine.es/prodyser/` | Seccionado (`cartografia/seccionado_<año>.zip`) y callejero (`callejero/caj_esp/`) del año siguiente: solo la cabecera | Sí | Sí |
| `www.mivau.gob.es`, `cdn.mivau.gob.es` | Página y fichero de la base SERPAVI. La página responde 404 a los agentes que no llevan la forma habitual de los robots (`Mozilla/5.0 (compatible; …)`) | Sí | Sí |
| `www.juntadeandalucia.es/institutodeestadisticaycartografia/intranet/admin/rest/v1.0/` | BADEA: `consulta/metainfo/<id>`, `jerarquia/<id>` y `consulta/<id>?<filtros>`. Atiende las peticiones de una en una y rechaza las direcciones de más de 8 KB | Sí | Sí |
| `www.juntadeandalucia.es/institutodeestadisticaycartografia/badea/informe/anual/json` | Índice de consultas de una actividad: `node=51386`, EPABRA por secciones; `node=43761`, SIMA por secciones censales. De él salen el número de consulta de cada año y las tablas nuevas | Sí | Sí |
| `www.juntadeandalucia.es/institutodeestadisticaycartografia/dega/` | Páginas del directorio de establecimientos y del grado de urbanización: de qué año es la última edición | Sí | Sí |
| `www.juntadeandalucia.es/eboja/buscador/search.do` | Buscador del BOJA (desde mayo de 2012): cinco búsquedas por frase desde la fecha de la referencia | Sí | Sí |
| `servicios.ine.es` | Tempus en su dirección habitual | No: el proxy del entorno lo rechaza (403). No hace falta: `www.ine.es/wstempus` sirve lo mismo | No probado |
| `www.cert.fnmt.es` | Intermedio FNMT «AC Componentes Informáticos», solo si la verificación TLS de www.ine.es falla por la cadena incompleta | No: bloqueado | No ha hecho falta |
| `api.github.com` | Abrir o comentar incidencias (solo en la tarea programada o a mano con la casilla marcada) | No se usa | Sin probar hasta la primera ejecución programada |

La fila «sin probar» se confirma en la primera ejecución programada. La nota de cada ejecución y su informe (`vigilancia.md`) dan las peticiones correctas de cada servidor.

## Enlaces de las fuentes

`herramientas/comprueba_enlaces.py` abre las 108 direcciones de `datos/enlaces.json`, que están en 14 servidores: 59 en el INE, 35 en la Junta de Andalucía y 14 en los demás (ayuntamientos, Ministerios, BOE, Eurostat, Wikimedia Commons, la Diócesis y los resultados electorales de la Junta).

| Fecha y entorno | Comprobadas | Fallan | Sin respuesta |
|---|---:|---:|---|
| 23-12-2026, entorno de trabajo de Claude | 101 | 0 | 7: el proxy no admite `www.boe.es` (2), `commons.wikimedia.org`, `infoelectoral.interior.gob.es`, `resultadoseleccionesandalucia.es`, `www.transparencia.diocesisalmeria.org` ni `ec.europa.eu` |
| 23-12-2026, GitHub Actions (`bc34a35`) | 107 | 0 | 1: `infoelectoral.interior.gob.es`, que responde 403 |

Un servidor que no responde no cuenta como enlace roto y no abre incidencia: queda en las notas de la ejecución. El del Ministerio del Interior se abre a mano.

## Qué no se vigila

- **Jerarquías de BADEA** (listas de secciones de cada seccionado, de unos 2 MB): la vigilancia no las repite; la cadena las pide al cargar un año.
- **Ficheros descargados del IECA**: del directorio de establecimientos (`est`) y de la malla DEGURBA de 250 m (`degurba`) se mira en su página de qué año es la última edición, no si ha cambiado el fichero de un año ya cargado.
- **Normas anteriores a la fecha de la referencia**, y las que no citan en su título el mapa, la estrategia o la creación del municipio: la búsqueda en el BOJA es por título.
- **Elecciones** (Ministerio del Interior y SIEL) y **barrios** (Wikimedia Commons): no son series que se actualicen.
- **Planes locales de la ERACIS, mapa municipal de centros de servicios sociales, arciprestazgos, Catálogo de Barrios Vulnerables y demarcación judicial** (BOE): ninguna de estas fuentes anuncia sus cambios. El flujo *Enlaces de las fuentes* comprueba cada lunes que los enlaces siguen llevando a sus documentos.
- **Revisiones de años anteriores en el INE** que no cambien la fecha de última modificación de la tabla: la huella cubre solo el último año publicado. La fecha de `TABLAS_OPERACION` cubre la tabla entera.

## Referencia

`referencia.json` guarda, para cada tabla, lo que se compara cada semana.

- **INE y SERPAVI**: la procedencia no guarda huella de cada descarga, así que la referencia es el estado del servidor el día en que se generó, comprobado contra los años y fechas de `datos/`. La renueva el flujo *Actualización de datos* en la misma *pull request* que lleva los cambios (`referencia-cadena`); hasta que se fusiona, la vigilancia repite el aviso.
- **IECA**: por número de consulta, la dirección de cada petición y la huella de la respuesta con la que se construyó `datos/`. Las de EPABRA y SIMA las renueva el mismo flujo con las descargas de la cadena (`referencia-ieca --crudos`); las del Padrón por país (2011-2020) y las de DEGURBA son series cerradas.
- **Catálogo**: las 1.337 tablas del INE con datos por sección o distrito revisadas el 21 de diciembre de 2026. Por sección de Almería solo hay las del Atlas de renta y el Censo Anual, y todas se usan. En `temas_ieca`, los títulos de las tablas por sección de los índices de EPABRA y de SIMA revisadas el 22 de diciembre: si aparece otra, hay aviso. Las dos listas se dan por vistas con `referencia-catalogo`.
- **BOJA**: el día hasta el que se han revisado las normas. Se buscan las publicadas desde entonces, cada una con su incidencia. La misma orden, `referencia-catalogo`, pone la fecha al día cuando ya se han leído.
