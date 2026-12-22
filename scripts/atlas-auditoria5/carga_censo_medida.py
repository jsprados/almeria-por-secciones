#!/usr/bin/env python3
"""Hogares, estado civil, residencia anterior, empleo y características de las viviendas del Censo de 2021 (INE, consultas a
medida): datos/censo_med21.json, su insumo para los ámbitos propios y sus entradas del manifiesto y de las comprobaciones.

Lee las 44 tablas que baja baja_censo_medida.py. Se para si algo no cuadra, con el margen que deja el redondeo del INE (cada
celda se mueve como mucho 2 unidades hasta un múltiplo de 3):
- las categorías tienen que sumar el total de su fila, y las unidades de un nivel, las del nivel que las contiene;
- las personas, la población de 16 y más años y los ocupados tienen que ser los del Censo Anual de 2021 en cada unidad;
- el estado civil, la residencia un año antes y el lugar de trabajo de la provincia, los de las tablas anuales del INE;
- las consultas de un mismo colectivo tienen que contar lo mismo, y las viviendas principales, los hogares;
- ninguna unidad suprimida por el INE puede llegar a 500 personas, viviendas, hogares u ocupados.

Uso: python3 carga_censo_medida.py CARPETA 66639.json REPETICION [--escribe]
CARPETA: la de baja_censo_medida.py. 66639.json: la tabla del Censo Anual que descarga la cadena. REPETICION: otra carpeta con
una segunda ejecución de las consultas por sección, para medir cuánto cambia cada porcentaje por el redondeo.
"""
import argparse
import collections
import itertools
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(REPO, 'construir'))
import agregados as ag  # noqa: E402
import altas  # noqa: E402
import censo_medida as cm  # noqa: E402
import ine  # noqa: E402
from baja_censo_medida import CONSULTAS, COLECTIVOS, OFICIALES, es_la_pedida, fichero, oficial  # noqa: E402

CONSULTA = '2026-12-22'
INE = ['provincia', 'municipio', 'distrito', 'seccion']
PLURAL = {'municipio': 'municipios', 'distrito': 'distritos', 'seccion': 'secciones'}
FUENTE = 'INE, Censos de Población y Viviendas 2021, consulta de tablas a medida'
ENLACE = 'https://www.ine.es/Censo2021/Inicio.do'
UMBRAL_INE = 500  # tamaño desde el que el INE da todas las unidades, comprobado con las que faltan
MARGEN = 2        # lo más que el redondeo mueve una celda

OTRO_MUNICIPIO = ['Distinto municipio de la misma provincia', 'Distinta provincia de la misma comunidad', 'Otra comunidad']
EXTRANJERO = 'Residía en el extranjero'
HASTA_1960 = ['Antes de 1900', '1900 a 1920', '1921 a 1940', '1941 a 1950', '1951 a 1960']
FIJO, TEMPORAL = 'Trabajador por cuenta ajena fijo o indefinido', 'Trabajador por cuenta ajena temporal'
OMITIDA = ('Viudo/a', 'Menos de 16')  # el PC-Axis del estado civil no trae esta columna
AJENAS = {'TOTAL', 'No aplicable', 'No había nacido'}  # fuera del universo del indicador

# indicador: (título, categorías que cuenta, quiénes forman el denominador)
INDICADORES = {
    'hg5m': ('Hogares de cinco o más personas', ['5 o más'], 'hogares'),
    'hg65s': ('Hogares de una persona sola de 65 y más años',
              ['Hogar con una mujer sola de 65 años o más', 'Hogar con un hombre solo de 65 años o más'], 'hogares'),
    'hgmon': ('Hogares de un solo progenitor con hijos menores de 25 años',
              ['Hogar con un solo progenitor que convive con algún hijo menor de 25 años'], 'hogares'),
    'hgpch': ('Hogares de una pareja con hijos menores de 25 años',
              ['Hogar formado por pareja con hijos en donde algún hijo es menor de 25 años'], 'hogares'),
    'hgpsh': ('Hogares de una pareja sin hijos', ['Hogar formado por pareja sin hijos'], 'hogares'),
    'ecsol': ('Personas solteras', ['Soltero/a'], 'personas de 16 y más años de estado civil conocido'),
    'eccas': ('Personas casadas', ['Casado/a'], 'personas de 16 y más años de estado civil conocido'),
    'ecviu': ('Personas viudas', ['Viudo/a'], 'personas de 16 y más años de estado civil conocido'),
    'ecsep': ('Personas separadas o divorciadas', ['Divorciado/a o Separado/a'],
              'personas de 16 y más años de estado civil conocido'),
    'rdesp': ('Residentes que diez años antes vivían en otro municipio de España', OTRO_MUNICIPIO,
              'residentes nacidos antes de 2011 con residencia anterior conocida'),
    'rdext': ('Residentes que diez años antes vivían en el extranjero', [EXTRANJERO],
              'residentes nacidos antes de 2011 con residencia anterior conocida'),
    'rdano': ('Residentes que un año antes vivían en otro municipio o en el extranjero', [*OTRO_MUNICIPIO, EXTRANJERO],
              'residentes nacidos antes de 2020 con residencia anterior conocida'),
    'octem': ('Asalariados con empleo temporal', [TEMPORAL], 'ocupados por cuenta ajena, fijos o temporales'),
    'ocotr': ('Ocupados con el lugar de trabajo registrado en otro municipio', OTRO_MUNICIPIO, 'ocupados con lugar de trabajo conocido'),
    'vs60': ('Viviendas de hasta 60 m²', ['Hasta 30 m2', '30-45 m2', '46-60 m2'], 'viviendas familiares de superficie conocida'),
    'vs120': ('Viviendas de más de 120 m²', ['121-150 m2', '151-180 m2', 'Más de 180 m2'],
              'viviendas familiares de superficie conocida'),
    'vsocu': ('Viviendas principales con menos de 15 m² por ocupante',
              ['Menos de 10 m2 por ocupante', 'Entre 10 y menos de 15 m2 por ocupante'],
              'viviendas principales de superficie conocida'),
    'vuni': ('Viviendas unifamiliares', ['Vivienda en edificio residencial con una vivienda'],
             'viviendas familiares de tipo de edificio conocido'),
    'va60': ('Viviendas construidas antes de 1961', HASTA_1960, 'viviendas familiares de año de construcción conocido'),
    'va80': ('Viviendas construidas antes de 1981', [*HASTA_1960, '1961 a 1970', '1971 a 1980'],
             'viviendas familiares de año de construcción conocido'),
    'va01': ('Viviendas construidas desde 2001', ['2001 a 2010', '2011 a 2020'],
             'viviendas familiares de año de construcción conocido'),
}
DENOMINADOR = {'octem': [FIJO, TEMPORAL]}  # los demás: todas las categorías conocidas
MUNICIPIOS = ('Compara municipios. «Misma vivienda» y «Distinta vivienda del mismo municipio» cuentan juntas, como en la tabla anual 79568: por '
              'separado dan una mudanza al año por cada cuatro personas en España, que no es verosímil.')
NOTAS = {
    **dict.fromkeys(cm.CONSULTAS['ecivil'], 'Con «Edad en grandes grupos» para dejar fuera a los menores de 16 años.'),
    'rdano': MUNICIPIOS, 'rdext': MUNICIPIOS,
    'rdesp': f'{MUNICIPIOS} Balanegra se segregó de Berja en 2015 y el INE cuenta como llegados de otro municipio a quienes ya vivían allí en '
             '2011: no procede en Balanegra, que queda fuera de los ámbitos propios; el valor de la provincia es el del INE y los incluye.',
    'ocotr': 'El INE lo define como «lugar de trabajo registrado de una persona ocupada en relación con el lugar de residencia habitual».',
}
# categoría de las tablas anuales del INE: las de la consulta que la forman, si no se llaman igual
EQUIVALE = {'Mismo municipio': ['Misma vivienda', 'Distinta vivienda del mismo municipio'],
            'Distinta comunidad': ['Otra comunidad'], 'Otra comunidad autónoma': ['Otra comunidad'],
            'Distinta provincia de la misma comunidad autónoma': ['Distinta provincia de la misma comunidad'],
            'Divorciado/a o separado/a': ['Divorciado/a o Separado/a'],
            'Trabaja pero no hay información sobre el lugar de trabajo': ['No consta']}


def lee(ruta, consulta):
    """(categorías, {código: recuentos}) de un PC-Axis; el código de la fila TOTAL es «T»."""
    with open(ruta, encoding='utf-8') as f:
        px = f.read()
    if not es_la_pedida(px, consulta):
        raise SystemExit(f'{ruta}: no es la tabla de la consulta {consulta}')
    cabecera, datos = px.split('DATA=')
    valores = {k.strip(): re.findall(r'"([^"]*)"', v) for k, v in re.findall(r'^VALUES\("([^"]*)"\)=(.*?);$', cabecera, flags=re.M | re.S)}
    columnas = [c for c in itertools.product(*(valores[v] for v in CONSULTAS[consulta][1].values())) if c != OMITIDA]
    unidades = next(v for k, v in valores.items() if k in ('Sección', 'Distrito', 'Municipio de residencia', 'Provincia de residencia'))
    n = [int(float(x)) for x in re.findall(r'[\d.]+', datos)]
    if len(n) != len(unidades) * len(columnas) or any(x % 3 for x in n):
        raise SystemExit(f'{ruta}: {len(n)} recuentos para {len(unidades)} unidades y {len(columnas)} columnas, o alguno sin redondear')
    filas = {'T' if u == 'TOTAL' else re.search(r'\d+', u).group(0): n[i * len(columnas):(i + 1) * len(columnas)]
             for i, u in enumerate(unidades)}
    if consulta == 'ecivil':
        return de_16_y_mas(columnas, filas, ruta)
    return [c for c, in columnas], filas


def de_16_y_mas(columnas, filas, ruta):
    """Recuentos por estado civil de la población de 16 y más años: 16-64 más 65 o más."""
    estados = list(dict.fromkeys(e for e, _ in columnas))
    out = {}
    for c, fila in filas.items():
        x = dict(zip(columnas, fila))
        for e in estados:
            if abs(x[e, 'TOTAL'] - x.get((e, 'Menos de 16'), 0) - x[e, '16-64'] - x[e, '65 o más']) > 4 * MARGEN:
                raise SystemExit(f'{ruta}: las edades de {c}, {e}, no suman su total')
        out[c] = [x[e, '16-64'] + x[e, '65 o más'] for e in estados]
    return estados, out


def agrupa(consulta, categorias, fila):
    """Fila del insumo: un recuento por indicador, las unidades conocidas y las que el INE no clasifica."""
    x = dict(zip(categorias, fila))
    sin = [c for c in categorias if c.lower().startswith('no consta')]
    kk = cm.CONSULTAS[consulta]
    conocidas = DENOMINADOR.get(kk[0]) or [c for c in categorias if c not in AJENAS and c not in sin]
    return [*(sum(x[c] for c in INDICADORES[k][1]) for k in kk), sum(x[c] for c in conocidas), sum(x[c] for c in sin)]


def censo_anual(ruta):
    """{(magnitud, código): personas} de 2021 en la tabla 66639: población de 16 y más años y ocupados."""
    out = {}
    with open(ruta, encoding='utf-8') as f:
        series = json.load(f)
    for s in series:
        md = {m['T3_Variable']: m for m in s['MetaData']}
        relacion = md['Relación con la actividad']['Nombre']
        if md['Sexo']['Nombre'] != 'Total' or relacion not in ('Total', 'Ocupado/a'):
            continue
        codigo = next(md[v]['Codigo'] for v in ('Secciones', 'Municipios', 'Provincias') if v in md)
        out[relacion, codigo] = next((x['Valor'] for x in s['Data'] if x['Anyo'] == cm.ANIO), None)
    return out


def tabla_anual(ruta):
    """{categoría: personas} de 2021 en la provincia, de una tabla anual del Censo de Población."""
    with open(ruta, encoding='utf-8') as f:
        series = json.load(f)
    out = {}
    for s in series:  # nombre: «Almería. Sexo. Otras variables. Categoría. Dato base. …»
        provincia, *otras, categoria = s['Nombre'].split('. Dato base')[0].split('. ')
        if provincia == 'Almería' and set(otras) <= {'Total', 'Todas las edades', 'Total CNAE'} and categoria != 'Total':
            out[categoria] = next(x['Valor'] for x in s['Data'] if x['Anyo'] == cm.ANIO)
    return out


CONTROLES = {
    'categorias': 'las categorías de cada fila y su total',
    'distritos': 'los distritos sumados y su municipio',
    'secciones': 'las secciones sumadas y su municipio',
    'municipios': 'los municipios sumados y la provincia',
    'poblacion': 'las personas y la población del Censo Anual',
    'actividad': 'la población de 16 y más años y los ocupados, y los de la tabla 66639',
    'colectivo': 'dos consultas del mismo colectivo',
    'principales': 'las viviendas principales y los hogares',
    'anuales': 'los recuentos de la provincia y los de las tablas anuales 76288, 79568 y 69968',
}


class Control:
    """Diferencias entre dos recuentos que tienen que ser iguales salvo por el redondeo."""

    def __init__(self):
        self.n, self.maxima, self.iguales = collections.Counter(), collections.Counter(), collections.Counter()

    def compara(self, que, donde, a, b, celdas, sin_clasificar=0):
        """celdas: cuántas celdas redondeadas entran en la comparación; sin_clasificar: unidades que solo clasifica una de las dos tablas."""
        d = abs(a - b)
        if d > MARGEN * celdas + sin_clasificar:
            raise SystemExit(f'No cuadran {CONTROLES[que]}, {donde}: {a} y {b}')
        self.n[que] += 1
        self.maxima[que] = max(self.maxima[que], d)
        self.iguales[que] += d == 0

    def resumen(self):
        return {q: {'que': que, 'comparados': self.n[q], 'iguales': self.iguales[q], 'diferencia_maxima': int(self.maxima[q])}
                for q, que in CONTROLES.items()}


def comprueba(tablas, poblacion, anual, anuales):
    """Para el programa si algo no cuadra; devuelve el resumen de los controles."""
    C = Control()
    tamano = {}  # (colectivo, unidad): su tamaño, de una tabla que la da aunque la consulta la suprima
    for nv in INE[1:]:
        viviendas, hogares = tablas['sup', nv][1], tablas['tamhog', nv][1]
        for c, n in poblacion[nv].items():
            tamano['personas', c] = n
            tamano['ocupados', c] = anual.get(('Ocupado/a', c), n if n < UMBRAL_INE else None)  # la 66639 no trae distritos
            tamano['viviendas', c] = viviendas[c][0]
            tamano['hogares', c] = hogares[c][0] if c in hogares else n
    suprimidas = {}
    for (consulta, nv), (categorias, filas) in tablas.items():
        for c, fila in filas.items():
            C.compara('categorias', (consulta, nv, c), sum(fila[1:]), fila[0],
                      2 * len(fila) if consulta == 'ecivil' else len(fila))
        if nv == 'provincia':
            continue
        raras = set(filas) - set(poblacion[nv]) - {'T'}
        if raras:
            raise SystemExit(f'{consulta}, {nv}: unidades que no son del seccionado de 2021: {sorted(raras)[:5]}')
        fuera = sorted(set(poblacion[nv]) - set(filas))
        grandes = [c for c in fuera if (tamano[CONSULTAS[consulta][0], c] or 0) >= UMBRAL_INE + 2 * MARGEN]
        if grandes:
            raise SystemExit(f'{consulta}, {nv}: faltan unidades de {UMBRAL_INE} o más: {grandes[:5]}')
        suprimidas.setdefault(consulta, {})[nv] = len(fuera)
    for (consulta, nv), (categorias, filas) in tablas.items():
        if nv == 'provincia':
            continue
        # las unidades de un municipio, si están todas, suman el municipio; los municipios, la provincia
        grupos = collections.defaultdict(list)
        for c in poblacion[nv]:
            grupos['T' if nv == 'municipio' else c[:5]].append(c)
        arriba = tablas[consulta, 'provincia' if nv == 'municipio' else 'municipio'][1]
        for g, cc in grupos.items():
            destino = '04' if g == 'T' else g
            if destino in arriba and all(c in filas for c in cc):
                for j, total in enumerate(arriba[destino]):
                    C.compara(PLURAL[nv], (consulta, g, categorias[j]),
                              sum(filas[c][j] for c in cc), total, (len(cc) + 1) * (2 if consulta == 'ecivil' else 1))
    for nv in INE:
        for c in poblacion[nv]:
            T = {q: tablas[q, nv][1][c] for q in CONSULTAS if c in tablas[q, nv][1]}
            total = {q: fila[0] for q, fila in T.items()}
            for q in ('resid10', 'resid1'):
                if q in total:
                    C.compara('poblacion', (q, nv, c), total[q], poblacion[nv][c], 1)
            for q, relacion, celdas in (('ecivil', 'Total', 2), ('ltrab', 'Ocupado/a', 1), ('situ', 'Ocupado/a', 1)):
                if q in total and anual.get((relacion, c)) is not None:
                    C.compara('actividad', (q, nv, c), total[q], anual[relacion, c], celdas)
            for a, b in (('sup', 'anio'), ('sup', 'edif'), ('sup', 'supocu'), ('tamhog', 'estruc'), ('situ', 'ltrab')):
                if a in total and b in total:
                    C.compara('colectivo', (a, b, nv, c), total[a], total[b], 2)
            if 'supocu' in T and 'tamhog' in T:
                no_principales = T['supocu'][tablas['supocu', nv][0].index('No aplicable')]
                C.compara('principales', (nv, c), total['supocu'] - no_principales, total['tamhog'], 3)
    for q, tabla in anuales.items():
        fila = dict(zip(tablas[q, 'provincia'][0], tablas[q, 'provincia'][1]['04']))
        for categoria, n in tabla.items():
            cc = EQUIVALE.get(categoria, [categoria])
            # la tabla anual de residencia no tiene «No consta»: reparte esas personas entre las demás categorías
            C.compara('anuales', (q, categoria), sum(fila[c] for c in cc), n, 2 * len(cc) if q == 'ecivil' else len(cc),
                      sum(m for c, m in fila.items() if c.startswith('No consta')) if q == 'resid1' else 0)
    return {'controles': C.resumen(), 'suprimidas': suprimidas}


def variacion(filas, carpeta):
    """Diferencia en puntos de cada porcentaje entre la ejecución que se publica y una segunda, sección a sección."""
    out = {}
    for q, kk in cm.CONSULTAS.items():
        categorias, ff = lee(fichero(carpeta, q, 'seccion'), q)
        otra = {c: cm.celdas(q, agrupa(q, categorias, fila)) for c, fila in ff.items() if c != 'T'}
        for k in kk:
            dd = sorted(round(abs(cm.celdas(q, fila)[k][0] - otra[c][k][0]), 1) for c, fila in filas[q, 'seccion'].items()
                        if cm.celdas(q, fila)[k][1] == otra[c][k][1] == 'dato')
            out[k] = {'secciones': len(dd), 'mediana': dd[len(dd) // 2], 'p95': dd[int(.95 * len(dd))], 'max': dd[-1]}
    return out


def procedencia(k, consulta, huellas, sin_clasificar):
    titulo, categorias, denominador = INDICADORES[k]
    colectivo, variables = CONSULTAS[consulta]
    area = COLECTIVOS[colectivo][2]
    p = {
        'fuente': f'{FUENTE} ({area[0].lower() + area[1:]})', 'organismo': 'Instituto Nacional de Estadística', 'tabla': 'a medida',
        'contenido': f'colectivo «{area}», columnas {" y ".join(f"«{v}»" for v in variables.values())}, medida «{COLECTIVOS[colectivo][3]}»',
        'indicador': titulo, 'unidad': 'porcentaje', 'unidad_fichero': f'{COLECTIVOS[colectivo][3]} (recuentos; el indicador es derivado)',
        'niveles': INE + cm.PROPIOS, 'anios': [cm.ANIO],
        'referencia': '1 de enero de 2021 (fecha de referencia de los Censos 2021); seccionado a 1 de enero de 2021',
        'consulta': CONSULTA, 'enlace': ENLACE,
        'fichero_origen': 'exportación PC-Axis de la consulta para todas las secciones, distritos y municipios de Almería y para la '
                          'provincia (scripts/atlas-auditoria5/baja_censo_medida.py); las tablas se guardan fuera del repositorio, con '
                          'estas huellas sha256',
        'huellas_sha256': huellas,
        'derivado': f'Porcentaje de «{"», «".join(categorias)}» entre {denominador}. No se calcula con menos de {cm.MINIMO} unidades en el '
                    f'denominador ni si «No consta» pasa del {cm.MAX_SIN_CLASIFICAR} % (umbrales propios).',
        'sin_clasificar_provincia_pct': sin_clasificar,
        'agregados': 'Sección, distrito, municipio y provincia con el valor de la consulta del INE para cada nivel. Ámbitos propios: suma de '
                     'los recuentos de sus municipios y secciones con dato, y porcentaje después de sumar, si esas unidades reúnen al menos '
                     f'el {cm.COBERTURA} % de la población del ámbito (Censo Anual, 2021). Pertenencia: las secciones de 2021 que componen el '
                     'territorio de la unidad (construir/insumos/territorio_anual.json); si alguna cruza su límite, no procede.',
        'redondeo': 'El INE redondea al azar cada celda a un múltiplo de 3 en cada ejecución: la misma consulta repetida da cifras algo '
                    'distintas. Se publica una sola ejecución, archivada con su huella.',
        'suprimidas': f'El INE no da en esta consulta algunas unidades de menos de {UMBRAL_INE} casos, para proteger el secreto estadístico: '
                      'figuran como ocultas.',
        'construido_por': 'scripts/atlas-auditoria5/carga_censo_medida.py; los ámbitos propios, construir/ambitos.py'}
    if k in NOTAS:
        p['nota'] = NOTAS[k]
    return p


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('carpeta')
    ap.add_argument('tabla_66639')
    ap.add_argument('repeticion')
    ap.add_argument('--escribe', action='store_true')
    a = ap.parse_args()
    datos = lambda k: os.path.join(REPO, 'datos', f'{k}.json')

    def carga(ruta):
        with open(ruta, encoding='utf-8') as f:
            return json.load(f)
    man, cpob, comprobaciones = (carga(datos(k)) for k in ('manifiesto', 'cpob', 'comprobaciones'))
    i = cpob['anios'].index(cm.ANIO)
    poblacion = {nv: {c: fila[i][0] for c, fila in cpob['valores'][nv].items() if fila[i][1] == 'dato'} for nv in INE}

    ruta = lambda q, nv: fichero(a.carpeta, q, nv)
    tablas = {(q, nv): lee(ruta(q, nv), q) for q in CONSULTAS for nv in INE}
    huellas = {q: {os.path.basename(ruta(q, nv)): ine.sha256(ruta(q, nv)) for nv in INE} for q in CONSULTAS}
    control = comprueba(tablas, poblacion, censo_anual(a.tabla_66639), {q: tabla_anual(oficial(a.carpeta, q)) for q in OFICIALES})
    filas = {(q, nv): {c: agrupa(q, categorias, fila) for c, fila in ff.items() if c != 'T'} for (q, nv), (categorias, ff) in tablas.items()}

    cambios = variacion(filas, a.repeticion)

    insumo = {'procedencia': {
        'fuente': FUENTE, 'enlace': ENLACE, 'consulta': CONSULTA,
        'nota': 'Recuentos con los que construir/ambitos.py forma los ámbitos propios de datos/censo_med21.json: por consulta, los de cada '
                'indicador, las unidades con el dato conocido y las que el INE no clasifica. El INE redondea al azar cada celda a un múltiplo '
                'de 3 en cada ejecución: repetir la consulta da otras cifras.',
        'sha256_origen': huellas, 'script': 'scripts/atlas-auditoria5/carga_censo_medida.py'},
        'anio': cm.ANIO, 'consultas': {q: {'columnas': [*kk, 'conocidas', 'sin_clasificar'], **{nv: filas[q, nv] for nv in ('municipio', 'seccion')}}
                                       for q, kk in cm.CONSULTAS.items()}}
    T = ag.Territorio(REPO, os.path.join(REPO, 'construir', 'insumos'), altas.casados(man, 'censo'))
    propios, cobertura = cm.ambitos(T, cpob, insumo)

    paquete = {'procedencia': {
        'contenido': 'Paquete de los indicadores de hogares, estado civil, residencia anterior, empleo y características de las viviendas del Censo '
                     'de Población y Viviendas 2021 (INE, consultas a medida). Cada indicador conserva su procedencia completa dentro de '
                     '«indicadores»; el paquete solo reduce el número de ficheros servidos.',
        'tabla': 'a medida', 'indicadores': cm.INDICADORES}, 'indicadores': {}}
    estados, sin_clasificar = {}, {}
    for q, kk in cm.CONSULTAS.items():
        *_, conocidas, sin = filas[q, 'provincia']['04']
        for k in kk:
            sin_clasificar[k] = round(100 * sin / (conocidas + sin), 1)
            V = {}
            for nv in INE:
                V[nv] = {}
                for c in cpob['valores'][nv]:
                    fila = filas[q, nv].get(c)
                    V[nv][c] = [[None, 'sin_dato'] if c not in poblacion[nv] else [None, 'oculto', cm.SUPRIMIDA] if not fila else
                                cm.SIN_COMPARAR if cm.segregado(k, c) else cm.celdas(q, fila)[k]]
            V.update(propios[k])
            doc = {'procedencia': procedencia(k, q, huellas[q], sin_clasificar[k]), 'anios': [cm.ANIO], 'valores': V,
                   'cobertura_agregado': cobertura[k]}
            paquete['indicadores'][k] = doc
            man['ficheros'][k] = {'fuente': 'censo', 'consulta': CONSULTA, 'tabla': 'a medida', 'agregado_propio': [cm.ANIO],
                                  'anios': [cm.ANIO], 'ultimo': cm.ANIO, 'aportado': None, 'paquete': cm.PAQUETE}
            estados[k] = {nv: dict(collections.Counter(f[0][1] for f in V[nv].values())) for nv in V}
    fuente = man['fuentes']['cpv21']
    fuente['fuente'] = f'{FUENTE} (hogares, personas, ocupados y viviendas familiares)'
    fuente['ficheros'] = [*dict.fromkeys([*fuente['ficheros'], *cm.INDICADORES])]
    fuente['consulta'] = sorted({*fuente['consulta'], CONSULTA})
    fuente['pie'] = ('Hogares, residencia y vivienda: INE, Censos de Población y Viviendas 2021, consultas de tablas a medida del 18 y del 22 de '
                     'diciembre de 2026; el INE redondea al azar cada consulta')
    comprobaciones['censo2021_medida'] = {'fuente': FUENTE, 'consulta': CONSULTA, **control,
                                          'variacion': cambios, 'sin_clasificar_provincia_pct': sin_clasificar,
                                          'umbrales_propios': {'denominador': cm.MINIMO, 'sin_clasificar_pct': cm.MAX_SIN_CLASIFICAR},
                                          'estados': estados}
    print(json.dumps(control, ensure_ascii=False, indent=1))
    print(json.dumps(cambios, ensure_ascii=False))
    for k, e in estados.items():
        print(k, {nv: e[nv] for nv in ('seccion', 'distrito', 'municipio', 'comarca', 'barrio', 'eracis')})
    if a.escribe:
        for r, d in ((cm.INSUMO, insumo), (datos(cm.PAQUETE), paquete), (datos('manifiesto'), man), (datos('comprobaciones'), comprobaciones)):
            with open(r, 'w', encoding='utf-8', newline='') as f:
                f.write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))


if __name__ == '__main__':
    main()
