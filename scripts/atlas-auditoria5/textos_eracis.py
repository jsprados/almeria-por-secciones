#!/usr/bin/env python3
"""Control de población de las zonas ERACIS (datos/unidades.json): comas y decimales en su sitio.

scripts/atlas-p10-eracis/nivel/e_registro.py pasaba a punto todas las comas de la frase, y no solo las de los millares:
decía «padrón municipal. enero de 2024» y «88.7 %» por «padrón municipal, enero de 2024» y «88,7 %». Aquí se vuelve a
escribir la frase con las mismas cifras, que están en datos/comprobaciones.json, en el control y en la nota de cada zona.
Se para si alguna zona no lleva ni la frase anterior ni la corregida.

Uso: python3 scripts/atlas-auditoria5/textos_eracis.py [--escribe]
Sin --escribe solo informa."""
import argparse
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def frase(c, mil, dec):
    if c.get('cap') is not None:
        return (f"{c['fuente']}: {mil(c['valor'])} personas; sus secciones suman {mil(c['cap'])} en el Censo Anual "
                f"a 1 de enero de {c['anio_cap']} ({dec(c['ratio_pct'])} %).")
    return (f"{c['fuente']}: {mil(c['valor'])} personas en la zona, {mil(c['cubierta_por_mayoria'])} "
            "en las secciones donde es mayoría.")


def anterior(c):
    return frase(c, lambda n: f'{int(n):,}', str).replace(',', '.')


def corregida(c):
    return frase(c, lambda n: f'{int(n):,}'.replace(',', '.'), lambda x: str(x).replace('.', ','))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--escribe', action='store_true', help='cambia datos/unidades.json')
    a = ap.parse_args()
    with open(os.path.join(RAIZ, 'datos', 'comprobaciones.json'), encoding='utf-8') as f:
        zonas = json.load(f)['eracis']['zonas']
    ruta = os.path.join(RAIZ, 'datos', 'unidades.json')
    with open(ruta, encoding='utf-8') as f:
        crudo = f.read()
    U = json.loads(crudo)
    escrito = lambda d: json.dumps(d, ensure_ascii=False, separators=(',', ':'))  # noqa: E731
    if escrito(U) != crudo.rstrip('\n'):
        sys.exit('datos/unidades.json no se vuelve a escribir igual: no se toca')
    cambios = 0
    for cod, z in sorted(zonas.items()):
        if not z.get('control'):
            continue
        a_, b = anterior(z['control']), corregida(z['control'])
        for campo in ('control', 'nota'):
            t = U['unidades'][cod][campo]
            if t.count(a_) == 1:
                U['unidades'][cod][campo] = t.replace(a_, b)
                cambios += 1
            elif t.count(b) != 1:
                sys.exit(f'{cod}, {campo}: no lleva la frase esperada')
        print(f'{cod}: {b}')
    print(f'Textos corregidos: {cambios}')
    if a.escribe and cambios:
        with open(ruta, 'w', encoding='utf-8') as f:
            f.write(escrito(U) + ('\n' if crudo.endswith('\n') else ''))


if __name__ == '__main__':
    main()
