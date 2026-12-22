#!/usr/bin/env python3
"""Nacionalidad por país del Padrón por secciones censales (IECA, SIMA): de 2016-2020 a 2011-2020.

Añade a pp<país> y a ppob los cinco años anteriores. Son las consultas «Población por país de nacionalidad y sexo» de «Cifras de
población (Padrón)» del índice de SIMA, una por año. La serie está cerrada: desde 2021 SIMA explota el Censo Anual, que es
otra fuente. No escribe nada si en algún año
- las secciones no casan una a una con las dibujadas;
- los países no suman el total de una sección, o su población o la de nacionalidad española no son las que publica el INE en el
  Padrón continuo (construir/insumos/padron.json);
- cambia algún valor ya publicado.
Los demás niveles los suma construir/ambitos.py.

Uso: python3 scripts/atlas-auditoria5/carga_nacionalidad_padron.py --crudos <carpeta> [--descargar] [--escribe]
"""
import argparse
import datetime
import json
import os
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, 'construir'))
import agregados  # noqa: E402
import altas  # noqa: E402
import ambitos  # noqa: E402
import compara  # noqa: E402
import escritura  # noqa: E402
import ieca  # noqa: E402
import manifiesto  # noqa: E402
import padron  # noqa: E402

INSUMOS = os.path.join(RAIZ, 'construir', 'insumos')
CONSULTAS = {2011: 37717, 2012: 37689, 2013: 37680, 2014: 37672, 2015: 37651, 2016: 37512, 2017: 37475, 2018: 37446, 2019: 39494,
             2020: 51311}


def _lee(k):
    with open(os.path.join(RAIZ, 'datos', k + '.json'), encoding='utf-8') as f:
        return json.load(f)


def descarga(crudos):
    os.makedirs(crudos, exist_ok=True)
    for anio, numero in CONSULTAS.items():
        ruta = os.path.join(crudos, ieca.fichero('simap', anio))
        if os.path.exists(ruta):
            continue
        t = time.monotonic()
        partes = ieca.pide_consultas([numero])
        with open(ruta, 'w', encoding='utf-8') as f:
            json.dump({'fuente': 'simap', 'anio': anio, 'consultas': partes}, f, ensure_ascii=False)
        print(f'{anio}, consulta {numero}: {os.path.getsize(ruta)} B en {time.monotonic() - t:.0f} s', flush=True)


def recuentos(crudos):
    """({año: {sección: {nacionalidad: personas}}}, {año: unión con las secciones dibujadas})."""
    dibujados, (del_ine, _) = altas.dibujados(RAIZ), padron.lee(INSUMOS)
    n, uniones = {}, {}
    for anio in CONSULTAS:
        with open(os.path.join(crudos, ieca.fichero('simap', anio)), encoding='utf-8') as f:
            n[anio], paises = ieca.personas(json.load(f))
        poblacion = {}
        for s, r in del_ine[anio].items():
            total = r['hombres'] + r['mujeres']
            poblacion[s] = total, total - sum(r['nac_' + x] for x in ('europa', 'africa', 'america', 'asia', 'resto'))
        uniones[anio] = ieca.une(n[anio], dibujados[anio], anio)
        motivo = ieca.no_casa(uniones[anio]) or ieca.controla(n[anio], paises, poblacion)
        if motivo:
            raise ValueError(f'{anio}: {motivo}')
    return n, uniones


def documentos(n):
    """pp<país> y ppob de 2011 a 2020 en los catorce niveles."""
    anios, paises = list(CONSULTAS), ambitos.paises(RAIZ)
    secciones = sorted({s for ss in n.values() for s in ss})
    docs = {k: _lee(k) for k in ['ppob'] + [f'pp{p}' for p in paises]}
    for k, d in docs.items():
        unidades = {nv: list(vv) for nv, vv in d['valores'].items()}
        unidades.update(seccion=secciones, distrito=sorted({s[:7] for s in secciones}))
        d['anios'] = anios
        d['valores'] = {nv: {c: [[None, 'sin_dato'] for _ in anios] for c in cc} for nv, cc in unidades.items()}
        for i, y in enumerate(anios):
            for s, x in n[y].items():
                total, grupo = x[ieca.TOTAL], x.get(k[2:], 0)
                d['valores']['seccion'][s][i] = ([total, 'dato'] if k == 'ppob' else [round(100 * grupo / total, 2), 'dato', grupo] if total
                                                 else list(ambitos.SIN_POBLACION))
    T = agregados.Territorio(RAIZ, INSUMOS, {y: y for y in anios})
    for k, V in ambitos.nacionalidades_padron(docs.__getitem__, paises, T).items():
        docs[k]['procedencia'], docs[k]['valores'] = ambitos.procedencia(k, docs[k], V), V
        docs[k]['procedencia'].update(anios=anios, consultas_badea={str(y): c for y, c in CONSULTAS.items()},
                                      consulta=datetime.date.today().isoformat(),
                                      huellas_sha256='herramientas/vigilancia/referencia.json, por número de consulta',
                                      otra_fuente='Fuente aparte: el Padrón no se encadena con el Censo Anual, de 2021 en adelante, ni se compara con él.')
    return docs


def aviso_censo(paises):
    """Los documentos del Censo (SIMA), que nombran los años del Padrón en su procedencia."""
    docs = {f'{t}{p}': _lee(f'{t}{p}') for p in paises for t in ('np', 'nd', 'ni', 'nq')}
    for d in docs.values():
        d['procedencia']['otra_fuente'] = ('No se compara ni se encadena con el Censo del INE del Atlas ni con el Padrón, de '
                                           f'{min(CONSULTAS)} a {max(CONSULTAS)}.')
    return docs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--crudos', required=True)
    ap.add_argument('--descargar', action='store_true')
    ap.add_argument('--escribe', action='store_true')
    a = ap.parse_args()
    if a.descargar:
        descarga(a.crudos)
    n, uniones = recuentos(a.crudos)
    docs, publicados = documentos(n), {}
    for k, d in docs.items():  # lo publicado, con la forma del documento nuevo: solo cambian los años
        publicados[k] = {**_lee(k)}
        publicados[k]['valores'] = {nv: {c: vv.get(c) or [[None, 'sin_dato']] * len(publicados[k]['anios']) for c in d['valores'][nv]}
                                    for nv, vv in publicados[k]['valores'].items()}
    inf = compara.compara(docs, publicados)
    otras = {t: v for t, v in inf['tipos'].items() if not t.endswith('años distintos')}
    print(f'{len(docs)} indicadores; {inf["celdas_iguales"]} de {inf["celdas_comparadas"]} celdas de los años publicados, iguales')
    for y, u in uniones.items():
        print(y, f'{u["seccion"]["casadas"]} de {u["seccion"]["en_geometria"]} secciones,', sum(x[ieca.TOTAL] for x in n[y].values()), 'personas')
    if otras:
        print(json.dumps(otras, ensure_ascii=False)[:3000], {k: v for k, v in list(inf['ejemplos'].items())[:5]})
        return 1
    man, comprobaciones = _lee('manifiesto'), _lee('comprobaciones')
    F = man['fuentes']['simap']
    hoy = docs['ppob']['procedencia']['consulta']
    F.update(anios=list(CONSULTAS), consultas={str(y): c for y, c in CONSULTAS.items()}, consulta=[hoy],
             pie=f'Nacionalidad por país, Padrón: IECA, SIMA, explotación del Padrón municipal, {min(CONSULTAS)} a {max(CONSULTAS)} (CC BY 4.0), '
                 f'consulta BADEA del {escritura.fecha(hoy)}; no se encadena con el Censo')
    F['casado'] = {nv: {} for nv in F['casado']}
    altas.registra(man, {'simap': uniones})
    for k, d in docs.items():
        man['ficheros'][k].update(anios=d['anios'], consulta=hoy, tabla=manifiesto.tabla(d['procedencia']), agregado_propio=[
            y for i, y in enumerate(d['anios']) if any(f[i][1] == 'dato' for nv in agregados.PROPIOS for f in d['valores'].get(nv, {}).values())])
        psv = manifiesto.periodos_sin_valor(d)
        if psv:
            man['ficheros'][k]['periodos_sin_valor'] = psv
    F['agregado_propio'] = sorted({y for k in docs for y in man['ficheros'][k]['agregado_propio']})
    comprobaciones['simap'] = {str(y): {'secciones': len(x), 'personas': sum(v[ieca.TOTAL] for v in x.values()), 'paises_suman_el_total': len(x)}
                               for y, x in n.items()}
    if a.escribe:
        escrito = {**docs, **aviso_censo(ambitos.paises(RAIZ)), 'manifiesto': man, 'comprobaciones': comprobaciones}
        for k, d in escrito.items():
            escritura.escribe(os.path.join(RAIZ, 'datos', k + '.json'), d)
        print(f'escritos {len(escrito)} ficheros en datos/')
    return 0


if __name__ == '__main__':
    sys.exit(main())
