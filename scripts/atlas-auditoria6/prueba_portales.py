"""¿Dibuja cada seccionado del INE a cada código donde están sus portales? La prueba con la que se decide qué contornos se corrigen.

El callejero del Censo Electoral del INE dice qué portales tiene cada sección a 1 de enero de cada año, pero no dónde están. Con
las direcciones con coordenadas de direcciones.py se sitúan en el mapa y se cuenta cuántos caen dentro del contorno que el
seccionado de ese mismo año da a su código. Las vías se casan por municipio y nombre, sin tipo, artículos ni tratamientos; las
que comparten nombre dentro de un municipio no se usan.

Criterio. Un contorno se corrige con el de un seccionado posterior del INE si
1. fuera de él cae más de la mitad de los portales de la sección, y su dato se dibuja en el sitio de otra; o cae al menos la
   quinta parte y la densidad de alguna de las secciones que comparten la linde sale una vez y media mayor o menor; y
2. el posterior devuelve a la sección al menos uno de cada diez de sus portales, y a la suya, al menos a cinco de cada cien
   habitantes de todo el grupo de secciones que se cambian suelo, que ocupa el mismo sitio antes y después.
Si la linde cambia porque han cambiado las secciones, el posterior no mejora el grupo y el contorno se queda como está.

Falla si los CASOS de contornos_corregidos.py no son los que cumplen el criterio. Escribe el bloque «portales» de
construir/insumos/contornos_corregidos.json: la prueba de cada caso, el resumen de cada año, lo que no se corrige, con su motivo, y
las secciones cuya superficie cambia mucho y no son un error (REVISADOS). En datos/manifiesto.json añade a cada sección corregida la
parte de sus portales que queda fuera del contorno del INE, que es lo que dice la ficha, y en datos/comprobaciones.json, el bloque
«contornos», que es lo que enseña Método.
Uso: python3 prueba_portales.py CARPETA_DE_ZIPS CARPETA_DE_CALLEJEROS DIRECCIONES.csv.gz REPO
- Seccionados: seccionado_<año>.zip, de https://www.ine.es/prodyser/cartografia/
- Callejeros: caj_esp_01<año>.zip, de https://www.ine.es/prodyser/callejero/caj_esp/ (referencia, 31 de diciembre anterior)"""
import collections
import csv
import gzip
import io
import json
import multiprocessing
import os
import re
import sys
import unicodedata
import zipfile
from concurrent.futures import ProcessPoolExecutor

import shapely

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, 'atlas-auditoria5'))
import contornos_corregidos as cc  # noqa: E402
import geometria_anual  # noqa: E402
import seccionado_ine as si  # noqa: E402

ANIOS = [*range(2011, 2025), 2026]  # los seccionados que usa la página
HASTA = 2022  # el último que corrige algún caso, y el último del Padrón
MAYORIA, QUINTA, FACTOR = 0.5, 0.2, 1.5
VUELVEN, GRUPO = 0.1, 5  # parte de los portales de la sección; % de la población del grupo
MENCION = 0.15  # fuera de los casos se cuenta lo que tiene al menos esta parte de los portales fuera y un seccionado posterior arregla
MINIMO = 20  # portales situados para juzgar una sección
COMUN = {}  # lo que leen todos los procesos: D, direcciones; S, seccionados; P, portales de cada año; padron, población de un código
TIPOS = set('AVDA AVENIDA BARDA BARRIADA BARRIO CALLE CALLEJON CAMINO CARRETERA CJON CMNO CORTI CORTIJO CTRA CUESTA CUSTA DISEM ESC ESCALERA GLORIETA '
            'GTA LUGAR PARAJE PARTIDA PASAJE PASEO PJE PLAZA PLAZUELA PLZLA PTDA RAMBLA RESID RESIDENCIAL TRAVESIA TRVA URB URBANIZACION VIA'.split())
SOBRAN = set('DE DEL LA LAS LOS EL Y SAN SANTA STA NTRA SRA NUESTRA SENORA DOCTOR DR DON DONA PROFESOR PROF'.split())


def nombre(via):
    """Nombre de una vía sin acentos, artículos, tratamientos ni orden."""
    s = ''.join(c for c in unicodedata.normalize('NFD', via.upper()) if unicodedata.category(c) != 'Mn')
    s = re.sub(r'[^A-Z0-9 ]', ' ', s)
    return ' '.join(sorted(w for w in s.split() if w not in SOBRAN)) or s.strip()


def direcciones(ruta):
    """{(municipio, vía): [(número, x, y)]}."""
    out = collections.defaultdict(list)
    with gzip.open(ruta, 'rt', encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            p = r['via'].split()
            out[r['municipio'], nombre(' '.join(p[1:]) if len(p) > 1 and p[0].upper() in TIPOS else r['via'])].append((int(r['numero']), float(r['x']), float(r['y'])))
    return out


def portales(ruta):
    """{sección: portales situados} de una edición del callejero. Registros VIAS y TRAM de la provincia."""
    vias, tramos, z, direccion = {}, [], zipfile.ZipFile(ruta), COMUN['D']
    for n in z.namelist():
        b = os.path.basename(n).upper()
        if not b.startswith(('VIAS', 'TRAM')):
            continue
        dentro = zipfile.ZipFile(io.BytesIO(z.read(n))) if b.endswith('.ZIP') else None
        for f in [dentro.open(m) for m in dentro.namelist()] if dentro else [z.open(n)]:
            for x in f:
                if x[:2] != b'04':
                    continue
                s = x.decode('latin-1')
                if b.startswith('VIAS'):
                    vias[s[:10]] = s[57:107].strip()
                else:
                    tramos.append((s[:10], s[:5] + s[20:25], s[47], int(s[48:52] or 0), int(s[53:57] or 0)))
    con_nombre = collections.Counter((v[:5], nombre(n)) for v, n in vias.items())
    out = collections.defaultdict(list)
    for c, v, tipo, desde, hasta in tramos:
        k = (v[:5], nombre(vias.get(v, '')))
        if con_nombre[k] == 1:
            out[c] += [(x, y) for n, x, y in direccion.get(k, ()) if desde <= n <= hasta and not (tipo == '1' and n % 2 == 0 or tipo == '2' and n % 2)]
    return {c: shapely.points(p) for c, p in out.items() if p}


def dentro(g, puntos):
    shapely.prepare(g)
    return int(shapely.contains_properly(g, puntos).sum())


def grupos(antes, despues):
    """Grupos de secciones de un municipio que se cambian suelo entre dos seccionados (más de 1.000 m²)."""
    cambian = [c for c in sorted(set(antes) | set(despues)) if c not in antes or c not in despues or antes[c].symmetric_difference(despues[c]).area > 1000]
    de = {c: c for c in cambian}

    def raiz(c):
        while de[c] != c:
            c = de[c]
        return c
    for c in cambian:
        for d in cambian:
            if c != d and c[:5] == d[:5] and c in antes and d in despues and antes[c].intersection(despues[d]).area > 1000:
                de[raiz(c)] = raiz(d)
    out = collections.defaultdict(list)
    for c in cambian:
        out[raiz(c)].append(c)
    return sorted(out.values())


def compara(y):
    """[{...}] para cada sección del seccionado y: portales fuera de su contorno y fuera del mejor de los posteriores. Cada polígono
    posterior se da al código que tiene en él más portales el año y, así que vale también para las secciones que después se parten."""
    S, P, padron = (COMUN[k] for k in ('S', 'P', 'padron'))
    A, mejores = S[y], {}
    base = {c: dentro(A[c], P[y][c]) for c in A if c in P[y]}
    for z in (z for z in ANIOS if z > y):
        for g in grupos(A, S[z]):
            cs, piezas = [c for c in g if c in A], [c for c in g if c in S[z]]
            if not cs or not piezas or shapely.union_all([A[c] for c in cs]).symmetric_difference(shapely.union_all([S[z][c] for c in piezas])).area > 50000:
                continue
            n = {d: {c: dentro(S[z][d], P[y][c]) for c in cs if c in P[y]} for d in piezas}
            dueno = {d: max(x, key=lambda c: (x[c], c == d)) if any(x.values()) else d if d in A else None for d, x in n.items()}
            suyas = {c: [d for d in piezas if dueno[d] == c] for c in cs}
            vale = [c for c in cs if len(P[y].get(c, ())) >= 5 and padron(y, c)]
            habitantes = sum(padron(y, c) for c in vale)
            if not habitantes:
                continue
            fuera = {c: (1 - base[c] / len(P[y][c]), 1 - sum(n[d][c] for d in suyas[c]) / len(P[y][c])) for c in vale}
            mejora = 100 * sum(padron(y, c) * (fuera[c][0] - fuera[c][1]) for c in vale) / habitantes
            factor = max((max(q, 1 / q) for q in (A[c].area / sum(S[z][d].area for d in suyas[c]) for c in cs if suyas[c])), default=1)
            for c in vale:
                if len(P[y][c]) >= MINIMO:
                    mejores.setdefault(c, []).append({'anio': y, 'con': z, 'seccion': c, 'secciones': cs, 'portales': len(P[y][c]), 'fuera': fuera[c][0],
                                                      'fuera_posterior': fuera[c][1], 'densidad': factor, 'mejora_grupo': mejora})
    # el primero de los posteriores que llega a un punto del que más mejora el grupo
    return [min((x for x in v if x['mejora_grupo'] >= max(w['mejora_grupo'] for w in v) - 1), key=lambda x: x['con']) for _, v in sorted(mejores.items())]


def motivo(x):
    """Por qué no se corrige, o None si cumple el criterio."""
    if x['fuera'] <= MAYORIA and x['fuera'] < QUINTA:
        return 'menos de la quinta parte de sus portales fuera'
    if x['mejora_grupo'] < GRUPO or x['fuera'] - x['fuera_posterior'] < VUELVEN:
        return 'el contorno posterior no mejora el conjunto: es un cambio de las secciones' if x['mejora_grupo'] <= 0 else 'el contorno posterior apenas mejora el conjunto'
    if x['fuera'] <= MAYORIA and x['densidad'] < FACTOR:
        return 'la mayoría de los portales, dentro, y la densidad apenas cambia'
    return None


def main():
    zips, callejeros, ruta, repo = sys.argv[1:]
    ins = os.path.join(repo, 'construir', 'insumos')
    with open(os.path.join(ins, 'contornos_corregidos.json'), encoding='utf-8') as f:
        doc = json.load(f)
    with open(os.path.join(ins, 'padron.json'), encoding='utf-8') as f:
        Pd = json.load(f)
    i, j = (Pd['columnas'].index(k) for k in ('hombres', 'mujeres'))
    poblacion = {int(y): {c: v[i] + v[j] for c, v in x.items()} for y, x in Pd['secciones'].items()}
    COMUN.update(D=direcciones(ruta), padron=lambda y, c: poblacion[y].get(c, 0))
    reparte = lambda: ProcessPoolExecutor(4, mp_context=multiprocessing.get_context('fork'))  # los procesos heredan COMUN
    with reparte() as ex:
        S = dict(zip(ANIOS, ex.map(_secciones, [zips] * len(ANIOS), ANIOS)))
        P = dict(zip(ANIOS, ex.map(portales, [os.path.join(callejeros, f'caj_esp_01{y}.zip') for y in ANIOS])))
    COMUN.update(S=S, P=P)
    with reparte() as ex:
        T = [x for v in ex.map(compara, range(ANIOS[0], HASTA + 1)) for x in v]

    todas = cc.cartografias()
    en_caso = {(y, c): caso['id'] for caso in cc.CASOS for c in caso['de'] for y in range(caso['seccionados'][0], caso['seccionados'][1] + 1)}
    en_caso.update({(cc.EPABRA_2022['seccionado'], c): 'epabra-2022' for c in (*cc.EPABRA_2022['cambia'], *cc.EPABRA_2022['quita'])})
    cumplen = {(x['anio'], x['seccion']) for x in T if motivo(x) is None}
    faltan = sorted(cumplen - set(en_caso))
    anios_caso = collections.defaultdict(set)
    for (y, c), k in en_caso.items():
        anios_caso[k].add(y)
    sobran = [(k, y) for k, ys in anios_caso.items() for y in sorted(ys) if not any((y, c) in cumplen for (z, c), q in en_caso.items() if q == k and z == y)]
    if faltan or sobran:
        raise ValueError(f'los CASOS no son los que cumplen el criterio. Faltan: {faltan}. Sobran: {sobran}')

    # la prueba de cada caso y el resumen de cada año
    corregido = {}
    for clave, x in todas.items():
        corregido.setdefault(x['seccionado'], {})[clave[-1]] = si.corregida(x, S)
    casos = {}
    for (y, c), k in sorted(en_caso.items()):
        G = corregido[y]['f' if k == 'epabra-2022' else 'c']
        if c in P[y] and c in G:
            casos.setdefault(k, {}).setdefault(c, {})[str(y)] = [len(P[y][c]), dentro(S[y][c], P[y][c]), dentro(G[c], P[y][c])]
    por_anio, vigente = {}, {}
    for y in ANIOS:
        G = corregido.get(y, {}).get('c' if y < HASTA else 'f')
        fila = []
        for g in (S[y], G):
            if g:
                n = {c: (len(p), dentro(g[c], p) if c in g else 0) for c, p in P[y].items()}
                peores = {c: [t, d] for c, (t, d) in sorted(n.items()) if t >= MINIMO and d < t * (1 - MAYORIA)}
                fila += [round(100 * sum(d for _, d in n.values()) / sum(t for t, _ in n.values()), 1), len(peores)]
                vigente = peores
        por_anio[str(y)] = [len(P[y]), sum(map(len, P[y].values())), *fila]
    serie = lambda y: corregido.get(y, {}).get('c' if y < HASTA else '', S[y])
    revisados = {str(y): {c: [len(P[y][c]), *(dentro(serie(z)[c], P[y][c]) for z in (max(z for z in ANIOS if z < y), y))] for c in cs}
                 for y, cs in cc.REVISADOS.items()}
    otros = {}
    for x in sorted((x for x in T if (x['anio'], x['seccion']) not in en_caso and x['fuera'] >= MENCION and x['fuera'] - x['fuera_posterior'] >= VUELVEN), key=lambda x: (x['seccion'], x['anio'])):
        fila = {'seccion': x['seccion'], 'seccionados': [x['anio'], x['anio']], 'con': x['con'], 'motivo': motivo(x), 'portales': x['portales'],
                'fuera_pct': [round(100 * x['fuera']), round(100 * x['fuera_posterior'])], 'densidad': round(x['densidad'], 2), 'mejora_grupo': round(x['mejora_grupo'], 1)}
        antes = otros.setdefault(x['seccion'], [])
        if antes and antes[-1]['seccionados'][1] == x['anio'] - 1 and all(antes[-1][k] == fila[k] for k in ('con', 'motivo')):
            fila['seccionados'][0] = antes.pop()['seccionados'][0]
        antes.append(fila)
    doc['portales'] = {
        'contenido': 'portales de cada sección en el callejero del INE de cada 1 de enero, situados con direcciones con coordenadas, dentro del contorno de su código',
        'fuentes': {'callejero': 'INE, callejero del Censo Electoral, ediciones de enero (https://www.ine.es/prodyser/callejero/caj_esp/caj_esp_01{anio}.zip)',
                    'direcciones': 'Sistema Cartográfico Nacional (scne.es, CC BY 4.0), distribuidas por OpenAddresses (es/countrywide) y Overture Maps, publicación 2026-12-16.0'},
        'direcciones': sum(map(len, COMUN['D'].values())),
        'criterio': {'mayoria_fuera': MAYORIA, 'o_fuera': QUINTA, 'con_densidad': FACTOR, 'vuelven': VUELVEN, 'mejora_grupo_pct': GRUPO, 'portales_minimos': MINIMO},
        'por_anio': {'campos': ['secciones', 'portales situados', '% en su contorno', 'secciones con la mayoría fuera', '% en el corregido', 'secciones con la mayoría fuera del corregido'],
                     **por_anio},
        'casos': {'campos': ['portales situados', 'dentro del contorno del INE', 'dentro del corregido'], **casos},
        'vigente': {'contenido': f'secciones del seccionado de {ANIOS[-1]} con la mayoría de los portales fuera, sin contorno posterior con que corregirlas: '
                                 'portales situados y dentro', 'secciones': vigente},
        'revisados': {'campos': ['portales situados', 'dentro de la linde de antes', 'dentro de la nueva'], **revisados},
        'otros': {'contenido': 'secciones con al menos el 15 % de los portales fuera que un seccionado posterior dibuja mejor y que no se corrigen: fuera_pct, antes y con '
                               'el posterior; densidad, cuántas veces cambia la de alguna de las secciones del grupo; mejora_grupo, % de su población que vuelve a su sección',
                  'secciones': [x for v in otros.values() for x in v]},
        'script': 'scripts/atlas-auditoria6/prueba_portales.py'}
    with open(os.path.join(ins, 'contornos_corregidos.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    pagina(repo, doc)
    print('por año:', por_anio)
    print(len(casos), 'casos;', len(doc['portales']['otros']['secciones']), 'que no se corrigen')


def pagina(repo, doc):
    """Lo que la página dice de cada sección corregida: en el manifiesto, para la ficha, y en las comprobaciones, para Método."""
    nombres = [os.path.join(repo, 'datos', f'{n}.json') for n in ('manifiesto', 'comprobaciones')]
    man, com = (json.load(open(n, encoding='utf-8')) for n in nombres)
    p, secciones, fuera = doc['portales'], {}, lambda x: [round(100 * (1 - sum(f[i] for f in x) / sum(f[0] for f in x))) for i in (1, 2)]
    prueba = {c: v for k, x in p['casos'].items() if k not in ('campos', 'epabra-2022') for c, v in x.items()}
    for c, tramos in man['geometria']['contornos_corregidos']['secciones'].items():
        for t in tramos:
            anios = range(t[0], t[1] + 1)
            t[5:] = fuera([prueba[c][str(y)] for y in anios])[:1]
            filas = []  # los años seguidos con los mismos portales, cinco puntos arriba o abajo, van juntos
            for y in anios:
                x = prueba[c][str(y)]
                if filas and max(abs(u - v) for u, v in zip(fuera(filas[-1][1]), fuera([x]))) <= 5:
                    filas[-1][1].append(x)
                else:
                    filas.append((y, [x]))
            secciones.setdefault(c, []).extend([a, a + len(x) - 1, t[2], *fuera(x), *t[3:5]] for a, x in filas)
    com['contornos'] = {'grupos': len(doc['casos']),
                        'secciones': {'campos': ['desde', 'hasta', 'seccionado que da su contorno', '% de portales fuera del contorno del INE', '% fuera del suyo',
                                                 'km² del INE', 'km² del suyo'], **secciones},
                        'epabra': {'cambia': {c: p['casos']['epabra-2022'][c][str(doc['cartografias']['2022f']['seccionado'])] for c in doc['cartografias']['2022f']['cambia']},
                                   'quita': doc['cartografias']['2022f']['quita']},
                        'notas': [c['nota'] for c in doc['casos'] if 'nota' in c],
                        **{k: p[k] for k in ('fuentes', 'direcciones', 'criterio', 'por_anio', 'vigente', 'otros', 'script')}}
    for n, x in zip(nombres, (man, com)):
        with open(n, 'w', encoding='utf-8', newline='') as f:
            f.write(geometria_anual._compacto(x))


def _secciones(carpeta, y):
    return {c: g for c, (g, _) in si.secciones(carpeta, y).items()}


if __name__ == '__main__':
    main()
