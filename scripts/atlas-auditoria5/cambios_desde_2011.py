"""Añade a datos/cambios_seccionado.json los cambios de contorno de los seccionados de 2012 a 2014, cada uno respecto al del
año anterior. Los necesitan las ediciones de vivienda turística de 2020 a febrero de 2023, que usan el seccionado de 2011.
Mismo criterio que scripts/atlas-series-robustas/scripts/series_robustas.py (contorno igual si 1 - IoU < 1e-5, en EPSG:25830),
con los ficheros nacionales del INE en vez de la API Features. No toca el resumen de series robustas, que va de 2015 a 2026.
Uso: python3 cambios_desde_2011.py CARPETA_DE_ZIPS REPO"""
import collections
import json
import os
import sys

from shapely.ops import unary_union

import seccionado_ine as si

UMBRAL = 1e-5
PRIMERO, ANIOS = 2011, (2012, 2013, 2014)


def niveles(carpeta, y):
    S = {c: g for c, (g, _) in si.secciones(carpeta, y).items()}
    por_distrito = collections.defaultdict(list)
    for c, g in S.items():
        por_distrito[c[:7]].append(g)
    return {'seccion': S, 'distrito': {d: unary_union(gs) for d, gs in por_distrito.items()}}


def clases(antes, ahora):
    """{código: clase} de los códigos con otro contorno, nuevos o suprimidos."""
    out = {c: {'tipo': 'suprimida'} for c in antes if c not in ahora}
    for c, g in ahora.items():
        if c not in antes:
            out[c] = {'tipo': 'nueva'}
            continue
        comun, union = g.intersection(antes[c]).area, g.union(antes[c]).area
        if 1 - comun / union >= UMBRAL:
            out[c] = {'tipo': 'cambio', 'iou': round(comun / union, 5), 'dif_m2': round(union - comun)}
    return out


def main():
    carpeta, repo = sys.argv[1:]
    ruta = os.path.join(repo, 'datos', 'cambios_seccionado.json')
    with open(ruta, encoding='utf-8') as f:
        doc = json.load(f)
    recuento, antes = {}, niveles(carpeta, PRIMERO)
    for y in ANIOS:
        ahora = niveles(carpeta, y)
        for nivel in ahora:
            nuevas = clases(antes[nivel], ahora[nivel])
            recuento.setdefault(nivel, {})[str(y)] = dict(collections.Counter(x['tipo'] for x in nuevas.values()))
            for c, x in nuevas.items():
                doc['niveles'][nivel][c] = {str(y): x, **{k: v for k, v in doc['niveles'][nivel].get(c, {}).items() if k != str(y)}}
        antes = ahora
    doc['niveles'] = {nivel: dict(sorted(x.items())) for nivel, x in doc['niveles'].items()}
    doc['procedencia']['anteriores'] = {
        'contenido': 'Clases de los seccionados de 2012 a 2014, cada uno respecto al del año anterior, con el mismo criterio. Sirven a las '
                     'series que casan con el seccionado de 2011 (vivienda turística de 2020 a febrero de 2023) y no entran en el resumen.',
        'fuente': 'INE, seccionado censal anual (fichero nacional); Seccionado cedido por el Instituto Nacional de Estadística',
        'seccionados': list(ANIOS), 'comparado_con': PRIMERO, 'clases_por_anio': recuento,
        'script': 'scripts/atlas-auditoria5/cambios_desde_2011.py'}
    with open(ruta, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    print(recuento)


if __name__ == '__main__':
    main()
