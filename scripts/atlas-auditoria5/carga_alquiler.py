#!/usr/bin/env python3
"""Primera carga del alquiler de vivienda (SERPAVI) desde la base de datos del Ministerio, 2011 en adelante.

Sustituye los ocho ficheros alq* que se construyeron con las consultas BADEA del IECA (2022-2024, y en municipio y
provincia solo 2024). Los valores salen de la cadena (construir/serpavi.py); aquí se escriben con su procedencia y se
rehace la fuente «alq» del manifiesto. Las actualizaciones siguientes las hace construir/actualiza.py.

Antes de escribir comprueba que ningún valor publicado cambia. Las diferencias admitidas son de estado o de motivo:
- número de inmuebles: 0 en la base del Ministerio donde el IECA pone «-» (dato nulo);
- municipio y provincia de 2022 y 2023, y municipios sin inmuebles en 2024, que la consulta del IECA no trae.

Uso: python3 scripts/atlas-auditoria5/carga_alquiler.py --salida <carpeta de construir/todo.py> [--escribe]
"""
import argparse
import collections
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, 'construir'))
import escritura  # noqa: E402
import manifiesto  # noqa: E402
import serpavi  # noqa: E402

INDICADORES = [f'alq{t}_{m}' for t in serpavi.TIPOS for m in serpavi.MEDIDAS]


def _lee(ruta):
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


def compara(k, nuevo, publicado):
    """Recuento de celdas por clase de cambio. Lanza ValueError si cambia o desaparece un valor publicado."""
    n = collections.Counter()
    for nivel, unidades in publicado['valores'].items():
        for c, fila in unidades.items():
            nueva = dict(zip(nuevo['anios'], nuevo['valores'][nivel][c]))
            for y, celda in zip(publicado['anios'], fila):
                x = nueva[y]
                if celda == x:
                    n['iguales'] += 1
                elif celda[1] == 'sin_dato' and (x[0] is None or (k.endswith('_n') and x[0] == 0) or nivel in ('municipio', 'provincia')):
                    n[f'{nivel}: sin_dato → {x[1]}' if x[1] != celda[1] else f'{nivel}: otro motivo'] += 1
                else:
                    raise ValueError(f'{k}, {nivel} {c} {y}: publicado {celda}, base del Ministerio {x}')
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--salida', required=True)
    ap.add_argument('--escribe', action='store_true')
    a = ap.parse_args()
    ruta = lambda k: os.path.join(RAIZ, 'datos', f'{k}.json')
    docs = {k: _lee(os.path.join(a.salida, 'datos', f'{k}.json')) for k in INDICADORES}
    contraste = collections.Counter()
    for k, d in docs.items():
        if _lee(ruta(k))['anios'][0] == docs[k]['anios'][0]:
            raise SystemExit(f'datos/{k}.json ya lleva la serie completa: esta carga solo se hace una vez')
        contraste.update(compara(k, d, _lee(ruta(k))))
    print(dict(contraste))
    man = _lee(ruta('manifiesto'))
    man['ficheros'].update({k: manifiesto.entrada(k, d) for k, d in docs.items()})
    F, p = man['fuentes']['alq'], docs['alqc_n']['procedencia']
    F.pop('consultas', None)
    F.update({'fuente': p['fuente'], 'organismo': p['organismo'], 'licencia': p['licencia'], 'pagina': p['pagina'],
              'contraste': {'IECA (SIMA), consultas BADEA': [104203, 113204, 121064, 102084, 87775]},
              'agregado_propio': docs['alqc_n']['anios']})
    serpavi.registra(man, docs['alqc_n'])
    com = _lee(ruta('comprobaciones'))
    com['ieca'].pop('alquiler', None)
    com['alquiler_contraste_ieca'] = {'anios': [2022, 2023, 2024], 'sha256': p['sha256_crudos'], 'celdas': sum(contraste.values()),
                                      'valores_distintos': 0, 'por_clase': dict(contraste)}
    if a.escribe:
        for k, d in docs.items():
            escritura.escribe(ruta(k), d)
        escritura.escribe(ruta('manifiesto'), man)
        escritura.escribe(ruta('comprobaciones'), com)
    print('escrito' if a.escribe else 'sin escribir', F['pie'])


if __name__ == '__main__':
    main()
