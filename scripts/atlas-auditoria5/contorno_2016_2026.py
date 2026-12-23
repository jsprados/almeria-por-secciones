"""Superficie común (intersección entre unión) del contorno de 2016 y el de 2026 de cada sección, distrito y municipio y de cada
ámbito que reúne secciones de municipios que parte (en 2016, las secciones que le asigna insumos/territorio_anual.json), con las
geometrías de geo/. La usa construir/trayectoria.py, que así no necesita shapely.
Uso: python3 contorno_2016_2026.py REPO   (escribe construir/insumos/contorno_2016_2026.json)"""
import json
import os
import sys

from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.validation import make_valid

REPO = sys.argv[1].rstrip('/')
sys.path.insert(0, os.path.join(REPO, 'construir'))
import agregados  # noqa: E402

carga = lambda f: json.load(open(f'{REPO}/geo/{f}', encoding='utf-8'))
alm = carga('seccion_anual.json')
f16 = {alm['features'][i]['properties']['c']: make_valid(shape(alm['features'][i]['geometry'])) for i in alm['anios']['2016']['f']}
f26 = {f['properties']['c']: make_valid(shape(f['geometry'])) for f in carga('seccion_2026.json')['features']}
T = agregados.Territorio(REPO, f'{REPO}/construir/insumos', {})


def comun(a, b):
    a, b = unary_union([f16[s] for s in a]), unary_union([f26[s] for s in b])
    return round(a.intersection(b).area / a.union(b).area, 6)


iou = {c: round(g.intersection(f16[c]).area / g.union(f16[c]).area, 6) for c, g in sorted(f26.items()) if c in f16}
n = len(iou)
for largo in (7, 5):  # distritos y municipios
    de = lambda f, c: [s for s in f if s[:largo] == c]
    iou.update({c: comun(de(f16, c), de(f26, c)) for c in sorted({s[:largo] for s in f26} & {s[:largo] for s in f16})})
for nivel in agregados.PARTEN:
    for c in T.unidades(nivel):
        enteros = {m for m in T.MUN if T.U[m].get(agregados.CLAVE[nivel]) == c}
        antes, ahora = (set(T.secciones(nivel, c, y)) | {s for s in f if s[:5] in enteros} for y, f in ((2016, f16), (2026, f26)))
        if antes:
            iou[c] = comun(antes, ahora)
json.dump({'procedencia': {'contenido': 'Superficie común de 2026 y 2016 (intersección entre unión): secciones, distritos y municipios con el mismo '
                                        'código, y arciprestazgos, zonas de la capital, barrios y zonas ERACIS con las secciones que los componen cada año',
                           'fuente': 'geo/seccion_anual.json (2016), geo/seccion_2026.json y construir/insumos/territorio_anual.json',
                           'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística',
                           'script': 'scripts/atlas-auditoria5/contorno_2016_2026.py'}, 'iou': iou},
          open(f'{REPO}/construir/insumos/contorno_2016_2026.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(n, 'secciones con el mismo código y', len(iou) - n, 'unidades de otros niveles;', sum(v >= 0.9 for v in iou.values()),
      'con el 90 % de superficie común o más')
