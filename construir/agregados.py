"""Agregados propios con la regla 4: unidades con cota u oculto fuera, cobertura
mínima del 95 % del ponderador del mismo año y, donde no se llega, la cota del agregado
si se puede deducir de las del INE. Comarca, provincia (cuando el INE
no la publica), arciprestazgo, área y zona de servicios sociales, zona de la
capital, partido judicial, distrito sanitario, zona básica de salud, barrio y
zona desfavorecida de la ERACIS.

Reglas (instrucciones del proyecto, <niveles> 3 y 4):
- un recuento se suma; la población cubierta se mide con la del Padrón o el Censo de la misma fecha;
- una media por persona se pondera por la población del mismo año; una media por
  hogar, por los hogares (población / tamaño medio del hogar); un peso de una
  fuente de ingreso, por la renta bruta total (renta bruta media por persona por
  población); un porcentaje de un grupo, por la población del grupo, que el Atlas da por edad y por nacionalidad; por sexo,
  se reparte como en el Padrón o el Censo de la misma fecha (grupos.py);
- una mediana, un índice de Gini o un P80/P20 no se agregan;
- si las unidades con dato no llegan al 95 %, el agregado lleva «≤» o «≥» cuando es seguro: todas las unidades que pesan tienen dato o una
  cota del mismo signo, y se conoce el peso de todas. La cota entra en la media como si fuera el valor, así que el resultado es un tope (o un
  mínimo) del agregado, no una estimación. Con un oculto, una unidad sin dato, cotas de los dos signos o un peso acotado, sigue sin valor.
  El tamaño medio del hogar es una excepción: está en su propio peso y la media (población entre hogares) sube y baja con él.

Pertenencia: datos/unidades.json, sobre el seccionado de referencia. Los ámbitos que parten un municipio
(zonas de Almería capital, barrios, zonas ERACIS y arciprestazgos de municipios repartidos) se forman, en
cada año, con las secciones que componen ese mismo territorio en el seccionado con el que casa el dato
(insumos/territorio_anual.json, calculado con los polígonos del INE por
scripts/atlas-auditoria5/territorio_anual.py). Una sección que cruza el límite va entera a la unidad donde vive la
mayoría de su población (<niveles> 5), y la unidad que un año no tiene ninguna no se calcula. Los centros de
servicios sociales de la capital comparten secciones y las prorratean: los recuentos se reparten con las cuotas de
cada sección y los cocientes se calculan después de sumar, así que sus valores son aproximados.
"""
import json
import math
import os

import contornos

REGLA = 'regla 4: cotas y ocultos fuera'
REGLA_COTA = 'regla 4: el agregado es una cota, porque alguna unidad solo tiene cota, todas del mismo signo, y ninguna está oculta ni sin dato'
MINIMO = 95  # cobertura mínima de un agregado, en porcentaje de la población
HACIA = {'cota_inferior': math.ceil, 'cota_superior': math.floor}  # «≤» y «≥»: hacia dónde se redondea para que la desigualdad siga siendo cierta
HOLGURA = 1e-6  # error de coma flotante que no cuenta como decimal al redondear una cota
CLAVE = {'comarca': 'k', 'pjud': 'pj', 'dsalud': 'ds', 'zbs': 'zb', 'areass': 'sa', 'zonass': 'z',
         'arciprestazgo': 'a', 'zonacap': 'zc', 'barrio': 'ba', 'eracis': 'zd'}
PROPIOS = ['comarca', 'provincia', 'arciprestazgo', 'areass', 'zonass', 'zonacap', 'pjud', 'dsalud', 'zbs', 'barrio', 'eracis']
CAPITAL = ['SZ01', 'SZ02', 'SZ03', 'SZ04']
PARTEN = ('arciprestazgo', 'zonacap', 'barrio', 'eracis')  # reúnen secciones de municipios que parten
MOTIVO_SIN_SECCION = 'en el seccionado de {s} ninguna sección tiene dentro de la unidad la mayoría de su población'


class Territorio:
    """Miembros de cada ámbito propio en cada año. casado: {año: seccionado, o su cartografía corregida (contornos.py)} de la
    fuente de los datos."""
    def __init__(self, raiz, insumos, casado):
        L = lambda p: json.load(open(p, encoding='utf-8'))
        self.U = L(os.path.join(raiz, 'datos', 'unidades.json'))['unidades']
        self.cuotas = {c: x['pesos'] for c, x in L(os.path.join(insumos, 'asignacion_capital_p07.json'))['secciones'].items()}
        self.anual = L(os.path.join(insumos, 'territorio_anual.json'))
        self.casado = casado
        self.MUN = sorted(c for c, u in self.U.items() if u['l'] == 'municipio')
        self.SEC = sorted(c for c, u in self.U.items() if u['l'] == 'seccion')

    def unidades(self, nivel):
        return sorted(c for c, u in self.U.items() if u['l'] == nivel)

    def _anual(self, bloque, seccionado):
        x = self.anual[bloque].get(str(seccionado))
        if x is None:
            raise ValueError(f'falta el seccionado de {seccionado} en construir/insumos/territorio_anual.json: '
                             'scripts/atlas-auditoria5/territorio_anual.py lo calcula con el fichero del INE')
        return x

    def secciones(self, nivel, c, seccionado):
        """Secciones del seccionado con las que se calcula la unidad. En un arciprestazgo, solo las de los municipios que
        reparte."""
        if seccionado == self.anual['referencia']:
            clave = CLAVE[nivel]
            return [s for s in self.SEC if self.U[s].get(clave) == c and clave not in self.U[s[:5]]]
        return self._anual('seccionado', seccionado)[nivel]['componen'].get(c, [])

    def aproximada(self, nivel, c, seccionado):
        """La unidad se calcula con alguna sección que cruza su límite."""
        return (nivel in PARTEN and seccionado != self.anual['referencia']
                and c in self._anual('seccionado', seccionado)[nivel]['aproximan'])

    def viviendas_de(self, nivel, c, seccionado):
        """{sección del Censo de 2021: parte de ella} que ocupa el territorio con el que se calcula la unidad en otro
        seccionado, para un cociente entre los dos; None si en el de 2021 no tiene ninguna sección."""
        if nivel == 'zonass':
            return self._centro(c, self.anual['censo_viviendas'])
        base = self.secciones(nivel, c, self.anual['censo_viviendas'])
        return base and (self._anual('viviendas', seccionado)[nivel].get(c) or dict.fromkeys(base, 1.0))

    def _centro(self, c, seccionado):
        """{sección: cuota} de un centro de servicios sociales de la capital."""
        cuotas = self.cuotas if seccionado == self.anual['referencia'] else self._anual('seccionado', seccionado)['zonass']
        return {s: w[c] for s, w in sorted(cuotas.items()) if c in w}

    def miembros(self, nivel, c, anio):
        """([(nivel, código, peso)], None) para el año, o (None, motivo por el que no procede)."""
        sd = self.casado[anio]
        if nivel == 'provincia':
            return [('municipio', m, 1.0) for m in self.MUN], None
        if nivel == 'zonass' and c in CAPITAL:
            return [('seccion', s, w) for s, w in self._centro(c, sd).items()], None
        municipios = [('municipio', m, 1.0) for m in self.MUN if self.U[m].get(CLAVE[nivel]) == c]
        if nivel not in PARTEN:
            return municipios, None
        mm = municipios + [('seccion', s, 1.0) for s in self.secciones(nivel, c, sd)]
        return (mm, None) if mm else (None, MOTIVO_SIN_SECCION.format(s=contornos.anio(sd)))


def _celda(V, nivel, c, i):
    r = V.get(nivel, {}).get(c)
    if not r or i >= len(r) or r[i] is None:
        return [None, 'sin_dato']
    return r[i][:2]


def declarada(cubierta):
    """Porcentaje cubierto, con dos decimales, como se declara. El que no llega al mínimo no se redondea hasta él."""
    r = round(cubierta, 2)
    return r if r < MINIMO or cubierta >= MINIMO else MINIMO - 0.01


def media4(vals, pesos, pesos_ok):
    inc = [(v, w) for (v, s), w, ok in zip(vals, pesos, pesos_ok) if v is not None and s == 'dato' and w and ok]
    wt = sum(w for w in pesos if w)
    wi = sum(w for _, w in inc)
    if not inc or not wt:
        return None, 0.0
    cov = 100 * wi / wt
    if cov < MINIMO:
        return None, declarada(cov)
    return sum(v * w for v, w in inc) / wi, declarada(cov)


def suma4(vals, pesos, habitantes):
    """Suma de las unidades con dato. habitantes: población de cada miembro en otra fuente de la misma fecha, para saber qué
    parte cubren; solo se mira si falta alguno."""
    con_dato = [s == 'dato' for _, s in vals]
    cov = 100.0
    if not all(con_dato):
        hh = [(h or 0) * w for h, w in zip(habitantes, pesos)]
        cov = 100 * sum(h for h, ok in zip(hh, con_dato) if ok) / sum(hh) if sum(hh) else None
    if not vals or cov is None or cov < MINIMO:
        return None, cov and declarada(cov)
    return sum(v * w for (v, _), w, ok in zip(vals, pesos, con_dato) if ok), declarada(cov)


def cota4(vals, pesos, suma=False):
    """(valor, estado) del agregado cuando solo se puede acotar, o None. vals: [(valor, estado)] de los miembros; pesos: [(peso, conocido)].
    El miembro que no pesa no cuenta."""
    cuentan = [(v, s, w, ok) for (v, s), (w, ok) in zip(vals, pesos) if w != 0 or not ok]
    signos = {s for _, s, _, _ in cuentan if s != 'dato'}
    if len(signos) != 1 or not signos <= set(HACIA) or any(v is None or w is None or not ok for v, _, w, ok in cuentan):
        return None
    total = sum(v * w for v, _, w, _ in cuentan)
    return total if suma else total / sum(w for _, _, w, _ in cuentan), signos.pop()


def redondea(v, estado, decimales):
    """Valor de un agregado con sus decimales. Una cota se redondea hacia el lado en el que sigue siendo cierta."""
    if estado in HACIA:
        k = 10 ** decimales
        v = HACIA[estado](v * k + (HOLGURA if estado == 'cota_superior' else -HOLGURA)) / k
    return round(v, decimales) if decimales else int(round(v))


class Ponderador:
    """Peso de cada unidad miembro en el año: población, hogares, renta bruta total o población de un grupo, entera o de un
    sexo («a18:H»)."""
    def __init__(self, V, grupos, anios):
        """V: {fichero: {nivel: {código: fila}}} con pob, thog, rbp, ext, m18 y m65a, de los años dados. grupos: grupos.Grupos."""
        self.V, self.grupos, self.anios = V, grupos, anios

    def habitantes(self, c, i):
        """Población de la unidad en el Padrón o el Censo de la fecha a la que se refiere la del Atlas: 1 de enero de t+1."""
        return self.grupos.personas(self.anios[i] + 1, c)

    def __call__(self, modo, nivel, c, i, cota_de=None):
        """(peso, conocido). cota_de: indicador cuya cota no impide usar el peso."""
        V = self.V
        modo, _, sexo = modo.partition(':')
        if sexo:
            (peso, ok), parte = self(modo, nivel, c, i), self.grupos.parte(self.anios[i] + 1, c, modo, sexo)
            return (None, False) if peso is None or parte is None else (peso * parte, ok)
        p = _celda(V['pob'], nivel, c, i)
        if modo == 'p':
            return p[0], p[1] == 'dato'
        if modo == 'h':
            t = _celda(V['thog'], nivel, c, i)
            return (p[0] / t[0] if p[0] is not None and t[0] else None), p[1] == 'dato' and (t[1] == 'dato' or cota_de == 'thog' and t[1] in HACIA)
        if modo == 'rb':
            r = _celda(V['rbp'], nivel, c, i)
            return (p[0] * r[0] if p[0] is not None and r[0] is not None else None), p[1] == 'dato' and r[1] == 'dato'
        if modo in ('esp', 'ext'):
            e = _celda(V['ext'], nivel, c, i)
            if p[0] is None or e[0] is None:
                return None, False
            return p[0] * (e[0] if modo == 'ext' else 100 - e[0]) / 100, p[1] == 'dato' and e[1] == 'dato'
        if modo in ('a18', 'a65', 'a1864'):
            a = _celda(V['m18'], nivel, c, i)
            b = _celda(V['m65a'], nivel, c, i)
            if p[0] is None or a[0] is None or b[0] is None:
                return None, False
            f = {'a18': a[0], 'a65': b[0], 'a1864': 100 - a[0] - b[0]}[modo]
            return p[0] * f / 100, p[1] == 'dato' and a[1] == 'dato' and b[1] == 'dato'
        raise ValueError(modo)


def cobertura_cota(miembros, estado, con_dato):
    """Lo que declara un agregado que es una cota. miembros: [(código, estado)]; con_dato: porcentaje de la población con dato."""
    return {'miembros': len(miembros), 'excluidos': sorted(c for c, s in miembros if s not in ('dato', estado)),
            'acotados': sorted(c for c, s in miembros if s == estado), 'pob_cubierta_pct': 100.0, 'pob_con_dato_pct': con_dato or 0.0,
            'estado': estado, 'regla': REGLA_COTA}


def agrega(T, V, anios, modo, decimales, ponderador, anios_pob, niveles=PROPIOS, indicador=None):
    """V: {nivel: {código: fila}} del indicador en sección y municipio. Devuelve (valores, cobertura)."""
    out, cob = {}, {}
    for nivel in niveles:
        out[nivel], cob[nivel] = {}, {}
        for c in T.unidades(nivel):
            fila, cc = [], {}
            for i, y in enumerate(anios):
                ip = anios_pob.index(y)
                mm, motivo = T.miembros(nivel, c, y)
                if motivo:
                    fila.append([None, 'no_procede', motivo])
                    continue
                vals, sin_peso = [_celda(V, ml, mc, i) for ml, mc, _ in mm], []
                entera = len(mm) == 1 and mm[0][2] == 1  # nada que ponderar: vale aunque su peso sea una cota
                if entera and vals[0][1] == 'dato':
                    v, cov, exc = vals[0][0], 100.0, []
                elif modo == 'suma':
                    v, cov = suma4(vals, [w for *_, w in mm], [ponderador.habitantes(mc, ip) for _, mc, _ in mm])
                    exc = [mc for (ml, mc, _), (vv, s) in zip(mm, vals) if s != 'dato']
                else:
                    ww = [ponderador(modo, ml, mc, ip) for ml, mc, _ in mm]
                    v, cov = media4(vals, [(a or 0) * w for (a, _), (*_, w) in zip(ww, mm)], [ok for _, ok in ww])
                    exc = [mc for (ml, mc, _), (vv, s), (_, ok) in zip(mm, vals, ww) if vv is None or s != 'dato' or not ok]
                    sin_peso = [mc for (_, mc, _), (a, _) in zip(mm, ww) if not a]
                acotado = None
                if v is None:
                    pesos = ([(1, True)] if entera else [(w, True) for *_, w in mm] if modo == 'suma' else
                             [(a and a * w, ok) for ml, mc, w in mm for a, ok in [ponderador(modo, ml, mc, ip, indicador)]])
                    acotado = cota4(vals, pesos, modo == 'suma')
                if acotado:
                    v, estado = acotado
                    fila.append([redondea(v, estado, decimales), estado])
                    cc[str(y)] = cobertura_cota([(mc, s) for (_, mc, _), (_, s) in zip(mm, vals)], estado, cov)
                    continue
                fila.append([None, 'sin_dato'] if v is None else [redondea(v, 'dato', decimales), 'dato'])
                cc[str(y)] = {'miembros': len(mm), 'excluidos': exc, 'pob_cubierta_pct': cov,
                              'estado': fila[-1][1], 'regla': REGLA}
                if sin_peso:  # el porcentaje cubierto se calcula sin ellos: no se sabe cuánto pesan
                    cc[str(y)]['sin_poblacion_conocida'] = sin_peso
            out[nivel][c] = fila
            cob[nivel][c] = cc
    return out, cob
