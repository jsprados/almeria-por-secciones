# Almería por secciones

Sistema web estático de datos inframunicipales de la provincia de Almería: sección censal, barrio, distrito, municipio, comarca y provincia, con datos del INE (Atlas de distribución de renta de los hogares, Censo Anual de Población) y del IECA.

Página publicada: https://claude.ai/artifact/NjNt88iHum4RrimKnrkp6g (versión 1797265484-fbf5, 14-12-2026).

## Contenido

- `index.html`, `estilos.css`, `js/`: la página (Leaflet 1.9.4 desde cdnjs, sin compilación).
- `datos/`: un `.json` por indicador, con su procedencia, y `manifiesto.json`.
- `geo/`: geometrías.
- `fondo/indice.json`: índice de las teselas de fondo. Las 67 teselas `.webp` (unos 38 MB) no están en este repositorio; se sirven desde la página publicada.

Seccionado cedido por el Instituto Nacional de Estadística. Datos del IECA con licencia CC BY 4.0.
