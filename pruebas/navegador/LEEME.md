# Pruebas de la página en el navegador

Pruebas que abren la página en Chromium sin cabeza, sin red: todas las peticiones a `http://atlas.test/` se sirven desde la carpeta del sitio y cualquier otra se bloquea y se anota. Leaflet y la tipografía salen de `vendor/`. La CI las ejecuta en cada cambio (`.github/workflows/navegador.yml`).

| Prueba | Qué hace | Cuándo falla |
|---|---|---|
| `banco.mjs` | Banco de regresión de la fase P05: 109 direcciones de `direcciones.json` (107 vistas publicadas, 7 de ellas con el comparador de dos unidades de la Ficha, y 2 con un valor cambiado a «no procede» al servirlo), en escritorio (1280 px), a media pantalla (960 px) y en móvil (390 px), tema claro y oscuro. Guarda cabecera, frase, KPI, leyenda y las 20 primeras filas del ranking | Error de consola o excepción, leyenda cuyas filas no suman «Unidades dibujadas», pirámide de otro año o de otra fuente que la dirección, vista que no se estabiliza en 45 s, tabla de la Ficha, de sus informes o de las zonas ERACIS que en escritorio no cabe en su hueco, página que se sale por la derecha, comparador que resta una cota o un valor no publicado o da una diferencia de un recuento (P15) |
| `portada.mjs` | Portada de entrada: abre la dirección sin vista y comprueba que el botón y la propia imagen llevan a «Empieza aquí» con la provincia y el último año (una malla de puntos por toda la portada, un clic en el mapa y la tecla Intro), que Atrás y Adelante la muestran y la quitan, que una dirección con vista no pasa por ella ni pide sus imágenes, que el idioma se conserva en los dos sentidos, que el mapa es el del tema (claro u oscuro) y que las cifras escritas en ella (año, secciones, cortes de los quintiles y secciones ocultas) son las de la leyenda del atlas y su mapa se hizo con los valores que hay en `datos/`; trece tamaños de ventana en español y en inglés; que, impresa con el tema oscuro, la escala de colores es la del mapa, y axe en ocho casos | Enlace que lleva a otro sitio, cifra o mapa desfasados por un cambio de datos (se rehacen con `herramientas/compartir/genera_imagen.mjs`), dirección con vista que abre la portada, texto que se sale o botón fuera de la primera pantalla desde 360 px de ancho, fallo de axe, error de consola |
| `accesibilidad.mjs` | axe-core con las reglas WCAG 2.0, 2.1 y 2.2 de nivel A y AA en cada pestaña de la barra (se leen de la página), en escritorio. Zona a medida se pasa dos veces: vacía y con tres municipios elegidos; la Ficha, también con el comparador de dos unidades abierto y con el informe de una zona ERACIS; Renta, también con «Ver como tabla» abierta, y Buscar, con tres condiciones aplicadas | Cualquier fallo de axe, y las mismas comprobaciones del banco |
| `ayuda.mjs` | Fase P14: que todos los indicadores y todos los grupos de fuente tengan término en `datos/glosario.json`, que cada término tenga definición corta (hasta 260 caracteres) y que el «?» del título del mapa funcione con el teclado: Intro abre un diálogo con nombre que recibe el foco, Escape lo cierra y devuelve el foco, el tabulador al salir lo cierra y «Más en Método» lleva al término | Indicador o fuente sin término, definición que falta o se alarga, fallo de teclado o de foco, error de consola |
| `idioma.mjs` | Fase P17: abre la página con `?lang=en`, entra por la portada de entrada y comprueba que grupos y pestañas tienen título inglés con `lang="en"`, que «Empieza aquí» en inglés enlaza las mismas vistas que en español y que cada pregunta lleva entre paréntesis el nombre oficial del indicador de su fichero, que el resumen de Método en inglés está abierto y sus enlaces llevan a apartados que existen, que el selector ES/EN y el sufijo `~lang=en` cambian el idioma en los dos sentidos y que un enlace de «Empieza aquí» lo conserva; axe en esa pestaña y en Método en inglés | Texto sin traducir donde debía estarlo, enlace roto, idioma que se pierde, fallo de axe, error de consola |
| `recorridos.mjs` | Fase P19: abre «Empieza aquí» en español y en inglés y comprueba que los tres recorridos guiados tienen todos sus pasos y los mismos enlaces en los dos idiomas; abre cada paso y comprueba que la dirección se conserva, sin aviso ni error de consola, que la leyenda suma y que cada cifra de la frase sale en la vista (con «Ver como tabla» y la tabla de la evolución abiertas) o, si es calculada, que se obtiene igual desde `datos/` | Frase desfasada por un cambio de datos, paso que desaparece, vista que cambia de dirección o da aviso, error de consola |
| `tabla.mjs` | Fase P16: en cada pestaña con mapa, a nivel de sección, de municipio y de zona ERACIS (agregados propios, algunos con cota), abre «Ver como tabla» y comprueba que hay una fila por unidad dibujada, que las filas con valor y las ocultas o sin dato suman lo mismo que la leyenda y que, ordenada por valor, las cotas fuera de tramos, los ocultos y los que no tienen dato van al final. En Buscar aplica tres combinaciones de condiciones (todas, alguna y con «entre») y compara los recuentos con los calculados desde los ficheros | Tabla que no cuadra con la leyenda o mal ordenada, recuento de Buscar distinto del calculado, error de consola |
| `calle.mjs` | Versión 1.4.0, «Buscar la sección de una calle»: con 120 tramos elegidos con semilla fija, la búsqueda por municipio, vía y número ofrece la sección del callejero; sin número, todas las de la vía; el resultado abre la sección, Escape devuelve el foco y axe pasa con el panel abierto | Sección esperada que no sale o que no existe en `datos/unidades.json`, fallo de axe o de foco, petición fuera del sitio, error de consola |
| `niveles.mjs` | Versión 1.5.0: cada indicador ofrece en la página todos los niveles que su fichero trae con valor, y ninguno que el fichero no traiga | Nivel calculado que la página no enseña, o nivel ofrecido que no está en el fichero |
| `zona.mjs` | Zona a medida: forma con sus municipios o sus secciones de hoy cada comarca, área de servicios sociales, partido judicial, distrito y zona básica de salud, barrio, zona de la capital y zona ERACIS (130 ámbitos) y comprueba que la pestaña da las cifras publicadas de esa unidad, con el mismo signo «≤» o «≥» si es una cota, en todos los indicadores y años que ofrece. Quedan fuera los ámbitos que mezclan municipios y secciones y los que reparten secciones entre dos unidades | Cifra de la zona distinta de la publicada, error de consola |
| `fuentes.mjs` | Pie «Fuentes (clic para saber más)»: empieza plegado y se abre con el ratón y con el teclado; hay un guion por cada fuente del manifiesto, de `datos/unidades.json` y de `datos/enlaces.json`, con su texto entero; cada enlace del registro está sobre su fragmento y cada tabla del INE lleva a la suya; «Método» abre el apartado de fuentes, el pie sale desplegado al imprimir y, si el registro no se puede leer, la página lo dice y sigue; axe con el pie abierto en cuatro casos. No abre los enlaces: lo hace `herramientas/comprueba_enlaces.py` | Fuente sin guion o con el texto cortado, tabla o fragmento sin enlace, enlace que no sale del registro, fallo de axe, página que se sale de la pantalla, error de consola |
| `auditoria6.mjs` | Arreglos de la Auditoría 6 (25-12-2026): una comprobación por hallazgo, con su identificador (`--solo H02,H03` para elegir). H02: la imagen que da «Ver como imagen» lleva los polígonos y las muestras de la leyenda con su trama. H03: el tabulador sale del mapa en menos de diez pulsaciones y «Saltar al contenido» es la primera parada, se ve con el foco y no cambia la dirección. H08: el título de la pestaña dice el indicador, el periodo y la unidad, en los dos idiomas, y la portada conserva el suyo | Vuelve cualquiera de los fallos corregidos; error de consola |
| `mide_buscar.mjs` | Medida de la fase P16: alto de la página en Buscar y si los filtros y el resultado se ven a la vez, a 1.366, 1.280 y 390 px. No la ejecuta la CI | No falla: escribe la medida en `--out` y en la consola |
| `mide_cabecera.mjs` | Medida de la fase P13: en cada pestaña, a 1.366, 1.024, 768 y 390 px, dónde empieza el mapa, cuánto se ve en la primera pantalla, alto de la cabecera, de la barra y de la información básica, y ancho desplazable de la tira y de la página. No la ejecuta la CI | No falla: escribe la medida en `--out` y en la consola |
| `compara.py` | Compara dos ejecuciones del banco campo a campo | En la CI es informativa: compara con la versión anterior (base de la PR o commit previo) y deja el resultado en el resumen del trabajo |

## Uso local

```
cd pruebas/navegador
npm ci
npx playwright install chromium        # o CHROMIUM=/ruta/a/chrome para usar uno instalado
node banco.mjs --dir ../.. --out banco.json
node portada.mjs --dir ../.. --out portada.json
node accesibilidad.mjs --dir ../.. --out accesibilidad.json
node ayuda.mjs --dir ../.. --out ayuda.json
node tabla.mjs --dir ../.. --out tabla.json
node idioma.mjs --dir ../.. --out idioma.json
node recorridos.mjs --dir ../.. --out recorridos.json
node calle.mjs --dir ../.. --out calle.json
node niveles.mjs --dir ../.. --out niveles.json
node zona.mjs --dir ../.. --out zona.json
node fuentes.mjs --dir ../.. --out fuentes.json
node auditoria6.mjs --dir ../.. --out auditoria6.json
python3 compara.py antes.json banco.json
node mide_cabecera.mjs --dir ../.. --out cabecera.json   # --unidad seccion-0401301001 por defecto
```

`--solo 01,26` limita el banco a esos casos. `HILOS` fija cuántas vistas se abren a la vez (4 por defecto).

## Límites

- La suma de la leyenda compara las filas con el total que la propia página escribe. No cuenta los polígonos del mapa, porque el mapa dibuja también capas de contexto.
- axe solo ve lo que está en pantalla: los paneles plegados (`details` cerrados) y las vistas que piden un clic no se revisan. La pasada no se hace a 390 px.
- Los resultados de axe que necesitan revisión manual («incompletos», por ejemplo contraste sobre fondos con trama) se guardan en `accesibilidad.json` pero no hacen fallar la CI.
- El banco se escribió el 8 de diciembre de 2026 sobre la versión de 214 ficheros y se amplió con la 1.5.0 (vivienda turística, alquiler, nacionalidad por país, elecciones, actividad económica, barrios y zonas ERACIS) y, el 23 de diciembre, con cinco vistas de agregados que son una cota. Estudios, empleo, vivienda y grado de urbanización solo pasan por `accesibilidad.mjs`.
