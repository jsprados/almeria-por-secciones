"""Censo Anual de Población (INE), resultados por secciones censales: bloque de
población (tablas 69106, 69107 y 69109). Fase 2 de la cadena.

Ficheros: cpob (población), cext (% de nacionalidad extranjera), cnx (% nacida en
el extranjero), cm15 (% menor de 15 años), cm65 (% de 65 y más), cmasc (razón de
masculinidad), cenv (índice de envejecimiento) y cdep (tasa de dependencia).

Reglas:
- Sección, municipio y provincia: recuentos que publica el INE. Distrito: suma de
  sus secciones del año (el INE no publica distrito en estas tablas).
- Ámbitos propios: suma de los recuentos de las unidades miembro (regla 4: solo si
  todas son dato) y el cociente después de sumar. Las unidades que parten un
  municipio se forman con las secciones que componen su territorio en el
  seccionado del año (agregados.Territorio); los centros de servicios sociales de
  Almería capital (SZ01-SZ04), con los pesos por superficie de la fase P07.
- Casado: el dato a 1 de enero del año t con el seccionado t; 2025 y 2026 con el
  de 2026 (datos/manifiesto.json, fuente «censo»). Los años son los que tienen casado.
- Denominador 0: [null, "no_calculable", motivo] (regla D4).
"""
import collections
import json
import os

import agregados as ag
import ine

TABLAS = ['69106', '69107', '69109']
JOVEN = [f'De {a} a {a + 4} años' for a in (0, 5, 10)]
ADULTO = [f'De {a} a {a + 4} años' for a in range(15, 65, 5)]
MAYOR = [f'De {a} a {a + 4} años' for a in range(65, 100, 5)] + ['100 y más años']
# Todas las categorías que traen las tres tablas. Con otra cualquiera la cadena se para (comprueba_categorias): dejarla pasar
# daría un cero donde hay población o sumaría a un grupo lo que es de otro.
SEXOS = ('Total', 'Hombres', 'Mujeres')
CATEGORIAS = {
    '69106': {'Sexo': SEXOS, 'Nacionalidad': ('Total', 'Española', 'Extranjera')},
    '69107': {'Sexo': SEXOS, 'Países': ('Total', 'España', 'Extranjero')},
    '69109': {'Sexo': SEXOS, 'Nacionalidad': ('Total',), 'Grupos de edad': JOVEN + ADULTO + MAYOR, 'Semiintervalos de edad': MAYOR},
}
COMUNES = {'Totales de edad': ('Todas las edades',), 'Tipo de dato': ('Dato base',)}
RECUENTOS = {'T': 'población total', 'EXT': 'extranjeros', 'H': 'hombres', 'M': 'mujeres', 'NX': 'nacidos en el extranjero',
             'T9': 'todas las edades', 'A014': 'de 0 a 14 años', 'A1564': 'de 15 a 64 años', 'A65': 'de 65 y más años'}
FUENTE = 'INE, Censo Anual de Población (CAP), resultados por secciones censales'

# fichero: (tabla, indicador, unidad, numerador, denominador, factor, decimales, motivo D4, texto del derivado)
INDICADORES = {
    'cpob': ('69106', 'Población', 'personas', 'T', None, 1, 0, None, 'Recuento publicado; distrito, comarca y arciprestazgo: suma.'),
    'cext': ('69106', 'Población de nacionalidad extranjera', 'porcentaje', 'EXT', 'T', 100, 1, 'sin población',
             'Extranjeros entre población total, por 100, calculado con los recuentos.'),
    'cmasc': ('69106', 'Razón de masculinidad', 'hombres por 100 mujeres', 'H', 'M', 100, 1, 'sin mujeres',
              'Hombres entre mujeres, por 100.'),
    'cnx': ('69107', 'Población nacida en el extranjero', 'porcentaje', 'NX', 'T', 100, 1, 'sin población',
            'Nacidos en el extranjero entre población total, por 100.'),
    'cm15': ('69109', 'Población menor de 15 años', 'porcentaje', 'A014', 'T9', 100, 1, 'sin población',
             'Suma de los grupos de 0 a 14 años entre población total, por 100.'),
    'cm65': ('69109', 'Población de 65 y más años', 'porcentaje', 'A65', 'T9', 100, 1, 'sin población',
             'Suma de los grupos de 65 y más entre población total, por 100.'),
    'cenv': ('69109', 'Índice de envejecimiento', 'por 100 menores de 15', 'A65', 'A014', 100, 1, 'sin población de 0 a 14 años',
             'Población de 65 y más entre población de 0 a 14 años, por 100.'),
    'cdep': ('69109', 'Tasa de dependencia', 'por 100 de 15 a 64', 'DEP', 'A1564', 100, 1, 'sin población de 15 a 64 años',
             'Población de 0 a 14 y de 65 y más entre población de 15 a 64, por 100.'),
}


def series(ruta):
    """Iterador de (nivel, código, {variable: nombre}, {año: valor}) con la provincia incluida."""
    for s in json.load(open(ruta, encoding='utf-8')):
        md = {m['T3_Variable']: m for m in s['MetaData']}
        terr = [k for k in md if k in ine.NIVELES_INE]
        if len(terr) != 1:
            raise ValueError(f'{ruta}: serie {s.get("COD")} sin nivel territorial único')
        dims = {k: m['Nombre'] for k, m in md.items() if k not in ine.NIVELES_INE}
        fila = {}
        for x in s['Data']:
            e = ine.estado(x)
            if e != 'dato':
                raise ValueError(f'{ruta}: {s.get("COD")} {x["Anyo"]} en estado {e}; el Censo Anual no lo traía al construir esta fase')
            fila[x['Anyo']] = x['Valor']
        if s.get('T3_Unidad') != 'Personas':
            raise ValueError(f'{ruta}: {s.get("COD")} viene en «{s.get("T3_Unidad")}» y no en personas')
        yield ine.NIVELES_INE[terr[0]], str(md[terr[0]]['Codigo']), dims, fila


def series_conocidas(crudos, tabla):
    """Las series de una de las tres tablas, si todas sus categorías son las que la cadena conoce."""
    esperadas = {**CATEGORIAS[tabla], **COMUNES}
    for lv, c, d, fila in series(os.path.join(crudos, f'{tabla}.json')):
        for variable, nombre in d.items():
            if nombre not in esperadas.get(variable, ()):
                raise ValueError(f'tabla {tabla}: el INE trae «{nombre}» en «{variable}», que la cadena no conoce. Hay que ver si es una '
                                 'etiqueta cambiada o una categoría nueva y decirlo en construir/censo.py (CATEGORIAS)')
        yield lv, c, d, fila


def comprueba_recuentos(R):
    """Cada unidad y año tiene los nueve recuentos, y las partes suman el total en las tres tablas."""
    for (lv, c), por_anio in R.items():
        for y, r in por_anio.items():
            faltan = [n for k, n in RECUENTOS.items() if k not in r]
            if faltan:
                raise ValueError(f'Censo Anual, {lv} {c}, {y}: faltan los recuentos de {", ".join(faltan)}')
            for nombre, v in (('hombres y mujeres', r['H'] + r['M']), ('todas las edades', r['T9']),
                              ('los grupos de edad', r['A014'] + r['A1564'] + r['A65'])):
                if abs(v - r['T']) > 0.5:
                    raise ValueError(f'Censo Anual, {lv} {c}, {y}: {nombre} suman {v:.0f} personas y la población es {r["T"]:.0f}')


def recuentos(crudos):
    """{(nivel, código): {año: {variable: personas}}} de las tres tablas."""
    R = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(float)))
    for lv, c, d, fila in series_conocidas(crudos, '69106'):
        sx, na = d.get('Sexo'), d.get('Nacionalidad')
        clave = {('Total', 'Total'): 'T', ('Total', 'Extranjera'): 'EXT', ('Hombres', 'Total'): 'H', ('Mujeres', 'Total'): 'M'}.get((sx, na))
        if clave:
            for y, v in fila.items():
                R[(lv, c)][y][clave] += v
    for lv, c, d, fila in series_conocidas(crudos, '69107'):
        if d.get('Sexo') == 'Total' and d.get('Países') == 'Extranjero':
            for y, v in fila.items():
                R[(lv, c)][y]['NX'] += v
    for lv, c, d, fila in series_conocidas(crudos, '69109'):
        if d.get('Sexo') != 'Total' or d.get('Nacionalidad', 'Total') != 'Total':
            continue
        g = d.get('Grupos de edad') or d.get('Semiintervalos de edad')
        for y, v in fila.items():
            r = R[(lv, c)][y]
            if g is None:
                r['T9'] += v
            elif g in JOVEN:
                r['A014'] += v
            elif g in ADULTO:
                r['A1564'] += v
            else:
                r['A65'] += v
    comprueba_recuentos(R)
    for k in R:
        for y, r in R[k].items():
            r['DEP'] = r['A014'] + r['A65']
    return R


def cociente(r, num, den, factor, dec, motivo):
    if r is None:
        return [None, 'sin_dato']
    if den is None:
        v = r.get(num, 0)
        return [round(v) if dec == 0 else round(v, dec), 'dato']
    d = r.get(den, 0)
    if not d:
        return [None, 'no_calculable', motivo]
    v = factor * r.get(num, 0) / d
    return [round(v, dec), 'dato']


def construye(T, crudos, niveles_propios):
    """T: agregados.Territorio con el casado del Censo (año t con el seccionado t), que da también los años."""
    R = recuentos(crudos)
    anios = sorted(T.casado)
    # recuentos por nivel publicado y año, solo para las unidades dibujadas en el seccionado del año
    pub = {'seccion': {}, 'municipio': {}, 'provincia': {}}
    for (lv, c), por_anio in R.items():
        if lv in pub:
            pub[lv][c] = por_anio
    # distrito: suma de las secciones del año
    dist = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(float)))
    for c, por_anio in pub['seccion'].items():
        for y, r in por_anio.items():
            for k, v in r.items():
                dist[c[:7]][y][k] += v
    pub['distrito'] = dist

    def recuento_unidad(nivel, c, y):
        """Recuentos sumados de una unidad propia en el año, o (None, estado[, motivo])."""
        if nivel == 'provincia':
            return pub['provincia'].get(c, {}).get(y), None
        mm, motivo = T.miembros(nivel, c, y)
        if motivo:
            return None, [None, 'no_procede', motivo]
        acc = collections.defaultdict(float)
        for ml, mc, w in mm:
            r = pub[ml].get(mc, {}).get(y)
            if r is None:  # regla 4: un miembro sin dato deja la unidad sin dato
                return None, [None, 'sin_dato']
            for k, v in r.items():
                acc[k] += v * w
        return acc, None

    # sección y distrito: todos los códigos con fila en algún año (seccionados de 2021 a 2026)
    codigos = {'seccion': sorted(pub['seccion']), 'municipio': T.MUN, 'provincia': ['04'], 'distrito': sorted(dist)}
    docs = {}
    for k, (tab, ind, uni, num, den, fac, dec, mot, txt) in INDICADORES.items():
        vals = {}
        for nivel in ['provincia', 'comarca', 'arciprestazgo', 'municipio', 'distrito', 'seccion'] + \
                [n for n in niveles_propios if n not in ('comarca', 'arciprestazgo', 'provincia')]:
            out = {}
            if nivel in ('seccion', 'municipio', 'distrito'):
                for c in codigos[nivel]:
                    out[c] = [cociente(pub[nivel].get(c, {}).get(y), num, den, fac, dec, mot) for y in anios]
            else:
                for c in (codigos['provincia'] if nivel == 'provincia' else T.unidades(nivel)):
                    fila = []
                    for y in anios:
                        acc, celda = recuento_unidad(nivel, c, y)
                        fila.append(celda if celda else cociente(acc, num, den, fac, dec, mot))
                    out[c] = fila
            vals[nivel] = out
        docs[k] = {'procedencia': {'fuente': FUENTE, 'tabla': tab, 'indicador': ind, 'unidad': uni, 'niveles': list(vals),
                                   'anios': anios, 'derivado': txt, 'construido_por': 'construir/todo.py'},
                   'anios': anios, 'valores': vals}
    return docs
