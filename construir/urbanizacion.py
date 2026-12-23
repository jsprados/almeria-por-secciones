"""Grado de urbanización: clase y porcentaje de población por tipo de celda en todos los niveles.

La clase de una unidad sale de cuánta de su población vive en cada tipo de celda de la malla de 250 m del IECA, no de las
clases de sus secciones. Por eso se puede calcular en cualquier ámbito sumando la población por tipo de celda de sus
secciones (insumos/degurba_2024.json) y aplicando la misma regla: la que Eurostat fija para los municipios (Reglamento (UE)
2017/2391 y manual «Applying the Degree of Urbanisation», 2021).

- Nivel 1. Ciudad: el 50 % o más de la población en celdas de centro urbano. Zona rural: el 50 % o más en celdas rurales.
  Localidad: el resto.
- Nivel 2. En la localidad: periurbana si pesan más las celdas suburbanas que las agrupaciones urbanas; si no, densa o
  semidensa según cuál de las dos agrupaciones pese más. En la zona rural: aldea, dispersa o mayoritariamente deshabitada,
  la que reúna más población.
- Municipio y provincia llevan el valor que publica el IECA. La misma cuenta desde las secciones da la clase oficial en los
  103 municipios, en los dos niveles; el IECA no clasifica la provincia.
"""
import json
import os
import statistics

ANIO = 2024
TIPOS = ['10', '21', '22', '23', '31', '32', '33']  # campo tipo_n2 de la malla
NIVEL_1 = {'1': 'dciu', '2': 'dint', '3': 'drur'}
NIVEL_2 = {'10': 'd2ciu', '21': 'd2lde', '22': 'd2lsd', '23': 'd2per', '31': 'd2ald', '32': 'd2dis', '33': 'd2des'}
# las mismas clases en los ficheros oficiales por municipio
DEL_IECA = {'mciu': 'dciu', 'mint': 'dint', 'mrur': 'drur', 'm2ciu': 'd2ciu', 'm2den': 'd2lde', 'm2sem': 'd2lsd', 'm2per': 'd2per',
            'm2ald': 'd2ald', 'm2dis': 'd2dis', 'm2des': 'd2des'}
OFICIAL = {'ideg1': 'dgm1', 'ideg2': 'dgm2', 'idgcu': 'dgmcu', 'idgau': 'dgmau', 'idgru': 'dgmru'}  # propio: oficial
PROPIOS, CLASES = list(OFICIAL), ('ideg1', 'ideg2')
PUBLICA = ('municipio', 'provincia')  # niveles del IECA; de la provincia, solo los porcentajes


def _porcentaje(n, grupo):
    return 100 * sum(x for t, x in zip(TIPOS, n) if t[0] == grupo) / sum(n)


def _tipo(n):
    """Tipo de celda que da nombre a la clase de la unidad. n: su población por tipo de celda."""
    if _porcentaje(n, '1') >= 50:
        return '10'
    x = dict(zip(TIPOS, n))
    if _porcentaje(n, '3') >= 50:
        return max(('31', '32', '33'), key=x.get)
    if x['23'] > x['21'] + x['22']:
        return '23'
    return '21' if x['21'] > x['22'] else '22'


CALCULO = {'ideg1': lambda n: NIVEL_1[_tipo(n)[0]], 'ideg2': lambda n: NIVEL_2[_tipo(n)],
           'idgcu': lambda n: round(_porcentaje(n, '1'), 1), 'idgau': lambda n: round(_porcentaje(n, '2'), 1),
           'idgru': lambda n: round(_porcentaje(n, '3'), 1)}


def del_ieca(k, valor):
    """El valor oficial de un municipio con las clases y los decimales del indicador propio."""
    return DEL_IECA[valor] if k in CLASES else round(valor, 1)


def lee_insumo(insumos):
    with open(os.path.join(insumos, 'degurba_2024.json'), encoding='utf-8') as f:
        return json.load(f)['seccion']


def construye(F, niveles, n, docs):
    """{indicador: valores en todos los niveles}. F: ambitos.Formador; n: población por tipo de celda de cada sección; docs:
    {indicador: documento} de los propios y los oficiales."""
    def formula(k):
        def f(y, nv, c, mm):
            return [CALCULO[k]([sum(n[s][i] * w for s, w in mm) for i in range(len(TIPOS))]), 'dato']
        return f

    out = {}
    for k, oficial in OFICIAL.items():
        V = F.valores(niveles, [ANIO], {ANIO: set(n)}, formula(k), None, {'seccion': docs[k]['valores']['seccion']})
        O = docs[oficial]
        i = O['anios'].index(ANIO)
        publicados = {nv: O['valores'][nv] for nv in PUBLICA if nv in O['valores']}
        for nv, uu in publicados.items():
            V[nv] = {c: [[del_ieca(k, fila[i][0]), 'dato']] for c, fila in uu.items()}
        out[k] = V
        if k not in CLASES:  # las clases oficiales son solo de municipios
            out[oficial] = {nv: publicados.get(nv) or V[nv] for nv in niveles if nv != 'seccion'}
    return out


def contraste(n, docs):
    """Los porcentajes por municipio que da la cuenta desde las secciones, frente a los que publica el IECA."""
    out = {'regla': 'población de la malla de las secciones de cada municipio, sumada por tipo de celda, frente al porcentaje municipal del IECA'}
    for k, grupo in (('dgmcu', '1'), ('dgmau', '2'), ('dgmru', '3')):
        i, dif = docs[k]['anios'].index(ANIO), []
        for m, fila in docs[k]['valores']['municipio'].items():
            suma = [sum(x) for x in zip(*(x for s, x in n.items() if s[:5] == m))]
            dif.append(abs(_porcentaje(suma, grupo) - fila[i][0]))
        out[k] = {'municipios': len(dif), 'dif_mediana_pp': round(statistics.median(dif), 2), 'dif_max_pp': round(max(dif), 2)}
    return out


def procedencia(k):
    """Cómo se calculan los niveles que reúnen secciones."""
    if k in OFICIAL.values():
        return ('Municipio y provincia: valor que publica el IECA. Distrito y ámbitos propios: agregado propio, la población de la malla de sus secciones '
                'de 2024 que vive en ese tipo de celda entre el total (construir/insumos/degurba_2024.json).')
    texto = ('Distrito y ámbitos propios: agregado propio; la población de la malla de sus secciones de 2024, sumada por tipo de celda '
             '(construir/insumos/degurba_2024.json), y la misma regla. ')
    if k in CLASES:
        return (texto + f'Municipio: la clase que publica el IECA ({OFICIAL[k]}); la misma cuenta desde las secciones da la misma en los 103. '
                'La provincia, que el IECA no clasifica, como los demás ámbitos.')
    return texto + f'Municipio y provincia: el valor que publica el IECA ({OFICIAL[k]}).'
