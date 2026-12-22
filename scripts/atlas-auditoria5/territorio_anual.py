"""Secciones de cada seccionado anual que componen los ámbitos propios que parten un municipio: barrio, zona de la
capital, zona ERACIS y la parte de cada arciprestazgo en los municipios repartidos.

Esos ámbitos se delimitan con secciones del seccionado de referencia (datos/unidades.json). Con las secciones de otro año
se calculan solo si componen el mismo territorio, comprobado con los polígonos del INE sin simplificar:
- una sección del año es de la unidad si al menos el 1 - TOLERANCIA de su superficie cae dentro de ella;
- la unidad no se calcula ese año si alguna sección cruza su límite, es decir, tiene más de la tolerancia a cada lado, o
  si más de la tolerancia de una de sus secciones de referencia queda en secciones de otra unidad.
Que cambien los códigos o los contornos de dentro no importa: si una sección se partió en dos y las dos siguen en el barrio,
la población del barrio es la misma suma.

La tolerancia es del 1 % de la sección en barrios, zonas de la capital y zonas ERACIS, y del 5 % en los arciprestazgos, que
reúnen más de 45.000 habitantes: hasta el seccionado de 2024, una sección de El Ejido llega al 3,4 % de la superficie de otra.

Uso: python3 territorio_anual.py CARPETA_DE_ZIPS REPO REFERENCIA AÑO [AÑO…]
Escribe construir/insumos/territorio_anual.json, que lee construir/agregados.py (así la cadena no necesita shapely)."""
import collections
import datetime
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from shapely.strtree import STRtree

import seccionado_ine as si

TOLERANCIA = {'arciprestazgo': 0.05, 'barrio': 0.01, 'eracis': 0.01, 'zonacap': 0.01}
CLAVE = {'arciprestazgo': 'a', 'barrio': 'ba', 'eracis': 'zd', 'zonacap': 'zc'}


def composicion(ref, anual, unidad, tolerancia):
    """ref, anual: {sección: polígono} de un municipio en el seccionado de referencia y en el del año. unidad: {sección de
    referencia: unidad o None}. Devuelve ({unidad: secciones del año}, {unidad: secciones del año que cruzan su límite})."""
    codigos = list(ref)
    arbol = STRtree([ref[r] for r in codigos])
    de_sec = {s: collections.Counter() for s in anual}      # superficie de la sección del año en cada unidad
    de_ref = {r: collections.Counter() for r in codigos}    # superficie de la sección de referencia en cada sección del año
    for s, g in anual.items():
        for i in arbol.query(g):
            a = g.intersection(ref[codigos[i]]).area
            if a:
                de_sec[s][unidad[codigos[i]]] += a
                de_ref[codigos[i]][s] += a
    asignada, componen, cruzan = {}, collections.defaultdict(list), collections.defaultdict(set)
    for s, partes in de_sec.items():
        total = sum(partes.values())
        if total < 0.9 * anual[s].area:
            raise ValueError(f'la sección {s} tiene más del 10 % de su superficie fuera del municipio de referencia')
        u, dentro = partes.most_common(1)[0]
        if dentro / total >= 1 - tolerancia:
            asignada[s] = u
            componen[u].append(s)
        else:
            for u, a in partes.items():
                if a / total > tolerancia:
                    cruzan[u].add(s)
    for r, partes in de_ref.items():
        total = sum(partes.values())
        ajenas = {s: a for s, a in partes.items() if s in asignada and asignada[s] != unidad[r]}
        if sum(ajenas.values()) / total > tolerancia:
            cruzan[unidad[r]] |= {s for s, a in ajenas.items() if a == max(ajenas.values())}
    componen.pop(None, None)
    cruzan.pop(None, None)
    return componen, cruzan


def anio(carpeta, y, referencia, U):
    G = {q: {c: g for c, (g, _) in si.secciones(carpeta, q).items()} for q in (y, referencia)}
    out = {}
    for nivel, clave in CLAVE.items():
        municipios = {c[:5] for c, u in U.items() if u['l'] == 'seccion' and u.get(clave) and clave not in U[c[:5]]}
        componen, cruzan = {}, {}
        for m in sorted(municipios):
            ref, anual = ({c: g for c, g in G[q].items() if c[:5] == m} for q in (referencia, y))
            si_, no = composicion(ref, anual, {c: U[c].get(clave) for c in ref}, TOLERANCIA[nivel])
            for u, ss in si_.items():
                componen.setdefault(u, []).extend(ss)
            for u, ss in no.items():
                cruzan.setdefault(u, set()).update(ss)
        out[nivel] = {'componen': {u: sorted(ss) for u, ss in sorted(componen.items()) if u not in cruzan},
                      'cruzan': {u: sorted(ss) for u, ss in sorted(cruzan.items())}}
    return y, out


def main():
    carpeta, repo, referencia, *anios = sys.argv[1:]
    U = json.load(open(os.path.join(repo, 'datos', 'unidades.json'), encoding='utf-8'))['unidades']
    n = len(anios)
    with ProcessPoolExecutor(4) as ex:
        por_anio = dict(ex.map(anio, [carpeta] * n, map(int, anios), [int(referencia)] * n, [U] * n))
    doc = {'procedencia': {'contenido': 'Secciones de cada seccionado que componen el territorio de barrios, zonas de la capital, zonas ERACIS '
                                        'y arciprestazgos (solo su parte en municipios repartidos)',
                           'fuente': 'INE, seccionado censal anual', 'enlace': si.URL,
                           'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística',
                           'regla': 'cada sección del año queda dentro o fuera de la unidad en al menos 1 - tolerancia de su superficie; si alguna cruza '
                                    'el límite, la unidad no se calcula con ese seccionado',
                           'script': 'scripts/atlas-auditoria5/territorio_anual.py', 'consulta': datetime.date.today().isoformat()},
           'referencia': int(referencia), 'tolerancia': TOLERANCIA, 'seccionado': {str(y): por_anio[y] for y in sorted(por_anio)}}
    with open(os.path.join(repo, 'construir', 'insumos', 'territorio_anual.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    for y in sorted(por_anio):
        print(y, {nv: f"{len(x['componen'])} componen, {len(x['cruzan'])} no" for nv, x in por_anio[y].items()})


if __name__ == '__main__':
    main()
