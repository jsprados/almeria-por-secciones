"""Añade el seccionado de un año a los almacenes de geometría de la página (geo/seccion_anual.json y geo/distrito_anual.json),
con la misma simplificación que los que ya están: Douglas-Peucker de 0,00012 grados y cinco decimales en EPSG:4326; el
distrito, unión de sus secciones. Un polígono que el INE no ha cambiado (a menos de un centímetro) respecto al año anterior
o al siguiente del almacén no se repite: el año nuevo solo lo cita.

Uso: python3 geometria_anual.py CARPETA_DE_ZIPS REPO AÑO [AÑO…]
La carpeta necesita también los zips del año anterior y del siguiente del almacén. Con un año que ya está en él no escribe
nada: solo dice cuántos de sus polígonos se reproducen.
Escribe también datos/manifiesto.json (geometria y almacen_geometria). Después hay que añadir el mismo año a
construir/insumos/ con superficies.py y territorio_anual.py."""
import collections
import datetime
import json
import os
import sys

import shapely
from shapely.ops import unary_union

import seccionado_ine as si

NOTA = {'seccion': 'secciones, sin poligonos CSEC 000', 'distrito': 'distritos como union de sus secciones'}


def simplifica(g):
    return json.loads(shapely.to_geojson(shapely.set_precision(g.simplify(0.00012, preserve_topology=True), 1e-5)))


def originales(carpeta, y):
    """{nivel: {código: polígono del INE, en EPSG:25830}} y el nombre de cada municipio en el fichero del INE."""
    S = si.secciones(carpeta, y)
    por_distrito = collections.defaultdict(list)
    for c, (g, _) in S.items():
        por_distrito[c[:7]].append(g)
    return {'seccion': {c: g for c, (g, _) in sorted(S.items())},
            'distrito': {d: unary_union(gs) for d, gs in sorted(por_distrito.items())}}, {c[:5]: n for c, (_, n) in S.items()}


def capas(carpeta, y, vecinos):
    """Polígonos del año {nivel: {código: geometría simplificada, o el año vecino en el que es la misma}}."""
    G, municipios = originales(carpeta, y)
    V = {v: originales(carpeta, v)[0] for v in vecinos}
    igual = lambda a, b: b is not None and shapely.normalize(a).equals_exact(shapely.normalize(b), 0.01)
    return {nivel: {c: next((v for v in vecinos if igual(g, V[v][nivel].get(c))), None) or simplifica(si.proyecta(g, si.A_4326)) for c, g in gg.items()}
            for nivel, gg in G.items()}, municipios


def _compacto(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def main():
    carpeta, repo, *anios = sys.argv[1:]
    ruta = lambda *p: os.path.join(repo, *p)
    with open(ruta('datos', 'manifiesto.json'), encoding='utf-8') as f:
        man = json.load(f)
    alm = {}
    for nivel in NOTA:
        with open(ruta('geo', f'{nivel}_anual.json'), encoding='utf-8') as f:
            alm[nivel] = json.load(f)
    nombres = {x['properties']['m']: x['properties']['n'] for x in alm['seccion']['features']}
    nuevos = False
    for y in anios:
        hay = sorted(alm['seccion']['anios'])
        vecinos = [] if y in hay else [v for v in (max((h for h in hay if h < y), default=None), min((h for h in hay if h > y), default=None)) if v]
        por_nivel, municipios = capas(carpeta, y, vecinos)
        for nivel, G in por_nivel.items():
            A = alm[nivel]
            indice = {v: {A['features'][i]['properties']['c']: i for i in A['anios'][v]['f']} for v in vecinos or [y]}
            if not vecinos:
                iguales = sum(_compacto(G.get(c)) == _compacto(A['features'][i]['geometry']) for c, i in indice[y].items())
                print(f'{y} {nivel}: ya está; {iguales} de {len(indice[y])} polígonos se reproducen iguales; '
                      f'códigos {"iguales" if set(G) == set(indice[y]) else "distintos"}')
                continue
            antes, lista = len(A['features']), []
            for c, g in G.items():
                if g in vecinos:
                    lista.append(indice[g][c])
                    continue
                lista.append(len(A['features']))
                A['features'].append({'type': 'Feature', 'properties': {'c': c, 'm': c[:5], 'n': nombres.get(c[:5], municipios[c[:5]])}, 'geometry': g})
            fichero = f'geo/{nivel}_{y}.json'
            A['anios'][y] = {'fichero': fichero, 'procedencia': {
                'fuente': 'INE, seccionado censal anual (fichero nacional)', 'coleccion': f'Secciones_{y}', 'nivel': nivel, 'nota': NOTA[nivel],
                'simplificacion': 'Douglas-Peucker 0,00012 grados, 5 decimales',
                'consulta': datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(carpeta, f'seccionado_{y}.zip')), datetime.timezone.utc).date().isoformat(),
                'fichero_origen': si.URL.format(anio=y), 'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística'}, 'f': lista}
            man['geometria'][nivel][y] = {'fichero': fichero, 'coleccion': f'Secciones_{y}', 'nota': NOTA[nivel]}
            nuevos = True
            print(f'{y} {nivel}: {len(G)} polígonos, {len(A["features"]) - antes} nuevos en el almacén')
    if not nuevos:
        return
    # la página cita aparte los seccionados que salen de la API Features y los que salen del fichero nacional
    colecciones = man['geometria']['colecciones']
    colecciones['fichero_nacional'] = sorted({int(y) for y in alm['seccion']['anios']} - set(colecciones['anuales']))
    for nivel, A in alm.items():
        A['anios'] = dict(sorted(A['anios'].items()))
        man['geometria'][nivel] = dict(sorted(man['geometria'][nivel].items()))
        texto = _compacto(A)
        with open(ruta('geo', f'{nivel}_anual.json'), 'w', encoding='utf-8', newline='') as f:
            f.write(texto)
        man['almacen_geometria'][nivel].update({'anios': list(A['anios']), 'poligonos': sum(len(x['f']) for x in A['anios'].values()),
                                                'unicos': len(A['features']), 'bytes_despues': len(texto.encode())})
    with open(ruta('datos', 'manifiesto.json'), 'w', encoding='utf-8', newline='') as f:
        f.write(_compacto(man))


if __name__ == '__main__':
    main()
