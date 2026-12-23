"""Censo Anual de Población (INE), resultados por secciones censales: país de nacimiento, nacionalidad,
segregación, lugar de nacimiento, año de llegada, estudios, actividad y ocupación. Fase 3 de la cadena.

Tablas: 66474, 66475, 66637, 66638, 66639, 66640, 69108, 70022, 70023, 70024 y 70513, con los mismos
resultados que sus constructores archivados en scripts/ (atlas-oda, atlas-mojonera, atlas-agregados,
atlas-estudios, atlas-llegada, atlas-censo1412 y atlas-auditoria4), comprobados celda a celda.

Años: los que trae cada tabla y ya tienen seccionado casado en datos/manifiesto.json (fuente «censo»).
Las tablas de estudios, actividad y ocupación se publican más tarde que las de población: cuando el INE
añada un año que la población ya tiene, entra solo, porque su seccionado ya está casado.

Las secciones de cada unidad son los miembros de agregados.Territorio, los mismos que usan cpob y cext; los centros
de servicios sociales de Almería capital (SZ01-SZ04) reparten las que comparten, con sus cuotas. Control: la
población de las secciones tiene que ser la de cpob para la unidad y el año. Si cpob no es dato, se copia su estado.
Municipio y provincia llevan los recuentos que publica el INE. El cociente se calcula siempre después de sumar.
"""
import collections
import json
import os

import agregados as ag
import censo

SECCION_UNICA = 'municipio de una sola sección'
DISTRITO_UNICO = 'municipio de un solo distrito'
NO_ES_PARTE = 'la unidad no es una parte de un municipio'
OTRA_POBLACION = 'la población de sus secciones no suma la que publica el INE para la unidad'
UNA_SECCION = 'la unidad tiene una sola sección en el seccionado del año, y el índice compara secciones entre sí'
MIN_GRUPO = 50        # personas del denominador en los cruces por sexo o país de nacimiento (umbral propio de fiabilidad)
MIN_PERSONAS = 100    # personas del grupo para un índice de segregación: con menos, lo decide el azar del reparto
# niveles con unidades que son parte de un municipio; en arciprestazgo y zona de servicios sociales, solo las de la capital
PARTES = ['distrito', 'seccion', 'arciprestazgo', 'zonass', 'barrio', 'zonacap', 'eracis']

# Grupo de una serie: sexo (T, H, M) o país de nacimiento, España (E) o el extranjero (X), en las tablas que cruzan por él
GRUPO = {('Total', 'Total'): 'T', ('Hombres', 'Total'): 'H', ('Mujeres', 'Total'): 'M',
         ('Total', 'España'): 'E', ('Total', 'Extranjero'): 'X'}
NOMBRE_GRUPO = {'H': 'hombres', 'M': 'mujeres', 'E': 'nacidos en España', 'X': 'nacidos en el extranjero'}

FORMACION, ACTIVIDAD = 'Nivel de formación alcanzado', 'Relación con la actividad'
# tabla: (variables que dan la categoría, categoría del total)
TABLAS = {
    '66474': (('Países',), 'Total'),
    '66475': (('Nacionalidad',), 'Total'),
    '66637': ((FORMACION,), 'Total'),
    '66638': ((FORMACION,), 'Total'),
    '66639': ((ACTIVIDAD,), 'Total'),
    '66640': ((ACTIVIDAD,), 'Total'),
    '69108': (('Relacion entre lugar de nacimiento y residencia',), 'Total'),
    '70022': (('OCUPACIONES', 'AGRUPACIONES OCUPACIONES'), 'Total'),
    '70023': (('Actividad económica (CNAE-09)',), 'Total CNAE'),
    '70024': (('SITUACIÓN PROFESIONAL',), 'Total'),
    '70513': (('Año de llegada a España',), 'Total'),
}

EUROPA = ['Francia', 'Reino Unido', 'Rumanía', 'Ucrania', 'Otros países de Europa']
AFRICA = ['Marruecos', 'Otros países de África']
AMERICA = ['Argentina', 'Bolivia', 'Colombia', 'Cuba', 'Ecuador', 'Otros países de América', 'Perú',
           'República Dominicana', 'Venezuela']
ASIA = ['China', 'Otros países de Asia']
PRIMARIA = 'Educación primaria e inferior'
SUPERIOR = 'Educación superior'
OCUPADO, PARADO = 'Ocupado/a', 'Parado/a'


# ---------- lectura

def lee(ruta, tabla):
    """{nivel: {código: {año: {(grupo, categoría): personas}}}}. Comprueba que las categorías suman el total."""
    variables, total = TABLAS[tabla]
    out = {'seccion': {}, 'municipio': {}, 'provincia': {}}
    for nivel, cod, dims, fila in censo.series(ruta):
        pais = 'Total' if 'Países' in variables else dims.get('Países', 'Total')
        g = GRUPO.get((dims.get('Sexo', 'Total'), pais))
        if g is None or nivel not in out:
            continue
        cat = next((dims[v] for v in variables if v in dims), None)
        if cat is None:
            raise ValueError(f'{ruta}: una serie de {cod} no trae ninguna de las variables {variables}')
        for y, v in fila.items():
            r = out[nivel].setdefault(cod, {}).setdefault(y, {})
            if (g, cat) in r:
                raise ValueError(f'{ruta}: {cod} {y} repite {(g, cat)}')
            r[g, cat] = v
    for nivel, us in out.items():
        for cod, por_anio in us.items():
            for y, r in por_anio.items():
                suma = collections.Counter()
                for (g, cat), v in r.items():
                    if cat != total:
                        suma[g] += v
                for g, v in suma.items():
                    if abs(v - r[g, total]) > 0.5:
                        raise ValueError(f'{ruta}: en {cod} {y} las categorías del grupo {g} suman {v} y el total es {r[g, total]}')
    return out


# ---------- fórmulas: recuentos de una unidad → celda

def pct(num, den=('Total',), g='T', dec=1, cero='el denominador es 0', minimo=None, recuento=False):
    """Porcentaje de las categorías num sobre den en el grupo g. minimo: nombre del denominador en los cruces, que
    no se calculan con menos de MIN_GRUPO personas. recuento: añade el numerador como tercer elemento."""
    def f(d):
        b = sum(d[g, c] for c in den)
        if minimo and b < MIN_GRUPO:
            return _pocos(minimo)
        if not b:
            return [None, 'no_calculable', cero]
        a = sum(d[g, c] for c in num)
        return [round(100 * a / b, dec), 'dato'] + ([int(round(a))] if recuento else [])
    return f


def _pocos(grupo):
    return [None, 'no_calculable', f'el grupo ({grupo}) tiene menos de {MIN_GRUPO} personas en la unidad: umbral propio '
                                   'de fiabilidad del atlas, no secreto del INE']


def formacion(cat, g='T'):
    return pct([cat], g=g, minimo=None if g == 'T' else NOMBRE_GRUPO[g] + ' de 15 y más años')


def actividad(cat, g='T'):
    return pct([cat], g=g, minimo=None if g == 'T' else NOMBRE_GRUPO[g] + ' de 16 y más años')


def paro(g='T'):
    return pct([PARADO], (OCUPADO, PARADO), g=g, minimo=None if g == 'T' else 'activos: ' + NOMBRE_GRUPO[g])


def ocupados(cat, total='Total'):
    return pct([cat], (total,), cero='la unidad no tiene ocupados')


def brecha_superior(d):
    """Porcentaje de mujeres con educación superior menos el de hombres."""
    p = {}
    for g in 'HM':
        if d[g, 'Total'] < MIN_GRUPO:
            return _pocos(NOMBRE_GRUPO[g] + ' de 15 y más años')
        p[g] = 100 * d[g, SUPERIOR] / d[g, 'Total']
    return [round(p['M'] - p['H'], 1), 'dato']


def masculinidad_extranjera(d):
    """Hombres nacidos fuera de España por cada 100 mujeres nacidas fuera."""
    h, m = (d[g, 'Total'] - d[g, 'España'] for g in 'HM')
    return [round(100 * h / m, 1), 'dato'] if m else [None, 'no_calculable', 'el denominador es 0']


# indicador: (tabla, fórmula, nombre)
INDICADORES = {
    'cnoe': ('66475', pct(AFRICA + AMERICA + ASIA + ['Oceanía']), 'Población de nacionalidad no europea'),
    'cneu': ('66474', pct(EUROPA), 'Población nacida en Europa (sin España)'),
    'cnaf': ('66474', pct(AFRICA), 'Población nacida en África'),
    'cnam': ('66474', pct(AMERICA), 'Población nacida en América'),
    'cnas': ('66474', pct(ASIA), 'Población nacida en Asia'),
    'cmnx': ('66474', masculinidad_extranjera, 'Razón de masculinidad de la población nacida en el extranjero'),
    'cmar': ('66475', pct(['Marruecos'], cero='población 0'), 'Población de nacionalidad marroquí'),
    'cafr': ('66475', pct(['Otros países de África'], cero='población 0'), 'Población de nacionalidad de otros países de África'),
    'clr': ('70513', pct(['Después de 2020']), 'Población llegada a España después de 2020'),
    'cl1120': ('70513', pct(['2011-2020']), 'Población llegada a España entre 2011 y 2020'),
    'cl0110': ('70513', pct(['2001-2010']), 'Población llegada a España entre 2001 y 2010'),
    'cla01': ('70513', pct(['Antes de 2001']), 'Población llegada a España antes de 2001'),
    'clsv': ('70513', pct(['No aplicable: siempre ha vivido en España']), 'Población que siempre ha vivido en España'),
    'cedpri': ('66637', formacion(PRIMARIA), 'Población de 15 y más años con educación primaria e inferior'),
    'ceds1': ('66637', formacion('Primera etapa de Educación Secundaria y similar'),
              'Población de 15 y más años con primera etapa de educación secundaria'),
    'ceds2': ('66637', formacion('Segunda etapa de Educación Secundaria y Educación Postsecundaria no Superior'),
              'Población de 15 y más años con segunda etapa de secundaria o postsecundaria no superior'),
    'cedsup': ('66637', formacion(SUPERIOR), 'Población de 15 y más años con educación superior'),
    'cedsupH': ('66637', formacion(SUPERIOR, 'H'), 'Hombres de 15 y más años con educación superior'),
    'cedsupM': ('66637', formacion(SUPERIOR, 'M'), 'Mujeres de 15 y más años con educación superior'),
    'cedbg': ('66637', brecha_superior, 'Diferencia entre mujeres y hombres en educación superior'),
    'cedsupE': ('66638', formacion(SUPERIOR, 'E'), 'Población nacida en España de 15 y más años con educación superior'),
    'cedsupX': ('66638', formacion(SUPERIOR, 'X'), 'Población nacida en el extranjero de 15 y más años con educación superior'),
    'cedpriX': ('66638', formacion(PRIMARIA, 'X'),
                'Población nacida en el extranjero de 15 y más años con educación primaria e inferior'),
    'caocu': ('66639', actividad(OCUPADO), 'Población ocupada de 16 y más años'),
    'caact': ('66639', pct([OCUPADO, PARADO]), 'Tasa de actividad del Censo'),
    'capar': ('66639', paro(), 'Tasa de paro del Censo'),
    'capen': ('66639', actividad('Perceptor/a pensión de incapacidad, jubilación, prejubilación'),
              'Población de 16 y más años perceptora de pensión'),
    'caest': ('66639', actividad('Estudiante'), 'Población estudiante de 16 y más años'),
    'caina': ('66639', actividad('Otra situación de inactividad'), 'Población de 16 y más años en otra situación de inactividad'),
    'caocuH': ('66639', actividad(OCUPADO, 'H'), 'Hombres ocupados de 16 y más años'),
    'caocuM': ('66639', actividad(OCUPADO, 'M'), 'Mujeres ocupadas de 16 y más años'),
    'caparH': ('66639', paro('H'), 'Tasa de paro del Censo: hombres'),
    'caparM': ('66639', paro('M'), 'Tasa de paro del Censo: mujeres'),
    'caocuE': ('66640', actividad(OCUPADO, 'E'), 'Población ocupada de 16 y más años: nacidos en España'),
    'caocuX': ('66640', actividad(OCUPADO, 'X'), 'Población ocupada de 16 y más años: nacidos en el extranjero'),
    'caparE': ('66640', paro('E'), 'Tasa de paro del Censo: nacidos en España'),
    'caparX': ('66640', paro('X'), 'Tasa de paro del Censo: nacidos en el extranjero'),
    'coprof': ('70022', ocupados('Directores/gerentes y profesionales/técnicos de nivel medio o alto'),
               'Ocupados en dirección, gerencia y ocupaciones profesionales o técnicas de nivel medio o alto'),
    'coelem': ('70022', ocupados('Ocupaciones elementales'), 'Ocupados en ocupaciones elementales'),
    'cragr': ('70023', ocupados('Agricultura, ganadería, silvicultura y pesca', 'Total CNAE'),
              'Ocupados en agricultura, ganadería, silvicultura y pesca'),
    'crind': ('70023', ocupados('Industria', 'Total CNAE'), 'Ocupados en la industria'),
    'crcon': ('70023', ocupados('Construcción', 'Total CNAE'), 'Ocupados en la construcción'),
    'crser': ('70023', ocupados('Servicios', 'Total CNAE'), 'Ocupados en los servicios'),
    'cspro': ('70024', ocupados('Trabajador por cuenta propia'), 'Ocupados por cuenta propia'),
}
for _k, _c, _n in (('lnmm', 'Mismo municipio al de residencia', 'Población nacida en el mismo municipio de residencia'),
                   ('lnmp', 'Distinto municipio de la misma provincia', 'Población nacida en otro municipio de la misma provincia'),
                   ('lnpc', 'Distinta provincia de la misma comunidad', 'Población nacida en otra provincia de Andalucía'),
                   ('lnoc', 'Distinta comunidad', 'Población nacida en otra comunidad autónoma')):
    INDICADORES[_k] = ('69108', pct([_c], dec=2, cero='población 0', recuento=True), _n)

# A 1 de enero de 2021 nadie ha llegado «después de 2020»: el tramo vale 0 por definición y el fichero empieza en 2022.
PRIMER_ANIO = {'clr': 2022}


def _de(*cats):
    return lambda d: sum(d['T', c] for c in cats)


def _menos(cat):
    return lambda d: d['T', 'Total'] - d['T', cat]


# índice: (tabla, cálculo, grupo, grupo de contraste, nombre). El contraste None es el resto de la población.
INDICES = {
    'cidn': ('66474', 'disimilitud', _menos('España'), None, 'Índice de disimilitud de la población nacida en el extranjero'),
    'cida': ('66474', 'disimilitud', _de(*AFRICA), None, 'Índice de disimilitud de la población nacida en África'),
    'cidmn': ('66474', 'disimilitud', _de('Marruecos'), None, 'Índice de disimilitud de la población nacida en Marruecos'),
    'cidam': ('66474', 'disimilitud', _de(*AMERICA), None, 'Índice de disimilitud de la población nacida en América'),
    'cidm': ('66475', 'disimilitud', _de('Marruecos'), _de('Española'),
             'Índice de disimilitud, nacionalidad marroquí frente a española'),
    'cidx': ('66475', 'disimilitud', _menos('Española'), _de('Española'),
             'Índice de disimilitud, nacionalidad extranjera frente a española'),
    'cism': ('66475', 'aislamiento', _de('Marruecos'), None, 'Índice de aislamiento de la población marroquí'),
}


# ---------- secciones de cada unidad

def sin_fuente(secciones, presentes):
    """Celda de una unidad que tiene secciones sin dato en la fuente."""
    faltan = sorted({s for s in secciones if s not in presentes})
    cuales = f'su sección {faltan[0]}' if len(faltan) == 1 else f'{len(faltan)} de sus {len(set(secciones))} secciones'
    return [None, 'sin_dato', f'la fuente no da ese año el dato de {cuales}']


class Asignacion:
    """Secciones de cada unidad en cada año, con su cuota."""
    DIRECTO = {'seccion': lambda s: s, 'distrito': lambda s: s[:7], 'municipio': lambda s: s[:5], 'provincia': lambda s: s[:2]}

    def __init__(self, T, cpob):
        self.T = T
        self.cpob, self.anios = cpob['valores'], cpob['anios']
        self.niveles = list(self.cpob)

    def celda_cpob(self, nivel, c, y):
        fila = self.cpob[nivel].get(c)
        return fila[self.anios.index(y)] if fila else [None, 'sin_dato']

    def miembros(self, nivel, y, presentes):
        """{unidad: ([(sección, cuota)], None) o (None, celda)} para las secciones con datos en el año, sin contrastar."""
        unidad = self.DIRECTO.get(nivel, self.DIRECTO['municipio'])
        secciones, out = collections.defaultdict(list), {}
        for s in presentes:
            secciones[unidad(s)].append((s, 1.0))
        for c in self.cpob[nivel]:
            if nivel in self.DIRECTO:
                mm, motivo = secciones.get(c), None
            else:
                mm, motivo = self.T.miembros(nivel, c, y)
                mm = mm and [x for ml, mc, w in mm for x in (secciones[mc] if ml == 'municipio' else [(mc, w)])]
            if motivo:
                out[c] = None, [None, 'no_procede', motivo]
            elif not mm:
                out[c] = None, [None, 'sin_dato']
            elif any(s not in presentes for s, _ in mm):
                out[c] = None, sin_fuente([s for s, _ in mm], presentes)
            else:
                out[c] = mm, None
        return out

    def unidades(self, nivel, y, presentes):
        """miembros(), con la población de cpob como control."""
        out = {}
        for c, (mm, celda) in self.miembros(nivel, y, presentes).items():
            ref = self.celda_cpob(nivel, c, y)
            if ref[1] != 'dato':
                mm, celda = None, list(ref)
            elif mm:
                pob = [(self.celda_cpob('seccion', s, y), w) for s, w in mm]
                if any(x[1] != 'dato' for x, _ in pob) or abs(sum(x[0] * w for x, w in pob) - ref[0]) > 0.51:
                    mm, celda = None, [None, 'no_calculable', OTRA_POBLACION]
            out[c] = mm, celda
        return out


# ---------- índices de segregación

def sin_indice(secciones, personas):
    """Celda sin valor de un índice de segregación que no se puede calcular, o None."""
    if secciones < 2:
        return [None, 'no_procede', UNA_SECCION]
    if personas < MIN_PERSONAS:
        return [None, 'no_procede', f'{personas:.0f} personas del grupo (mínimo {MIN_PERSONAS})']
    return None


def indice(k, dd):
    """Celda del índice k con los recuentos de las secciones dd de la unidad."""
    _, calculo, grupo, contraste, _ = INDICES[k]
    g = [grupo(d) for d in dd]
    G = sum(g)
    sin = sin_indice(len(dd), G)
    if sin:
        return sin
    t = [d['T', 'Total'] for d in dd]
    if calculo == 'aislamiento':
        # Lieberson: Σ (g_i/G)(g_i/t_i)
        return [round(sum(a / G * a / b for a, b in zip(g, t) if b), 3), 'dato']
    r = [contraste(d) for d in dd] if contraste else [b - a for a, b in zip(g, t)]
    R = sum(r)
    if R <= 0:
        return [None, 'no_calculable', 'el denominador es 0']
    # Duncan y Duncan: ½ Σ |g_i/G − r_i/R|
    return [round(0.5 * sum(abs(a / G - b / R) for a, b in zip(g, r)), 3), 'dato']


def sin_municipio(mm, del_municipio, nivel):
    """Celda de la unidad que no se puede comparar con su municipio; None si se puede. mm: sus [(sección, cuota)]; del_municipio:
    las secciones que tiene en el año el municipio de la primera."""
    if len({s[:5] for s, _ in mm}) > 1:
        return [None, 'no_procede', NO_ES_PARTE]
    if len(del_municipio) < 2:
        return [None, 'no_procede', SECCION_UNICA]
    if nivel == 'distrito' and len({s[:7] for s in del_municipio}) < 2:
        return [None, 'no_procede', DISTRITO_UNICO]
    return None if sum(w for _, w in mm) < len(del_municipio) else [None, 'no_procede', NO_ES_PARTE]


def localizacion(d, dm):
    """Cociente de localización de la nacionalidad marroquí: peso en la unidad entre peso en su municipio."""
    t, tm, x, xm = d['T', 'Total'], dm['T', 'Total'], d['T', 'Marruecos'], dm['T', 'Marruecos']
    if not xm or not t:
        return [None, 'no_calculable', 'sin población marroquí en el municipio']
    return [round((x / t) / (xm / tm), 2), 'dato']


# ---------- construcción

def prorratea(d, w):
    """Los recuentos de una sección en la parte w que le toca a la unidad."""
    return d if w == 1 else collections.Counter({k: v * w for k, v in d.items()})


def _suma(R, mm, y):
    acc = collections.defaultdict(float)
    for s, w in mm:
        for clave, v in R['seccion'][s][y].items():
            acc[clave] += v * w
    return acc


def construye(T, crudos, cpob):
    """{indicador: documento}. T: agregados.Territorio con el casado del Censo. cpob: documento de población del
    Censo generado en la misma ejecución."""
    A = Asignacion(T, cpob)
    docs = {}
    for tabla in TABLAS:
        R = lee(os.path.join(crudos, f'{tabla}.json'), tabla)
        anios = sorted({y for us in R.values() for pa in us.values() for y in pa} & set(A.anios) & set(A.T.casado))
        propios = {k: x for k, x in INDICADORES.items() if x[0] == tabla}
        indices = {k: x for k, x in INDICES.items() if x[0] == tabla}
        val = {k: {nv: {c: [] for c in A.cpob[nv]} for nv in A.niveles} for k in propios}
        val.update({k: {nv: {c: [] for c in A.cpob[nv]} for nv in A.niveles if nv != 'seccion'} for k in indices})
        if tabla == '66475':
            val['clqm'] = {nv: {c: [] for c in A.cpob[nv]} for nv in PARTES}
        for y in anios:
            presentes = {s for s, pa in R['seccion'].items() if y in pa}
            for nv in A.niveles:
                for c, (mm, celda) in A.unidades(nv, y, presentes).items():
                    if mm is None:
                        d = None
                    elif nv in ('municipio', 'provincia'):
                        d = R[nv][c][y]
                    else:
                        d = _suma(R, mm, y)
                    for k, x in propios.items():
                        val[k][nv][c].append(x[1](d) if d is not None else celda)
                    if nv != 'seccion':
                        for k in indices:
                            val[k][nv][c].append(celda if mm is None else indice(k, [prorratea(R['seccion'][s][y], w) for s, w in mm]))
                    if tabla == '66475' and nv in PARTES:
                        if mm is not None:
                            m = mm[0][0][:5]
                            celda = sin_municipio(mm, [s for s in presentes if s[:5] == m], nv) or localizacion(d, R['municipio'][m][y])
                        val['clqm'][nv][c].append(celda)
        for k, V in val.items():
            nombre = 'Cociente de localización de la población marroquí' if k == 'clqm' else {**propios, **indices}[k][-1]
            an = [y for y in anios if y >= PRIMER_ANIO.get(k, 0)]
            corte = len(anios) - len(an)
            docs[k] = {'procedencia': {'fuente': censo.FUENTE, 'tabla': tabla, 'indicador': nombre, 'niveles': list(V), 'anios': an,
                                       'construido_por': 'construir/todo.py'},
                       'anios': an, 'valores': {nv: {c: fila[corte:] for c, fila in us.items()} for nv, us in V.items()}}
    return docs


# ---------- perfil demográfico (pirámide y nacionalidades de la pestaña Ficha)

EDADES = [f'De {a} a {a + 4} años' for a in range(0, 100, 5)] + ['100 y más años']


def perfil(T, crudos, nac):
    """(años, unidades de datos/perfil.json, extranjeros por sexo). Unidades: {código: {año: {p: [hombres, mujeres] por edad, n: por
    nacionalidad, t: total, e: extranjeros, x: nacidos en el extranjero}}}. Extranjeros: {año: {sección o municipio: [hombres,
    mujeres]}}. nac: orden de las nacionalidades del perfil publicado."""
    P = {'seccion': {}, 'municipio': {}, 'provincia': {}}
    vacia = lambda: {'p': [[0.0] * len(EDADES), [0.0] * len(EDADES)], 'n': [0.0] * len(nac), 't': 0.0, 'e': 0.0, 'x': 0.0}
    for nv, c, d, fila in censo.series(os.path.join(crudos, '69109.json')):
        g = d.get('Grupos de edad') or d.get('Semiintervalos de edad')
        if d.get('Nacionalidad', 'Total') != 'Total' or d['Sexo'] == 'Total' or g not in EDADES or nv not in P:
            continue
        i, j = ('Hombres', 'Mujeres').index(d['Sexo']), EDADES.index(g)
        for y, v in fila.items():
            P[nv].setdefault(c, {}).setdefault(y, vacia())['p'][i][j] = v
    extranjeros = {}
    for nv, c, d, fila in censo.series(os.path.join(crudos, '66475.json')):
        if nv not in P:
            continue
        n = d['Nacionalidad']
        if d['Sexo'] != 'Total':
            if n in ('Total', 'Española'):
                for y, v in fila.items():
                    extranjeros.setdefault(y, {}).setdefault(c, [0, 0])[('Hombres', 'Mujeres').index(d['Sexo'])] += v if n == 'Total' else -v
            continue
        for y, v in fila.items():
            r = P[nv].setdefault(c, {}).setdefault(y, vacia())
            if n == 'Total':
                r['t'] = v
                r['e'] += v
            elif n == 'Española':
                r['e'] -= v
            else:
                r['n'][nac.index(n)] = v
    for nv, c, d, fila in censo.series(os.path.join(crudos, '69107.json')):
        if nv in P and d.get('Sexo') == 'Total' and d.get('Países') == 'Extranjero':
            for y, v in fila.items():
                P[nv].setdefault(c, {}).setdefault(y, vacia())['x'] += v
    anios = sorted({y for us in P.values() for pa in us.values() for y in pa} & set(T.casado))

    def acumula(mm, y):
        acc = vacia()
        for s, w, nv in mm:
            r = P[nv].get(s, {}).get(y)
            if r is None:
                return None
            for i in (0, 1):
                for j, v in enumerate(r['p'][i]):
                    acc['p'][i][j] += v * w
            for j, v in enumerate(r['n']):
                acc['n'][j] += v * w
            for k in 'tex':
                acc[k] += r[k] * w
        return acc

    u = {}
    for y in anios:
        presentes = sorted(s for s, pa in P['seccion'].items() if y in pa)
        for nv in ('provincia', 'municipio', 'seccion'):
            for c, pa in P[nv].items():
                if y in pa:
                    u.setdefault(c, {})[str(y)] = pa[y]
        por_distrito = collections.defaultdict(list)
        for s in presentes:
            por_distrito[s[:7]].append((s, 1.0, 'seccion'))
        for c, mm in por_distrito.items():
            u.setdefault(c, {})[str(y)] = acumula(mm, y)
        for nv in ag.PROPIOS:
            if nv == 'provincia':
                continue
            for c in T.unidades(nv):
                mm, motivo = T.miembros(nv, c, y)
                r = acumula([(mc, w, ml) for ml, mc, w in mm], y) if mm and not motivo else None
                if r:
                    u.setdefault(c, {})[str(y)] = r
    entero = lambda x: int(round(x))
    return anios, {c: {y: {'p': [[entero(v) for v in s] for s in r['p']], 'n': [entero(v) for v in r['n']],
                           **{k: entero(r[k]) for k in 'tex'}} for y, r in sorted(pa.items())} for c, pa in sorted(u.items())}, extranjeros
