#!/usr/bin/env python3
"""Pruebas de la cadena de datos y de la vigilancia con tablas de ejemplo: sin red y sin descargar nada.

Cada una estropea una sola cosa en una tabla pequeña, con la forma de las del INE (una etiqueta, una nota, una unidad, un año
a medias, una respuesta cortada), y comprueba que la cadena se para o lo dice, en lugar de dar por buena una cifra falsa.

Uso:
  python3 pruebas/cadena/pruebas.py [-v] [prueba…]
  python3 pruebas/cadena/pruebas.py --repo <otra copia del repositorio>   # para ver que una prueba falla sin su arreglo
"""
import collections
import contextlib
import http.client
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if '--repo' in sys.argv:
    i = sys.argv.index('--repo')
    REPO = os.path.abspath(sys.argv[i + 1])
    del sys.argv[i:i + 2]
sys.dont_write_bytecode = True
sys.path[:0] = [os.path.join(REPO, 'construir'), os.path.join(REPO, 'herramientas')]
import actualiza  # noqa: E402
import adrh  # noqa: E402
import altas  # noqa: E402
import censo  # noqa: E402
import ine  # noqa: E402
import vigila_fuentes as vigila  # noqa: E402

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


class AnioNuevo(unittest.TestCase):
    """H06: un año nuevo del Atlas con dos secciones, un distrito y un municipio."""
    SECCIONES = ('0401301001', '0401301002')

    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.raiz, self.crudos = os.path.join(carpeta.name, 'repo'), os.path.join(carpeta.name, 'crudos')
        capa = lambda cc: {'features': [{'properties': {'c': c}} for c in cc]}
        for nivel, cc in (('seccion', self.SECCIONES), ('distrito', ('0401301',))):
            guarda(self.raiz + '/geo', f'{nivel}_anual.json', {'anios': {'2025': {'f': list(range(len(cc)))}}, **capa(cc)})
            guarda(self.raiz + '/geo', f'{nivel}_2026.json', capa(cc))
        guarda(self.raiz + '/geo', 'municipio_lim2026.json', capa(('04013',)))
        self.man = {'fuentes': {'adrh': {'casado': {'seccion': {'2024': {'seccionado': 2025}}}}}}

    def decide(self, renta):
        """renta(nivel, código): la observación de 2025 de la renta, o None. La población viene siempre completa."""
        unidades = [('seccion', c) for c in self.SECCIONES] + [('distrito', '0401301'), ('municipio', '04013')]
        guarda(self.crudos, '30850.json', [serie(nv, c, {'Conceptos demógraficos': 'Población'}, [observacion(2025, 9), observacion(2024, 8)]) for nv, c in unidades])
        guarda(self.crudos, '30842.json', [serie(nv, c, {'SALDOS CONTABLES': r}, [x for x in (renta(nv, c), observacion(2024, 8)) if x], 'Euros')
                                           for nv, c in unidades for r in ('Renta neta media por persona', 'Renta neta media por hogar')])
        return altas.decide(self.raiz, self.crudos, self.man, {'adrh': ['30850', '30842']})

    def test_completo_entra(self):
        nuevas, pendientes = self.decide(lambda nv, c: observacion(2025, 9))
        self.assertEqual(pendientes, [])
        self.assertEqual({nv: u['casadas'] for nv, u in nuevas['adrh'][2025].items()}, {'seccion': 2, 'distrito': 1, 'municipio': 1})

    def test_un_valor_oculto_cuenta_como_publicado(self):
        nuevas, _ = self.decide(lambda nv, c: observacion(2025, None, OCULTO) if nv == 'seccion' else observacion(2025, 9))
        self.assertIn(2025, nuevas['adrh'])

    def test_renta_solo_por_municipios_no_entra(self):
        nuevas, pendientes = self.decide(lambda nv, c: observacion(2025, 9) if nv == 'municipio' else None)
        self.assertEqual(nuevas, {})
        self.assertIn('tabla 30842, seccion 0 de 2', pendientes[0]['motivo'])

    def test_falta_una_seccion_en_la_renta_no_entra(self):
        nuevas, pendientes = self.decide(lambda nv, c: None if c == '0401301002' else observacion(2025, 9))
        self.assertEqual(nuevas, {})
        self.assertIn('0401301002', pendientes[0]['motivo'])


class Informe(unittest.TestCase):
    """H06: lo que el informe de la actualización dice de lo ya publicado y del año nuevo."""

    @staticmethod
    def documento(anios, *filas):
        return {'anios': anios, 'valores': {'seccion': {f'040130100{i}': f for i, f in enumerate(filas, 1)}}}

    def test_valores_publicados_que_cambian_o_se_pierden(self):
        antes = self.documento([2023, 2024], [[1, 'dato'], [2, 'dato']], [[3, 'dato'], [None, 'oculto']])
        ahora = self.documento([2023, 2024], [[1, 'dato'], [9, 'dato']], [[None, 'oculto'], [4, 'dato']])
        self.assertEqual(dict(actualiza.revision(ahora, antes)), {'con_valor': 3, 'distintas': 1, 'pierden: oculto': 1, 'ganan': 1})
        texto = '\n'.join(actualiza.revision_md({'rnp': dict(actualiza.revision(ahora, antes))}))
        self.assertIn('Cambian de valor 1 (33,3 %), se quedan sin él 1 (oculto 1) y lo ganan 1.', texto)
        self.assertEqual(actualiza.revision_md({}), [])

    def test_anio_nuevo_con_muchos_ocultos(self):
        antes = self.documento([2024], [[1, 'dato']], [[2, 'dato']])
        ahora = self.documento([2024, 2025], [[1, 'dato'], [1, 'dato']], [[2, 'dato'], [None, 'oculto']])
        self.assertIn('rnp, 1 (en 2024, 2)', actualiza.avisos_cobertura({'rnp': ahora}, {'rnp': antes})[0])
        self.assertEqual(actualiza.avisos_cobertura({'rnp': self.documento([2024, 2025], [[1, 'dato'], [1, 'dato']], [[2, 'dato'], [2, 'dato']])}, {'rnp': antes}), [])


class Flujos(unittest.TestCase):
    """H23: los flujos de GitHub usan la misma versión de Node, que tiene que seguir con soporte."""

    def test_una_sola_version_de_node(self):
        carpeta = os.path.join(REPO, '.github', 'workflows')
        versiones = {}
        for f in sorted(os.listdir(carpeta)):
            with open(os.path.join(carpeta, f), encoding='utf-8') as g:
                for v in re.findall(r"node-version: '?(\d+)", g.read()):
                    versiones[f] = int(v)
        self.assertEqual(len(set(versiones.values())), 1, versiones)
        self.assertGreaterEqual(min(versiones.values()), 22, versiones)  # la 20 dejó de tener soporte el 30-4-2026


class Respuesta(io.BytesIO):
    """Lo que devuelve urlopen."""
    status, headers = 200, {'Content-Type': 'application/json'}


class Vigilancia(unittest.TestCase):
    """H04: una fuente que contesta mal no se lleva por delante a las demás ni pasa por «hay cambios»."""

    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.carpeta = carpeta.name
        self.tablas = list(vigila.tablas_ine(vigila.manifiesto()))

    def ejecuta(self, contesta, fuentes, *cambios):
        """(código, informe) de la vigilancia con las respuestas que da contesta(url)."""
        ruta = os.path.join(self.carpeta, 'vigilancia.json')
        pone = [mock.patch('urllib.request.urlopen', lambda peticion, **_: contesta(peticion.full_url)), mock.patch('time.sleep'), *cambios]
        with contextlib.ExitStack() as pila, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            for x in pone:
                pila.enter_context(x)
            codigo = vigila.main(['--fuentes', fuentes, '--json', ruta, '--md', os.path.join(self.carpeta, 'vigilancia.md')])
        with open(ruta, encoding='utf-8') as f:
            return codigo, json.load(f)

    def ine(self, mala, respuesta):
        """El INE, con una respuesta estropeada en la tabla «mala» y una serie de prueba en las demás."""
        def contesta(url):
            if 'TABLAS_OPERACION' in url:
                return Respuesta(b'[]')
            if f'DATOS_TABLA/{mala}?' in url:
                return respuesta()
            return Respuesta(json.dumps([{'COD': 'X', 'Data': [{'Anyo': 2015, 'Valor': 1}]}]).encode())
        return contesta

    def comprueba_una_mala(self, respuesta):
        mala = self.tablas[0]
        codigo, inf = self.ejecuta(self.ine(mala, respuesta), 'ine')
        self.assertEqual([f['tabla'] for f in inf['ine']], self.tablas)
        self.assertTrue(any(f'DATOS_TABLA/{mala}' in a for a in inf['avisos']), inf['avisos'])
        self.assertNotIn(mala, inf['tablas_cadena'])
        self.assertEqual(codigo, 1)  # las demás tablas, con una serie de prueba, sí cambian

    def test_json_a_medias(self):
        self.comprueba_una_mala(lambda: Respuesta(b'[{"COD": "X", "Data": [{"An'))

    def test_pagina_de_mantenimiento(self):
        self.comprueba_una_mala(lambda: Respuesta(b'<!DOCTYPE html><html><body>En mantenimiento</body></html>'))

    def test_mensaje_en_lugar_de_datos(self):
        self.comprueba_una_mala(lambda: Respuesta(b'{"status": "El servicio no esta disponible"}'))

    def test_sin_series(self):
        self.comprueba_una_mala(lambda: Respuesta(b'[]'))

    def test_descarga_cortada(self):
        class Cortada(Respuesta):
            def read(self, *_):
                raise http.client.IncompleteRead(b'<html>', 900)
        codigo, inf = self.ejecuta(lambda url: Cortada(), 'serpavi,vt')
        self.assertEqual(codigo, 2)
        self.assertEqual(len(inf['avisos']), 2)

    def test_un_fallo_imprevisto_no_para_las_demas(self):
        def falla(*_):
            raise TypeError('imprevisto')
        codigo, inf = self.ejecuta(self.ine('ninguna', None), 'vt,ine', mock.patch.object(vigila, 'comprueba_vt', falla))
        self.assertEqual(codigo, 3)
        self.assertEqual(len(inf['ine']), len(self.tablas))
        self.assertTrue(any('TypeError: imprevisto' in a for a in inf['avisos']))

    def orden(self, *argumentos):
        return subprocess.run([sys.executable, '-B', os.path.join(REPO, 'herramientas', 'vigila_fuentes.py'), *argumentos], capture_output=True, cwd=self.carpeta).returncode

    def test_si_el_programa_se_cae_no_sale_como_hay_cambios(self):
        with open(os.path.join(self.carpeta, 'ieca_epabra_2025.json'), 'w', encoding='utf-8') as f:
            f.write('{"anio": 20')
        self.assertEqual(self.orden('referencia-ieca', '--crudos', self.carpeta, '--destino', os.path.join(self.carpeta, 'referencia.json')), 3)

    def test_una_orden_mal_escrita_no_sale_como_servidor_sin_respuesta(self):
        self.assertEqual(self.orden('--no-existe'), 3)


class Contornos(unittest.TestCase):
    """H01: el seccionado del INE da a algunos códigos el contorno de la sección vecina."""
    INSUMOS = os.path.join(REPO, 'construir', 'insumos')

    def lee(self, *ruta):
        with open(os.path.join(REPO, *ruta), encoding='utf-8') as f:
            return json.load(f)

    def test_cada_fuente_lleva_la_cartografia_que_le_toca(self):
        import contornos
        for fuente, seccionado, clave in (('adrh', 2016, '2016c'), ('padron', 2013, '2013c'), ('simap', 2021, '2021c'), ('elec', 2019, '2019c'),
                                          ('censo', 2021, 2021), ('alq', 2021, 2021), ('vt', 2011, 2011), ('epabra', 2021, 2021), ('epabra', 2022, '2022f'),
                                          ('adrh', 2023, 2023)):
            self.assertEqual(contornos.cartografia(self.INSUMOS, fuente, seccionado), clave, f'{fuente} {seccionado}')

    def test_la_densidad_no_sale_de_la_superficie_de_la_vecina(self):
        padron = self.lee('datos', 'padron_poblacion.json')['indicadores']['pdden']
        atlas = self.lee('datos', 'den.json')
        for d, c, anio, minimo, maximo in ((atlas, '0410201011', 2020, 200, 400), (atlas, '0410201001', 2020, 1500, 3000), (atlas, '0490201028', 2015, 15000, 25000),
                                           (padron, '0409801001', 2012, 2500, 4000), (padron, '0403801002', 2013, 5, 50), (padron, '0404701001', 2013, 5, 50)):
            valor = d['valores']['seccion'][c][d['anios'].index(anio)][0]
            self.assertTrue(minimo < valor < maximo, f'{c} {anio}: {valor}')

    def comprueba(self, cambia):
        """Errores E18 del comprobador tras estropear algo en una copia de lo que lee."""
        import comprueba_repositorio
        rutas = ('construir/insumos/contornos_corregidos.json', 'construir/insumos/superficies.json', 'datos/manifiesto.json', 'datos/comprobaciones.json',
                 'datos/padron_poblacion.json', 'datos/pob.json')
        J, errores = {r: self.lee(*r.split('/')) for r in rutas}, []
        cambia(J)
        comprueba_repositorio.contornos(J, J['datos/manifiesto.json'], lambda regla, fichero, detalle: errores.append(detalle))
        return errores

    def test_el_comprobador_no_ve_nada_que_revisar(self):
        self.assertEqual(self.comprueba(lambda J: None), [])

    def test_el_comprobador_ve_un_contorno_cambiado(self):
        def cambia(J):
            km2 = J['construir/insumos/superficies.json']['seccion']['2024']
            km2['0410201001'], km2['0410201011'] = km2['0410201011'], km2['0410201001']
        errores = ' '.join(self.comprueba(cambia))
        self.assertIn('0410201001', errores)
        self.assertIn('0410201011', errores)

    def test_el_comprobador_ve_una_fuente_con_el_contorno_que_no_es(self):
        def cambia(J):
            del J['datos/manifiesto.json']['fuentes']['adrh']['casado']['seccion']['2015']['cartografia']
        self.assertTrue(any('adrh 2015' in e for e in self.comprueba(cambia)))

    def test_el_comprobador_ve_que_la_ficha_no_avisa(self):
        def cambia(J):
            del J['datos/manifiesto.json']['geometria']['contornos_corregidos']['secciones']['0410201011']
        self.assertEqual(len(self.comprueba(cambia)), 1)

    def test_la_vigilancia_no_toma_por_anio_una_cartografia_corregida(self):
        m = self.lee('datos', 'manifiesto.json')
        self.assertIn('2021c', m['geometria']['seccion'])
        self.assertEqual(vigila.ultimo_seccionado(m), 2026)


if __name__ == '__main__':
    unittest.main(warnings='ignore')
