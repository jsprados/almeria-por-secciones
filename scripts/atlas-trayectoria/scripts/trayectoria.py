#!/usr/bin/env python3
"""Índice de nivel y trayectoria por sección censal (Almería por secciones): escribe datos/itniv.json, itdif.json e ittipo.json.

Uso:  python3 trayectoria.py RAÍZ_DEL_REPOSITORIO AAAA-MM-DD
Requiere: shapely (pip install shapely). Lee solo datos/ y geo/ del repositorio; no escribe en él.

Parámetros (arriba, para cambiarlos sin tocar el resto):
"""
import bisect, collections, csv, json, math, statistics, sys

from shapely.geometry import shape
from shapely.validation import make_valid

INDICADORES = {'rnp': +1, 'r60': -1, 'ides': -1}   # +1: más es mejor; -1: más es peor
VENTANA_INICIO = (2015, 2016, 2017)
VENTANA_FINAL = (2022, 2023, 2024)
SUPERFICIE_COMUN_MIN = 0.90    # intersección / unión entre el contorno de 2016 y el de 2026
UMBRAL_CAMBIO = 10.0           # puntos de posición percentil
TERCIO_BAJO = 100 / 3
BASE_MINIMA = 500              # habitantes en 2024 (misma regla C8 del atlas)
CON_VALOR = ('dato', 'cota_inferior', 'cota_superior')   # las cotas entran en su extremo


def carga(ruta):
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


def secciones_comparables(geo):
    """Códigos de 2026 que ya existían en 2016 con (casi) el mismo contorno."""
    almacen = carga(f'{geo}/seccion_anual.json')
    f16 = {almacen['features'][i]['properties']['c']: make_valid(shape(almacen['features'][i]['geometry']))
           for i in almacen['anios']['2016']['f']}
    f26 = {f['properties']['c']: make_valid(shape(f['geometry'])) for f in carga(f'{geo}/seccion_2026.json')['features']}
    comunes = 0
    estables = []
    for c, g in f26.items():
        if c not in f16:
            continue
        comunes += 1
        union = g.union(f16[c]).area
        if union and g.intersection(f16[c]).area / union >= SUPERFICIE_COMUN_MIN:
            estables.append(c)
    return estables, len(f26), comunes


def calcula(repo):
    datos, geo = f'{repo}/datos', f'{repo}/geo'
    unidades = carga(f'{datos}/unidades.json')['unidades']
    pob = carga(f'{datos}/pob.json')
    fich = {k: carga(f'{datos}/{k}.json') for k in INDICADORES}

    def valor(f, c, anio):
        d = fich[f]
        anios = [str(a) for a in d['anios']]
        if str(anio) not in anios or c not in d['valores']['seccion']:
            return None, None
        v, estado = d['valores']['seccion'][c][anios.index(str(anio))][:2]
        return (v, estado) if estado in CON_VALOR and v is not None else (None, estado)

    def posiciones(f, anio):
        """Posición percentil (rango medio, 0 peor y 100 mejor) entre las secciones con valor ese año."""
        vals = {c: valor(f, c, anio)[0] for c in fich[f]['valores']['seccion']}
        vals = {c: v for c, v in vals.items() if v is not None}
        orden = sorted(vals.values())
        n = len(orden)
        pos = {}
        for c, v in vals.items():
            p = 100 * ((bisect.bisect_left(orden, v) + bisect.bisect_right(orden, v)) / 2) / n
            pos[c] = p if INDICADORES[f] > 0 else 100 - p
        return pos

    anios = range(2015, 2025)
    P = {f: {a: posiciones(f, a) for a in anios if a in fich[f]['anios']} for f in INDICADORES}

    def nivel(c, anio):
        xs = [P[f][anio][c] for f in INDICADORES if anio in P[f] and c in P[f][anio]]
        return sum(xs) / len(xs) if len(xs) >= 2 else None

    def ventana(c, vs):
        xs = [x for x in (nivel(c, a) for a in vs) if x is not None]
        return sum(xs) / len(xs) if len(xs) >= 2 else None

    def pob2024(c):
        fila = pob['valores']['seccion'].get(c)
        return (fila[pob['anios'].index(2024)][0] or 0) if fila else 0

    def tipo(a, b):
        d = b - a
        if a <= TERCIO_BAJO:
            if d <= -UMBRAL_CAMBIO:
                return 'rezago que se agrava'
            return 'rezago persistente' if d < UMBRAL_CAMBIO else 'remontan'
        if d <= -UMBRAL_CAMBIO:
            return 'caen al tercio bajo' if b <= TERCIO_BAJO else 'pierden posicion'
        return 'avanzan' if d >= UMBRAL_CAMBIO else 'estables'

    estables, n26, comunes = secciones_comparables(geo)
    filas, sin_datos, base_pequena = [], 0, 0
    for c in estables:
        a, b = ventana(c, VENTANA_INICIO), ventana(c, VENTANA_FINAL)
        if a is None or b is None:
            sin_datos += 1
            continue
        if pob2024(c) < BASE_MINIMA:
            base_pequena += 1
            continue
        cota = any(valor(f, c, y)[1] in ('cota_inferior', 'cota_superior')
                   for f in INDICADORES for y in VENTANA_INICIO + VENTANA_FINAL)
        filas.append({'c': c, 'n': unidades[c]['n'], 'm': unidades[c]['m'], 'a': a, 'b': b, 'd': b - a,
                      't': tipo(a, b), 'cota': cota, 'pob': pob2024(c)})

    return filas, estables, unidades, pob


def escribe(repo, filas, estables, unidades, pob, fecha):
    import io
    datos = f'{repo}/datos'
    secc = sorted(c for c, u in unidades.items() if u['l'] == 'seccion')
    por = {f['c']: f for f in filas}
    est = set(estables)
    TIPOS = [('ragr', 'rezago que se agrava', 'Rezago que se agrava'), ('rper', 'rezago persistente', 'Rezago persistente'),
             ('caen', 'caen al tercio bajo', 'Cae al tercio bajo'), ('pier', 'pierden posicion', 'Pierde posición'),
             ('esta', 'estables', 'Estable'), ('avan', 'avanzan', 'Avanza'), ('remo', 'remontan', 'Remonta desde el tercio bajo')]
    ID = {t: i for i, t, _ in TIPOS}
    def fila(c, k):
        if c in por:
            x = por[c]
            v = round(x['b'], 1) if k == 'itniv' else round(x['d'], 1) if k == 'itdif' else ID[x['t']]
            return [[v, 'dato']]
        if c not in est:
            return [[None, 'no_calculable', 'contorno distinto del de 2016 o código nuevo: no se compara con su pasado']]
        fp = pob['valores']['seccion'].get(c); p24 = (fp[pob['anios'].index(2024)][0] or 0) if fp else 0
        if p24 < BASE_MINIMA:
            return [[None, 'no_calculable', f'menos de {BASE_MINIMA} habitantes en 2024']]
        return [[None, 'sin_dato', 'sin valores suficientes en alguna de las dos ventanas']]
    comun = {'fuente': 'Índice propio de nivel y trayectoria a partir del INE (Atlas de renta, tablas 30842 y 30847) y del IECA (EPABRA, tasa de desempleo registrado)',
             'tabla': '30842, 30847 y EPABRA', 'unidad': '', 'niveles': ['seccion'], 'anios': [2024], 'consulta': fecha,
             'metodo': ('Para cada año y cada indicador (renta neta media por persona, más es mejor; población bajo el 60 % de la mediana y '
                        'tasa de desempleo registrado, más es peor), posición percentil de la sección entre las de la provincia con valor '
                        '(0, la peor; 100, la mejor; las cotas del INE entran en su extremo). Nivel de un año: media de las posiciones disponibles '
                        '(al menos dos). Nivel de una ventana: media de sus años (al menos dos). Ventanas: 2015-2017 y 2022-2024.'),
             'umbrales': (f'Trayectoria: nivel 2022-2024 menos nivel 2015-2017; cambio si llega a {UMBRAL_CAMBIO:g} puntos. Tercio bajo: nivel 2015-2017 '
                          f'de {TERCIO_BAJO:.1f} o menos. Solo secciones de 2026 que ya existían en 2016 con al menos el {SUPERFICIE_COMUN_MIN:.0%} de '
                          f'superficie común (intersección entre unión) y con {BASE_MINIMA} habitantes o más en 2024; el resto, «no calculable».').replace('%', ' %'),
             'cautela': 'Es una posición relativa: si toda la provincia mejora o empeora, el índice no lo recoge. Leerlo junto a los valores de cada indicador.',
             'script': 'atlas-trayectoria/scripts/trayectoria.py'}
    defs = {'itniv': ('Nivel 2022-2024 (posición percentil media)', 'posición de 0 a 100'),
            'itdif': ('Trayectoria entre 2015-2017 y 2022-2024', 'puntos de posición'),
            'ittipo': ('Tipo de trayectoria', 'categoría')}
    out = {}
    for k, (ind, uni) in defs.items():
        proc = dict(comun, indicador=ind, unidad=uni)
        if k == 'ittipo':
            proc['categorias'] = [{'id': i, 'nombre': n} for i, _, n in TIPOS]
        D = {'procedencia': proc, 'anios': [2024], 'valores': {'seccion': {c: fila(c, k) for c in secc}}}
        with io.open(f'{datos}/{k}.json', 'w', encoding='utf-8', newline='') as f:
            f.write(json.dumps(D, ensure_ascii=False, separators=(',', ':')))
        out[k] = D
    return TIPOS


def main():
    import datetime
    if len(sys.argv) < 3:
        sys.exit('Uso: trayectoria.py <raíz> <fecha AAAA-MM-DD>')
    repo = sys.argv[1].rstrip('/'); fecha = sys.argv[2]; datetime.date.fromisoformat(fecha)
    filas, estables, unidades, pob = calcula(repo)
    TIPOS = escribe(repo, filas, estables, unidades, pob, fecha)
    cuenta = collections.Counter(f['t'] for f in filas)
    print(len(filas), 'secciones con índice;', dict(cuenta))


if __name__ == '__main__':
    main()
