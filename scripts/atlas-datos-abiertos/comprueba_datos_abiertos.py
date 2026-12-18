#!/usr/bin/env python3
"""Almería por secciones · fase P06 (datos abiertos), paso 3 de 3.

Comprueba que el paquete de datos-abiertos/ reproduce datos/ y geo/ valor a valor, leyendo los dos lados por su
cuenta (no reutiliza nada de genera_datos_abiertos.py):
  1. cada celda de cada fichero de datos/ que entra en un bloque está en el CSV del bloque, una sola vez, con el
     mismo estado, la misma cifra (en «valor» si es dato, en «cota» si es cota) y la misma nota, y el CSV no trae
     filas de más;
  2. el perfil de población y los recuentos electorales, igual;
  3. cada GeoJSON tiene los mismos códigos y las mismas coordenadas que su geometría en geo/, y la mención del INE;
  4. las huellas y tamaños de datapackage.json coinciden con los ficheros;
  5. los códigos de casado.csv casan con su geometría (recuento informativo por fuente, nivel y periodo).
Sale con código 1 si falla 1 a 4. Uso, desde la raíz del repositorio:
  python3 scripts/atlas-datos-abiertos/comprueba_datos_abiertos.py [--informe datos-abiertos/comprobacion.json]
"""
import argparse, csv, gzip, hashlib, io, json, os, sys
from collections import defaultdict

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
DA = os.path.join(RAIZ, 'datos-abiertos')
COTAS = ('cota_inferior', 'cota_superior')
MENCION = 'Seccionado cedido por el Instituto Nacional de Estadística'


def lee(p):
    with open(os.path.join(RAIZ, p), encoding='utf-8') as fh:
        return json.load(fh)


def filas(ruta):
    with gzip.open(os.path.join(DA, ruta), 'rt', encoding='utf-8', newline='') as fh:
        yield from csv.DictReader(fh)


def igual(texto, v):
    if v is None:
        return texto == ''
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        try:
            return float(texto) == float(v)
        except ValueError:
            return False
    return texto == str(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--informe')
    opc = ap.parse_args()
    MAN = lee('datos/manifiesto.json')
    MF = MAN['ficheros']
    pkg = json.load(open(os.path.join(DA, 'datapackage.json'), encoding='utf-8'))
    dic = list(csv.DictReader(open(os.path.join(DA, 'diccionario.csv'), encoding='utf-8')))
    fallos, inf = [], {'bloques': {}, 'geometrias': {}, 'casado': []}

    def falla(m):
        if len(fallos) < 200:
            fallos.append(m)
        else:
            fallos[-1] = f'... y más fallos (se muestran 200)'

    # 4. huellas y tamaños
    for r in pkg['resources']:
        p = os.path.join(DA, r['path'])
        if not os.path.isfile(p):
            falla(f'datapackage: falta {r["path"]}'); continue
        h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if r.get('hash') != 'sha256:' + h:
            falla(f'datapackage: huella distinta en {r["path"]}')
        if r.get('bytes') != os.path.getsize(p):
            falla(f'datapackage: tamaño distinto en {r["path"]}')
    inf['recursos'] = len(pkg['resources'])

    def carga(f):
        p = MF.get(f, {}).get('paquete')
        if p:
            D = lee(f'datos/{p}.json')['indicadores'][f]
            return D, [str(x) for x in D['anios']]
        D = lee(f'datos/{f}.json')
        return D, ([str(x['id']) for x in D['periodos']] if D.get('periodos') else [str(x) for x in D['anios']])

    # 1. bloques: qué ficheros trae cada CSV según el diccionario
    por_bloque = defaultdict(list)
    for d in dic:
        if d['fichero_atlas'].startswith('datos/') and d['fichero_atlas'] not in ('datos/perfil.json', 'datos/elec/'):
            for b in d['bloques'].split():
                por_bloque[b].append(d['indicador'])
    cubiertos = set()
    for b, inds in sorted(por_bloque.items()):
        idx = {}
        dup = 0
        n_csv = 0
        for r in filas(f'datos/{b}.csv.gz'):
            n_csv += 1
            k = (r['indicador'], r['nivel'], r['codigo'], r['periodo'])
            if k in idx:
                dup += 1
            idx[k] = r
        if dup:
            falla(f'{b}: {dup} filas repetidas')
        n, est = 0, defaultdict(int)
        for f in inds:
            cubiertos.add(f)
            D, ids = carga(f)
            for lv, cc in D['valores'].items():
                for c, arr in cc.items():
                    for i, cell in enumerate(arr):
                        n += 1
                        v, e = cell[0], cell[1]
                        nota = cell[2] if len(cell) > 2 else ''
                        r = idx.get((f, lv, c, ids[i]))
                        if r is None:
                            falla(f'{b}: falta {f} {lv} {c} {ids[i]}'); continue
                        est[e] += 1
                        ok = r['estado'] == e and (r['nota'] == (nota if isinstance(nota, str) else json.dumps(nota, ensure_ascii=False)))
                        if e == 'dato':
                            ok = ok and igual(r['valor'], v) and r['cota'] == ''
                        elif e in COTAS:
                            ok = ok and igual(r['cota'], v) and r['valor'] == ''
                        else:
                            ok = ok and r['valor'] == '' and r['cota'] == '' and v is None
                        if not ok:
                            falla(f'{b}: distinto {f} {lv} {c} {ids[i]}: fichero {cell!r}, CSV valor={r["valor"]!r} cota={r["cota"]!r} estado={r["estado"]!r}')
        if n != n_csv:
            falla(f'{b}: {n_csv} filas en el CSV para {n} celdas en datos/')
        inf['bloques'][b] = {'ficheros': len(inds), 'celdas_datos': n, 'filas_csv': n_csv, 'por_estado': dict(est)}
    # ficheros de datos con valores que no entran en ningún bloque
    fuera = []
    for f, x in MF.items():
        if x.get('virtual') or f in cubiertos:
            continue
        fuera.append(f)
    inf['ficheros_del_manifiesto_fuera_de_los_bloques'] = sorted(fuera)
    for f in fuera:
        if f != 'perfil':
            falla(f'{f}: fichero del manifiesto que no está en ningún CSV')

    # 2a. perfil
    P = lee('datos/perfil.json')
    idx = {}
    for r in filas('datos/poblacion_perfil.csv.gz'):
        idx[(r['indicador'], r['categoria'], r['codigo'], r['periodo'])] = r['valor']
    n = 0
    for c, yy in P['u'].items():
        for y, d in yy.items():
            esp = []
            for sx, nom in ((0, 'hombres'), (1, 'mujeres')):
                esp += [(f'perfil_edad_{nom}', g, v) for g, v in zip(P['grupos'], d['p'][sx])]
            esp += [('perfil_nacionalidad', g, v) for g, v in zip(P['nacionalidades'], d['n'])]
            esp += [('perfil_total', '', d['t']), ('perfil_extranjeros', '', d['e'])]
            for k, g, v in esp:
                n += 1
                t = idx.get((k, g, c, y))
                if t is None or not igual(t, v):
                    falla(f'perfil: {k} {g} {c} {y}: fichero {v!r}, CSV {t!r}')
    if n != len(idx):
        falla(f'perfil: {len(idx)} filas para {n} celdas')
    inf['bloques']['poblacion_perfil'] = {'celdas_datos': n, 'filas_csv': len(idx)}

    # 2b. elecciones
    idx = {}
    for r in filas('datos/elecciones.csv.gz'):
        idx[(r['periodo'], r['nivel'], r['codigo'], r['indicador'], r['categoria'])] = r
    n = 0
    for fn in sorted(os.listdir(os.path.join(RAIZ, 'datos/elec'))):
        E = lee(f'datos/elec/{fn}')
        cid = E['convocatoria']['id']
        clave = lambda k: ('votos', k[2:]) if k.startswith('v_') else (k, '')
        bloquesv = list(E['valores'].items()) + ([('cera', E['cera'])] if E.get('cera') else [])
        for lv, cc in bloquesv:
            for c, arr in cc.items():
                for k, v in zip(E['campos'], arr):
                    n += 1
                    r = idx.get((cid, lv, c) + clave(k))
                    if r is None or r['estado'] != 'dato' or not igual(r['valor'], v):
                        falla(f'elecciones: {cid} {lv} {c} {k}: fichero {v!r}, CSV {None if r is None else r["valor"]!r}')
        for ck in ('sin_dato', 'no_procede'):
            for lv, cc in (E.get(ck) or {}).items():
                for c, motivo in cc.items():
                    for k in E['campos']:
                        n += 1
                        r = idx.get((cid, lv, c) + clave(k))
                        if r is None or r['estado'] != ck or r['valor'] != '' or r['nota'] != motivo:
                            falla(f'elecciones: {cid} {lv} {c} {k}: se esperaba {ck}')
    if n != len(idx):
        falla(f'elecciones: {len(idx)} filas para {n} celdas')
    inf['bloques']['elecciones'] = {'celdas_datos': n, 'filas_csv': len(idx)}

    # 3. geometrías
    origen = {}
    for nivel in ('seccion', 'distrito'):
        A = lee(f'geo/{nivel}_anual.json')
        for y, x in A['anios'].items():
            origen[f'{nivel}_{y}'] = [A['features'][i] for i in x['f']]
    for nivel, g in MAN['geometria'].items():
        if nivel in ('seccion', 'distrito'):
            origen[f'{nivel}_2026'] = lee(g['2026']['fichero'])['features']
        elif isinstance(g, dict) and g.get('fichero'):
            origen[f'{nivel}_{g["anio"]}'] = lee(g['fichero'])['features']
    escritas = sorted(x[:-8] for x in os.listdir(os.path.join(DA, 'geo')) if x.endswith('.geojson'))
    if escritas != sorted(origen):
        falla(f'geometrías: escritas {escritas} frente a origen {sorted(origen)}')
    for k in escritas:
        G = json.load(open(os.path.join(DA, 'geo', k + '.geojson'), encoding='utf-8'))
        if MENCION not in json.dumps(G.get('procedencia', {}), ensure_ascii=False):
            falla(f'geo/{k}: sin la mención del INE')
        a = {f['properties']['c']: f['geometry'] for f in origen.get(k, [])}
        b = {f['properties']['codigo']: f['geometry'] for f in G['features']}
        if len(G['features']) != len(origen.get(k, [])) or a != b:
            falla(f'geo/{k}: códigos o coordenadas distintos de geo/')
        inf['geometrias'][k] = len(b)

    # 5. casado de códigos (informativo): unidades con fila en el CSV frente a polígonos de la geometría
    codigos_geo = {k: {f['properties']['c'] for f in v} for k, v in origen.items()}
    for r in csv.DictReader(open(os.path.join(DA, 'casado.csv'), encoding='utf-8')):
        inf['casado'].append({**r, 'poligonos': len(codigos_geo.get(f"{r['nivel']}_{r['seccionado']}", []))})

    inf['fallos'] = fallos
    txt = '\n'.join(f"{b}: {x.get('celdas_datos')} celdas de datos/, {x.get('filas_csv')} filas en el CSV" for b, x in inf['bloques'].items())
    tot_c = sum(x.get('celdas_datos', 0) for x in inf['bloques'].values())
    tot_f = sum(x.get('filas_csv', 0) for x in inf['bloques'].values())
    txt += f'\nTotal: {tot_c} celdas, {tot_f} filas; {len(inf["geometrias"])} geometrías; {inf["recursos"]} recursos en datapackage.json; fallos: {len(fallos)}'
    inf['total'] = {'celdas': tot_c, 'filas': tot_f}
    if opc.informe:
        json.dump(inf, open(opc.informe, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(txt)
    for m in fallos:
        print('FALLO', m)
    sys.exit(1 if fallos else 0)


if __name__ == '__main__':
    main()
