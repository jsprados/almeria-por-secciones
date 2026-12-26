#!/usr/bin/env python3
"""Lleva a datos/ lo que la cadena (construir/todo.py) ha regenerado y difiere de lo publicado.

Uso:
  python3 construir/actualiza.py --salida <carpeta de todo.py> [--datos datos] [--escribe]
                                 [--informe <ruta sin extensión>]

Sin --escribe solo informa. Con --escribe, si algún indicador o el perfil demográfico cambian:
- cada indicador conserva su procedencia (textos de método, casado, notas) y actualiza solo «anios», «niveles»,
  «consulta», «modificado», «fichero_origen» y «sha256_crudos»; sustituye «anios», «valores» y, si la cadena la da,
  «cobertura_agregado». En los paquetes sustituye solo el indicador que cambia. Las viviendas turísticas, que van por
  ediciones, y los datos del IECA, que tienen una consulta por año, traen su procedencia entera de la cadena;
- datos/perfil.json, igual;
- datos/manifiesto.json: años, último año, consulta y agregados de cada indicador, de cada tabla y de la fuente, y
  el casado de los años y las ediciones nuevos;
- datos/comprobaciones.json: los controles que enseña Método (controles.py y los que calcula la cadena);
- los ámbitos propios de los datos que no rehace la cadena, si ha cambiado la pertenencia (ambitos.py);
- datos/ficha.json, datos/extremos.json y datos/zona.json, que repiten lo que hay en otros ficheros (compendios.py).

Salvaguardas (terminan con código 2 sin escribir nada):
- un nivel, un código o un año que está en datos/ y no en lo generado (la cadena no puede borrar lo publicado);
- un indicador generado que no existe en datos/ (uno nuevo entra a mano, con su procedencia y su texto de método).

Informe: <informe>.md y <informe>.json, con las celdas cambiadas por indicador y nivel, los años nuevos y su cobertura, lo
ya publicado que cambia o se queda sin valor, la huella de los valores que cambian y lo que queda para una persona: los
textos de la página que llevan escrito el último año.
"""
import argparse
import collections
import copy
import datetime
import hashlib
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import altas  # noqa: E402
import ambitos  # noqa: E402
import compara  # noqa: E402
import compendios  # noqa: E402
import controles  # noqa: E402
import ieca  # noqa: E402
import ipva  # noqa: E402
import manifiesto  # noqa: E402
import serpavi  # noqa: E402
import turisticas  # noqa: E402

NOMBRE = compara.NOMBRE


def _carga(ruta):
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


def _escribe(ruta, obj):
    with open(ruta, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(obj, ensure_ascii=False, separators=(',', ':')))


def donde(datos):
    """{indicador: (fichero, True si va en un paquete)} de datos/."""
    out = {}
    for f in sorted(os.listdir(datos)):
        if not f.endswith('.json') or f == 'manifiesto.json':
            continue
        d = _carga(os.path.join(datos, f))
        if isinstance(d, dict) and isinstance(d.get('indicadores'), dict):
            for k in d['indicadores']:
                out[k] = (f, True)
        elif isinstance(d, dict) and isinstance(d.get('valores'), dict):
            out[f[:-5]] = (f, False)
    return out


def cambios(g, m):
    """Celdas cambiadas por nivel y salvaguardas violadas."""
    cc, errores = collections.Counter(), []
    am, ag_ = compara.periodos(m), compara.periodos(g)
    perdidos = sorted(set(am) - set(ag_))
    if perdidos:
        errores.append('años publicados y no generados: ' + ', '.join(map(str, perdidos)))
    for nv, mv in m['valores'].items():
        gv = g['valores'].get(nv)
        if gv is None:
            errores.append(f'nivel {nv} publicado y no generado')
            continue
        faltan = sorted(set(mv) - set(gv))
        if faltan:
            errores.append(f'{nv}: {len(faltan)} códigos publicados y no generados (p. ej. {faltan[0]})')
    for nv, gv in g['valores'].items():
        mv = m['valores'].get(nv, {})
        for c, fila in gv.items():
            vieja = dict(zip(am, mv.get(c, [])))
            for y, celda in zip(ag_, fila):
                if vieja.get(y) != celda:
                    cc[nv] += 1
    return cc, errores


def _con_valor(celda):
    return celda is not None and celda[1] in ('dato', 'cota_inferior', 'cota_superior')


def revision(g, m):
    """Qué pasa con las celdas ya publicadas: cuántas tenían valor, cuántas cambian de valor, cuántas se quedan sin él (por el
    estado al que pasan) y cuántas lo ganan."""
    r, pg, pm = collections.Counter(), compara.periodos(g), compara.periodos(m)
    for nv, mv in m['valores'].items():
        for c, fila in mv.items():
            nueva = dict(zip(pg, g['valores'].get(nv, {}).get(c, [])))
            for y, antes in zip(pm, fila):
                ahora = nueva.get(y)
                if _con_valor(antes):
                    r['con_valor'] += 1
                    if not _con_valor(ahora):
                        r['pierden: ' + (ahora[1] if ahora else 'no generada')] += 1
                    elif ahora != antes:
                        r['distintas'] += 1
                elif _con_valor(ahora):
                    r['ganan'] += 1
    return r


def cobertura_nueva(g, m, nivel):
    """(año nuevo, unidades con valor, último año publicado, unidades con valor) del nivel, o None si no hay año nuevo."""
    nuevos = [y for y in compara.periodos(g) if y not in compara.periodos(m)]
    if not nuevos or nivel not in g['valores'] or nivel not in m['valores']:
        return None
    cuenta = lambda d, y: sum(_con_valor(f[compara.periodos(d).index(y)]) for f in d['valores'][nivel].values())
    y0, y1 = compara.periodos(m)[-1], nuevos[-1]
    return y1, cuenta(g, y1), y0, cuenta(m, y0)


def avisos_cobertura(cambiados, pub):
    """Un aviso por nivel y año nuevo con los indicadores que traen menos unidades con valor que en el último año publicado."""
    out = []
    for nivel, nombre in (('seccion', 'sección'), ('distrito', 'distrito'), ('municipio', 'municipio')):
        casos = collections.defaultdict(list)
        for k, d in cambiados.items():
            x = cobertura_nueva(d, pub[k], nivel)
            if x:
                casos[x[0], x[2]].append((x[1] - x[3], k, x[1], x[3]))
        for (y1, y0), xx in sorted(casos.items()):
            menos = sorted(x for x in xx if x[0] < 0)
            if menos:
                peores = '; '.join(f'{k}, {a} (en {y0}, {b})' for _, k, a, b in menos[:5])
                out.append(f'cobertura de {y1} por {nombre}: {len(menos)} de {len(xx)} indicadores tienen valor en menos unidades que en {y0}. '
                           f'Los que más pierden: {peores}')
    return out


def actualiza_documento(doc, g):
    """El documento publicado con los años y valores generados."""
    if g.get('periodos') or g['procedencia'].get('consultas_badea'):
        return copy.deepcopy(g)
    nuevo = copy.deepcopy(doc)
    nuevo['anios'], nuevo['valores'] = g['anios'], g['valores']
    nuevo.pop('cobertura_agregado', None)
    if g.get('cobertura_agregado'):
        nuevo['cobertura_agregado'] = g['cobertura_agregado']
    p, gp = nuevo['procedencia'], g['procedencia']
    p['anios'] = g['anios']
    p['niveles'] = [n for n in p.get('niveles', []) if n in g['valores']] + [n for n in g['valores'] if n not in p.get('niveles', [])]
    for c in ('consulta', 'modificado', 'fichero_origen', 'sha256_crudos'):
        if gp.get(c):
            p[c] = gp[c]
    return nuevo


def actualiza_manifiesto(man, cambiados, paquetes, perfil, consultas_ieca):
    """Entradas de los indicadores que cambian, y años, agregados y consultas de sus tablas y sus fuentes.
    perfil: procedencia del perfil demográfico generado, o None si no cambia. consultas_ieca: {fuente: {año: [números]}}."""
    fechas = collections.defaultdict(set)  # {(fuente, tabla): fechas de consulta nuevas}
    for k, d in cambiados.items():
        if d.get('periodos'):
            man['ficheros'][k] = manifiesto.entrada(k, d)
            continue
        e = man['ficheros'][k]
        if manifiesto.fuente_de(d):
            n = manifiesto.entrada(k, d, paquetes.get(k))
            for c in ('anios', 'agregado_propio', 'consulta') + (('tabla',) if 'consultas_badea' in d['procedencia'] else ()):
                e[c] = n[c]
            if 'consulta_provincia' in n:
                e['consulta_provincia'] = n['consulta_provincia']
            if n.get('periodos_sin_valor'):
                e['periodos_sin_valor'] = n['periodos_sin_valor']
            else:
                e.pop('periodos_sin_valor', None)
        else:  # índice de trayectoria: no es de una tabla del INE
            e['anios'] = d['anios']
        if 'ultimo' in e:
            e['ultimo'] = d['anios'][-1]
        for t in re.findall(r'\d{5,6}', e.get('tabla') or ''):
            if d['procedencia'].get('consulta'):
                fechas[e['fuente'], t].add(d['procedencia']['consulta'])
    if perfil:
        man['ficheros']['perfil'].update({'anios': perfil['anios'], 'ultimo': perfil['anios'][-1], 'consulta': perfil['consulta']})
        for t in perfil['tabla'].split(', '):
            fechas['censo', t].add(perfil['consulta'])
    for f in {e['fuente'] for k, e in man['ficheros'].items() if k in cambiados} | ({'censo'} if perfil else set()):
        F = man['fuentes'][f]
        if F.get('periodos'):
            continue  # la rehace registra()
        suyos = {k: e for k, e in man['ficheros'].items() if e.get('fuente') == f}
        for t in F.get('tablas', []):
            ks = [k for k in t.get('ficheros', []) if k in suyos]
            if not ks:
                continue
            for c in ('anios', 'agregado_propio'):
                if c in t:
                    t[c] = sorted({y for k in ks for y in suyos[k].get(c, [])})
            if fechas.get((f, t['tabla'])):
                t['consulta'] = sorted(fechas[f, t['tabla']])
        F['anios'] = sorted({y for e in suyos.values() for y in e['anios']})
        F['ultimo'] = F['anios'][-1]
        F['agregado_propio'] = sorted({y for e in suyos.values() for y in e.get('agregado_propio', [])})
        F['consulta'] = sorted({d for x in F.get('tablas', []) for d in x.get('consulta', [])} or set(F['consulta']))
    if 'ipva' in cambiados:
        ipva.registra(man, cambiados['ipva'])
    if 'alqc_n' in cambiados:
        serpavi.registra(man, cambiados['alqc_n'])
    if 'vtn' in cambiados:
        turisticas.registra(man, cambiados['vtn'])
    for fuente in ieca.NODO:
        fechas_f = {d['procedencia']['consulta'] for k, d in cambiados.items() if man['ficheros'][k]['fuente'] == fuente}
        if fechas_f:
            ieca.registra(man, fuente, fechas_f, consultas_ieca[fuente])


def textos_con_anio(anios):
    """[(fichero, línea, fragmento)] de los textos de la página que citan alguno de los años, escritos a mano."""
    patron, out = re.compile(r'\b(' + '|'.join(map(str, anios)) + r')\b'), []
    for ruta in ['index.html'] + sorted('js/' + f for f in os.listdir(os.path.join(RAIZ, 'js')) if f.endswith('.js')):
        with open(os.path.join(RAIZ, ruta), encoding='utf-8') as f:
            for n, linea in enumerate(f, 1):
                if linea.lstrip().startswith('//'):
                    continue
                for m in patron.finditer(linea):
                    out.append((ruta, n, linea[max(0, m.start() - 60):m.end() + 40].strip()))
    return out


def huella(cambiados, perfil_u, controles_u):
    """Huella de los valores que cambian, sin fechas: dos ejecuciones con los mismos datos dan la misma."""
    valores = {k: [compara.periodos(d), d['valores'], d.get('cobertura_agregado')] for k, d in cambiados.items()}
    partes = [valores, perfil_u] + ([controles_u] if controles_u else [])
    return hashlib.sha256(json.dumps(partes, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def _pierden(r):
    return sum(v for c, v in r.items() if c.startswith('pierden: '))


def revision_md(revisiones):
    """El apartado del informe sobre lo ya publicado que cambia, o nada si no cambia."""
    if not revisiones:
        return []
    n, total = (lambda x: f'{x:,}'.replace(',', '.')), collections.Counter()
    for r in revisiones.values():
        total.update(r)
    parte = f'{100 * total["distintas"] / max(1, total["con_valor"]):.1f}'.replace('.', ',')
    destinos = ', '.join(f'{c.split(": ")[1]} {n(v)}' for c, v in sorted(total.items()) if c.startswith('pierden: '))
    L = ['## Lo ya publicado que cambia', '',
         f'Los {len(revisiones)} indicadores tenían {n(total["con_valor"])} celdas con valor. Cambian de valor {n(total["distintas"])} ({parte} %), '
         f'se quedan sin él {n(_pierden(total))}{f" ({destinos})" if destinos else ""} y lo ganan {n(total["ganan"])}. Antes de fusionar hay que '
         'comprobar en la tabla de origen que es una revisión de la fuente y no un cambio de etiqueta, de unidad o de nota.', '']
    for titulo, cuantas in (('Cambian de valor', lambda r: r.get('distintas', 0)), ('Se quedan sin valor', _pierden)):
        casos = sorted((-cuantas(r) / r['con_valor'], k, cuantas(r), r['con_valor']) for k, r in revisiones.items() if r.get('con_valor') and cuantas(r))
        if casos:
            L.append(f'- {titulo} en {len(casos)} indicadores. Los que más: ' + '; '.join(f'{k}, {n(a)} de {n(b)}' for _, k, a, b in casos[:8]))
    return L + ['']


def informe_md(inf):
    L = [f'# Actualización de datos/ desde la cadena ({inf["fecha"]})', '',
         f'- Indicadores regenerados: {inf["indicadores_generados"]}',
         f'- Indicadores que cambian: {inf["indicadores_cambiados"]}',
         f'- Celdas que cambian: {inf["celdas_cambiadas"]}',
         f'- Perfil demográfico: {inf["perfil_cambiado"]} unidades y años distintos',
         f'- Controles que cambian en comprobaciones.json: {", ".join(inf["controles_cambiados"]) or "ninguno"}',
         f'- Escrito en datos/: {"sí" if inf["escrito"] else "no"}']
    if inf['rehechos']:
        L.append(f'- Ficheros derivados rehechos: {", ".join(inf["rehechos"])}')
    L.append('')
    if inf['errores']:
        L += ['## Salvaguardas (no se escribe nada)', ''] + [f'- {k}: {"; ".join(v)}' for k, v in sorted(inf['errores'].items())] + ['']
    L += revision_md(inf['revisiones'])
    if inf['altas']:
        L += ['## Años nuevos', '', 'Los traen todas las tablas de la fuente y sus códigos casan uno a uno con el seccionado cargado.', '']
        for f, por_anio in inf['altas'].items():
            for y, u in por_anio.items():
                L.append(f'- {NOMBRE[f]}, {y}: seccionado de {u["seccion"]["geometria"]}; ' + '; '.join(
                    f'{nv} {x["casadas"]} de {x["en_geometria"]}' for nv, x in u.items()))
        L.append('')
    if inf['pendientes']:
        L += ['## Pendiente', ''] + compara.lista_pendientes(inf['pendientes']) + ['']
    if inf['avisos']:
        L += ['## Para revisar', ''] + [f'- {a}' for a in inf['avisos']] + ['']
    if inf['textos']:
        L += ['## Textos de la página con el año anterior escrito', '',
              'La página toma los años del manifiesto, pero estas líneas citan a mano el que era el último. Hay que leerlas: '
              'algunas hablan de otra fuente o de un hecho de ese año y no cambian.', '']
        L += [f'- `{f}:{n}` … {t} …' for f, n, t in inf['textos']] + ['']
    if inf['cambios']:
        filas = collections.defaultdict(list)  # los que cambian igual van juntos: un año nuevo toca más de cien indicadores
        for k, r in sorted(inf['cambios'].items()):
            niv = ', '.join([f'{n} {v}' for n, v in sorted(r['por_nivel'].items())]
                            + ([f'cobertura declarada de {r["cobertura"]} unidades'] if r['cobertura'] else []))
            antes, despues = r['anios_antes'], r['anios_despues']
            anios = '' if antes == despues else f'{antes[0]} a {antes[-1]} ({len(antes)}) → {despues[0]} a {despues[-1]} ({len(despues)})'
            filas[r['celdas'], niv, anios].append(k)
        L += ['## Cambios', '', '| Indicadores | Celdas de cada uno | Por nivel | Años |', '|---|---:|---|---|']
        L += [f'| {", ".join(ks)} | {celdas} | {niv} | {anios} |' for (celdas, niv, anios), ks in filas.items()] + ['']
    return '\n'.join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--salida', required=True)
    ap.add_argument('--datos', default=os.path.join(RAIZ, 'datos'))
    ap.add_argument('--escribe', action='store_true')
    ap.add_argument('--informe', default='informe_actualizacion')
    a = ap.parse_args()

    cadena = _carga(os.path.join(a.salida, 'informe_diferencias.json'))
    nuevas = {f: {int(y): u for y, u in x.items()} for f, x in cadena['altas'].items()}
    gen, pub, loc = compara.indicadores(os.path.join(a.salida, 'datos')), compara.indicadores(a.datos), donde(a.datos)
    cambiados, errores, resumen, revisiones = {}, {}, {}, {}
    for k in sorted(gen):
        if k not in pub:
            errores[k] = ['indicador generado que no existe en datos/']
            continue
        cc, err = cambios(gen[k], pub[k])
        if err:
            errores[k] = err
        antes, despues = compara.periodos(pub[k]), compara.periodos(gen[k])
        cobertura = compara.coberturas_distintas(gen[k], pub[k])
        if cc or cobertura or antes != despues:
            cambiados[k] = actualiza_documento(pub[k], gen[k])
            r = revision(gen[k], pub[k])
            if set(r) - {'con_valor'}:
                revisiones[k] = dict(r)
            resumen[k] = {'celdas': sum(cc.values()), 'por_nivel': dict(cc), 'cobertura': cobertura, 'anios_antes': antes,
                          'anios_despues': despues, 'fichero': loc[k][0]}
    perfil, perfil_g = (_carga(os.path.join(c, 'perfil.json')) for c in (a.datos, os.path.join(a.salida, 'datos')))
    dif_perfil = compara.compara_perfil(perfil_g, perfil)
    if set(perfil['u']) - set(perfil_g['u']) or set(perfil['procedencia']['anios']) - set(perfil_g['procedencia']['anios']):
        errores['perfil'] = ['unidades o años publicados y no generados']

    man = _carga(os.path.join(a.datos, 'manifiesto.json'))
    comprobaciones = _carga(os.path.join(a.datos, 'comprobaciones.json'))
    dif_controles = {b: x for b, x in cadena['comprobaciones'].items() if comprobaciones.get(b) != x}
    antes = {f: man['fuentes'][f]['ultimo'] for f in nuevas}
    inf = {'fecha': datetime.date.today().isoformat(), 'indicadores_generados': len(gen), 'indicadores_cambiados': len(cambiados),
           'celdas_cambiadas': sum(r['celdas'] for r in resumen.values()), 'perfil_cambiado': dif_perfil['distintas'],
           'controles_cambiados': sorted(dif_controles),
           'cambios': resumen, 'revisiones': revisiones, 'errores': errores, 'altas': nuevas, 'pendientes': cadena['pendientes'],
           'avisos': avisos_cobertura(cambiados, pub), 'rehechos': [],
           'textos': textos_con_anio(sorted(set(antes.values()))) if antes else [], 'escrito': False,
           'huella': huella(cambiados, perfil_g['u'] if dif_perfil['distintas'] else None, dif_controles)}

    if a.escribe and not errores and (cambiados or dif_perfil['distintas'] or dif_controles):
        # todo en memoria hasta tenerlo completo: un fallo a mitad no deja datos/ a medio escribir
        escrito, indicadores = {}, {**pub, **cambiados}
        for k, d in cambiados.items():
            f, en_paquete = loc[k]
            if en_paquete:
                escrito.setdefault(f, _carga(os.path.join(a.datos, f)))['indicadores'][k] = d
            else:
                escrito[f] = d
        if dif_perfil['distintas']:
            perfil['u'] = perfil_g['u']
            for c in ('anios', 'consulta', 'fichero_origen', 'sha256_crudos'):
                perfil['procedencia'][c] = perfil_g['procedencia'][c]
            perfil['procedencia']['niveles'] = list(indicadores['cpob']['valores'])
            escrito['perfil.json'] = perfil
        altas.registra(man, nuevas)
        actualiza_manifiesto(man, cambiados, {k: f[:-5] for k, (f, en_paquete) in loc.items() if en_paquete},
                             perfil_g['procedencia'] if dif_perfil['distintas'] else None, cadena['consultas_ieca'])
        sensibilidad = cadena['sensibilidad_trayectoria']
        if sensibilidad['generada'] != sensibilidad['main']:
            man['ficheros']['ittipo']['sensibilidad'] = sensibilidad['generada']
        inf['avisos'] += controles.rehace(comprobaciones, indicadores, man, altas.dibujados(RAIZ), nuevas)
        comprobaciones.update(dif_controles)
        escrito.update({'manifiesto.json': man, 'comprobaciones.json': comprobaciones})
        for f, d in escrito.items():
            _escribe(os.path.join(a.datos, f), d)
        inf['rehechos'] = (['manifiesto.json', 'comprobaciones.json'] + ambitos.rehace(os.path.dirname(os.path.abspath(a.datos)), True)
                           + [n for n, v in compendios.rehace(a.datos, True).items() if v])
        inf['escrito'] = True

    with open(a.informe + '.json', 'w', encoding='utf-8') as f:
        json.dump(inf, f, ensure_ascii=False, indent=1)
    with open(a.informe + '.md', 'w', encoding='utf-8') as f:
        f.write(informe_md(inf) + '\n')
    print(f'cambian {inf["indicadores_cambiados"]} indicadores, {inf["celdas_cambiadas"]} celdas; perfil {inf["perfil_cambiado"]}; controles {len(dif_controles)}; '
          f'años nuevos {sum(len(x) for x in nuevas.values())}; salvaguardas {len(errores)}; escrito {inf["escrito"]}')
    return 2 if errores else 0


if __name__ == '__main__':
    sys.exit(main())
