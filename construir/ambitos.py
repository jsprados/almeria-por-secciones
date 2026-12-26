#!/usr/bin/env python3
"""Ámbitos de los datos que se publican por secciones: nacionalidades por país (IECA, Censo Anual desde 2021 y Padrón
hasta 2020), establecimientos (IECA, 2024), grado de urbanización (IECA, 2024), empleo, pensiones y estudios de EPABRA (IECA),
Censo de 2021 a medida (INE), elecciones y perfil del Padrón (INE, hasta 2020). Fase 4 de la cadena.

Se parte de los recuentos por sección que están en datos/ (los del Censo a medida, en insumos/vivienda_2021.json y en
insumos/censo_medida_2021.json) para rehacer los niveles que reúnen secciones, con la misma pertenencia que el resto de la
cadena (agregados.Territorio): si cambia la composición de un barrio o de una zona, todos los indicadores cambian a la vez.
Los recuentos de nacionalidad del Censo Anual y las tasas de EPABRA los descarga ieca.py, que usa estas mismas fórmulas; los
demás los cargaron una sola vez los programas archivados en scripts/.

- np<país>, pp<país>, ppob: recuentos sumados y porcentaje después de sumar, en los catorce niveles.
- nd<país>, ni<país>: disimilitud y aislamiento, en los niveles que reúnen secciones, con las condiciones de censo_seccion.
- nq<país>: cociente de localización respecto a su municipio, en las unidades que son parte de uno (censo_seccion.PARTES).
- est, e10p, emil y los establecimientos por actividad: recuentos sumados; las tasas, después de sumar.
- ideg1, ideg2, idgcu, idgau, idgru y dgmcu, dgmau, dgmru: urbanizacion.py.
- los catorce indicadores de EPABRA que se agregan: epabra.py.
- vnp, vprop, valq, votr y los 23 indicadores de censo_medida.py: solo los ámbitos propios; sección, distrito, municipio y
  provincia llevan la consulta del INE.
- datos/elec/: arciprestazgo, zona de servicios sociales, zona de la capital, barrio y zona ERACIS.
- perfil_padron: pirámide y nacionalidades del Padrón (INE, 2011 a 2020), suma de los recuentos de las secciones.

Los centros de servicios sociales de la capital (SZ01-SZ04) comparten secciones: cada una aporta la parte de sus recuentos que
le toca a cada centro (agregados.Territorio), los porcentajes se calculan después de sumar y los recuentos se redondean al final.

Uso: python3 construir/ambitos.py [--raiz CARPETA] [--escribe]
Sin --escribe solo compara. Códigos de salida: 0 al día (o escritos), 1 desfasados. Lo llama construir/actualiza.py
después de escribir los indicadores de la cadena; el comprobador (regla E16) avisa si no están al día.
"""
import argparse
import collections
import copy
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import agregados as ag  # noqa: E402
import altas  # noqa: E402
import censo_medida  # noqa: E402
import contornos  # noqa: E402
import epabra  # noqa: E402
import grupos  # noqa: E402
import manifiesto  # noqa: E402
import urbanizacion  # noqa: E402
from censo_seccion import PARTES, Asignacion, sin_indice, sin_municipio  # noqa: E402

NIVELES = ['provincia', 'comarca', 'arciprestazgo', 'municipio', 'distrito', 'seccion', 'areass', 'zonass', 'zonacap',
           'pjud', 'dsalud', 'zbs', 'barrio', 'eracis']
CON_SECCIONES = [nv for nv in NIVELES if nv != 'seccion']
PROPIOS = [nv for nv in ag.PROPIOS if nv != 'provincia']
LARGO = {'seccion': 10, 'distrito': 7}  # cifras del código
SIN_POBLACION = [None, 'no_calculable', 'población 0']
BALANEGRA = '04904'
DENTRO_DE_BERJA = [None, 'no_procede', 'hasta 2015 el Padrón la cuenta dentro de Berja, municipio del que se segregó ese año']
MIN_VIVIENDAS = 100  # viviendas principales para calcular la tenencia (umbral propio)

PERTENENCIA = ('Pertenencia: las secciones de cada año que componen el territorio de la unidad (construir/insumos/territorio_anual.json); la que '
               'cruza un límite va a la unidad donde vive la mayoría de su población. Los centros de servicios sociales de la capital '
               'reparten las que comparten.')
PARTE_DE = 'Porcentaje del grupo en la unidad entre el de su municipio, en las unidades que son parte de uno. '


def _lee(ruta):
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


def _celdas(doc, nivel='seccion'):
    """{año: {unidad: celda}} de las celdas con dato."""
    out = {y: {} for y in doc['anios']}
    for c, fila in doc['valores'][nivel].items():
        for y, celda in zip(doc['anios'], fila):
            if celda[1] == 'dato':
                out[y][c] = celda
    return out


def _suma(mm, recuento):
    return sum(recuento[s] * w for s, w in mm)


def _entero(x):
    return int(round(x))


class Formador:
    """Celdas de los niveles que reúnen secciones para un conjunto de recuentos por sección."""

    def __init__(self, T, pob):
        self.A, self.memoria = Asignacion(T, pob), {}

    def unidades(self, nivel, y, presentes):
        """{unidad: ([(sección, cuota)], None) o (None, celda)}. presentes: secciones con datos en el año."""
        clave = nivel, y, frozenset(presentes)
        if clave not in self.memoria:
            self.memoria[clave] = self.A.unidades(nivel, y, presentes)
        return self.memoria[clave]

    def valores(self, niveles, anios, presentes, formula, vacio, publicado=None):
        """{nivel: {unidad: fila}}. formula(año, nivel, unidad, secciones) → celda; vacio(año) → celda de los años sin
        datos. publicado: valores actuales, para conservar en cada nivel la lista de unidades."""
        out = {}
        for nv in niveles:
            cc = list((publicado or {}).get(nv) or self.A.cpob[nv])
            if nv in LARGO:  # las que solo están en un año nuevo
                cc = sorted({*cc, *(s[:LARGO[nv]] for ss in presentes.values() for s in ss)})
            filas = {c: [] for c in cc}
            for y in anios:
                uu = self.unidades(nv, y, presentes[y]) if presentes[y] else None
                for c in cc:
                    if uu is None:
                        filas[c].append(vacio(y))
                    else:
                        mm, celda = uu[c]
                        filas[c].append(formula(y, nv, c, mm) if mm is not None else list(celda))
            out[nv] = filas
        return out


# ---------- nacionalidades por país

def poblacion_padron(T, doc):
    """Población del Padrón en los catorce niveles, sumada desde las secciones."""
    pob = {y: {s: c[0] for s, c in cc.items()} for y, cc in _celdas(doc).items()}
    unidades = {nv: doc['valores'].get(nv) or dict.fromkeys(T.unidades(nv)) for nv in NIVELES}
    A, V = Asignacion(T, {'valores': unidades, 'anios': doc['anios']}), {}
    for nv in NIVELES:
        V[nv] = {c: [] for c in unidades[nv]}
        for y in doc['anios']:
            for c, (mm, celda) in A.miembros(nv, y, set(pob[y])).items():
                if nv == 'municipio' and c == BALANEGRA and mm is None:
                    celda = DENTRO_DE_BERJA
                V[nv][c].append(list(celda) if mm is None else [_entero(_suma(mm, pob[y])), 'dato'])
    return V


def porcentaje(F, doc, pob):
    """np<país> o pp<país>: porcentaje del grupo sobre la población de la unidad, con su recuento. pob: {año: {sección: n}}."""
    x = {y: {s: c[2] for s, c in cc.items()} for y, cc in _celdas(doc).items()}
    sin = {y: next(iter(doc['valores']['provincia'].values()))[i] for i, y in enumerate(doc['anios'])}

    def formula(y, nv, c, mm):
        t = _suma(mm, pob[y])
        if not t:
            return list(SIN_POBLACION)
        n = _suma(mm, x[y])
        return [round(100 * n / t, 2), 'dato', _entero(n)]
    return F.valores(NIVELES, doc['anios'], x, formula, lambda y: list(sin[y]), doc['valores']), x


def segregacion(F, anios, x, pob, espanoles, sin, publicados):
    """(nd, ni, nq) de un país. x, pob, espanoles: {año: {sección: personas}}."""
    def indice(calculo):
        def formula(y, nv, c, mm):
            X = _suma(mm, x[y])
            return sin_indice(len(mm), X) or [round(calculo(y, mm, X), 3), 'dato']
        return formula

    def disimilitud(y, mm, X):  # Duncan y Duncan: ½ Σ |x_i/X − e_i/E|
        E = _suma(mm, espanoles[y])
        return 0.5 * sum(w * abs(x[y][s] / X - espanoles[y][s] / E) for s, w in mm)

    def aislamiento(y, mm, X):  # Lieberson: Σ (x_i/X)(x_i/t_i)
        return sum(w * x[y][s] / X * x[y][s] / pob[y][s] for s, w in mm if pob[y][s])

    def localizacion(y, nv, c, mm):
        m = mm[0][0][:5]
        municipio = [(s, 1.0) for s in x[y] if s[:5] == m]
        fuera = sin_municipio(mm, [s for s, _ in municipio], nv)
        if fuera:
            return fuera
        t, X = _suma(mm, pob[y]), _suma(municipio, x[y])
        if not t:
            return list(SIN_POBLACION)
        if not X:
            return [None, 'no_calculable', 'sin población del grupo en el municipio']
        return [round((_suma(mm, x[y]) / t) / (X / _suma(municipio, pob[y])), 2), 'dato']

    vacio = lambda y: list(sin[y])
    nd, ni, nq = publicados
    return (F.valores(CON_SECCIONES, anios, x, indice(disimilitud), vacio, nd),
            F.valores(CON_SECCIONES, anios, x, indice(aislamiento), vacio, ni),
            F.valores(PARTES, anios, x, localizacion, vacio, nq))


def paises(raiz):
    """Códigos de los países de nacionalidad que están en datos/."""
    return sorted(m.group(1) for f in os.listdir(os.path.join(raiz, 'datos')) if (m := re.fullmatch(r'np(\d+)\.json', f)))


def nacionalidades_censo(D, paises, T):
    """{indicador: valores} de np, nd, ni y nq. D(k): documento de datos/ o el que lo vaya a sustituir (ieca.py)."""
    cpob, perfil, out = D('cpob'), D('perfil')['u'], {}
    F = Formador(T, cpob)
    pob = {y: {s: c[0] for s, c in cc.items()} for y, cc in _celdas(cpob).items()}
    esp = {y: {s: perfil[s][str(y)]['t'] - perfil[s][str(y)]['e'] for s in ss} for y, ss in pob.items()}
    for p in paises:
        doc = D(f'np{p}')
        out[f'np{p}'], x = porcentaje(F, doc, pob)
        sin = {y: next(iter(doc['valores']['provincia'].values()))[i] for i, y in enumerate(doc['anios'])}
        k3 = [f'{t}{p}' for t in ('nd', 'ni', 'nq')]
        out.update(zip(k3, segregacion(F, doc['anios'], x, pob, esp, sin, [D(k)['valores'] for k in k3])))
    return out


def nacionalidades_padron(D, paises, T):
    """{indicador: valores} de pp y ppob."""
    ppob = D('ppob')
    out = {'ppob': poblacion_padron(T, ppob)}
    F = Formador(T, {'valores': out['ppob'], 'anios': ppob['anios']})
    pob = {y: {s: c[0] for s, c in cc.items()} for y, cc in _celdas(ppob).items()}
    for p in paises:
        out[f'pp{p}'], _ = porcentaje(F, D(f'pp{p}'), pob)
    return out


# ---------- establecimientos

def establecimientos(raiz, T, claves):
    """{indicador: valores} desde los recuentos por sección. e10p solo guarda el porcentaje con un decimal: con menos de
    1.000 establecimientos por sección, el recuento del que sale es único y se recupera."""
    D = lambda k: _lee(os.path.join(raiz, 'datos', k + '.json'))
    docs, cpob = {k: D(k) for k in claves}, D('cpob')
    anios, F = docs['est']['anios'], Formador(T, cpob)
    n = {k: {y: {s: c[0] for s, c in cc.items()} for y, cc in _celdas(d).items()} for k, d in docs.items()}
    pob = {y: {s: c[0] for s, c in cc.items()} for y, cc in _celdas(cpob).items()}
    grandes = {}
    for y in anios:
        if max(n['est'][y].values()) >= 1000:
            raise ValueError(f'establecimientos, {y}: una sección pasa de 1.000 y su recuento no se deduce del porcentaje')
        grandes[y] = {s: round(n['e10p'][y].get(s, 0) * t / 100) for s, t in n['est'][y].items()}

    def formula(k):
        def f(y, nv, c, mm):
            total = _suma(mm, n['est'][y])
            if k == 'e10p':
                return ([round(100 * _suma(mm, grandes[y]) / total, 1), 'dato'] if total
                        else [None, 'no_procede', 'sin establecimientos de personas jurídicas'])
            if k == 'emil':
                t = _suma(mm, pob[y])
                return [round(1000 * total / t, 1), 'dato'] if t else [None, 'no_calculable', 'sin población residente']
            return [_entero(_suma(mm, n[k][y])), 'dato']
        return f
    return {k: F.valores(NIVELES, anios, n['est'], formula(k), lambda y: [None, 'sin_dato'], d['valores']) for k, d in docs.items()}


# ---------- vivienda del Censo de 2021

def vivienda(raiz, T):
    """{indicador: valores de los ámbitos propios}, con los recuentos por sección de la consulta archivada."""
    x = _lee(os.path.join(AQUI, 'insumos', 'vivienda_2021.json'))
    y, n = x['anio'], {s: dict(zip(x['columnas'], fila)) for s, fila in x['seccion'].items()}
    F = Formador(T, _lee(os.path.join(raiz, 'datos', 'cpob.json')))

    def formula(k):
        def f(_, nv, c, mm):
            d = {col: sum(n[s][col] * w for s, w in mm) for col in x['columnas']}
            principales = d['propiedad'] + d['alquiler'] + d['otro']
            if k == 'vnp':
                return [round(100 * d['no_principal'] / (d['no_principal'] + principales), 1), 'dato']
            if principales < MIN_VIVIENDAS:
                return [None, 'no_calculable', f'menos de {MIN_VIVIENDAS} viviendas principales en la unidad: umbral propio '
                                               'de fiabilidad por el redondeo aleatorio del INE (base 3)']
            return [round(100 * d[{'vprop': 'propiedad', 'valq': 'alquiler', 'votr': 'otro'}[k]] / principales, 1), 'dato']
        return f
    return {k: F.valores(PROPIOS, [y], {y: set(n)}, formula(k), None) for k in ('vnp', 'vprop', 'valq', 'votr')}


# ---------- elecciones

ELECTORALES = ['arciprestazgo', 'zonass', 'zonacap', 'barrio', 'eracis']
SIN_SECCIONES = 'la convocatoria no tiene resultados por sección y la unidad se compone de secciones'
SIN_FILA = 'alguna unidad miembro no tiene fila en la convocatoria'


def suma_votos(campos, filas, cuotas):
    """Fila de una unidad: la suma de las de sus miembros. Si alguno se reparte, el censo, los votos de cada candidatura, los
    blancos y los nulos se redondean y los totales se rehacen con ellos, para que la fila siga cuadrando. En el Senado cada
    elector da hasta tres votos y los válidos no son la suma: se redondean."""
    v = {k: sum(f[i] * w for f, w in zip(filas, cuotas)) for i, k in enumerate(campos)}
    r = {k: _entero(x) for k, x in v.items()}
    if any(w != 1 for w in cuotas):
        un_voto = abs(v['votos_candidaturas'] + v['blancos'] - v['validos']) < 1e-6
        r['votos_candidaturas'] = sum(x for k, x in r.items() if k.startswith('v_'))
        if un_voto:
            r['validos'] = r['votos_candidaturas'] + r['blancos']
        r['votantes'] = r['validos'] + r['nulos']
    return [r[k] for k in campos]


def elecciones(D, raiz):
    """La convocatoria D con los recuentos de los ámbitos que parten municipios. No la modifica: devuelve otra."""
    D = copy.deepcopy(D)
    V = D['valores']
    ins = os.path.join(AQUI, 'insumos')
    T = ag.Territorio(raiz, ins, {0: contornos.cartografia(ins, 'elec', D['procedencia']['casado']['seccionado'])})
    for bloque in ('no_procede', 'sin_dato'):
        for nv in ELECTORALES:
            D.get(bloque, {}).pop(nv, None)
    for nv in ELECTORALES:
        valores, no_procede, sin_dato = {}, {}, {}
        for c in T.unidades(nv):
            mm, motivo = T.miembros(nv, c, 0)
            if motivo is None and not V.get('seccion') and any(nivel == 'seccion' for nivel, *_ in mm):
                motivo = SIN_SECCIONES
            if motivo is None:
                creadas = [u for nivel, u, _ in mm if u in D.get('no_procede', {}).get(nivel, {})]
                if creadas:
                    motivo = f'{len(creadas)} de sus secciones no existían el día de la elección: sus electores votaron en otra sección'
            if motivo:
                no_procede[c] = motivo
                continue
            filas = [V.get(nivel, {}).get(u) for nivel, u, _ in mm]
            if not filas or None in filas:
                sin_dato[c] = SIN_FILA
            else:
                valores[c] = suma_votos(D['campos'], filas, [w for *_, w in mm])
        V[nv] = valores
        if no_procede:
            D.setdefault('no_procede', {})[nv] = no_procede
        if sin_dato:
            D.setdefault('sin_dato', {})[nv] = sin_dato
        D['origen'][nv] = 'suma (agregado propio)'
    for bloque in ('no_procede', 'sin_dato'):
        if bloque in D and not D[bloque]:
            del D[bloque]
    D['controles']['ambitos_propios'] = {'regla': 'suma de los recuentos; construir/ambitos.py', **controles_electorales(D, T)}
    return D


def controles_electorales(D, T):
    """Las particiones completas frente al nivel que parten: verdadero o falso; None si falta alguna de sus unidades."""
    V, n, capital = D['valores'], len(D['campos']), '04013'

    def suma(nivel, cc):
        return [sum(V[nivel][c][i] for c in cc) for i in range(n)] if cc and all(c in V.get(nivel, {}) for c in cc) else None

    def igual(a, b):
        return None if a is None or b is None else a == b

    def cerca(a, b):
        """Los campos que se redondean por separado se desvían como mucho medio voto por centro; sus totales, la suma de ellos."""
        margen = [2 * (n if k in ('votantes', 'votos_candidaturas', 'validos') else 1) for k in D['campos']]
        return None if a is None or b is None else all(abs(x - y) <= m for x, y, m in zip(a, b, margen))
    sin_zona = {s for s in T.SEC if s[:5] == capital and not T.U[s].get('zc')}  # las mismas en todos los seccionados
    con_zona = [s for s in V.get('seccion', {}) if s[:5] == capital and s not in sin_zona]
    fuera = [m for m in T.MUN if T.U[m].get('z') and T.U[m]['z'] not in ag.CAPITAL]
    return {f'barrio=municipio {capital}': igual(suma('barrio', T.unidades('barrio')), V['municipio'][capital]),
            'zonacap=secciones de la capital con zona': igual(suma('zonacap', T.unidades('zonacap')), suma('seccion', con_zona)),
            'zonass fuera de la capital=sus municipios': igual(
                suma('zonass', [c for c in T.unidades('zonass') if c not in ag.CAPITAL]), suma('municipio', fuera)),
            'arciprestazgo=provincia': igual(suma('arciprestazgo', T.unidades('arciprestazgo')), V['provincia']['04']),
            f'centros de servicios sociales de la capital=municipio {capital}, salvo el redondeo': cerca(
                suma('zonass', ag.CAPITAL), V['municipio'][capital])}


# ---------- pirámide y nacionalidades del Padrón

def perfil_padron(T, pdpob, doc):
    """{unidad: {año: perfil}} de datos/perfil_padron.json en los catorce niveles, desde los perfiles de sus secciones. pdpob:
    población del Padrón (padron.py); la unidad que no la tiene en un año tampoco lleva perfil."""
    A, u = Asignacion(T, pdpob), {}
    de_seccion = {c: doc['u'][c] for c in pdpob['valores']['seccion'] if c in doc['u']}
    for y in doc['anios']:
        ss = {s: pp[str(y)] for s, pp in de_seccion.items() if str(y) in pp}
        for nv in NIVELES:
            for c, (mm, _) in A.unidades(nv, y, ss).items():
                if mm:
                    xx, ww = [ss[s] for s, _ in mm], [w for _, w in mm]
                    suma = lambda filas: [_entero(sum(v * w for v, w in zip(columna, ww))) for columna in zip(*filas)]
                    t, e = suma([(x['t'], x['e']) for x in xx])
                    u.setdefault(c, {})[str(y)] = {'p': [suma(x['p'][i] for x in xx) for i in (0, 1)], 'n': suma(x['n'] for x in xx),
                                                   't': t, 'e': e}
    return u


# ---------- procedencia

def procedencia(k, doc, valores):
    """Textos de la procedencia que dependen de los niveles."""
    p = copy.deepcopy(doc['procedencia'])
    p['niveles'] = list(valores)
    p.pop('agregado_eracis', None)
    if k.startswith(('np', 'nd', 'ni', 'nq')):
        p['agregados'] = ('Recuentos sumados desde las secciones a todos los niveles; los porcentajes, después de sumar. ' + PERTENENCIA
                          + ' Control: la población de las secciones sumadas tiene que ser la de cpob.')
    elif k.startswith('pp'):
        p['agregados'] = 'Recuentos sumados desde las secciones a todos los niveles; los porcentajes, después de sumar. ' + PERTENENCIA
        if k == 'ppob':
            p['derivado'] = 'Total de la jerarquía de nacionalidad de cada sección; los demás niveles, suma de sus secciones.'
    elif k in urbanizacion.OFICIAL or k in urbanizacion.OFICIAL.values():
        p['agregados'] = urbanizacion.procedencia(k)
    elif k in ('vnp', 'vprop', 'valq', 'votr'):
        p['agregados'] = ('Sección, distrito y municipio con el valor que da la consulta del INE para cada nivel (una consulta archivada por '
                          'nivel); provincia, la fila Total de la consulta de secciones. Ámbitos propios: suma de los recuentos de sus '
                          'secciones y porcentaje después de sumar. ' + PERTENENCIA + ' Control: la población de las secciones sumadas tiene '
                          'que ser la de cpob 2021.')
    else:
        p['agregados'] = ('Recuentos sumados desde las secciones a todos los niveles; porcentajes y tasas, después de sumar. ' + PERTENENCIA
                          + ' Control: la población de las secciones sumadas tiene que ser la de cpob 2024. No se mezcla con los totales '
                          'municipales del Directorio en BADEA, que incluyen personas físicas.')
    if k.startswith('nq'):
        p['derivado'] = PARTE_DE + '1 = igual que el municipio; 2 = el doble.'
    return p


# ---------- escritura

def documentos(raiz):
    """{ruta en datos/: documento rehecho} de todos los ficheros que dependen de este programa."""
    datos = os.path.join(raiz, 'datos')
    man = _lee(os.path.join(datos, 'manifiesto.json'))
    ins = os.path.join(AQUI, 'insumos')
    T_censo = ag.Territorio(raiz, ins, altas.casados(man, 'censo'))
    T_padron = ag.Territorio(raiz, ins, altas.casados(man, 'simap'))
    D = lambda k: _lee(os.path.join(datos, k + '.json'))
    valores = nacionalidades_censo(D, paises(raiz), T_censo)
    valores.update(nacionalidades_padron(D, paises(raiz), T_padron))
    valores.update(establecimientos(raiz, T_censo, [k for k, e in man['ficheros'].items() if e.get('fuente') == 'est']))
    valores.update(urbanizacion.construye(Formador(T_censo, D('cpob')), NIVELES, urbanizacion.lee_insumo(ins),
                                          {k: D(k) for par in urbanizacion.OFICIAL.items() for k in par}))
    out = {}
    for k, V in valores.items():
        doc = _lee(os.path.join(datos, k + '.json'))
        doc['procedencia'], doc['valores'] = procedencia(k, doc, V), V
        out[k + '.json'] = doc
    paquete = _lee(os.path.join(datos, 'censo_viv21.json'))
    for k, V in vivienda(raiz, T_censo).items():
        doc = paquete['indicadores'][k]
        doc['valores'].update(V)
        doc['procedencia'] = procedencia(k, doc, doc['valores'])
    out['censo_viv21.json'] = paquete
    paquete = _lee(os.path.join(datos, censo_medida.PAQUETE + '.json'))
    valores, cobertura = censo_medida.ambitos(T_censo, D('cpob'), censo_medida.lee_insumo())
    for k, V in valores.items():
        paquete['indicadores'][k]['valores'].update(V)
        paquete['indicadores'][k]['cobertura_agregado'] = cobertura[k]
    out[censo_medida.PAQUETE + '.json'] = paquete
    for n in sorted(os.listdir(os.path.join(datos, 'elec'))):
        out['elec/' + n] = elecciones(_lee(os.path.join(datos, 'elec', n)), raiz)
    perfil = D('perfil_padron')
    pdpob = D('padron_poblacion')['indicadores']['pdpob']
    perfil = {**perfil, 'u': perfil_padron(ag.Territorio(raiz, ins, altas.casados(man, 'padron')), pdpob, perfil)}
    out['perfil_padron.json'] = perfil
    tasas = {k: D(k) for k in epabra.INDICADORES}
    epabra.completa(tasas, ag.Territorio(raiz, ins, altas.casados(man, 'epabra')),
                    grupos.EnContorno(grupos.Grupos(grupos.lee_insumo(ins), D('perfil'), perfil), ins))
    out.update({k + '.json': d for k, d in tasas.items()})
    return out


def registra(raiz, docs):
    """El manifiesto con los años que tienen algún ámbito propio con valor y los que no tienen ninguno."""
    man = _lee(os.path.join(raiz, 'datos', 'manifiesto.json'))
    sueltos = {n[:-5]: d for n, d in docs.items() if 'valores' in d and '/' not in n}
    for paquete in ('censo_viv21', censo_medida.PAQUETE):
        sueltos.update(docs[paquete + '.json']['indicadores'])
    fuentes = collections.defaultdict(set)
    for k, d in sueltos.items():
        e = man['ficheros'][k]
        e['agregado_propio'] = [y for i, y in enumerate(d['anios']) if any(
            fila[i][0] is not None for nv in ag.PROPIOS for fila in d['valores'].get(nv, {}).values())]
        fuentes[e['fuente']].update(e['agregado_propio'])
        psv = manifiesto.periodos_sin_valor(d)
        if psv:
            e['periodos_sin_valor'] = psv
        else:
            e.pop('periodos_sin_valor', None)
    for f in ('sima', 'simap', 'est', 'epabra', 'degurba', 'degurbam'):
        man['fuentes'][f]['agregado_propio'] = sorted(fuentes[f])
    return man


def rehace(raiz, escribe):
    """Rutas de datos/ que no están al día. Con escribe, las deja escritas."""
    docs = documentos(raiz)
    docs['manifiesto.json'] = registra(raiz, docs)
    out = []
    for n, d in docs.items():
        ruta = os.path.join(raiz, 'datos', n)
        if _lee(ruta) != d:
            out.append(n)
            if escribe:
                with open(ruta, 'w', encoding='utf-8', newline='') as f:
                    f.write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--raiz', default=os.path.dirname(AQUI))
    ap.add_argument('--escribe', action='store_true')
    a = ap.parse_args()
    n = rehace(a.raiz, a.escribe)
    print(('rehechos: ' if a.escribe else 'desfasados: ') + (f'{len(n)} ({", ".join(n[:12])}{"…" if len(n) > 12 else ""})' if n else 'ninguno'))
    return 1 if n and not a.escribe else 0


if __name__ == '__main__':
    sys.exit(main())
