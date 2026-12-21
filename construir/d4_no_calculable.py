#!/usr/bin/env python3
"""Estado «no_calculable» en los cocientes del Censo Anual de Población cuando el
denominador es 0 (regla D4 de la auditoría del 10-12-2026).

Sustituye al scripts/d4_no_calculable.py que nombran las procedencias de cm15,
cm65, cdep, cenv, cmasc, cext y cnx y que no se conservó. Trabaja sobre el
fichero publicado, como el original: lee el denominador de cada unidad y año en
la tabla del INE y, si es 0, escribe [null, "no_calculable", motivo].

Niveles: sección, municipio y provincia con el recuento del INE; distrito, como
suma de sus secciones del año. Los ámbitos propios no se tocan.

Tablas: 69109 (edad: cm15, cm65, cdep, cenv). cmasc, cext y cnx necesitan 69106
y 69107; si no están en --crudos, se informa y no se tocan.

Uso: python3 construir/d4_no_calculable.py --crudos <carpeta> [--datos datos] [--escribe <carpeta>]
Sin --escribe solo comprueba: termina con error si alguna celda del fichero
publicado no coincide con la regla.
"""
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ine  # noqa: E402

JOVEN = [f'De {a} a {a + 4} años' for a in (0, 5, 10)]
ADULTO = [f'De {a} a {a + 4} años' for a in range(15, 65, 5)]
# fichero: (tabla, función del denominador sobre los recuentos por grupo, motivo)
COCIENTES = {
    'cm15': ('69109', lambda g: g['total'], 'sin población'),
    'cm65': ('69109', lambda g: g['total'], 'sin población'),
    'cdep': ('69109', lambda g: sum(g[x] for x in ADULTO), 'sin población de 15 a 64 años'),
    'cenv': ('69109', lambda g: sum(g[x] for x in JOVEN), 'sin población de 0 a 14 años'),
    'cmasc': ('69106', lambda g: g['mujeres'], 'sin mujeres'),
    'cext': ('69106', lambda g: g['total'], 'sin población'),
    'cnx': ('69107', lambda g: g['total'], 'sin población'),
}


def recuentos_69109(ruta):
    """{(nivel, código, año): {grupo de edad o 'total': personas}} de ambos sexos y todas las nacionalidades."""
    R = collections.defaultdict(lambda: collections.defaultdict(float))
    for s in json.load(open(ruta, encoding='utf-8')):
        md = {m['T3_Variable']: m for m in s['MetaData']}
        lv = next((ine.NIVELES_INE[k] for k in md if k in ine.NIVELES_INE), None)
        if lv is None or md.get('Sexo', {}).get('Nombre') != 'Total' or md.get('Nacionalidad', {}).get('Nombre', 'Total') != 'Total':
            continue
        c = str(md[[k for k in md if k in ine.NIVELES_INE][0]]['Codigo'])
        g = 'total' if 'Totales de edad' in md else (md.get('Grupos de edad') or md.get('Semiintervalos de edad'))['Nombre']
        for x in s['Data']:
            if x.get('Valor') is not None:
                R[(lv, c, x['Anyo'])][g] += x['Valor']
    # distrito: suma de sus secciones del año
    for (lv, c, y), g in list(R.items()):
        if lv == 'seccion':
            for k, v in g.items():
                R[('distrito', c[:7], y)][k] += v
    return R


def esperado(R, fichero, doc):
    """Celdas que deberían ser no_calculable: {(nivel, código, año): motivo}."""
    tabla, den, motivo = COCIENTES[fichero]
    out = {}
    for nv in ('seccion', 'distrito', 'municipio', 'provincia'):
        for c in doc['valores'].get(nv, {}):
            for y in doc['anios']:
                g = R.get((nv, c, y))
                if g is not None and den(collections.defaultdict(float, g)) == 0:
                    out[(nv, c, y)] = motivo
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--crudos', required=True)
    ap.add_argument('--datos', default='datos')
    ap.add_argument('--escribe')
    a = ap.parse_args()
    cache, inf, mal = {}, {}, 0
    for f, (t, _, _) in COCIENTES.items():
        ruta = os.path.join(a.crudos, f'{t}.json')
        if not os.path.exists(ruta):
            inf[f] = f'no comprobado: falta la tabla {t} en {a.crudos}'
            continue
        if t != '69109':
            inf[f] = f'no comprobado: la lectura de la tabla {t} no está en esta fase'
            continue
        if t not in cache:
            cache[t] = recuentos_69109(ruta)
        doc = json.load(open(os.path.join(a.datos, f'{f}.json'), encoding='utf-8'))
        esp = esperado(cache[t], f, doc)
        hay = {(nv, c, doc['anios'][i]): r[2] if len(r) > 2 else ''
               for nv in ('seccion', 'distrito', 'municipio', 'provincia') for c, fila in doc['valores'].get(nv, {}).items()
               for i, r in enumerate(fila) if r[1] == 'no_calculable'}
        faltan = sorted(set(esp) - set(hay))
        sobran = sorted(set(hay) - set(esp))
        motivo = sorted(k for k in set(esp) & set(hay) if esp[k] != hay[k])
        mal += len(faltan) + len(sobran) + len(motivo)
        inf[f] = {'esperadas': len(esp), 'en_el_fichero': len(hay), 'faltan': faltan, 'sobran': sobran, 'motivo_distinto': motivo}
        if a.escribe and esp:
            for (nv, c, y), m in esp.items():
                doc['valores'][nv][c][doc['anios'].index(y)] = [None, 'no_calculable', m]
            os.makedirs(a.escribe, exist_ok=True)
            with open(os.path.join(a.escribe, f'{f}.json'), 'w', encoding='utf-8', newline='') as fo:
                fo.write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    print(json.dumps(inf, ensure_ascii=False, indent=1, default=list))
    return 1 if mal else 0


if __name__ == '__main__':
    sys.exit(main())
