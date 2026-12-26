#!/usr/bin/env python3
"""Escribe sitemap.xml: la portada y una dirección por unidad (https://atlasalmeria.es/?u=<código>), en español y en inglés.

Entran los niveles de la escalera territorial y las zonas ERACIS: provincia, comarca, municipio, distrito, sección, barrio
y ERACIS. Las demás agrupaciones (zonas de servicios sociales, de salud, partidos judiciales, arciprestazgos) tienen Ficha,
pero no se ofrecen a los buscadores. Cada dirección lleva sus alternativas de idioma (hreflang), también la suya,
como pide Google. Los códigos salen de datos/unidades.json: si cambian (seccionado nuevo, corrección de códigos), hay que
volver a ejecutarlo.

Uso, desde la raíz del repositorio:
  python3 herramientas/sitemap/genera_sitemap.py              escribe sitemap.xml
  python3 herramientas/sitemap/genera_sitemap.py --comprueba  falla si sitemap.xml no es el que sale de datos/unidades.json
"""
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

RAIZ = Path(__file__).resolve().parents[2]
WEB = 'https://atlasalmeria.es/'
NIVELES = ['provincia', 'comarca', 'municipio', 'distrito', 'seccion', 'barrio', 'eracis']


def direccion(u, en):
    if u:
        return f'{WEB}?u={u}' + ('&lang=en' if en else '')
    return WEB + ('?lang=en' if en else '')


def entrada(u, en):
    es_, en_ = direccion(u, False), direccion(u, True)
    alt = ''.join(f'  <xhtml:link rel="alternate" hreflang="{h}" href="{escape(d)}"/>\n'
                  for h, d in (('es', es_), ('en', en_), ('x-default', es_)))
    return f' <url>\n  <loc>{escape(en_ if en else es_)}</loc>\n{alt} </url>\n'


def genera():
    unidades = json.loads((RAIZ / 'datos' / 'unidades.json').read_text(encoding='utf-8'))['unidades']
    codigos = []
    for nivel in NIVELES:
        cs = sorted(c for c, v in unidades.items() if v['l'] == nivel)
        if not cs:
            sys.exit(f'datos/unidades.json no tiene unidades de nivel {nivel}')
        codigos += cs
    for c in codigos:
        if not c.isascii() or not c.isalnum() or not 2 <= len(c) <= 12:
            sys.exit(f'el código «{c}» no cabe en ?u= (index.html acepta de 2 a 12 letras o cifras)')
    cuenta = {n: sum(unidades[c]['l'] == n for c in codigos) for n in NIVELES}
    cuerpo = ''.join(entrada(u, en) for u in [''] + codigos for en in (False, True))
    texto = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             f'<!-- Escrito por herramientas/sitemap/genera_sitemap.py desde datos/unidades.json: la portada y {len(codigos)} unidades '
             f'({", ".join(f"{n} {k}" for n, k in cuenta.items())}), cada una en español y en inglés. No editar a mano. -->\n'
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
             + cuerpo + '</urlset>\n')
    return texto, len(codigos), cuenta


def main():
    texto, n, cuenta = genera()
    destino = RAIZ / 'sitemap.xml'
    if '--comprueba' in sys.argv:
        actual = destino.read_text(encoding='utf-8') if destino.exists() else ''
        if actual != texto:
            sys.exit('sitemap.xml no coincide con datos/unidades.json: python3 herramientas/sitemap/genera_sitemap.py')
        print(f'sitemap.xml al día: {n} unidades, {2 * (n + 1)} direcciones')
        return
    destino.write_text(texto, encoding='utf-8')
    print(f'sitemap.xml: {n} unidades ({cuenta}), {2 * (n + 1)} direcciones')


if __name__ == '__main__':
    main()
