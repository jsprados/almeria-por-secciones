#!/usr/bin/env python3
"""Textos de datos/ que cambian al calcular los agregados pendientes (diciembre de 2026).

construir/actualiza.py cambia los valores y conserva los textos de procedencia, que son de cada indicador. Este programa los
pone de acuerdo con lo que ahora hace la cadena:
- cómo se forman en cada año las unidades que parten un municipio: la sección que cruza un límite va a la unidad donde vive la
  mayoría de su población (antes, la unidad quedaba en «no procede»);
- qué superficie entra en la densidad de barrios, zonas de la capital y zonas ERACIS;
- los agregados que antes no había: cruces por sexo, trayectoria, brecha por sexo;
- los que solo se pueden acotar, con «≤» o «≥» (cota4, en construir/agregados.py), que antes no tenían valor;
- el mínimo de secciones de los índices de segregación;
- las tablas 66638 y 66640 del Censo cruzan por país de nacimiento, no por nacionalidad (título de la tabla en ine.es), y el
  nombre oficial de EPABRA (web del IECA); los dos, comprobados el 23 de diciembre de 2026;
- la tercera tabla del perfil demográfico: nacidos en el extranjero, para la zona a medida;
- el contraste del grado de urbanización de los municipios, que ahora se hace con la población de la malla;
- por qué Balanegra no tiene clase de urbanización en 2002;
- en datos/comprobaciones.json, los controles de los cálculos de antes, que ya no existen.
El glosario se cambia en scripts/atlas-p14/glosario_fuente.py, que escribe datos/glosario.json.

Se puede repetir: cada sustitución declara en cuántos textos queda la frase nueva, y el programa para si no es ese número.

Uso: python3 scripts/atlas-agregados-pendientes/textos.py [RAIZ] [--escribe]
"""
import collections
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = next((a for a in sys.argv[1:] if not a.startswith('-')), os.path.dirname(os.path.dirname(AQUI)))
sys.path.insert(0, os.path.join(RAIZ, 'construir'))
import adrh  # noqa: E402
import altas  # noqa: E402
import ambitos  # noqa: E402
import censo_seccion  # noqa: E402
import compara  # noqa: E402
import escritura  # noqa: E402
import serpavi  # noqa: E402
import turisticas  # noqa: E402
import urbanizacion  # noqa: E402

DATOS = os.path.join(RAIZ, 'datos')
CRUZA = 'la que cruza un límite va a la unidad donde vive la mayoría de su población'
CENTROS = 'Los centros de servicios sociales de la capital reparten las que comparten.'
CONTROL = f'{ambitos.PERTENENCIA} Control: la población de las secciones sumadas tiene que ser la de cpob para la unidad y el año.'
VIEJA_PERTENENCIA = 'Pertenencia de las secciones: la de datos/unidades.json o, si la sección ya no existe, la de su municipio. Control: '
SUPERFICIE = ('Municipio y niveles que reúnen municipios enteros: superficie del límite de 2026. Barrio, zona de la capital y zona '
              'ERACIS: suma de las superficies de sus secciones enteras en ese seccionado; varias incluyen monte, puerto, rambla o '
              'suelo rústico, y la densidad de su suelo habitado es mayor. La superficie de una unidad que no entra en la suma de '
              'población tampoco se cuenta.')

# (frase vieja, frase nueva, textos en los que queda la nueva): en cualquier campo de la procedencia de un indicador
FRASES = [
    ('(si alguna cruza el límite, «no procede»)', f'({CRUZA})', 193),
    ('las secciones de cada año que componen su territorio; si alguna cruza el límite, no procede.',
     f'las secciones de cada año que componen su territorio; la que cruza el límite va a la unidad donde vive la mayoría de su población. {CENTROS}', 29),
    ('(construir/insumos/territorio_anual.json); si alguna cruza su límite, no procede.', f'(construir/insumos/territorio_anual.json); {CRUZA}. {CENTROS}', 220),
    (VIEJA_PERTENENCIA + 'la población (cpob) de las secciones sumadas debe ser igual a la publicada en cpob para la unidad y el año; si no, no se '
     'calcula (no se prorratea).', CONTROL, 50),
    (VIEJA_PERTENENCIA + 'la población sumada debe ser igual a la publicada en cpob para la unidad y el año; si no, no se calcula (no se prorratea).',
     CONTROL, 50),
    ('solo unidades con 5 o más secciones en el seccionado del año', 'solo unidades con 2 o más secciones en el seccionado del año', 58),
    ('Solo unidades con 5 o más secciones en el seccionado del año', 'Solo unidades con 2 o más secciones en el seccionado del año', 4),
    ('(unidades.json; centros de la capital con las cuotas de superficie de P07, solo para los porcentajes)',
     '(datos/unidades.json; en los centros de la capital, cada sección cuenta con su cuota de superficie de P07)', 5),
    ('; los centros de la capital, solo en los años cuyo seccionado conserva las secciones asignadas.',
     '. En los centros de la capital, las cuotas de cada año son las de las secciones de 2025 que ocupan su territorio.', 5),
    ('sus secciones asignadas con la tabla puente del Ayuntamiento (seccionado 2025), solo en los años cuyo seccionado conserva esas secciones; '
     'las secciones sin zona no entran en ninguna.',
     'sus secciones asignadas con la tabla puente del Ayuntamiento (seccionado 2025) y, en los demás años, las del seccionado de ese año que '
     'ocupan el mismo territorio.', 15),
    ('de sus secciones asignadas con la tabla puente (seccionado 2025), solo en los años cuyo seccionado conserva esas secciones;',
     'de sus secciones asignadas con la tabla puente (seccionado 2025) y, en los demás años, las del seccionado de ese año que ocupan el mismo '
     'territorio;', 9),
    ('Centros de Almería capital (P07): las 135 secciones;', 'Centros de Almería capital (P07): las 135 secciones de 2025 y 2026, y en los '
     'demás años las de su seccionado, con las cuotas de las que ocupan su territorio;', 24),
    ('; un recuento con alguna unidad en cota u oculto queda sin dato.', '.', None),
    ('Recuento: solo si todas las unidades son dato. Recalculado con atlas-p09/scripts/p09_regla4.py.',
     'Recuento: suma de las unidades que son dato, si reúnen al menos el 95 % de la población del ámbito en el Padrón (hasta 2020) o en el Censo '
     'Anual (desde 2021) a 1 de enero del año siguiente. Calculado con construir/agregados.py.', 15),
    ('Municipio y niveles superiores: superficie del límite de 2026.', SUPERFICIE, 2),
    ('No se agrega: el umbral relativo no se agrega.', 'En los ámbitos propios, diferencia de los dos agregados propios (xr60Ma1864 menos '
     'xr60Ha1864), con las mismas reglas de cotas.', 1),
    ('posición percentil de la sección entre las de la provincia con valor (0, la posición más baja; 100, la más alta).',
     'posición percentil de la sección entre las de la provincia con valor (0, la posición más baja; 100, la más alta). En los demás niveles, '
     'la posición que tendría el valor de la unidad entre esas mismas secciones: no se promedian posiciones.', 3),
    ('Solo secciones de 2026 que ya existían en 2016 con al menos el 90 % de superficie común (intersección entre unión) y con 500 habitantes o '
     'más en 2024; el resto, «no calculable».',
     'Solo unidades que en 2016 ya tenían al menos el 90 % de superficie común con la de 2026 (intersección entre unión) y con 500 habitantes o '
     'más en 2024; el resto, «no calculable». Las que reúnen municipios enteros no han cambiado de contorno.', 3),
    ('con la población cubierta declarada (mínimo 95 %).', f'con la población cubierta declarada (mínimo 95 %); {escritura.COTA}.', 74),
    ('con la cobertura del ponderador declarada (mínimo 95 %).', f'con la cobertura del ponderador declarada (mínimo 95 %); {escritura.COTA}.', 96),
    ('con cobertura mínima del 95 % de la población.', f'con cobertura mínima del 95 % de la población; {escritura.COTA}.', 15),
    ('y por debajo del 95 % no hay valor.', 'y por debajo del 95 % no hay valor, salvo como «≤» o «≥» si todas las unidades tienen dato o una cota '
     'del mismo signo (desde el 23 de diciembre de 2026).', 15),
    ('con dos cotas o un oculto, no se calcula.', 'con dos cotas del mismo signo o un oculto, no se calcula.', 2),
    ('solo si los dos tienen valor.', 'con las mismas reglas de cotas.', 2),
    ('por nacionalidad española o extranjera (', 'por país de nacimiento, España o extranjero (', 7),
    ('% de la población de la sección en la malla', '% de la población de la unidad en la malla', 3),
]

# {(indicadores, campo): texto}: textos enteros
NACIDOS = {'E': ('nacidas en España', 'nacidos en España', 'nacida en España'),
           'X': ('nacidas en el extranjero', 'nacidos en el extranjero', 'nacida en el extranjero')}


def _nacimiento():
    """Nombre y fórmula de los siete indicadores de las tablas que cruzan por país de nacimiento."""
    out = {}
    for g, (ellas, ellos, ella) in NACIDOS.items():
        sup = f'Personas {ellas} de 15 y más años con educación {{}} entre las {ellas} de 15 y más años, por 100.'
        out['cedsup' + g] = sup.format('superior')
        if g == 'X':
            out['cedpriX'] = sup.format('primaria e inferior')
        out['caocu' + g] = f'Ocupados {ellos} entre la población {ella} de 16 y más años, por 100.'
        out['capar' + g] = f'Parados {ellos} entre ocupados más parados {ellos}, por 100.'
    nota = 'La tabla cruza por país de nacimiento (España o extranjero), no por nacionalidad. España incluye los antiguos territorios españoles (nota del INE).'
    return {k: {'indicador': censo_seccion.INDICADORES[k][2], 'derivado': t, 'nota': nota} for k, t in out.items()}


def enteros(k):
    """{campo: texto} que se escriben enteros en la procedencia del indicador k."""
    if k[:-1] in adrh.UMBRAL_FIJO or CATALOGO.get(k, {}).get('sexo') in ('H', 'M'):
        return {'agregado': escritura.texto_agregado(*adrh.especificacion_agregado(k)), 'agregados': None}
    if k in ('itniv', 'itdif', 'ittipo'):
        return {'agregados': 'Todos los niveles con los valores de los tres indicadores en cada uno: los que publica la fuente en sección, '
                             'distrito y municipio, y el agregado propio en los demás.'}
    if k == 'ipme':
        return {'agregados': 'No se agrega: es una mediana y el IECA no publica la distribución de los importes.'}
    if k in ('alqc_n', 'alqu_n'):
        return {'agregado': serpavi.AGREGADO}
    return NACIMIENTO.get(k, {})


CATALOGO, NACIMIENTO = adrh.catalogo(), _nacimiento()


def _recorre(o, f):
    """El mismo objeto con f aplicada a cada texto."""
    if isinstance(o, dict):
        return {k: _recorre(v, f) for k, v in o.items()}
    if isinstance(o, list):
        return [_recorre(v, f) for v in o]
    return f(o) if isinstance(o, str) else o


def procedencias(docs):
    """Cambia los textos de docs ({fichero: documento}) y devuelve los ficheros tocados."""
    n, tocados = collections.Counter(), set()

    def frase(t):
        for vieja, nueva, _ in FRASES:
            if nueva not in t or vieja not in nueva:  # alguna frase nueva empieza por la vieja
                t = t.replace(vieja, nueva)
        n.update({nueva for _, nueva, _ in FRASES if nueva in t})
        return t

    sexos = 0
    for f, d in docs.items():
        for k, x in (d['indicadores'].items() if 'indicadores' in d else [(f[:-5], d)]):
            p = _recorre(x['procedencia'], frase)
            nuevos = enteros(k)
            sexos += nuevos.get('agregados', '') is None
            for c, t in nuevos.items():
                if t is None:
                    p.pop(c, None)
                else:
                    p[c] = t
            if p != x['procedencia']:
                x['procedencia'] = p
                tocados.add(f)
    if sexos != 96:
        raise SystemExit(f'cruces por sexo: {sexos}, se esperaban 96')
    mal = [f'{n[nueva]} textos, se esperaban {veces}: {nueva}' for _, nueva, veces in FRASES if veces and n[nueva] != veces]
    if mal:
        raise SystemExit('\n'.join(mal))
    return tocados


def _cambia(o, clave, parejas):
    """Sustituye en o[clave] cada frase vieja por la nueva; una de las dos tiene que estar."""
    for vieja, nueva in parejas:
        if vieja in o[clave]:
            o[clave] = o[clave].replace(vieja, nueva)
        elif nueva not in o[clave]:
            raise SystemExit(f'no está en «{clave}»: {vieja}')


EPABRA = 'Estadísticas de Población de Andalucía Basadas en Registros Administrativos'
EPABRA_VIEJA = 'Explotación estadística del Padrón y registros administrativos de Andalucía'


def manifiesto(man, indicadores):
    F = man['fuentes']
    F['degurbam']['control']['porcentajes_desde_secciones'] = urbanizacion.contraste(
        urbanizacion.lee_insumo(os.path.join(RAIZ, 'construir', 'insumos')), indicadores)
    for t in F['censo']['tablas']:
        if t['tabla'] in ('66638', '66640'):
            t['contenido'] = t['contenido'].replace('nacionalidad y ', 'país de nacimiento y ')
    _cambia(F['epabra'], 'fuente', [(EPABRA_VIEJA, EPABRA)])
    _cambia(F['indice'], 'pie', [('secciones con contorno comparable', 'unidades con contorno comparable')])
    F['vt']['pie'] = turisticas.pie(indicadores['vtn']['procedencia'])  # cita la tabla de 2011
    E = F['elec']
    _cambia(E, 'pie', [('(las europeas de 2024, sin sección ni distrito)', '(las europeas de 2024, con las secciones de 2026)')])
    notas = E['notas']
    i = next(i for i, t in enumerate(notas) if t.startswith('Niveles propios: '))
    notas[i] = ('Niveles propios: suma de los recuentos de sus unidades miembro. Comarcas, áreas de servicios sociales, partidos judiciales y '
                'distritos y zonas básicas de salud: sus municipios. Arciprestazgos, zonas de servicios sociales, zonas de la capital, barrios y '
                'zonas ERACIS: sus municipios enteros o las secciones del seccionado de cada convocatoria que componen el mismo territorio (las '
                f'mismas reglas que el Censo); {CRUZA}. Los cuatro centros de servicios sociales de la capital comparten nueve secciones: sus '
                'votos se reparten con las mismas cuotas de superficie que la población y se redondean, así que son aproximados.')
    i = next(i for i, t in enumerate(notas) if t.startswith('Europeas de 2024: '))
    notas[i] = EUROPEAS


EUROPEAS = ('Europeas de 2024: el Interior ya usa en ese fichero los códigos de sección que el INE adoptó en 2025. Casan 469 de las 470 secciones '
            'con el seccionado de 2026 (99,79 %), y por eso la convocatoria se dibuja con él. La que no casa, 0407002001 (Oria), quedó entera '
            'dentro de 0407001001 en 2025: sus votos van a esa sección. Las secciones suman lo que el Interior publica para los 103 municipios y '
            'la provincia.')


def clase_2002(docs):
    """Motivo de la clase de 2002 de Balanegra, que no lo decía."""
    d = docs['dgm1.json']
    celda = d['valores']['municipio']['04904'][d['anios'].index(2002)]
    if celda[1] != 'no_procede':
        raise SystemExit(f'clase de Balanegra en 2002: {celda}')
    nueva = [None, 'no_procede', 'el municipio se segregó de Berja en 2015']
    if celda == nueva:
        return set()
    celda[:] = nueva
    return {'dgm1.json'}


def casado_distritos(man, indicadores):
    """Las fuentes que hasta ahora solo tenían secciones llevan también distritos: con qué contornos se dibuja cada año."""
    dibujados = altas.dibujados(RAIZ)
    for fuente, k in (('epabra', 'iact'), ('degurba', 'idgcu'), ('degurbam', 'dgmcu'), ('indice', 'itniv')):
        d, F = indicadores[k], man['fuentes']
        casado = F[fuente].setdefault('casado', {})
        for y, x in F['degurba' if fuente == 'degurbam' else fuente]['casado']['seccion'].items():
            i, geo = d['anios'].index(int(y)), dibujados[x['seccionado']]['distrito']
            con_fila = {c for c, fila in d['valores']['distrito'].items() if fila[i][1] != 'sin_dato'} & geo
            sin_fila = {c for c in geo if c not in d['valores']['distrito']}
            if sin_fila:
                raise ValueError(f'{k} {y}: distritos dibujados sin fila: {sorted(sin_fila)}')
            casado.setdefault('distrito', {})[y] = {'seccionado': x['seccionado'], 'fichero': altas.fichero_geo('distrito', x['seccionado']),
                                                    'ratio': 100.0, 'codigos_identicos': True}
            print(f'  {fuente} {y}: {len(geo)} distritos dibujados con el seccionado de {x["seccionado"]}, {len(con_fila)} con dato o estado')


def perfil(P, man):
    """Los nacidos en el extranjero, que necesita la zona a medida, vienen de una tabla más."""
    P['procedencia']['tabla'] = '69109, 66475 y 69107'
    P['procedencia']['tablas']['nacimiento'] = '69107 (sexo y país de nacimiento): nacidos en el extranjero'
    man['ficheros']['perfil']['tablas']['nacimiento'] = '69107'


def unidades(U):
    """La superficie de barrios, zonas de la capital y zonas ERACIS se muestra, con su nota."""
    nota = {'zonacap': 'la de sus secciones enteras, de las que el mapa municipal puede zonificar solo una parte',
            'barrio': 'la de sus secciones enteras, que pueden incluir monte, puerto, rambla o suelo rústico',
            'eracis': 'la de sus secciones enteras, que pueden incluir suelo rústico o barrios de fuera de la zona'}
    U['esquemas']['campos'] = {('superficie_nota' if k == 'superficie_no_procede' else k): v for k, v in U['esquemas']['campos'].items()}
    U['esquemas']['campos']['superficie_nota'] = 'qué superficie es la de las unidades del nivel: acompaña a la superficie y a la densidad'
    for e in U['esquemas']['lista']:
        for i, n in enumerate(e['niveles']):
            if n['id'] in nota:
                e['niveles'][i] = {('superficie_nota' if k == 'superficie_no_procede' else k): v for k, v in n.items()}
                e['niveles'][i]['superficie_nota'] = nota[n['id']]
    U['procedencia']['aproximacion'] = (
        'Bloque «aproximacion»: unidades que en algún seccionado se calculan con alguna sección que cruza su límite. Por unidad y seccionado, '
        'número de secciones que lo cruzan, porcentaje de su población que vive fuera de la unidad de hoy y porcentaje de la población de la '
        'unidad de hoy que queda en secciones asignadas a otra (construir/insumos/territorio_anual.json).')


def comprobaciones(C, indicadores):
    """Fuera los controles de los cálculos anteriores. Los recuentos por estado de la vivienda del Censo, al día."""
    for b in ('estudios_actividad', 'lugar_69108', 'ocupados_70022_70024', 'vivienda_censo2021', 'llegada_70513'):
        for c in ('agregados', 'fallos_control_agregados'):
            C[b].pop(c, None)
    C['llegada_70513']['nota'] = ('Casado sección a sección con el seccionado del año (2025 con el de 2026): 100 % todos los años. Población de los '
                                  'cinco tramos = cpob en cada sección, municipio y provincia.')
    C['arciprestazgo'].pop('por_anio', None)
    E = C['vivienda_censo2021']['estados']
    for k in E:
        E[k] = {nv: dict(collections.Counter(f[0][1] for f in uu.values())) for nv, uu in indicadores[k]['valores'].items()}


def main():
    escribe = '--escribe' in sys.argv
    L = lambda f: json.load(open(os.path.join(DATOS, f), encoding='utf-8'))
    sueltos = {f: L(f) for f in ('manifiesto.json', 'unidades.json', 'comprobaciones.json', 'perfil.json')}
    antes = {f: json.dumps(d, ensure_ascii=False) for f, d in sueltos.items()}
    docs = {}
    for f in sorted(os.listdir(DATOS)):
        if f.endswith('.json') and f not in sueltos and f not in ('ficha.json', 'extremos.json', 'glosario.json'):
            d = L(f)
            if isinstance(d, dict) and ('valores' in d or 'indicadores' in d and isinstance(d['indicadores'], dict)
                                        or f == 'perfil_padron.json'):
                docs[f] = d
    tocados = procedencias(docs) | clase_2002(docs)
    indicadores = compara.indicadores(DATOS)
    manifiesto(sueltos['manifiesto.json'], indicadores)
    casado_distritos(sueltos['manifiesto.json'], indicadores)
    perfil(sueltos['perfil.json'], sueltos['manifiesto.json'])
    unidades(sueltos['unidades.json'])
    comprobaciones(sueltos['comprobaciones.json'], indicadores)
    otros = [f for f, d in sueltos.items() if json.dumps(d, ensure_ascii=False) != antes[f]]
    print(f'{len(tocados)} ficheros de indicadores; {", ".join(otros) or "ningún fichero suelto"}')
    if escribe:
        for f in tocados:
            escritura.escribe(os.path.join(DATOS, f), docs[f])
        for f in otros:
            escritura.escribe(os.path.join(DATOS, f), sueltos[f])
    return 0


if __name__ == '__main__':
    sys.exit(main())
