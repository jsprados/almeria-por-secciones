"""Indicadores de EPABRA (IECA) en los niveles que reúnen secciones: agregados propios.

El IECA los publica solo por sección censal, como tasas, sin numerador ni denominador: sus consultas no dan ningún valor de
distrito, municipio o provincia. Cada tasa se agrega con su denominador (<niveles> 3), que aquí es aproximado: la población
del grupo de edad al que se refiere, del INE y a 1 de enero del mismo año (grupos.py), multiplicada, si hace falta, por otra
tasa del mismo indicador. PESOS dice cuál en cada caso. La edad mediana no se agrega: se calcula con la pirámide de la unidad.

- La mediana de las pensiones (ipme) no se agrega: es una mediana y el IECA no publica la distribución de los importes.
- Regla 4: las secciones con cota u oculto en alguno de los datos que hacen falta no entran, y el agregado no se publica como dato si
  las demás reúnen menos del 95 % de la población de referencia. La cobertura se declara cuando falta alguna.
- Donde no se llega al 95 %, el agregado lleva «≤» o «≥» si es seguro: todas las secciones que pesan tienen dato o un tope del mismo
  signo, y las otras tasas que dan el peso son datos. El tope entra como si fuera el valor. En ipaf, idnh e ifes está también en el peso,
  y la media sigue subiendo y bajando con él (son cocientes de sumas), así que la desigualdad se mantiene.
- Una unidad de una sola sección entera lleva el valor de la sección, también si es un tope; si está oculta, queda sin dato.
- Berja, Balanegra y los ámbitos que parten municipio: agregados.Territorio y censo_seccion.Asignacion, como los demás datos.
"""
import agregados as ag
import grupos
from censo_seccion import Asignacion

NIVELES = ['provincia', 'comarca', 'arciprestazgo', 'municipio', 'distrito', 'seccion', 'areass', 'zonass', 'zonacap', 'pjud',
           'dsalud', 'zbs', 'barrio', 'eracis']
AGREGADOS = [nv for nv in NIVELES if nv != 'seccion']
LABORAL, MAYORES, TODOS, ADULTOS = (16, 64), (65, None), (0, None), (25, 64)
# indicador: (edades de la población de referencia, otras tasas que hacen falta, peso de la sección, cómo se dice)
PESOS = {
    'iact': (LABORAL, (), lambda p, x: p, 'la población de 16 a 64 años'),
    'iemp': (LABORAL, (), lambda p, x: p, 'la población de 16 a 64 años'),
    'ides': (LABORAL, ('iact',), lambda p, x: p * x['iact'], 'las personas activas: población de 16 a 64 años por la tasa de actividad registrada'),
    'idld': (LABORAL, ('iact',), lambda p, x: p * x['iact'], 'las personas activas: población de 16 a 64 años por la tasa de actividad registrada'),
    'ipld': (LABORAL, ('iact', 'ides'), lambda p, x: p * x['iact'] * x['ides'],
             'las personas desempleadas: población de 16 a 64 años por las tasas de actividad y de desempleo registradas'),
    'ip60': (MAYORES, ('ipco',), lambda p, x: p * x['ipco'],
             'las personas de 65 y más años que cobran alguna pensión contributiva: población de esa edad por el índice de cobertura'),
    'ipco': (MAYORES, (), lambda p, x: p, 'la población de 65 y más años'),
    'ipaf': (LABORAL, ('iemp',), lambda p, x: p * x['iemp'] / x['ipaf'],
             'los pensionistas: población de 16 a 64 años por la tasa de empleo registrado, entre los afiliados por pensionista'),
    'ipso': (TODOS, (), lambda p, x: p, 'la población'),
    'ianc': (MAYORES, (), lambda p, x: p, 'la población de 65 y más años'),
    'idnh': (TODOS, (), lambda p, x: p / x['idnh'], 'la superficie habitada: población entre la densidad'),
    'iesu': (ADULTOS, (), lambda p, x: p, 'la población de 25 a 64 años'),
    'ifes': (ADULTOS, ('iesu',), lambda p, x: p * x['iesu'] / (1 + x['ifes']),
             'los hombres con estudios superiores: población de 25 a 64 años por su porcentaje con estudios superiores, repartida según el índice'),
}
MEDIANA = 'iemd'
INDICADORES = [*PESOS, MEDIANA]
DECIMALES = {'ifes': 2}


class _Secciones:
    """Valores de las secciones y pesos con los que se agregan."""

    def __init__(self, docs, G):
        self.G, self.anios = G, {k: d['anios'] for k, d in docs.items()}
        self.V, self._personas, self._pesos = {k: d['valores']['seccion'] for k, d in docs.items()}, {}, {}

    def celda(self, k, s, y):
        return self.V[k][s][self.anios[k].index(y)]

    def dato(self, k, s, y):
        v, estado = self.celda(k, s, y)[:2]
        return v if estado == 'dato' else None

    def personas(self, edades, s, y):
        clave = edades, s, y
        if clave not in self._personas:
            self._personas[clave] = self.G.personas(y, s, *edades)
        return self._personas[clave]

    def peso(self, k, s, y, con_tope=False):
        """Peso de la sección, o None si alguno de los datos que hacen falta no es un dato. con_tope: el valor del propio indicador
        puede ser un tope."""
        clave = k, s, y, con_tope
        if clave not in self._pesos:
            edades, otras, peso, _ = PESOS[k]
            x = {q: self.dato(q, s, y) for q in (*otras, k)}
            if con_tope and self.celda(k, s, y)[1] in ag.HACIA:
                x[k] = self.celda(k, s, y)[0]
            if 0 in (x[q] for q in otras):  # sin denominador no pesa: el indicador puede no ser calculable
                self._pesos[clave] = 0
            else:
                self._pesos[clave] = None if None in x.values() else peso(self.personas(edades, s, y), x)
        return self._pesos[clave]


def _agrega(S, k, y, mm):
    """(celda, cobertura o None) de una unidad. mm: [(sección, cuota)]."""
    cobertura = lambda celda, fuera, cubierta: {'miembros': len(mm), 'excluidos': fuera, 'pob_cubierta_pct': ag.declarada(cubierta),
                                                'estado': celda[1], 'regla': ag.REGLA}
    if len(mm) == 1 and mm[0][1] == 1:
        s, sin = mm[0][0], [None, 'sin_dato']
        celda = list(S.celda(k, s, y))
        if celda[1] in ag.HACIA:
            return celda[:2], ag.cobertura_cota([(s, celda[1])], celda[1], 0.0)
        return (sin, cobertura(sin, [s], 0.0)) if celda[1] == 'oculto' else (celda, None)
    if k == MEDIANA:
        return [round(grupos.mediana([(S.G.piramide(y, s), w) for s, w in mm]), 1), 'dato'], None
    edades = PESOS[k][0]
    pp = [(s, w, S.peso(k, s, y)) for s, w in mm]
    fuera = sorted(s for s, _, p in pp if p is None)
    cubierta = 100.0
    if fuera:
        referencia = {s: S.personas(edades, s, y) * w for s, w, _ in pp}
        total = sum(referencia.values())
        cubierta = 100 * (1 - sum(referencia[s] for s in fuera) / total) if total else 0.0
    D = sum(w * p for _, w, p in pp if p)
    if cubierta < ag.MINIMO or not D:
        acotado = ag.cota4([S.celda(k, s, y)[:2] for s, _ in mm], [(p and p * w, p is not None) for s, w in mm for p in [S.peso(k, s, y, True)]])
        if acotado:
            celda = [ag.redondea(*acotado, DECIMALES.get(k, 1)), acotado[1]]
            return celda, ag.cobertura_cota([(s, S.celda(k, s, y)[1]) for s, _ in mm], celda[1], ag.declarada(cubierta))
        celda = [None, 'sin_dato']
    else:
        celda = [round(sum(w * p * S.dato(k, s, y) for s, w, p in pp if p) / D, DECIMALES.get(k, 1)), 'dato']
    return celda, cobertura(celda, fuera, cubierta) if fuera else None


def agrega(T, docs, G):
    """({indicador: {nivel: {unidad: fila}}}, {indicador: cobertura}). T: agregados.Territorio con los años de EPABRA; docs: los
    documentos de los indicadores, con sus valores por sección; G: grupos.Grupos."""
    S = _Secciones(docs, G)
    anios = sorted({y for k in INDICADORES for y in S.anios[k]})
    presentes = {y: sorted({s for k in INDICADORES if y in S.anios[k] for s in S.V[k] if S.celda(k, s, y)[1] != 'sin_dato'}) for y in anios}
    todas = {s for ss in presentes.values() for s in ss}
    unidades = {nv: ['04'] if nv == 'provincia' else T.MUN if nv == 'municipio' else sorted({s[:7] for s in todas}) if nv == 'distrito' else T.unidades(nv)
                for nv in AGREGADOS}
    A = Asignacion(T, {'valores': unidades, 'anios': anios})
    valores = {k: {nv: {c: [] for c in cc} for nv, cc in unidades.items()} for k in INDICADORES}
    cobertura = {k: {} for k in INDICADORES}
    for nv in AGREGADOS:
        for y in anios:
            for c, (mm, celda) in A.miembros(nv, y, set(presentes[y])).items():
                for k in INDICADORES:
                    if y not in S.anios[k]:
                        continue
                    x, cob = (list(celda), None) if mm is None else _agrega(S, k, y, mm)
                    valores[k][nv][c].append(x)
                    if cob:
                        cobertura[k].setdefault(nv, {}).setdefault(c, {})[str(y)] = cob
    return valores, cobertura


def completa(docs, T, G):
    """Pone en los documentos los niveles que reúnen secciones, la cobertura de los que no las cubren todas y cómo se calculan."""
    valores, cobertura = agrega(T, docs, G)
    for k in INDICADORES:
        d = docs[k]
        d['valores'] = {nv: d['valores'][nv] if nv == 'seccion' else valores[k][nv] for nv in NIVELES}
        d.pop('cobertura_agregado', None)
        if cobertura[k]:
            d['cobertura_agregado'] = cobertura[k]
        d['procedencia'].update({'niveles': NIVELES, 'agregados': procedencia(k)})


def procedencia(k):
    """Texto de los agregados para la procedencia del indicador."""
    comun = 'El IECA publica el indicador solo por sección. Distrito, municipio, provincia y ámbitos propios: agregado propio y aproximado. '
    if k == MEDIANA:
        return (comun + 'Una mediana no se agrega: se calcula con la población de la unidad por grupos quinquenales de edad (INE: Padrón continuo hasta 2020 '
                'y en 2022, Censo Anual los demás años), interpolando dentro del grupo en el que cae, en años cumplidos.')
    return (comun + f'Media de las secciones ponderada por {PESOS[k][3]} (INE: Padrón continuo hasta 2020 y en 2022, Censo Anual los demás años, a 1 de '
            'enero). Las secciones con tope u oculto no entran; con menos del 95 % de la población de referencia no se publica, salvo como «≤» o '
            '«≥» cuando todas tienen dato o un tope del mismo signo.')
