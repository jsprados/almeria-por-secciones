#!/usr/bin/env python3
"""Descarga los seccionados censales del INE (API OGC Features) para Almería, 2014 a 2026, sin simplificar (2014 solo sirve para clasificar 2015).

Cada página cruda se guarda con su URL, fecha y SHA-256 (indice.json). Se queda con CPRO == '04'.
La colección de 2026 es SU.VectorStatisticalUnit. Los crudos no van al repositorio: se citan por su colección y fecha.
Uso: python3 descarga_seccionados.py <carpeta_destino> [años...]
CA del proxy, si hace falta: variable REQUESTS_CA_BUNDLE.
"""
import hashlib, json, os, sys, time
from pathlib import Path
import requests

B = 'https://www.ine.es/geoserver/ogc/features/v1/collections/WMS_INE_SECCIONES_G01:'
BBOX = '-3.20,36.60,-1.55,38.00'
COL = {a: f"Secciones_{a}" for a in range(2014, 2026)}
COL[2026] = 'SU.VectorStatisticalUnit'


def baja(anio, raiz):
    col = COL[anio]; dest = Path(raiz) / str(anio); dest.mkdir(parents=True, exist_ok=True)
    url = f'{B}{col}/items?f=application%2Fgeo%2Bjson&limit=200&bbox={BBOX}'
    feats, idx, n = [], {}, 0
    while url:
        for i in range(6):
            try:
                r = requests.get(url, timeout=300)
                if r.status_code == 200 and r.content[:1] == b'{':
                    break
            except requests.RequestException:
                pass
            time.sleep(2 ** i)
        else:
            raise RuntimeError(f'{anio}: sin respuesta válida de {url}')
        n += 1; nm = f'pagina_{n:03d}.json'; (dest / nm).write_bytes(r.content)
        idx[nm] = {'url': url, 'sha256': hashlib.sha256(r.content).hexdigest(), 'fecha': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
        d = r.json(); feats += d['features']
        url = next((l['href'] for l in d.get('links', []) if l.get('rel') == 'next' and 'json' in l.get('type', '')), None)
        time.sleep(0.3)
    al = [f for f in feats if f['properties'].get('CPRO') == '04']
    (dest / 'indice.json').write_text(json.dumps({'coleccion': col, 'paginas': idx}, indent=1))
    (dest / 'almeria.json').write_text(json.dumps({'type': 'FeatureCollection', 'coleccion': col, 'features': al}))
    return len(feats), len(al)


if __name__ == '__main__':
    raiz = sys.argv[1]; anios = [int(a) for a in sys.argv[2:]] or sorted(COL)
    for a in anios:
        print(a, COL[a], *baja(a, raiz), flush=True)
