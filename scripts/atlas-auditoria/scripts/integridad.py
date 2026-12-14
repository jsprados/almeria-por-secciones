"""Compara dos copias del sitio: todos los valores no textuales de datos/ y geo/ deben ser idénticos. Informa de claves añadidas o quitadas y de cadenas cambiadas.
Uso: python3 -I integridad.py <antes> <después>"""
import json, sys, pathlib
A, B = map(pathlib.Path, sys.argv[1:3])
def hojas(x, p=()):
    if isinstance(x, dict):
        for k, v in x.items(): yield from hojas(v, p + (k,))
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from hojas(v, p + (i,))
    else: yield p, x
num = txt = 0; malos = []; claves = []
fa = sorted(p.relative_to(A) for p in A.rglob('*.json') if p.parts[len(A.parts)] in ('datos', 'geo'))
fb = sorted(p.relative_to(B) for p in B.rglob('*.json') if p.parts[len(B.parts)] in ('datos', 'geo'))
assert fa == fb, 'cambia la lista de ficheros'
for f in fa:
    ha, hb = dict(hojas(json.load(open(A / f)))), dict(hojas(json.load(open(B / f))))
    for k in ha.keys() - hb.keys(): claves.append(f'{f}: falta {k}')
    for k in hb.keys() - ha.keys(): claves.append(f'{f}: nueva {k} = {hb[k]!r}')
    for k in ha.keys() & hb.keys():
        a, b = ha[k], hb[k]
        if isinstance(a, str) and isinstance(b, str):
            txt += a != b
        else:
            num += 1
            if type(a) != type(b) or a != b: malos.append(f'{f}: {k}: {a!r} -> {b!r}')
print(f'ficheros {len(fa)}; valores no textuales comparados {num}; distintos {len(malos)}; cadenas cambiadas {txt}; claves añadidas o quitadas {len(claves)}')
for x in malos[:20] + claves[:20]: print(' ', x)
