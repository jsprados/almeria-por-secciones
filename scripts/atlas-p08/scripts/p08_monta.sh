#!/bin/bash
# P08 · monta el sitio: BASE (sitio de partida) -> SALIDA (sitio con partidos judiciales). Requiere shapely, pyproj, openpyxl.
# Uso: bash p08_monta.sh BASE SALIDA
set -euo pipefail
BASE=$1; S=$2; P=/mnt/project-files; D=$P/atlas-p08; T=$(mktemp -d)
python3 $D/scripts/p08_asignacion.py "$BASE" $D/fuentes/partidos_judiciales_almeria_fuentes.json $P/atlas-menu/fuentes/Agrupaciones_territoriales_Almeria.xlsx $D/asignacion.json > $T/asig.log
python3 $D/scripts/p08_construye.py $P/atlas-p06/scripts/p06_agregados.py "$BASE" $P/atlas-p06/asignacion.json $P/uploads/hearth $D/asignacion.json $D/fuentes/partidos_judiciales_almeria_fuentes.json $T/out > $T/construye.log
rm -rf "$S"; cp -r "$BASE" "$S"; cp $T/out/datos/*.json "$S/datos/"; cp $T/out/geo/pjud_2026.json "$S/geo/"; cp $T/out/informe_p08.json $D/
python3 - "$S/js/metodo.js" $D/scripts/metodo_pj.js <<'PY'
import sys
S, F = sys.argv[1:3]; s = open(S).read(); f = open(F).read()
assert 'function metodoPJ' not in s
for a, b in [('async function metodo(){', f + 'async function metodo(){'), (' const SSM=metodoSS();', ' const SSM=metodoSS();const PJM=metodoPJ();'),
             ("${SSM?SSM.nav:''}", "${SSM?SSM.nav:''}${PJM?PJM.nav:''}"), (" ${SSM?SSM.html:''}", " ${SSM?SSM.html:''}\n ${PJM?PJM.html:''}")]:
    assert s.count(a) == 1, a; s = s.replace(a, b)
open(S, 'w').write(s)
PY
node --check "$S/js/metodo.js"; cmp "$BASE/index.html" "$S/index.html"
tail -3 $T/construye.log; echo "sitio: $S"
