"""Controles que enseña Método y que dependen de los datos de la cadena, en datos/comprobaciones.json.

- union y union_censo: unión de códigos de los años dados de alta (altas.py). Los de años anteriores no se tocan.
- union_todas_las_tablas: por indicador, nivel y año, porcentaje de unidades dibujadas que tienen fila con registro.
- cobertura: recuento de celdas por estado de los indicadores que ya la llevan, para los años posteriores al último.
- control_secciones_atlas: población de las secciones de cada municipio frente a la que publica el INE para él.
- aceptacion_censo, en barrios y en servicios_sociales: los barrios suman la población de Almería capital; las zonas básicas y las
  áreas de servicios sociales, la de la provincia.
- aceptacion_adrh, en partidos_judiciales y en salud: con la población del Atlas, los partidos y las zonas básicas suman la de la
  provincia que publica el INE los años en que todos sus municipios tienen dato; los demás años, qué municipios faltan.
- control_provincia_atlas: años en que la población de los municipios no suma la de la provincia, que el INE publica en otra tabla, y la
  diferencia no se explica por los municipios sin dato.
- territorio: barrios, zonas de la capital, zonas ERACIS y arciprestazgos que en cada seccionado no tienen ninguna sección y
  los que se calculan con alguna que cruza su límite (agregados.Territorio).
"""
import collections
import os

import agregados
import contornos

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
    T, out = _territorio(), {}
    for nivel in agregados.PARTEN:
        unidades = T.unidades(nivel)
        anios = sorted(T.anual['seccionado'])
        out[nivel] = {'unidades': len(unidades), 'tolerancia': T.anual['tolerancia'][nivel],
                      'sin_secciones': {s: [] if nivel == 'arciprestazgo' else [c for c in unidades if not T.secciones(nivel, c, s)]
                                        for s in anios},
                      'aproximadas': {s: sum(T.aproximada(nivel, c, s) for c in unidades) for s in anios}}
    return out


def aceptacion_censo(cpob):
    """({año: control} de los barrios, {año: control} de los servicios sociales), con la población del Censo. Los cuatro centros de la
    capital reparten secciones y redondean: sus sumas pueden separarse dos personas."""
    T, V = _territorio(), cpob['valores']
    barrios, sociales = {}, {}
    for i, y in enumerate(cpob['anios']):
        valor = lambda nv, c: V[nv][c][i][0] if V[nv][c][i][1] == 'dato' else None
        ba, zz, aa = ({c: valor(nv, c) for c in T.unidades(nv)} for nv in ('barrio', 'zonass', 'areass'))
        suma = lambda uu: round(sum(v for v in uu.values() if v is not None))
        municipio, provincia = valor('municipio', '04013'), valor('provincia', '04')
        barrios[str(y)] = {'barrios_con_dato': sum(v is not None for v in ba.values()), 'suma_barrios': suma(ba),
                           'municipio': municipio, 'cuadra': suma(ba) == municipio}
        sociales[str(y)] = {'zonas_con_dato': sum(v is not None for v in zz.values()), 'suma_zonas': suma(zz), 'provincia': provincia,
                            'cuadra': abs(suma(zz) - provincia) <= 2, 'areas': aa, 'areas_suman_provincia': suma(aa) == provincia,
                            'diputacion_12': suma({c: v for c, v in zz.items() if T.U[c].get('g') == 'Diputación'})}
    return barrios, sociales


def provincia_atlas(pob, padron, censo):
    """{año: suma de los municipios, provincia que publica el INE, municipios sin dato y sus habitantes en el Padrón o el Censo a 1 de
    enero del año siguiente, la fecha de la población del Atlas}, en los años en que lo que falta pasa de esos habitantes: como el
    Atlas cuenta menos personas que las otras dos fuentes, la diferencia no se explica por los municipios sin dato."""
    out = {}
    for i, y in enumerate(pob['anios']):
        celdas = {m: fila[i] for m, fila in sorted(pob['valores']['municipio'].items())}
        d = padron if y + 1 in padron['anios'] else censo
        fuera = [m for m, c in celdas.items() if c[1] != 'dato']
        habitantes = round(sum(d['valores']['municipio'][m][d['anios'].index(y + 1)][0] for m in fuera))
        suma, provincia = round(sum(c[0] for c in celdas.values() if c[1] == 'dato')), round(pob['valores']['provincia']['04'][i][0])
        if abs(provincia - suma) > habitantes:
            out[str(y)] = {'suma_municipios': suma, 'provincia': provincia, 'municipios_fuera': fuera, 'habitantes_fuera': habitantes,
                           'fuente_habitantes': d['procedencia']['fuente']}
    return out


def aceptacion_adrh(pob):
    """({año: control} de los partidos judiciales, {año: control} de las zonas básicas de salud), con la población del Atlas.
    municipios_fuera: los que tienen la población oculta o con cota, que no entran en la suma."""
    partidos, zonas = {}, {}
    for i, y in enumerate(pob['anios']):
        v_provincia, e_provincia, *_ = pob['valores']['provincia']['04'][i]
        def nivel(nv):
            celdas = {c: fila[i] for c, fila in sorted(pob['valores'][nv].items())}
            fuera = {m for c in celdas for m in pob['cobertura_agregado'][nv].get(c, {}).get(str(y), {}).get('excluidos', ())}
            return celdas, round(sum(v for v, e, *_ in celdas.values() if e == 'dato')), sorted(fuera)
        celdas, suma, fuera = nivel('pjud')
        partidos[str(y)] = {'partidos': {c: x[0] for c, x in celdas.items()}, 'estados': sorted({x[1] for x in celdas.values()}), 'suma': suma,
                            'provincia_publicada': v_provincia, 'estado_provincia': e_provincia, 'municipios_fuera': fuera}
        celdas, suma, fuera = nivel('zbs')
        zonas[str(y)] = {'suma_zonas': suma, 'zonas_sin_dato': [c for c, x in celdas.items() if x[1] != 'dato'],
                         'provincia_publicada': [v_provincia, e_provincia], 'municipios_fuera': fuera}
    return partidos, zonas


def _territorio():
    return agregados.Territorio(RAIZ, os.path.join(RAIZ, 'construir', 'insumos'), {})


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
                utt[f'{k}|{nivel}|{y}'] = _ratio(d, nivel, i, dibujados[contornos.de_casado(casado[nivel][str(y)])][nivel])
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
    barrios, sociales = aceptacion_censo(indicadores['cpob'])
    comprobaciones['barrios']['aceptacion_censo'], comprobaciones['servicios_sociales']['aceptacion_censo'] = barrios, sociales
    comprobaciones['control_provincia_atlas'] = provincia_atlas(*(indicadores[k] for k in ('pob', 'pdpob', 'cpob')))
    partidos, zonas = aceptacion_adrh(indicadores['pob'])
    comprobaciones['partidos_judiciales']['aceptacion_adrh'], comprobaciones['salud']['aceptacion_adrh'] = partidos, zonas
    avisos += [f'Atlas de {y}: los partidos judiciales no suman la población de la provincia' for y, z in partidos.items()
               if not z['municipios_fuera'] and z['suma'] != z['provincia_publicada']]
    avisos += [f'Censo de {y}: los {que} no suman la población del territorio' for que, x in (('barrios', barrios), ('servicios sociales', sociales))
               for y, z in x.items() if not z['cuadra'] or not z.get('areas_suman_provincia', True)]
    return avisos
