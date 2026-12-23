#!/usr/bin/env python3
"""Comprueba los enlaces de las fuentes que enseña el pie de la página (datos/enlaces.json).

Abre cada dirección y busca en la respuesta lo que el registro declara en «dice» (una frase, o varias que tienen que estar
todas), para que falle también el enlace que responde pero ya lleva a otra página. Según el destino:
- Tablas del INE: el título tiene que ser el registrado en «tablas_ine».
- BADEA (IECA): las páginas se dibujan con JavaScript; se mira la respuesta de la que toman el título, la ficha de cada
  consulta o el índice de cada producto.
- PDF: se lee el texto con pdftotext. Si no está instalado, solo se comprueba que es un PDF, y se dice.

Cada servidor se consulta de uno en uno, con la pausa de herramientas/vigila_fuentes.py; los servidores, a la vez.

Lo ejecuta cada lunes el flujo .github/workflows/enlaces.yml, que abre una incidencia con los que fallan (--md).

Uso: python3 herramientas/comprueba_enlaces.py [--solo boe.es] [--json informe.json] [--md incidencia.md]
Códigos de salida: 0 todos comprobados; 1 alguno falla; 2 ninguno falla, pero alguno no ha respondido desde aquí (o el
servidor rechaza a los programas: 401, 403 y 429).
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from vigila_fuentes import DATOS, Red, ieca

# lo que se pide en lugar de una página de BADEA: la ficha de una consulta o el índice de un producto
BADEA = ((re.compile(r"/badea/operaciones/consulta/anual/(\d+)\?"), ieca.API + "consulta/metainfo/{}"),
         (re.compile(r"/badea/informe/anual\?.*\bidNode=(\d+)"), ieca.INDICE))


def enlaces(reg: dict) -> dict:
    """{url: {frases, donde}} de todo el registro; una dirección repetida se abre una sola vez con todas sus frases."""
    out: dict[str, dict] = {}

    def pon(url, dice, donde):
        x = out.setdefault(url, {"frases": [], "donde": []})
        x["frases"] += [f for f in ([dice] if isinstance(dice, str) else dice) if f not in x["frases"]]
        x["donde"].append(donde)

    for tabla, titulo in reg["tablas_ine"]["titulos"].items():
        pon(reg["tablas_ine"]["url"].replace("{tabla}", tabla), f"{titulo}({tabla})", f"tabla {tabla}")
    for clave, f in reg["fuentes"].items():
        for x in [*f["enlaces"], *(x for m in f.get("mas", []) for x in m["enlaces"])]:
            pon(x["url"], x["dice"], f"{clave}: {x['texto']}")
    return out


def llano(t: str) -> str:
    """Texto sin etiquetas, sin espacios antes de un paréntesis ni un punto final sobrante, y en minúsculas."""
    t = html.unescape(re.sub(r"<(script|style)\b[\s\S]*?</\1>|<[^>]+>", " ", t))
    return re.sub(r"[ .]+\(", "(", re.sub(r"\s+", " ", t)).strip().casefold()


def texto_pdf(cuerpo: bytes) -> str | None:
    if not shutil.which("pdftotext"):
        return None
    return subprocess.run(["pdftotext", "-", "-"], input=cuerpo, capture_output=True, check=True).stdout.decode("utf-8", "replace")


def comprueba(red: Red, url: str, frases: list[str]) -> tuple[str, str]:
    """(estado, detalle): bien, falla o sin_respuesta."""
    pide = next((destino.format(m.group(1)) for patron, destino in BADEA if (m := patron.search(url))), url)
    try:
        _, cab, cuerpo = red.get(pide, intentos=2, tiempo=60)
    except RuntimeError as e:
        return ("falla" if re.match(r"HTTP 4(?!0[13]|29)", str(e)) else "sin_respuesta"), str(e).split(" en http")[0]
    if cuerpo[:5] == b"%PDF-":
        t = texto_pdf(cuerpo)
        if t is None:
            return "bien", "es un PDF; sin pdftotext, no se ha leído"
    else:
        juego = re.search(r"charset=([\w-]+)", cab.get("Content-Type", ""))
        t = cuerpo.decode(juego.group(1) if juego else "utf-8", "replace")
        if pide != url:  # JSON con los acentos y las etiquetas escapados
            t = json.dumps(json.loads(t), ensure_ascii=False)
    t = llano(t)
    faltan = [f for f in frases if llano(f) not in t]
    return ("falla", "no dice: " + " | ".join(faltan)) if faltan else ("bien", "")


def incidencia_md(fallan: list) -> str:
    return "\n".join([
        "Al abrir los enlaces de las fuentes que enseña el pie de la página, estos ya no llevan a donde deben:", "",
        *(f"- **{'; '.join(r['donde'])}**: {r['detalle']}. <{r['url']}>" for r in fallan), "",
        "Para arreglarlo: buscar la dirección actual del mismo documento en la web del mismo organismo, cambiarla en "
        "`datos/enlaces.json` y comprobarla con `herramientas/comprueba_enlaces.py`. Si el documento ya no está publicado, decide "
        "el autor.", ""])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--solo", help="solo las direcciones que contengan este texto")
    ap.add_argument("--json", help="fichero en el que se guarda el resultado de cada enlace")
    ap.add_argument("--md", help="fichero en el que se escribe el aviso, si falla alguno")
    a = ap.parse_args()
    todos = enlaces(json.loads((DATOS / "enlaces.json").read_text(encoding="utf-8")))
    por_host: dict[str, list] = {}
    for url, x in todos.items():
        if not a.solo or a.solo in url:
            por_host.setdefault(urllib.parse.urlsplit(url).hostname, []).append((url, x))

    def servidor(lista):
        red = Red()
        return [{"url": url, "donde": x["donde"], "estado": e, "detalle": d}
                for url, x in lista for e, d in [comprueba(red, url, x["frases"])]]

    with ThreadPoolExecutor(max(1, len(por_host))) as grupo:
        res = [r for lote in grupo.map(servidor, por_host.values()) for r in lote]
    for host, lista in por_host.items():
        mios = [r for r in res if urllib.parse.urlsplit(r["url"]).hostname == host]
        print(f"{host}: {sum(r['estado'] == 'bien' for r in mios)} de {len(lista)}")
        for r in mios:
            if r["detalle"]:
                print(f"  {r['estado']}: {'; '.join(r['donde'])}: {r['detalle']}\n    {r['url']}")
    n = {e: sum(r["estado"] == e for r in res) for e in ("bien", "falla", "sin_respuesta")}
    print(f"Enlaces: {len(res)}. Comprobados: {n['bien']}. Fallan: {n['falla']}. Sin respuesta desde aquí: {n['sin_respuesta']}.")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"recuento": n, "enlaces": res}, f, ensure_ascii=False, indent=1)
    fallan, mudos = ([r for r in res if r["estado"] == e] for e in ("falla", "sin_respuesta"))
    if a.md and fallan:
        with open(a.md, "w", encoding="utf-8") as f:
            f.write(incidencia_md(fallan))
    if os.environ.get("GITHUB_ACTIONS"):  # notas en la página de la ejecución
        print(f"::notice title=Enlaces de las fuentes::Direcciones: {len(res)}. Comprobadas: {n['bien']}. Fallan: {n['falla']}. "
              f"Sin respuesta: {n['sin_respuesta']}")
        for r in (fallan + mudos)[:10]:  # las que GitHub enseña por paso
            nota = "Enlace que falla" if r["estado"] == "falla" else "Enlace sin respuesta desde GitHub"
            print(f"::warning title={nota}::" + f"{'; '.join(r['donde'])}: {r['detalle']}. {r['url']}".replace("%", "%25"))
    return 1 if n["falla"] else 2 if n["sin_respuesta"] else 0


if __name__ == "__main__":
    sys.exit(main())
