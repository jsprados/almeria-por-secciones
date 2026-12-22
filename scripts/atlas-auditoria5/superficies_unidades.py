#!/usr/bin/env python3
"""Superficie de cada unidad (datos/unidades.json, km2) desde las secciones de 2026 sin simplificar.

Hasta la versión 1.4.0, las superficies de 2024 y 2026 salían de una copia del seccionado con los contornos ya
simplificados (30.485 vértices en 2026, frente a los 90.740 del fichero del INE), aunque la procedencia decía «sin
simplificar». Aquí se rehacen con construir/insumos/superficies.json: la sección, con la suya; las demás unidades, con
la suma de sus secciones, con los pesos de prorrateo en los cuatro centros de servicios sociales de la capital.
Lleva también las copias de datos/comprobaciones.json, que enseña Método.

Uso: python3 scripts/atlas-auditoria5/superficies_unidades.py [--escribe]
Sin --escribe solo informa. Las densidades se rehacen después con construir/todo.py y construir/actualiza.py."""
import argparse
import collections
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, 'construir'))
import agregados  # noqa: E402

SECCIONADO = 2026


def superficies():
    """{código: km²} de todas las unidades del registro."""
    insumos = os.path.join(RAIZ, 'construir', 'insumos')
    T = agregados.Territorio(RAIZ, insumos, {SECCIONADO: SECCIONADO})
    with open(os.path.join(insumos, 'superficies.json'), encoding='utf-8') as f:
        S = json.load(f)
    km = dict(S['seccion'][str(SECCIONADO)])
    if set(km) != set(T.SEC):
        raise SystemExit(f'las secciones de superficies.json ({len(km)}) no son las de unidades.json ({len(T.SEC)})')
    suma = collections.defaultdict(float)
    for s in T.SEC:
        suma[s[:7]] += km[s]
        suma[s[:5]] += km[s]
    km.update(suma)
    for c, u in T.U.items():
        if c in km:
            continue
        miembros, motivo = T.miembros(u['l'], c, SECCIONADO)
        if motivo or not miembros:
            raise SystemExit(f'{u["l"]} {c}: sin miembros en {SECCIONADO} ({motivo})')
        km[c] = sum(km[m] * peso for _, m, peso in miembros)
    return km


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--escribe', action='store_true')
    a = ap.parse_args()
    ruta = {n: os.path.join(RAIZ, 'datos', n + '.json') for n in ('unidades', 'comprobaciones')}
    doc = {n: json.load(open(r, encoding='utf-8')) for n, r in ruta.items()}
    U, C, km = doc['unidades']['unidades'], doc['comprobaciones'], superficies()
    por_nivel = collections.defaultdict(list)
    for c, u in U.items():
        por_nivel[u['l']].append((abs(u['km2'] / km[c] - 1), c, u['km2'], round(km[c], 5)))
        u['km2'] = round(km[c], 5)
    for nivel, xs in por_nivel.items():
        mayor = max(xs)
        print(f'{nivel}: {len(xs)} unidades, {sum(x[2] != x[3] for x in xs)} cambian, {sum(x[0] > 0.01 for x in xs)} en más del 1 %; '
              f'la que más, {mayor[1]} de {mayor[2]} a {mayor[3]} km² ({100 * (mayor[3] / mayor[2] - 1):+.1f} %)')
    # copias en comprobaciones.json
    for bloque in ('servicios_sociales', 'salud'):
        sup = C[bloque]['superficie_km2']
        for c in sup:
            if c in U:
                sup[c] = U[c]['km2']
            elif c == 'provincia':
                sup[c] = U['04']['km2']
    PJ = C['partidos_judiciales']
    PJ['superficie_km2'] = {'suma_municipios': {c: U[c]['km2'] for c in PJ['superficie_km2']['suma_municipios']}}
    for c, x in PJ['mjusticia_2026'].items():
        if c in U and 'km2' in x:
            x['km2'] = round(U[c]['km2'], 1)
    p = doc['unidades']['procedencia']
    p['fuente'] = p['fuente'].replace('Seccionado INE 2026 (SU.VectorStatisticalUnit), sin simplificar', 'Seccionado INE 2026')
    p['superficie'] = ('km², ETRS89-LAEA (EPSG:3035), de los polígonos de sección sin simplificar del fichero seccionado_2026.zip del INE; '
                       'las demás unidades, suma de sus secciones')
    # textos de las densidades que citan la superficie
    for n in ('den', 'cden', 'manifiesto'):
        ruta[n] = os.path.join(RAIZ, 'datos', n + '.json')
        doc[n] = json.load(open(ruta[n], encoding='utf-8'))
    for n in ('den', 'cden'):
        q = doc[n]['procedencia']
        q['derivado'] = q['derivado'].split(' Superficies de los polígonos')[0] + (
            ' Superficies de los polígonos de sección sin simplificar de los ficheros anuales del INE (seccionado_<año>.zip).')
    provincia = '(' + f'{U["04"]["km2"]:_.2f}'.replace('.', ',').replace('_', '.') + ' km²)'
    for o, c in ((doc['den']['procedencia']['provincia_publicada'], 'derivado'), (doc['manifiesto']['ficheros']['den'], 'nota_provincia')):
        o[c] = re.sub(r'\([\d.,]+ km²\)', provincia, o[c])
    if a.escribe:
        for n, r in ruta.items():
            with open(r, 'w', encoding='utf-8', newline='') as f:
                f.write(json.dumps(doc[n], ensure_ascii=False, separators=(',', ':')))
        print('escrito:', ', '.join(f'datos/{n}.json' for n in ruta))


if __name__ == '__main__':
    main()
