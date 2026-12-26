"""Contornos que el seccionado del INE da a otro código (insumos/contornos_corregidos.json) y qué cartografía usa cada fuente.

Una fuente asigna la población a una sección por el código (Atlas de renta, Padrón y mesas electorales) o por el contorno (Censo
Anual, SERPAVI, viviendas turísticas y EPABRA). En los seccionados en los que el INE dio a un código el contorno de la sección
vecina, la que sigue al código casa con la cartografía corregida, «2016c», y la que sigue al contorno, con la del INE. EPABRA de
2022 lleva la suya, «2022f»: el seccionado de 2022 con las altas y bajas del de 2023. Los códigos son los mismos: solo cambia qué
polígono dibuja cada uno, su superficie y de qué barrio o zona es.

Los casos, su prueba y los contornos: scripts/atlas-auditoria6/.
"""
import functools
import json
import os


@functools.lru_cache(maxsize=None)
def lee(insumos):
    with open(os.path.join(insumos, 'contornos_corregidos.json'), encoding='utf-8') as f:
        return json.load(f)


def cartografia(insumos, fuente, seccionado):
    """La clave de la cartografía con la que casa la fuente en ese seccionado: «2016c» o el propio seccionado."""
    x = lee(insumos)
    clave = f'{seccionado}{x["fuentes"].get(fuente, {}).get("cartografia", "")}'
    return clave if clave in x['cartografias'] else seccionado


def de_casado(x):
    """La cartografía de una entrada del casado del manifiesto."""
    return x.get('cartografia', x['seccionado'])


def anio(clave):
    """El seccionado del INE de una cartografía: «2016c» es de 2016."""
    return int(str(clave)[:4])


def en_contorno(insumos, y, por_codigo):
    """{sección: valores} de lo que hay dentro de los contornos que da el INE, desde los valores por código de una fuente que asigna
    la población por el código. por_codigo: función de un código a sus valores (una lista, o listas de listas). Solo las secciones
    con otro contorno; la parte de cada código, según la malla de población del IECA."""
    out = {}
    for s, partes in lee(insumos)['reparto']['seccionado'].get(str(y), {}).items():
        filas = [(w, por_codigo(c)) for c, w in partes.items()]
        out[s] = None if any(f is None for _, f in filas) else _suma(filas)
    return out


def en_codigo(insumos, y, por_contorno):
    """Lo contrario: {sección: valores} de la población de cada código, desde los valores por contorno del Censo Anual."""
    return {c: _suma([(w, por_contorno(s)) for s, w in partes.items()]) for c, partes in lee(insumos)['reparto']['por_codigo'].get(str(y), {}).items()}


def _suma(filas):
    if isinstance(filas[0][1], (int, float)):
        return sum(w * f for w, f in filas)
    return [_suma([(w, f[i]) for w, f in filas]) for i in range(len(filas[0][1]))]
