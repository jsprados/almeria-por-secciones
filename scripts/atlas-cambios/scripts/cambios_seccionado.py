#!/usr/bin/env python3
"""Cambios de contorno de secciones y distritos entre seccionados consecutivos (datos/cambios_seccionado.json).

Para cada seccionado de geo/ (2016 a 2024 en el almacén anual y 2026 vigente) y cada código, compara su polígono con el
del mismo código en el seccionado anterior. Marca «nuevo» si el código no existía y «cambio» si la intersección entre
la unión de ambos polígonos (IoU) queda por debajo de UMBRAL. Superficies en coordenadas planas locales (longitud por el
coseno de 37°), suficiente para un cociente entre superficies del mismo lugar.
Uso: python3 cambios_seccionado.py <raíz>   (necesita shapely)
"""
import io, json, math, os, sys
from shapely.geometry import shape
from shapely.ops import transform

UMBRAL = 0.90
K = math.cos(math.radians(37.0))


def lee(p):
    with io.open(p, encoding='utf-8') as f:
        return json.load(f)


def plano(g):
    return transform(lambda x, y, z=None: (x * K, y), g).buffer(0)


def seccionados(raiz, nivel):
    A = lee(os.path.join(raiz, 'geo', f'{nivel}_anual.json'))
    out = {}
    for an, x in sorted(A['anios'].items()):
        out[int(an)] = {A['features'][i]['properties']['c']: plano(shape(A['features'][i]['geometry'])) for i in x['f']}
    V = lee(os.path.join(raiz, 'geo', f'{nivel}_2026.json'))
    out[2026] = {f['properties']['c']: plano(shape(f['geometry'])) for f in V['features']}
    return out


def main(raiz):
    res = {'procedencia': {'contenido': 'Códigos de sección y distrito cuyo contorno cambia respecto al seccionado anterior que guarda la página.',
                           'umbral': f'«cambio»: la superficie común entre el polígono de un seccionado y el del anterior, dividida por la de su unión, es menor que {UMBRAL}; «nuevo»: el código no estaba en el seccionado anterior.',
                           'seccionados': None, 'script': 'atlas-cambios/scripts/cambios_seccionado.py'}, 'niveles': {}}
    for nivel in ('seccion', 'distrito'):
        S = seccionados(raiz, nivel); anos = sorted(S); res['procedencia']['seccionados'] = anos
        cam = {}
        for a0, a1 in zip(anos, anos[1:]):
            for c, g in S[a1].items():
                h = S[a0].get(c)
                if h is None:
                    cam.setdefault(c, {})[str(a1)] = {'tipo': 'nuevo'}
                    continue
                u = g.union(h).area
                iou = g.intersection(h).area / u if u else 1.0
                if iou < UMBRAL:
                    cam.setdefault(c, {})[str(a1)] = {'tipo': 'cambio', 'iou': round(iou, 3)}
        res['niveles'][nivel] = dict(sorted(cam.items()))
        print(nivel, len(cam), 'códigos con algún cambio o alta')
    with io.open(os.path.join(raiz, 'datos', 'cambios_seccionado.json'), 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(res, ensure_ascii=False, separators=(',', ':')))


if __name__ == '__main__':
    main(sys.argv[1])
