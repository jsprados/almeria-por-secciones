"""Descarga un seccionado de la API OGC Features del INE para Almería (bbox + filtro CPRO=04), guardando cada página cruda con SHA-256."""
import hashlib, json, sys, time, requests
from pathlib import Path
BUNDLE = '/tmp/fnmt/bundle.pem'  # sistema + proxy + intermedio FNMT «AC Componentes Informáticos» verificado contra la raíz
B = 'https://www.ine.es/geoserver/ogc/features/v1/collections/WMS_INE_SECCIONES_G01:'
BBOX = '-3.20,36.60,-1.55,38.00'
def baja(col, dest):
    dest = Path(dest); dest.mkdir(parents=True, exist_ok=True)
    url = f'{B}{col}/items?f=application%2Fgeo%2Bjson&limit=200&bbox={BBOX}'
    feats, idx, n = [], {}, 0
    while url:
        for i in range(5):
            r = requests.get(url, verify=BUNDLE, timeout=300)
            if r.status_code == 200 and r.content[:1] == b'{': break
            time.sleep(2 ** i)
        else: raise RuntimeError(f'{r.status_code} {url}')
        n += 1; nm = f'pagina_{n:03d}.json'; (dest / nm).write_bytes(r.content)
        idx[nm] = {'url': url, 'sha256': hashlib.sha256(r.content).hexdigest(), 'fecha': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
        d = r.json(); feats += d['features']
        url = next((l['href'] for l in d.get('links', []) if l.get('rel') == 'next' and 'json' in l.get('type', '')), None)
        time.sleep(0.3)
    al = [f for f in feats if f['properties'].get('CPRO') == '04']
    (dest / 'indice.json').write_text(json.dumps(idx, indent=1))
    (dest / 'almeria.json').write_text(json.dumps({'type': 'FeatureCollection', 'features': al}))
    return len(feats), len(al)
if __name__ == '__main__':
    print(baja(sys.argv[1], sys.argv[2]))
