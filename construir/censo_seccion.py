"""Censo Anual de Población (INE), resultados por secciones censales: país de nacimiento, nacionalidad,
segregación, lugar de nacimiento, año de llegada, estudios, actividad y ocupación. Fase 3 de la cadena.

Tablas: 66474, 66475, 66637, 66638, 66639, 66640, 69108, 70022, 70023, 70024 y 70513, con los mismos
resultados que sus constructores archivados en scripts/ (atlas-oda, atlas-mojonera, atlas-agregados,
atlas-estudios, atlas-llegada, atlas-censo1412 y atlas-auditoria4), comprobados celda a celda.

Años: los que trae cada tabla y ya tienen seccionado casado en datos/manifiesto.json (fuente «censo»).
Las tablas de estudios, actividad y ocupación se publican más tarde que las de población: cuando el INE
añada un año que la población ya tiene, entra solo, porque su seccionado ya está casado.

Dos formas de reunir las secciones de una unidad, según la fase que creó cada indicador:
- «cuotas»: los miembros de agregados.Territorio, los mismos que usan cpob y cext. Los centros de servicios
  sociales de Almería capital (SZ01-SZ04) reparten secciones con los pesos de superficie de la fase P07.
- «enteras»: los mismos miembros, pero sin repartir secciones: donde habría que hacerlo, [null,
  "no_calculable", motivo]. Control: la población de las secciones tiene que ser la de cpob para la unidad y el
  año. Si cpob no es dato, se copia su estado.
En las dos, municipio y provincia llevan los recuentos que publica el INE, y el cociente se calcula después
de sumar.
"""
import collections
import json
import os

import agregados as ag
import censo

SECCION_UNICA = 'municipio de una sola sección'
DISTRITO_UNICO = 'municipio de un solo distrito'
SIN_ASIGNAR = ('las secciones de la unidad no se pueden asignar en el seccionado de ese año sin prorrateo; '
               'este indicador no se prorratea')
CUOTAS = 'la unidad reparte secciones entre centros por superficie; el índice necesita secciones enteras'
MIN_GRUPO = 50        # personas del denominador en los cruces por sexo o nacionalidad (umbral propio de fiabilidad)
MIN_SECCIONES = 5     # secciones de la unidad para un índice de segregación
MIN_PERSONAS = 100    # personas del grupo para un índice de segregación
PARTES = ['distrito', 'seccion', 'barrio', 'zonacap', 'eracis']  # niveles que son parte de un solo municipio

# Grupo de una serie: sexo (T, H, M) o nacionalidad española (E) y extranjera (X) en las tablas que cruzan por ella
GRUPO = {('Total', 'Total'): 'T', ('Hombres', 'Total'): 'H', ('Mujeres', 'Total'): 'M',
         ('Total', 'España'): 'E', ('Total', 'Extranjero'): 'X'}
NOMBRE_GRUPO = {'H': 'hombres', 'M': 'mujeres', 'E': 'nacionalidad española', 'X': 'nacionalidad extranjera'}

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
        return [round(100 * a / b, dec), 'dato'] + ([int(a)] if recuento else [])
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


# indicador: (tabla, reparto, fórmula, nombre)
INDICADORES = {
    'cnoe': ('66475', 'enteras', pct(AFRICA + AMERICA + ASIA + ['Oceanía']), 'Población de nacionalidad no europea'),
    'cneu': ('66474', 'enteras', pct(EUROPA), 'Población nacida en Europa (sin España)'),
    'cnaf': ('66474', 'enteras', pct(AFRICA), 'Población nacida en África'),
    'cnam': ('66474', 'enteras', pct(AMERICA), 'Población nacida en América'),
    'cnas': ('66474', 'enteras', pct(ASIA), 'Población nacida en Asia'),
    'cmnx': ('66474', 'enteras', masculinidad_extranjera, 'Razón de masculinidad de la población nacida en el extranjero'),
    'cmar': ('66475', 'cuotas', pct(['Marruecos'], cero='población 0'), 'Población de nacionalidad marroquí'),
    'cafr': ('66475', 'cuotas', pct(['Otros países de África'], cero='población 0'), 'Población de nacionalidad de otros países de África'),
    'clr': ('70513', 'enteras', pct(['Después de 2020']), 'Población llegada a España después de 2020'),
    'cl1120': ('70513', 'enteras', pct(['2011-2020']), 'Población llegada a España entre 2011 y 2020'),
    'cl0110': ('70513', 'enteras', pct(['2001-2010']), 'Población llegada a España entre 2001 y 2010'),
    'cla01': ('70513', 'enteras', pct(['Antes de 2001']), 'Población llegada a España antes de 2001'),
    'clsv': ('70513', 'enteras', pct(['No aplicable: siempre ha vivido en España']), 'Población que siempre ha vivido en España'),
    'cedpri': ('66637', 'enteras', formacion(PRIMARIA), 'Población de 15 y más años con educación primaria e inferior'),
    'ceds1': ('66637', 'enteras', formacion('Primera etapa de Educación Secundaria y similar'),
              'Población de 15 y más años con primera etapa de educación secundaria'),
    'ceds2': ('66637', 'enteras', formacion('Segunda etapa de Educación Secundaria y Educación Postsecundaria no Superior'),
              'Población de 15 y más años con segunda etapa de secundaria o postsecundaria no superior'),
    'cedsup': ('66637', 'enteras', formacion(SUPERIOR), 'Población de 15 y más años con educación superior'),
    'cedsupH': ('66637', 'enteras', formacion(SUPERIOR, 'H'), 'Hombres de 15 y más años con educación superior'),
    'cedsupM': ('66637', 'enteras', formacion(SUPERIOR, 'M'), 'Mujeres de 15 y más años con educación superior'),
    'cedbg': ('66637', 'enteras', brecha_superior, 'Diferencia entre mujeres y hombres en educación superior'),
    'cedsupE': ('66638', 'enteras', formacion(SUPERIOR, 'E'), 'Población de nacionalidad española de 15 y más años con educación superior'),
    'cedsupX': ('66638', 'enteras', formacion(SUPERIOR, 'X'), 'Población de nacionalidad extranjera de 15 y más años con educación superior'),
    'cedpriX': ('66638', 'enteras', formacion(PRIMARIA, 'X'),
                'Población de nacionalidad extranjera de 15 y más años con educación primaria e inferior'),
    'caocu': ('66639', 'enteras', actividad(OCUPADO), 'Población ocupada de 16 y más años'),
    'caact': ('66639', 'enteras', pct([OCUPADO, PARADO]), 'Tasa de actividad del Censo'),
    'capar': ('66639', 'enteras', paro(), 'Tasa de paro del Censo'),
    'capen': ('66639', 'enteras', actividad('Perceptor/a pensión de incapacidad, jubilación, prejubilación'),
              'Población de 16 y más años perceptora de pensión'),
    'caest': ('66639', 'enteras', actividad('Estudiante'), 'Población estudiante de 16 y más años'),
    'caina': ('66639', 'enteras', actividad('Otra situación de inactividad'), 'Población de 16 y más años en otra situación de inactividad'),
    'caocuH': ('66639', 'enteras', actividad(OCUPADO, 'H'), 'Hombres ocupados de 16 y más años'),
    'caocuM': ('66639', 'enteras', actividad(OCUPADO, 'M'), 'Mujeres ocupadas de 16 y más años'),
    'caparH': ('66639', 'enteras', paro('H'), 'Tasa de paro del Censo: hombres'),
    'caparM': ('66639', 'enteras', paro('M'), 'Tasa de paro del Censo: mujeres'),
    'caocuE': ('66640', 'enteras', actividad(OCUPADO, 'E'), 'Población ocupada de 16 y más años: nacionalidad española'),
    'caocuX': ('66640', 'enteras', actividad(OCUPADO, 'X'), 'Población ocupada de 16 y más años: nacionalidad extranjera'),
    'caparE': ('66640', 'enteras', paro('E'), 'Tasa de paro del Censo: nacionalidad española'),
    'caparX': ('66640', 'enteras', paro('X'), 'Tasa de paro del Censo: nacionalidad extranjera'),
    'coprof': ('70022', 'enteras', ocupados('Directores/gerentes y profesionales/técnicos de nivel medio o alto'),
               'Ocupados en dirección, gerencia y ocupaciones profesionales o técnicas de nivel medio o alto'),
    'coelem': ('70022', 'enteras', ocupados('Ocupaciones elementales'), 'Ocupados en ocupaciones elementales'),
    'cragr': ('70023', 'enteras', ocupados('Agricultura, ganadería, silvicultura y pesca', 'Total CNAE'),
              'Ocupados en agricultura, ganadería, silvicultura y pesca'),
    'crind': ('70023', 'enteras', ocupados('Industria', 'Total CNAE'), 'Ocupados en la industria'),
    'crcon': ('70023', 'enteras', ocupados('Construcción', 'Total CNAE'), 'Ocupados en la construcción'),
    'crser': ('70023', 'enteras', ocupados('Servicios', 'Total CNAE'), 'Ocupados en los servicios'),
    'cspro': ('70024', 'enteras', ocupados('Trabajador por cuenta propia'), 'Ocupados por cuenta propia'),
}
for _k, _c, _n in (('lnmm', 'Mismo municipio al de residencia', 'Población nacida en el mismo municipio de residencia'),
                   ('lnmp', 'Distinto municipio de la misma provincia', 'Población nacida en otro municipio de la misma provincia'),
                   ('lnpc', 'Distinta provincia de la misma comunidad', 'Población nacida en otra provincia de Andalucía'),
                   ('lnoc', 'Distinta comunidad', 'Población nacida en otra comunidad autónoma')):
    INDICADORES[_k] = ('69108', 'enteras', pct([_c], dec=2, cero='población 0', recuento=True), _n)

# A 1 de enero de 2021 nadie ha llegado «después de 2020»: el tramo vale 0 por definición y el fichero empieza en 2022.
PRIMER_ANIO = {'clr': 2022}


def _de(*cats):
    return lambda d: sum(d['T', c] for c in cats)


def _menos(cat):
    return lambda d: d['T', 'Total'] - d['T', cat]


# índice: (tabla, reparto, cálculo, grupo, grupo de contraste, nombre). El contraste None es el resto de la población.
INDICES = {
    'cidn': ('66474', 'enteras', 'disimilitud', _menos('España'), None, 'Índice de disimilitud de la población nacida en el extranjero'),
    'cida': ('66474', 'enteras', 'disimilitud', _de(*AFRICA), None, 'Índice de disimilitud de la población nacida en África'),
    'cidmn': ('66474', 'enteras', 'disimilitud', _de('Marruecos'), None, 'Índice de disimilitud de la población nacida en Marruecos'),
    'cidam': ('66474', 'enteras', 'disimilitud', _de(*AMERICA), None, 'Índice de disimilitud de la población nacida en América'),
    'cidm': ('66475', 'cuotas', 'disimilitud', _de('Marruecos'), _de('Española'),
             'Índice de disimilitud, nacionalidad marroquí frente a española'),
    'cidx': ('66475', 'cuotas', 'disimilitud', _menos('Española'), _de('Española'),
             'Índice de disimilitud, nacionalidad extranjera frente a española'),
    'cism': ('66475', 'cuotas', 'aislamiento', _de('Marruecos'), None, 'Índice de aislamiento de la población marroquí'),
}


# ---------- secciones de cada unidad

class Asignacion:
    """Secciones de cada unidad en cada año, con las dos formas de reparto."""
    DIRECTO = {'seccion': lambda s: s, 'distrito': lambda s: s[:7], 'municipio': lambda s: s[:5], 'provincia': lambda s: s[:2]}

    def __init__(self, T, cpob):
        self.T = T
        self.cpob, self.anios = cpob['valores'], cpob['anios']
        self.niveles = list(self.cpob)

    def celda_cpob(self, nivel, c, y):
        fila = self.cpob[nivel].get(c)
        return fila[self.anios.index(y)] if fila else [None, 'sin_dato']

    def cuotas(self, nivel, y, presentes):
        """{unidad: ([(sección, peso)], None) o (None, celda)} para las secciones con datos en el año, con los miembros
        de agregados.Territorio y sus pesos."""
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
            elif not mm or any(s not in presentes for s, _ in mm):
                out[c] = None, [None, 'sin_dato']
            else:
                out[c] = mm, None
        return out

    def enteras(self, nivel, y, presentes):
        """Igual que cuotas(), solo con secciones enteras y con la población de cpob como control."""
        out = {}
        for c, (mm, celda) in self.cuotas(nivel, y, presentes).items():
            ref = self.celda_cpob(nivel, c, y)
            if ref[1] != 'dato':
                mm, celda = None, list(ref)
            elif mm:
                pob = [self.celda_cpob('seccion', s, y) for s, _ in mm]
                if any(w < 1 for _, w in mm) or any(e != 'dato' for _, e in pob) or abs(sum(v for v, _ in pob) - ref[0]) > 0.5:
                    mm, celda = None, [None, 'no_calculable', SIN_ASIGNAR]
            out[c] = mm, celda
        return out


# ---------- índices de segregación

def _indice(k, dd, prorrateada):
    """Celda del índice k con los recuentos de las secciones dd de la unidad."""
    _, reparto, calculo, grupo, contraste, _ = INDICES[k]
    g = [grupo(d) for d in dd]
    G = sum(g)
    if prorrateada:
        return [None, 'no_procede', CUOTAS]
    if len(dd) < MIN_SECCIONES:
        return [None, 'no_procede', 'menos de 5 secciones en el seccionado del año' if reparto == 'enteras'
                else f'{len(dd)} secciones (mínimo {MIN_SECCIONES})']
    if G < MIN_PERSONAS:
        return [None, 'no_procede', 'menos de 100 personas del grupo' if reparto == 'enteras'
                else f'{G:.0f} {"marroquíes" if calculo == "aislamiento" else "personas del grupo"} (mínimo {MIN_PERSONAS})']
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


def _localizacion(d, dm, secciones, distritos):
    """Cociente de localización de la nacionalidad marroquí: peso en la unidad entre peso en su municipio."""
    if secciones < 2:
        return [None, 'no_procede', SECCION_UNICA]
    if distritos is not None and distritos < 2:
        return [None, 'no_procede', DISTRITO_UNICO]
    t, tm, x, xm = d['T', 'Total'], dm['T', 'Total'], d['T', 'Marruecos'], dm['T', 'Marruecos']
    if not xm or not t:
        return [None, 'no_calculable', 'sin población marroquí en el municipio']
    return [round((x / t) / (xm / tm), 2), 'dato']


# ---------- construcción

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
                for reparto in sorted({x[1] for x in (*propios.values(), *indices.values())}):
                    for c, (mm, celda) in getattr(A, reparto)(nv, y, presentes).items():
                        if mm is None:
                            d = None
                        elif nv in ('municipio', 'provincia'):
                            d = R[nv][c][y]
                        else:
                            d = _suma(R, mm, y)
                        for k, x in propios.items():
                            if x[1] == reparto:
                                val[k][nv][c].append(x[2](d) if d is not None else celda)
                        for k, x in indices.items():
                            if x[1] == reparto and nv != 'seccion':
                                val[k][nv][c].append(celda if mm is None else _indice(
                                    k, [R['seccion'][s][y] for s, _ in mm], any(w < 1 for _, w in mm)))
                        if tabla == '66475' and reparto == 'cuotas' and nv in PARTES:
                            m = mm[0][0][:5] if mm else c[:5]
                            ss = [s for s in presentes if s[:5] == m]
                            val['clqm'][nv][c].append(celda if mm is None else _localizacion(
                                d, R['municipio'][m][y], len(ss), len({s[:7] for s in ss}) if nv == 'distrito' else None))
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
    """(años, unidades) de datos/perfil.json: {código: {año: {p: [hombres, mujeres] por edad, n: por nacionalidad,
    t: total, e: extranjeros}}}. nac: orden de las nacionalidades del perfil publicado."""
    P = {'seccion': {}, 'municipio': {}, 'provincia': {}}
    vacia = lambda: {'p': [[0.0] * len(EDADES), [0.0] * len(EDADES)], 'n': [0.0] * len(nac), 't': 0.0, 'e': 0.0}
    for nv, c, d, fila in censo.series(os.path.join(crudos, '69109.json')):
        g = d.get('Grupos de edad') or d.get('Semiintervalos de edad')
        if d.get('Nacionalidad', 'Total') != 'Total' or d['Sexo'] == 'Total' or g not in EDADES or nv not in P:
            continue
        i, j = ('Hombres', 'Mujeres').index(d['Sexo']), EDADES.index(g)
        for y, v in fila.items():
            P[nv].setdefault(c, {}).setdefault(y, vacia())['p'][i][j] = v
    for nv, c, d, fila in censo.series(os.path.join(crudos, '66475.json')):
        if d['Sexo'] != 'Total' or nv not in P:
            continue
        n = d['Nacionalidad']
        for y, v in fila.items():
            r = P[nv].setdefault(c, {}).setdefault(y, vacia())
            if n == 'Total':
                r['t'] = v
                r['e'] += v
            elif n == 'Española':
                r['e'] -= v
            else:
                r['n'][nac.index(n)] = v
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
            acc['t'] += r['t'] * w
            acc['e'] += r['e'] * w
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
                           't': entero(r['t']), 'e': entero(r['e'])} for y, r in sorted(pa.items())} for c, pa in sorted(u.items())}
