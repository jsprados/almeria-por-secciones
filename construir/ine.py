"""Descarga y lectura de las tablas del INE (JSON de jaxiT3).

Los códigos territoriales se tratan siempre como texto. Cada valor se clasifica
en uno de cinco estados a partir del campo Notas: dato, cota_inferior,
cota_superior, oculto o sin_dato. Un oculto no lleva valor; un nulo no es cero.
"""
import datetime
import hashlib
import json
import os
import shutil
import time
import urllib.request

URL = 'https://www.ine.es/jaxiT3/files/t/es/json/{id}.json'
# Con el que se identifica la descarga: nombre/versión y dirección del proyecto.
AGENTE = os.environ.get('ATLAS_AGENTE') or 'almeria-por-secciones/1.0; +https://github.com/jsprados/almeria-por-secciones'
NIVELES_INE = {'Municipios': 'municipio', 'Distritos': 'distrito', 'Secciones': 'seccion', 'Provincias': 'provincia'}


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def pagina(url, agente=AGENTE):
    """Texto HTML de una página."""
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': agente}), timeout=60) as r:
        return r.read().decode('utf-8', 'replace')


def baja(url, destino, completo, agente=AGENTE, intentos=4):
    """Descarga url en destino, con reintentos. completo(ruta) tiene que fallar si el fichero ha llegado a medias.
    Devuelve los datos de la descarga para el registro."""
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    parcial, espera = destino + '.parcial', 2
    for n in range(intentos):
        try:
            peticion = urllib.request.Request(url, headers={'User-Agent': agente})
            with urllib.request.urlopen(peticion, timeout=300) as r, open(parcial, 'wb') as f:
                shutil.copyfileobj(r, f, 1 << 20)
            completo(parcial)
            os.replace(parcial, destino)
            break
        except Exception:
            if n == intentos - 1:
                raise
            time.sleep(espera)
            espera *= 2
    return {'url': url, 'fecha': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'bytes': os.path.getsize(destino), 'sha256': sha256(destino)}


def _json_completo(ruta):
    with open(ruta, encoding='utf-8') as f:
        json.load(f)


def descargar(tabla, carpeta):
    """Descarga la tabla a carpeta/<tabla>.json. Devuelve la entrada del registro."""
    return {'tabla': tabla, **baja(URL.format(id=tabla), os.path.join(carpeta, f'{tabla}.json'), _json_completo)}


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
