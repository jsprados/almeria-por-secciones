#!/usr/bin/env python3
"""Provincia publicada por el INE en el Atlas de distribución de renta de los hogares (ADRH).

Las tablas del Atlas que usa la página (30842 a 30850 y 37680) llegan hasta el municipio. El INE publica aparte los
resultados nacionales, por comunidades autónomas y provincias (tablas 53687 a 53696). Este script toma de ellas el
valor de la provincia de Almería para los indicadores que la página no agrega, porque necesitarían las rentas
individuales (índice de Gini, razón P80/P20 y mediana de la renta por unidad de consumo), y lo escribe como «dato» en
el nivel provincia de su fichero. Es el valor publicado, no un agregado de la página.

Los indicadores que ya llevan la provincia como agregado propio (rentas medias) solo se comparan con el valor publicado,
salvo con --sustituye-agregados: entonces la provincia pasa a ser también el valor del INE, y el agregado propio que había
(valores y cobertura) se guarda en procedencia.provincia_publicada.agregado_propio_anterior.

Uso:
  python3 integra_provincia.py <raíz del repositorio> TABLA=fichero.json [TABLA=fichero.json ...] --fecha AAAA-MM-DD
                               [--aportado AAAA-MM-DD] [--sustituye-agregados] [--simula]

  TABLA=fichero.json  respuesta de DATOS_TABLA/<TABLA>?tip=AM de la API del INE, entera o solo con las series de Almería
  --fecha             día de la consulta al INE (queda en la procedencia y en el manifiesto)
  --aportado          día en que se aportó el fichero (por omisión, el de la consulta)
  --simula            no escribe nada: solo dice lo que haría

Escribe datos/<indicador>.json, datos/manifiesto.json y datos/ficha.json (este último con la misma copia literal de
celdas que atlas-auditoria2/scripts/p6p10/build_ficha.py). Se puede repetir: si la provincia ya está y coincide, no cambia nada.
"""
import argparse
import datetime
import hashlib
import io
import json
import os
import sys

PROVINCIA = '04'
# nombre de la serie en el INE (variable «SALDOS CONTABLES») -> fichero de la página
INTEGRA = {
    'Índice de Gini': 'gini',
    'Distribución de la renta P80/P20': 'p8020',
    'Mediana de la renta por unidad de consumo': 'mduc',
}
COMPARA = {
    'Renta neta media por persona': 'rnp',
    'Renta neta media por hogar': 'rnh',
    'Media de la renta por unidad de consumo': 'ruc',
    'Renta bruta media por persona': 'rbp',
    'Renta bruta media por hogar': 'rbh',
    # tabla 53776, indicadores demográficos
    'Población': 'pob',
    'Edad media de la población': 'edad',
    'Porcentaje de población menor de 18 años': 'm18',
    'Porcentaje de población de 65 y más años': 'm65a',
    'Tamaño medio del hogar': 'thog',
    'Porcentaje de hogares unipersonales': 'unip',
    # tabla 53690, umbrales fijos (solo ambos sexos: la página no tiene esos indicadores por sexo)
    'Población con ingresos por unidad de consumo por debajo de 5.000 Euros': 'u5',
    'Población con ingresos por unidad de consumo por debajo de 7.500 Euros': 'u75',
    'Población con ingresos por unidad de consumo por debajo de 10.000 Euros': 'u10',
}
# variable del INE que nombra el indicador en cada familia de tablas
VARIABLES = ('SALDOS CONTABLES', 'Conceptos demógraficos', 'Distribución de la renta')
TEXTO = ('Provincia: valor que publica el INE en los resultados nacionales, por comunidades autónomas y provincias '
         'del Atlas; no es un agregado de la página.')
SCRIPT = 'atlas-provincia/scripts/integra_provincia.py'


def lee(ruta):
    with io.open(ruta, encoding='utf-8') as f:
        return json.load(f)


def escribe(ruta, obj):
    # misma forma que el resto de datos/: JSON compacto, UTF-8, sin salto final
    with io.open(ruta, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(obj, ensure_ascii=False, separators=(',', ':')))


def series_de_almeria(tabla, ruta):
    """{nombre del indicador: (código de serie, nombre de la serie, {año: valor})} de la provincia de Almería."""
    out = {}
    for s in lee(ruta):
        md = {m.get('T3_Variable'): m for m in s.get('MetaData', [])}
        if md.get('Provincias', {}).get('Codigo') != PROVINCIA:
            continue
        if md.get('Tipo de dato', {}).get('Nombre') != 'Dato base':
            continue
        if md.get('Sexo', {}).get('Nombre', 'Total') != 'Total':
            continue
        ind = next((md[v]['Nombre'] for v in VARIABLES if v in md), None)
        if not ind:
            raise SystemExit(f'{ruta}: la serie {s.get("COD")} no dice su indicador')
        val = {}
        for d in s['Data']:
            if d.get('T3_TipoDato') != 'Definitivo':
                raise SystemExit(f'{ruta}: {s["COD"]} {d.get("Anyo")} no es definitivo ({d.get("T3_TipoDato")})')
            if not isinstance(d.get('Valor'), (int, float)) or isinstance(d.get('Valor'), bool):
                raise SystemExit(f'{ruta}: {s["COD"]} {d.get("Anyo")} no trae valor numérico')
            val[int(d['Anyo'])] = d['Valor']
        if ind in out:
            raise SystemExit(f'{ruta}: dos series de Almería para «{ind}»')
        out[ind] = (s['COD'], s['Nombre'].strip(), val)
    if not out:
        raise SystemExit(f'{ruta}: no trae series de la provincia {PROVINCIA}')
    return out


def ficha(datos):
    """Copia literal de las celdas que muestra la pestaña Ficha (lógica de build_ficha.py), con los periodos que ya tenía."""
    act = lee(os.path.join(datos, 'ficha.json'))
    need = {f: x['periodos'] for f, x in act['procedencia']['ficheros'].items()}
    out = {'procedencia': {k: v for k, v in act['procedencia'].items() if k != 'ficheros'}, 'ficheros': {}}
    out['procedencia']['ficheros'] = {}
    for f, ys in sorted(need.items()):
        ruta = os.path.join(datos, f + '.json')
        F = lee(ruta)
        ids = [str(p['id']) for p in F['periodos']] if 'periodos' in F else [str(a) for a in F['anios']]
        ix = [ids.index(y) for y in ys]
        val = {lv: {c: [a[i] if i < len(a) else None for i in ix] for c, a in v.items()} for lv, v in F['valores'].items()}
        ca = F.get('cobertura_agregado')
        cat = None
        if ca:
            cat = {}
            for k, v in ca.items():
                if isinstance(v, dict) and v and all(isinstance(x, dict) for x in v.values()) and any(
                        any(y in ys for y in x.keys()) for x in v.values() if isinstance(x, dict)):
                    cat[k] = {c: {y: o for y, o in x.items() if y in ys} for c, x in v.items()}
                else:
                    cat[k] = v
        e = {'ids': ys, 'valores': val}
        if cat is not None:
            e['cobertura_agregado'] = cat
        out['ficheros'][f] = e
        with open(ruta, 'rb') as fb:
            out['procedencia']['ficheros'][f] = {'periodos': ys, 'sha256_origen': hashlib.sha256(fb.read()).hexdigest()}
    return out


def main(argv):
    ap = argparse.ArgumentParser(description='Provincia publicada por el INE en el Atlas (ADRH).', add_help=True)
    ap.add_argument('raiz')
    ap.add_argument('tablas', nargs='+', metavar='TABLA=fichero.json')
    ap.add_argument('--fecha', required=True)
    ap.add_argument('--aportado')
    ap.add_argument('--simula', action='store_true')
    ap.add_argument('--sustituye-agregados', action='store_true')
    o = ap.parse_args(argv)
    raiz, pares, fecha, aportado, simula = o.raiz, o.tablas, o.fecha, o.aportado or o.fecha, o.simula
    for x in (fecha, aportado):
        datetime.date.fromisoformat(x)
    if any('=' not in p for p in pares):
        ap.error('cada tabla va como TABLA=fichero.json')
    datos = os.path.join(raiz, 'datos')
    man = lee(os.path.join(datos, 'manifiesto.json'))
    cambios = 0
    por_tabla = {}
    for par in pares:
        tabla, ruta = par.split('=', 1)
        if not (tabla.isdigit() and len(tabla) == 5):
            raise SystemExit(f'«{tabla}» no es un número de tabla del INE')
        for ind, (cod, nombre, val) in sorted(series_de_almeria(tabla, ruta).items()):
            if ind in COMPARA:
                k = COMPARA[ind]
                D = lee(os.path.join(datos, k + '.json'))
                fila = D['valores'].get('provincia', {}).get(PROVINCIA)
                previo = D['procedencia'].get('provincia_publicada', {}).get('agregado_propio_anterior')
                if previo:
                    fila = previo['valores']
                if fila and not o.sustituye_agregados:
                    dif = [round(r[0] - val[a], 1) for a, r in zip(D['anios'], fila) if r[1] == 'dato' and a in val]
                    print(f'  {k}: ya lleva la provincia como agregado propio; no se toca. '
                          f'Agregado menos publicado ({tabla}, {cod}): de {min(dif):+g} a {max(dif):+g}')
                if not o.sustituye_agregados:
                    continue
            if ind not in INTEGRA and ind not in COMPARA:
                print(f'  {tabla}: «{ind}» no tiene fichero asignado; no se usa')
                continue
            k = INTEGRA.get(ind) or COMPARA[ind]
            ruta_k = os.path.join(datos, k + '.json')
            D = lee(ruta_k)
            anios = D['anios']
            falta = [a for a in anios if a not in val]
            if falta:
                raise SystemExit(f'{k}: la serie {cod} no trae {falta}')
            fila = [[val[a], 'dato'] for a in anios]
            ya = D['valores'].get('provincia', {}).get(PROVINCIA)
            anterior = D['procedencia'].get('provincia_publicada', {}).get('agregado_propio_anterior')
            if ya is not None and ya != fila and ind in COMPARA and anterior is None:
                ca = D.get('cobertura_agregado') or {}
                cob = ca.get('provincia', ca.get(PROVINCIA))
                anterior = {'valores': ya, 'cobertura': cob,
                            'nota': 'Agregado propio de la provincia que publicaba la página hasta el 15 de diciembre de 2026 '
                                    '(a partir de los municipios, regla 4); se sustituye por el valor del INE.'}
            elif ya is not None and ya != fila:
                raise SystemExit(f'{k}: ya tiene provincia y no coincide con {cod}; no se sobrescribe')
            proc = {
                'tabla': tabla, 'serie': cod, 'nombre_serie': nombre, 'consulta': fecha,
                'fichero_origen': (f'{tabla}.json (series de la provincia de Almería de la tabla {tabla}), aportado por el '
                                   f'usuario el {aportado}; comprobado contra DATOS_TABLA/{tabla} de la API del INE el {fecha}'),
                'texto': TEXTO, 'script': SCRIPT,
            }
            nuevo = json.loads(json.dumps(D))
            nuevo['valores'] = {'provincia': {PROVINCIA: fila}, **{n: v for n, v in D['valores'].items() if n != 'provincia'}}
            nuevo['procedencia']['niveles'] = ['provincia'] + [n for n in D['procedencia']['niveles'] if n != 'provincia']
            if anterior is not None:
                proc['agregado_propio_anterior'] = anterior
            nuevo['procedencia']['provincia_publicada'] = proc
            # cobertura de la provincia, en cualquiera de las dos formas (por nivel y año, o por código)
            for clave in ('provincia', PROVINCIA):
                if (nuevo.get('cobertura_agregado') or {}).get(clave) is not None:
                    del nuevo['cobertura_agregado'][clave]
            if nuevo != D:
                cambios += 1
                if not simula:
                    escribe(ruta_k, nuevo)
            print(f'  {k}: provincia {anios[0]}-{anios[-1]} = {[r[0] for r in fila]} ({tabla}, {cod})'
                  + ('' if nuevo != D else ' [ya estaba]'))
            mf = man['ficheros'][k]
            if mf.get('tabla_provincia') != tabla or mf.get('consulta_provincia') != fecha:
                mf['tabla_provincia'] = tabla
                mf['consulta_provincia'] = fecha
            por_tabla.setdefault(tabla, {'ficheros': set(), 'anios': anios})['ficheros'].add(k)
    a = man['fuentes']['adrh']
    for tabla, x in sorted(por_tabla.items()):
        ent = next((t for t in a['tablas'] if t['tabla'] == tabla), None)
        if ent is None:
            ent = {'tabla': tabla, 'ficheros': [], 'anios': x['anios'], 'agregado_propio': [], 'consulta': [], 'aportado': [],
                   'contenido': 'provincia: valor publicado por el INE (resultados nacionales, por comunidades autónomas y provincias)'}
            a['tablas'].append(ent)
        ent['ficheros'] = sorted(set(ent['ficheros']) | x['ficheros'])
        ent['consulta'] = sorted(set(ent['consulta']) | {fecha})
        ent['aportado'] = sorted(set(ent['aportado']) | {aportado})
    if por_tabla:
        a['consulta'] = sorted(set(a['consulta']) | {fecha})
        a['aportado'] = sorted(set(a.get('aportado') or []) | {aportado})
    man_txt = json.dumps(man, ensure_ascii=False, separators=(',', ':'))
    with io.open(os.path.join(datos, 'manifiesto.json'), encoding='utf-8') as f:
        if f.read() != man_txt:
            cambios += 1
            if not simula:
                escribe(os.path.join(datos, 'manifiesto.json'), man)
            print('  manifiesto.json: tablas', ', '.join(sorted(por_tabla)), 'y fecha de consulta', fecha)
    if not simula:
        nueva = ficha(datos)
        if nueva != lee(os.path.join(datos, 'ficha.json')):
            cambios += 1
            escribe(os.path.join(datos, 'ficha.json'), nueva)
            print('  ficha.json: regenerado')
    print(('Simulación: ' if simula else '') + f'{cambios} fichero(s) con cambios')


if __name__ == '__main__':
    main(sys.argv[1:])
