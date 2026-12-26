#!/usr/bin/env python3
"""Compendios de datos/ que repiten o resumen lo que hay en otros ficheros: ficha.json, extremos.json y zona.json.

Se rehacen enteros a partir de datos/ y de construir/insumos/, sin tablas de origen. Hay que rehacerlos cada vez que
cambia un indicador: si no, la pestaña Ficha sigue enseñando la cifra anterior y Método cuenta mal las cotas.
Lo llama construir/actualiza.py al terminar; el comprobador (regla E15) avisa si no están al día.

- ficha.json: copia literal de las celdas del último año de los ficheros que usa la pestaña Ficha, en
  todos sus niveles. No calcula nada. Antes, scripts/atlas-p10-eracis/nivel/e_ficha.py.
- extremos.json: por fichero, nivel y año con alguna cota del INE, tope del IECA o agregado propio acotado por ellas, si todas
  las cotas caen fuera del intervalo publicado (excepción D2). Antes, scripts/atlas-p22-selector/scripts/d2_extremos.py,
  que solo leía ficheros sueltos: aquí entran también los indicadores que van en paquetes.
- zona.json: para la zona a medida, en cada seccionado con el que casa el Atlas de renta o el Censo Anual, qué parte de la
  población de cada sección vive en cada sección de hoy y qué superficie tiene.

Uso: python3 construir/compendios.py [--datos datos] [--escribe]
Sin --escribe solo compara. Códigos de salida: 0 al día (o escritos), 1 desfasados, 2 error.
"""
import argparse
import hashlib
import json
import os
import sys

import contornos
import densidad

# Ficheros que lee la pestaña Ficha (constante FICHA de js/barra.js: pob, ext, edad, cm65, rnp, mduc, gini, r60 y u10).
# Población, extranjeros y 65 y más años se leen del Censo, que llega más lejos que el Atlas.
FICHA = ['cext', 'cm65', 'cpob', 'edad', 'gini', 'mduc', 'r60', 'rnp', 'u10']
NIVELES_FUENTE = ['seccion', 'distrito', 'municipio']  # los que publica la fuente, salvo que el fichero declare cómo se agregan
INSUMOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'insumos')


def _lee(ruta):
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


def _escribe(ruta, obj):
    with open(ruta, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(obj, ensure_ascii=False, separators=(',', ':')))


def _periodos(d):
    return [str(p['id']) for p in d['periodos']] if d.get('periodos') else [str(a) for a in d['anios']]


def ficha(datos):
    """Extracto de la Ficha: las celdas del último año de cada fichero, copiadas tal cual."""
    doc = {'procedencia': {
        'contenido': 'Extracto de los ficheros de datos para la pestaña Ficha: las celdas (valor, estado y nota) del periodo que la '
                     'ficha muestra en cada nivel, copiadas sin cambios. No es una fuente nueva: cada fichero conserva su '
                     'procedencia y sus notas.',
        'derivado': 'copia literal, rehecha con construir/compendios.py; el comprobador (E15) la contrasta celda a celda con cada fichero',
        'ficheros': {}}, 'ficheros': {}}
    for f in sorted(FICHA):
        ruta = os.path.join(datos, f + '.json')
        d = _lee(ruta)
        ids = _periodos(d)
        y, i = ids[-1], len(ids) - 1
        e = {'ids': [y], 'valores': {nv: {c: [fila[i] if i < len(fila) else None] for c, fila in us.items()}
                                     for nv, us in d['valores'].items()}}
        cob = d.get('cobertura_agregado')
        if cob:
            e['cobertura_agregado'] = {}
            for k, v in cob.items():
                anual = isinstance(v, dict) and v and all(isinstance(x, dict) for x in v.values()) and any(y in x for x in v.values())
                e['cobertura_agregado'][k] = {c: {a: o for a, o in x.items() if a == y} for c, x in v.items()} if anual else v
        doc['ficheros'][f] = e
        with open(ruta, 'rb') as b:
            doc['procedencia']['ficheros'][f] = {'periodos': [y], 'sha256_origen': hashlib.sha256(b.read()).hexdigest()}
    return doc


def _indicadores(datos):
    """(indicador, documento) de datos/, sueltos y dentro de paquetes, por orden alfabético."""
    out = {}
    for n in sorted(os.listdir(datos)):
        if not n.endswith('.json') or n in ('manifiesto.json', 'ficha.json', 'extremos.json'):
            continue
        d = _lee(os.path.join(datos, n))
        if not isinstance(d, dict):
            continue
        if isinstance(d.get('indicadores'), dict):
            out.update({k: x for k, x in d['indicadores'].items() if isinstance(x, dict) and 'valores' in x})
        elif isinstance(d.get('valores'), dict) and ('anios' in d or 'periodos' in d):
            out[n[:-5]] = d
    return sorted(out.items())


def _numero(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def extremos(datos):
    """Recuento D2 de cotas por fichero, nivel y periodo, aparte las que publica la fuente y las de los agregados propios."""
    comb, acotadas, leidos, huella = [], {False: 0, True: 0}, 0, hashlib.sha256()
    for f, d in _indicadores(datos):
        leidos += 1
        huella.update(f.encode() + b'\0' + json.dumps(d['valores'], ensure_ascii=False, separators=(',', ':')).encode() + b'\0')
        for nv, us in d['valores'].items():
            propio = nv not in NIVELES_FUENTE or nv in (d.get('cobertura_agregado') or {})
            for i, p in enumerate(_periodos(d)):
                pub, ci, cs = [], [], []
                for c, fila in us.items():
                    r = fila[i] if i < len(fila) else None
                    if not r or not _numero(r[0]):
                        continue
                    {'dato': pub, 'cota_inferior': ci, 'cota_superior': cs}.get(r[1], []).append((c, r[0]))
                if not ci and not cs:
                    continue
                acotadas[propio] += len(ci) + len(cs)
                vs = [v for _, v in pub]
                mn, mx = (min(vs), max(vs)) if vs else (None, None)
                mal = [c for c, v in ci if mn is None or v > mn] + [c for c, v in cs if mx is None or v < mx]
                comb.append({'fichero': f, 'nivel': nv, 'propio': propio, 'anio': int(p) if p.isdigit() else p, 'publicados': len(pub),
                             'minimo_publicado': mn, 'maximo_publicado': mx, 'cotas_inferiores': len(ci), 'cotas_superiores': len(cs),
                             'mayor_cota_inferior': max((v for _, v in ci), default=None),
                             'menor_cota_superior': min((v for _, v in cs), default=None),
                             'cumple': mn is not None and not mal,
                             'cotas_en_el_borde': sum(v == mn for _, v in ci) + sum(v == mx for _, v in cs),
                             'publicadas_en_el_borde': (vs.count(mn) if any(v == mn for _, v in ci) else 0)
                             + (vs.count(mx) if any(v == mx for _, v in cs) else 0),
                             'incumplen': mal})
    ine, propias = ([c for c in comb if c['propio'] is x] for x in (False, True))
    si = [c for c in ine if c['cumple']]
    corto = ('fichero', 'nivel', 'propio', 'anio', 'publicados', 'cotas_inferiores', 'cotas_superiores', 'cumple', 'cotas_en_el_borde', 'publicadas_en_el_borde')
    falla = ('fichero', 'nivel', 'anio', 'minimo_publicado', 'mayor_cota_inferior', 'maximo_publicado', 'menor_cota_superior', 'incumplen')
    return {
        'procedencia': {
            'script': 'construir/compendios.py',
            'descripcion': 'D2. Comprobación de extremos de las cotas del INE, de los topes del IECA y de los agregados propios acotados por '
                           'ellos, con empate conjunto en el borde (excepción D2 a la regla 5).',
            'regla': 'cota inferior <= mínimo publicado y cota superior >= máximo publicado, por fichero, nivel y '
                     'periodo; con igualdad, las unidades publicadas con el valor del borde comparten el bloque de empate; si una sola cota '
                     'cae dentro del intervalo publicado, ninguna se coloca en el extremo (cambio de régimen)',
            'decision': 'Excepción D2 aprobada por el usuario el 10 de diciembre de 2026 con desigualdad estricta; el mismo día eligió el '
                        'empate conjunto en el borde para las cotas iguales al extremo.',
            'ficheros_leidos': leidos, 'sha256_entradas': huella.hexdigest(),
            'determinista': 'sin fecha ni reloj: la salida depende solo de los valores de datos/'},
        'resumen': {
            'regla': 'cota inferior <= mínimo publicado y cota superior >= máximo publicado, con empate conjunto en el borde, por fichero, ámbito y año',
            'combinaciones_con_cotas': len(comb), 'combinaciones_con_cotas_ine': len(ine), 'cumplen_ine': len(si),
            'no_cumplen_ine': [{k: c[k] for k in falla} for c in ine if not c['cumple']],
            'combinaciones_con_cotas_agregados': len(propias), 'cumplen_agregados': sum(c['cumple'] for c in propias),
            'unidades_acotadas_ine': acotadas[False], 'unidades_acotadas_agregados': acotadas[True],
            'empate_en_borde_ine': sum(1 for c in si if c['cotas_en_el_borde']),
            'cotas_en_el_borde_ine': sum(c['cotas_en_el_borde'] for c in si),
            'publicadas_en_el_borde_ine': sum(c['publicadas_en_el_borde'] for c in si)},
        'combinaciones': [{k: c[k] for k in corto} for c in comb]}


def zona(datos):
    """Con qué secciones de cada seccionado se calcula una zona formada por secciones de hoy, y su superficie."""
    T, S = (_lee(os.path.join(INSUMOS, f)) for f in ('territorio_anual.json', 'superficies.json'))
    fuentes, hoy, km2 = _lee(os.path.join(datos, 'manifiesto.json'))['fuentes'], str(T['referencia']), S['seccion']
    usados = sorted({str(contornos.de_casado(x)) for f in ('adrh', 'censo') for x in fuentes[f]['casado']['seccion'].values()})
    faltan = [y for y in usados if y not in km2 or y != hoy and y not in T['equivalencia']]
    if faltan:
        raise ValueError(f'faltan los seccionados {faltan} en construir/insumos/: scripts/atlas-auditoria5/superficies.py y territorio_anual.py')
    cpob, habitantes = _lee(os.path.join(datos, 'cpob.json')), {}
    for x in fuentes['adrh']['casado']['seccion'].values():
        k, s = contornos.de_casado(x), x['seccionado']
        if k != s and fuentes['censo']['casado']['seccion'].get(str(s), {}).get('seccionado') == s:
            i = cpob['anios'].index(s)
            habitantes[k] = {c: round(v, 1) for c, v in contornos.en_codigo(INSUMOS, s, lambda d: cpob['valores']['seccion'][d][i][0]).items()}
    return {
        'procedencia': {
            'contenido': 'Secciones de otros años con las que se calcula una zona a medida formada por secciones de hoy, y superficie de cada sección en cada '
                         'seccionado',
            'fuente': S['procedencia']['fuente'], 'enlace': S['procedencia']['enlace'], 'mencion': S['procedencia']['mencion'],
            'equivalencia': 'por seccionado («2016c» es el de 2016 con los contornos corregidos que usa el Atlas, construir/contornos.py), {sección: {sección de hoy: parte de su población que vive en ella}}. La que falta es una sección de hoy '
                            'entera con el mismo código; la que va vacía es una de hoy cuyo código no existía. Se calcula con el Padrón continuo y el Censo '
                            'Anual, seccionado a seccionado (scripts/atlas-auditoria5/territorio_anual.py)',
            'km2': f'superficie en km² del polígono sin simplificar en EPSG:3035. Completa en el seccionado de {hoy}; en los demás, solo las que tienen otra',
            'habitantes': 'por seccionado corregido, población de cada código en el Censo Anual, que la cuenta por el contorno del INE: solo donde los dos '
                          'difieren (contornos.en_codigo)',
            'sin_superficie': 'por fuente y año, secciones cuya población no corresponde a la superficie del seccionado con el que casa el dato '
                              '(construir/densidad.py)',
            'derivado': 'copia de construir/insumos/territorio_anual.json y superficies.json, rehecha con construir/compendios.py'},
        'referencia': T['referencia'],
        'equivalencia': {y: {**{c: {} for c in km2[hoy] if c not in km2[y]}, **T['equivalencia'][y]} for y in usados if y != hoy},
        'km2': {y: {c: v for c, v in km2[y].items() if y == hoy or v != km2[hoy].get(c)} for y in usados},
        'habitantes': habitantes,
        'sin_superficie': {f: {str(y): [c]} for f, c, y in sorted(densidad.SIN_SUPERFICIE) if f == 'adrh'}}


COMPENDIOS = {'ficha.json': ficha, 'extremos.json': extremos, 'zona.json': zona}


def rehace(datos, escribe):
    """{fichero: True si estaba desfasado}. Con escribe, deja en datos/ la versión al día."""
    out = {}
    for n, fn in COMPENDIOS.items():
        ruta = os.path.join(datos, n)
        nuevo = fn(datos)
        out[n] = not os.path.exists(ruta) or _lee(ruta) != nuevo
        if out[n] and escribe:
            _escribe(ruta, nuevo)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--datos', default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'datos'))
    ap.add_argument('--escribe', action='store_true')
    a = ap.parse_args()
    viejos = [n for n, v in rehace(a.datos, a.escribe).items() if v]
    print(('rehechos: ' if a.escribe else 'desfasados: ') + (', '.join(viejos) or 'ninguno'))
    return 1 if viejos and not a.escribe else 0


if __name__ == '__main__':
    sys.exit(main())
