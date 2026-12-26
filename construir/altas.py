"""Años de cada fuente: los que ya están casados con su seccionado y los que traen de nuevo las tablas de origen.

Un año nuevo entra solo si se cumplen las tres condiciones; si falla una, queda pendiente con su motivo y sus
recuentos, y la cadena no lo añade:
1. lo traen todas las tablas de la fuente que cubren la serie completa;
2. el seccionado que le corresponde ya está en geo/ (Atlas del año t con el seccionado t+1, Censo a 1 de enero
   del año t con el seccionado t, como se comprobó en los años cargados). Que los códigos coincidan con otro
   seccionado no basta: un mismo código puede cambiar de contorno;
3. en cada una de esas tablas, y no solo en la de población, los códigos con todas sus series completas casan uno a uno
   con los dibujados, en los dos sentidos, en sección, distrito y municipio. Un valor oculto por secreto estadístico cuenta
   como completo: el INE lo ha publicado así. Cuántos valores trae el año se dice en el informe de actualiza.py.

Las tablas del Censo que se publican más tarde que la población (estudios, actividad, ocupación, llegada) no pasan
por aquí: toman los años que la población ya tiene casados (censo_seccion.py).
"""
import json
import os
import re

import contornos
import ine

SECCIONADO = {'adrh': lambda t: t + 1, 'censo': lambda t: t}
# Tabla cuya unión con el seccionado se registra en el manifiesto y en los controles: la de población.
POBLACION = {'adrh': '30850', 'censo': '69106'}
PROVINCIA = {'04'}
NIVELES = ('seccion', 'distrito', 'municipio')
SIN_SECCIONADO = ('el seccionado de {} no está en geo/: hay que cargarlo y asignar sus secciones nuevas a barrios, zonas y '
                  'arciprestazgos')


def anios_de(ruta):
    """Años con alguna observación en la tabla, sin cargarla entera."""
    with open(ruta, 'rb') as f:
        return {int(a) for a in re.findall(rb'"Anyo"\s*:\s*(\d{4})', f.read())}


def casados(man, fuente):
    """{año: seccionado} del manifiesto para la fuente, o la cartografía corregida de ese seccionado (contornos.py)."""
    return {int(y): contornos.de_casado(v) for y, v in man['fuentes'][fuente]['casado']['seccion'].items()}


def dibujados(raiz):
    """{seccionado: {nivel: códigos dibujados}} de geo/. Las cartografías corregidas («2016c») llevan su clave como texto."""
    lee = lambda n: json.load(open(os.path.join(raiz, 'geo', n), encoding='utf-8'))
    out = {}
    for nivel in ('seccion', 'distrito'):
        alm = lee(f'{nivel}_anual.json')
        for y, v in alm['anios'].items():
            out.setdefault(int(y) if y.isdigit() else y, {})[nivel] = {alm['features'][i]['properties']['c'] for i in v['f']}
        for n in os.listdir(os.path.join(raiz, 'geo')):
            m = re.fullmatch(nivel + r'_(\d{4})\.json', n)
            if m:
                out.setdefault(int(m.group(1)), {})[nivel] = {f['properties']['c'] for f in lee(n)['features']}
    municipios = {f['properties']['c'] for f in lee('municipio_lim2026.json')['features']}
    for v in out.values():
        v['municipio'] = municipios
        v.setdefault('distrito', {c[:7] for c in v['seccion']})
    return out


def con_registro(ruta, anio):
    """{nivel: códigos de los que la tabla trae el año en todas sus series} para los niveles que tiene la tabla. De las
    tablas nacionales del Atlas, solo la provincia de Almería."""
    series, completas = {}, {}
    for s in json.load(open(ruta, encoding='utf-8')):
        terr = [m for m in s['MetaData'] if m['T3_Variable'] in ine.NIVELES_INE]
        if len(terr) != 1:
            continue
        nivel, c = ine.NIVELES_INE[terr[0]['T3_Variable']], str(terr[0]['Codigo'])
        if nivel == 'provincia' and c not in PROVINCIA:
            continue
        por_codigo, bien = series.setdefault(nivel, {}), completas.setdefault(nivel, {})
        por_codigo[c] = por_codigo.get(c, 0) + 1
        bien[c] = bien.get(c, 0) + any(x['Anyo'] == anio and ine.estado(x) != 'sin_dato' for x in s['Data'])
    # todas las unidades de un nivel tienen las mismas series: a la que le falte una le falta un dato
    return {nivel: {c for c, n in bien.items() if n == max(series[nivel].values())} for nivel, bien in completas.items()}


def une(cc, dib, sd):
    """Unión de los códigos cc de una tabla con los dibujados dib en el seccionado sd."""
    return {'geometria': sd, 'en_geometria': len(dib), 'con_registro': len(cc), 'casadas': len(cc & dib),
            'solo_datos': sorted(cc - dib), 'solo_geometria': sorted(dib - cc), 'ratio': round(100 * len(cc & dib) / len(dib), 2)}


def _no_casa(tabla_nivel, u):
    partes = [f'tabla {tabla_nivel} {u["casadas"]} de {u["en_geometria"]}']
    for n, que in ((u['solo_geometria'], 'sin el año completo'), (u['solo_datos'], 'solo en los datos')):
        if n:
            partes.append(f'{len(n)} {que} ({", ".join(n[:3])}{"…" if len(n) > 3 else ""})')
    return ', '.join(partes)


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
                pendientes.append({'fuente': fuente, 'anio': anio, 'seccionado': sd, 'motivo': SIN_SECCIONADO.format(sd)})
                continue
            union, malos = {}, {}
            for t in ids:
                datos = con_registro(os.path.join(crudos, f'{t}.json'), anio)
                if 'seccion' in datos and not datos.get('distrito'):  # el Censo Anual no publica distritos: son los de sus secciones
                    datos['distrito'] = {c[:7] for c in datos['seccion']}
                suya = {nivel: une(cc, geo[sd].get(nivel, PROVINCIA), sd) for nivel, cc in datos.items()}
                malos.update({f'{t}, {nv}': u for nv, u in suya.items() if u['solo_datos'] or u['solo_geometria']})
                if t == POBLACION[fuente]:
                    union = {nivel: suya[nivel] for nivel in NIVELES}
            if malos:
                pendientes.append({'fuente': fuente, 'anio': anio, 'seccionado': sd, 'union': malos,
                                   'motivo': 'los códigos no casan uno a uno con el seccionado: '
                                             + '; '.join(_no_casa(n, u) for n, u in list(malos.items())[:6])
                                             + (f'; y {len(malos) - 6} casos más' if len(malos) > 6 else '')})
                continue
            altas.setdefault(fuente, {})[anio] = union
    return altas, pendientes


def fichero_geo(nivel, seccionado):
    return f'geo/{nivel}_{seccionado}.json'


def registra(man, altas):
    """Escribe en el manifiesto (en memoria) el casado de los años dados de alta."""
    for fuente, por_anio in altas.items():
        for anio, union in por_anio.items():
            for nivel, casado in man['fuentes'][fuente]['casado'].items():
                u = union[nivel]
                casado[str(anio)] = {'seccionado': u['geometria'], 'fichero': fichero_geo(nivel, u['geometria']),
                                     'ratio': u['ratio'], 'codigos_identicos': True}
    return man
