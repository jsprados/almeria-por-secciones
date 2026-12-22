#!/usr/bin/env python3
"""Pasa a la cadena los indicadores del IECA ya publicados: los 15 de EPABRA y los 104 de nacionalidad por país (SIMA).

Rehace todos los años con construir/ieca.py desde las consultas descargadas de nuevo y no escribe nada si cambia algún
valor, estado o motivo. La única corrección admitida son las notas de los topes que repetían el valor con el residuo de la
coma flotante, «65.5059999999999» por 65.506. Después:
- quita de los 104 ficheros de SIMA el año 2026, que el IECA no publica todavía y estaba vacío en todas las unidades, y las
  direcciones y huellas de las 60 peticiones, repetidas en cada fichero (11,5 MB en total): están una sola vez en
  herramientas/vigilancia/referencia.json;
- explica en la procedencia de EPABRA de dónde salen los topes: de las consultas de toda Andalucía;
- guarda en datos/comprobaciones.json los controles de cada año, que la cadena irá completando;
- pone como fecha de consulta la de esta descarga, que es la de las huellas.

Uso: python3 scripts/atlas-auditoria5/carga_ieca.py --crudos <carpeta con ieca_epabra_<año>.json e ieca_sima_<año>.json> [--escribe]
"""
import argparse
import datetime
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, 'construir'))
import agregados  # noqa: E402
import altas  # noqa: E402
import compara  # noqa: E402
import escritura  # noqa: E402
import ieca  # noqa: E402
import manifiesto  # noqa: E402

TOPES = ('El IECA sustituye por los percentiles 0,5 y 99,5 de Andalucía los valores que quedan por debajo o por encima y no los marca. '
         'Se reconocen con las consultas de cada año de todas las secciones andaluzas: un extremo compartido por 15 o más es un tope, y las '
         'secciones de Almería con ese valor son cota inferior (el real es igual o menor) o cota superior (igual o mayor); un extremo de menos '
         'de 15 secciones, o el 0 natural del indicador, es un dato exacto. El IECA no sustituye los ceros: si el mínimo es 0 y lo comparten '
         'menos de 15 secciones, la cota inferior es el menor valor positivo cuando lo comparten 15 o más.')
HUELLAS = 'herramientas/vigilancia/referencia.json, por número de consulta'


def _lee(k):
    with open(os.path.join(RAIZ, 'datos', k + '.json'), encoding='utf-8') as f:
        return json.load(f)


def limpia_notas(doc):
    """Pone en las notas de los topes el mismo número que en el valor. Devuelve cuántas cambian."""
    n = 0
    for f in (f for nivel in doc['valores'].values() for fila in nivel.values() for f in fila):
        m = re.search(r'percentil 9?[09],5 de Andalucía \(([-\d.]+)\)', f[2]) if len(f) > 2 and isinstance(f[2], str) else None
        if m and m.group(1) != str(f[0]) and round(float(m.group(1)), 6) == round(f[0], 6):
            f[2] = f[2].replace(m.group(1), str(f[0]))
            n += 1
    return n


def quita_anios_vacios(doc):
    """Los años finales sin ningún valor fuera del documento."""
    while all(fila[-1][0] is None for nivel in doc['valores'].values() for fila in nivel.values()):
        doc['anios'] = doc['anios'][:-1]
        for nivel in doc['valores'].values():
            for fila in nivel.values():
                fila.pop()
    doc['procedencia']['anios'] = doc['anios']


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--crudos', required=True)
    ap.add_argument('--escribe', action='store_true')
    a = ap.parse_args()
    man, comprobaciones = _lee('manifiesto'), _lee('comprobaciones')
    T = agregados.Territorio(RAIZ, os.path.join(RAIZ, 'construir', 'insumos'), altas.casados(man, 'censo'))
    escrito = {}
    for fuente in ieca.NODO:
        casado = altas.casados(man, fuente)
        fechas = sorted({datetime.date.fromtimestamp(os.path.getmtime(os.path.join(a.crudos, ieca.fichero(fuente, y)))).isoformat() for y in casado})
        man['fuentes'][fuente]['consulta'] = []
        ieca.registra(man, fuente, fechas, {})
        docs, _, pendientes, control = (
            ieca.construye_epabra(RAIZ, a.crudos, sorted(casado), casado, altas.dibujados(RAIZ)) if fuente == 'epabra'
            else ieca.construye_sima(RAIZ, a.crudos, sorted(casado), casado, T, _lee('cpob'), _lee('perfil')))
        publicados = {k: _lee(k) for k in docs}
        notas = sum(limpia_notas(d) for d in publicados.values())
        inf = compara.compara(docs, publicados)
        print(f'{fuente}: {len(docs)} indicadores, {min(casado)} a {max(casado)}, {inf["celdas_iguales"]} de {inf["celdas_comparadas"]} celdas '
              f'iguales, {inf["diferencias"]} diferencias, {len(pendientes)} pendientes; {notas} notas de topes sin residuo decimal')
        if inf['diferencias'] or pendientes:
            print(json.dumps(inf['tipos'], ensure_ascii=False)[:3000], pendientes)
            return 1
        comprobaciones[fuente] = control
        for k, d in docs.items():
            p = d['procedencia']
            p.pop('sha256_crudos', None)
            p.pop('anio_2026', None)
            if p.get('definicion_literal', '') is None:
                del p['definicion_literal'], p['definicion_fuente']
            p.update(huellas_sha256=HUELLAS, consulta=fechas[-1])
            if fuente == 'epabra':
                p['topes'] = TOPES
            else:
                quita_anios_vacios(d)
            escrito[k] = d
            e = manifiesto.entrada(k, d)
            man['ficheros'][k].update({c: e[c] for c in ('anios', 'agregado_propio', 'tabla', 'consulta')})
            man['ficheros'][k].pop('periodos_sin_valor', None)
            if 'periodos_sin_valor' in e:
                man['ficheros'][k]['periodos_sin_valor'] = e['periodos_sin_valor']
    escrito.update({'manifiesto': man, 'comprobaciones': comprobaciones})
    antes = sum(os.path.getsize(os.path.join(RAIZ, 'datos', k + '.json')) for k in escrito)
    print(f'{len(escrito)} ficheros, {antes / 1e6:.1f} MB antes')
    if a.escribe:
        for k, d in escrito.items():
            escritura.escribe(os.path.join(RAIZ, 'datos', k + '.json'), d)
        print(f'{sum(os.path.getsize(os.path.join(RAIZ, "datos", k + ".json")) for k in escrito) / 1e6:.1f} MB después')
    return 0


if __name__ == '__main__':
    sys.exit(main())
