"""Catálogo de los indicadores del Atlas de distribución de renta de los hogares
(ADRH, INE) y construcción de los niveles que publica el INE: sección, distrito
y municipio. Sección, distrito y municipio usan el valor del INE; no se
recalculan desde las secciones.
"""
import collections

# Los años los da el casado año-seccionado (datos/manifiesto.json, más los que la cadena da de alta en cada
# ejecución: altas.py). Los cruces por edad y nacionalidad empiezan en 2024: antes su cobertura es casi nula.
PRIMER_ANIO, PRIMER_ANIO_CRUCES = 2015, 2024
TABLAS = ['30842', '30843', '30844', '30845', '30846', '30847', '30848', '30849', '30850', '37680']
# Resultados nacionales, por comunidades y provincias del Atlas: dan el valor que
# publica el INE para la provincia de Almería, que la página usa en lugar de un
# agregado propio cuando existe.
TABLAS_PROVINCIA = {'30842': '53689', '37680': '53688', '30844': '53690', '30850': '53776'}
PROVINCIA = '04'

# Unidades retiradas: el INE las lista sin ningún dato y no tienen polígono
# en ningún seccionado (datos/manifiesto.json, «retirados»).
RETIRADOS = {'04039': 'Darrícal'}

SC = 'SALDOS CONTABLES'
FI = 'Distribución de la fuente de ingresos'
DR = 'Distribución de la renta'
CD = 'Conceptos demógraficos'

# unidad esperada por la definición del indicador (para avisar si la etiqueta del INE la contradice)
EURO, PCT, PERS, ANIOS_U, IND = 'Euros', 'Porcentaje', 'Personas', 'Años', 'Número'
# El INE rotula como «Porcentaje» series de euros, años o personas: es un error suyo conocido y queda en un aviso. Otra unidad
# distinta de la esperada (miles de euros, por ejemplo) para la cadena.
UNIDAD_EQUIVOCADA = PCT

UMBRAL_FIJO = {'u5': '5.000', 'u75': '7.500', 'u10': '10.000'}
UMBRAL_REL = {'r40': 'debajo 40%', 'r50': 'debajo 50%', 'r60': 'debajo 60%',
              'r140': 'encima 140%', 'r160': 'encima 160%', 'r200': 'encima 200%'}
SEXO = {'T': 'Total', 'H': 'Hombres', 'M': 'Mujeres'}
EDAD = {'a18': ('Semiintervalos de edad', 'Menos de 18 años'),
        'a1864': ('Grupos de edad', 'De 18 a 64 años'),
        'a65': ('Semiintervalos de edad', '65 y más años')}
NACIONALIDAD = {'esp': 'Española', 'ext': 'Extranjera'}


def _nombre_umbral(u):
    if u in UMBRAL_FIJO:
        return f'Población con ingresos por unidad de consumo por debajo de {UMBRAL_FIJO[u]} Euros'
    return f'Población con ingresos por unidad de consumo por {UMBRAL_REL[u]} de la mediana'


def catalogo(anios=()):
    """fichero → especificación: tabla, filtro de dimensiones, años, transformación, unidad esperada."""
    C = {}
    cruces = [y for y in anios if y >= PRIMER_ANIO_CRUCES]
    for k, n in (('rnp', 'Renta neta media por persona'), ('rnh', 'Renta neta media por hogar'),
                 ('rbp', 'Renta bruta media por persona'), ('rbh', 'Renta bruta media por hogar'),
                 ('ruc', 'Media de la renta por unidad de consumo'),
                 ('mduc', 'Mediana de la renta por unidad de consumo')):
        C[k] = dict(tabla='30842', filtro={SC: n}, unidad=EURO)
    for k, n in (('fsal', 'salario'), ('fpen', 'pensiones'), ('fdes', 'prestaciones por desempleo'),
                 ('fopr', 'otras prestaciones'), ('fotr', 'otros ingresos')):
        C[k] = dict(tabla='30843', filtro={FI: f'Fuente de ingreso: {n}'}, unidad=PCT)
    C['gini'] = dict(tabla='37680', filtro={SC: 'Índice de Gini'}, unidad=IND)
    C['p8020'] = dict(tabla='37680', filtro={SC: 'Distribución de la renta P80/P20'}, unidad=IND)
    for u in UMBRAL_FIJO:
        for s in ('T', 'H', 'M'):
            C[u + ('' if s == 'T' else s)] = dict(tabla='30844', filtro={'Sexo': SEXO[s], DR: _nombre_umbral(u)}, unidad=PCT)
    for u in UMBRAL_REL:
        C[u] = dict(tabla='30847', filtro={'Sexo': 'Total', DR: _nombre_umbral(u)}, unidad=PCT)
    for k, g in (('n60e', 'Española'), ('n60x', 'Extranjera')):
        C[k] = dict(tabla='30849', filtro={'Sexo': 'Total', 'Nacionalidad': g, DR: _nombre_umbral('r60')},
                    unidad=PCT, anios=cruces)
    # Cruces por edad y nacionalidad: desde 2024 y solo las unidades con alguna fila en esos años
    # que dibuja el seccionado de 2026 (cobertura casi nula antes de 2024).
    for u in list(UMBRAL_FIJO) + list(UMBRAL_REL):
        for s in SEXO:
            for g, (var, nom) in EDAD.items():
                C[f'x{u}{s}{g}'] = dict(tabla='30845' if u in UMBRAL_FIJO else '30848',
                                        filtro={'Sexo': SEXO[s], var: nom, DR: _nombre_umbral(u)},
                                        unidad=PCT, anios=cruces, solo_dibujadas=True, paquete=f'cruce_{u}{s}', sexo=s, grupo=g)
            for g, nom in NACIONALIDAD.items():
                C[f'x{u}{s}{g}'] = dict(tabla='30846' if u in UMBRAL_FIJO else '30849',
                                        filtro={'Sexo': SEXO[s], 'Nacionalidad': nom, DR: _nombre_umbral(u)},
                                        unidad=PCT, anios=cruces, solo_dibujadas=True, paquete=f'cruce_{u}{s}', sexo=s, grupo=g)
    for k, n, un in (('pob', 'Población', PERS), ('edad', 'Edad media de la población', ANIOS_U),
                     ('m18', 'Porcentaje de población menor de 18 años', PCT),
                     ('m65a', 'Porcentaje de población de 65 y más años', PCT),
                     ('thog', 'Tamaño medio del hogar', PERS),
                     ('unip', 'Porcentaje de hogares unipersonales', PCT)):
        C[k] = dict(tabla='30850', filtro={CD: n}, unidad=un)
    C['ext'] = dict(tabla='30850', filtro={CD: 'Porcentaje de población española'}, unidad=PCT,
                    transforma='complemento_100')
    for sp in C.values():
        sp.setdefault('anios', list(anios))
    return C


def _complemento_100(c):
    v, e = c
    e = {'cota_inferior': 'cota_superior', 'cota_superior': 'cota_inferior'}.get(e, e)
    return [None if v is None else round(100 - v, 1), e]


def niveles_ine(series_por_tabla, todos, dibujadas=None):
    """Devuelve ({fichero: {nivel: {código: fila}}}, avisos).
    todos: los años de la serie completa.
    dibujadas: {nivel: set(códigos)} del seccionado de 2026, para los cruces."""
    out, avisos = {}, collections.defaultdict(list)
    for k, sp in catalogo(todos).items():
        anios = sp['anios']
        V = {'seccion': {}, 'distrito': {}, 'municipio': {}}
        etiquetas = collections.Counter()
        for nivel, cod, dims, unidad, fila in series_por_tabla[sp['tabla']]:
            if any(dims.get(a) != b for a, b in sp['filtro'].items()):
                continue
            if nivel == 'municipio' and cod in RETIRADOS:
                continue
            etiquetas[unidad] += 1
            r = [list(fila.get(y, [None, 'sin_dato'])) for y in anios]
            if sp.get('transforma') == 'complemento_100':
                r = [_complemento_100(c) for c in r]
            if sp.get('solo_dibujadas'):
                if all(c[1] == 'sin_dato' for c in r) or (dibujadas and cod not in dibujadas[nivel]):
                    continue
            if cod in V[nivel]:
                raise ValueError(f'{k}: código repetido {nivel} {cod}')
            V[nivel][cod] = r
        if not V['seccion']:
            raise ValueError(f'{k}: ninguna serie casa con el filtro {sp["filtro"]}')
        tp = TABLAS_PROVINCIA.get(sp['tabla'])
        if tp and tp in series_por_tabla and not sp.get('solo_dibujadas') and anios == todos:
            hits = [(unidad, fila) for nivel, cod, dims, unidad, fila in series_por_tabla[tp]
                    if all(dims.get(a) == b for a, b in sp['filtro'].items())]
            if len(hits) != 1:
                raise ValueError(f'{k}: {len(hits)} series de la provincia en la tabla {tp}')
            etiquetas[hits[0][0]] += 1
            r = [list(hits[0][1].get(y, [None, 'sin_dato'])) for y in anios]
            if sp.get('transforma') == 'complemento_100':
                r = [_complemento_100(c) for c in r]
            V['provincia'] = {PROVINCIA: r}
        otras = {u: n for u, n in etiquetas.items() if u != sp['unidad']}
        if set(otras) - {UNIDAD_EQUIVOCADA}:
            raise ValueError(f'{k}: la tabla {sp["tabla"]} trae {otras} y por la definición del indicador son {sp["unidad"]}. Hay que ver '
                             'si el INE ha cambiado la unidad de los valores')
        if otras:
            avisos[k].append(f'etiqueta de unidad del INE {otras} distinta de la esperada por la definición ({sp["unidad"]})')
        out[k] = V
    return out, dict(avisos)


def especificacion_agregado(k):
    """(modo, decimales) del agregado propio del fichero k, o None si no se agrega.
    modo: 'suma' (recuento) o el ponderador de la media (ver agregados.Ponderador). No se agregan la mediana de la renta, el
    índice de Gini ni el P80/P20."""
    if k in ('rnp', 'rbp', 'ruc'):
        return 'p', 0
    if k in ('rnh', 'rbh'):
        return 'h', 0
    if k in ('fsal', 'fpen', 'fdes', 'fopr', 'fotr'):
        return 'rb', 1
    if k in UMBRAL_FIJO or k in UMBRAL_REL:
        return 'p', 1
    if k[:-1] in UMBRAL_FIJO:
        return 'p:' + k[-1], 1
    if k == 'n60e':
        return 'esp', 1
    if k == 'n60x':
        return 'ext', 1
    sp = catalogo().get(k, {})
    if 'grupo' in sp:
        return sp['grupo'] + ('' if sp['sexo'] == 'T' else ':' + sp['sexo']), 1
    if k == 'pob':
        return 'suma', 0
    if k in ('edad', 'm18', 'm65a', 'ext'):
        return 'p', 1
    if k == 'thog':
        return 'h', 2
    if k == 'unip':
        return 'h', 1
    return None
