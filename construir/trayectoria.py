"""Índice propio de nivel y trayectoria por sección: itniv, itdif e ittipo. Antes, scripts/atlas-trayectoria.

Para cada año y cada indicador (renta neta media por persona, más es mejor; población bajo el 60 % de la mediana y
tasa de desempleo registrado del IECA, más es peor), posición percentil de la sección entre las que tienen valor.
Nivel de un año: media de las posiciones disponibles, al menos dos. Nivel de una ventana: media de sus años, al
menos dos. Trayectoria: nivel de la ventana final menos el de la inicial. Las cotas del INE y los topes del IECA no
entran (regla 5).

Las ventanas son una decisión de método: un año nuevo no las mueve. Una revisión de los valores de sus años, sí
cambia el índice, y por eso se recalcula en cada ejecución.
"""
import bisect
import json
import os

INDICADORES = {'rnp': +1, 'r60': -1, 'ides': -1}  # +1: más es mejor; -1: más es peor
VENTANA_INICIO, VENTANA_FINAL = (2015, 2016, 2017), (2022, 2023, 2024)
SUPERFICIE_COMUN_MIN = 0.90  # intersección entre unión del contorno de 2016 y el de 2026
UMBRAL_CAMBIO = 10.0         # puntos de posición percentil
TERCIO_BAJO = 100 / 3
BASE_MINIMA = 500            # habitantes en el último año de la ventana final
SENSIBILIDAD = (5.0, 10.0, 15.0)
FUENTE = 'Índice propio de nivel y trayectoria a partir del INE (Atlas de renta, tablas 30842 y 30847) y del IECA (EPABRA, tasa de desempleo registrado)'

OTRO_CONTORNO = 'contorno distinto del de 2016 o código nuevo: no se compara con su pasado'
SIN_VENTANA = ('sin valores publicados suficientes en alguna de las dos ventanas: las cotas del INE y los topes del IECA '
               'no entran')


def tipo(a, b, umbral=UMBRAL_CAMBIO):
    d = b - a
    if a <= TERCIO_BAJO:
        return 'ragr' if d <= -umbral else 'rper' if d < umbral else 'remo'
    if d <= -umbral:
        return 'caen' if b <= TERCIO_BAJO else 'pier'
    return 'avan' if d >= umbral else 'esta'


def _posiciones(doc, sentido, anio):
    """Posición percentil (rango medio; 0 la más baja, 100 la más alta) entre las secciones con valor ese año."""
    i = [str(a) for a in doc['anios']].index(str(anio))
    vals = {c: f[i][0] for c, f in doc['valores']['seccion'].items() if i < len(f) and f[i][1] == 'dato' and f[i][0] is not None}
    orden = sorted(vals.values())
    out = {}
    for c, v in vals.items():
        p = 100 * ((bisect.bisect_left(orden, v) + bisect.bisect_right(orden, v)) / 2) / len(orden)
        out[c] = p if sentido > 0 else 100 - p
    return out


def _media(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if len(xs) >= 2 else None


def construye(insumos, docs, secciones):
    """docs: {rnp, r60, ides, pob}: documentos. secciones: códigos vigentes. Devuelve ({indicador: documento}, sensibilidad)."""
    iou = json.load(open(os.path.join(insumos, 'contorno_2016_2026.json'), encoding='utf-8'))['iou']
    P = {a: [_posiciones(docs[k], s, a) for k, s in INDICADORES.items() if str(a) in map(str, docs[k]['anios'])]
         for a in VENTANA_INICIO + VENTANA_FINAL}
    ventana = lambda c, anios: _media([_media([p.get(c) for p in P[a]]) for a in anios])
    pob, ip = docs['pob']['valores']['seccion'], docs['pob']['anios'].index(VENTANA_FINAL[-1])
    filas = {k: {} for k in ('itniv', 'itdif', 'ittipo')}
    cambian, n = {u: 0 for u in SENSIBILIDAD}, 0
    for c in sorted(secciones):
        a, b = ventana(c, VENTANA_INICIO), ventana(c, VENTANA_FINAL)
        if iou.get(c, 0) < SUPERFICIE_COMUN_MIN:
            celda = [None, 'no_calculable', OTRO_CONTORNO]
        elif (pob[c][ip][0] or 0 if c in pob else 0) < BASE_MINIMA:
            celda = [None, 'no_calculable', f'menos de {BASE_MINIMA} habitantes en {VENTANA_FINAL[-1]}']
        elif a is None or b is None:
            celda = [None, 'sin_dato', SIN_VENTANA]
        else:
            n += 1
            for u in SENSIBILIDAD:
                cambian[u] += tipo(a, b, u) != tipo(a, b)
            filas['itniv'][c], filas['itdif'][c], filas['ittipo'][c] = ([[round(b, 1), 'dato']], [[round(b - a, 1), 'dato']], [[tipo(a, b), 'dato']])
            continue
        for k in filas:
            filas[k][c] = [celda]
    anio = [VENTANA_FINAL[-1]]
    return {k: {'procedencia': {'fuente': FUENTE, 'tabla': '30842, 30847 y EPABRA', 'niveles': ['seccion'], 'anios': anio,
                                'construido_por': 'construir/todo.py'},
                'anios': anio, 'valores': {'seccion': v}} for k, v in filas.items()}, \
        {f'{u:g}': {'cambian_de_tipo': cambian[u], 'secciones': n} for u in SENSIBILIDAD}
