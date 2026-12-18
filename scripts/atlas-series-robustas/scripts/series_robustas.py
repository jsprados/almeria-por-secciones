#!/usr/bin/env python3
"""Series robustas por sección (P07 del plan de mejora del 18-12-2026).

Clasifica cada sección censal (y cada distrito) de Almería en cada seccionado del INE de 2015 a 2026 en una de cuatro
clases respecto al seccionado del año anterior: «igual» (mismo contorno), «cambio» (contorno cambiado), «nueva» (el
código no estaba el año anterior) o «suprimida» (el código estaba el año anterior y ya no está). El seccionado de 2015 se
compara con el de 2014, que solo sirve para eso.

Criterio de igualdad: índice de Jaccard (superficie común entre superficie de la unión, IoU) de los polígonos sin
simplificar de la API Features del INE, en ETRS89 / UTM 30N (EPSG:25830). «igual» si 1 - IoU < UMBRAL (1e-5). El umbral
está en el hueco de la distribución observada: las parejas de polígonos que no son idénticos coordenada a coordenada
quedan o por debajo de 1e-6 (diferencias de redondeo de coordenadas) o por encima de 1e-5 (retoques reales del límite);
el script comprueba ese hueco y se detiene si deja de existir.

«Serie robusta»: unidad presente en los doce seccionados de 2015 a 2026 con clase «igual» en todos los años de 2016 a
2026. No se reparte ningún valor entre secciones: la tabla de equivalencias da solo superficies comunes, como
información geométrica.

Salidas:
  datos/cambios_seccionado.json              lo que lee la página (Evolución)
  datos-abiertos/series_seccionado.csv       clase de cada unidad y año
  datos-abiertos/equivalencias_seccionado.csv superficies comunes entre códigos de dos seccionados seguidos

Uso: python3 series_robustas.py <crudos> <raíz del repositorio>
  <crudos>/<año>/almeria.json e indice.json, de descarga_seccionados.py (2014 a 2026).
"""
import csv, io, json, os, sys
from collections import Counter
from shapely.geometry import shape
from shapely import transform as stransform
from pyproj import Transformer

identicos = set()
UMBRAL = 1e-5          # 1 - IoU por debajo del cual el contorno es el mismo
RUIDO = 1e-6           # cota superior esperada del redondeo de coordenadas: entre RUIDO y UMBRAL no debe haber casos
MIN_M2 = 1.0           # superficie común mínima para listar una equivalencia
ANIOS = list(range(2015, 2027))
PREVIO = 2014
_T = Transformer.from_crs(4326, 25830, always_xy=True)


def utm(g):
    return stransform(shape(g), lambda xy: __import__('numpy').column_stack(_T.transform(xy[:, 0], xy[:, 1]))).buffer(0)


def carga(crudos):
    S = {'seccion': {}, 'distrito': {}}; proc = {}
    for a in [PREVIO] + ANIOS:
        d = json.load(io.open(os.path.join(crudos, str(a), 'almeria.json'), encoding='utf-8'))
        ix = json.load(io.open(os.path.join(crudos, str(a), 'indice.json'), encoding='utf-8'))
        sec, dis = {}, {}
        for f in d['features']:
            p = f['properties']
            if p['TIPO'] == 'DISTRITO':
                dis[p['CUDIS']] = (f['geometry'], utm(f['geometry']))
            else:
                sec[p['CUSEC']] = (f['geometry'], utm(f['geometry']))
        S['seccion'][a], S['distrito'][a] = sec, dis
        fechas = sorted(v['fecha'] for v in ix['paginas'].values())
        proc[str(a)] = {'coleccion': ix['coleccion'], 'consulta': fechas[0][:10], 'paginas': len(ix['paginas']),
                        'sha256_paginas': [v['sha256'] for _, v in sorted(ix['paginas'].items())],
                        'secciones': len(sec), 'distritos': len(dis)}
    return S, proc


def compara(S):
    """Devuelve filas (nivel, año, código, clase, iou, dif_m2) y equivalencias."""
    filas, equiv = [], []
    global identicos
    identicos = set()
    for nivel, por in S.items():
        for a in ANIOS:
            prev, cur = por[a - 1], por[a]
            tocados_prev, tocados_cur = set(), set()
            for c, (gj, g) in sorted(cur.items()):
                if c not in prev:
                    filas.append((nivel, a, c, 'nueva', None, None)); tocados_cur.add(c); continue
                gj0, h = prev[c]
                if gj == gj0:
                    filas.append((nivel, a, c, 'igual', 1.0, 0.0)); identicos.add((nivel, a, c)); continue
                u = g.union(h).area; i = g.intersection(h).area
                iou = i / u if u else 1.0
                cl = 'igual' if 1 - iou < UMBRAL else 'cambio'
                filas.append((nivel, a, c, cl, iou, u - i))
                if cl == 'cambio':
                    tocados_cur.add(c); tocados_prev.add(c)
            for c in sorted(prev):
                if c not in cur:
                    filas.append((nivel, a, c, 'suprimida', None, None)); tocados_prev.add(c)
            # equivalencias: cada polígono del año anterior tocado o del año tocado, con todo lo que solapa al otro lado
            vistos = set()
            for lado, cods in (('prev', tocados_prev), ('cur', tocados_cur)):
                for c in sorted(cods):
                    g = (prev if lado == 'prev' else cur)[c][1]
                    otros = cur if lado == 'prev' else prev
                    for o, (_, h) in otros.items():
                        if not g.envelope.intersects(h.envelope):
                            continue
                        par = (c, o) if lado == 'prev' else (o, c)
                        if par in vistos:
                            continue
                        com = g.intersection(h).area
                        if com < MIN_M2:
                            continue
                        vistos.add(par)
                        ga, gb = prev[par[0]][1], cur[par[1]][1]
                        equiv.append((nivel, a - 1, a, par[0], par[1], com, com / ga.area, com / gb.area))
    return filas, equiv


def main(crudos, raiz):
    S, proc = carga(crudos)
    filas, equiv = compara(S)
    # hueco del criterio
    nid = [1 - f[4] for f in filas if f[4] is not None and (f[0], f[1], f[2]) not in identicos]
    medio = [x for x in nid if RUIDO <= x < UMBRAL]
    if medio:
        raise SystemExit(f'El hueco entre {RUIDO} y {UMBRAL} ya no está vacío: {len(medio)} casos. Revisa el umbral.')
    ruido = [x for x in nid if x < RUIDO]
    reales = [x for x in nid if x >= UMBRAL]
    res = {'procedencia': {
        'contenido': 'Clase de cada sección y distrito en cada seccionado del INE de 2015 a 2026 respecto al del año anterior: igual, cambio, nueva o suprimida. La página guarda solo las clases distintas de «igual».',
        'fuente': 'INE, seccionado censal, API Features (colecciones Secciones_2014 a Secciones_2025 y SU.VectorStatisticalUnit para 2026), polígonos sin simplificar; Seccionado cedido por el Instituto Nacional de Estadística',
        'criterio': f'Superficies en ETRS89 / UTM 30N (EPSG:25830). IoU = superficie común entre superficie de la unión del polígono de un código en dos seccionados seguidos. «igual»: 1 - IoU < {UMBRAL:g}; «cambio»: 1 - IoU >= {UMBRAL:g}; «nueva»: el código no estaba en el seccionado anterior; «suprimida»: estaba y ya no está. El seccionado de 2015 se compara con el de 2014.',
        'umbral': UMBRAL,
        'justificacion_umbral': f'El umbral cae en un hueco de los datos: de los {len(ruido) + len(reales)} pares de polígonos de un mismo código que no son idénticos coordenada a coordenada, {len(ruido)} difieren en menos de una millonésima (redondeo de coordenadas) y {len(reales)} en una cienmilésima o más (retoques del límite); ninguno queda entre ambos valores.',
        'serie_robusta': 'Unidad presente en los doce seccionados de 2015 a 2026 con clase «igual» en todos los años de 2016 a 2026.',
        'cautela': 'La tabla de equivalencias da superficies comunes, no reparte población ni valores: repartir un valor entre secciones por superficie o por población sería estimarlo.',
        'seccionados': ANIOS, 'comparado_con': PREVIO, 'colecciones': proc,
        'script': 'atlas-series-robustas/scripts/series_robustas.py'}, 'niveles': {}, 'resumen': {}}
    for nivel in ('seccion', 'distrito'):
        F = [f for f in filas if f[0] == nivel]
        cam = {}
        for _, a, c, cl, iou, dm in F:
            if cl == 'igual':
                continue
            x = {'tipo': cl}
            if cl == 'cambio':
                x['iou'] = round(iou, 5); x['dif_m2'] = round(dm)
            cam.setdefault(c, {})[str(a)] = x
        todos = set().union(*[set(S[nivel][a]) for a in ANIOS])
        presentes = [c for c in todos if all(c in S[nivel][a] for a in ANIOS)]
        rob = sorted(c for c in presentes if not any(int(y) >= 2016 for y in cam.get(c, {})))
        por_anio = {str(a): dict(Counter(f[3] for f in F if f[1] == a)) for a in ANIOS}
        sens = {}
        for u in (UMBRAL, 1e-3, 1e-2, 0.1):
            mal = {f[2] for f in F if f[1] >= 2016 and (f[3] in ('nueva', 'suprimida') or (f[3] == 'cambio' and 1 - f[4] >= u))}
            sens[f'{u:g}'] = sum(1 for c in presentes if c not in mal)
        res['niveles'][nivel] = dict(sorted(cam.items()))
        res['resumen'][nivel] = {'codigos_distintos': len(todos), 'en_los_doce': len(presentes), 'robustas': len(rob),
                                 'vigentes_2026': len(S[nivel][2026]), 'robustas_vigentes_2026': sum(1 for c in rob if c in S[nivel][2026]),
                                 'clases_por_anio': por_anio, 'robustas_segun_umbral': sens}
        print(nivel, res['resumen'][nivel])
    with io.open(os.path.join(raiz, 'datos', 'cambios_seccionado.json'), 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(res, ensure_ascii=False, separators=(',', ':')))
    os.makedirs(os.path.join(raiz, 'datos-abiertos'), exist_ok=True)
    robs = {}
    for n in S:
        cam = res['niveles'][n]
        robs[n] = {c for c in set().union(*[set(S[n][a]) for a in ANIOS]) if all(c in S[n][a] for a in ANIOS) and not any(int(y) >= 2016 for y in cam.get(c, {}))}
    with io.open(os.path.join(raiz, 'datos-abiertos', 'series_seccionado.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['nivel', 'codigo', 'seccionado', 'clase', 'iou', 'diferencia_m2', 'serie_robusta_2015_2026'])
        for n, a, c, cl, iou, dm in sorted(filas, key=lambda r: (r[0], r[2], r[1])):
            w.writerow([n, c, a, cl, '' if iou is None else f'{iou:.6f}', '' if dm is None else f'{dm:.0f}', 'si' if c in robs[n] else 'no'])
    with io.open(os.path.join(raiz, 'datos-abiertos', 'equivalencias_seccionado.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['nivel', 'seccionado_anterior', 'seccionado', 'codigo_anterior', 'codigo', 'superficie_comun_m2', 'cuota_del_anterior', 'cuota_del_nuevo'])
        for e in sorted(equiv, key=lambda r: (r[0], r[2], r[3], r[4])):
            w.writerow([e[0], e[1], e[2], e[3], e[4], f'{e[5]:.0f}', f'{e[6]:.4f}', f'{e[7]:.4f}'])
    print('filas', len(filas), 'equivalencias', len(equiv))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
