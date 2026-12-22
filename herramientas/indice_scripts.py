#!/usr/bin/env python3
"""Índice de los scripts archivados: scripts/INDICE.json.

Para cada script y cada esquema JSON de scripts/: huella sha256, líneas, primera línea de la descripción y ficheros de
datos/ y geo/ que nombra. Conserva la ruta de origen de los que ya la tienen.

Uso: python3 herramientas/indice_scripts.py [--escribe]
Sin --escribe solo compara. Códigos de salida: 0 al día (o escrito), 1 desfasado.
"""
import ast
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def descripcion(ruta: Path, texto: str) -> str:
    """Primera línea de la descripción del script, o de su primer comentario."""
    if ruta.suffix == ".py":
        try:
            doc = ast.get_docstring(ast.parse(texto))
        except SyntaxError:
            doc = None
        if doc:
            return doc.strip().splitlines()[0]
    for linea in texto.splitlines()[:5]:
        m = re.match(r"\s*(?:#(?!!)|//|/\*+)\s*(.+?)\s*(?:\*/)?$", linea)
        if m:
            return m.group(1)
    return ""


def nombrados(texto: str, carpeta: Path) -> list:
    """Ficheros de datos/ o geo/ cuyo nombre aparece en el script como literal."""
    literales = set(re.findall(r"""['"`/]([a-z][a-z0-9_]*)(?:\.json)?['"`]""", texto, re.I))
    return sorted(f.stem for f in carpeta.glob("*.json") if f.stem in literales)


def compara(raiz: Path):
    """(índice publicado, entradas que le corresponden hoy, rutas sin indexar, con otra huella o que ya no están)."""
    publicado = json.loads((raiz / "scripts" / "INDICE.json").read_text(encoding="utf-8"))
    antes, out = {x["ruta"]: x for x in publicado["scripts"]}, []
    for f in sorted((raiz / "scripts").rglob("*")):
        if not f.name.endswith((".py", ".mjs", ".cjs", ".sh", ".schema.json")):
            continue
        ruta, crudo = f.relative_to(raiz).as_posix(), f.read_bytes()
        texto, previo = crudo.decode("utf-8", "replace"), antes.get(ruta, {})
        sha = hashlib.sha256(crudo).hexdigest()
        if previo.get("sha256") == sha:
            out.append(previo)
            continue
        out.append({"ruta": ruta, **({"origen": previo["origen"]} if "origen" in previo else {}), "sha256": sha,
                    "lineas": len(texto.splitlines()), "descripcion": descripcion(f, texto),
                    "nombra_datos": nombrados(texto, raiz / "datos"), "nombra_geo": nombrados(texto, raiz / "geo")})
    ahora = {x["ruta"] for x in out}
    return publicado, out, sorted([x["ruta"] for x in out if antes.get(x["ruta"], {}).get("sha256") != x["sha256"]] + list(set(antes) - ahora))


def main() -> int:
    publicado, nuevo, desfase = compara(RAIZ)
    print(f"{len(nuevo)} scripts, {len(desfase)} sin indexar, con otra huella o que ya no están")
    for r in desfase:
        print(" -", r)
    if not desfase:
        return 0
    if "--escribe" not in sys.argv:
        return 1
    publicado.update(generado=datetime.date.today().isoformat(), generado_por="herramientas/indice_scripts.py", scripts=nuevo)
    (RAIZ / "scripts" / "INDICE.json").write_text(json.dumps(publicado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
