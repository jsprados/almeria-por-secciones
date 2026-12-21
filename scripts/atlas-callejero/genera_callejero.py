#!/usr/bin/env python3
"""Callejero del Censo Electoral (INE) de la provincia de Almería -> datos/callejero.json.

Uso: python3 scripts/atlas-callejero/genera_callejero.py caj_esp_012026.zip TipoVias.pdf [raíz del repositorio]

Lee del fichero nacional del INE (https://www.ine.es/prodyser/callejero/caj_esp/caj_esp_012026.zip, referencia
31-12-2025, que casa con el seccionado de 2026) solo las líneas de la provincia 04 de TRAM y VIAS, sin descomprimir el
resto. TipoVias.pdf (https://www.ine.es/prodyser/callejero/TipoVias.pdf) da el nombre completo de cada tipo de vía.

Posiciones del registro TRAM (273 caracteres) usadas, en base 0:
  0:2 provincia, 2:5 municipio, 5:7 distrito, 7:10 sección, 20:25 código de vía, 42:47 código postal,
  47 tipo de numeración (0 sin numeración, 1 impares, 2 pares), 48:52 número inferior, 52 calificador inferior,
  53:57 número superior, 57 calificador superior, 110:135 entidad singular, 135:160 núcleo o diseminado.
Registro VIAS (132): 0:10 provincia, municipio y vía, 52:57 tipo de vía, 57:107 nombre de la vía.
Se comprueba: paridad de los números con el tipo de numeración, inferior <= superior, toda vía de TRAM está en VIAS,
y las secciones casan con geo/seccion_2026.json (469 de 469 con el fichero de enero de 2026).
"""
import collections, hashlib, json, os, re, sys, zipfile

zp, tvp = sys.argv[1], sys.argv[2]
R = sys.argv[3] if len(sys.argv) > 3 else '.'

def lineas(z, pref):
    n = [x for x in z.namelist() if os.path.basename(x).startswith(pref + '.')]
    assert len(n) == 1, (pref, n)
    with z.open(n[0]) as f:
        for b in f:
            if b[:2] == b'04':
                yield b.decode('latin1').rstrip('\r\n'), os.path.basename(n[0])

def tipos_via(pdf):
    import pypdfium2 as p
    d = p.PdfDocument(pdf)
    T = {}
    for i in range(len(d)):
        for l in d[i].get_textpage().get_text_range().splitlines():
            l = l.rstrip()
            if len(l) > 10 and l[:5] == l[5:10]:
                T.setdefault(l[:5].strip(), l[10:].strip())
            else:  # códigos de menos de cinco letras: el PDF junta los espacios («URB URB URBANIZACION»)
                r = re.match(r'^(\S{1,4}) \1 (\S.*)$', l)
                if r:
                    T.setdefault(r.group(1), r.group(2).strip())
    # BDA es «BAIXADA» en la tabla (catalán); en Almería nombra barriadas, así que no se desarrolla y se muestra la abreviatura
    T.pop('BDA', None)
    return T

z = zipfile.ZipFile(zp)
TV = tipos_via(tvp)
via, nomv = {}, None
for l, nomv in lineas(z, 'VIAS'):
    assert len(l) == 132, len(l)
    via[l[:10]] = (l[52:57].strip(), l[57:107].strip())
tr, nomt = [], None
for l, nomt in lineas(z, 'TRAM'):
    assert len(l) == 273, len(l)
    tr.append(l)

G = {f['properties']['c'] for f in json.load(open(os.path.join(R, 'geo/seccion_2026.json')))['features']}
S = {l[:10] for l in tr}
mal_par = sum(1 for l in tr if l[47] in '12' and (int(l[48:52]) % 2 != int(l[47]) % 2 or int(l[53:57]) % 2 != int(l[47]) % 2))
inv = sum(1 for l in tr if int(l[48:52]) > int(l[53:57]))
sin_via = sum(1 for l in tr if l[:5] + l[20:25] not in via)
assert mal_par == 0 and inv == 0 and sin_via == 0, (mal_par, inv, sin_via)
if S - G or G - S:
    sys.exit(f'secciones sin casar: callejero {sorted(S - G)}, geometría {sorted(G - S)}')

V = collections.defaultdict(lambda: collections.defaultdict(list))
NU = collections.defaultdict(list)
for l in tr:
    m = l[:5]
    lugar = l[110:135].strip()
    nu = l[135:160].strip()
    etq = lugar if nu in ('', lugar) else f'{lugar} · {nu}'
    if etq not in NU[m]:
        NU[m].append(etq)
    t = int(l[47])
    V[m][l[20:25]].append([l[5:10], t, int(l[48:52]), l[52].strip(), int(l[53:57]), l[57].strip(), NU[m].index(etq), l[42:47]])

tipos_usados = collections.Counter(via[m + c][0] for m in V for c in V[m])
falta_tipo = sorted(t for t in tipos_usados if t not in TV)
out_m = {}
nv = 0
for m in sorted(V):
    filas = []
    for c in sorted(V[m], key=lambda c: (via[m + c][1], c)):
        tv, nvia = via[m + c]
        filas.append([c, tv, nvia, sorted(V[m][c], key=lambda r: (r[1], r[2], r[0]))])
    out_m[m] = filas
    nv += len(filas)

h = hashlib.sha256(open(zp, 'rb').read()).hexdigest()
doc = {
    'procedencia': {
        'descripcion': 'Callejero del Censo Electoral del INE, provincia de Almería: para cada vía, sus tramos de numeración con la sección censal a la que pertenecen. Lo usa la herramienta «Buscar por calle» (js/calle.js).',
        'organismo': 'Instituto Nacional de Estadística (INE)',
        'producto': 'Callejero del Censo Electoral, fichero nacional de enero de 2026 (referencia 31-12-2025)',
        'url': 'https://www.ine.es/prodyser/callejero/caj_esp/caj_esp_012026.zip',
        'ficheros': [nomt, nomv],
        'sha256_zip': h,
        'tipos_de_via': 'https://www.ine.es/prodyser/callejero/TipoVias.pdf',
        'consulta': '2026-12-21',
        'seccionado': 2026,
        'casado': {'secciones_callejero': len(S), 'secciones_geometria': len(G), 'casadas': len(S & G)},
        'recuentos': {'municipios': len(out_m), 'vias': nv, 'tramos': len(tr)},
        'generado_por': 'scripts/atlas-callejero/genera_callejero.py',
        'esquema': {'m': 'municipio -> lista de vías [código de vía, tipo, nombre, tramos]',
                    'tramo': '[distrito y sección (5 cifras), numeración (0 sin numeración, 1 impares, 2 pares), número inferior, calificador inferior, número superior, calificador superior, índice en lugares[municipio], código postal]',
                    'lugares': 'municipio -> entidad singular y, si es otro, núcleo o diseminado',
                    'tipos': 'abreviatura del INE -> nombre del tipo de vía'},
        'notas': 'Una dirección se sitúa en la sección cuyo tramo contiene su número con la misma paridad. El número superior 9999 indica tramo abierto. Un número puede caer en dos tramos de secciones distintas cuando el INE los distingue por el calificador (letras como A o B): la herramienta muestra todas las secciones posibles y no elige.'
    },
    'tipos': {t: TV[t] for t in sorted(tipos_usados) if t in TV},
    'lugares': {m: NU[m] for m in sorted(NU)},
    'm': out_m,
}
p = os.path.join(R, 'datos/callejero.json')
json.dump(doc, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'{p}: {os.path.getsize(p):,} bytes; {len(out_m)} municipios, {nv} vías, {len(tr)} tramos; secciones {len(S & G)}/{len(G)}; tipos sin nombre: {falta_tipo}')
