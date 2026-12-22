"""Superficie común (intersección entre unión) de cada sección de 2026 con la del mismo código en 2016, con las
geometrías de geo/. La usa construir/trayectoria.py, que así no necesita shapely.
Uso: python3 contorno_2016_2026.py REPO   (escribe construir/insumos/contorno_2016_2026.json)"""
import json
import sys

from shapely.geometry import shape
from shapely.validation import make_valid

REPO = sys.argv[1].rstrip('/')
carga = lambda f: json.load(open(f'{REPO}/geo/{f}', encoding='utf-8'))
alm = carga('seccion_anual.json')
f16 = {alm['features'][i]['properties']['c']: make_valid(shape(alm['features'][i]['geometry'])) for i in alm['anios']['2016']['f']}
iou = {}
for f in sorted(carga('seccion_2026.json')['features'], key=lambda f: f['properties']['c']):
    c, g = f['properties']['c'], make_valid(shape(f['geometry']))
    if c in f16:
        iou[c] = round(g.intersection(f16[c]).area / g.union(f16[c]).area, 6)
json.dump({'procedencia': {'contenido': 'Superficie común de cada sección de 2026 con la del mismo código en 2016 (intersección entre unión)',
                           'fuente': 'geo/seccion_anual.json (2016) y geo/seccion_2026.json', 'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística',
                           'script': 'scripts/atlas-auditoria5/contorno_2016_2026.py'}, 'iou': iou},
          open(f'{REPO}/construir/insumos/contorno_2016_2026.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(iou), 'secciones con el mismo código;', sum(v >= 0.9 for v in iou.values()), 'con el 90 % de superficie común o más')
