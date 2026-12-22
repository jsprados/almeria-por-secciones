#!/usr/bin/env python3
"""Baja del INE las consultas a medida del Censo de Población y Viviendas 2021 que carga carga_censo_medida.py, en PC-Axis
(guardado en UTF-8).

Recorre los formularios de https://www.ine.es/Censo2021/Inicio.do en el mismo orden que una persona: ámbito geográfico,
colectivo, columnas y medida, y exportación. Son once consultas en cuatro ámbitos (secciones, distritos, municipios y
provincia de Almería). Baja también, de la API del INE, tres tablas anuales del Censo de Población que dan para la provincia los
mismos recuentos sin redondear, para contrastarlos.

- Van de una en una: con varias sesiones a la vez, el servidor devuelve a una la tabla de otra. Además, antes de guardar una
  respuesta se comprueba que es la que se pidió.
- El INE redondea al azar cada celda a un múltiplo de 3 en cada ejecución, así que repetir una consulta da otras cifras. Las
  ya guardadas no se vuelven a pedir.

Uso: python3 baja_censo_medida.py CARPETA [ámbito …]
"""
import html
import http.cookiejar
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'construir'))
import ine  # noqa: E402

BASE = 'https://www.ine.es/Censo2021/'
PROVINCIA = '[RESIDENCIA].[Todo RESIDENCIA].[Andalucía].[04 Almería]'
FILA = {'seccion': 'N5', 'distrito': 'N4', 'municipio': 'N3', 'provincia': 'N2'}
# colectivo: (número en la web, medida, SUBJECT-AREA y CONTENTS del PC-Axis)
COLECTIVOS = {'personas': ('1', 'SPERSONASSUM', 'Total de Personas', 'Personas'),
              'ocupados': ('4', 'SPERSONASSUM', 'Ocupados de 16 y más años', 'Personas'),
              'viviendas': ('5', 'SVIVIENDASSUM', 'Viviendas familiares', 'Número de viviendas'),
              'hogares': ('6', 'SHOGARESSUM', 'Hogares', 'Número de Hogares')}
# consulta: (colectivo, {variable de la web: su nombre en el PC-Axis})
CONSULTAS = {
    'ecivil': ('personas', {'ESTADO_CIVIL': 'Estado Civil', 'GRAN_GRUPO_EDAD': 'Edad en grandes grupos'}),
    'resid10': ('personas', {'RESI_DANO': 'Relación entre residencia en 2011 y actual'}),
    'resid1': ('personas', {'RESI_UNANO': 'Relación entre residencia en 2020 y actual'}),
    'sup': ('viviendas', {'SUP_VIV': 'Superficie'}),
    'anio': ('viviendas', {'ANO_CONS_GR11': 'Año de construcción (agregado)'}),
    'edif': ('viviendas', {'TIPO_EDIF_VIV': 'Tipo de viviendas según tipo de edificio'}),
    'supocu': ('viviendas', {'SUP_OCU_VIV': 'Superficie por ocupante'}),
    'tamhog': ('hogares', {'TAM_HOG_6': 'Tamaño del hogar'}),
    'estruc': ('hogares', {'ESTRUC_HOG_2': 'Estructura del hogar'}),
    'ltrab': ('ocupados', {'L_TRAB7': 'Lugar de trabajo'}),
    'situ': ('ocupados', {'SITU': 'Situación profesional'}),
}
AMBITOS = list(FILA)
# tablas anuales del Censo de Población (total de los dos sexos en la provincia de Almería)
OFICIALES = {'ecivil': '76288', 'resid1': '79568', 'ltrab': '69968'}
API = 'https://www.ine.es/wstempus/js/ES/DATOS_TABLA/{}?tv=115:5&tv=18:451&tip=AM'


class Sesion:
    """Una visita a la web, con sus cookies."""

    def __init__(self):
        self.abre = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())).open
        self.pide('Inicio.do')
        self.pide('Wizard.do?WIZARD=1&reqCode=pasoSeleccionAccion')

    def pide(self, ruta, campos=None, codificacion='utf-8'):
        datos = campos and urllib.parse.urlencode(campos).encode()
        with self.abre(urllib.request.Request(BASE + ruta, datos, {'User-Agent': ine.AGENTE}), timeout=170) as r:
            return r.read().decode(codificacion)

    def elige(self, ambito):
        """Ámbito geográfico: todas las unidades de la provincia."""
        if ambito in ('seccion', 'distrito'):
            es_seccion = ambito == 'seccion'
            campos = [('reqCode', 'pasoSeleccionGeografia'), ('areaOrigen', 'seccionescensales' if es_seccion else 'distritos'),
                      ('idProvincia', PROVINCIA)]
            self.pide('Wizard.do?WIZARD=5&reqCode=pasoSeleccionGeografia')
            self.pide('Wizard.do', [*campos, ('WIZARD', '5'), ('idMunicipio', '')])
            self.pide('Wizard.do', [*campos, ('WIZARD', '6' if es_seccion else '13'), ('subtipoInfra', 'S' if es_seccion else 'D'),
                                    ('idMunicipio', PROVINCIA + '.Children' * (3 if es_seccion else 2))])
            return
        numero, area = ('4', 'municipios') if ambito == 'municipio' else ('3', 'provincias')
        pagina = self.pide(f'Wizard.do?WIZARD={numero}&reqCode=pasoSeleccionGeografia')
        opciones = [html.unescape(v) for v in re.findall(r'<option value="([^"]*)"', pagina)]
        unidades = [v for v in opciones if v.startswith(PROVINCIA + '.')] if ambito == 'municipio' else [PROVINCIA]
        self.pide('Wizard.do', [('reqCode', 'pasoSeleccionElementosGeografia'), ('WIZARD', numero), ('areaOrigen', area),
                                *(('elementosGeograficosOrigenSeleccionados', u) for u in unidades), ('desglose', 'SI')])

    def tabla(self, ambito, colectivo, variables):
        """PC-Axis de la consulta para todas las unidades del ámbito."""
        numero, medida, *_ = COLECTIVOS[colectivo]
        self.elige(ambito)
        diseno = self.pide(f'Wizard.do?WIZARD={numero}&reqCode=pasoSeleccionColectivo')
        columnas = [re.search(rf'value:"(L_\[{v}\]\.\[[^\]]*\])"', diseno).group(1) for v in variables]
        self.pide('Informe.do', [('reqCode', 'iniciar'), ('jerarquiasSeleccionada', ''), ('WIZARD', '2'), ('pagina4', numero),
                                 ('tipoInforme', 'LIBRE'), ('idFila', f'L_[RESIDENCIA].[DESC_RESIDENCIA_{FILA[ambito]}]'),
                                 *(('idColumna', c) for c in columnas), ('medidas', f'[Measures].[{medida}]')])
        return self.pide('Informe.do?reqCode=pcAxis', [('reqCode', 'pcAxis')], 'latin-1')


def es_la_pedida(px, consulta):
    colectivo, variables = CONSULTAS[consulta]
    *_, area, contenido = COLECTIVOS[colectivo]
    cabecera = {k: re.findall(r'"([^"]*)"', v) for k, v in re.findall(r'^([A-Z-]+)=(.*?);$', px, flags=re.M)}
    return (cabecera.get('SUBJECT-AREA') == [area] and cabecera.get('CONTENTS') == [contenido]
            and [v.strip() for v in cabecera.get('HEADING', [])] == [*variables.values(), 'Unidades de medida'] and 'DATA=' in px)


def fichero(carpeta, consulta, ambito):
    return os.path.join(carpeta, f'{consulta}_{ambito}.px')


def oficial(carpeta, consulta):
    return os.path.join(carpeta, f'oficial_{OFICIALES[consulta]}.json')


def main():
    carpeta, *ambitos = sys.argv[1:]
    os.makedirs(carpeta, exist_ok=True)
    for consulta, tabla in OFICIALES.items():
        if not os.path.exists(oficial(carpeta, consulta)):
            with urllib.request.urlopen(urllib.request.Request(API.format(tabla), headers={'User-Agent': ine.AGENTE}), timeout=170) as r:
                datos = r.read()
            with open(oficial(carpeta, consulta), 'wb') as f:
                f.write(datos)
    for ambito in ambitos or AMBITOS:
        for consulta, (colectivo, variables) in CONSULTAS.items():
            ruta = fichero(carpeta, consulta, ambito)
            if os.path.exists(ruta):
                continue
            for _ in range(3):
                px = Sesion().tabla(ambito, colectivo, variables)
                if es_la_pedida(px, consulta):
                    break
                time.sleep(5)
            else:
                raise SystemExit(f'{consulta}, {ambito}: el INE no devuelve la tabla pedida')
            with open(ruta, 'w', encoding='utf-8', newline='') as f:
                f.write(px)
            print(consulta, ambito, len(px), 'caracteres', flush=True)


if __name__ == '__main__':
    main()
