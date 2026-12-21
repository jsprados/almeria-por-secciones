# Auditoría 4 (21-12-2026), fase 2: agregados que faltaban y fuente nueva

Scripts que generan o modifican `datos/` en esta fase. Todos se ejecutan sobre una copia del sitio.

| Script | Qué hace |
|---|---|
| `transplanta_eracis.py` | Añade el nivel zona ERACIS a los indicadores que ya llegan a barrio, con los valores que rehacen los scripts de su fase. Antes de copiar, exige que el nivel barrio rehecho sea idéntico al publicado. |
| `segreg_eracis.py` | Índices de segregación del Censo 66475 (`cidm`, `cidx`, `cism`) en zona ERACIS, con el método de `atlas-agregados/scripts/genera_segreg.py`. Con la clave `ba` reproduce los 38 barrios publicados sin diferencias. |
| `elec_ambitos.py` | Lleva las 15 convocatorias de `datos/elec/` a arciprestazgo, zona de servicios sociales, zona de la capital, barrio y zona ERACIS, con el seccionado de cada convocatoria. |
| `genera_ipva.py` | Índice de Precios de Vivienda en Alquiler del INE (tablas 59058, 59060 y 59061), índice y variación anual, 2015 a 2024. |
| `regenera/` | Copias, con parches mínimos, de scripts de fases anteriores que ya no corrían sobre el sitio actual. |

Detalle de `regenera/`:

- `build_oda.py` busca en los paquetes `cruce_*` los indicadores que se empaquetaron después.
- `build_llegada.py` salta la fila «Total» de sexo, que la tabla 70513 trae ahora.
- `build_viv21.py` funciona sin el CSV 59525: el INE responde 204 a su descarga, así que su control municipal queda anulado. El nivel barrio rehecho es idéntico al publicado.
- `c75.py` rehace `cmar` y `cafr`. Solo vale para ERACIS: en los cuatro centros de la capital no prorratea, y por eso se aparta de lo publicado en `zonass`.

Para los demás indicadores (estudios, ocupados, lugar de nacimiento, SIMA, empresas, vivienda turística, ADRH) se usaron sin cambios los scripts de su fase y la cadena `construir/todo.py`. El nivel `eracis` les llega porque sus niveles salen de `cpob`, que ya lo tiene.

Orden de ejecución:

1. Se rehace cada fase y luego `transplanta_eracis.py`.
2. `construir/actualiza.py --escribe` corrige u5, u75 y u10 en ERACIS: 176 celdas.
3. `elec_ambitos.py RAIZ --escribe`.
4. `genera_ipva.py`.
