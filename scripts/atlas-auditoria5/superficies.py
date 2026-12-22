"""Superficie de cada sección y cada distrito de Almería en los seccionados del INE, para las densidades de la cadena
(construir/densidad.py). Superficie del polígono sin simplificar, en EPSG:3035; el distrito, unión de sus secciones.
Uso: python3 superficies.py CARPETA_DE_ZIPS SALIDA.json AÑO [AÑO…]
La salida va a construir/insumos/superficies.json. Un seccionado nuevo se añade con la misma orden: los años que ya
están en la salida se conservan."""
import collections
import datetime
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from shapely.ops import unary_union

import seccionado_ine as si


def anio(carpeta, y):
    S = si.secciones(carpeta, y)
    por_distrito = collections.defaultdict(list)
    for c, (g, _) in S.items():
        por_distrito[c[:7]].append(g)
    with open(os.path.join(carpeta, f'seccionado_{y}.zip'), 'rb') as f:
        huella = hashlib.sha256(f.read()).hexdigest()
    return y, huella, {c: round(si.km2(g), 8) for c, (g, _) in sorted(S.items())}, \
        {d: round(si.km2(unary_union(gs)), 8) for d, gs in sorted(por_distrito.items())}


def main():
    carpeta, salida, *anios = sys.argv[1:]
    doc = json.load(open(salida, encoding='utf-8')) if os.path.exists(salida) else {
        'procedencia': {'fuente': 'INE, seccionado censal anual', 'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística',
                        'enlace': si.URL, 'unidad': 'km²', 'calculo': 'superficie del polígono sin simplificar en EPSG:3035; distrito, unión de sus secciones',
                        'script': 'scripts/atlas-auditoria5/superficies.py', 'consulta': {}, 'sha256_zip': {}},
        'seccion': {}, 'distrito': {}}
    with ProcessPoolExecutor(3) as ex:
        for y, huella, sec, dis in ex.map(anio, [carpeta] * len(anios), map(int, anios)):
            doc['seccion'][str(y)], doc['distrito'][str(y)] = sec, dis
            doc['procedencia']['sha256_zip'][str(y)] = huella
            doc['procedencia']['consulta'][str(y)] = datetime.datetime.fromtimestamp(
                os.path.getmtime(os.path.join(carpeta, f'seccionado_{y}.zip')), datetime.timezone.utc).date().isoformat()
            print(y, len(sec), 'secciones,', len(dis), 'distritos,', round(sum(sec.values()), 2), 'km²', flush=True)
    for nv in ('seccion', 'distrito'):
        doc[nv] = dict(sorted(doc[nv].items()))
    json.dump(doc, open(salida, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
