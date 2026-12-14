# Bibliotecas de terceros alojadas en el repositorio

Estos ficheros se cargaban antes desde otros sitios (cdnjs y Google Fonts). Se alojan aquí para que la página, y su copia depositada en Zenodo, funcionen sin depender de terceros. Ninguno se ha modificado.

| Carpeta | Contenido | Origen | Licencia |
|---|---|---|---|
| `leaflet/` | Leaflet 1.9.4: `leaflet.min.js`, `leaflet.min.css` e `images/` | `https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/`, descarga del 14 de diciembre de 2026. Las huellas sha512 de los dos ficheros coinciden con las que publica cdnjs para esa versión | BSD-2-Clause (`leaflet/LICENSE`) |
| `schibsted-grotesk/` | Tipografía Schibsted Grotesk, fuente variable, subconjuntos `latin` y `latin-ext` | Google Fonts, versión v7, descarga del 14 de diciembre de 2026. `schibsted-grotesk.css` reproduce las declaraciones que sirve `css2?family=Schibsted+Grotesk:wght@400;600;700&display=swap`, con las rutas cambiadas a los ficheros locales | SIL Open Font License 1.1 (`schibsted-grotesk/OFL.txt`) |

## Huellas sha256

```
5c9aecfc30e4564519dbdcddcc53a418227dcc7568e619e9762ddcec7609ed47  leaflet/leaflet.min.js
b570abbda963c60b4de4b4ff4b26f9326f53fb2ccf1461fdf0955ca094fb2539  leaflet/leaflet.min.css
```

Las demás se obtienen con `sha256sum` sobre cada fichero de esta carpeta.

## Cómo actualizar

Para cambiar de versión de Leaflet hay que sustituir los ficheros de `leaflet/` y las dos rutas que los cargan: la hoja de estilo en `index.html` y la biblioteca en `js/datos.js` (constante `LEAF`).
