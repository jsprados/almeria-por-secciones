# Auditoría 5 (21 y 22-12-2026): cadena completa, territorio anual y fuentes nuevas

Scripts que generan insumos de la cadena (`construir/insumos/`) o cambian `datos/` y `geo/` una sola vez. Los que calculan con polígonos necesitan shapely, pyproj y pyshp; los demás, solo Python 3. La cadena no los llama.

| Script | Qué hace | Cuándo se repite |
|---|---|---|
| `seccionado_ine.py` | Lectura de los seccionados anuales del INE. Lo usan los demás | — |
| `geometria_anual.py` | Añade el seccionado de un año a `geo/` y al manifiesto. En esta fase, los de 2011 a 2015 | Con cada seccionado nuevo |
| `superficies.py` | Superficie de secciones y distritos en cada seccionado, sin simplificar | Con cada seccionado nuevo |
| `territorio_anual.py` | Secciones de cada seccionado que componen cada barrio, zona de la capital, zona ERACIS y arciprestazgo partido | Con cada seccionado nuevo, o si cambia una delimitación |
| `cambios_desde_2011.py` | Cambios de contorno de los seccionados de 2012 a 2014 en `datos/cambios_seccionado.json` | No |
| `contorno_2016_2026.py` | Superficie común de las secciones de 2016 y de 2026, para el índice de trayectoria | Si cambia el seccionado de referencia |
| `superficies_unidades.py` | Corrige la superficie de las unidades en `datos/unidades.json`: hasta la 1.4.0 salía de contornos ya simplificados | Si cambia el seccionado de referencia |
| `textos_eracis.py` | Comas y decimales del control de población de las zonas ERACIS en `datos/unidades.json`. No cambia ninguna cifra | No |
| `vivienda_2021.py` | Recuentos de viviendas por sección de la consulta archivada del Censo de 2021 | No |
| `carga_alquiler.py` | Primera carga del alquiler desde la base SERPAVI del Ministerio, contrastada celda a celda con lo que había del IECA | No |
| `comprobaciones_territorio.py`, `procedencias_territorio.py` | Ponen al día los textos y recuentos que describían la regla de pertenencia anterior. No cambian ningún valor | No |
| `padron_recuentos.py` | Recuentos por sección del Padrón continuo, de 2011 a 2022, desde las tablas del INE. Se para si alguna suma no es la que publica el INE, también en sus tablas municipales | No: la serie terminó |
| `carga_padron.py` | Primera carga del Padrón: paquetes de `datos/`, entradas del manifiesto y texto de su fuente | No |
| `carga_piramide.py` | Pirámide y nacionalidades del Padrón de 2011 a 2020 (`datos/perfil_padron.json`). Se para si algún grupo de edad o alguna nacionalidad, sumados por municipios, no son los del INE | No: la serie terminó |
| `carga_ieca.py` | Pasa a la cadena los 119 indicadores de EPABRA y SIMA: rehace todos los años desde las consultas descargadas de nuevo, no escribe nada si cambia algún valor y aligera los ficheros de SIMA | No |
| `carga_nacionalidad_padron.py` | Nacionalidad por país del Padrón (SIMA) de 2011 a 2015, con los años 2016 a 2020 rehechos. Se para si los países no suman el total de una sección o si la población y la nacionalidad española no son las del INE | No: la serie terminó |
| `baja_censo_medida.py` | Baja las consultas a medida del Censo de 2021 (hogares, personas, ocupados y viviendas, en sección, distrito, municipio y provincia) y tres tablas anuales para contrastarlas. De una en una: con varias a la vez, el servidor del INE mezcla sus respuestas | No: cada ejecución sale redondeada de otra forma |
| `carga_censo_medida.py` | Carga los 21 indicadores de esas consultas: paquete de `datos/`, insumo de sus ámbitos propios, entradas del manifiesto y comprobaciones. Se para si algún recuento difiere del Censo Anual más de lo que permite el redondeo | No |
| `entidades_secciones.py` | Nombre de lugar de cada sección, con el callejero del INE y la grafía de DERA | Con cada callejero nuevo |

Orden en que se ejecutaron: `geometria_anual.py` (2011), `superficies.py`, `cambios_desde_2011.py`, `superficies_unidades.py`, `territorio_anual.py`, `contorno_2016_2026.py`, `vivienda_2021.py`, `construir/todo.py`, `carga_alquiler.py`, `construir/actualiza.py`, `comprobaciones_territorio.py`, `procedencias_territorio.py` y `entidades_secciones.py`; después, para el Padrón, `geometria_anual.py`, `superficies.py` y `territorio_anual.py` (2012 a 2015), `padron_recuentos.py`, `carga_padron.py`, `construir/todo.py` y `construir/actualiza.py`; para el IECA, `carga_ieca.py`, `carga_nacionalidad_padron.py`, `construir/todo.py` y `construir/actualiza.py`; después, `carga_piramide.py`; y, al final, `baja_censo_medida.py` y `carga_censo_medida.py`.

Los zip del seccionado se bajan de `https://www.ine.es/prodyser/cartografia/seccionado_<año>.zip` (mención obligada: «Seccionado cedido por el Instituto Nacional de Estadística»). No están en el repositorio.
