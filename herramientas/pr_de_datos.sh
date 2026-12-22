#!/usr/bin/env bash
# Rama, commit y pull request en borrador con lo que ha cambiado la actualización de datos.
# Lo llama .github/workflows/actualiza-datos.yml después de construir/actualiza.py.
#
# Necesita: gh con GH_TOKEN, GITHUB_REPOSITORY, EJECUCION (enlace a la ejecución), S (carpeta de salida de la cadena) y
# crudos/ (sus descargas).
# Renueva la referencia de la vigilancia en el mismo commit: con referencia_nueva.json, si existe, la del INE y la del
# alquiler; con las descargas de la cadena, la de los años del IECA que ha rehecho.
#
# - Cambia datos/: PR «Datos: actualización desde la cadena», que cierra las incidencias «Datos nuevos» de lo que ha rehecho
#   la cadena (tablas y viviendas turísticas del INE, base SERPAVI del alquiler y años del IECA).
# - Solo cambia la referencia: PR «Vigilancia: referencia al día», sin tocar datos/.
# - Nada cambia: no hace nada.
# Una sola pull request de cada clase abierta a la vez. Si ya hay una con los mismos valores no se repite; si trae
# otros, se comenta en ella con el informe nuevo.
set -euo pipefail

REFERENCIA=herramientas/vigilancia/referencia.json
API="repos/${GITHUB_REPOSITORY}"
resumen() { echo "$*" | tee -a "${GITHUB_STEP_SUMMARY:-/dev/null}"; }
# GitHub no admite más de 65.536 caracteres en el cuerpo de una pull request
recorta() {
  python3 - "$1" <<'PY'
import sys
texto = open(sys.argv[1], encoding='utf-8').read()
corte = '\n\n(Texto cortado: el informe completo está en los ficheros de la ejecución.)'
print(texto if len(texto) <= 30000 else texto[:30000] + corte)
PY
}

if [ -s referencia_nueva.json ]; then cp referencia_nueva.json "$REFERENCIA"; fi
python3 herramientas/vigila_fuentes.py referencia-ieca --crudos crudos

if ! git diff --quiet -- datos; then
  clase=datos/actualizacion
  titulo="Datos: actualización desde la cadena ($(date -u +%F))"
  huella=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['huella'])" "$S/informe_actualizacion.json")
elif ! git diff --quiet -- "$REFERENCIA"; then
  clase=datos/referencia
  titulo="Vigilancia: referencia al día, sin cambios en datos/ ($(date -u +%F))"
  huella=$(git hash-object "$REFERENCIA" | cut -c1-16)
else
  resumen "Nada que cambiar: datos/ y la referencia de la vigilancia están al día."
  exit 0
fi

previa=$(gh api "$API/pulls?state=open&per_page=100" --jq "[.[] | select(.head.ref | startswith(\"$clase-\")) | .number][0] // empty")
if [ -n "$previa" ]; then
  if [ "$clase" = datos/actualizacion ]; then
    python3 herramientas/incidencia.py --numero "$previa" --cuerpo "$S/informe_actualizacion.md" --marca "$huella" \
      --pie "La rama de esta pull request no lleva estos cambios: para tenerlos, ciérrala y lanza otra vez el flujo. Ejecución: $EJECUCION"
  fi
  resumen "Ya hay una pull request abierta de esta clase (#$previa): no se abre otra."
  exit 0
fi

# incidencias de la vigilancia que esta pull request resuelve: las de lo que ha rehecho la cadena
tablas=$(python3 -c "import json,sys; print('|'.join(json.load(open(sys.argv[1]))['ine']))" "$REFERENCIA")
ieca=$(python3 -c "import json,sys; print(''.join(f'|{f.upper()} {a}' for f, x in json.load(open(sys.argv[1]))['consultas_ieca'].items() for a in x))" "$S/informe_diferencias.json")
cierra=$(gh api "$API/issues?state=open&per_page=100" \
  --jq ".[] | select(.pull_request == null) | select(.title | test(\"^Datos nuevos: (tabla ($tablas|5 de viviendas turísticas)|base SERPAVI del alquiler$ieca)\$\")) | \"Closes #\\(.number)\"")

{
  if [ "$clase" = datos/actualizacion ]; then
    echo "Pull request abierta por el flujo **Actualización de datos** ([ejecución]($EJECUCION))."
    echo
    echo "Antes de fusionar: revisar el informe, la cobertura y los textos que cita, y esperar a Comprobaciones, Navegador y Cadena, que se lanzan sobre esta rama. Al fusionar, main deja de coincidir con la página de claude.ai hasta que se republique con el sí del responsable."
    echo
    recorta "$S/informe_actualizacion.md"
    echo
    echo "<details><summary>Informe de la cadena</summary>"
    echo
    recorta "$S/informe_diferencias.md"
    echo
    echo "</details>"
  else
    echo "Alguna de las tablas de origen ha cambiado, pero la cadena da los mismos valores para Almería ([ejecución]($EJECUCION))."
    echo
    echo "Esta pull request no toca datos/ ni la página: solo renueva la referencia con la que compara la vigilancia semanal, para que no repita el aviso."
  fi
  if [ -n "$cierra" ]; then echo; echo "$cierra"; fi
  echo
  echo "<!-- aviso:$huella -->"
} > cuerpo_pr.md

rama="$clase-$(date -u +%Y%m%d-%H%M)"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git checkout -q -b "$rama"
git add datos "$REFERENCIA"
git commit -q -m "$titulo" -m "Ejecución: $EJECUCION"
git push -q origin "$rama"

if url=$(gh api "$API/pulls" -f title="$titulo" -f head="$rama" -f base=main -F draft=true -F body=@cuerpo_pr.md --jq .html_url); then
  resumen "Pull request en borrador: $url"
else
  printf '%s\n' "La rama **$rama** está lista, pero el flujo no ha podido abrir la pull request. ¿Falta permitir en Settings → Actions → General que Actions cree pull requests?" > aviso_rama.md
  python3 herramientas/incidencia.py --insiste --titulo "Datos: actualización lista en una rama, sin pull request" --cuerpo aviso_rama.md --pie "Ejecución: $EJECUCION"
fi
for flujo in comprobaciones.yml navegador.yml cadena.yml; do
  gh workflow run "$flujo" --ref "$rama" || echo "::warning::No se ha podido lanzar $flujo sobre $rama"
done
