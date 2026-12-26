#!/usr/bin/env python3
"""Datos del IECA que llegan cada año con otro número de consulta: los quince indicadores de EPABRA por sección (empleo,
pensiones y estructura de la población) y la población por país de nacionalidad del Censo Anual (SIMA).

- Qué consultas hay. La web del IECA publica el índice de cada producto, un árbol con un nodo por año. por_anio() saca de
  él los números de las consultas, y así un año nuevo se encuentra solo.
- Qué se rehace. El último año cargado, para comprobar en cada ejecución que el programa reproduce lo publicado; los que
  falten en datos/, y los que se pidan. Los demás se conservan como están: la vigilancia repite sus peticiones.
- EPABRA. El IECA sustituye los valores extremos por los percentiles 0,5 y 99,5 de Andalucía y no los marca. Para
  reconocerlos se piden todas las secciones andaluzas: topes(). Solo las publica por sección y sin numerador ni denominador:
  los demás niveles son agregados propios, con pesos del INE (epabra.py).
- SIMA. Se toman los recuentos por sección de los países que ya están en datos/ (np*). Los porcentajes, los índices de
  segregación y los demás niveles los calcula ambitos.py. Una celda vacía o que falta es 0 personas: se comprueba que los
  países suman el total de cada sección y que ese total es el del Censo Anual.

Un año nuevo entra solo si su seccionado está en geo/ y sus secciones casan una a una con las dibujadas.

Uso, para comprobar años ya cargados sin tocar datos/:
  python3 construir/ieca.py --crudos <carpeta> --fuente epabra|sima --anios 2016-2025 [--descargar]
Códigos de salida: 0 sin diferencias, 1 con diferencias.
"""
import argparse
import bisect
import collections
import copy
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import agregados  # noqa: E402
import altas  # noqa: E402
import ambitos  # noqa: E402
import compara  # noqa: E402
import contornos  # noqa: E402
import epabra  # noqa: E402
import escritura  # noqa: E402
import grupos  # noqa: E402
import ine  # noqa: E402

WEB = 'https://www.juntadeandalucia.es/institutodeestadisticaycartografia/'
API = WEB + 'intranet/admin/rest/v1.0/'
INDICE = WEB + 'badea/informe/anual/json?node={}&typeNode='
NODO = {'epabra': 51386, 'sima': 43761}  # «Tablas» de EPABRA y «Secciones censales» de SIMA
NOMBRE = {'epabra': 'EPABRA', 'sima': 'SIMA'}
TESTIGO = {'epabra': 'ides', 'sima': 'np128'}   # un indicador de cada fuente, para leer en su procedencia qué años están cargados
PAUSA = 0.3
LARGO = 7000            # caracteres de identificadores por petición: el servidor rechaza las direcciones de más de 8 KB
SECCIONES_SIMA = 160    # secciones por petición: unos 5 MB de respuesta

SECRETO = [None, 'oculto', 'secreto estadístico del IECA: la sección tiene menos de 150 habitantes']
SIN_FILA = [None, 'sin_dato', 'la fuente no publica la sección en ese año']
VACIA = [None, 'sin_dato', 'celda vacía en la fuente']
NO_CALCULABLE = [None, 'no_calculable', 'la fuente marca el valor como no calculable']

# Indicador: rótulo de la medida en la consulta y palabras del párrafo de las notas que la define.
MEDIDAS = {
    'iact': (r'^Tasa de actividad registrada', 'Tasa de actividad'),
    'iemp': (r'^Tasa de empleo registrado', 'Tasa de empleo'),
    'ides': (r'^Tasa de desempleo registrado( \(%\))?$', 'Tasa de desempleo registrado:'),
    'idld': (r'^Tasa de desempleo registrado de larga', 'larga duración'),
    'ipld': (r'^Porcentaje de parados registrados de larga', 'Porcentaje de parados'),
    'ip60': (r'inferior al 60', '60'),
    'ipco': (r'^Índice de cobertura de las pensiones', 'cobertura'),
    'ipaf': (r'afiliados a la Seguridad Social por pensionista', 'afiliados'),
    'ipme': (r'^Mediana del importe bruto', 'Mediana del importe'),
    'ipso': (r'^Porcentaje de población (en hogares unipersonales|que vive sola)', 'unipersonales'),
    'iemd': (r'^Edad mediana', 'Edad mediana'),
    'ianc': (r'^Índice de ancianidad', 'ancianidad'),
    'idnh': (r'^Densidad nocturna', 'Densidad nocturna'),
    'iesu': (r'^Porcentaje de población con estudios superiores', 'estudios superiores'),
    'ifes': (r'^Índice de feminización de la población con estudios superiores', 'estudios superiores'),
}
MINIMO_TOPE = 15                                # secciones andaluzas que comparten un extremo para que sea un tope
CERO_REAL = ('ianc', 'ip60', 'idld', 'ipld')    # el 0 es un valor corriente aunque lo compartan muchas secciones
NO_CALCULADO = -9000                            # por debajo, la fuente marca que no ha podido calcular el valor
PAIS_NUEVO = 1000                               # personas en la provincia para proponer un país que no está en la página
TOTAL, ESPANA = '00', '108'
OTRA_PROVINCIA = re.compile(r'\.\s*(C[aá]diz|C[oó]rdoba|Granada|Huelva|Ja[eé]n|M[aá]laga|Sevilla)$')


# ---------- índice de consultas

def _consultas(nodo, ruta=()):
    """(rótulos desde la raíz, año, número, título) de cada consulta de un índice."""
    ruta += ((nodo.get('label') or nodo.get('descripcion') or '').strip(),)
    if nodo.get('consulta'):
        anio = next((int(x[-4:]) for x in ruta if re.fullmatch(r'(Año )?\d{4}', x)), None)
        yield ruta, anio, int(nodo['consulta']), (nodo.get('consultaTitulo') or '').strip()
    for hijo in nodo.get('children') or []:
        yield from _consultas(hijo, ruta)


def temas(indice):
    """Títulos distintos de las consultas de un índice, sin los de otras provincias. Los de elecciones, con su año: cada
    convocatoria es una tabla nueva."""
    return sorted({f'{t} ({y})' if y and t.startswith('Elecciones') else t
                   for _, y, _, t in _consultas(indice['nodos']) if not OTRA_PROVINCIA.search(t)})


def por_anio(fuente, indice):
    """{año: [consultas]} del índice de la fuente con los datos que usa la página."""
    out = {}
    for ruta, anio, consulta, titulo in _consultas(indice['nodos']):
        if fuente == 'epabra':
            vale = titulo.endswith('por secciones censales')
        else:  # hasta 2022, una consulta para toda Andalucía; desde 2023, una por provincia
            vale = 'Cifras de población (Censo)' in ruta and (
                titulo == 'Población por país de nacionalidad y sexo'
                or titulo == 'Población por nacionalidad y sexo' and ruta[-1] == 'Almería')
        if anio and vale:
            out.setdefault(anio, []).append(consulta)
    return out


def cargadas(fuente, procedencia):
    """{año: [consultas]} de las que salen los datos publicados, de la procedencia de uno de sus documentos."""
    return {int(y): [v['consulta'] if isinstance(v, dict) else v] for y, v in procedencia['consultas_badea'].items()}


# ---------- descarga

class Servidor:
    """Peticiones a la web del IECA, de una en una y con pausa."""

    def __init__(self):
        self._ultima = 0.0

    def pide(self, url, huellas=None, intentos=4, **filtros):
        """El JSON de la respuesta. huellas: lista a la que se añaden la dirección y la huella sha256."""
        url += '?' + urllib.parse.urlencode(filtros, safe=',') if filtros else ''
        espera = 2
        for n in range(1, intentos + 1):
            time.sleep(max(0.0, self._ultima + PAUSA - time.monotonic()))
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': ine.AGENTE}), timeout=180) as r:
                    cuerpo = r.read()
                datos = json.loads(cuerpo)  # cuando falla, el servidor responde 200 con una página HTML
                break
            except (OSError, ValueError):
                if n == intentos:
                    raise
                time.sleep(espera)
                espera *= 2
            finally:
                self._ultima = time.monotonic()
        if huellas is not None:
            huellas.append({'url': url, 'sha256': hashlib.sha256(cuerpo).hexdigest()})
        return datos


def _nodos(nodo):
    yield nodo
    for hijo in nodo.get('children') or []:
        yield from _nodos(hijo)


class Consulta:
    """Una consulta de BADEA: sus notas, sus jerarquías y las peticiones que dan sus datos."""

    def __init__(self, servidor, numero, jerarquias):
        self.servidor, self.numero, self._jerarquias, self.huellas = servidor, numero, jerarquias, []
        self.meta = servidor.pide(f'{API}consulta/metainfo/{numero}', self.huellas)
        territorio = [h for h in self.meta['hierarchies'] if h['levels'] and h['levels'][-1]['name'].startswith('Seccion')]
        if len(territorio) != 1:
            raise ValueError(f'consulta {numero}: tiene {len(territorio)} jerarquías por secciones y se esperaba una')
        self.territorio = territorio[0]['alias']
        hojas = [(str(n['id']), str(n['cod'])) for n in self.nodos(self.territorio) if n.get('isLastLevel')]
        self.almeria = [i for i, c in hojas if re.fullmatch(r'04\d{8}', c)]
        self.resto = [i for i, c in hojas if not c.startswith('04')]
        if not self.almeria:
            raise ValueError(f'consulta {numero}: no trae secciones de Almería')

    def nodos(self, alias):
        """Nodos de una jerarquía, el primero la raíz. Las consultas de un año comparten la de las secciones."""
        jerarquia = next(h['url'].split('/jerarquia/')[1].split('?')[0] for h in self.meta['hierarchies'] if h['alias'] == alias)
        if jerarquia not in self._jerarquias:
            d = self.servidor.pide(f'{API}jerarquia/{jerarquia}', consultaId=self.numero, alias=alias)
            self._jerarquias[jerarquia] = list(_nodos(d['data']))
        return self._jerarquias[jerarquia]

    def filtros(self):
        """Para los dos sexos juntos y todas las nacionalidades, con sus sumas. EPABRA no tiene más dimensión que la sección."""
        out = {}
        for h in self.meta['hierarchies']:
            if h['alias'].startswith('D_SEXO'):
                out[h['alias']] = [str(n['id']) for n in self.nodos(h['alias']) if n['des'] == 'Ambos sexos']
            elif h['alias'].startswith('D_NACIONALIDAD'):
                out[h['alias']] = [str(n['id']) for n in self.nodos(h['alias'])[1:]]
        return {a: ','.join(ids) for a, ids in out.items()}

    def pide(self, secciones, huellas=None):
        """Las respuestas de la consulta para las secciones, en tantas peticiones como hagan falta."""
        filtros, out = self.filtros(), []
        por_lote = SECCIONES_SIMA if filtros else LARGO // (max(map(len, secciones)) + 1)
        for i in range(0, len(secciones), por_lote):
            out.append(self.servidor.pide(f'{API}consulta/{self.numero}', huellas,
                                          **{self.territorio: ','.join(secciones[i:i + por_lote])}, **filtros))
        return out


def fichero(fuente, anio):
    return f'ieca_{fuente}_{anio}.json'


def pide_consultas(consultas, andalucia=False):
    """Lo que hace falta de cada consulta: notas, códigos de sexo y nacionalidad, y datos de las secciones de Almería o de toda
    Andalucía. «huellas»: las peticiones que repite la vigilancia, las notas y los datos de Almería."""
    servidor, jerarquias, partes = Servidor(), {}, []
    for numero in consultas:
        c = Consulta(servidor, numero, jerarquias)
        partes.append({'consulta': numero, 'territorio': c.territorio, 'metainfo': c.meta,
                       'nodos': {a: [{k: n.get(k) for k in ('cod', 'des', 'isLastLevel')} for n in c.nodos(a)] for a in c.filtros()},
                       'respuestas': c.pide(c.almeria, c.huellas) + (c.pide(c.resto) if andalucia else []), 'huellas': c.huellas})
    return partes


def descargar(fuente, anio, consultas, crudos):
    """Descarga las consultas de un año a un solo fichero y devuelve la entrada del registro."""
    ruta = os.path.join(crudos, fichero(fuente, anio))
    with open(ruta + '.parcial', 'w', encoding='utf-8') as f:
        json.dump({'fuente': fuente, 'anio': anio, 'consultas': pide_consultas(consultas, fuente == 'epabra')}, f, ensure_ascii=False)
    os.replace(ruta + '.parcial', ruta)
    return {'tabla': f'{NOMBRE[fuente]} {anio}, consultas {", ".join(map(str, consultas))}', 'url': INDICE.format(NODO[fuente]),
            'fecha': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'bytes': os.path.getsize(ruta), 'sha256': ine.sha256(ruta)}


def anios(fuente, crudos, procedencia, descarga, pedidos=()):
    """({año: [consultas] o None} que rehace la cadena, aviso o None): el último cargado, los pedidos y los que falten en
    datos/. Sin descargar, estos últimos son los que haya en la carpeta."""
    datos = cargadas(fuente, procedencia)
    aviso, publicadas = None, {}
    if descarga:
        try:
            publicadas = por_anio(fuente, Servidor().pide(INDICE.format(NODO[fuente])))
        except (OSError, ValueError, KeyError) as e:
            aviso = f'{NOMBRE[fuente]}: no se ha podido leer el índice de consultas del IECA ({type(e).__name__}: {e}); no se sabe si hay un año nuevo'
        if not publicadas and not aviso:
            aviso = f'{NOMBRE[fuente]}: el índice de consultas del IECA ha cambiado de forma; no se sabe si hay un año nuevo'
        hay = set(publicadas)
    else:
        hay = {int(m.group(1)) for f in os.listdir(crudos) if (m := re.fullmatch(fichero(fuente, r'(\d{4})'), f))}
    nuevos = {a for a in hay - set(datos) if a > min(datos)}
    return {a: publicadas.get(a) or datos.get(a) for a in sorted({max(datos)} | (set(pedidos) & set(datos)) | nuevos)}, aviso


# ---------- lectura

def _filas(parte):
    """(sección, {otra dimensión: código}, {medida: celda}) de cada fila de las respuestas de una consulta."""
    for r in parte['respuestas']:
        alias, medidas = [h['alias'] for h in r['hierarchies']], [m['des'] for m in r['measures']]
        for fila in r['data']:
            if len(fila) != len(alias) + len(medidas):
                raise ValueError(f'consulta {parte["consulta"]}: una fila tiene {len(fila)} celdas y se esperaban {len(alias) + len(medidas)}')
            codigos = {a: str(celda['cod'][-1]) for a, celda in zip(alias, fila)}
            yield codigos.pop(parte['territorio']), codigos, dict(zip(medidas, fila[len(alias):]))


def _valor(celda):
    """El número de una celda o su marca: «se», secreto estadístico; cadena vacía, sin valor."""
    if celda.get('val') not in ('', None):
        return float(celda['val'])
    marca = celda.get('format') or ''
    if marca not in ('', 'se'):
        raise ValueError(f'marca «{marca}» desconocida en una celda del IECA')
    return marca


def _lee(raiz, k):
    with open(os.path.join(raiz, 'datos', k + '.json'), encoding='utf-8') as f:
        return json.load(f)


def _crudo(crudos, fuente, anio):
    with open(os.path.join(crudos, fichero(fuente, anio)), encoding='utf-8') as f:
        return json.load(f)


def consultas_de(crudos, fuente, anio):
    """Los números de las consultas de las que sale el fichero de un año."""
    return [p['consulta'] for p in _crudo(crudos, fuente, anio)['consultas']]


def une(secciones, dibujadas, seccionado):
    """Unión de las secciones con fila y las dibujadas, como las de altas.py."""
    out = {}
    for nivel, largo in (('seccion', 10), ('distrito', 7)):
        a, b = {c[:largo] for c in secciones}, dibujadas[nivel]
        out[nivel] = {'geometria': seccionado, 'en_geometria': len(b), 'con_registro': len(a), 'casadas': len(a & b),
                      'solo_datos': sorted(a - b), 'solo_geometria': sorted(b - a), 'ratio': round(100 * len(a & b) / len(b), 2)}
    return out


def no_casa(union):
    u = union['seccion']
    if u['solo_datos'] or u['solo_geometria']:
        return (f'las secciones no casan una a una con el seccionado de {u["geometria"]}: {u["casadas"]} de {u["en_geometria"]}, '
                f'{len(u["solo_datos"])} solo en los datos')


def _pon(doc, anio, celdas):
    """Escribe en el documento las celdas de sección de un año, y lo añade en todos los niveles si no estaba."""
    seccion = doc['valores']['seccion']
    if anio not in doc['anios']:
        i = bisect.bisect(doc['anios'], anio)  # en su orden, también si llega después que un año posterior
        doc['anios'].insert(i, anio)
        for nivel in doc['valores'].values():
            for fila in nivel.values():
                fila.insert(i, [None, 'sin_dato'])
    i = doc['anios'].index(anio)
    for c in sorted(set(seccion) | set(celdas)):
        seccion.setdefault(c, [[None, 'sin_dato'] for _ in doc['anios']])[i] = celdas.get(c, [None, 'sin_dato'])
    doc['valores']['seccion'] = dict(sorted(seccion.items()))


# ---------- EPABRA

def medidas(crudo):
    """{indicador: (consulta, rótulo de la medida, {sección de Andalucía: número o marca})}."""
    out = {}
    for parte in crudo['consultas']:
        valores = collections.defaultdict(dict)
        for c, _, celdas in _filas(parte):
            for medida, celda in celdas.items():
                nuevo, viejo = _valor(celda), valores[medida].get(c, '')
                if viejo != '' and nuevo not in ('', viejo):
                    raise ValueError(f'consulta {parte["consulta"]}, {c}: dos valores de «{medida}»')
                valores[medida][c] = nuevo if viejo == '' else viejo  # hay consultas con una fila por medida y las demás vacías
        for medida, v in valores.items():
            ks = [k for k, (rotulo, _) in MEDIDAS.items() if re.search(rotulo, medida)]
            if len(ks) > 1 or ks and ks[0] in out:
                raise ValueError(f'consulta {parte["consulta"]}: la medida «{medida}» sirve para más de un indicador o está repetida')
            if ks:
                out[ks[0]] = parte['consulta'], medida, v
    return out


def topes(k, valores):
    """(inferior, superior): los extremos que el IECA ha puesto en lugar de los valores reales, con el número de secciones que
    los comparten; None si no hay. valores: los de todas las secciones de Andalucía."""
    n = collections.Counter(v for v in valores if not isinstance(v, str) and v > NO_CALCULADO)
    bajo, alto = min(n), max(n)
    if bajo == 0 and n[0] < MINIMO_TOPE:  # el IECA no sustituye los ceros: el tope es el menor valor positivo
        bajo = min(v for v in n if v > 0)
    elif bajo == 0 and k in CERO_REAL:
        bajo = None
    return tuple((v, n[v]) if v is not None and n[v] >= MINIMO_TOPE else None for v in (bajo, alto))


def _celda(v, extremos):
    if v is None:
        return list(SIN_FILA)
    if v == 'se':
        return list(SECRETO)
    if v == '':
        return list(VACIA)
    if v <= NO_CALCULADO:
        return list(NO_CALCULABLE)
    for tope, estado, percentil, sentido in zip(extremos, ('cota_inferior', 'cota_superior'), ('0,5', '99,5'), ('menor', 'mayor')):
        if tope and v == tope[0]:
            return [v, estado, f'valor sustituido por el percentil {percentil} de Andalucía ({v}): el real es igual o {sentido}']
    return [v, 'dato']


def _definicion(meta, clave):
    """Párrafos de las notas de la consulta que hablan del indicador, literales."""
    notas = html.unescape(re.sub(r'<br\s*/?>', '\n', meta['metainfo'].get('notes') or ''))
    return [p.strip() for p in notas.split('\n\n') if clave.lower() in p.lower()]


def construye_epabra(raiz, crudos, rehacer, casado, dibujados, G):
    """rehacer: años; casado: {año: seccionado} de los cargados; G: grupos.Grupos, para agregar. Devuelve ({indicador: documento},
    {año nuevo: unión}, pendientes, control)."""
    docs, uniones, pendientes, control = {k: _lee(raiz, k) for k in MEDIDAS}, {}, [], {}
    for anio in rehacer:
        nuevo, seccionado = anio not in casado, casado.get(anio, anio)
        if seccionado not in dibujados:
            pendientes.append({'fuente': 'epabra', 'anio': anio, 'seccionado': seccionado, 'motivo': altas.SIN_SECCIONADO.format(seccionado)})
            continue
        if not G.hay(anio):
            pendientes.append({'fuente': 'epabra', 'anio': anio, 'motivo': f'la población por edades de {anio}, con la que se agrega, no está cargada'})
            continue
        crudo = _crudo(crudos, 'epabra', anio)
        M, dibujadas = medidas(crudo), dibujados[seccionado]['seccion']
        esperados = {k for k, d in docs.items() if nuevo or anio in d['anios']}
        if esperados - set(M):
            raise ValueError(f'EPABRA {anio}: las consultas no traen {", ".join(sorted(esperados - set(M)))}')
        presentes = {c for _, _, v in M.values() for c in v if c.startswith('04')}
        union = une(presentes, dibujados[seccionado], seccionado)
        if nuevo:
            if motivo := no_casa(union):
                pendientes.append({'fuente': 'epabra', 'anio': anio, 'seccionado': seccionado, 'motivo': motivo})
                continue
            uniones[anio] = union
        control[str(anio)] = {'secciones_andalucia': len({c for _, _, v in M.values() for c in v}), 'casadas': union['seccion']['casadas'],
                              'dibujadas': union['seccion']['en_geometria']}
        notas = {p['consulta']: p['metainfo'] for p in crudo['consultas']}
        for k in sorted(esperados):
            consulta, medida, v = M[k]
            extremos, doc = topes(k, v.values()), docs[k]
            _pon(doc, anio, {c: _celda(v.get(c), extremos) for c in dibujadas})
            p = doc['procedencia']
            p['consultas_badea'][str(anio)] = {'consulta': consulta, 'medida': medida}
            p['casado'][str(anio)] = {'seccionado': contornos.anio(seccionado), 'ratio': union['seccion']['ratio'], 'sin_fila': union['seccion']['solo_geometria']}
            p['anios'] = doc['anios']
            if anio == doc['anios'][-1]:
                p['definicion_literal'] = _definicion(notas[consulta], MEDIDAS[k][1])
                p['definicion_fuente'] = f'metainfo.notes de la consulta {consulta}'
                if k == 'ipme' and extremos[0]:
                    p['nota_tope'] = (f'El mínimo de {anio} ({escritura.numero(extremos[0][0], 2)} €) lo comparten {extremos[0][1]} secciones andaluzas: '
                                      'algunas pueden tener ese importe, pero la cota inferior es cierta en todos los casos.')
    con_nuevos = {**casado, **{y: u['seccion']['geometria'] for y, u in uniones.items()}}
    epabra.completa(docs, agregados.Territorio(raiz, os.path.join(AQUI, 'insumos'), con_nuevos), G)
    return docs, uniones, pendientes, control


# ---------- SIMA

def personas(crudo):
    """({sección: {código de nacionalidad: personas}}, {país: nombre})."""
    parte, = crudo['consultas']
    (nacionalidad, nodos), = ((a, n) for a, n in parte['nodos'].items() if a.startswith('D_NACIONALIDAD'))
    out = {}
    for c, codigos, celdas in _filas(parte):
        celda, = celdas.values()
        v = _valor(celda)
        if v == 'se':
            raise ValueError(f'SIMA: {c} trae un recuento secreto')
        fila = out.setdefault(c, {})
        if codigos[nacionalidad] in fila:
            raise ValueError(f'SIMA: {c} trae dos filas de la nacionalidad {codigos[nacionalidad]}')
        fila[codigos[nacionalidad]] = 0 if v == '' else int(v)
    return out, {str(n['cod']): n['des'] for n in nodos if n['isLastLevel']}


def controla(n, paises, del_ine):
    """Motivo por el que los recuentos de un año no valen, o None. del_ine: {sección: (población, españoles)} de la misma
    estadística del INE que explota SIMA."""
    if set(n) != set(del_ine):
        return f'SIMA trae {len(n)} secciones y el INE {len(del_ine)}'
    for nombre, falla in (('los países no suman el total', lambda c: sum(v for p, v in n[c].items() if p in paises) != n[c][TOTAL]),
                          ('la población o la de nacionalidad española no es la que publica el INE',
                           lambda c: (n[c][TOTAL], n[c].get(ESPANA, 0)) != del_ine[c])):
        malas = [c for c in sorted(n) if falla(c)]
        if malas:
            return f'{nombre} en {len(malas)} secciones ({", ".join(malas[:3])}…)'


def construye_sima(raiz, crudos, rehacer, casado, T, cpob, perfil):
    """rehacer: años; casado: {año: seccionado} de los cargados. T: agregados.Territorio con los años del Censo; cpob y perfil,
    sus documentos ya rehechos. Devuelve ({indicador: documento}, {año nuevo: unión}, pendientes, control)."""
    paises = ambitos.paises(raiz)
    docs = {f'{t}{p}': _lee(raiz, f'{t}{p}') for p in paises for t in ('np', 'nd', 'ni', 'nq')}
    uniones, pendientes, control = {}, [], {}
    for anio in rehacer:
        if anio not in cpob['anios']:
            pendientes.append({'fuente': 'sima', 'anio': anio, 'motivo': f'el Censo Anual de {anio}, del que salen las poblaciones, no está cargado'})
            continue
        i, nuevo = cpob['anios'].index(anio), anio not in casado
        censo = {c: (fila[i][0], perfil['u'][c][str(anio)]['t'] - perfil['u'][c][str(anio)]['e'])
                 for c, fila in cpob['valores']['seccion'].items() if fila[i][1] == 'dato'}
        crudo = _crudo(crudos, 'sima', anio)
        n, nombres = personas(crudo)
        if motivo := controla(n, nombres, censo):
            if not nuevo:
                raise ValueError(f'SIMA {anio}: {motivo}')
            pendientes.append({'fuente': 'sima', 'anio': anio, 'motivo': motivo})
            continue
        if nuevo:
            seccionado = T.casado[anio]
            uniones[anio] = une(n, {'seccion': set(censo), 'distrito': {c[:7] for c in censo}}, seccionado)
        for p in paises:
            _pon(docs[f'np{p}'], anio, {c: [round(100 * x.get(p, 0) / x[TOTAL], 2), 'dato', x.get(p, 0)] if x[TOTAL] else list(ambitos.SIN_POBLACION)
                                        for c, x in n.items()})
        provincia = collections.Counter()
        for x in n.values():
            provincia.update({p: v for p, v in x.items() if p in nombres and p not in paises and p != ESPANA})
        pendientes += [{'fuente': 'sima', 'anio': anio, 'motivo': f'{nombres[p]} tiene {v} personas en la provincia y no está entre los países de la página'}
                       for p, v in provincia.most_common() if v > PAIS_NUEVO]
        control[str(anio)] = {'secciones': len(n), 'personas': sum(x[TOTAL] for x in n.values()), 'paises_suman_el_total': len(n)}
        consulta = crudo['consultas'][0]['consulta']
        for doc in docs.values():
            p = doc['procedencia']
            p['consultas_badea'][str(anio)] = consulta
    D = {**docs, 'cpob': cpob, 'perfil': perfil}
    for k, V in ambitos.nacionalidades_censo(D.__getitem__, paises, T).items():
        docs[k]['procedencia'], docs[k]['valores'] = ambitos.procedencia(k, docs[k], V), V
        docs[k]['anios'] = docs[k]['procedencia']['anios'] = docs[f'np{k[2:]}']['anios']
    return docs, uniones, pendientes, control


# ---------- manifiesto

def registra(man, fuente, fechas, consultas):
    """La fuente en el manifiesto (en memoria) con los años que se han rehecho. fechas: las de su descarga; consultas:
    {año: [números]}."""
    F = man['fuentes'][fuente]
    for anio, cc in consultas.items():
        F['consultas'][str(anio)] = cc if fuente == 'epabra' else cc[0]
    F['anios'] = sorted(map(int, F['consultas']))
    F['ultimo'] = F['anios'][-1]
    F['consulta'] = sorted({*F['consulta'], *fechas})
    que = {'epabra': 'Empleo y pensiones: IECA, EPABRA, indicadores por secciones censales',
           'sima': 'Nacionalidad por país: IECA, SIMA, explotación del Censo Anual de Población'}[fuente]
    dias = [escritura.fecha(x) for x in F['consulta']]
    F['pie'] = f'{que}, {F["anios"][0]} a {F["ultimo"]} (CC BY 4.0), consultas BADEA del {" al ".join(sorted({dias[0], dias[-1]}, key=dias.index))}'


# ---------- comprobación de años cargados

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--crudos', required=True)
    ap.add_argument('--fuente', required=True, choices=sorted(NODO))
    ap.add_argument('--anios', required=True, help='2024 o 2016-2025')
    ap.add_argument('--descargar', action='store_true', help='descarga los años que falten en la carpeta')
    a = ap.parse_args()
    raiz = os.path.dirname(AQUI)
    primero, _, ultimo = a.anios.partition('-')
    pedidos = range(int(primero), int(ultimo or primero) + 1)
    man = _lee(raiz, 'manifiesto')
    casado = altas.casados(man, a.fuente)
    if a.descargar:
        os.makedirs(a.crudos, exist_ok=True)
        publicadas = por_anio(a.fuente, Servidor().pide(INDICE.format(NODO[a.fuente])))
        for anio in pedidos:
            if not os.path.exists(os.path.join(a.crudos, fichero(a.fuente, anio))):
                t = time.monotonic()
                r = descargar(a.fuente, anio, publicadas[anio], a.crudos)
                print(f'{r["tabla"]}: {r["bytes"]} B en {time.monotonic() - t:.0f} s', flush=True)
    if a.fuente == 'epabra':
        ins = os.path.join(AQUI, 'insumos')
        G = grupos.EnContorno(grupos.Grupos(grupos.lee_insumo(ins), _lee(raiz, 'perfil'), _lee(raiz, 'perfil_padron')), ins)
        docs, uniones, pendientes, control = construye_epabra(raiz, a.crudos, pedidos, casado, altas.dibujados(raiz), G)
    else:
        T = agregados.Territorio(raiz, os.path.join(AQUI, 'insumos'), altas.casados(man, 'censo'))
        docs, uniones, pendientes, control = construye_sima(raiz, a.crudos, pedidos, casado, T, _lee(raiz, 'cpob'), _lee(raiz, 'perfil'))
    inf = compara.compara(docs, {k: _lee(raiz, k) for k in docs})
    print(json.dumps({'control': control, 'pendientes': pendientes, 'años nuevos': sorted(uniones)}, ensure_ascii=False))
    print(f'indicadores {len(docs)}, celdas {inf["celdas_comparadas"]}, iguales {inf["celdas_iguales"]}, diferencias {inf["diferencias"]}')
    for t, n in sorted(inf['tipos'].items())[:40]:
        print(f'  {t}: {n}', inf['ejemplos'].get(t, ''))
    return 1 if inf['diferencias'] else 0


if __name__ == '__main__':
    sys.exit(main())
