"""Personas de un grupo de sexo y edad en cada sección a 1 de enero: el denominador con el que se agrega un porcentaje de ese
grupo cuando la fuente publica la tasa y no los recuentos.

Cada fecha lleva la población que casa con el mismo seccionado que los datos a los que da peso: el Padrón continuo de 2016 a
2020 y en 2022 (que casa con el seccionado de 2023) y el Censo Anual en los demás años. Las edades son grupos quinquenales: el
que queda partido se reparte por igual entre sus cinco años.
"""
import json
import os


def lee_insumo(insumos):
    with open(os.path.join(insumos, 'padron_grupos.json'), encoding='utf-8') as f:
        return json.load(f)


class Grupos:
    def __init__(self, insumo, perfil, perfil_padron):
        """insumo: insumos/padron_grupos.json. perfil y perfil_padron: los documentos de datos/ o los que los sustituyan."""
        self.sueltas = {int(y): x for y, x in insumo['piramide'].items()}
        self.censo, self.padron, self.ultimo_padron = perfil['u'], perfil_padron['u'], perfil_padron['anios'][-1]

    def piramide(self, y, s):
        """[hombres, mujeres] de la sección por grupos quinquenales de edad, o None si no la hay."""
        if y in self.sueltas:
            return self.sueltas[y].get(s)
        x = (self.padron if y <= self.ultimo_padron else self.censo).get(s, {}).get(str(y))
        return x and x['p']

    def personas(self, y, s, desde=0, hasta=None, sexo='T'):
        """Personas de la sección con edades de desde a hasta, las dos incluidas, o None si no hay pirámide."""
        p = self.piramide(y, s)
        if p is None:
            return None
        lados = p if sexo == 'T' else [p['HM'.index(sexo)]]
        return sum(sum(lado[i] for lado in lados) * parte for i, parte in _partes(desde, hasta))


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
