#!/usr/bin/env python3
"""Pruebas de la cadena de datos con tablas de ejemplo: sin red y sin descargar nada.

Cada una estropea una sola cosa en una tabla pequeña, con la forma de las del INE (una etiqueta, una nota, una unidad), y comprueba que la cadena se para o lo dice, en lugar de dar por buena una cifra falsa.

Uso:
  python3 pruebas/cadena/pruebas.py [-v] [prueba…]
  python3 pruebas/cadena/pruebas.py --repo <otra copia del repositorio>   # para ver que una prueba falla sin su arreglo
"""
import collections
import json
import os
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if '--repo' in sys.argv:
    i = sys.argv.index('--repo')
    REPO = os.path.abspath(sys.argv[i + 1])
    del sys.argv[i:i + 2]
sys.dont_write_bytecode = True
sys.path[:0] = [os.path.join(REPO, 'construir'), os.path.join(REPO, 'herramientas')]
import adrh  # noqa: E402
import censo  # noqa: E402
import ine  # noqa: E402

VARIABLE = {n: v for v, n in ine.NIVELES_INE.items()}
OCULTO = 'Dato bajo secreto estadístico, por tamaño de la Unidad Territorial. Se oculta'
OCULTO_POR_OTRA = 'Dato bajo secreto estadístico, para garantizar el secreto estadístico de la misma u otra unidad territorial. Se oculta'
COTA_INFERIOR = 'Dato bajo secreto estadístico, por debajo de la cota inferior. Se proporciona la cota inferior.'
COTA_SUPERIOR = 'Dato bajo secreto estadístico, por encima de la cota superior. Se proporciona la cota superior.'


def observacion(anio, valor, nota=None):
    return {'Anyo': anio, 'Valor': valor, **({'Notas': [{'texto': nota}]} if nota else {})}


def serie(nivel, codigo, dimensiones, datos, unidad='Personas'):
    """Una serie con la forma de las del INE. datos: [observación]."""
    return {'COD': f'{codigo}-' + '-'.join(dimensiones.values()), 'T3_Unidad': unidad, 'Data': datos,
            'MetaData': [{'T3_Variable': VARIABLE[nivel], 'Nombre': codigo, 'Codigo': codigo}]
                        + [{'T3_Variable': v, 'Nombre': n, 'Codigo': ''} for v, n in dimensiones.items()]}


def guarda(carpeta, nombre, obj):
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, nombre), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False)


class Notas(unittest.TestCase):
    """H05: la nota de cada valor."""

    def test_las_que_trae_hoy_el_ine(self):
        for nota, valor, e in ((None, 5, 'dato'), (None, None, 'sin_dato'), (COTA_INFERIOR, 5, 'cota_inferior'), (COTA_SUPERIOR, 5, 'cota_superior'),
                               (COTA_SUPERIOR, None, 'cota_superior'), (OCULTO, None, 'oculto'), (OCULTO_POR_OTRA, None, 'oculto')):
            self.assertEqual(ine.estado(observacion(2024, valor, nota)), e, nota)

    def test_una_cota_con_otro_texto_no_pasa_por_dato(self):
        with self.assertRaises(ValueError):
            ine.estado(observacion(2024, 5, 'Valor truncado en el límite de publicación'))

    def test_una_cota_con_otro_texto_no_pasa_por_oculto(self):
        with self.assertRaises(ValueError):
            ine.estado(observacion(2024, 5, 'Dato bajo secreto estadístico, por debajo del umbral inferior. Se proporciona el umbral inferior.'))


class CensoAnual(unittest.TestCase):
    """H05: las tablas 69106, 69107 y 69109, con una sección de 10 personas."""

    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(self.carpeta.cleanup)
        base = {'Totales de edad': 'Todas las edades', 'Tipo de dato': 'Dato base'}
        una = lambda d, v: serie('seccion', '0401301001', d, [observacion(2026, v)])
        self.tablas = {
            '69106': [una({'Sexo': s, 'Nacionalidad': n, **base}, v) for s, n, v in (
                ('Total', 'Total', 10), ('Total', 'Española', 7), ('Total', 'Extranjera', 3), ('Hombres', 'Total', 6), ('Hombres', 'Española', 4),
                ('Hombres', 'Extranjera', 2), ('Mujeres', 'Total', 4), ('Mujeres', 'Española', 3), ('Mujeres', 'Extranjera', 1))],
            '69107': [una({'Sexo': s, 'Países': p, **base}, v) for s, p, v in (
                ('Total', 'Total', 10), ('Total', 'España', 6), ('Total', 'Extranjero', 4), ('Hombres', 'Total', 6), ('Mujeres', 'Total', 4))],
            '69109': [una({'Sexo': 'Total', 'Nacionalidad': 'Total', **base}, 10)]
                     + [una({'Sexo': 'Total', 'Nacionalidad': 'Total', 'Grupos de edad': f'De {a} a {a + 4} años', 'Tipo de dato': 'Dato base'},
                            {0: 2, 30: 5, 70: 2}.get(a, 0)) for a in range(0, 100, 5)]
                     + [una({'Sexo': 'Total', 'Nacionalidad': 'Total', 'Semiintervalos de edad': '100 y más años', 'Tipo de dato': 'Dato base'}, 1)]}

    def recuentos(self):
        for t, s in self.tablas.items():
            guarda(self.carpeta.name, f'{t}.json', s)
        return censo.recuentos(self.carpeta.name)['seccion', '0401301001'][2026]

    def renombra(self, tabla, variable, viejo, nuevo):
        for s in self.tablas[tabla]:
            for m in s['MetaData']:
                if m['T3_Variable'] == variable and m['Nombre'] == viejo:
                    m['Nombre'] = nuevo

    def test_recuentos(self):
        self.assertEqual({k: v for k, v in self.recuentos().items()},
                         {'T': 10, 'EXT': 3, 'H': 6, 'M': 4, 'NX': 4, 'T9': 10, 'A014': 2, 'A1564': 5, 'A65': 3, 'DEP': 5})

    def test_nacionalidad_con_otra_etiqueta(self):  # daba un 0 % de extranjeros
        self.renombra('69106', 'Nacionalidad', 'Extranjera', 'Extranjeros')
        with self.assertRaises(ValueError):
            self.recuentos()

    def test_pais_de_nacimiento_con_otra_etiqueta(self):
        self.renombra('69107', 'Países', 'Extranjero', 'Resto del mundo')
        with self.assertRaises(ValueError):
            self.recuentos()

    def test_edad_con_otra_etiqueta(self):  # sumaba los niños a los mayores
        self.renombra('69109', 'Grupos de edad', 'De 0 a 4 años', 'De 0 a 4')
        with self.assertRaises(ValueError):
            self.recuentos()

    def test_otro_tipo_de_dato_en_la_tabla(self):  # se sumaba a la población
        self.tablas['69106'].append(serie('seccion', '0401301001', {'Sexo': 'Total', 'Nacionalidad': 'Total', 'Totales de edad': 'Todas las edades',
                                                                   'Tipo de dato': 'Variación anual'}, [observacion(2026, 1)]))
        with self.assertRaises(ValueError):
            self.recuentos()

    def test_falta_una_serie(self):
        self.tablas['69106'] = [s for s in self.tablas['69106'] if 'Hombres-Total' not in s['COD']]
        with self.assertRaises(ValueError):
            self.recuentos()

    def test_las_partes_no_suman_el_total(self):
        self.tablas['69109'][1]['Data'][0]['Valor'] = 1
        with self.assertRaises(ValueError):
            self.recuentos()

    def test_otra_unidad(self):
        for s in self.tablas['69106']:
            s['T3_Unidad'] = 'Miles de personas'
        with self.assertRaises(ValueError):
            self.recuentos()


class UnidadesDelAtlas(unittest.TestCase):
    """H05: la unidad con la que el INE rotula las series del Atlas."""

    @staticmethod
    def niveles(rotulo=lambda k, unidad: unidad):
        tablas = collections.defaultdict(dict)
        for k, sp in adrh.catalogo([2024]).items():
            for nivel, c in (('seccion', '0401301001'), ('distrito', '0401301'), ('municipio', '04013')):
                tablas[sp['tabla']][nivel, tuple(sp['filtro'].items())] = (nivel, c, sp['filtro'], rotulo(k, sp['unidad']), {2024: [1, 'dato']})
        return adrh.niveles_ine({t: list(ss.values()) for t, ss in tablas.items()}, [2024])

    def test_la_esperada(self):
        V, avisos = self.niveles()
        self.assertEqual(V['rnp']['seccion'], {'0401301001': [[1, 'dato']]})
        self.assertEqual(avisos, {})

    def test_porcentaje_en_una_serie_de_euros_se_avisa(self):  # así rotula hoy el INE la renta bruta por persona
        self.assertEqual(list(self.niveles(lambda k, u: 'Porcentaje' if k == 'rbp' else u)[1]), ['rbp'])

    def test_miles_de_euros_para_la_cadena(self):
        with self.assertRaises(ValueError):
            self.niveles(lambda k, u: 'Miles de euros' if k == 'rnp' else u)


if __name__ == '__main__':
    unittest.main(warnings='ignore')
