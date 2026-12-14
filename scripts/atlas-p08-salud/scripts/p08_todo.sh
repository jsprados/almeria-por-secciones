#!/bin/bash
# P08 salud: reconstrucción completa. Uso: bash p08_todo.sh BASE (carpeta de sitio de partida) ; deja el resultado en ../sitio
set -e
D=$(cd "$(dirname "$0")/.." && pwd); BASE=$(cd "$1" && pwd); T=$(mktemp -d)
python3 -I $D/scripts/p08_fuentes.py $D/fuentes/mapa_ap_almeria_pdf_texto.txt $D/fuentes/fuentes_salud.json
python3 -I $D/scripts/p08_asignacion.py $BASE $D/fuentes/fuentes_salud.json $D/asignacion_salud.json > /dev/null
python3 -I $D/scripts/p08_agregados.py $BASE $D/asignacion_salud.json /mnt/project-files/uploads/hearth $T > $D/agregados.log
python3 -I $D/scripts/p08_registro.py $BASE $D/asignacion_salud.json $T > $D/registro.log
rm -rf $D/sitio && cp -r $BASE $D/sitio && cp $T/datos/*.json $D/sitio/datos/ && cp $T/geo/*.json $D/sitio/geo/ && cp $T/informe_agregados_control.json $T/superficies.json $D/
cmp $BASE/index.html $D/sitio/index.html && echo "index.html sin cambios"
