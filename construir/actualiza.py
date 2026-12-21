#!/usr/bin/env python3
"""Lleva a datos/ lo que la cadena (construir/todo.py) ha regenerado y difiere de lo publicado.

Uso:
  python3 construir/actualiza.py --salida <carpeta de todo.py> [--datos datos] [--escribe]
                                 [--informe <ruta sin extensión>]

Sin --escribe solo informa. Con --escribe, para cada indicador cuyos años o valores
cambian:
- conserva la procedencia de datos/ (textos de método, casado, notas) y actualiza
  solo «anios», «niveles», «consulta», «fichero_origen» y «sha256_crudos»;
- sustituye «anios», «valores» y, si la cadena la da, «cobertura_agregado»;
- en los paquetes (cruce_*) sustituye solo el indicador que cambia;
- en datos/manifiesto.json actualiza «anios», «ultimo» y «consulta» del fichero.

Salvaguardas (terminan con código 2 sin escribir nada):
- un nivel o un código que está en datos/ y no en lo generado (la cadena no puede
  borrar unidades publicadas);
- un indicador generado que no existe en datos/ (un indicador nuevo entra a mano,
  con su procedencia y su texto de método).

Informe: <informe>.md y <informe>.json con las celdas cambiadas por indicador y nivel.
"""
import argparse
import collections
import copy
import datetime
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import compara  # noqa: E402


def _carga(ruta):
    return json.load(open(ruta, encoding='utf-8'))


def _escribe(ruta, obj):
    with open(ruta, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(obj, ensure_ascii=False, separators=(',', ':')))


def donde(datos):
    """{indicador: (fichero, paquete o None)} de datos/."""
    out = {}
    for f in sorted(os.listdir(datos)):
        if not f.endswith('.json') or f == 'manifiesto.json':
            continue
        d = _carga(os.path.join(datos, f))
        if isinstance(d, dict) and isinstance(d.get('indicadores'), dict):
            for k in d['indicadores']:
                out[k] = (f, k)
        elif isinstance(d, dict) and isinstance(d.get('valores'), dict):
            out[f[:-5]] = (f, None)
    return out


def cambios(g, m):
    """Celdas cambiadas por nivel y salvaguardas violadas."""
    cc, errores = collections.Counter(), []
    for nv, mv in m['valores'].items():
        gv = g['valores'].get(nv)
        if gv is None:
            errores.append(f'nivel {nv} publicado y no generado')
            continue
        faltan = sorted(set(mv) - set(gv))
        if faltan:
            errores.append(f'{nv}: {len(faltan)} códigos publicados y no generados (p. ej. {faltan[0]})')
    am, ag_ = m['anios'], g['anios']
    for nv, gv in g['valores'].items():
        mv = m['valores'].get(nv, {})
        for c, fila in gv.items():
            vieja = dict(zip(am, mv.get(c, [])))
            for y, celda in zip(ag_, fila):
                if vieja.get(y) != celda:
                    cc[nv] += 1
    return cc, errores


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--salida', required=True)
    ap.add_argument('--datos', default=os.path.join(os.path.dirname(AQUI), 'datos'))
    ap.add_argument('--escribe', action='store_true')
    ap.add_argument('--informe', default='informe_actualizacion')
    a = ap.parse_args()

    gen = compara.indicadores(os.path.join(a.salida, 'datos'))
    pub = compara.indicadores(a.datos)
    loc = donde(a.datos)
    cambiados, errores, resumen = {}, {}, {}
    for k in sorted(gen):
        if k not in pub:
            errores[k] = ['indicador generado que no existe en datos/']
            continue
        g, m = gen[k], pub[k]
        cc, err = cambios(g, m)
        if err:
            errores[k] = err
        if cc or g['anios'] != m['anios']:
            cambiados[k] = (g, m)
            resumen[k] = {'celdas': sum(cc.values()), 'por_nivel': dict(cc),
                          'anios_antes': m['anios'], 'anios_despues': g['anios'],
                          'fichero': loc[k][0]}

    hoy = datetime.date.today().isoformat()
    inf = {'fecha': hoy, 'indicadores_generados': len(gen), 'indicadores_cambiados': len(cambiados),
           'celdas_cambiadas': sum(r['celdas'] for r in resumen.values()), 'cambios': resumen, 'errores': errores,
           'escrito': False}

    if a.escribe and not errores and cambiados:
        man_ruta = os.path.join(a.datos, 'manifiesto.json')
        man = _carga(man_ruta)
        ficheros = collections.defaultdict(list)
        for k in cambiados:
            ficheros[loc[k][0]].append(k)
        for f, ks in ficheros.items():
            ruta = os.path.join(a.datos, f)
            doc = _carga(ruta)
            for k in ks:
                g, _ = cambiados[k]
                dst = doc['indicadores'][k] if loc[k][1] else doc
                nuevo = copy.deepcopy(dst)
                nuevo['anios'] = g['anios']
                nuevo['valores'] = g['valores']
                if 'cobertura_agregado' in g:
                    nuevo['cobertura_agregado'] = g['cobertura_agregado']
                p, gp = nuevo['procedencia'], g['procedencia']
                p['anios'] = g['anios']
                p['niveles'] = [n for n in p.get('niveles', []) if n in g['valores']] + \
                    [n for n in g['valores'] if n not in p.get('niveles', [])]
                for c in ('consulta', 'fichero_origen', 'sha256_crudos'):
                    if gp.get(c):
                        p[c] = gp[c]
                if loc[k][1]:
                    doc['indicadores'][k] = nuevo
                else:
                    doc = nuevo
                e = man['ficheros'].get(k)
                if e:
                    e['anios'] = g['anios']
                    e['ultimo'] = g['anios'][-1]
                    if gp.get('consulta'):
                        e['consulta'] = gp['consulta']
            _escribe(ruta, doc)
        _escribe(man_ruta, man)
        inf['escrito'] = True

    with open(a.informe + '.json', 'w', encoding='utf-8') as f:
        json.dump(inf, f, ensure_ascii=False, indent=1)
    L = [f'# Actualización de datos/ desde la cadena ({hoy})', '',
         f'- Indicadores regenerados: {inf["indicadores_generados"]}',
         f'- Indicadores que cambian: {inf["indicadores_cambiados"]}',
         f'- Celdas que cambian: {inf["celdas_cambiadas"]}',
         f'- Escrito en datos/: {"sí" if inf["escrito"] else "no"}', '']
    if errores:
        L += ['## Salvaguardas (no se escribe nada)', ''] + [f'- {k}: {"; ".join(v)}' for k, v in sorted(errores.items())] + ['']
    if resumen:
        L += ['## Cambios', '', '| Indicador | Fichero | Celdas | Por nivel | Años |', '|---|---|---:|---|---|']
        for k, r in sorted(resumen.items()):
            niv = ', '.join(f'{n} {v}' for n, v in sorted(r['por_nivel'].items()))
            anios = '' if r['anios_antes'] == r['anios_despues'] else f'{r["anios_antes"][-1]} → {r["anios_despues"][-1]}'
            L.append(f'| {k} | {r["fichero"]} | {r["celdas"]} | {niv} | {anios} |')
    with open(a.informe + '.md', 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')
    print(f'cambian {inf["indicadores_cambiados"]} indicadores, {inf["celdas_cambiadas"]} celdas; '
          f'salvaguardas {len(errores)}; escrito {inf["escrito"]}')
    return 2 if errores else 0


if __name__ == '__main__':
    sys.exit(main())
