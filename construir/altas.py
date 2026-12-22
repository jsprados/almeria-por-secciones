"""Años de cada fuente: los que ya están casados con su seccionado y los que traen de nuevo las tablas de origen.

Un año nuevo entra solo si se cumplen las tres condiciones; si falla una, queda pendiente con su motivo y sus
recuentos, y la cadena no lo añade:
1. lo traen todas las tablas de la fuente que cubren la serie completa;
2. el seccionado que le corresponde ya está en geo/ (Atlas del año t con el seccionado t+1, Censo a 1 de enero
   del año t con el seccionado t, como se comprobó en los años cargados). Que los códigos coincidan con otro
   seccionado no basta: un mismo código puede cambiar de contorno;
3. los códigos con dato casan uno a uno con los dibujados, en los dos sentidos, en sección, distrito y municipio.

Las tablas del Censo que se publican más tarde que la población (estudios, actividad, ocupación, llegada) no pasan
por aquí: toman los años que la población ya tiene casados (censo_seccion.py).
"""
import json
import os
import re

import ine

SECCIONADO = {'adrh': lambda t: t + 1, 'censo': lambda t: t}
# Tabla y serie con las que se cuentan los códigos con dato: la población total de cada unidad.
POBLACION = {'adrh': ('30850', {'Conceptos demógraficos': 'Población'}),
             'censo': ('69106', {'Sexo': 'Total', 'Nacionalidad': 'Total'})}


def anios_de(ruta):
    """Años con alguna observación en la tabla, sin cargarla entera."""
    with open(ruta, 'rb') as f:
        return {int(a) for a in re.findall(rb'"Anyo"\s*:\s*(\d{4})', f.read())}


def casados(man, fuente):
    """{año: seccionado} del manifiesto para la fuente."""
    return {int(y): v['seccionado'] for y, v in man['fuentes'][fuente]['casado']['seccion'].items()}


def dibujados(raiz):
    """{seccionado: {nivel: códigos dibujados}} de geo/."""
    lee = lambda n: json.load(open(os.path.join(raiz, 'geo', n), encoding='utf-8'))
    out = {}
    for nivel in ('seccion', 'distrito'):
        alm = lee(f'{nivel}_anual.json')
        for y, v in alm['anios'].items():
            out.setdefault(int(y), {})[nivel] = {alm['features'][i]['properties']['c'] for i in v['f']}
        for n in os.listdir(os.path.join(raiz, 'geo')):
            m = re.fullmatch(nivel + r'_(\d{4})\.json', n)
            if m:
                out.setdefault(int(m.group(1)), {})[nivel] = {f['properties']['c'] for f in lee(n)['features']}
    municipios = {f['properties']['c'] for f in lee('municipio_lim2026.json')['features']}
    for v in out.values():
        v['municipio'] = municipios
    return out


def _con_dato(ruta, filtro, anio):
    """{nivel: códigos con observación} de la serie de población en el año."""
    out = {'seccion': set(), 'distrito': set(), 'municipio': set()}
    for s in json.load(open(ruta, encoding='utf-8')):
        md = {m['T3_Variable']: m for m in s['MetaData']}
        if any(md.get(v, {}).get('Nombre', 'Total') != n for v, n in filtro.items()):
            continue
        terr = [v for v in md if v in ine.NIVELES_INE]
        nivel = ine.NIVELES_INE[terr[0]] if len(terr) == 1 else None
        if nivel in out and any(x['Anyo'] == anio and ine.estado(x) != 'sin_dato' for x in s['Data']):
            out[nivel].add(str(md[terr[0]]['Codigo']))
    if not out['distrito']:  # el Censo Anual no publica distritos: son los de sus secciones
        out['distrito'] = {c[:7] for c in out['seccion']}
    return out


def decide(raiz, crudos, man, tablas):
    """tablas: {fuente: [tablas que cubren la serie completa]}. Devuelve (altas, pendientes).
    altas: {fuente: {año: {nivel: recuento de la unión}}}; pendientes: [{fuente, anio, motivo, ...}]."""
    geo, altas, pendientes = None, {}, []
    for fuente, ids in tablas.items():
        conocidos = casados(man, fuente)
        por_tabla = {t: anios_de(os.path.join(crudos, f'{t}.json')) for t in ids}
        for anio in sorted(set().union(*por_tabla.values()) - set(conocidos)):
            if anio < min(conocidos):
                continue  # años anteriores a la serie de la página
            faltan = [t for t, ys in por_tabla.items() if anio not in ys]
            if faltan:
                pendientes.append({'fuente': fuente, 'anio': anio, 'motivo': 'todavía no lo traen las tablas ' + ', '.join(faltan)})
                continue
            geo = geo or dibujados(raiz)
            sd = SECCIONADO[fuente](anio)
            if sd not in geo:
                pendientes.append({'fuente': fuente, 'anio': anio, 'seccionado': sd,
                                   'motivo': f'el seccionado de {sd} no está en geo/: hay que cargarlo y asignar sus secciones nuevas '
                                             'a barrios, zonas y arciprestazgos'})
                continue
            tabla, filtro = POBLACION[fuente]
            datos = _con_dato(os.path.join(crudos, f'{tabla}.json'), filtro, anio)
            union = {}
            for nivel, cc in datos.items():
                dib = geo[sd][nivel]
                union[nivel] = {'geometria': sd, 'en_geometria': len(dib), 'con_registro': len(cc), 'casadas': len(cc & dib),
                                'solo_datos': sorted(cc - dib), 'solo_geometria': sorted(dib - cc),
                                'ratio': round(100 * len(cc & dib) / len(dib), 2)}
            malos = {nv: u for nv, u in union.items() if u['solo_datos'] or u['solo_geometria']}
            if malos:
                pendientes.append({'fuente': fuente, 'anio': anio, 'seccionado': sd, 'union': malos,
                                   'motivo': 'los códigos no casan uno a uno con el seccionado: ' + '; '.join(
                                       f'{nv} {u["casadas"]} de {u["en_geometria"]}, {len(u["solo_datos"])} solo en los datos' for nv, u in malos.items())})
                continue
            altas.setdefault(fuente, {})[anio] = union
    return altas, pendientes


def fichero_geo(nivel, seccionado):
    return f'geo/{nivel}_{seccionado}.json'


def registra(man, altas):
    """Escribe en el manifiesto (en memoria) el casado de los años dados de alta."""
    for fuente, por_anio in altas.items():
        for anio, union in por_anio.items():
            for nivel in ('seccion', 'distrito'):
                u = union[nivel]
                man['fuentes'][fuente]['casado'][nivel][str(anio)] = {
                    'seccionado': u['geometria'], 'fichero': fichero_geo(nivel, u['geometria']),
                    'ratio': u['ratio'], 'codigos_identicos': True}
    return man
