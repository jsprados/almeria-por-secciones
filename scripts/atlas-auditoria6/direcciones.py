"""Direcciones con coordenadas de la provincia, con las que prueba_portales.py sitúa en el mapa los portales del callejero del INE.

Fuente: Overture Maps Foundation, tema «addresses» de la publicación PUBLICACION. Las de España salen de OpenAddresses, conjunto
es/countrywide (CC BY 4.0). Se leen por rangos los grupos de filas que tocan el rectángulo de la provincia, unos 70 MB de 28 GB.

Escribe un CSV comprimido con código INE del municipio, vía, número y coordenadas en ETRS89 / UTM 30N. No se sube al repositorio.
Uso: python3 direcciones.py REPO direcciones_04.csv.gz   (con pyarrow, pyproj, requests y shapely; unos dos minutos)"""
import csv
import gzip
import io
import json
import os
import re
import struct
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor

import pyarrow.parquet as pq
import requests
import shapely
from pyproj import Transformer

PUBLICACION = '2026-12-16.0'
CUBO = 'https://overturemaps-us-west-2.s3.amazonaws.com/'
RECTANGULO = (-3.17, 36.65, -1.60, 37.95)  # oeste, sur, este, norte
ORIGEN = 'es/countrywide'
COLUMNAS = ['geometry', 'street', 'number', 'address_levels', 'bbox', 'sources']
sesion = requests.Session()
sesion.mount('https://', requests.adapters.HTTPAdapter(pool_maxsize=16, max_retries=4))


class PorRangos(io.RawIOBase):
    """Un fichero remoto que solo pide los trozos que se leen; los que se cargan antes no se vuelven a pedir."""

    def __init__(self, clave, largo):
        self.clave, self.largo, self.p, self.trozos = clave, largo, 0, []

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.p

    def seek(self, x, desde=0):
        self.p = x + (0, self.p, self.largo)[desde]
        return self.p

    def pide(self, a, b):
        r = sesion.get(CUBO + self.clave, headers={'Range': f'bytes={a}-{b - 1}'}, timeout=60)
        r.raise_for_status()
        return r.content

    def carga(self, a, b):
        self.trozos.append((a, b, self.pide(a, b)))

    def read(self, n=-1):
        a = self.p
        b = self.largo if n < 0 else min(a + n, self.largo)
        self.p = b
        return next((d[a - x:b - x] for x, y, d in self.trozos if x <= a and b <= y), None) or (self.pide(a, b) if b > a else b'')


def grupos_de_filas(fichero):
    """[(clave, largo, grupo de filas)] de un fichero que tocan el rectángulo, por las estadísticas de su pie."""
    clave, largo = fichero
    f = PorRangos(clave, largo)
    f.carga(largo - 65536, largo)
    pie = struct.unpack('<I', f.trozos[0][2][-8:-4])[0]
    if pie + 8 > 65536:
        f.carga(largo - pie - 8, largo)
    m = pq.read_metadata(f)
    col = {m.schema.column(i).path: i for i in range(m.num_columns)}
    o, s, e, n = RECTANGULO
    out = []
    for g in range(m.num_row_groups):
        x = lambda c: m.row_group(g).column(col['bbox.' + c]).statistics
        if x('xmin').min <= e and x('xmax').max >= o and x('ymin').min <= n and x('ymax').max >= s:
            out.append((clave, largo, g))
    return out


def filas(grupo):
    clave, largo, g = grupo
    f = PorRangos(clave, largo)
    m = pq.ParquetFile(f, pre_buffer=False)
    cols = [c for c in (m.metadata.row_group(g).column(i) for i in range(m.metadata.num_columns)) if c.path_in_schema.split('.')[0] in COLUMNAS]
    inicio = lambda c: min(x for x in (c.dictionary_page_offset, c.data_page_offset) if x)
    f.carga(min(map(inicio, cols)), max(inicio(c) + c.total_compressed_size for c in cols))
    o, s, e, n = RECTANGULO
    return [r for r in m.read_row_group(g, columns=COLUMNAS).to_pylist()
            if r['bbox']['xmin'] <= e and r['bbox']['xmax'] >= o and r['bbox']['ymin'] <= n and r['bbox']['ymax'] >= s]


def clave_municipio(nombre):
    """Nombre sin acentos, artículos ni orden: «Ejido (El)» y «El Ejido» son el mismo."""
    s = ''.join(c for c in unicodedata.normalize('NFD', nombre.upper()) if unicodedata.category(c) != 'Mn')
    return ' '.join(sorted(w for w in re.sub(r'[^A-Z ]', ' ', s).split() if w not in ('EL', 'LA', 'LOS', 'LAS')))


def main():
    repo, salida = sys.argv[1:]
    with open(os.path.join(repo, 'datos', 'unidades.json'), encoding='utf-8') as f:
        municipios = {clave_municipio(u['n']): c for c, u in json.load(f)['unidades'].items() if u['l'] == 'municipio'}
    r = sesion.get(CUBO, params={'list-type': 2, 'prefix': f'release/{PUBLICACION}/theme=addresses/type=address/'}, timeout=60)
    r.raise_for_status()
    ficheros = [(k, int(n)) for k, n in re.findall(r'<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>', r.text, re.S)]
    if not ficheros or '<IsTruncated>true' in r.text:
        raise ValueError(f'la publicación {PUBLICACION} ya no está o su lista no cabe en una respuesta: {len(ficheros)} ficheros')
    with ThreadPoolExecutor(16) as ex:
        grupos = [g for x in ex.map(grupos_de_filas, ficheros) for g in x]
    with ThreadPoolExecutor(6) as ex:
        todas = [r for x in ex.map(filas, grupos) for r in x if r['sources'][0]['dataset'] == ORIGEN]
    xy = shapely.get_coordinates(shapely.from_wkb([r['geometry'] for r in todas]))
    x, y = Transformer.from_crs(4326, 25830, always_xy=True).transform(xy[:, 0], xy[:, 1])
    lineas, fuera = [], 0
    for r, a, b in zip(todas, x, y):
        m = municipios.get(clave_municipio(r['address_levels'][-1]['value'] or '')) if r['address_levels'] else None
        n = re.match(r'\d+', r['number'] or '')
        fuera += m is None
        if m and n and r['street']:
            lineas.append((m, r['street'], int(n[0]), round(a, 1), round(b, 1)))
    with gzip.open(salida, 'wt', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('municipio', 'via', 'numero', 'x', 'y'))
        w.writerows(sorted(lineas))
    print(f'{len(todas)} direcciones en el rectángulo, {fuera} de municipios de otras provincias; {len(lineas)} con vía y número en {len({q[0] for q in lineas})} municipios')


if __name__ == '__main__':
    main()
