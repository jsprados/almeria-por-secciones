# Agregados pendientes (22 y 23-12-2026)

Scripts de la revisión de todo lo que el atlas no agregaba. Los cálculos están en la cadena (`construir/`); aquí, lo que se ejecuta una sola vez: insumos que la cadena lee, la carga de las europeas de 2024 por sección, los textos y un control. La cadena no los llama.

| Script | Qué hace | Cuándo se repite |
|---|---|---|
| `viviendas_2011.py` | Viviendas familiares por municipio del Censo de 2011 (INE, tabla 9mun04): el denominador del porcentaje de viviendas turísticas hasta febrero de 2023. Escribe `construir/insumos/viviendas_2011.json` | No |
| `padron_grupos.py` | Población por sexo y edad de cada sección en el Padrón de 2022, para ponderar los porcentajes de esa fecha. Escribe `construir/insumos/padron_grupos.json` | No: la serie terminó |
| `degurba_secciones.py` | Población de cada sección por tipo de celda de la malla DEGURBA de 250 m (IECA), para clasificar los ámbitos que reúnen secciones. Escribe `construir/insumos/degurba_2024.json`. Se para si no reproduce la clase de las 462 secciones y la oficial de los 103 municipios | Si el IECA publica otra malla |
| `europeas_2024.py` | Resultados de las europeas de 2024 por sección y distrito, desde el fichero por mesa del Ministerio del Interior. Se para si queda un código sin casar que no esté explicado o si las secciones no suman el municipio | No |
| `textos.py` | Pone al día los textos de procedencia de `datos/` y los controles de `datos/comprobaciones.json` que describían los cálculos de antes, también los de los agregados que llevan «≤» o «≥» (`cota4`, en `construir/agregados.py`). No cambia ninguna cifra | Se puede repetir; hay que pasarlo después de `construir/actualiza.py` si un texto vuelve a quedar atrás |
| `umbral_segregacion.py` | Control, sin datos: compara cada índice de disimilitud por nacionalidad con el de repartir a las mismas personas al azar. En 2025, el 50 % de los índices de grupos de menos de 100 personas no se distingue del azar; con 100 o más, el 3 %. Es el motivo de ese mínimo | Si cambia el umbral |

La pertenencia de cada año (`construir/insumos/territorio_anual.json`) y el contorno común de 2016 y 2026 (`construir/insumos/contorno_2016_2026.json`) los escriben `scripts/atlas-auditoria5/territorio_anual.py` y `contorno_2016_2026.py`, rehechos en esta fase: la sección que cruza un límite va a la unidad donde vive la mayoría de su población.

Orden en que se ejecutaron: `territorio_anual.py`, `contorno_2016_2026.py`, `viviendas_2011.py`, `padron_grupos.py`, `degurba_secciones.py`, `europeas_2024.py`, `construir/todo.py`, `construir/actualiza.py --escribe`, `textos.py --escribe` y `construir/compendios.py --escribe`.

Orígenes: Censo de 2011, tabla 9mun04 del INE; Padrón continuo de 2022, tabla 0401 del INE; malla DEGURBA y de población de 250 m, servicio WFS del IECA; `07202406_MESA.zip`, área de descargas de Infoelectoral del Ministerio del Interior; seccionados del INE de 2024 y 2025 (mención obligada: «Seccionado cedido por el Instituto Nacional de Estadística»). No están en el repositorio; su huella y su fecha de consulta van en el fichero que generan.
