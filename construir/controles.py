"""Controles que enseña Método y que dependen de los datos de la cadena: seis bloques de datos/comprobaciones.json.

- union y union_censo: unión de códigos de los años dados de alta (altas.py). Los de años anteriores no se tocan.
- union_todas_las_tablas: por indicador, nivel y año, porcentaje de unidades dibujadas que tienen fila con registro.
- cobertura: recuento de celdas por estado de los indicadores que ya la llevan, para los años posteriores al último.
- control_secciones_atlas: población de las secciones de cada municipio frente a la que publica el INE para él.
- territorio: barrios, zonas de la capital, zonas ERACIS y arciprestazgos que en cada seccionado no tienen ninguna sección y
  los que se calculan con alguna que cruza su límite (agregados.Territorio).
"""
import collections
import os

import agregados

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _ratio(doc, nivel, i, dibujadas):
    con_registro = {c for c, fila in doc['valores'][nivel].items() if i < len(fila) and fila[i][1] != 'sin_dato'}
    return round(100 * len(con_registro & dibujadas) / len(dibujadas), 2)


def _secciones_atlas(pob):
    """(comparaciones, diferencias) de la población del Atlas, por municipio y año. Solo entran los municipios con dato
    cuyas secciones están todas en dato o sin dato: una cota o un oculto no se suman."""
    por_municipio, n, dif = collections.defaultdict(list), 0, []
    for c, fila in pob['valores']['seccion'].items():
        por_municipio[c[:5]].append(fila)
    for i, y in enumerate(pob['anios']):
        for m, fila in sorted(pob['valores']['municipio'].items()):
            celdas = [f[i] for f in por_municipio[m]]
            con_dato = [v for v, e, *_ in celdas if e == 'dato']
            if fila[i][1] != 'dato' or not con_dato or any(e not in ('dato', 'sin_dato') for _, e, *_ in celdas):
                continue
            n += 1
            if sum(con_dato) != fila[i][0]:
                dif.append({'anio': str(y), 'municipio': m, 'suma_secciones': round(sum(con_dato)), 'municipio_ine': round(fila[i][0]),
                            'diferencia': round(abs(sum(con_dato) - fila[i][0]))})
    return n, dif


def territorio():
    """{nivel: unidades, tolerancia y, por seccionado, códigos sin ninguna sección y número de los que tienen alguna que cruza su
    límite}. Un arciprestazgo sin secciones reúne municipios enteros."""
    T = agregados.Territorio(RAIZ, os.path.join(RAIZ, 'construir', 'insumos'), {})
    out = {}
    for nivel in agregados.PARTEN:
        unidades = T.unidades(nivel)
        anios = sorted(T.anual['seccionado'])
        out[nivel] = {'unidades': len(unidades), 'tolerancia': T.anual['tolerancia'][nivel],
                      'sin_secciones': {s: [] if nivel == 'arciprestazgo' else [c for c in unidades if not T.secciones(nivel, c, int(s))]
                                        for s in anios},
                      'aproximadas': {s: sum(T.aproximada(nivel, c, int(s)) for c in unidades) for s in anios}}
    return out


def rehace(comprobaciones, indicadores, man, dibujados, altas):
    """Actualiza comprobaciones (en memoria). indicadores: {indicador: documento} de datos/ ya actualizado;
    dibujados: altas.dibujados(). Devuelve los avisos para el informe."""
    avisos = []
    for fuente, bloque in (('adrh', 'union'), ('censo', 'union_censo')):
        for anio, union in altas.get(fuente, {}).items():
            for nivel, u in union.items():
                if nivel != 'municipio' or fuente == 'adrh':
                    comprobaciones[bloque][f'{nivel}_{anio}'] = u

    utt, cobertura = comprobaciones['union_todas_las_tablas'], comprobaciones['cobertura']
    for k in sorted({x.split('|')[0] for x in utt}):
        d, casado = indicadores[k], man['fuentes'][man['ficheros'][k]['fuente']]['casado']
        for nivel in ('seccion', 'distrito'):
            for i, y in enumerate(d['anios']):
                utt[f'{k}|{nivel}|{y}'] = _ratio(d, nivel, i, dibujados[casado[nivel][str(y)]['seccionado']][nivel])
    ultimo = {}
    for x in cobertura:
        k, nivel, y = x.split('|')
        ultimo[k, nivel] = max(int(y), ultimo.get((k, nivel), 0))
    for (k, nivel), y0 in sorted(ultimo.items()):
        d = indicadores[k]
        for i, y in enumerate(d['anios']):
            if y > y0:
                filas = d['valores'][nivel].values()
                cobertura[f'{k}|{nivel}|{y}'] = {'listadas': len(filas), **collections.Counter(f[i][1] for f in filas)}

    x = comprobaciones['control_secciones_atlas']
    n, dif = _secciones_atlas(indicadores['pob'])
    nuevas = [d for d in dif if d not in x['diferencias']]
    if nuevas:
        avisos.append('población del Atlas: las secciones no suman la del municipio en ' + '; '.join(
            f'{d["municipio"]} {d["anio"]} ({d["suma_secciones"]} frente a {d["municipio_ine"]})' for d in nuevas))
    x.update({'comparaciones': n, 'con_diferencia': len(dif), 'diferencias': dif})
    comprobaciones['territorio'] = territorio()
    return avisos
