"""Recuentos por sección de la consulta a medida de viviendas del Censo 2021 que publica el atlas (la primera de las cinco
archivadas), para que construir/ambitos.py pueda sumar los ámbitos propios.

El INE redondea al azar cada ejecución de la consulta, así que no se puede volver a descargar la misma: por eso se guardan
aquí los cuatro recuentos de cada sección que usan los indicadores. Las consultas completas no están en el repositorio.

Uso: python3 -I vivienda_2021.py censo2021_tenencia_seccion_5consultas.json SALIDA
"""
import hashlib
import json
import sys

origen, salida = sys.argv[1:3]
with open(origen, 'rb') as f:
    crudo = f.read()
consulta = json.loads(crudo)['consultas'][0]  # columnas: total, no principal, propiedad, alquiler, otro régimen, no consta
doc = {
    'procedencia': {
        'fuente': 'INE, Censos de Población y Viviendas 2021, consulta de tablas a medida (viviendas familiares por régimen de tenencia)',
        'enlace': 'https://www.ine.es/Censo2021/Inicio.do', 'consulta': '2026-12-18', 'unidad': 'viviendas',
        'sha256_origen': hashlib.sha256(crudo).hexdigest(),
        'nota': 'Recuentos por sección de la consulta archivada que publica datos/censo_viv21.json. El INE redondea al azar cada celda a un '
                'múltiplo de 3 en cada ejecución: repetir la consulta da otras cifras. «No consta» (alojamientos) no entra.',
        'script': 'scripts/atlas-auditoria5/vivienda_2021.py'},
    'anio': 2021, 'columnas': ['no_principal', 'propiedad', 'alquiler', 'otro'],
    'seccion': {c: fila[1:5] for c, fila in sorted(consulta.items()) if c != 'T'}}
with open(salida, 'w', encoding='utf-8', newline='') as f:
    f.write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
print(len(doc['seccion']), 'secciones')
