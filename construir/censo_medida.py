#!/usr/bin/env python3
"""Censo de Población y Viviendas 2021 (INE), consulta de tablas a medida: hogares, estado civil, residencia anterior, empleo y
características de las viviendas. Fase 4 de la cadena.

El INE redondea al azar cada celda a un múltiplo de 3 cada vez que se hace la consulta, así que repetirla da otras cifras. Por
eso se publica una sola ejecución, la primera. Sus recuentos por municipio y por sección, ya agrupados por indicador, están en
insumos/censo_medida_2021.json (los escribe scripts/atlas-auditoria5/carga_censo_medida.py). Con ellos se forman aquí los
ámbitos propios; la sección, el distrito, el municipio y la provincia llevan el valor de la consulta del INE para ese nivel.

- Porcentajes: recuento del indicador entre las unidades con el dato conocido. No se calculan con menos de MINIMO unidades en
  el denominador ni si queda sin clasificar más del MAX_SIN_CLASIFICAR por ciento («No consta»): son umbrales propios.
- El INE suprime las unidades pequeñas para proteger el secreto estadístico: en Almería, y salvo en el estado civil, la
  superficie y el tamaño del hogar, las que no llegan a 500 personas, viviendas, hogares u ocupados. Quedan como ocultas, y un
  ámbito propio se calcula si las demás reúnen al menos el 95 % de su población (regla 4).
- Los centros de servicios sociales de la capital reparten las secciones que comparten (agregados.Territorio): los recuentos, con
  la cuota de cada centro, y el porcentaje, después de sumar.
- Residencia anterior: solo se comparan municipios. La consulta separa también las mudanzas dentro del municipio, pero sus cifras
  no son verosímiles (una de cada cuatro personas en España en un solo año) y el INE no las distingue en sus tablas anuales.
- Balanegra se segregó de Berja en 2015: el INE cuenta como llegados de otro municipio a quienes ya vivían allí en 2011.
"""
import json
import os

import agregados as ag

ANIO, MINIMO, MAX_SIN_CLASIFICAR, COBERTURA = 2021, 100, 20, 95
INSUMO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'insumos', 'censo_medida_2021.json')
PAQUETE = 'censo_med21'
PROPIOS = [nv for nv in ag.PROPIOS if nv != 'provincia']
POCAS = f'menos de {MINIMO} unidades en el denominador: umbral propio de fiabilidad por el redondeo aleatorio del INE (base 3)'
SIN_CLASIFICAR = f'el INE no conoce el dato de más del {MAX_SIN_CLASIFICAR} % de los casos de la unidad: umbral propio de fiabilidad'
SUPRIMIDA = 'el INE suprime la unidad en esta consulta, por su tamaño, para proteger el secreto estadístico'
SEGREGADO = {'rdesp': '04904'}  # indicador: municipio cuyos residentes cambiaron de municipio sin moverse
SIN_COMPARAR = [None, 'no_procede', 'Balanegra se segregó de Berja en 2015: el INE cuenta como llegados de otro municipio a quienes ya '
                                    'vivían allí en 2011']
REGLA = 'regla 4: cotas y ocultos fuera'

# consulta: indicadores que salen de ella
CONSULTAS = {
    'tamhog': ['hg5m'], 'estruc': ['hg65s', 'hgmon', 'hgpch', 'hgpsh'], 'ecivil': ['ecsol', 'eccas', 'ecviu', 'ecsep'],
    'resid10': ['rdesp', 'rdext'], 'resid1': ['rdano'], 'situ': ['octem'], 'ltrab': ['ocotr'],
    'sup': ['vs60', 'vs120'], 'supocu': ['vsocu'], 'edif': ['vuni'], 'anio': ['va60', 'va80', 'va01'],
}
INDICADORES = [k for kk in CONSULTAS.values() for k in kk]


def celda(numerador, conocidos, sin_clasificar):
    if conocidos < MINIMO:
        return [None, 'no_calculable', POCAS]
    if 100 * sin_clasificar > MAX_SIN_CLASIFICAR * (conocidos + sin_clasificar):
        return [None, 'no_calculable', SIN_CLASIFICAR]
    return [round(100 * numerador / conocidos, 1), 'dato']


def segregado(k, c):
    """True si la unidad es del municipio en el que el indicador no se puede comparar."""
    return c.startswith(SEGREGADO.get(k, '-'))


def celdas(consulta, fila):
    """{indicador: celda} de una fila del insumo: un recuento por indicador, las unidades conocidas y las sin clasificar."""
    *nn, conocidos, sin_clasificar = fila
    return {k: celda(n, conocidos, sin_clasificar) for k, n in zip(CONSULTAS[consulta], nn)}


def ambitos(T, cpob, insumo):
    """({indicador: valores}, {indicador: cobertura}) de los ámbitos propios. T: agregados.Territorio del Censo; cpob: documento de
    la población del Censo."""
    i = cpob['anios'].index(ANIO)

    def poblacion(nivel, c):
        fila = cpob['valores'][nivel].get(c)
        return fila[i][0] if fila and fila[i][1] == 'dato' else 0
    valores = {k: {nv: {} for nv in PROPIOS} for k in INDICADORES}
    cobertura = {k: {nv: {} for nv in PROPIOS} for k in INDICADORES}
    for nv in PROPIOS:
        for c in T.unidades(nv):
            mm, motivo = T.miembros(nv, c, ANIO)
            total = sum(poblacion(ml, mc) * w for ml, mc, w in mm or [])
            for consulta, k in ((q, k) for q, kk in CONSULTAS.items() for k in kk):
                if motivo:
                    valores[k][nv][c] = [[None, 'no_procede', motivo]]
                    continue
                filas = insumo['consultas'][consulta]
                con = {(ml, mc): w for ml, mc, w in mm if mc in filas[ml] and not segregado(k, mc)}
                cubierta = round(100 * sum(poblacion(*m) * w for m, w in con.items()) / total, 2) if total else 0.0
                if cubierta < COBERTURA:
                    x = [None, 'sin_dato']
                else:
                    x = celdas(consulta, [sum(v) for v in zip(*([n * w for n in filas[ml][mc]] for (ml, mc), w in con.items()))])[k]
                valores[k][nv][c] = [x]
                cobertura[k][nv][c] = {str(ANIO): {
                    'miembros': len(mm), 'excluidos': [mc for ml, mc, _ in mm if (ml, mc) not in con],
                    'pob_cubierta_pct': cubierta, 'estado': x[1], 'regla': REGLA}}
    return valores, cobertura


def lee_insumo():
    with open(INSUMO, encoding='utf-8') as f:
        return json.load(f)
