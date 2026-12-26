"""Lectura de los seccionados censales anuales del INE (https://www.ine.es/prodyser/cartografia/seccionado_<año>.zip).
Cada zip trae un shapefile nacional en ETRS89 / UTM 30N. Aquí solo se leen las secciones de la provincia de Almería,
sin los polígonos de distrito (CSEC «000»), que repiten el contorno de sus secciones.
Mención obligada: «Seccionado cedido por el Instituto Nacional de Estadística».
Necesita pyshp, shapely y pyproj."""
import io
import os
import zipfile

import numpy
import pyproj
import shapefile
import shapely
from shapely.geometry import shape
from shapely.ops import unary_union

URL = 'https://www.ine.es/prodyser/cartografia/seccionado_{anio}.zip'
A_3035 = pyproj.Transformer.from_crs(25830, 3035, always_xy=True)
A_4326 = pyproj.Transformer.from_crs(25830, 4326, always_xy=True)


def secciones(carpeta, anio, provincia='04'):
    """{código de sección: (polígono en EPSG:25830, nombre del municipio)}."""
    z = zipfile.ZipFile(os.path.join(carpeta, f'seccionado_{anio}.zip'))
    base = next(n[:-4] for n in z.namelist() if n.lower().endswith('.shp'))
    parte = lambda ext: io.BytesIO(next(z.read(n) for n in z.namelist() if n.lower() == (base + ext).lower()))
    # El .dbf va en UTF-8; algunos .cpg lo declaran mal.
    r = shapefile.Reader(shp=parte('.shp'), shx=parte('.shx'), dbf=parte('.dbf'), encoding='utf-8', encodingErrors='replace')
    out = {}
    for i, rec in enumerate(r.iterRecords(fields=['CUSEC', 'CPRO', 'CSEC', 'NMUN'])):
        if rec['CPRO'] != provincia or rec['CSEC'] == '000':
            continue
        c = rec['CUSEC']
        if len(c) != 10 or c in out:
            raise ValueError(f'{anio}: código de sección raro o repetido: {c}')
        g = shape(r.shape(i).__geo_interface__)
        out[c] = (g if g.is_valid else shapely.make_valid(g), rec['NMUN'])
    if not out:
        raise ValueError(f'{anio}: ninguna sección de la provincia {provincia}')
    return out


def corregida(cartografia, por_anio):
    """Polígonos {código: polígono} de una cartografía de construir/insumos/contornos_corregidos.json: los de su seccionado, con los
    de otro año en los códigos que cambian. por_anio: {seccionado: {código: polígono}}, con todos los años que cita."""
    G = {c: g for c, g in por_anio[cartografia['seccionado']].items() if c not in cartografia['quita']}
    for c, x in cartografia['cambia'].items():
        G[c] = unary_union([por_anio[x['de']][d] for d in x.get('une', [c])])
    return G


def proyecta(g, transformador):
    """El polígono con sus vértices en el sistema de destino."""
    return shapely.transform(g, lambda xy: numpy.column_stack(transformador.transform(xy[:, 0], xy[:, 1])))


def km2(g):
    """Superficie en km² en la proyección equivalente EPSG:3035."""
    return proyecta(g, A_3035).area / 1e6
