"""Segunda prueba de los contornos corregidos (contornos_corregidos.py), aparte de la que los decide (prueba_portales.py): si los
portales de cada código siguieron siendo los mismos y dónde vive su población.

1. Callejero del Censo Electoral del INE (tramos de vía por sección), en la primera edición de los años con el contorno
   cambiado y en la primera posterior a la corrección: cuántos de los portales de cada código siguen en él y a qué núcleos
   pertenecen. Si la sección hubiera cambiado de sitio, sus calles habrían cambiado con ella.
2. Malla de población de 250 m del IECA, a 1 de enero de cada año: cuánta población hay dentro del contorno que da el INE a cada
   código ese año y dentro del corregido, frente a la del Padrón de ese código. Una celda cortada cuenta en proporción a su
   superficie, también la que comparten dos municipios; las que están bajo secreto (pocos habitantes) no suman. También, qué
   parte tiene menos de 16 años y qué parte 65 o más, frente al Padrón: distingue dos secciones de población parecida.
3. Superficie que comparten el contorno del INE y el corregido (iou): 0 si el código llevaba el polígono de otra sección.

De la malla sale también «reparto»: qué parte de la población de cada código cae dentro del contorno que el INE da a cada otro ese año.
Con él se sabe qué población hay en un contorno del INE cuando el Padrón solo la da por código (construir/grupos.py y
scripts/atlas-auditoria5/territorio_anual.py). En 2011 y 2012 no hay malla y se usa la de 2013. «por_codigo» es lo contrario, para
los años del Censo Anual, que cuenta la población por el contorno: qué parte de la que vive en cada contorno tiene cada código.

La malla confirma el sitio, pero no sirve para juzgar una linde fina: en un polígono pequeño, repartir por superficie las celdas de
250 m del borde le quita población. Pasa en los cascos de Vélez-Blanco, Chirivel y Vícar, donde deciden los portales situados.

Escribe los bloques «prueba» y «reparto» de construir/insumos/contornos_corregidos.json.
Uso: python3 prueba_contornos.py CARPETA_DE_ZIPS CARPETA_DE_CALLEJEROS CARPETA_DE_MALLAS REPO
- Callejeros: caj_esp_01<aaaa>.zip, de https://www.ine.es/prodyser/callejero/caj_esp/
- Mallas: mep<aa>_250.dbf y .shp, de los datos espaciales de la malla estadística del IECA (CC BY 4.0)."""
import collections
import io
import json
import os
import re
import struct
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy
import shapely
from shapely import STRtree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, 'atlas-auditoria5'))
import contornos_corregidos as cc  # noqa: E402
import seccionado_ine as si  # noqa: E402

MALLAS = range(2013, 2023)  # antes solo hay la de 2002
CENSO = 2021  # primer año del Censo Anual


def tramos(ruta, municipios):
    """[(sección, vía, pseudovía, tipo de numeración, desde, hasta, núcleo)] de unos municipios de la provincia. Registro TRAM."""
    out, z = [], zipfile.ZipFile(ruta)
    for n in z.namelist():
        if not os.path.basename(n).upper().startswith('TRAM'):
            continue
        dentro_de = zipfile.ZipFile(io.BytesIO(z.read(n))) if n.lower().endswith('.zip') else None
        for datos in [dentro_de.read(m) for m in dentro_de.namelist()] if dentro_de else [z.read(n)]:
            for linea in datos.split(b'\n'):
                s = linea.decode('latin-1')
                if s[:5] in municipios:
                    out.append((s[:10], s[20:25], s[25:30], s[47], int(s[48:52] or 0), int(s[53:57] or 0), s[135:160].strip()))
    return out


def siguen(antes, despues):
    """{código: {código en la edición posterior: portales}}. Portal: el primero y el último número de cada tramo de una de las dos."""
    def vias(T):
        D = collections.defaultdict(list)
        for c, v, p, t, a, b, _ in T:
            D[c[:5], v, p].append((c, t, a, b))
        return D

    def numeros(L, tope):
        return {n: c for c, t, a, b in L for n in range(a, min(b, tope) + 1) if not (t == '1' and n % 2 == 0 or t == '2' and n % 2)}
    A, B, S = vias(antes), vias(despues), collections.defaultdict(collections.Counter)
    for k in set(A) & set(B):
        extremos = {n for _, _, a, b in A[k] + B[k] for n in (a, b) if n < 9990} | {1, 2}
        x, y = (numeros(L[k], max(extremos) + 2) for L in (A, B))
        for n in extremos & set(x) & set(y):
            S[x[n]][y[n]] += 1
    return S


def malla(carpeta, y):
    """[([población, menores de 16, 65 y más], celda en EPSG:25830)] de la provincia; -1 en lo que está bajo secreto."""
    base = os.path.join(carpeta, f'mep{y % 100:02d}_250')
    with open(base + '.dbf', 'rb') as f:
        cabecera = f.read(32)
        n, (inicio, largo) = struct.unpack('<I', cabecera[4:8])[0], struct.unpack('<HH', cabecera[8:12])
        campos, p = {}, 1
        for _ in range((inicio - 33) // 32):
            x = f.read(32)
            campos[x[:11].split(b'\0')[0].decode('latin-1').lower()] = slice(p, p + x[16])
            p += x[16]
        f.seek(inicio)
        filas = f.read(n * largo)
    with open(base + '.shp', 'rb') as f:
        forma = f.read()
    out, o = [], 100
    for i in range(n):
        largo_forma = struct.unpack('>I', forma[o + 4:o + 8])[0] * 2
        r, o, fila = forma[o + 8:o + 8 + largo_forma], o + 8 + largo_forma, filas[i * largo:(i + 1) * largo]
        if fila[campos['cmun']].startswith(b'04') and struct.unpack('<I', r[:4])[0]:
            partes, puntos = struct.unpack('<II', r[36:44])
            out.append(([float(fila[campos[k]] or 0) for k in ('pob_tot', 'edad0015', 'edad65_')], shapely.Polygon(numpy.frombuffer(r[44 + 4 * partes:44 + 4 * partes + 16 * puntos], '<f8').reshape(-1, 2))))
    return out


def dentro(M, arbol, g):
    """(población, celdas con secreto) de la malla dentro de un polígono, en proporción a la superficie de cada celda."""
    suma = secreto = 0
    for i in arbol.query(g):
        (n, *_), celda = M[i]
        w = celda.intersection(g).area / celda.area
        if n < 0:
            secreto += w
        else:
            suma += w * n
    return suma, secreto


def edades(M, arbol, g):
    """Porcentajes de menores de 16 años y de 65 y más dentro de un polígono, con las celdas que dan los dos grupos."""
    n = [0, 0, 0]
    for i in arbol.query(g):
        v, celda = M[i]
        if min(v) >= 0:
            w = celda.intersection(g).area / celda.area
            n = [a + w * b for a, b in zip(n, v)]
    return [round(100 * x / n[0], 1) for x in n[1:]] if n[0] else [None, None]


def edades_padron(piramide):
    """Los mismos porcentajes desde una pirámide de grupos quinquenales (el de 15 a 19 años, a partes iguales)."""
    n = [a + b for a, b in zip(*piramide)]
    return [round(100 * x / sum(n), 1) for x in (sum(n[:3]) + n[3] / 5, sum(n[13:]))]


def main():
    zips, callejeros, mallas, repo = sys.argv[1:]
    ins = os.path.join(repo, 'construir', 'insumos')
    with open(os.path.join(ins, 'contornos_corregidos.json'), encoding='utf-8') as f:
        doc = json.load(f)
    with open(os.path.join(ins, 'padron.json'), encoding='utf-8') as f:
        P = json.load(f)
    i, j = (P['columnas'].index(k) for k in ('hombres', 'mujeres'))
    with open(os.path.join(repo, 'datos', 'perfil_padron.json'), encoding='utf-8') as f:
        piramides = json.load(f)['u']
    padron = lambda y, c: P['secciones'][str(y)][c][i] + P['secciones'][str(y)][c][j]
    todas = cc.cartografias()
    municipios = {c[:5] for c in piramides}
    anios = sorted({x['seccionado'] for x in todas.values()} | {k['de'] for x in todas.values() for k in x['cambia'].values()})
    edicion = {k: tuple(f'caj_esp_01{y}.zip' for y in (caso['seccionados'][0], caso['seccionados'][1] + 1)) for caso in cc.CASOS for k in [caso['id']]}
    ediciones = sorted({n for x in edicion.values() for n in x})
    con_malla = [y for y in MALLAS if os.path.exists(os.path.join(mallas, f'mep{y % 100:02d}_250.dbf'))]
    with ProcessPoolExecutor(3) as ex:
        S = dict(zip(anios, ex.map(_secciones, [zips] * len(anios), anios)))
        T = dict(zip(ediciones, ex.map(tramos, [os.path.join(callejeros, n) for n in ediciones], [municipios] * len(ediciones))))
        M = dict(zip(con_malla, ex.map(malla, [mallas] * len(con_malla), con_malla)))
    arbol = {y: STRtree([g for _, g in m]) for y, m in M.items()}

    prueba = {}
    for caso in cc.CASOS:
        (a, b), codigos = caso['seccionados'], sorted(caso['de'])
        una, otra = edicion[caso['id']]
        cuenta, partida = siguen(T[una], T[otra]), caso.get('une', {})
        G, base = si.corregida(todas[f'{a}c'], S), S[a]
        x = {'callejero': [una[8:14], otra[8:14]], 'portales': {}, 'nucleos': {}, 'poblacion': {}, 'edades': {},
             'iou': {c: round(base[c].intersection(G[c]).area / base[c].union(G[c]).area, 3) for c in codigos}}
        for c in codigos:
            n = sum(cuenta[c][d] for d in partida.get(c, [c]))
            x['portales'][c] = [n, sum(cuenta[c].values())]
            otros = {d: k for d, k in cuenta[c].most_common() if d not in partida.get(c, [c])}
            if otros:
                x.setdefault('pasan_a', {})[c] = otros
            x['nucleos'][c] = dict(collections.Counter(t[6] for t in T[una] if t[0] == c).most_common())
        for y in (y for y in con_malla if a <= y <= b):
            G = si.corregida(todas[f'{y}c'], S)
            x['poblacion'][str(y)] = {c: [padron(y, c)] + [round(n) for g in (S[y][c], G[c]) for n in dentro(M[y], arbol[y], g)] for c in codigos}
            if all(str(y) in piramides[c] for c in codigos):
                x['edades'][str(y)] = {c: edades_padron(piramides[c][str(y)]['p']) + [p for g in (S[y][c], G[c]) for p in edades(M[y], arbol[y], g)]
                                       for c in codigos}
        prueba[caso['id']] = x
    reparto = {}
    for clave, x in todas.items():
        if clave.endswith('f'):
            continue
        y = x['seccionado']
        G, m = si.corregida(x, S), min(con_malla, key=lambda z: (abs(z - y), z))
        for c in x['cambia']:
            total = {s: dentro(M[m], arbol[m], G[c].intersection(S[y][s]))[0] for s in x['cambia'] if s[:5] == c[:5]}
            for s, n in total.items():
                if n / sum(total.values()) >= 0.0005:
                    reparto.setdefault(str(y), {}).setdefault(s, {})[c] = round(n / sum(total.values()), 4)
    por_codigo = {}
    for y, r in ((y, r) for y, r in reparto.items() if int(y) >= CENSO):
        for s, partes in r.items():
            n = {c: w * padron(y, c) for c, w in partes.items()}
            for c in n:
                por_codigo.setdefault(y, {}).setdefault(c, {})[s] = round(n[c] / sum(n.values()), 4)
    doc['prueba'] = {'poblacion': ['Padrón del código', 'malla en el contorno del INE', 'celdas con secreto', 'malla en el corregido', 'celdas con secreto'],
                     'edades': ['% de menores de 16 años en el Padrón del código', '% de 65 y más', 'lo mismo en la malla, en el contorno del INE', '',
                                'lo mismo en la malla, en el corregido', ''],
                     'portales': 'los que siguen en el código (o en los códigos en que se partió) y los que tenía, de una edición del callejero a otra',
                     'pasan_a': 'los que cambian de código, por código nuevo',
                     'nucleos': 'tramos de vía de cada código en la primera edición, por núcleo de población',
                     'iou': 'superficie común entre superficie total del contorno del INE y del corregido, en el primer seccionado del caso',
                     'fuentes': 'INE, callejero del Censo Electoral y Padrón continuo; IECA, malla estadística de población de 250 m (CC BY 4.0)',
                     'script': 'scripts/atlas-auditoria6/prueba_contornos.py', 'casos': prueba}
    doc['reparto'] = {'contenido': 'por seccionado y por contorno del INE, parte de la población de cada código que vive dentro, según la malla del IECA '
                                   '(en 2011 y 2012, la de 2013). por_codigo: por código y por contorno, parte de la población del contorno que tiene ese código',
                      **{k: {y: {s: dict(sorted(p.items())) for s, p in sorted(r.items())} for y, r in sorted(x.items())}
                         for k, x in (('seccionado', reparto), ('por_codigo', por_codigo))}}
    with open(os.path.join(ins, 'contornos_corregidos.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    for k, x in prueba.items():
        print(k, x['callejero'], x['portales'], x.get('pasan_a', ''), x['iou'], x['nucleos'])
        for y, p in x['poblacion'].items():
            e = [sum(abs(v[0] - v[q]) for v in p.values()) for q in (1, 3)]
            d = [round(sum(abs(v[0] - v[q]) + abs(v[1] - v[q + 1]) for v in x['edades'].get(y, {}).values()), 1) for q in (2, 4)]
            print('   ', y, f'diferencia con el Padrón: {e[0]} personas en el contorno del INE y {e[1]} en el corregido; edades, {d[0]} y {d[1]} puntos', p)
    print(json.dumps(doc['reparto']['seccionado'], ensure_ascii=False))


def _secciones(carpeta, y):
    return {c: g for c, (g, _) in si.secciones(carpeta, y).items()}


if __name__ == '__main__':
    main()
