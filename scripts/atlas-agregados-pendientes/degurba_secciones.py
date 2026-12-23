#!/usr/bin/env python3
"""Escribe construir/insumos/degurba_2024.json: la población de cada sección de 2024 por tipo de celda del grado de urbanización.
La usa construir/urbanizacion.py para clasificar los ámbitos que reúnen secciones.

Parte de dos capas del servicio WFS del IECA, con las mismas 9.132 celdas de 250 m en Almería: el tipo de celda
(degurbagrid:degurba250, campo tipo_n2) y su población (gridpob:gridpob_250, campo pob_tot). La población de cada celda se
reparte entre las secciones por la superficie de la celda que cae en cada una, con los contornos de geo/ (los de INE,
Secciones_2024, simplificados), que son los que se usaron para clasificar las secciones el 14-12-2026.

Se para si no reproduce lo publicado: las dos clases y los tres porcentajes de las 462 secciones y, sumando secciones, las dos
clases que el IECA publica para los 103 municipios.

Uso: python3 degurba_secciones.py CARPETA REPOSITORIO [--descargar]
Necesita numpy, shapely y pyproj."""
import argparse
import collections
import datetime
import hashlib
import json
import os
import sys
import urllib.parse
import urllib.request

import numpy
import pyproj
import shapely
from shapely.geometry import shape

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'construir'))
import ine  # noqa: E402
import urbanizacion  # noqa: E402

WFS = 'https://www.juntadeandalucia.es/institutodeestadisticaycartografia/geoserver-ieca/{}/wfs'
CAPAS = {'degurbagrid:degurba250': 'degurba250_04.json', 'gridpob:gridpob_250': 'gridpob_250_04.json'}
A_25830 = pyproj.Transformer.from_crs(4326, 25830, always_xy=True)
SECCIONADO = '2024'


def descarga(carpeta):
    for capa, fichero in CAPAS.items():
        filtros = {'service': 'WFS', 'version': '2.0.0', 'request': 'GetFeature', 'typeNames': capa, 'outputFormat': 'application/json',
                   'cql_filter': "cmun LIKE '04%'"}
        url = WFS.format(capa.split(':')[0]) + '?' + urllib.parse.urlencode(filtros)
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': ine.AGENTE}), timeout=180) as r:
            cuerpo = r.read()
        with open(os.path.join(carpeta, fichero), 'wb') as f:
            f.write(cuerpo)


def celdas(carpeta):
    """([polígono], [tipo], [población]) de las celdas, unidas una a una por su identificador."""
    tipos, poblacion = (json.load(open(os.path.join(carpeta, f), encoding='utf-8'))['features'] for f in CAPAS.values())
    pob = {f['properties']['grd_floaid']: f['properties']['pob_tot'] or 0 for f in poblacion}
    if len(pob) != len(poblacion) or {f['properties']['grd_floaid'] for f in tipos} != set(pob):
        raise SystemExit('las dos capas no tienen las mismas celdas')
    return ([shape(f['geometry']) for f in tipos], [f['properties']['tipo_n2'] for f in tipos],
            [pob[f['properties']['grd_floaid']] for f in tipos])


def reparte(repo, poligonos, tipos, poblacion):
    """{sección: [población por tipo de celda]}."""
    with open(os.path.join(repo, 'geo', 'seccion_anual.json'), encoding='utf-8') as f:
        geo = json.load(f)
    aplana = lambda xy: numpy.column_stack(A_25830.transform(xy[:, 0], xy[:, 1]))
    secciones = {}
    for i in geo['anios'][SECCIONADO]['f']:
        g = shapely.transform(shape(geo['features'][i]['geometry']), aplana)
        secciones[geo['features'][i]['properties']['c']] = g if g.is_valid else shapely.make_valid(g)
    codigos = sorted(secciones)
    celda, seccion = shapely.STRtree([secciones[c] for c in codigos]).query(poligonos, predicate='intersects')
    comun = shapely.area(shapely.intersection(numpy.array(poligonos)[celda], numpy.array([secciones[codigos[i]] for i in seccion])))
    entera = shapely.area(poligonos)
    out = {c: [0.0] * len(urbanizacion.TIPOS) for c in codigos}
    for i, j, a in zip(celda, seccion, comun):
        out[codigos[j]][urbanizacion.TIPOS.index(tipos[i])] += poblacion[i] * float(a) / float(entera[i])
    return out


def comprueba(repo, n):
    """Se para si las secciones o los municipios no salen como están publicados. Devuelve los recuentos."""
    lee = lambda k: json.load(open(os.path.join(repo, 'datos', k + '.json'), encoding='utf-8'))['valores']
    for k in urbanizacion.PROPIOS:
        mal = [c for c, fila in lee(k)['seccion'].items() if urbanizacion.CALCULO[k](n[c]) != fila[0][0]]
        if mal:
            raise SystemExit(f'{k}: {len(mal)} secciones no salen como están publicadas ({", ".join(mal[:5])})')
    municipio = collections.defaultdict(lambda: [0.0] * len(urbanizacion.TIPOS))
    for c, x in n.items():
        municipio[c[:5]] = [a + b for a, b in zip(municipio[c[:5]], x)]
    for k, oficial in urbanizacion.OFICIAL.items():
        publicado = lee(oficial)['municipio']
        dif = {c: (urbanizacion.CALCULO[k](municipio[c]), urbanizacion.del_ieca(k, fila[-1][0])) for c, fila in publicado.items()}
        if k in urbanizacion.CLASES:
            mal = [c for c, (a, b) in dif.items() if a != b]
            if mal:
                raise SystemExit(f'{k}: {len(mal)} municipios no salen como los publica el IECA ({", ".join(mal[:5])})')
            print(f'{k}: {len(publicado)} de {len(publicado)} municipios con la clase que publica el IECA')
        else:
            puntos = sorted(abs(a - b) for a, b in dif.values())
            print(f'{k}: diferencia con el IECA en los municipios, mediana {puntos[len(puntos) // 2]:.2f} y máxima {puntos[-1]:.2f} puntos')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('carpeta')
    ap.add_argument('repo')
    ap.add_argument('--descargar', action='store_true')
    a = ap.parse_args()
    if a.descargar:
        descarga(a.carpeta)
    poligonos, tipos, poblacion = celdas(a.carpeta)
    n = {c: [round(x, 2) for x in fila] for c, fila in reparte(a.repo, poligonos, tipos, poblacion).items()}
    comprueba(a.repo, n)
    asignada = sum(map(sum, n.values()))
    print(f'{len(poligonos)} celdas, {sum(poblacion)} habitantes, {asignada:.0f} dentro de alguna sección, {len(n)} secciones')
    doc = {'procedencia': {
        'fuente': 'IECA, malla del grado de urbanización (DEGURBA) y malla de población de 250 m, servicio WFS; contornos: INE, Secciones_2024',
        'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística', 'licencia': 'CC BY 4.0',
        'capas': {c: WFS.format(c.split(':')[0]) for c in CAPAS}, 'filtro': "cmun LIKE '04%'",
        'consulta': datetime.date.today().isoformat(),
        'sha256_crudos': {c: hashlib.sha256(open(os.path.join(a.carpeta, f), 'rb').read()).hexdigest() for c, f in CAPAS.items()},
        'metodo': 'La población de cada celda se reparte entre las secciones por la proporción de su superficie que cae en cada una (EPSG:25830).',
        'celdas': len(poligonos), 'poblacion_malla': sum(poblacion), 'poblacion_asignada': round(asignada),
        'script': 'scripts/atlas-agregados-pendientes/degurba_secciones.py'},
        'anio': int(SECCIONADO), 'tipos': urbanizacion.TIPOS, 'seccion': n}
    with open(os.path.join(a.repo, 'construir', 'insumos', 'degurba_2024.json'), 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))


if __name__ == '__main__':
    main()
