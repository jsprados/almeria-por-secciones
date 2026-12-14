"""Prompt 6, pasos 1-2: asignación punto en polígono de los establecimientos de Almería a las secciones de 2024 (INE, sin simplificar)."""
import json, collections as C
from pathlib import Path
from shapely.geometry import shape, Point
from shapely.strtree import STRtree
from shapely.ops import transform
from pyproj import Transformer
R = Path(__file__).resolve().parents[2] / 'p6'
G = json.load(open(R / 'crudo/ine_secciones_2024/almeria.json'))
secs = [f for f in G['features'] if f['properties']['TIPO'] == 'SECCIONADO']
tr = Transformer.from_crs('EPSG:4326', 'EPSG:25830', always_xy=True).transform
polys = [transform(tr, shape(f['geometry'])) for f in secs]
cod = [f['properties']['CUSEC'] for f in secs]
tree = STRtree(polys)
P = json.load(open(R / 'almeria_puntos.json'))
asig, inc = {}, C.defaultdict(list)
for p in P:
    pt = Point(float(p['COORD X (ETRS25830)']), float(p['COORD Y (ETRS25830)']))
    hits = [cod[i] for i in tree.query(pt, predicate='intersects')]
    if not hits: inc['fuera'].append(p['ID']); continue
    if len(hits) > 1: inc['varias'].append((p['ID'], hits)); continue
    s = hits[0]
    if s[:5] != str(p['CODMUN']): inc['otro_municipio'].append((p['ID'], p['CODMUN'], s)); continue
    asig[p['ID']] = s
n = len(P); ok = len(asig)
aud = {'puntos': n, 'secciones_dibujadas': len(secs), 'asignados_sin_incidencia': ok, 'pct': round(100 * ok / n, 3),
       'fuera': len(inc['fuera']), 'varias': len(inc['varias']), 'otro_municipio': len(inc['otro_municipio']), 'detalle': inc}
json.dump(aud, open(R / 'auditoria.json', 'w'), indent=1, default=str)
json.dump(asig, open(R / 'asignacion.json', 'w'))
print({k: v for k, v in aud.items() if k != 'detalle'})
print(inc['otro_municipio'][:20]); print(inc['fuera'][:20]); print(inc['varias'][:5])
