#!/usr/bin/env python3
"""Entradas del manifiesto (datos/manifiesto.json) de los ficheros que genera la cadena.

Sustituye al scripts/manifiesto.py que generó el primer manifiesto y que no se conservó. Reconstruye las entradas
de las fuentes «adrh», «censo», «ipva», «alq», «vt», «padron», «epabra» y «sima»; el resto del manifiesto (geometría, periodos,
otras fuentes) se copia del manifiesto de partida.

Reglas de cada entrada, comprobadas contra el manifiesto de main:
- agregado_propio: años en que algún ámbito propio tiene valor, sea dato o cota;
- periodos_sin_valor: por nivel, años sin ningún valor, salvo que todas las
  celdas del nivel en ese año sean «no_procede» (ausencia estructural); en las
  fuentes por ediciones (viviendas turísticas), las ediciones sin ningún valor
  en un nivel que sí lo tiene en otras;
- tabla_provincia: tabla nacional del Atlas de la que sale la provincia;
- paquete: fichero cruce_* que contiene el indicador.

Uso: python3 construir/manifiesto.py --generados SALIDA/datos --base datos/manifiesto.json
                                     [--registro REGISTRO.json] [--escribe SALIDA/datos/manifiesto.json]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compara  # noqa: E402

PROPIOS = ['comarca', 'provincia', 'arciprestazgo', 'areass', 'zonass', 'zonacap', 'pjud', 'dsalud', 'zbs', 'barrio', 'eracis']
# Niveles que publica cada fuente además de sección y municipio: no cuentan como agregado propio.
PUBLICADOS = {'adrh': (), 'censo': ('provincia',), 'ipva': ('provincia',), 'alq': ('provincia',), 'vt': ('provincia',),
              'padron': ('provincia',), 'epabra': (), 'sima': ()}
FUENTES = (('INE, Atlas de distribución de renta', 'adrh'), ('INE, Censo Anual de Población', 'censo'),
           ('INE, Índice de Precios de Vivienda en Alquiler', 'ipva'),
           ('Ministerio de Vivienda y Agenda Urbana, Sistema Estatal de Referencia', 'alq'),
           ('INE, estadística experimental «Medición del número de viviendas turísticas', 'vt'),
           ('INE, Estadística del Padrón continuo', 'padron'), ('IECA, EPABRA', 'epabra'),
           ('IECA, Sistema de Información Multiterritorial de Andalucía (SIMA), explotación del Censo Anual', 'sima'))
ESTRUCTURALES = ('tabla', 'agregado_propio', 'anios', 'ultimo', 'periodos', 'corte', 'tabla_provincia', 'paquete', 'periodos_sin_valor')


def fuente_de(d):
    """Identificador de la fuente en el manifiesto, por el texto de la procedencia; None si no es de la cadena."""
    texto = str(d.get('procedencia', {}).get('fuente', ''))
    return next((f for inicio, f in FUENTES if texto.startswith(inicio)), None)


def periodos_sin_valor(d):
    """{nivel: años o ediciones sin ningún valor que la página no debe ofrecer}."""
    psv, ids = {}, compara.periodos(d)
    for nv, u in d['valores'].items():
        ys = [str(y) for i, y in enumerate(ids) if u and all(r[i][0] is None for r in u.values())
              and (d.get('periodos') or not all(r[i][1] == 'no_procede' for r in u.values()))]
        if ys and not (d.get('periodos') and len(ys) == len(ids)):
            psv[nv] = ys
    return psv


def tabla(p):
    """Tablas de origen de una procedencia; en el IECA, el número de la consulta de cada año."""
    return p.get('tabla') or ', '.join(str(v['consulta'] if isinstance(v, dict) else v) for _, v in sorted(p['consultas_badea'].items()))


def entrada(k, d, paquete=None):
    p = d['procedencia']
    an = d['anios']
    fuente = fuente_de(d)
    pp = p.get('provincia_publicada') or {}
    propios = [nv for nv in PROPIOS if nv in d['valores'] and nv not in PUBLICADOS[fuente] and not (nv == 'provincia' and pp)]
    e = {'fuente': fuente, 'consulta': p.get('consulta'), 'tabla': tabla(p),
         'agregado_propio': [y for i, y in enumerate(an)
                             if any(r[i][0] is not None for nv in propios for r in d['valores'][nv].values())],
         'anios': an, 'aportado': None}
    if d.get('periodos'):
        e['periodos'] = d['periodos']
    elif 'consultas_badea' not in p:
        e['ultimo'] = an[-1]
    if p.get('corte'):
        e['corte'] = p['corte']
    if pp:
        e['tabla_provincia'] = pp['tabla']
        e['consulta_provincia'] = pp.get('consulta')
    if paquete:
        e['paquete'] = paquete
    psv = periodos_sin_valor(d)
    if psv:
        e['periodos_sin_valor'] = psv
    return e


def entradas(carpeta):
    out = {}
    for f in sorted(os.listdir(carpeta)):
        if not f.endswith('.json') or f == 'manifiesto.json':
            continue
        d = json.load(open(os.path.join(carpeta, f), encoding='utf-8'))
        if 'indicadores' in d:
            for k, x in d['indicadores'].items():
                out[k] = entrada(k, x, f[:-5])
        elif 'valores' in d and fuente_de(d):
            out[f[:-5]] = entrada(f[:-5], d)
    return out


def tablas(ent):
    T = {}
    for k, e in sorted(ent.items()):
        for t in e['tabla'].split(', '):
            x = T.setdefault(t, {'tabla': t, 'ficheros': [], 'anios': set(), 'agregado_propio': set(), 'consulta': set(), 'aportado': []})
            x['ficheros'].append(k)
            x['anios'] |= set(e['anios'])
            x['agregado_propio'] |= set(e['agregado_propio'])
            if e.get('consulta'):
                x['consulta'].add(e['consulta'])
    return [{**x, 'anios': sorted(x['anios']), 'agregado_propio': sorted(x['agregado_propio']), 'consulta': sorted(x['consulta'])}
            for _, x in sorted(T.items())]


def compara_con(ent, base):
    """Diferencias en los campos estructurales (las fechas cambian con cada descarga)."""
    dif = {}
    for k, e in ent.items():
        b = base['ficheros'].get(k)
        if b is None:
            dif[k] = 'ausente en el manifiesto de partida'
            continue
        b = {**b, 'tabla': (b.get('tabla') or '').replace(' y ', ', ')}
        d = {c: {'generado': e.get(c), 'main': b.get(c)} for c in ESTRUCTURALES if e.get(c) != b.get(c)}
        if d:
            dif[k] = d
    return dif


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--generados', required=True)
    ap.add_argument('--base', required=True)
    ap.add_argument('--escribe')
    a = ap.parse_args()
    base = json.load(open(a.base, encoding='utf-8'))
    ent = entradas(a.generados)
    dif = compara_con(ent, base)
    print(json.dumps({'entradas': len(ent), 'con_diferencias': len(dif), 'diferencias': dif}, ensure_ascii=False, indent=1))
    if a.escribe:
        m = json.loads(json.dumps(base))
        m['generado_por'] = 'construir/manifiesto.py'
        m['ficheros'].update(ent)
        m['fuentes']['adrh']['tablas'] = tablas({k: e for k, e in m['ficheros'].items() if e.get('fuente') == 'adrh'})
        with open(a.escribe, 'w', encoding='utf-8', newline='') as f:
            f.write(json.dumps(m, ensure_ascii=False, separators=(',', ':')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
