"""Alquiler de vivienda habitual: base de datos SERPAVI del Ministerio de Vivienda y Agenda Urbana, desde 2011.

Ocho indicadores, cuatro por tipo de edificio (alqc_*, vivienda colectiva; alqu_*, unifamiliar): renta mensual mediana
por m² (m2), renta mensual mediana (mes), superficie construida mediana (sup) y número de inmuebles (n), que es la base
de los otros tres. Sección, distrito, municipio y provincia llevan el valor del Ministerio; todos los años usan el
seccionado del Censo de 2021. Las medianas no se agregan; el número de inmuebles se suma a los ámbitos propios.

El libro (xlsx, unos 70 MB) se enlaza en la página del Ministerio y cambia de nombre en cada edición: el enlace se
busca allí. Se leen solo las filas de la provincia, por trozos, sin cargar las hojas enteras.
"""
import html
import json
import os
import re
import urllib.parse

import agregados
import escritura
import ine
import libro as lb

PAGINA = 'https://www.mivau.gob.es/vivienda/alquila-bien-es-tu-derecho/serpavi'
ENLACE = re.compile(r'href="([^"]*bd_SERPAVI[^"]*\.xlsx)"', re.I)
# La página del Ministerio responde 404 a los agentes que no llevan la forma habitual de los robots, con nombre y dirección.
AGENTE = f'Mozilla/5.0 (compatible; {ine.AGENTE})'
LIBRO = 'serpavi.xlsx'
FUENTE = 'Ministerio de Vivienda y Agenda Urbana, Sistema Estatal de Referencia del Precio del Alquiler de Vivienda (SERPAVI)'
SECCIONADO = 2021
HOJAS = {'provincia': ('Provincias', 'CPRO'), 'municipio': ('Municipios', 'CUMUN'),
         'distrito': ('Distritos', 'CUDIS'), 'seccion': ('Secciones censales', 'CUSEC')}
TIPOS = {'c': ('C', 'vivienda colectiva'), 'u': ('U', 'vivienda unifamiliar')}
MEDIDAS = {'m2': ('ALQM2_LV_M_V{t}', 'Renta mensual mediana por m²', '€/m² al mes'),
           'mes': ('ALQTBID12_M_V{t}', 'Renta mensual mediana', '€ al mes'),
           'sup': ('SLVM2_M_V{t}', 'Superficie construida mediana', 'm²'),
           'n': ('BI_ALVHEPCO_TV{t}', 'Viviendas en alquiler (base)', 'inmuebles')}
MINIMO = 10  # la metodología no publica valores con menos inmuebles
OCULTO = [None, 'oculto', 'oculto por la fuente: menos de 10 inmuebles']
NINGUNO = [None, 'sin_dato', 'ningún inmueble de este tipo en la fuente']
NO_PUBLICA = [None, 'sin_dato', 'la fuente no la publica']


def enlace_en(pagina):
    """URL del libro que enlaza el HTML de la página del Ministerio."""
    hallados = {html.unescape(u) for u in ENLACE.findall(pagina)}
    if len(hallados) != 1:
        raise ValueError(f'SERPAVI: la página {PAGINA} enlaza {len(hallados)} bases de datos y se esperaba una')
    return urllib.parse.urljoin(PAGINA, hallados.pop())


def descargar(carpeta, conocido):
    """Descarga el libro a carpeta/serpavi.xlsx. Devuelve la entrada del registro. Si la página del Ministerio no da el
    enlace, usa el último conocido y lo deja dicho en «aviso»: las demás fuentes no se paran por ella."""
    aviso = {}
    try:
        url = enlace_en(ine.pagina(PAGINA, AGENTE))
    except (OSError, ValueError) as e:
        url, aviso = conocido, {'aviso': f'SERPAVI: la página del Ministerio no da el enlace ({e}); se usa el último conocido, {conocido}'}
    return {'tabla': 'serpavi', **ine.baja(url, os.path.join(carpeta, LIBRO), lb.completo, AGENTE), **aviso}


def lee(ruta, provincia='04'):
    """{nivel: {código: {columna: número o texto}}} de la provincia, las «columnas» comunes a las cuatro hojas y la fecha del
    libro en «modificado». Las celdas vacías no aparecen."""
    out = {}
    with lb.Libro(ruta) as L:
        out['modificado'] = L.modificado()
        for nivel, (hoja, clave) in HOJAS.items():
            if hoja not in L.hojas:
                raise ValueError(f'SERPAVI: el libro no trae la hoja «{hoja}»')
            cabecera, filas = None, {}
            for fila in L.filas(hoja):
                if cabecera is None:
                    cab = L.valores(fila)
                    if 'CPRO' in cab.values():
                        cabecera = cab
                    continue
                if L.primero(fila) != provincia:
                    continue
                d = {cabecera[c]: v for c, v in L.valores(fila).items() if c in cabecera}
                filas[d[clave]] = d
            if not filas:
                raise ValueError(f'SERPAVI: la hoja «{hoja}» no trae filas de la provincia {provincia}')
            out[nivel] = filas
            out['columnas'] = out.get('columnas', set(cabecera.values())) & set(cabecera.values())
    return out


def anios_de(columnas):
    """Años que traen las ocho columnas en las cuatro hojas."""
    por_columna = [{2000 + int(m.group(1)) for c in columnas if (m := re.fullmatch(col.format(t=t) + r'_(\d\d)', c))}
                   for t, _ in TIPOS.values() for col, _, _ in MEDIDAS.values()]
    anios = set.intersection(*por_columna)
    if set.union(*por_columna) != anios or not anios:
        raise ValueError(f'SERPAVI: las columnas no traen los mismos años: {[sorted(a) for a in por_columna]}')
    return sorted(anios)


def _celda(fila, medida, columna, base):
    n = fila.get(base)
    if n is None:
        return list(NO_PUBLICA)
    if medida == 'n':
        return [int(n), 'dato']
    v = fila.get(columna)
    if v is not None:
        if n < MINIMO:
            raise ValueError(f'SERPAVI: {columna} trae valor con {n:.0f} inmuebles, menos de {MINIMO}')
        return [round(v, 9), 'dato']
    if n >= MINIMO:
        raise ValueError(f'SERPAVI: {columna} no trae valor con {n:.0f} inmuebles')
    return list(OCULTO if n else NINGUNO)


def _inmuebles(celda):
    """Los inmuebles de una unidad para sumarlos: donde la fuente deja la celda en blanco no hay ninguno (ver comprueba_sumas)."""
    return celda[0] if celda[1] == 'dato' else 0


def comprueba_sumas(valores, anios):
    """Cada distrito, municipio y la provincia tienen que valer la suma de sus secciones, distritos y municipios, con las
    celdas en blanco como cero. Devuelve el número de sumas; lanza ValueError si alguna no cuadra."""
    sumas = 0
    for hijo, padre, largo in (('seccion', 'distrito', 7), ('distrito', 'municipio', 5), ('municipio', 'provincia', 2)):
        suma = {}
        for c, fila in valores[hijo].items():
            s = suma.setdefault(c[:largo], [0] * len(anios))
            for i, celda in enumerate(fila):
                s[i] += _inmuebles(celda)
        for c, fila in valores[padre].items():
            for i, celda in enumerate(fila):
                sumas += 1
                if suma.get(c, [0] * len(anios))[i] != _inmuebles(celda):
                    raise ValueError(f'SERPAVI: en {anios[i]} las unidades de {hijo} de {c} suman {suma.get(c, [0] * len(anios))[i]:.0f} '
                                     f'inmuebles y el Ministerio publica {_inmuebles(celda):.0f}')
    return sumas


def agrega_inmuebles(T, valores, anios):
    """Suma del número de inmuebles en cada ámbito propio, salvo la provincia, que la publica el Ministerio."""
    out = {}
    for nivel in agregados.PROPIOS:
        if nivel == 'provincia':
            continue
        out[nivel] = {}
        for c in T.unidades(nivel):
            fila = []
            for i, y in enumerate(anios):
                miembros, motivo = T.miembros(nivel, c, y)
                if motivo:
                    fila.append([None, 'no_procede', motivo])
                else:
                    fila.append([int(round(sum(_inmuebles(valores[nv][u][i]) * peso for nv, u, peso in miembros))), 'dato'])
            out[nivel][c] = fila
    return out


def procedencia(k, anios, niveles, fecha):
    t, m = k[3], k.split('_')[1]
    columna, nombre, unidad = MEDIDAS[m]
    p = {'fuente': FUENTE, 'organismo': 'Ministerio de Vivienda y Agenda Urbana',
         'tabla': 'base de datos SERPAVI', 'columna': columna.format(t=TIPOS[t][0]) + '_AA',
         'indicador': f'{nombre}, {TIPOS[t][1]}', 'unidad': unidad, 'niveles': niveles, 'anios': anios, 'pagina': PAGINA,
         'modificado': fecha,
         'licencia': 'reutilización autorizada por el aviso legal del Ministerio, con cita de la fuente y de la fecha de actualización',
         'referencia': 'año natural: inmuebles de personas físicas con ingresos por arrendamiento de vivienda habitual, sin los '
                       'arrendamientos a parientes, según el modelo 100 del IRPF y los datos del Catastro (metodología SERPAVI, apartado 6)',
         'secreto': 'La fuente no publica valores con menos de 10 inmuebles: oculto si hay de 1 a 9, sin dato si no hay ninguno. '
                    'Con la celda en blanco: la fuente no la publica.',
         'casado': f'Sección y distrito: seccionado del Censo de {SECCIONADO} (jerarquía de la fuente) en todos los años; códigos '
                   'idénticos, ratio 100 %.',
         'contraste': '2022 a 2024, y 2024 en municipios y provincia, son iguales a los que publica el IECA (SIMA, consultas BADEA 104203, '
                      '113204, 121064, 102084 y 87775), que rotula la mediana como «media».',
         'otra_fuente': 'No se compara con el Atlas de renta ni con el Censo.', 'construido_por': 'construir/serpavi.py'}
    if m == 'n':
        p['uso'] = 'Base de los indicadores de alquiler: sustituye a los habitantes en el mínimo del ranking y en la marca de base pequeña.'
        p['agregado'] = ('Agregado propio: suma de los inmuebles de los municipios (o de las secciones, en los ámbitos que parten un municipio; '
                         'los centros de servicios sociales de la capital reparten las que comparten y se redondean). '
                         'Una celda en blanco cuenta como cero: así, en todos los años, las secciones suman su distrito, los distritos su '
                         'municipio y los municipios la provincia que publica el Ministerio; se comprueba en cada actualización.')
    else:
        p['agregado'] = 'No se agrega: la fuente publica la mediana, sin los datos para combinarla. Los cuatro niveles son valores publicados.'
    return p


def construye(raiz, insumos, crudos):
    """({indicador: documento} con los años del libro, controles para datos/comprobaciones.json)."""
    libro = lee(os.path.join(crudos, LIBRO))
    anios = anios_de(libro['columnas'])
    T = agregados.Territorio(raiz, insumos, {y: SECCIONADO for y in anios})
    unidades = {'provincia': {'04'}, 'municipio': set(T.MUN)}
    for nivel in ('seccion', 'distrito'):
        with open(os.path.join(raiz, 'geo', f'{nivel}_anual.json'), encoding='utf-8') as f:
            alm = json.load(f)
        unidades[nivel] = {alm['features'][i]['properties']['c'] for i in alm['anios'][str(SECCIONADO)]['f']}
    for nivel, cc in unidades.items():
        solo = sorted(set(libro[nivel]) - cc)
        if solo or (nivel in ('seccion', 'distrito') and cc - set(libro[nivel])):
            raise ValueError(f'SERPAVI, {nivel}: {len(set(libro[nivel]) & cc)} de {len(cc)} códigos casan; solo en los datos, {solo[:5]}')
    docs, sumas = {}, 0
    for t, (letra, _) in TIPOS.items():
        base = MEDIDAS['n'][0].format(t=letra)
        for m, (columna, _, _) in MEDIDAS.items():
            col = columna.format(t=letra)
            docs[f'alq{t}_{m}'] = {'procedencia': {}, 'anios': anios, 'valores': {
                nivel: {c: [_celda(libro[nivel].get(c, {}), m, f'{col}_{y % 100:02d}', f'{base}_{y % 100:02d}') for y in anios]
                        for c in sorted(cc)} for nivel, cc in unidades.items()}}
    for k, d in docs.items():
        if k.endswith('_n'):
            sumas += comprueba_sumas(d['valores'], anios)
            d['valores'].update(agrega_inmuebles(T, d['valores'], anios))
        d['procedencia'] = procedencia(k, anios, list(d['valores']), libro['modificado'])
    control = {'fuente': FUENTE, 'modificado': libro['modificado'], 'anios': anios,
               'union': {nv: {'geometria': SECCIONADO, 'casadas': len(unidades[nv]), 'ratio': 100.0} for nv in ('seccion', 'distrito', 'municipio')},
               'sumas': {'comprobadas': sumas, 'con_diferencia': 0,
                         'texto': 'inmuebles: las secciones suman su distrito, los distritos su municipio y los municipios la provincia, '
                                  'por año y tipo; las celdas en blanco, como cero'}}
    return docs, control


def registra(man, doc):
    """Fuente «alq» del manifiesto (en memoria) con los años y la consulta de doc."""
    F, anios, p = man['fuentes']['alq'], doc['anios'], doc['procedencia']
    F.update({'anios': anios, 'ultimo': anios[-1], 'consulta': [p['consulta']],
              'pie': f'Alquiler de vivienda: {FUENTE}, {anios[0]} a {anios[-1]}, base de datos actualizada el {escritura.fecha(p["modificado"])}, consulta del {escritura.fecha(p["consulta"])}'})
    for nivel in F['casado']:
        F['casado'][nivel] = {str(y): {'seccionado': SECCIONADO, 'fichero': f'geo/{nivel}_{SECCIONADO}.json', 'ratio': 100.0,
                                       'codigos_identicos': True} for y in anios}
