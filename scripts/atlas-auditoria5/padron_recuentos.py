"""Recuentos por sección censal del Padrón continuo del INE, de 2011 a 2022, para construir/padron.py.

La Estadística del Padrón continuo terminó con los datos a 1 de enero de 2022, así que la serie no cambia: los recuentos que
usa la página se guardan en construir/insumos/padron.json y la cadena mensual no vuelve a descargar los sesenta ficheros.

De cada año, cinco tablas de la provincia por sexo y sección:
  0401 edad (grupos quinquenales)                    0405 relación entre el lugar de nacimiento y el de residencia
  0402 nacionalidad (continentes)                    0406 país de nacimiento
  0403 nacionalidad (principales nacionalidades)

Comprueba, y se para si algo no cuadra: que las cinco tablas traen las mismas secciones y son las del seccionado con el que
casa el año (CASADO); que en cada una hombres y mujeres suman ambos sexos, las categorías suman el total y las secciones, la
provincia; que las cinco dan la misma población; que las secciones suman la cifra oficial de población de su municipio (tabla
2857), y que cada recuento del insumo, sumado por municipios, es el que publica el INE en las tablas municipales del Padrón
(33645 edad, 33658 nacionalidad, 33659 país de nacimiento, 33660 relación entre lugar de nacimiento y de residencia).

Uso: python3 padron_recuentos.py CARPETA REPO [--descargar]
CARPETA: un CSV por año y tabla (padron_2011_0401.csv…), 2857.json y un CSV por tabla municipal (33645.csv…). Con --descargar
baja los que falten.
"""
import argparse
import collections
import csv
import datetime
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'construir'))
import altas  # noqa: E402
import ine  # noqa: E402

# Año del dato: (seccionado con el que casa, secciones de ese seccionado que el dato no trae). El Padrón de 2022 ya no lleva tres
# secciones del seccionado de 2022, unidas a una vecina (0401302003, 0401306023 y 0405902001): casa con el de 2023, como el
# Atlas de 2021, salvo la que nació ese año al partirse 0406603001.
CASADO = {**{y: (y, set()) for y in range(2011, 2022)}, 2022: (2023, {'0406603002'})}
URL = 'https://www.ine.es/jaxi/files/_px/es/csv_bdsc/t20/e245/p07/a{anio}/l0/{tabla}.csv_bdsc?nocab=1'
PAGINA = 'https://www.ine.es/dynt3/inebase/index.htm?type=pcaxis&path=/t20/e245/p07/a{anio}&file=pcaxis&L=0'
OFICIAL = '2857'  # población por municipios y sexo, provincia de Almería (Cifras oficiales de población)
URL_MUNICIPAL = 'https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{tabla}.csv?nocab=1'
SEXOS = {'Ambos Sexos': 'T', 'Hombres': 'H', 'Mujeres': 'M'}
# Rótulos que el INE ha escrito de dos maneras
IGUALES = {'Total Africa': 'Total África', 'Rep. Dominicana': 'República Dominicana', 'Total Europa No Comunitaria': 'Total Resto de Europa'}

# tabla: (categoría del total, categorías que la suman)
SUMAN = {
    '0401': ('Total', [f'{a}-{a + 4}' for a in range(0, 100, 5)] + ['100 y más']),
    '0402': ('Total', ['Española', 'Africana', 'Americana', 'Asiática', 'Europea (excepto Española)', 'Resto']),
    '0403': ('Total Población', ['Españoles', 'Total Unión Europea', 'Total Resto de Europa', 'Total África', 'Total América', 'Total Asia',
                                 'Oceanía y Apátridas']),
    '0405': ('Total', ['Misma Comunidad Autónoma. Misma Provincia. Mismo Municipio',
                       'Misma Comunidad Autónoma. Misma Provincia. Distinto Municipio', 'Misma Comunidad Autónoma. Distinta Provincia',
                       'En distinta Comunidad Autónoma', 'Nacidos en el Extranjero']),
    '0406': ('Total Población', ['Nacidos en España', 'Total Unión Europea', 'Total Resto de Europa', 'Total África', 'Total América',
                                 'Total Asia', 'Total Oceanía']),
}
# columna del insumo: (tabla, sexo, categorías que se suman)
COLUMNAS = {
    'hombres': ('0401', 'H', ['Total']),
    'mujeres': ('0401', 'M', ['Total']),
    'de_0_a_14': ('0401', 'T', ['0-4', '5-9', '10-14']),
    'de_65_y_mas': ('0401', 'T', [f'{a}-{a + 4}' for a in range(65, 100, 5)] + ['100 y más']),
    'nac_europa': ('0402', 'T', ['Europea (excepto Española)']),
    'nac_africa': ('0402', 'T', ['Africana']),
    'nac_marruecos': ('0403', 'T', ['Marruecos']),
    'nac_america': ('0402', 'T', ['Americana']),
    'nac_asia': ('0402', 'T', ['Asiática']),
    'nac_resto': ('0402', 'T', ['Resto']),
    'nacido_municipio': ('0405', 'T', SUMAN['0405'][1][:1]),
    'nacido_provincia': ('0405', 'T', SUMAN['0405'][1][1:2]),
    'nacido_comunidad': ('0405', 'T', SUMAN['0405'][1][2:3]),
    'nacido_otra_comunidad': ('0405', 'T', SUMAN['0405'][1][3:4]),
    'hombres_nacidos_fuera': ('0406', 'H', ['Nacidos en el Extranjero']),
    'mujeres_nacidas_fuera': ('0406', 'M', ['Nacidos en el Extranjero']),
    'nacido_europa': ('0406', 'T', ['Total Unión Europea', 'Total Resto de Europa']),
    'nacido_africa': ('0406', 'T', ['Total África']),
    'nacido_marruecos': ('0406', 'T', ['Marruecos']),
    'nacido_america': ('0406', 'T', ['Total América']),
    'nacido_asia': ('0406', 'T', ['Total Asia']),
    'nacido_oceania': ('0406', 'T', ['Total Oceanía']),
}
# el mismo recuento en las tablas del Padrón por municipios: (tabla, sexo, categorías que se suman)
_edades = lambda desde, hasta: [f'De {a} a {a + 4} años' for a in range(desde, hasta, 5)]
MUNICIPALES = {
    'hombres': ('33645', 'H', ['Todas las edades']),
    'mujeres': ('33645', 'M', ['Todas las edades']),
    'de_0_a_14': ('33645', 'T', _edades(0, 15)),
    'de_65_y_mas': ('33645', 'T', _edades(65, 100) + ['100 y más años']),
    'nac_europa': ('33658', 'T', ['Europa (sin España)']),
    'nac_africa': ('33658', 'T', ['De Africa']),
    'nac_marruecos': ('33658', 'T', ['Marruecos']),
    'nac_america': ('33658', 'T', ['De América']),
    'nac_asia': ('33658', 'T', ['De Asia']),
    'nac_resto': ('33658', 'T', ['Oceanía y Apátridas']),
    'nacido_municipio': ('33660', 'T', ['Misma Comunidad Autónoma. Misma Provincia. Mismo Municipio']),
    'nacido_provincia': ('33660', 'T', ['Misma Comunidad Autónoma. Misma Provincia. Distinto Municipio']),
    'nacido_comunidad': ('33660', 'T', ['Misma Comunidad Autónoma. Distinta Provincia']),
    'nacido_otra_comunidad': ('33660', 'T', ['En distinta Comunidad Autónoma']),
    'hombres_nacidos_fuera': ('33659', 'H', ['Extranjera']),
    'mujeres_nacidas_fuera': ('33659', 'M', ['Extranjera']),
    'nacido_europa': ('33659', 'T', ['Europa (sin España)']),
    'nacido_africa': ('33659', 'T', ['África']),
    'nacido_marruecos': ('33659', 'T', ['Marruecos']),
    'nacido_america': ('33659', 'T', ['América']),
    'nacido_asia': ('33659', 'T', ['Asia']),
    'nacido_oceania': ('33659', 'T', ['Oceanía']),
}
TABLAS_MUNICIPALES = sorted({t for t, *_ in MUNICIPALES.values()})


def fichero(anio, tabla):
    return f'padron_{anio}_{tabla}.csv'


def lee(ruta):
    """{(sexo, sección o «04»): {categoría: personas}}."""
    R = collections.defaultdict(dict)
    with open(ruta, encoding='utf-8-sig', newline='') as f:
        filas = csv.reader(f, delimiter=';')
        cabecera = next(filas)
        if cabecera[:2] != ['Sexo', 'Sección'] or len(cabecera) != 4:
            raise ValueError(f'{ruta}: cabecera inesperada {cabecera}')
        for sexo, seccion, categoria, valor in filas:
            codigo = '04' if seccion == 'TOTAL' else seccion
            if codigo != '04' and (len(codigo) != 10 or not codigo.isdigit() or codigo[:2] != '04'):
                raise ValueError(f'{ruta}: sección «{seccion}»')
            r, categoria = R[SEXOS[sexo], codigo], IGUALES.get(categoria, categoria)
            if categoria in r:
                raise ValueError(f'{ruta}: {seccion} repite «{categoria}»')
            r[categoria] = int(valor.replace('.', ''))
    return R


def comprueba(T, esperadas, anio):
    """T: {tabla: lee()} de un año. Devuelve (secciones, número de sumas comprobadas)."""
    secciones, sumas = {c for _, c in T['0401'] if c != '04'}, 0

    def igual(que, a, b):
        nonlocal sumas
        sumas += 1
        if a != b:
            raise ValueError(f'{anio}: {que}: {a} y {b}')

    for t, R in T.items():
        if {c for _, c in R if c != '04'} != esperadas:
            raise ValueError(f'{anio}, tabla {t}: sus secciones no son las del seccionado de {CASADO[anio][0]}')
        total, partes = SUMAN[t]
        for c in ['04', *secciones]:
            igual(f'tabla {t}, {c}, población', R['T', c][total], T['0401']['T', c]['Total'])
            for s in 'THM':
                igual(f'tabla {t}, {c}, categorías ({s})', sum(R[s, c][k] for k in partes), R[s, c][total])
            for k in R['T', c]:
                igual(f'tabla {t}, {c}, sexos en «{k}»', R['H', c][k] + R['M', c][k], R['T', c][k])
        for s in 'THM':
            for k in R[s, '04']:
                igual(f'tabla {t}, secciones en «{k}» ({s})', sum(R[s, c][k] for c in secciones), R[s, '04'][k])
    for c in ['04', *secciones]:
        extranjera = sum(T['0402']['T', c][k] for k in SUMAN['0402'][1][1:])
        igual(f'{c}, nacionalidad extranjera', extranjera, T['0403']['T', c]['Total Extranjeros'])
        igual(f'{c}, nacionalidad africana', T['0402']['T', c]['Africana'], T['0403']['T', c]['Total África'])
        igual(f'{c}, nacidos en el extranjero', T['0405']['T', c]['Nacidos en el Extranjero'], T['0406']['T', c]['Nacidos en el Extranjero'])
    return secciones, sumas


def oficiales(ruta):
    """{(municipio o «04», año): población oficial}, de la tabla 2857."""
    out = {}
    with open(ruta, encoding='utf-8') as f:
        for s in json.load(f):
            M = {m['T3_Variable']: m for m in s['MetaData']}
            if M['Sexo']['Nombre'] == 'Total':
                c = (M.get('Municipios') or M['Provincias'])['Codigo']
                out.update({(c, x['Anyo']): int(x['Valor']) for x in s['Data'] if x.get('Valor') is not None})
    return out


def lee_municipal(ruta):
    """{(sexo, municipio o «04», año, categoría): personas}, de una tabla del Padrón por municipios."""
    R = {}
    with open(ruta, encoding='utf-8-sig', newline='') as f:
        filas = csv.reader(f, delimiter=';')
        cabecera = next(filas)
        if cabecera[:3] != ['Sexo', 'Provincias', 'Municipios'] or cabecera[4:] != ['Periodo', 'Total']:
            raise ValueError(f'{ruta}: cabecera inesperada {cabecera}')
        for sexo, _, municipio, categoria, periodo, valor in filas:
            k = (sexo[0], municipio[:5] or '04', int(periodo[-4:]), categoria)
            if k in R:
                raise ValueError(f'{ruta}: se repite {k}')
            if valor.strip():
                R[k] = int(valor.replace('.', ''))
    return R


def contrasta_municipios(datos, T):
    """Suma de las secciones frente a las tablas municipales, recuento a recuento. datos: {año: {sección: fila de COLUMNAS}}; T:
    {tabla: lee_municipal()}. Devuelve el número de comparaciones; se para con la primera distinta."""
    comparadas = 0
    for y, ss in datos.items():
        sumas = collections.defaultdict(lambda: [0] * len(COLUMNAS))
        for s, fila in ss.items():
            for c in ('04', s[:5]):
                sumas[c] = [a + b for a, b in zip(sumas[c], fila)]
        publicados = {m for _, m, anio, _ in T[TABLAS_MUNICIPALES[0]] if anio == y}
        if publicados != set(sumas):
            raise ValueError(f'{y}: municipios que no están en los dos lados: {sorted(publicados ^ set(sumas))}')
        for c, fila in sumas.items():
            for columna, suma in zip(COLUMNAS, fila):
                t, sexo, categorias = MUNICIPALES[columna]
                publicado = sum(T[t][sexo, c, y, k] for k in categorias)
                comparadas += 1
                if publicado != suma:
                    raise ValueError(f'{y}, {c}, {columna}: las secciones suman {suma} y la tabla {t} da {publicado}')
    return comparadas


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('carpeta')
    ap.add_argument('repo')
    ap.add_argument('--descargar', action='store_true')
    a = ap.parse_args()
    en = lambda n: os.path.join(a.carpeta, n)
    if a.descargar:
        for y in CASADO:
            for t in SUMAN:
                if not os.path.exists(en(fichero(y, t))):
                    ine.baja(URL.format(anio=y, tabla=t), en(fichero(y, t)), lee)
        if not os.path.exists(en(f'{OFICIAL}.json')):
            ine.descargar(OFICIAL, a.carpeta)
        for t in TABLAS_MUNICIPALES:
            if not os.path.exists(en(f'{t}.csv')):
                ine.baja(URL_MUNICIPAL.format(tabla=t), en(f'{t}.csv'), lee_municipal)

    dibujados, oficial = altas.dibujados(a.repo), oficiales(en(f'{OFICIAL}.json'))
    datos, huellas, controles = {}, {}, {}
    for y, (seccionado, sin_dato) in CASADO.items():
        T = {t: lee(en(fichero(y, t))) for t in SUMAN}
        dibujadas = dibujados[seccionado]['seccion']
        secciones, sumas = comprueba(T, dibujadas - sin_dato, y)
        if {c[:7] for c in secciones} != dibujados[seccionado]['distrito']:
            raise ValueError(f'{y}: sus distritos no son los del seccionado de {seccionado}')
        poblacion = collections.Counter()
        for c in secciones:
            poblacion[c[:5]] += T['0401']['T', c]['Total']
            poblacion['04'] += T['0401']['T', c]['Total']
        distintos = {c: (n, oficial.get((c, y))) for c, n in poblacion.items() if oficial.get((c, y)) != n}
        if distintos:
            raise ValueError(f'{y}: la suma de las secciones no es la población oficial: {distintos}')
        datos[y] = {c: [sum(T[t][s, c][k] for k in categorias) for t, s, categorias in COLUMNAS.values()] for c in sorted(secciones)}
        huellas[y] = {t: ine.sha256(en(fichero(y, t))) for t in SUMAN}
        controles[y] = {'seccionado': seccionado, 'casadas': len(secciones), 'en_geometria': len(dibujadas),
                        'ratio': round(100 * len(secciones) / len(dibujadas), 2), 'sin_dato': sorted(sin_dato), 'sumas': sumas,
                        'municipios': len(poblacion) - 1, 'poblacion': poblacion['04']}
        print(y, controles[y])
    comparadas = contrasta_municipios(datos, {t: lee_municipal(en(f'{t}.csv')) for t in TABLAS_MUNICIPALES})
    print('recuentos por municipio iguales a los del INE:', comparadas)
    consulta = max(datetime.datetime.fromtimestamp(os.path.getmtime(en(fichero(y, t))), datetime.timezone.utc).date() for y in CASADO for t in SUMAN)
    doc = {'procedencia': {
        'fuente': 'INE, Estadística del Padrón continuo, resultados por secciones censales', 'pagina': PAGINA, 'enlace': URL,
        'tablas': list(SUMAN), 'consulta': consulta.isoformat(), 'unidad': 'personas a 1 de enero', 'sha256_crudos': huellas,
        'controles': controles,
        'control_municipal': {'poblacion_oficial': OFICIAL, 'tablas': TABLAS_MUNICIPALES, 'recuentos': len(COLUMNAS), 'comparadas': comparadas},
        'script': 'scripts/atlas-auditoria5/padron_recuentos.py'},
        'columnas': list(COLUMNAS), 'secciones': datos}
    with open(os.path.join(a.repo, 'construir', 'insumos', 'padron.json'), 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))


if __name__ == '__main__':
    main()
