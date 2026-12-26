"""Padrón continuo del INE por secciones censales, de 2011 a 2022: población, densidad, edades, nacionalidad, lugar de
nacimiento y segregación, con las mismas fórmulas que los indicadores del Censo Anual (censo.py y censo_seccion.py).

El INE dejó de publicar la Estadística del Padrón continuo con los datos a 1 de enero de 2022, y desde 2021 publica el Censo
Anual. Son dos fuentes distintas, que coinciden en dos años: aquí no se encadenan. Como la serie no cambia, la cadena parte de
los recuentos por sección de insumos/padron.json, que scripts/atlas-auditoria5/padron_recuentos.py saca de las tablas del INE
y comprueba; lo que sí puede cambiar es la composición de un barrio o de una zona, y entonces cambian estos indicadores.

- Sección: recuento del INE. Provincia: la suma de sus secciones, que es el total que publica el INE. Demás niveles: suma de
  sus secciones, con los miembros de agregados.Territorio en el seccionado con el que casa cada año; los cocientes, después de
  sumar. En los municipios esa suma es, recuento a recuento, la que publica el INE en sus tablas municipales del Padrón.
- Berja y Balanegra: hasta 2015 el Padrón da un solo municipio y sus secciones no siguen el límite de 2026: no procede. Los
  ámbitos que reúnen a los dos llevan su suma.
- Centros de servicios sociales de la capital (SZ01-SZ04): suma de los recuentos de sus secciones, con la cuota de cada una.
- El Padrón no separa a los apátridas de la nacionalidad de Oceanía: en pdnoe entran juntos.
"""
import collections
import json
import math
import os
import statistics

import agregados as ag
import censo
import censo_seccion as cs
import contornos
import densidad

FUENTE = 'INE, Estadística del Padrón continuo, resultados por secciones censales'
NIVELES = ['provincia', 'comarca', 'arciprestazgo', 'municipio', 'distrito', 'seccion', 'areass', 'zonass', 'zonacap', 'pjud',
           'dsalud', 'zbs', 'barrio', 'eracis']
DIRECTOS = {'provincia': 2, 'municipio': 5, 'distrito': 7, 'seccion': 10}  # cifras del código de la sección
BERJA, BALANEGRA = '04029', '04904'
COMUN = 2021  # año que dan el Padrón y el Censo Anual con el mismo seccionado; el Padrón de 2022 casa con el de 2023
SIN_SEPARAR = [None, 'no_procede', 'hasta 2015 el Padrón da un solo municipio, Berja, del que Balanegra se segregó ese año: sus secciones de '
                                   'entonces no siguen el límite actual']

# paquete: {indicador: (tablas del Padrón, indicador del Censo Anual con la misma fórmula)}. Son diez y no uno por tabla para que
# cada vista de la página pida solo lo que dibuja.
PAQUETES = {
    'padron_poblacion': {'pdpob': ('0401', 'cpob'), 'pdden': ('0401', None)},
    'padron_edad': {'pdm15': ('0401', 'cm15'), 'pdm65': ('0401', 'cm65')},
    'padron_estructura': {'pdenv': ('0401', 'cenv'), 'pddep': ('0401', 'cdep'), 'pdmasc': ('0401', 'cmasc')},
    'padron_extranjeros': {'pdext': ('0402', 'cext'), 'pdnoe': ('0402', 'cnoe')},
    'padron_marruecos': {'pdmar': ('0403', 'cmar'), 'pdafr': ('0402, 0403', 'cafr'), 'pdlqm': ('0403', 'clqm')},
    'padron_nacimiento': {'pdnx': ('0405', 'cnx'), 'pdmnx': ('0406', 'cmnx')},
    'padron_origen': {'pdneu': ('0406', 'cneu'), 'pdnaf': ('0406', 'cnaf'), 'pdnam': ('0406', 'cnam'), 'pdnas': ('0406', 'cnas')},
    'padron_lugar': {'pdlnmm': ('0405', 'lnmm'), 'pdlnmp': ('0405', 'lnmp'), 'pdlnpc': ('0405', 'lnpc'), 'pdlnoc': ('0405', 'lnoc')},
    'padron_segregacion': {'pdidm': ('0402, 0403', 'cidm'), 'pdidx': ('0402', 'cidx'), 'pdism': ('0403', 'cism')},
    'padron_disimilitud': {'pdidn': ('0405', 'cidn'), 'pdida': ('0406', 'cida'), 'pdidmn': ('0406', 'cidmn'), 'pdidam': ('0406', 'cidam')},
}
INDICADORES = {k: x for kk in PAQUETES.values() for k, x in kk.items()}
PAQUETE = {k: pq for pq, kk in PAQUETES.items() for k in kk}
INDICES = {k: c for k, (_, c) in INDICADORES.items() if c in cs.INDICES}


def como_censo(r):
    """Recuentos de una unidad del Padrón con los nombres de las tablas del Censo Anual, para usar sus fórmulas: {tabla:
    {categoría: personas}}. Lo que el Padrón no da por separado va en la categoría «Otros…» de su continente."""
    T = r['hombres'] + r['mujeres']
    fuera = r['hombres_nacidos_fuera'] + r['mujeres_nacidas_fuera']
    extranjera = sum(r['nac_' + x] for x in ('europa', 'africa', 'america', 'asia', 'resto'))
    continentes = lambda q, resto: {'Otros países de Europa': r[q + '_europa'], 'Marruecos': r[q + '_marruecos'],
                                    'Otros países de África': r[q + '_africa'] - r[q + '_marruecos'],
                                    'Otros países de América': r[q + '_america'], 'Otros países de Asia': r[q + '_asia'], 'Oceanía': r[resto]}
    del_total = lambda d: collections.Counter({('T', c): v for c, v in d.items()})
    nacimiento = del_total({'Total': T, 'España': T - fuera, **continentes('nacido', 'nacido_oceania')})
    nacimiento.update({('H', 'Total'): r['hombres'], ('H', 'España'): r['hombres'] - r['hombres_nacidos_fuera'],
                       ('M', 'Total'): r['mujeres'], ('M', 'España'): r['mujeres'] - r['mujeres_nacidas_fuera']})
    return {
        'edad': {'T': T, 'T9': T, 'H': r['hombres'], 'M': r['mujeres'], 'EXT': extranjera, 'NX': fuera, 'A014': r['de_0_a_14'],
                 'A65': r['de_65_y_mas'], 'DEP': r['de_0_a_14'] + r['de_65_y_mas'], 'A1564': T - r['de_0_a_14'] - r['de_65_y_mas']},
        '66474': nacimiento,
        '66475': del_total({'Total': T, 'Española': T - extranjera, **continentes('nac', 'nac_resto')}),
        '69108': del_total({'Total': T, 'Mismo municipio al de residencia': r['nacido_municipio'],
                            'Distinto municipio de la misma provincia': r['nacido_provincia'],
                            'Distinta provincia de la misma comunidad': r['nacido_comunidad'], 'Distinta comunidad': r['nacido_otra_comunidad']}),
    }


def lee(insumos):
    """({año: {sección: {columna: personas}}}, procedencia del insumo)."""
    with open(os.path.join(insumos, 'padron.json'), encoding='utf-8') as f:
        doc = json.load(f)
    return {int(y): {s: dict(zip(doc['columnas'], fila)) for s, fila in ss.items()} for y, ss in doc['secciones'].items()}, doc['procedencia']


def poblacion(T, R):
    """{nivel: {código: [celda por año]}} de la población."""
    P = {}
    for y, ss in R.items():
        P[y] = collections.Counter()
        for s, r in ss.items():
            for n in DIRECTOS.values():
                P[y][s[:n]] += r['hombres'] + r['mujeres']

    def celda(nivel, c, y):
        separados = BALANEGRA in P[y]
        if nivel in DIRECTOS:
            if c in (BERJA, BALANEGRA) and not separados:
                return list(SIN_SEPARAR)
            return [P[y][c], 'dato'] if c in P[y] else [None, 'sin_dato']
        mm, motivo = T.miembros(nivel, c, y)
        if motivo:
            return [None, 'no_procede', motivo]
        cuota = {m: w for _, m, w in mm}
        if not separados and BERJA in cuota and BALANEGRA in cuota:
            del cuota[BALANEGRA]
        elif not separados and cuota.keys() & {BERJA, BALANEGRA}:
            return list(SIN_SEPARAR)
        if not cuota:
            return [None, 'sin_dato']
        if not cuota.keys() <= P[y].keys():
            return cs.sin_fuente(cuota, P[y])
        return [int(round(sum(P[y][m] * w for m, w in cuota.items()))), 'dato']

    unidades = {nv: sorted({s[:n] for ss in R.values() for s in ss}) for nv, n in DIRECTOS.items()}
    unidades['municipio'] = T.MUN
    return {nv: {c: [celda(nv, c, y) for y in R] for c in unidades.get(nv) or T.unidades(nv)} for nv in NIVELES}


def construye(raiz, insumos, del_censo):
    """Devuelve ({indicador: documento}, controles para datos/comprobaciones.json). del_censo: documentos del Censo Anual, con los
    que se mide la distancia entre las dos fuentes."""
    R, origen = lee(insumos)
    casado = {y: contornos.cartografia(insumos, 'padron', origen['controles'][str(y)]['seccionado']) for y in R}
    T, anios = ag.Territorio(raiz, insumos, casado), list(R)
    docs = {'pdpob': _documento('pdpob', poblacion(T, R), anios, origen)}
    docs['pdden'] = _documento('pdden', densidad.construye(densidad.Superficies(raiz, insumos), docs['pdpob'], casado, 'padron')['valores'], anios, origen)

    A = cs.Asignacion(T, docs['pdpob'])
    niveles = {k: [nv for nv in NIVELES if nv != 'seccion'] if k in INDICES else cs.PARTES if k == 'pdlqm' else NIVELES for k in INDICADORES}
    V = {k: {nv: {c: [] for c in A.cpob[nv]} for nv in niveles[k]} for k in INDICADORES if k not in docs}
    for y, ss in R.items():
        C, municipios = {s: como_censo(r) for s, r in ss.items()}, collections.defaultdict(list)
        for s in ss:
            municipios[s[:5]].append(s)
        suma = lambda mm: como_censo({c: sum(ss[s][c] * w for s, w in mm) for c in next(iter(ss.values()))})
        por_municipio = {m: suma([(s, 1) for s in x])['66475'] for m, x in municipios.items()}
        for nv in NIVELES:
            for c, (mm, celda) in A.unidades(nv, y, ss).items():
                d = suma(mm) if mm else None
                for k in V:
                    if nv not in V[k]:
                        continue
                    como = INDICADORES[k][1]
                    if d is None:
                        x = celda
                    elif como in censo.INDICADORES:
                        _, _, _, num, den, factor, decimales, motivo, _ = censo.INDICADORES[como]
                        x = censo.cociente(d['edad'], num, den, factor, decimales, motivo)
                    elif como in cs.INDICES:
                        x = cs.indice(como, [cs.prorratea(C[s][cs.INDICES[como][0]], w) for s, w in mm])
                    elif como == 'clqm':
                        municipio = mm[0][0][:5]
                        x = cs.sin_municipio(mm, municipios[municipio], nv) or cs.localizacion(d['66475'], por_municipio[municipio])
                    else:
                        tabla, formula, _ = cs.INDICADORES[como]
                        x = formula(d[tabla])
                    V[k][nv][c].append(x)
    docs.update({k: _documento(k, v, anios, origen) for k, v in V.items()})
    return {k: docs[k] for k in INDICADORES}, {**_controles(raiz, origen, R), 'contraste_censo': _frente_al_censo(docs, del_censo)}


def _nombre(k):
    como = INDICADORES[k][1]
    if como is None:
        return 'Densidad de población', 'habitantes por km²'
    if como in censo.INDICADORES:
        return censo.INDICADORES[como][1:3]
    if como == 'clqm':
        return 'Cociente de localización de la población marroquí', 'veces el porcentaje del municipio'
    if como in cs.INDICES:
        return cs.INDICES[como][-1], 'índice de 0 a 1'
    return cs.INDICADORES[como][-1], 'hombres por 100 mujeres' if como == 'cmnx' else 'porcentaje'


def _documento(k, valores, anios, origen):
    tablas, como = INDICADORES[k]
    nombre, unidad = _nombre(k)
    p = {'fuente': FUENTE, 'organismo': 'Instituto Nacional de Estadística', 'tabla': tablas, 'indicador': nombre, 'unidad': unidad,
         'niveles': list(valores), 'anios': anios, 'referencia': '1 de enero de cada año', 'pagina': origen['pagina'],
         'consulta': origen['consulta'], 'fichero_origen': origen['enlace'],
         'sha256_crudos': {y: {t: h for t, h in x.items() if t in tablas.split(', ')} for y, x in origen['sha256_crudos'].items()},
         'casado': 'Cada año con su seccionado, salvo 2022, que casa con el de 2023 (458 de 459 secciones): 0406603002, partida ese año de '
                   '0406603001, queda sin dato.',
         'agregados': 'Suma de los recuentos de las secciones de cada unidad; los cocientes y los índices, después de sumar. En el municipio, '
                      'la suma es el recuento que publica el INE (tablas 33645, 33658, 33659 y 33660). En los ámbitos '
                      'que parten un municipio, las secciones de cada año que componen su territorio; la que cruza el límite va a la unidad '
                      'donde vive la mayoría de su población. Los centros de servicios sociales de la capital reparten las que comparten.',
         'otra_fuente': 'Fuente distinta del Censo Anual de Población, que la sustituye desde 2021: no se encadena con él.',
         'construido_por': 'construir/padron.py'}
    p['formula'] = (f'La de {como}, con los recuentos del Padrón.' if como else 'La de cden, con la población del Padrón.') + (
        ' La nacionalidad no europea incluye a los apátridas, que el Padrón no separa de Oceanía.' if k == 'pdnoe' else
        ' Las secciones a las que el seccionado del INE da el contorno de otra llevan la superficie del suyo (datos/manifiesto.json, '
        'geometria.contornos_corregidos).' if k == 'pdden' else '')
    return {'procedencia': p, 'anios': anios, 'valores': valores}


def _frente_al_censo(docs, del_censo):
    """Distancia entre las dos fuentes en el año COMUN: el valor de la provincia en cada una y, por municipios y por secciones con
    dato en ambas, la mediana, el percentil 95 y la máxima. En la población, en porcentaje de la del Censo; en los demás
    indicadores, en su unidad. En la población, además, las diferencias en personas sumadas sin signo en cada nivel: cuánto de lo
    que separa a las secciones se compensa dentro de su municipio."""
    out = {}
    for k, (_, como) in INDICADORES.items():
        if como is None:
            continue
        i, j, decimales = docs[k]['anios'].index(COMUN), del_censo[como]['anios'].index(COMUN), 3 if como in cs.INDICES else 2
        out[k] = {'censo': como}

        def pares_de(nivel):
            a, b = (d['valores'].get(nivel, {}) for d in (docs[k], del_censo[como]))
            return {c: (fila[i][0], b[c][j][0]) for c, fila in a.items() if c in b and fila[i][1] == b[c][j][1] == 'dato'}

        for nivel in ('provincia', 'municipio', 'seccion'):
            pares = pares_de(nivel)
            if not pares:
                continue
            if nivel == 'provincia':
                out[k][nivel] = list(*pares.values())
            else:
                d = sorted((100 * abs(x - z) / z if como == 'cpob' else abs(x - z), c) for c, (x, z) in pares.items())
                out[k][nivel] = {'comparadas': len(d), 'mediana': round(statistics.median(v for v, _ in d), decimales),
                                 'p95': round(d[math.ceil(.95 * len(d)) - 1][0], decimales), 'maxima': round(d[-1][0], decimales), 'en': d[-1][1]}
        if como == 'cpob':
            out[k]['personas_sin_signo'] = {nivel: sum(abs(x - z) for x, z in pares_de(nivel).values()) for nivel in ('seccion', 'distrito', 'municipio')}
    return {'anio': COMUN, 'indicadores': out}


def _controles(raiz, origen, R):
    """Bloque «padron» de datos/comprobaciones.json: el casado y las sumas del insumo, y el contraste con la explotación del
    Padrón que publica el IECA (SIMA, desde 2011 hasta 2020)."""
    def sima(k):
        with open(os.path.join(raiz, 'datos', f'{k}.json'), encoding='utf-8') as f:
            d = json.load(f)
        return {(c, y): (x[2] if len(x) > 2 else x[0]) for c, fila in d['valores']['seccion'].items() for y, x in zip(d['anios'], fila) if x[1] == 'dato'}
    contraste = {}
    for k, de in (('ppob', lambda r: r['hombres'] + r['mujeres']), ('pp228', lambda r: r['nac_marruecos'])):
        otra = sima(k)
        contraste[k] = {'comparadas': len(otra), 'iguales': sum(c in R[y] and de(R[y][c]) == v for (c, y), v in otra.items())}
    return {'fuente': FUENTE, 'anios': origen['controles'], 'control_municipal': origen['control_municipal'], 'contraste_sima': contraste}
