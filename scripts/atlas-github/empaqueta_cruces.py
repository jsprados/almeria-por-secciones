#!/usr/bin/env python3
"""Empaqueta los 135 ficheros de cruces por edad y nacionalidad (datos/x*.json) en 27 paquetes, uno por umbral y sexo
(datos/cruce_<umbral><sexo>.json), para que la página quepa en el límite de 512 ficheros del artefacto de Claude.

No cambia ningún valor: cada indicador viaja dentro del paquete tal cual estaba en su fichero, con su procedencia, y el
manifiesto gana la clave «paquete», que js/datos.js ya sabe leer (como los paquetes del Censo 66637-66640 y 70022-70024).
Uso: python3 scripts/atlas-github/empaqueta_cruces.py  (desde la raíz del repositorio; es idempotente)."""
import json, re, os, sys, hashlib
from collections import defaultdict

RAIZ = os.getcwd()
D = os.path.join(RAIZ, 'datos')
PAT = re.compile(r'^x([ru]\d+)([HMT])(a18|a1864|a65|esp|ext)$')
man_p = os.path.join(D, 'manifiesto.json')
man = json.load(open(man_p, encoding='utf-8'))
grupos = defaultdict(list)
for f in man['ficheros']:
    m = PAT.match(f)
    if m:
        grupos[f'cruce_{m.group(1)}{m.group(2)}'].append(f)
if not grupos:
    sys.exit('No hay cruces x*.json en el manifiesto')
huellas = {}
for paq, fs in sorted(grupos.items()):
    fs.sort()
    ind = {}
    for f in fs:
        ruta = os.path.join(D, f + '.json')
        if os.path.exists(ruta):
            ind[f] = json.load(open(ruta, encoding='utf-8'))
        else:  # ya empaquetado en una pasada anterior
            ind[f] = json.load(open(os.path.join(D, paq + '.json'), encoding='utf-8'))['indicadores'][f]
    tabla = sorted({str(v.get('procedencia', {}).get('tabla', '')) for v in ind.values()} - {''})
    P = {'procedencia': {
            'contenido': 'Paquete de los cruces por edad y nacionalidad del Atlas de distribución de renta de los hogares (INE) '
                         'para un umbral y un sexo. Cada indicador conserva su procedencia completa dentro de «indicadores»; '
                         'el paquete solo reduce el número de ficheros servidos.',
            'tabla': ', '.join(tabla), 'indicadores': fs,
            'calculado': 'scripts/atlas-github/empaqueta_cruces.py, 2026-12-15'},
         'indicadores': ind}
    s = json.dumps(P, ensure_ascii=False, separators=(',', ':'))
    open(os.path.join(D, paq + '.json'), 'w', encoding='utf-8').write(s)
    for f in fs:
        man['ficheros'][f]['paquete'] = paq
        ruta = os.path.join(D, f + '.json')
        if os.path.exists(ruta):
            os.remove(ruta)
    huellas[paq] = hashlib.sha256(s.encode()).hexdigest()[:12]
json.dump(man, open(man_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'{sum(map(len, grupos.values()))} indicadores en {len(grupos)} paquetes')
for k, v in huellas.items():
    print(k, len(grupos[k]), v)
