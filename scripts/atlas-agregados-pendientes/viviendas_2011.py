#!/usr/bin/env python3
"""Escribe construir/insumos/viviendas_2011.json: viviendas familiares de cada municipio en el Censo de 2011, el denominador con
el que el INE calcula el porcentaje de viviendas turísticas hasta febrero de 2023 (construir/turisticas.py).

Origen: tabla 9mun04 de los Censos de Población y Viviendas 2011 (INE). Balanegra, segregada de Berja en 2015, no tiene fila:
sus viviendas van en Berja, igual que en las viviendas turísticas de esas ediciones. Por sección, el INE solo las da en su
consulta a medida (https://www.ine.es/censos2011/tablas/Inicio.do), que pide escribir a mano el número de una imagen: no están
cargadas. Los ficheros de indicadores por sección del Censo de 2011 ya no están en su web (consultado el 23-12-2026).

Uso: python3 viviendas_2011.py 9mun04.csv_bdsc REPOSITORIO FECHA_DE_CONSULTA
"""
import csv
import hashlib
import json
import os
import sys

ENLACE = 'https://www.ine.es/jaxi/files/_px/es/csv_bdsc/t20/e244/viviendas/p06/l0/9mun04.csv_bdsc?nocab=1'
FAMILIARES = '2 Total viviendas familiares'


def main():
    ruta, repo, consulta = sys.argv[1:4]
    with open(ruta, encoding='utf-8-sig', newline='') as f:
        filas = {r['Municipios']: int(r['Total'].replace('.', '')) for r in csv.DictReader(f, delimiter=';') if r['Tipo de vivienda'] == FAMILIARES}
    provincia = filas.pop('Total provincial')
    municipios = {nombre[:5]: n for nombre, n in filas.items()}
    with open(os.path.join(repo, 'datos', 'unidades.json'), encoding='utf-8') as f:
        U = json.load(f)['unidades']
    esperados = {c for c, u in U.items() if u['l'] == 'municipio'} - {'04904'}
    # la tabla redondea cada cifra por separado: la suma puede no ser exactamente el total
    if set(municipios) != esperados or abs(sum(municipios.values()) - provincia) > 1:
        raise SystemExit(f'municipios {len(municipios)} de {len(esperados)}; suman {sum(municipios.values())} y el total es {provincia}')
    with open(ruta, 'rb') as f:
        huella = hashlib.sha256(f.read()).hexdigest()
    doc = {'procedencia': {'fuente': 'INE, Censos de Población y Viviendas 2011, viviendas familiares por municipio', 'tabla': '9mun04', 'enlace': ENLACE,
                           'consulta': consulta, 'unidad': 'viviendas', 'sha256_origen': huella,
                           'nota': 'Balanegra (04904) se segregó de Berja en 2015: sus viviendas van en Berja (04029).',
                           'script': 'scripts/atlas-agregados-pendientes/viviendas_2011.py'},
           'anio': 2011, 'provincia': provincia, 'municipio': dict(sorted(municipios.items()))}
    with open(os.path.join(repo, 'construir', 'insumos', 'viviendas_2011.json'), 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    print(f'{len(municipios)} municipios, {sum(municipios.values())} viviendas; total provincial {provincia}')


if __name__ == '__main__':
    main()
