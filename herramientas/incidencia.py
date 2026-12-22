#!/usr/bin/env python3
"""Abre una incidencia en el repositorio, o comenta la que ya haya con el mismo título, sin repetir avisos.

Cada texto lleva una marca oculta con su huella. Si la marca ya está en una incidencia con ese título (en el
cuerpo o en un comentario), no se escribe nada. Las cerradas también cuentan: cerrar una incidencia es decir
«visto». Con --insiste solo cuentan las abiertas: sirve para los fallos, que hay que volver a avisar si el
problema reaparece después de cerrarla.

Uso:
  python3 herramientas/incidencia.py --titulo «…» --cuerpo fichero.md [--pie «…»] [--insiste]
  python3 herramientas/incidencia.py --numero 45 --cuerpo fichero.md [--marca <huella>]   # comenta esa incidencia o PR

El pie no cuenta para la huella (enlace a la ejecución, fecha). Necesita GITHUB_TOKEN (o GH_TOKEN) y
GITHUB_REPOSITORY. Solo biblioteca estándar.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.request

API = os.environ.get("GITHUB_API_URL", "https://api.github.com")
MAXIMO = 60000  # GitHub admite 65.536 caracteres por texto


def huella(texto: str) -> str:
    return hashlib.sha256(texto.encode()).hexdigest()[:16]


class Repo:
    def __init__(self, repo: str, token: str):
        self.base = f"{API}/repos/{repo}"
        self.cab = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                    "User-Agent": "github-actions", "X-GitHub-Api-Version": "2022-11-28"}

    def llama(self, ruta, datos=None):
        url = ruta if ruta.startswith("http") else self.base + ruta
        req = urllib.request.Request(url, data=json.dumps(datos).encode() if datos else None,
                                     method="POST" if datos else "GET", headers=self.cab)
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"null")

    def paginas(self, ruta):
        n = 1
        while True:
            lote = self.llama(f"{ruta}{'&' if '?' in ruta else '?'}per_page=100&page={n}")
            yield from lote
            if len(lote) < 100:
                return
            n += 1

    def con_titulo(self, titulos) -> list:
        """Incidencias, abiertas o cerradas, con alguno de esos títulos."""
        return [i for i in self.paginas("/issues?state=all") if "pull_request" not in i and i["title"] in titulos]

    def dicho(self, i, marca) -> bool:
        return marca in (i.get("body") or "") or any(
            marca in (c.get("body") or "") for c in self.paginas(f"/issues/{i['number']}/comments"))

    def avisa(self, titulo, cuerpo, marca, mismas=None, insiste=False) -> dict:
        """Abre, comenta o calla. mismas: incidencias ya leídas con con_titulo()."""
        mismas = [i for i in (self.con_titulo({titulo}) if mismas is None else mismas) if i["title"] == titulo]
        abierta = next((i for i in mismas if i["state"] == "open"), None)
        dicha = next((i for i in mismas if (i["state"] == "open" or not insiste) and self.dicho(i, marca)), None)
        if dicha:
            return {"titulo": titulo, "url": dicha["html_url"],
                    "accion": "ya abierta, sin novedad" if dicha["state"] == "open" else "ya avisada y cerrada"}
        if abierta:
            self.llama(f"/issues/{abierta['number']}/comments", {"body": cuerpo})
            return {"titulo": titulo, "accion": "comentario", "url": abierta["html_url"]}
        return {"titulo": titulo, "accion": "abierta", "url": self.llama("/issues", {"title": titulo, "body": cuerpo})["html_url"]}

    def comenta(self, numero, cuerpo, marca) -> dict:
        i = self.llama(f"/issues/{numero}")
        if self.dicho(i, marca):
            return {"titulo": i["title"], "accion": "sin novedad", "url": i["html_url"]}
        self.llama(f"/issues/{numero}/comments", {"body": cuerpo})
        return {"titulo": i["title"], "accion": "comentario", "url": i["html_url"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--titulo")
    ap.add_argument("--numero", type=int)
    ap.add_argument("--cuerpo", required=True, help="fichero con el texto")
    ap.add_argument("--pie", default="")
    ap.add_argument("--marca", help="huella del aviso; por omisión, la del texto")
    ap.add_argument("--insiste", action="store_true")
    a = ap.parse_args(argv)
    if bool(a.titulo) == bool(a.numero):
        ap.error("hace falta --titulo o --numero, uno de los dos")
    token, repo = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
    if not (token and repo):
        print("faltan GITHUB_TOKEN o GITHUB_REPOSITORY", file=sys.stderr)
        return 1
    with open(a.cuerpo, encoding="utf-8", errors="replace") as f:  # un registro cortado puede partir una letra
        texto = f.read().strip()
    marca = f"<!-- aviso:{a.marca or huella(texto)} -->"
    if len(texto) > MAXIMO:
        texto = texto[:MAXIMO] + "\n\n(Texto cortado: el informe completo está en los ficheros de la ejecución.)"
    cuerpo = "\n\n".join(x for x in (texto, a.pie, marca) if x)
    r = Repo(repo, token)
    hecho = r.comenta(a.numero, cuerpo, marca) if a.numero else r.avisa(a.titulo, cuerpo, marca, insiste=a.insiste)
    print(f"{hecho['accion']}: {hecho['titulo']} {hecho['url']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
