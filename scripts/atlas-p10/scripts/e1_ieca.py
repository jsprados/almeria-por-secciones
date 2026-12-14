#!/usr/bin/env python3
"""P10 · e1_ieca.py: lectura de las dos exportaciones del IECA (generales 2016 y noviembre de 2019, Almería).

Uso: python3 -I e1_ieca.py <dir_fuentes_ieca> <alias_municipios.json> <salida.json>

- Separador «;», coma decimal, cola de líneas en blanco: se descartan (solo si están al final; una línea en blanco
  intermedia detiene el script).
- Columnas «Diferencia» y «Diferencia (%)»: derivadas del IECA, se ignoran.
- Fichero de fuerzas políticas: la primera fila «2016;Resto» de cada unidad pertenece a 2019 (va tras el bloque de 2019).
  Se reetiqueta como 2019 solo si con ello cuadra «Votos a candidaturas» de 2019 en esa unidad, y se deja constancia.
- Códigos INE: municipio por tabla de alias exacta; distrito y sección por patrón del nombre.
- El fichero no trae censo ni votantes: votantes = candidaturas + blancos + nulos; censo = votantes + abstenciones.
Cualquier descuadre detiene el script con la unidad que falla. No se ajusta ninguna cifra.
"""
import json, re, sys
from collections import OrderedDict, Counter
from pathlib import Path

d, alias_f, out_f = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
F_RES, F_FUE = d / 'ieca_export_1.txt', d / 'ieca_export_2.txt'
ALIAS = {}
for c, x in json.loads(alias_f.read_text(encoding='utf-8'))['municipios'].items():
    for a in x['alias']:
        ALIAS[a] = c

def parar(msg):
    sys.exit('PARADA: ' + msg)

def leer(p):
    L = p.read_text(encoding='utf-8').split('\n')
    ult = max(i for i, l in enumerate(L) if l.strip())
    if any(not l.strip() for l in L[:ult]):
        parar(f'{p.name}: línea en blanco antes del final')
    cola = len(L) - 1 - ult
    filas = [l.split(';') for l in L[1:ult + 1]]
    if any(len(r) != 6 or r[5] != '' for r in filas):
        parar(f'{p.name}: fila con número de campos distinto de 6')
    return L[0].split(';'), filas, {'lineas': len(L), 'en_blanco_cola': cola, 'pct_blanco': round(100 * cola / len(L), 1), 'filas_datos': len(filas)}

def entero(s, ctx):
    if not re.fullmatch(r'-?\d+', s):
        parar(f'{ctx}: valor no entero {s!r}')
    return int(s)

hr, R, info_r = leer(F_RES)
hf, Fz, info_f = leer(F_FUE)
if hr[:5] != ['Seccionado comparativo', 'Censo electoral', 'Anual', 'Medida', 'Valor']: parar(f'cabecera inesperada {hr}')
if hf[:5] != ['Seccionado comparativo', 'Anual', 'Fuerza política', 'Medida', 'Valor']: parar(f'cabecera inesperada {hf}')
if {r[3] for r in R} | {r[3] for r in Fz} != {'Número de personas'}: parar('medida distinta de «Número de personas»')

# ---------- unidades y códigos
def codigo(nombre, pos):
    if pos == 0:
        if nombre != 'Almería': parar(f'la primera unidad no es la provincia: {nombre!r}')
        return 'provincia', '04', None
    m = re.fullmatch(r'Sección (\d{3}) del  distrito (\d{2}) de (.+)', nombre)
    if m:
        mu = ALIAS.get(m.group(3)) or parar(f'municipio sin alias: {m.group(3)!r}')
        return 'seccion', mu + m.group(2) + m.group(1), None
    m = re.fullmatch(r'Distrito (\d{2}) de (.+)', nombre)
    if m:
        mu = ALIAS.get(m.group(2)) or parar(f'municipio sin alias: {m.group(2)!r}')
        return 'distrito', mu + m.group(1), None
    m = re.fullmatch(r'Sección comparativa (\d{3}) de (.+)', nombre)
    if m:
        mu = ALIAS.get(m.group(2)) or parar(f'municipio sin alias: {m.group(2)!r}')
        return 'seccion_comparativa', 'SC' + m.group(1), mu
    m = re.fullmatch(r'Distrito comparativo  de (.+)', nombre)
    if m:
        mu = ALIAS.get(m.group(1)) or parar(f'municipio sin alias: {m.group(1)!r}')
        return 'distrito_comparativo', 'DC' + mu, mu
    mu = ALIAS.get(nombre) or parar(f'nombre sin patrón ni alias: {nombre!r}')
    return 'municipio', mu, None

orden_r = list(OrderedDict.fromkeys(r[0] for r in R))
orden_f = list(OrderedDict.fromkeys(r[0] for r in Fz))
if orden_r != orden_f: parar('las unidades no están en el mismo orden en los dos ficheros')
UNI = OrderedDict()
for i, n in enumerate(orden_r):
    lv, c, mu = codigo(n, i)
    if c in {x['c'] for x in UNI.values()}: parar(f'código repetido {c} ({n})')
    UNI[n] = {'c': c, 'l': lv, 'n': n, 'm': mu}
cnt = Counter(x['l'] for x in UNI.values())

# ---------- resultados generales
ANIOS = ['2016', '2019']
MED = {'Votos a candidaturas': 'candidaturas', 'Votos en blanco': 'blancos', 'Votos nulos': 'nulos', 'Abstenciones': 'abstenciones'}
RES = {a: {} for a in ANIOS}
for n, med, an, _, v, _ in R:
    if an not in ANIOS: continue        # Diferencia y Diferencia (%): derivadas, se ignoran
    k = MED.get(med) or parar(f'medida desconocida {med!r}')
    x = RES[an].setdefault(UNI[n]['c'], {})
    if k in x: parar(f'{n} {an} {med}: repetido')
    x[k] = entero(v, f'{n} {an} {med}')
for a in ANIOS:
    for c, x in RES[a].items():
        if set(x) != set(MED.values()): parar(f'{c} {a}: faltan medidas {set(MED.values()) - set(x)}')
        x['votantes'] = x['candidaturas'] + x['blancos'] + x['nulos']
        x['censo'] = x['votantes'] + x['abstenciones']

# ---------- fuerzas políticas, con la corrección de «Resto»
FUE = {a: {} for a in ANIOS}
correcciones = []
por_uni = OrderedDict()
for r in Fz:
    por_uni.setdefault(r[0], []).append(r)
for n, filas in por_uni.items():
    c = UNI[n]['c']
    seq = [(r[1], r[2]) for r in filas]
    # patrón esperado: bloque 2019 (sin Resto), «2016;Resto» huérfano, bloque 2016 terminado en Resto
    i19 = [i for i, (a, _) in enumerate(seq) if a == '2019']
    j = i19[-1] + 1
    if seq[j] != ('2016', 'Resto'): parar(f'{n}: tras el bloque de 2019 no viene «2016;Resto»: {seq[j]}')
    if any(a == '2019' and p == 'Resto' for a, p in seq): parar(f'{n}: ya hay un Resto de 2019')
    s19 = sum(entero(filas[i][4], n) for i in i19) + entero(filas[j][4], n)
    if s19 != RES['2019'][c]['candidaturas']:
        parar(f'{n}: con el Resto reetiquetado, 2019 suma {s19} y «Votos a candidaturas» es {RES["2019"][c]["candidaturas"]}')
    for i, r in enumerate(filas):
        a = '2019' if i == j else r[1]
        x = FUE[a].setdefault(c, OrderedDict())
        if r[2] in x: parar(f'{n} {a} {r[2]}: repetido')
        x[r[2]] = entero(r[4], n)
    correcciones.append(c)
for a in ANIOS:
    for c, x in FUE[a].items():
        if sum(x.values()) != RES[a][c]['candidaturas']:
            parar(f'{c} {a}: las fuerzas suman {sum(x.values())} y «Votos a candidaturas» es {RES[a][c]["candidaturas"]}')

# ---------- jerarquía: secciones -> distrito, distritos -> municipio, municipios -> provincia, en cada campo
def campos(a, c):
    return {**{k: RES[a][c][k] for k in ('censo', 'votantes', 'nulos', 'blancos', 'candidaturas', 'abstenciones')},
            **{'v:' + p: v for p, v in FUE[a][c].items()}}

def suma(a, cs):
    t = Counter()
    for c in cs: t.update(campos(a, c))
    return dict(t)

U = list(UNI.values())
secs = [u for u in U if u['l'] == 'seccion']; dist = [u for u in U if u['l'] == 'distrito']; mun = [u for u in U if u['l'] == 'municipio']
scmp = [u for u in U if u['l'] == 'seccion_comparativa']; dcmp = [u for u in U if u['l'] == 'distrito_comparativo']
desc, ctrl = [], {}
for a in ANIOS:
    n_ok = 0
    for D in dist:
        hijos = [s['c'] for s in secs if s['c'][:7] == D['c']]
        if not hijos: desc.append((a, 'distrito sin secciones', D['c'])); continue
        s, v = suma(a, hijos), campos(a, D['c'])
        if s != v: desc.append((a, 'distrito', D['c'], {k: (s.get(k), v.get(k)) for k in v if s.get(k) != v.get(k)}))
        else: n_ok += 1
    for D in dcmp:
        hijos = [s['c'] for s in scmp if s['m'] == D['m']]
        s, v = suma(a, hijos), campos(a, D['c'])
        if s != v: desc.append((a, 'distrito comparativo', D['c'], {k: (s.get(k), v.get(k)) for k in v if s.get(k) != v.get(k)}))
    for M in mun:
        hijos = [x['c'] for x in dist if x['c'][:5] == M['c']] + [x['c'] for x in dcmp if x['m'] == M['c']]
        s, v = suma(a, hijos), campos(a, M['c'])
        if s != v: desc.append((a, 'municipio', M['c'], {k: (s.get(k), v.get(k)) for k in v if s.get(k) != v.get(k)}))
    s, v = suma(a, [m['c'] for m in mun]), campos(a, '04')
    if s != v: desc.append((a, 'provincia', '04', {k: (s.get(k), v.get(k)) for k in v if s.get(k) != v.get(k)}))
    s, v = suma(a, [x['c'] for x in secs] + [x['c'] for x in scmp]), campos(a, '04')
    if s != v: desc.append((a, 'provincia desde secciones', '04', {k: (s.get(k), v.get(k)) for k in v if s.get(k) != v.get(k)}))
    ctrl[a] = {'distritos_ordinarios_cuadrados': n_ok}
if desc:
    for x in desc[:20]: print(x)
    parar(f'{len(desc)} descuadres jerárquicos')

json.dump({
    'procedencia': {
        'resultados': {'fichero': F_RES.name, **info_r, 'cabecera': hr[:5]},
        'fuerzas': {'fichero': F_FUE.name, **info_f, 'cabecera': hf[:5]},
        'resto_reetiquetado_2019': len(correcciones),
        'derivados': 'votantes = votos a candidaturas + blancos + nulos; censo = votantes + abstenciones',
        'ignoradas': ['Diferencia', 'Diferencia (%)'],
    },
    'unidades': U, 'recuento_niveles': cnt, 'resultados': RES, 'fuerzas': FUE, 'control': ctrl, 'descuadres': 0,
}, open(out_f, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(json.dumps({'niveles': cnt, 'resto_reetiquetado': len(correcciones), 'cola': [info_r['pct_blanco'], info_f['pct_blanco']], 'control': ctrl}, ensure_ascii=False))
