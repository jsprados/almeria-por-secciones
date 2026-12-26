"""Personas de un grupo de sexo, edad o nacionalidad en cada sección y municipio a 1 de enero: el denominador con el que se
agrega un porcentaje de ese grupo cuando la fuente publica la tasa y no los recuentos.

Cada fecha lleva la población que casa con el mismo seccionado que los datos a los que da peso: el Padrón continuo de 2016 a
2020 y en 2022 (que casa con el seccionado de 2023) y el Censo Anual en los demás años. Las edades son grupos quinquenales: el
que queda partido se reparte por igual entre sus cinco años.

El Padrón cuenta la población por el código de la sección y el Censo, por su contorno. Donde el INE dio a un código el contorno de
otro (contornos.py), la fuente que sigue al contorno, como EPABRA, se pondera con EnContorno en los años del Padrón, y la que sigue
al código, como el Atlas de renta, con EnCodigo en los del Censo.
"""
import json
import os

import contornos


def lee_insumo(insumos):
    with open(os.path.join(insumos, 'padron_grupos.json'), encoding='utf-8') as f:
        return json.load(f)


EDADES = {'p': (0, None), 'a18': (0, 17), 'a1864': (18, 64), 'a65': (65, None)}  # grupos del Atlas de renta


class Grupos:
    def __init__(self, insumo, perfil, perfil_padron, extranjeros=None):
        """insumo: insumos/padron_grupos.json. perfil y perfil_padron: los documentos de datos/ o los que los sustituyan.
        extranjeros: {año: {unidad: [hombres, mujeres]}} del Censo Anual (censo_seccion.perfil), si hacen falta."""
        self.sueltas = {int(y): x for y, x in insumo['piramide'].items()}
        self.censo, self.padron, self.ultimo_padron = perfil['u'], perfil_padron['u'], perfil_padron['anios'][-1]
        self.extranjeros = extranjeros or {}

    def hay(self, y):
        """Hay pirámides a 1 de enero de ese año."""
        return y in self.sueltas or any(str(y) in x for u in (self.padron, self.censo) for x in u.values())

    def piramide(self, y, c):
        """[hombres, mujeres] de la sección o el municipio por grupos quinquenales de edad, o None si no la hay."""
        if y in self.sueltas:
            pp = [p for s, p in self.sueltas[y].items() if s.startswith(c)]
            return [[sum(n) for n in zip(*(p[i] for p in pp))] for i in (0, 1)] if pp else None
        x = (self.padron if y <= self.ultimo_padron else self.censo).get(c, {}).get(str(y))
        return x and x['p']

    def personas(self, y, c, desde=0, hasta=None, sexo='T'):
        """Personas de la unidad con edades de desde a hasta, las dos incluidas, o None si no hay pirámide."""
        p = self.piramide(y, c)
        if p is None:
            return None
        lados = p if sexo == 'T' else [p['HM'.index(sexo)]]
        return sum(sum(lado[i] for lado in lados) * parte for i, parte in _partes(desde, hasta))

    def parte(self, y, c, grupo, sexo):
        """Parte de un grupo del Atlas (EDADES, 'esp' o 'ext') que son hombres o mujeres, o None si no se sabe."""
        if grupo in EDADES:
            n = [self.personas(y, c, *EDADES[grupo], sexo=s) for s in 'HM']
        else:
            n = self.extranjeros.get(y, {}).get(c, [None, None])
            if grupo == 'esp' and None not in n:
                n = [self.personas(y, c, sexo=s) - x for s, x in zip('HM', n)]
        return None if None in n or not sum(n) else n['HM'.index(sexo)] / sum(n)


class EnContorno(Grupos):
    """Los mismos grupos dentro del contorno que da el INE a cada sección, para una fuente que asigna la población por el contorno:
    en los años del Padrón, la población de cada código se reparte entre los contornos en los que vive."""
    def __init__(self, grupos, insumos):
        self.__dict__.update(grupos.__dict__)
        self.insumos, self._reparto = insumos, {}

    def piramide(self, y, c):
        if len(c) == 10 and (y in self.sueltas or y <= self.ultimo_padron):
            if y not in self._reparto:
                self._reparto[y] = contornos.en_contorno(self.insumos, y, lambda s: Grupos.piramide(self, y, s))
            if c in self._reparto[y]:
                return self._reparto[y][c]
        return super().piramide(y, c)


class EnCodigo(Grupos):
    """Los mismos grupos de la población de cada código, para una fuente que la asigna por el código: en los años del Censo, la de
    cada contorno se reparte entre los códigos que viven en él."""
    def __init__(self, grupos, insumos):
        self.__dict__.update(grupos.__dict__)
        self.insumos, self._reparto = insumos, {}
        self.extranjeros = {y: {**x, **contornos.en_codigo(insumos, y, x.get)} for y, x in self.extranjeros.items()}

    def piramide(self, y, c):
        if len(c) == 10 and y not in self.sueltas and y > self.ultimo_padron:
            if y not in self._reparto:
                self._reparto[y] = contornos.en_codigo(self.insumos, y, lambda s: Grupos.piramide(self, y, s))
            if c in self._reparto[y]:
                return self._reparto[y][c]
        return super().piramide(y, c)


def _partes(desde, hasta):
    """[(grupo quinquenal, parte que entra)]. El último grupo, 100 y más años, es abierto."""
    if hasta is None:
        hasta = 104
    solape = ((i, min(hasta, 5 * i + 4) - max(desde, 5 * i) + 1) for i in range(21))
    return [(i, n / 5) for i, n in solape if n > 0]


def mediana(piramides):
    """Edad mediana en años cumplidos de la suma de unas pirámides [(pirámide, cuota)], interpolada dentro del grupo quinquenal en
    el que cae. Medio año menos que la mediana de la edad exacta, porque los años cumplidos descartan la fracción."""
    n = [sum(w * (p[0][i] + p[1][i]) for p, w in piramides) for i in range(21)]
    mitad, antes = sum(n) / 2, 0
    for i, x in enumerate(n):
        if x and antes + x >= mitad:
            return 5 * i + 5 * (mitad - antes) / x - 0.5
        antes += x
    return None
