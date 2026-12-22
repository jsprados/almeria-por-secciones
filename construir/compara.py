"""Comparación valor a valor y estado a estado de lo generado con datos/ de main.

Se comparan, para cada indicador, los años, los niveles, los códigos de cada
nivel y cada celda completa [valor, estado(, motivo)] de los años comunes. La
cobertura que declaran los agregados propios, que la página enseña, se compara
aparte, unidad a unidad. La procedencia no entra: son metadatos.
"""
import collections
import glob
import json
import os


def periodos(d):
    """Años del documento o, si no va por años (las ediciones de viviendas turísticas), identificadores de sus periodos."""
    return [p['id'] for p in d['periodos']] if d.get('periodos') else d['anios']


def indicadores(carpeta):
    """{indicador: documento} de una carpeta datos/, con los paquetes cruce_* desplegados."""
    out = {}
    for f in sorted(glob.glob(os.path.join(carpeta, '*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        if not isinstance(d, dict):
            continue
        if 'indicadores' in d and isinstance(d['indicadores'], dict):
            for k, x in d['indicadores'].items():
                out[k] = x
        elif isinstance(d.get('valores'), dict):
            out[os.path.basename(f)[:-5]] = d
    return out


def coberturas_distintas(a, b):
    """Unidades cuyos dos documentos no declaran la misma cobertura (miembros excluidos y población cubierta)."""
    a, b = a.get('cobertura_agregado') or {}, b.get('cobertura_agregado') or {}
    return sum((a.get(nv) or {}).get(c) != (b.get(nv) or {}).get(c)
               for nv in set(a) | set(b) for c in set(a.get(nv) or {}) | set(b.get(nv) or {}))


def compara(generados, main):
    """generados, main: {indicador: documento}. Devuelve el informe."""
    inf = {'indicadores_generados': len(generados), 'celdas_comparadas': 0, 'celdas_iguales': 0,
           'diferencias': 0, 'por_indicador': {}, 'tipos': collections.Counter(), 'ejemplos': {}}
    for k in sorted(generados):
        g = generados[k]
        m = main.get(k)
        r = {'celdas': 0, 'iguales': 0, 'diferencias': collections.Counter()}
        if m is None:
            r['diferencias']['indicador ausente en main'] += 1
        else:
            pg, pm = periodos(g), periodos(m)
            if pg != pm:
                r['diferencias']['años distintos'] += 1
            for nv in sorted(set(g['valores']) | set(m['valores'])):
                gv, mv = g['valores'].get(nv), m['valores'].get(nv)
                if gv is None or mv is None:
                    r['diferencias'][f'nivel {nv} solo en {"main" if gv is None else "lo generado"}'] += 1
                    continue
                for c in sorted(set(gv) | set(mv)):
                    if c not in gv or c not in mv:
                        r['diferencias'][f'{nv}: código solo en {"main" if c not in gv else "lo generado"}'] += 1
                        continue
                    ga, ma = dict(zip(pg, gv[c])), dict(zip(pm, mv[c]))
                    for y in sorted(set(pg) & set(pm)):
                        a, b = ga.get(y), ma.get(y)
                        r['celdas'] += 1
                        if a == b:
                            r['iguales'] += 1
                            continue
                        if a is None or b is None:
                            t = f'{nv}: celda solo en {"main" if a is None else "lo generado"}'
                        elif a[1] != b[1]:
                            t = f'{nv}: estado {b[1]} en main, {a[1]} generado'
                        elif a[0] != b[0]:
                            t = f'{nv}: valor distinto ({a[1]})'
                        else:
                            t = f'{nv}: motivo distinto ({a[1]})'
                        r['diferencias'][t] += 1
                        inf['ejemplos'].setdefault(f'{k} | {t}', {'codigo': c, 'anio': y, 'generado': a, 'main': b})
            n = coberturas_distintas(g, m)
            if n:
                r['diferencias']['cobertura declarada distinta (unidades)'] = n
        n = sum(r['diferencias'].values())
        inf['celdas_comparadas'] += r['celdas']
        inf['celdas_iguales'] += r['iguales']
        inf['diferencias'] += n
        for t, v in r['diferencias'].items():
            inf['tipos'][f'{k} | {t}'] += v
        inf['por_indicador'][k] = {'celdas': r['celdas'], 'iguales': r['iguales'], 'diferencias': dict(r['diferencias'])}
    inf['tipos'] = dict(inf['tipos'])
    return inf


def compara_perfil(g, m):
    """Perfil demográfico (datos/perfil.json): compara cada unidad y año entero."""
    inf = {'comparadas': 0, 'distintas': 0, 'anios_generados': g['procedencia']['anios'], 'ejemplos': []}
    for c in sorted(set(g['u']) | set(m['u'])):
        a, b = g['u'].get(c, {}), m['u'].get(c, {})
        for y in sorted(set(a) | set(b)):
            inf['comparadas'] += 1
            if a.get(y) != b.get(y):
                inf['distintas'] += 1
                if len(inf['ejemplos']) < 10:
                    inf['ejemplos'].append({'codigo': c, 'anio': y, 'total_generado': (a.get(y) or {}).get('t'), 'total_main': (b.get(y) or {}).get('t')})
    return inf


def _n(x):
    return f'{x:,}'.replace(',', '.')


# Fuentes de la cadena, como se nombran en los informes.
NOMBRE = {'adrh': 'Atlas de renta', 'censo': 'Censo Anual', 'ipva': 'Índice de precios del alquiler',
          'alq': 'Alquiler (SERPAVI)', 'vt': 'Viviendas turísticas', 'padron': 'Padrón continuo',
          'epabra': 'Indicadores por secciones del IECA (EPABRA)', 'sima': 'Nacionalidad por país del IECA (SIMA)'}


def pendiente(p):
    """Un dato de origen que la cadena no puede incorporar sola: un año o una edición nuevos, o una fuente entera."""
    return f'{NOMBRE[p["fuente"]]}, {p["anio"] or "la fuente entera, que queda como estaba"}: {p["motivo"]}'


def lista_pendientes(pendientes):
    return [f'- {pendiente(p)}' for p in pendientes]


def markdown(inf, fuera):
    L = ['# Informe de diferencias: cadena de datos/ frente a main', '',
         f'- Indicadores generados: {inf["indicadores_generados"]}',
         f'- Celdas comparadas: {_n(inf["celdas_comparadas"])}',
         f'- Celdas iguales (valor, estado y motivo): {_n(inf["celdas_iguales"])}',
         f'- Diferencias: {inf["diferencias"]}',
         f'- Perfil demográfico: {_n(inf["perfil"]["comparadas"])} unidades y años, {inf["perfil"]["distintas"]} distintos', '']
    if inf.get('altas'):
        L += ['## Años nuevos que entran', '', 'Los traen todas las tablas de la fuente, su seccionado está cargado y los códigos casan uno a uno.', '']
        for fuente, por_anio in inf['altas'].items():
            for y, u in por_anio.items():
                casado = '; '.join(f'{nv} {x["casadas"]} de {x["en_geometria"]}' for nv, x in u.items())
                L.append(f'- {NOMBRE[fuente]}, {y}: seccionado de {u["seccion"]["geometria"]}; {casado}')
        L.append('')
    if inf.get('pendientes'):
        L += ['## Pendiente', '', 'Datos de origen que la cadena no ha incorporado. Qué falta en cada caso:', '']
        L += lista_pendientes(inf['pendientes']) + ['']
    if inf['tipos']:
        L += ['## Diferencias', '', '| Indicador y tipo | Celdas | Ejemplo |', '|---|---:|---|']
        for t, v in sorted(inf['tipos'].items()):
            e = inf['ejemplos'].get(t)
            ej = f'{e["codigo"]} {e["anio"]}: main {e["main"]}, generado {e["generado"]}' if e else ''
            L.append(f'| {t} | {v} | {ej} |')
        L.append('')
    if fuera:
        L += ['## Ficheros de datos/ que la cadena no genera desde las tablas de origen', '', '| Fichero | Motivo |', '|---|---|']
        L += [f'| {k} | {v} |' for k, v in fuera.items()]
        L.append('')
    return '\n'.join(L)
