"""Descarga y lectura de las tablas del INE (JSON de jaxiT3).

Los códigos territoriales se tratan siempre como texto. Cada valor se clasifica
en uno de cinco estados a partir del campo Notas: dato, cota_inferior,
cota_superior, oculto o sin_dato. Un oculto no lleva valor; un nulo no es cero.
"""
import datetime
import hashlib
import json
import os
import time
import urllib.request

URL = 'https://www.ine.es/jaxiT3/files/t/es/json/{id}.json'
NIVELES_INE = {'Municipios': 'municipio', 'Distritos': 'distrito', 'Secciones': 'seccion', 'Provincias': 'provincia'}


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def descargar(tabla, carpeta, intentos=4):
    """Descarga la tabla a carpeta/<tabla>.json. Devuelve la entrada del registro."""
    os.makedirs(carpeta, exist_ok=True)
    url = URL.format(id=tabla)
    destino = os.path.join(carpeta, f'{tabla}.json')
    tmp = destino + '.parcial'
    espera = 2
    for n in range(intentos):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'almeria-por-secciones/construir'})
            with urllib.request.urlopen(req, timeout=300) as r, open(tmp, 'wb') as f:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
            json.load(open(tmp, encoding='utf-8'))  # el fichero tiene que ser JSON completo
            os.replace(tmp, destino)
            break
        except Exception:
            if n == intentos - 1:
                raise
            time.sleep(espera)
            espera *= 2
    return {'tabla': tabla, 'url': url,
            'fecha': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'bytes': os.path.getsize(destino), 'sha256': sha256(destino)}


def estado(x):
    notas = ' '.join(t.get('texto', '') for t in (x.get('Notas') or []))
    if 'cota inferior' in notas:
        return 'cota_inferior'
    if 'cota superior' in notas:
        return 'cota_superior'
    if 'Se oculta' in notas or 'secreto' in notas:
        return 'oculto'
    if x.get('Valor') is None:
        return 'sin_dato'
    return 'dato'


def leer(ruta, solo_provincia=None):
    """Lista de series: (nivel, código, dimensiones, unidad, {año: [valor, estado]}).
    solo_provincia: en las tablas nacionales del Atlas, código de la provincia que se
    conserva (las series de España y de las comunidades se descartan)."""
    series = []
    for s in json.load(open(ruta, encoding='utf-8')):
        md = s['MetaData']
        terr = [m for m in md if m['T3_Variable'] in NIVELES_INE]
        if solo_provincia is not None:
            if not (len(terr) == 1 and terr[0]['T3_Variable'] == 'Provincias' and str(terr[0]['Codigo']) == solo_provincia):
                continue
        elif len(terr) != 1 or terr[0]['T3_Variable'] == 'Provincias':
            raise ValueError(f'{ruta}: serie {s.get("COD")} sin nivel territorial único')
        t = terr[0]
        dims = {m['T3_Variable']: m['Nombre'] for m in md if m['T3_Variable'] not in NIVELES_INE and m['T3_Variable'] != 'Total Nacional'}
        fila = {}
        for x in s['Data']:
            e = estado(x)
            fila[x['Anyo']] = [None if e == 'oculto' else x.get('Valor'), e]
        series.append((NIVELES_INE[t['T3_Variable']], str(t['Codigo']), dims, s.get('T3_Unidad'), fila))
    return series
