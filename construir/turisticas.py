"""Viviendas turísticas: estadística experimental del INE «Medición del número de viviendas turísticas en España y su
capacidad», todas las ediciones desde agosto de 2020.

Cinco indicadores: vtn (viviendas turísticas), vtpl (plazas), vtpv (plazas por vivienda), vtp (porcentaje sobre el total de
viviendas) y vtd (viviendas turísticas por km²). Sección y distrito salen de la tabla 5, un libro xlsx por edición;
municipio y provincia, de las tablas 39363 y 39366. Los demás ámbitos son agregados propios.

- Casado. El INE no dice qué seccionado usa cada edición: se deduce de los códigos (casa()). Los libros de 2020 a 2023 traen
  el de 2011 y los siguientes el de 2024.
- Denominador. Hasta febrero de 2023 el porcentaje del INE divide por las viviendas del Censo de 2011 y desde agosto de
  2023 por las del Censo de 2021: la serie se rompe entre las dos ediciones (CORTE). En agosto de 2023 las viviendas
  turísticas siguen en las secciones de 2011 y el porcentaje de sección y distrito no vale.
- Porcentaje de los ámbitos propios: viviendas turísticas entre las viviendas familiares del mismo censo que usa el INE, el de
  2021 (insumos/vivienda_2021.json, por sección) desde el corte y el de 2011 (insumos/viviendas_2011.json, por municipio) antes.
  comprueba_denominador() los contrasta con el que publica el INE por municipio. Los ámbitos que parten un municipio no lo
  tienen antes del corte: faltan las viviendas de 2011 por sección.
- Los centros de servicios sociales de la capital reparten las secciones que comparten (agregados.Territorio).
- Una edición nueva entra sola si pasa los mismos controles que las publicadas; si no, queda pendiente con su motivo.
"""
import collections
import decimal
import json
import os
import re

import agregados
import densidad
import escritura
import ine
import libro as lb

CARPETA = 'https://www.ine.es/experimental/viv_turistica/'
PAGINA = CARPETA + 'exp_viv_turistica_descarga.htm'
URL = CARPETA + 'exp_viv_turistica_tabla5_{}.xlsx'
ENLACE = re.compile(r'exp_viv_turistica_tabla5_([A-Z]{3}\d{4})\.xlsx')
FUENTE = ('INE, estadística experimental «Medición del número de viviendas turísticas en España y su capacidad», tabla 5 '
          '(distritos y secciones censales) y tablas 39363 y 39366 (municipios y provincias)')
TABLAS = ['39363', '39366']
CONCEPTOS = {'n': 'Viviendas turísticas', 'pl': 'Plazas', 'pv': 'Plazas por vivienda turística',
             'p': 'Porcentaje de viviendas turísticas sobre el total de viviendas censadas'}
INDICADORES = {'vtp': ('5, 39366', 'Viviendas turísticas sobre el total de viviendas', 'porcentaje'),
               'vtn': ('5, 39363', 'Viviendas turísticas', 'viviendas'),
               'vtpl': ('5, 39363', 'Plazas en viviendas turísticas', 'plazas'),
               'vtpv': ('5, 39363', 'Plazas por vivienda turística', 'plazas por vivienda'),
               'vtd': ('5, 39363', 'Viviendas turísticas por km²', 'viviendas por km²')}
HOJAS = {'distrito': ('Distrit', 7), 'seccion': ('Secc', 10)}  # comienzo del nombre de la hoja y cifras del código
UNIDADES = {'UNIDAD1': 'Viviendas', 'UNIDAD2': 'Plazas', 'UNIDAD3': 'Plazas', 'UNIDAD4': 'Porcentaje'}
CORTE = 'vt202308'    # primera edición con las viviendas del Censo de 2021 en el denominador
CENSO, CENSO_ANTES = 2021, 2011
PRIMER_SECCIONADO = 2011  # el del Censo con el que el INE calcula las primeras ediciones; los de 2012 y 2013 son iguales
LIMITE = 0.1          # puntos entre el porcentaje propio de un municipio y el del INE a partir de los que no se da el propio
BERJA, BALANEGRA = '04029', '04904'

SIN_VIVIENDAS = [None, 'no_procede', 'área sin viviendas turísticas: el INE no da el dato por carecer de sentido']
OCULTO = [None, 'oculto', 'el INE protege el porcentaje por secreto estadístico; publica el número de viviendas turísticas y sus plazas']
SIN_SEPARAR = [None, 'no_procede', 'hasta agosto de 2023 el INE da un solo dato para Berja y Balanegra, segregada de Berja en 2015: no se pueden separar']
OTRO_CODIGO = [None, 'no_procede', 'el INE divide las viviendas turísticas de la sección o el distrito de 2011 entre las viviendas del '
               'Censo de 2021 del mismo código, que puede ser otro territorio']
SIN_CENSO_2011 = [None, 'no_calculable', 'faltan las viviendas del Censo de 2011 por sección, que son su denominador: el INE solo las da en '
                  'una consulta manual y no están cargadas']
SIN_SECCION_2021 = [None, 'no_calculable', 'el denominador es el Censo de 2021 y en su seccionado la unidad no tiene ninguna sección']
SIN_COBERTURA = [None, 'sin_dato', 'alguna de sus unidades tiene el porcentaje oculto y sin ella no se llega al 95 % de la población']


# ---------- ediciones

def _abreviaturas():
    return [m[:3].upper() for m in escritura.MESES]


def edicion(periodo):
    """«MAY2026», como la nombra el INE, de vt202605."""
    return _abreviaturas()[int(periodo[6:]) - 1] + periodo[2:6]


def periodo(ed):
    return f'vt{ed[3:]}{_abreviaturas().index(ed[:3]) + 1:02d}'


def nombres(p):
    """Entrada del periodo en el manifiesto: fecha para ordenar, etiqueta corta y larga."""
    mes = escritura.MESES[int(p[6:]) - 1]
    return {'fecha': f'{p[2:6]}-{p[6:]}', 'corta': f'{mes[:3].capitalize()}. {p[2:6]}', 'larga': f'{mes} de {p[2:6]}'}


def libro(p):
    return f'vt_{edicion(p)}.xlsx'


def publicadas(procedencia):
    """Periodos que ya están en datos/, de la procedencia de uno de sus documentos."""
    return [x['id'] for x in procedencia['periodos']]


def ediciones(crudos, conocidas, descargar):
    """(periodos en orden, aviso o None): los conocidos y, además, los que enlaza la página del INE o, sin descargar, los que
    haya en la carpeta."""
    vistos, aviso = set(), None
    if descargar:
        try:
            vistos = {periodo(e) for e in ENLACE.findall(ine.pagina(PAGINA))}
        except OSError as e:
            aviso = f'viviendas turísticas: no se ha podido leer {PAGINA} ({e}); no se sabe si hay ediciones nuevas'
        if not vistos and not aviso:
            aviso = f'viviendas turísticas: {PAGINA} ya no enlaza los libros de la tabla 5; no se sabe si hay ediciones nuevas'
    else:
        vistos = {periodo(m.group(1)) for f in os.listdir(crudos) if (m := re.fullmatch(r'vt_([A-Z]{3}\d{4})\.xlsx', f))}
    return sorted(set(conocidas) | vistos), aviso


def descargar(p, crudos):
    return {'tabla': f'5, edición de {nombres(p)["larga"]}', **ine.baja(URL.format(edicion(p)), os.path.join(crudos, libro(p)), lb.completo)}


# ---------- lectura

def redondea(x, decimales=2):
    """Como redondea el INE: 4,125 es 4,13."""
    return float(decimal.Decimal(repr(x)).quantize(decimal.Decimal(1).scaleb(-decimales), decimal.ROUND_HALF_UP))


def lee(ruta, p, provincia='04'):
    """{nivel: {código: {n, pl, pv, p, oculto}}} de la provincia, con la estructura de cada fila comprobada."""
    out, esperado = {}, f'{p[2:6]}M{p[6:]}'
    with lb.Libro(ruta) as L:
        for nivel, (inicio, cifras) in HOJAS.items():
            hojas = [h for h in L.hojas if h.startswith(inicio)]
            if len(hojas) != 1:
                raise ValueError(f'el libro trae las hojas {", ".join(L.hojas)} y se esperaba una de {nivel}')
            filas, cabecera, datos = L.filas(hojas[0]), None, {}
            for fila in filas:
                if cabecera is None:
                    cabecera = {col: str(v).upper().replace('PLAZA POR', 'PLAZAS POR') for col, v in L.valores(fila).items()}
                    continue
                c = L.primero(fila)
                if isinstance(c, str) and c.startswith(provincia):
                    datos[c] = _fila(c, {cabecera[col]: v for col, v in L.valores(fila).items() if col in cabecera}, cifras, esperado)
            if not datos:
                raise ValueError(f'la hoja «{hojas[0]}» no trae filas de la provincia {provincia}')
            out[nivel] = datos
    return out


def _fila(c, d, cifras, esperado):
    otras = {k: d.get(k) for k, v in UNIDADES.items() if d.get(k) != v}
    if len(c) != cifras or otras or d.get('PERIODO') != esperado:
        raise ValueError(f'{c}: código, unidades o periodo distintos de los esperados ({otras or d.get("PERIODO")})')
    n, pl, pv, p = (d.get(k) for k in ('VIVIENDA TURISTICA', 'PLAZAS', 'PLAZAS POR VIVIENDA TURISTICA', 'PORCENTAJE VIVIENDA TURISTICA'))
    oculto = 'secreto' in d.get('NOTA4', '')
    if n is None or pl is None or n != int(n) or pl != int(pl):
        raise ValueError(f'{c}: el número de viviendas turísticas o el de plazas no es un entero')
    if (n == 0) != d.get('NOTA3', '').startswith('Área sin viviendas turísticas') or (n == 0) != (pv is None) or (n == 0 and pl != 0):
        raise ValueError(f'{c}: {n:.0f} viviendas turísticas no concuerda con sus plazas o con la nota del INE')
    if n and abs(pl / n - pv) > 0.0051:
        raise ValueError(f'{c}: las plazas por vivienda ({pv}) no son {pl:.0f} entre {n:.0f}')
    if oculto != (p is None):
        raise ValueError(f'{c}: porcentaje {"con" if p is not None else "sin"} valor y nota «{d.get("NOTA4", "")}»')
    return {'n': int(n), 'pl': int(pl), 'pv': pv, 'p': p, 'oculto': oculto}


def oficiales(crudos, provincia='04'):
    """{concepto: {código de municipio o de la provincia: {periodo: valor o None}}} de las tablas 39363 y 39366."""
    de_nombre, out = {v: k for k, v in CONCEPTOS.items()}, {k: {} for k in CONCEPTOS}
    for t in TABLAS:
        with open(os.path.join(crudos, f'{t}.json'), encoding='utf-8') as f:
            series = json.load(f)
        for s in series:
            md = {m['T3_Variable']: m for m in s['MetaData']}
            terr = md.get('Municipios') or md.get('Provincias')
            c = str(terr['Codigo']) if terr else ''
            if c.startswith(provincia) and len(c) == (5 if 'Municipios' in md else 2):
                k = de_nombre.get(md['Concepto turístico']['Nombre'])
                if k is None:
                    raise ValueError(f'tabla {t}: concepto «{md["Concepto turístico"]["Nombre"]}» desconocido')
                out[k][c] = {f'vt{x["Anyo"]}{x["T3_Periodo"][1:]}': x.get('Valor') for x in s['Data']}
    vacios = [CONCEPTOS[k] for k, v in out.items() if provincia not in v]
    if vacios:
        raise ValueError(f'las tablas 39363 y 39366 no traen la provincia en: {", ".join(vacios)}')
    return out


# ---------- controles

def casa(filas, dibujados, anterior):
    """Seccionado cargado con el que casa la edición: el libro trae todos sus códigos, y los que trae de más no tienen
    viviendas turísticas. Si casan varios, el de la edición anterior."""
    def sin_casar(sd):
        return sum(len(dibujados[sd][nv] - set(filas[nv])) + sum(1 for c, x in filas[nv].items() if c not in dibujados[sd][nv] and x['n'])
                   for nv in HOJAS)
    fallos = {sd: sin_casar(sd) for sd in dibujados}
    validos = sorted(sd for sd, n in fallos.items() if not n)
    if anterior in validos:
        return anterior
    if len(validos) == 1:
        return validos[0]
    if validos:
        raise ValueError(f'sus códigos casan con los seccionados de {", ".join(map(str, validos))} y ninguno es el de la edición anterior')
    cerca = min(fallos, key=fallos.get)
    raise ValueError(f'sus códigos no casan con ningún seccionado cargado; el más próximo es el de {cerca}, con {fallos[cerca]} códigos sin casar')


def comprueba_sumas(filas, ofi, p):
    """Las secciones suman su distrito y su municipio, y los municipios la provincia, en viviendas y en plazas. Devuelve el
    número de sumas; lanza ValueError si alguna no cuadra."""
    sumas = 0
    for k in ('n', 'pl'):
        distrito, municipio = collections.Counter(), collections.Counter()
        for c, x in filas['seccion'].items():
            distrito[c[:7]] += x[k]
            municipio[c[:5]] += x[k]
        publicado = {c: v[p] for c, v in ofi[k].items() if v.get(p) is not None}
        if '04' not in publicado:
            raise ValueError('las tablas 39363 y 39366 no traen todavía la edición')
        parejas = [(c, distrito[c], x[k]) for c, x in filas['distrito'].items()]
        parejas += [(c, municipio[c], publicado.get(c, 0)) for c in set(municipio) | (set(publicado) - {'04'})]
        parejas.append(('04', sum(municipio.values()), publicado['04']))
        sumas += len(parejas)
        for c, suma, total in parejas:
            if suma != total:
                raise ValueError(f'{c}: las secciones suman {suma} y el INE publica {total:.0f} ({CONCEPTOS[k].lower()})')
    return sumas


def censo_de(p):
    """Año del censo cuyas viviendas son el denominador del porcentaje en la edición."""
    return CENSO if p >= CORTE else CENSO_ANTES


def comprueba_denominador(ofi, viviendas, p):
    """Porcentaje propio de cada municipio (viviendas turísticas entre viviendas de su censo) frente al del INE. Lanza
    ValueError si alguno se separa más de LIMITE puntos: el INE habría cambiado de denominador."""
    dif = {c: abs(redondea(100 * ofi['n'][c][p] / viviendas[censo_de(p)][c]) - v[p]) for c, v in ofi['p'].items() if c != '04' and v.get(p) is not None}
    peor = max(dif, key=dif.get)
    if dif[peor] > LIMITE:
        raise ValueError(f'el porcentaje del INE en {peor} se separa {dif[peor]:.2f} puntos del que dan las viviendas del Censo de {censo_de(p)}: '
                         'puede haber cambiado de denominador')
    return {'municipios': len(dif), 'iguales': sum(d < 0.005 for d in dif.values()), 'diferencia_maxima': round(dif[peor], 2)}


# ---------- valores

class Edicion:
    """Una edición comprobada: recuentos por sección, distrito, municipio y provincia, y el seccionado con el que casa."""
    def __init__(self, p, ruta, ofi, dibujados, viviendas, anterior):
        self.p, self.filas, self.ofi = p, lee(ruta, p), ofi
        self.seccionado = casa(self.filas, dibujados, anterior)
        self.casados = {nv: dibujados[self.seccionado][nv] for nv in HOJAS}
        self.sumas = comprueba_sumas(self.filas, ofi, p)
        self.denominador = comprueba_denominador(ofi, viviendas, p)

    def sin_separar(self, c):
        return c in (BERJA, BALANEGRA) and self.p not in self.ofi['n'][BALANEGRA]

    def recuento(self, k, nivel, c):
        """Viviendas (n) o plazas (pl) de una sección, un distrito, un municipio o la provincia. Berja lleva las de Balanegra
        mientras el INE no las separa."""
        return self.filas[nivel][c][k] if nivel in HOJAS else int(self.ofi[k][c].get(self.p) or 0)

    def oculta(self, nivel, c):
        """El INE protege el porcentaje de la unidad."""
        if nivel in HOJAS:
            return self.filas[nivel][c]['oculto']
        return self.ofi['p'][c].get(self.p) is None and not self.sin_separar(c)

    def publicado(self, k, nivel, c):
        """Celda con el valor del INE en sección, distrito, municipio o provincia."""
        if nivel in HOJAS:
            if c not in self.casados[nivel]:
                return [None, 'sin_dato']
            x = self.filas[nivel][c]
        else:
            if self.sin_separar(c):
                return list(SIN_SEPARAR)
            x = {q: self.ofi[q][c].get(self.p) for q in CONCEPTOS}
        if k in ('n', 'pl'):
            return [int(x[k]), 'dato']
        if k == 'pv':
            return [redondea(x['pv']), 'dato'] if x['n'] else list(SIN_VIVIENDAS)
        if nivel in HOJAS and self.p >= CORTE and self.seccionado < CENSO:
            return list(OTRO_CODIGO)
        return list(OCULTO) if self.oculta(nivel, c) else [redondea(x['p']), 'dato']


def _viviendas(insumos):
    """{censo: {código: viviendas familiares}}: el de 2021 por sección y municipio, suma de las columnas de la consulta; el de 2011
    por municipio, con las de Balanegra en Berja."""
    with open(os.path.join(insumos, 'vivienda_2021.json'), encoding='utf-8') as f:
        secciones = {c: sum(x) for c, x in json.load(f)['seccion'].items()}
    de_2021 = collections.Counter(secciones)
    for c, n in secciones.items():
        de_2021[c[:5]] += n
    with open(os.path.join(insumos, 'viviendas_2011.json'), encoding='utf-8') as f:
        return {CENSO: de_2021, CENSO_ANTES: collections.Counter(json.load(f)['municipio'])}


class Agregados:
    """Celdas de los ámbitos propios: sumas, cocientes de sumas y el porcentaje con las viviendas del censo de cada edición."""
    def __init__(self, raiz, insumos, eds, viviendas, cpob):
        self.T = agregados.Territorio(raiz, insumos, {e.p: e.seccionado for e in eds})
        self.viviendas, self.cpob = viviendas, cpob
        self.cobertura = {}

    def _suma(self, k, e, nivel, c):
        """(suma sin redondear, None) o (None, celda sin valor que corresponde a la unidad)."""
        mm, motivo = self.T.miembros(nivel, c, e.p)
        if motivo:
            return None, [None, 'no_procede', motivo]
        return sum(e.recuento(k, nv, m) * w for nv, m, w in mm), None

    def recuento(self, k, e, nivel, c):
        n, sin = self._suma(k, e, nivel, c)
        return sin or [int(round(n)), 'dato']

    def plazas_por_vivienda(self, e, nivel, c):
        (n, sin), (pl, _) = self._suma('n', e, nivel, c), self._suma('pl', e, nivel, c)
        return sin or ([redondea(pl / n), 'dato'] if n else list(SIN_VIVIENDAS))

    def _poblacion(self, e, nivel, c):
        """Población del Censo Anual de una unidad miembro: el municipio en el año de la edición; la sección, en el de su
        seccionado. None si no está cargada."""
        anio = int(e.p[2:6]) if nivel == 'municipio' else e.seccionado
        fila = self.cpob['valores'][nivel].get(c)
        return fila[self.cpob['anios'].index(anio)][0] if fila and anio in self.cpob['anios'] else None

    def porcentaje(self, e, nivel, c):
        mm, motivo = self.T.miembros(nivel, c, e.p)
        if motivo:
            return [None, 'no_procede', motivo]
        base = {m: w for nv, m, w in mm if nv == 'municipio'}  # {unidad con viviendas en el censo: parte que entra}
        if len(base) < len(mm):
            if e.p < CORTE:
                return list(SIN_CENSO_2011)
            de_censo = self.T.viviendas_de(nivel, c, e.seccionado)
            if not de_censo:
                return list(SIN_SECCION_2021)
            base.update(de_censo)
        fuera = {m for nv, m, _ in mm if e.oculta(nv, m)}
        celda, cob = list(SIN_COBERTURA), None
        # una sección oculta solo se puede apartar si sus viviendas de 2021 son las de una sección con el mismo código
        if fuera <= base.keys():
            pob = {m: self._poblacion(e, nv, m) for nv, m, _ in mm} if fuera else {}
            if not fuera:
                cob = 100.0
            elif None not in pob.values():
                cob = 100 * (1 - sum(pob[m] * w for _, m, w in mm if m in fuera) / sum(pob[m] * w for _, m, w in mm))
            if cob is not None and cob >= agregados.MINIMO:
                n = sum(e.recuento('n', nv, m) * w for nv, m, w in mm if m not in fuera)
                celda = [redondea(100 * n / sum(self.viviendas[censo_de(e.p)][m] * w for m, w in base.items() if m not in fuera)), 'dato']
        self.cobertura.setdefault(nivel, {}).setdefault(c, {})[e.p] = {
            'miembros': len(mm), 'excluidos': sorted(fuera), 'pob_cubierta_pct': cob and agregados.declarada(cob),
            'estado': celda[1], 'regla': agregados.REGLA}
        return celda


def _densidad(S, nivel, c, seccionado, celda):
    if celda[0] is None:
        return list(celda)
    km2 = S.km2(nivel, c, seccionado)
    return [redondea(celda[0] / km2), 'dato'] if km2 else [None, 'sin_dato']


def construye(raiz, insumos, crudos, conocidas, dibujados, cpob):
    """conocidas: periodos que ya están en datos/. dibujados: altas.dibujados(). cpob: documento de población del Censo Anual
    de la misma ejecución. Devuelve ({indicador: documento}, controles para Método, pendientes)."""
    ofi, viviendas = oficiales(crudos), _viviendas(insumos)
    eds, pendientes = [], []
    for p in ediciones(crudos, conocidas, False)[0]:
        try:
            eds.append(Edicion(p, os.path.join(crudos, libro(p)), ofi, dibujados, viviendas, eds[-1].seccionado if eds else PRIMER_SECCIONADO))
        except ValueError as e:
            if p in conocidas:
                raise ValueError(f'viviendas turísticas, {nombres(p)["larga"]}: {e}') from e
            pendientes.append({'fuente': 'vt', 'anio': nombres(p)['larga'], 'motivo': str(e)})
    A, S = Agregados(raiz, insumos, eds, viviendas, cpob), densidad.Superficies(raiz, insumos)
    unidades = {'provincia': ['04'], 'municipio': A.T.MUN,
                **{nv: sorted(set().union(*(e.casados[nv] for e in eds))) for nv in HOJAS},
                **{nv: A.T.unidades(nv) for nv in agregados.PROPIOS if nv != 'provincia'}}
    propio = {'vtn': lambda *x: A.recuento('n', *x), 'vtpl': lambda *x: A.recuento('pl', *x), 'vtpv': A.plazas_por_vivienda, 'vtp': A.porcentaje}
    valores = {}
    for k, q in (('vtp', 'p'), ('vtn', 'n'), ('vtpl', 'pl'), ('vtpv', 'pv')):
        valores[k] = {nv: {c: [propio[k](e, nv, c) if nv in agregados.CLAVE else e.publicado(q, nv, c) for e in eds] for c in cc}
                      for nv, cc in unidades.items()}
    valores['vtd'] = {nv: {c: [_densidad(S, nv, c, e.seccionado, x) for e, x in zip(eds, fila)] for c, fila in us.items()}
                      for nv, us in valores['vtn'].items()}
    docs = {}
    for k in INDICADORES:
        docs[k] = {'procedencia': _procedencia(k, eds, list(unidades)), 'periodos': [{'id': e.p} for e in eds], 'anios': [], 'valores': valores[k]}
    docs['vtp']['cobertura_agregado'] = A.cobertura
    return docs, _controles(eds, docs), pendientes


def _procedencia(k, eds, niveles):
    tabla, nombre, unidad = INDICADORES[k]
    suma = ('Demás ámbitos: agregado propio, {} de sus municipios o, si parten un municipio, de las secciones que componen su '
            'territorio en el seccionado de la edición. Los centros de servicios sociales de la capital reparten las secciones que comparten.')
    oficial = 'Municipio y provincia: valor que publica el INE. '
    p = {'fuente': FUENTE, 'organismo': 'Instituto Nacional de Estadística', 'tabla': tabla, 'indicador': nombre, 'unidad': unidad,
         'niveles': niveles, 'pagina': PAGINA,
         'periodos': [{'id': e.p, 'referencia': nombres(e.p)['larga'], 'edicion': edicion(e.p), 'seccionado': e.seccionado,
                       'denominador': f'Censo de {censo_de(e.p)}'} for e in eds],
         'casado': 'Sección y distrito: cada edición casa con el seccionado cargado cuyos códigos trae todos (ratio 100 %). Los códigos '
                   'que el libro trae de más, extinguidos o posteriores, tienen 0 viviendas turísticas y quedan fuera.',
         'agregados': {
             'vtn': oficial + suma.format('suma'), 'vtpl': oficial + suma.format('suma'),
             'vtpv': oficial + suma.format('suma de las plazas entre suma de las viviendas turísticas'),
             'vtp': oficial + 'Demás ámbitos: derivado, viviendas turísticas de la unidad entre sus viviendas familiares, por 100. Desde '
                    f'{nombres(CORTE)["larga"]}, las del Censo de {CENSO} (consulta a medida del INE, la del bloque Vivienda); antes, las del Censo '
                    f'de {CENSO_ANTES} por municipio (tabla 9mun04), así que los ámbitos que parten un municipio no lo tienen. Una unidad con el '
                    'porcentaje oculto no entra (regla 4), con la cobertura de población declarada (mínimo 95 %).',
             'vtd': 'Las mismas viviendas turísticas que vtn, sumadas igual. En los barrios, las zonas de la capital y las zonas ERACIS, entre la '
                    'superficie de sus secciones enteras en el seccionado de la edición, que en varias incluye monte, puerto, rambla o suelo '
                    'rústico.'}[k],
         'nota': 'Estadística experimental del INE, con recuentos de las plataformas de alquiler turístico. Las ediciones no son siempre del mismo '
                 'mes: la diferencia entre invierno y verano puede recoger estacionalidad.',
         'construido_por': 'construir/turisticas.py'}
    if k == 'vtp':
        p['corte'] = {'periodo': CORTE, 'motivo': f'hasta febrero de 2023 el INE divide por las viviendas del Censo de 2011 y desde {nombres(CORTE)["larga"]} '
                                                  f'por las del Censo de {CENSO}: el porcentaje de antes no se compara con el de después'}
        p['secreto'] = 'El INE protege el porcentaje de algunas unidades, no su número de viviendas turísticas ni sus plazas.'
    if k == 'vtd':
        p['derivado'] = ('Viviendas turísticas entre la superficie de la unidad (EPSG:3035): sección y distrito, la del seccionado con el que casa la '
                         'edición; barrio, zona de la capital y zona ERACIS, la suma de las de sus secciones en él; municipio y niveles superiores, '
                         'la del límite de 2026 (datos/unidades.json).')
    return p


def _controles(eds, docs):
    """Bloque «viv_turistica» de datos/comprobaciones.json."""
    casado, secreto, sin_viviendas = [], {}, {}
    for e in eds:
        sobran = {nv: sorted(set(e.filas[nv]) - e.casados[nv]) for nv in HOJAS}
        casado.append({'periodo': e.p, 'seccionado': e.seccionado, 'secciones': len(e.filas['seccion']), 'distritos': len(e.filas['distrito']),
                       'casadas': len(e.casados['seccion']), 'en_geometria': len(e.casados['seccion']), 'ratio_geometria': 100.0,
                       'secciones_de_mas_con_0': sobran['seccion'], 'distritos_de_mas_con_0': sobran['distrito'], 'sumas': e.sumas})
        ocultas = {nv: sorted(c for c in e.casados[nv] if e.filas[nv][c]['oculto']) for nv in HOJAS}
        ocultas['municipio'] = sorted(c for c in e.ofi['p'] if e.oculta('municipio', c) and c != '04')
        if any(ocultas.values()):
            secreto[e.p] = ocultas
        sin_viviendas[e.p] = {nv: sum(e.filas[nv][c]['n'] == 0 for c in e.casados[nv]) for nv in HOJAS}
    total = {k: docs[k]['valores']['provincia']['04'] for k in ('vtn', 'vtpl', 'vtp')}
    return {'fuente': FUENTE, 'casado': casado,
            'totales_provincia': {e.p: {'viviendas': total['vtn'][i][0], 'plazas': total['vtpl'][i][0], 'porcentaje': total['vtp'][i][0]}
                                  for i, e in enumerate(eds)},
            'porcentaje_propio': {e.p: {'censo': censo_de(e.p), **e.denominador} for e in eds},
            'secreto': secreto, 'sin_viviendas': sin_viviendas}


def pie(p):
    """La fuente en el pie de la página. p: procedencia de uno de sus indicadores."""
    ids = [x['id'] for x in p['periodos']]
    return (f'Viviendas turísticas: {FUENTE}, {len(ids)} ediciones, de {nombres(ids[0])["larga"]} a {nombres(ids[-1])["larga"]}, consulta del '
            f'{escritura.fecha(p["consulta"])}; y, para el porcentaje de los agregados propios hasta febrero de 2023, INE, Censos de Población y '
            f'Viviendas {CENSO_ANTES}, viviendas familiares por municipio (tabla 9mun04)')


def registra(man, doc):
    """Fuente «vt» y periodos del manifiesto (en memoria) con las ediciones de doc."""
    p = doc['procedencia']
    F, ids = man['fuentes']['vt'], [x['id'] for x in p['periodos']]
    man['periodos'].update({i: nombres(i) for i in ids})
    F.update({'fuente': FUENTE, 'periodos': ids, 'consulta': [p['consulta']], 'aportado': [],
              'tablas': [{'tabla': t, 'ficheros': ff, 'periodos': ids, 'agregado_propio': [], 'consulta': [p['consulta']]} for t, ff in (
                  ('5', list(INDICADORES)), ('39363', ['vtn', 'vtpl', 'vtpv', 'vtd']), ('39366', ['vtp']))],
              'casado': {nv: {x['id']: {'seccionado': x['seccionado'], 'fichero': f'geo/{nv}_{x["seccionado"]}.json', 'ratio': 100.0,
                                        'codigos_identicos': True} for x in p['periodos']} for nv in HOJAS},
              'base_poblacion': 'Censo Anual de Población a 1 de enero: sección y distrito, el año del seccionado de la edición; municipio y '
                                'niveles superiores, el año de la edición.',
              'pie': pie(p)})
    F.pop('no_casado', None)
