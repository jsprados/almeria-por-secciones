#!/usr/bin/env python3
"""Primera carga del Padrón continuo (INE) por secciones censales, 2011 a 2022: 29 indicadores en diez paquetes.

Los valores salen de la cadena (construir/padron.py). Aquí se escriben los paquetes, sus entradas en el manifiesto, la fuente
«padron» con su casado y los bloques «padron» y «territorio» de datos/comprobaciones.json, y se rehacen los compendios. Si más
adelante cambia la composición de una zona, los pone al día construir/actualiza.py, que no admite indicadores que no estén ya
en datos/.

Uso: python3 scripts/atlas-auditoria5/carga_padron.py --salida <carpeta de construir/todo.py> [--escribe]
"""
import argparse
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, 'construir'))
import compendios  # noqa: E402
import controles  # noqa: E402
import escritura  # noqa: E402
import manifiesto  # noqa: E402
import padron  # noqa: E402

NOTA_2022 = ('Padrón de 2022 casado con el seccionado de 2023, como el Atlas de 2021: con el de 2022 no casan tres secciones '
             '(0401302003, 0401306023 y 0405902001), que en el dato ya van unidas a una vecina. Con el de 2023: 458 de 459 secciones '
             '(99,78 %) y todos los distritos; sin dato queda 0406603002, nacida en 2023 de 0406603001, y no se calcula la densidad '
             'de 0406603001 ese año.')


def _lee(ruta):
    with open(ruta, encoding='utf-8') as f:
        return json.load(f)


def fuente(entradas, por_anio, p):
    """Fuente «padron» del manifiesto. por_anio: controles de cada año; p: procedencia de uno de los documentos."""
    anios = sorted(map(int, por_anio))
    casado = {nv: {str(y): {'seccionado': x['seccionado'], 'fichero': f'geo/{nv}_{x["seccionado"]}.json',
                            'ratio': x['ratio'] if nv == 'seccion' else 100.0, 'codigos_identicos': nv != 'seccion' or not x['sin_dato']}
                   for y, x in ((y, por_anio[str(y)]) for y in anios)} for nv in ('distrito', 'seccion')}
    return {'fuente': p['fuente'], 'organismo': p['organismo'], 'pagina': p['pagina'].format(anio=anios[-1]), 'anios': anios, 'ultimo': anios[-1],
            'agregado_propio': anios, 'consulta': [p['consulta']], 'aportado': [], 'tablas': manifiesto.tablas(entradas),
            'pie': f'Padrón: {p["fuente"]}, {anios[0]} a {anios[-1]}, consulta del {escritura.fecha(p["consulta"])}; no se encadena con el Censo',
            'cerrada': 'El INE publicó la estadística por última vez con los datos a 1 de enero de 2022; desde 2021 publica el Censo Anual.',
            'casado': casado, 'notas_casado': {'2022': NOTA_2022}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--salida', required=True)
    ap.add_argument('--escribe', action='store_true')
    a = ap.parse_args()
    ruta = lambda k: os.path.join(RAIZ, 'datos', f'{k}.json')
    man, comprobaciones = _lee(ruta('manifiesto')), _lee(ruta('comprobaciones'))
    if 'padron' in man['fuentes']:
        raise SystemExit('datos/ ya lleva el Padrón: esta carga solo se hace una vez')
    paquetes = {pq: _lee(os.path.join(a.salida, 'datos', f'{pq}.json')) for pq in padron.PAQUETES}
    del_padron = _lee(os.path.join(a.salida, 'informe_diferencias.json'))['comprobaciones']['padron']
    distintas = {k: x for k, x in del_padron['contraste_sima'].items() if x['iguales'] != x['comparadas']}
    if distintas:
        raise SystemExit(f'el Padrón del INE no coincide con el que ya está publicado: {distintas}')
    entradas = {k: manifiesto.entrada(k, d, pq) for pq, x in paquetes.items() for k, d in x['indicadores'].items()}
    man['ficheros'].update(entradas)
    man['fuentes']['padron'] = fuente(entradas, del_padron['anios'], paquetes['padron_poblacion']['indicadores']['pdpob']['procedencia'])
    comprobaciones.update(padron=del_padron, territorio=controles.territorio())
    if a.escribe:
        for pq, x in paquetes.items():
            escritura.escribe(ruta(pq), x)
        escritura.escribe(ruta('manifiesto'), man)
        escritura.escribe(ruta('comprobaciones'), comprobaciones)
        compendios.rehace(os.path.join(RAIZ, 'datos'), True)
    print('escrito' if a.escribe else 'sin escribir', len(entradas), man['fuentes']['padron']['pie'])


if __name__ == '__main__':
    main()
