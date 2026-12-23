#!/usr/bin/env python3
"""Europeas del 9 de junio de 2024 por sección y distrito, que hasta la 1.5.0 solo llegaban a municipio y provincia.

Uso: python3 europeas_2024.py REPOSITORIO 07202406_MESA.zip SECCIONADOS [--escribe]
     (SECCIONADOS: carpeta con seccionado_2024.zip y seccionado_2025.zip, los ficheros nacionales del INE)

Por qué faltaban: de las 470 secciones con mesa, casan 462 con el seccionado del INE de 2024, el que tocaba (98,3 %, por debajo del
mínimo de 99,5 %). Casan 469 (99,79 %) con el de 2025, cuyos códigos son los de 2026, con los que se dibuja. La que sobra,
0407002001 (Oria), se suprimió al hacer ese seccionado y todo su territorio pasó a 0407001001: sus votos se suman a los de esta.

Lee el ZIP con scripts/atlas-p11/scripts/e2_interior.py, rehace las filas de sección y distrito con las candidaturas y los campos que
ya tiene datos/elec/e20240609.json y no escribe nada si falla algún control: huella del ZIP, códigos sin casar distintos de los
explicados, territorio absorbido, sumas de las secciones de cada municipio y electores por habitante de las secciones que cambiaron.
Los ámbitos propios los calcula después construir/ambitos.py --escribe."""
import argparse
import collections
import hashlib
import json
import os
import statistics
import subprocess
import sys
import tempfile
import zipfile

ID, AAMM, TIPO = 'e20240609', '2406', '07'
SUPRIMIDA, ABSORBE = '0407002001', '0407001001'
SECCIONADO, DIBUJA = 2025, 2026
TEXTO = (f'De las 470 secciones con mesa casan 469 con el seccionado de {SECCIONADO} (99,79 %), cuyos códigos son los de {DIBUJA}, con el que '
         f'se dibujan; con el de 2024 casan 462. La que sobra, {SUPRIMIDA} (Oria), se suprimió en el seccionado de {SECCIONADO} y todo su '
         f'territorio pasó a {ABSORBE}: sus votos se suman a los de esta sección')


def exige(condicion, texto):
    if not condicion:
        sys.exit(f'CONTROL FALLIDO: {texto}. No se escribe nada.')
    print('·', texto)


def lee(ruta):
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


def escribe(ruta, doc):
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))


def del_zip(repo, ruta):
    """Lo que saca e2_interior.py del ZIP: secciones, municipios, provincia y CERA."""
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(ruta) as z:
            for n in z.namelist():
                if n.upper().endswith('.DAT'):
                    with open(os.path.join(tmp, os.path.basename(n)), 'wb') as f:
                        f.write(z.read(n))
        salida = os.path.join(tmp, 'intermedio.json')
        subprocess.run([sys.executable, '-I', os.path.join(repo, 'scripts/atlas-p11/scripts/e2_interior.py'), tmp, AAMM, salida, TIPO],
                       check=True, stdout=subprocess.DEVNULL)
        return lee(salida)


def absorbida(carpeta, repo):
    """Porcentaje del territorio de la sección suprimida que está dentro de la que la absorbe."""
    sys.path.insert(0, os.path.join(repo, 'scripts', 'atlas-auditoria5'))
    import seccionado_ine as si
    P = {y: si.secciones(carpeta, y) for y in (2024, SECCIONADO)}
    a, b = P[2024][SUPRIMIDA][0], P[SECCIONADO][ABSORBE][0]
    return 100 * a.intersection(b).area / a.area, set(P[2024]), set(P[SECCIONADO])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('repositorio')
    ap.add_argument('zip')
    ap.add_argument('seccionados')
    ap.add_argument('--escribe', action='store_true')
    a = ap.parse_args()
    ruta = os.path.join(a.repositorio, 'datos', 'elec', ID + '.json')
    doc = lee(ruta)
    huella = hashlib.sha256(open(a.zip, 'rb').read()).hexdigest()
    exige(huella == doc['procedencia']['sha256'], 'el ZIP es el que se cargó en su día (misma huella SHA-256)')
    x = del_zip(a.repositorio, a.zip)
    exige(not x['anomalias'] and x['tipo'] == TIPO, f"{x['n_mesas']} mesas leídas sin anomalías")

    # casado de los códigos
    con_mesa = set(x['secciones'])
    pct, de_2024, de_2025 = absorbida(a.seccionados, a.repositorio)
    dibujadas = {f['properties']['c'] for f in lee(os.path.join(a.repositorio, 'geo', f'seccion_{DIBUJA}.json'))['features']}
    exige(de_2025 == dibujadas, f'el seccionado de {SECCIONADO} y el de {DIBUJA} tienen los mismos {len(dibujadas)} códigos')
    exige(con_mesa - dibujadas == {SUPRIMIDA} and not dibujadas - con_mesa,
          f'casan {len(con_mesa & dibujadas)} de {len(con_mesa)} secciones con mesa; con el seccionado de 2024, {len(con_mesa & de_2024)}')
    exige(pct > 99.99, f'{SUPRIMIDA} está entera dentro de {ABSORBE} ({pct:.2f} % de su superficie)')

    # filas
    campos, cc = doc['campos'], [c['codigo_interior'] for c in doc['candidaturas']]

    def fila(r):
        votos = [r['votos'].get(c, 0) for c in cc]
        if sum(votos) != r['vcand'] or set(r['votos']) - set(cc):
            sys.exit('CONTROL FALLIDO: los votos a candidaturas de una sección no suman su total')
        votantes = r['blancos'] + r['nulos'] + r['vcand']
        return [r['censo_ine'], votantes, r['nulos'], r['blancos'], r['vcand'], votantes - r['nulos']] + votos
    exige(campos == ['censo', 'votantes', 'nulos', 'blancos', 'votos_candidaturas', 'validos'] + [f'v_c{c}' for c in cc],
          f'{len(cc)} candidaturas, las mismas que ya tiene el fichero')
    suma = lambda filas: [sum(n) for n in zip(*filas)]
    F = {s: fila(r) for s, r in x['secciones'].items()}
    F[ABSORBE] = suma([F[ABSORBE], F.pop(SUPRIMIDA)])
    de = collections.defaultdict(list)
    for s in sorted(F):
        de[s[:5]].append(F[s])
        de[s[:7]].append(F[s])
    municipios = doc['valores']['municipio']
    exige({c for c in de if len(c) == 5} == set(municipios) and all(suma(de[m]) == f for m, f in municipios.items()),
          f'las secciones suman el resultado publicado en los {len(municipios)} municipios, en los {len(campos)} campos')
    exige(suma(F.values()) == doc['valores']['provincia']['04'], 'y el de la provincia, sin CERA')

    # las secciones de la elección son las del seccionado de 2025: electores entre población española a 1 de enero de cada año
    perfil, cambios = (lee(os.path.join(a.repositorio, 'datos', f)) for f in ('perfil.json', 'cambios_seccionado.json'))
    esp = lambda s, y: (lambda p: p['t'] - p['e'] if p else 0)(perfil['u'].get(s, {}).get(y))
    cambian = [s for s, k in cambios['niveles']['seccion'].items() if '2025' in k and s in F]
    razon = {y: sorted(F[s][0] / esp(s, y) for s in cambian if esp(s, y)) for y in ('2024', '2025')}
    iguales = [F[s][0] / esp(s, '2025') for s in F if s not in cambian]
    exige(razon['2025'][0] > 0.6 and razon['2024'][0] < 0.35,
          f"electores por español en las {len(cambian)} secciones que cambian de contorno o de código en 2025: de {razon['2025'][0]:.2f} a "
          f"{razon['2025'][-1]:.2f} con la población de 2025 y de {razon['2024'][0]:.2f} a {razon['2024'][-1]:.2f} con la de 2024 (mediana de las "
          f'demás, {statistics.median(iguales):.2f})')

    nuevos = {'distrito': {c: suma(ff) for c, ff in sorted(de.items()) if len(c) == 7}, 'seccion': dict(sorted(F.items()))}
    delante = lambda x, y: {**{k: x[k] for k in ('provincia', 'municipio')}, **y, **{k: v for k, v in x.items() if k not in ('provincia', 'municipio', *y)}}
    doc['valores'] = delante(doc['valores'], nuevos)
    doc['origen'] = delante(doc['origen'], {'distrito': 'suma de secciones', 'seccion': 'suma de mesas'})
    for nv in ('seccion', 'distrito'):
        doc.get('sin_dato', {}).pop(nv, None)
    if not doc.get('sin_dato', True):
        del doc['sin_dato']
    p = doc['procedencia']
    p['correcciones'] = [TEXTO]
    p['casado'] = {'seccionado': DIBUJA, 'ratio': round(100 * len(con_mesa & dibujadas) / len(con_mesa), 2),
                   'nota': f'Casa con el seccionado de {SECCIONADO}, de códigos idénticos a los de {DIBUJA}, con el que se dibuja.'}
    print(' y '.join(f'{len(v)} {n}' for n, v in (('distritos', nuevos['distrito']), ('secciones', nuevos['seccion']))),
          'escritos' if a.escribe else 'listos (sin --escribe no se guardan)')
    if a.escribe:
        escribe(ruta, doc)
        registra(a.repositorio, p['casado'])


def registra(repo, casado):
    """El casado de la convocatoria en datos/manifiesto.json."""
    ruta = os.path.join(repo, 'datos', 'manifiesto.json')
    man = lee(ruta)
    E = man['fuentes']['elec']
    for nv in ('seccion', 'distrito'):
        E['casado'][nv][ID] = {'seccionado': DIBUJA, 'fichero': f'geo/{nv}_{DIBUJA}.json', 'ratio': casado['ratio'] if nv == 'seccion' else 100.0,
                               'codigos_identicos': True, 'nota': casado['nota']}
    c = next(c for c in E['convocatorias'] if c['id'] == ID)
    c['seccionado'] = DIBUJA
    c['casado_txt'] = TEXTO
    escribe(ruta, man)


if __name__ == '__main__':
    main()
