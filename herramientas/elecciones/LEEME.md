# Carga de elecciones municipales por mesa

`carga_municipales.py` deja preparada la carga de las elecciones municipales de mayo de 2027 en el bloque Elecciones, con el mismo método por mesa del Ministerio del Interior que las de 2019 y 2023 (fase P11 del plan de mejora). Reúne en un solo script, sin cambiar ninguna regla, lo que en diciembre de 2026 se hizo en cuatro pasos: `scripts/atlas-p11/scripts/e2_interior.py` (lectura), `e6_emitir_tipo.py` (controles y emisión), `scripts/atlas-p10/scripts/e11_otros.py` (familias, agregados propios y alta en el manifiesto) y la exclusión, a mano, de las secciones de Fiñana y Garrucha en 2023. Python 3, sin dependencias.

## Uso

```
# 1. Solo comprobar (no escribe en la página)
python3 -I herramientas/elecciones/carga_municipales.py --zip 04202705_MESA.zip --id m20270523 --aportado 2027-06-15

# 2. Escribir datos/elec/m20270523.json y darla de alta en datos/manifiesto.json
python3 -I herramientas/elecciones/carga_municipales.py --zip 04202705_MESA.zip --id m20270523 --aportado 2027-06-15 --registrar
```

El ZIP es el de resultados por mesa del Área de descargas de infoelectoral (`04AAAAMM_MESA.zip`). El id es `m` más la fecha de la elección; el script comprueba que coincide con la del fichero 02. Cada ejecución deja un informe de controles (`<id>_controles.json`) con la lectura, los seccionados probados, las mesas sin casar, la suma de las mesas frente al total provincial y frente a cada resultado municipal publicado, y el casado final.

## Seccionado

Se prueba el seccionado del año de la elección y el del siguiente (2019 casó con el de 2019; 2023, con el de 2024, porque el de 2023 casa el 99,33 %), y se toma el primero que casa al 100 %. Si ninguno de los dos está cargado en `geo/`, el script se detiene: antes hay que cargar el seccionado vigente el día de la elección. `--seccionado AAAA` fuerza otro año; entonces queda escrito en la procedencia que se eligió a mano.

## Paradas

No escribe nada si el ZIP no trae los ficheros 02, 03 y 05 a 10; si la fecha del 02 no es la del id; si un registro no mide lo que dice `FICHEROS.doc`; si hay mesas o votos sin registro de mesa; si ningún seccionado casa al 100 %; si la provincia no es la suma de los municipios; si un municipio con valor por sección no es la suma de sus secciones, o un distrito la de las suyas; si secciones y distritos (con valor o sin dato) no son exactamente los del seccionado; o si dos candidaturas caen en la misma familia.

## Prueba de reproducción

Con los ZIP de 2023 y 2019 (`04202305_MESA.zip`, sha256 `20dac696…`, y `04201905_MESA.zip`, sha256 `b8b1c649…`, que no están en el repositorio):

```
python3 -I herramientas/elecciones/carga_municipales.py --zip 04202305_MESA.zip --id m20230528 --aportado 2026-12-10 --compara datos/elec/m20230528.json
python3 -I herramientas/elecciones/carga_municipales.py --zip 04201905_MESA.zip --id m20190526 --aportado 2026-12-10 --compara datos/elec/m20190526.json
```

Resultado el 18 de diciembre de 2026: los dos ficheros salen idénticos byte a byte a los publicados, salvo el campo `procedencia.script`, que los publicados no tienen porque son anteriores al script. Con `--registrar` sobre una copia del sitio, `datos/manifiesto.json` queda idéntico byte a byte. En 2023, el script encuentra solo las dos exclusiones que se hicieron a mano (Fiñana, 04045, y Garrucha, 04049, cuyas mesas no suman su resultado municipal publicado), y la diferencia entre la suma de las mesas y el total provincial del fichero 07 se explica entera por esos dos municipios.
