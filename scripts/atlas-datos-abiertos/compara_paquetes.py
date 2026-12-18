#!/usr/bin/env python3
"""Almería por secciones · fase P06: compara dos copias de datos-abiertos/ (la del repositorio y una regenerada).

Los .csv.gz se comparan descomprimidos y, en datapackage.json, se ignoran la huella y el tamaño de los .gz:
dos versiones de zlib pueden comprimir el mismo texto con bytes distintos. El resto, byte a byte.
Uso: python3 scripts/atlas-datos-abiertos/compara_paquetes.py <antes> <despues>; sale con 1 si difieren.
"""
import gzip, json, os, sys

a, b = sys.argv[1], sys.argv[2]
lista = lambda r: sorted(os.path.relpath(os.path.join(d, f), r) for d, _, fs in os.walk(r) for f in fs)
la, lb = lista(a), lista(b)
dif = [f'solo en {a}: {x}' for x in sorted(set(la) - set(lb))] + [f'solo en {b}: {x}' for x in sorted(set(lb) - set(la))]


def contenido(r, x):
    p = os.path.join(r, x)
    if x.endswith('.gz'):
        return gzip.open(p, 'rb').read()
    if x == 'datapackage.json':
        d = json.load(open(p, encoding='utf-8'))
        for res in d['resources']:
            if res['path'].endswith('.gz'):
                res.pop('hash', None); res.pop('bytes', None)
        return json.dumps(d, sort_keys=True).encode()
    return open(p, 'rb').read()


for x in sorted(set(la) & set(lb)):
    if contenido(a, x) != contenido(b, x):
        dif.append(f'distinto: {x}')
print('\n'.join(dif) if dif else f'{len(la)} ficheros iguales')
sys.exit(1 if dif else 0)
