# Cómo colaborar con Almería por secciones

Gracias por tu interés. Este atlas es la obra de un autor que la mantiene con un estándar de anexo estadístico académico: cada cifra procede de una tabla oficial identificada, se casa con su geometría y se cuenta antes de publicarse. Las colaboraciones más útiles son las que ayudan a mantener ese estándar: avisar de un error, proponer una fuente y contar dónde se usa el atlas.

Quien participe en el repositorio acepta el [código de conducta](CODE_OF_CONDUCT.md).

## Tres formas de colaborar

Todas empiezan abriendo una incidencia (*issue*) con la plantilla que corresponda, en [Issues → New issue](https://github.com/jsprados/almeria-por-secciones/issues/new/choose).

| Plantilla | Para qué |
|---|---|
| **Error en un dato** | Una cifra, un rótulo o una geometría que no coincide con su fuente |
| **Propuesta de indicador o fuente** | Una tabla oficial que publica datos por sección censal, distrito o municipio y que el atlas no recoge |
| **Lo uso en…** | Contar que usas el atlas en docencia, investigación, prensa o gestión, para registrar sus usos |

Las incidencias son públicas. No escribas en ellas datos personales tuyos ni de otras personas.

## Cómo informar de un error en un dato

Un aviso se puede comprobar si dice exactamente qué valor, dónde y frente a qué fuente. La plantilla pide:

1. **La unidad y su código.** El código es texto y conserva los ceros a la izquierda: municipio de 5 cifras (`04013`), distrito de 7 (`0401301`), sección de 10 (`0401301001`).
2. **El indicador y el año**, tal como aparecen en la página.
3. **El enlace con la vista.** La dirección de la página cambia con lo que se ve: copia la de la barra del navegador, que lleva el bloque, el indicador, el nivel, la unidad y el año (por ejemplo `https://jsprados.github.io/almeria-por-secciones/#renta-rnp-municipio-04013-2024`). Si usas la versión en Claude, el botón «Copiar enlace» de la página da la dirección equivalente en GitHub Pages.
4. **El valor que muestra la página y el valor que esperabas, con su fuente**: tabla y organismo, enlace y fecha en que lo consultaste.

Antes de abrir el aviso, ten en cuenta tres situaciones que no son errores:

- **Secreto estadístico.** El INE no publica algunos valores para proteger la confidencialidad, o publica solo una cota («≤» o «≥»). La página los muestra como *oculto* o con su signo, nunca como cero ni como estimación.
- **Seccionado del año.** El dato del año *t* se dibuja sobre el seccionado del año *t* + 1, que es el que publica el INE con él. Un mismo código de sección puede cambiar de contorno de un año a otro.
- **Agregados propios.** Comarca, provincia (cuando el INE no la publica), barrio y las demás agrupaciones son cálculos propios, rotulados como tales y con su fórmula en la pestaña **Método**. Pueden no coincidir con la suma de lo que ves en el mapa, porque las unidades con cota u oculto no entran en ellos.

## Qué reglas cumple un dato para entrar

Son las reglas de trabajo del proyecto, resumidas. La pestaña **Método** de la página las desarrolla.

**Fuente**

- Solo entran datos publicados por un organismo oficial, con su tabla o consulta identificada y una licencia que permita redistribuirlos. Hoy son el INE, el IECA, el Ministerio del Interior, la Junta de Andalucía (SIEL) y el Ministerio de Vivienda (SERPAVI), además de la delimitación de barrios de Wikimedia Commons. Una fuente nueva entra solo con la aprobación del autor.
- Cada fichero de `datos/` declara su procedencia: tabla y organismo, indicador, unidad, niveles, años, fecha de consulta y, si es derivado o agregado, su fórmula. El resumen está en [`datos/manifiesto.json`](datos/manifiesto.json).
- Las tablas brutas no se suben al repositorio: se citan con su identificador, su enlace y su fecha de consulta.

**Valores**

- Cada valor lleva uno de estos estados: `dato`, `cota_inferior`, `cota_superior`, `oculto`, `sin_dato`, `no_procede` o `no_calculable`. Un nulo no es un cero.
- Los valores ocultos por secreto estadístico no se estiman ni se reconstruyen por diferencia, tampoco dentro de un agregado.
- La unidad de medida se toma de la definición del indicador, no de la etiqueta del fichero, que a veces es errónea.

**Unión con la geometría**

- Antes de dibujar un indicador se cruzan sus códigos con los de la geometría de su año. No se publica si queda algún código sin casar que no tenga explicación o si casa menos del 99,5 % de las unidades.
- Se usan totales de control: la población de las secciones de un municipio debe sumar la del municipio.

**Niveles y agregados**

- Sección, distrito y municipio llevan el valor que publica el INE para cada nivel; no se recalculan desde las secciones.
- Comarca, provincia (cuando el INE no la publica) y las agrupaciones propias son agregados propios. Un recuento se suma; una proporción se agrega con su denominador; una media por persona, ponderada por la población del mismo año; una media por hogar o por unidad de consumo, con los hogares o las unidades de consumo del mismo año. Una mediana, un índice de Gini o una razón P80/P20 no se agregan.
- Las unidades con cota u oculto no entran en un agregado. Si las que entran no cubren el 95 % de la población, el agregado no se publica.

**Mapa, ranking y textos**

- Las cotas y los ocultos no entran en tramos, medias, rankings ni filtros; se dibujan aparte. La leyenda declara el método de clasificación y suma las unidades dibujadas.
- Un recuento absoluto no se pinta en coropleta sin convertirlo en tasa o densidad.
- Los textos describen áreas, no personas: ninguna inferencia individual o causal a partir de datos agregados y ningún calificativo sobre barrios.

## Cómo proponer un cambio de código o de documentación

La página que se publica es un artefacto de Claude, y la rama `main` es su copia versionada: los ficheros de la página (`index.html`, `estilos.css`, `salida.css`, `js/`, `datos/`, `geo/`, `fondo/`, `vendor/`) solo cambian cuando el autor publica una versión nueva de la página, y `main` se mantiene idéntica a ella. Una *pull request* que toque esos ficheros se toma como propuesta: si se acepta, el cambio se aplica en la página y llega a `main` con la publicación.

El resto (README, documentación, `herramientas/`, `scripts/`, `.github/`) entra por *pull request* revisada por el autor.

Antes de abrir una *pull request*:

1. Sirve la página en local y comprueba que carga sin errores de consola. No hay compilación ni dependencias:
   ```bash
   python3 -m http.server 8000
   # abre http://localhost:8000
   ```
2. Pasa las comprobaciones que ejecuta la integración continua en cada envío:
   ```bash
   python3 herramientas/comprueba_repositorio.py
   for f in js/*.js; do node --check "$f"; done
   ```
3. Ten en cuenta dos límites de la plataforma: la página solo puede pedir sus propios ficheros (nada de teselas, imágenes ni bibliotecas de otros servidores) y una versión admite 512 ficheros como máximo.

## Licencias de las contribuciones

Al contribuir aceptas que tu aportación se distribuya con las licencias del proyecto: [CC BY-SA 4.0](LICENSE) para datos, geometría, textos y documentación, y [MIT](LICENSE-CODIGO) para el código.
