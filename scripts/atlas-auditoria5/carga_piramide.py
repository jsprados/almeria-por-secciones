#!/usr/bin/env python3
"""Pirámide de población y nacionalidades del Padrón continuo (INE), de 2011 a 2020: datos/perfil_padron.json.

El bloque Población dibuja la pirámide de la unidad con datos/perfil.json, del Censo Anual, que empieza en 2021. Este programa
escribe los años anteriores con la misma forma, desde las tablas 0401 (sexo y edad) y 0403 (nacionalidad) del Padrón por
secciones. Los recuentos de sección se cargan una sola vez, porque la serie terminó; los demás niveles los suma
construir/ambitos.py, que los rehace si cambia la composición de un barrio o de una zona.

Se para si algo no cuadra: las secciones y su población tienen que ser las de pdpob; los grupos de edad y las nacionalidades,
sumar el total de la sección; y cada grupo de edad de cada sexo y cada nacionalidad, sumados por municipios, ser los que publica
el INE en las tablas municipales 33645 y 33658.

Uso: python3 carga_piramide.py CARPETA [--escribe]
CARPETA: la de padron_recuentos.py, con padron_<año>_0401.csv, padron_<año>_0403.csv, 33645.csv y 33658.csv.
"""
import argparse
import collections
import json
import os

import padron_recuentos as pr  # deja construir/ en la ruta de módulos
import agregados as ag
import altas
import ambitos
import padron
from censo_seccion import EDADES

ANIOS = list(range(2011, 2021))  # desde 2021, el perfil es el del Censo Anual
TABLAS = {'nacionalidades': '0403', 'piramide': '0401'}
# continente: (categorías que lo suman, países que publica por separado)
CONTINENTES = {
    'Europa': (['Total Unión Europea', 'Total Resto de Europa'],
               ['Alemania', 'Bulgaria', 'Francia', 'Italia', 'Polonia', 'Portugal', 'Reino Unido', 'Rumanía', 'Rusia', 'Ucrania']),
    'África': (['Total África'], ['Argelia', 'Marruecos', 'Nigeria', 'Senegal']),
    'América': (['Total América'], ['Argentina', 'Bolivia', 'Brasil', 'Chile', 'Colombia', 'Cuba', 'Ecuador', 'Paraguay', 'Perú',
                                    'República Dominicana', 'Uruguay', 'Venezuela']),
    'Asia': (['Total Asia'], ['China', 'Pakistán']),
}
OCEANIA = 'Oceanía y apátridas'
NACIONALIDADES = sorted([p for _, pp in CONTINENTES.values() for p in pp] + [f'Otros países de {c}' for c in CONTINENTES] + [OCEANIA])
# continente en la tabla municipal 33658
MUNICIPAL = {'Europa': 'Europa (sin España)', 'África': 'De Africa', 'América': 'De América', 'Asia': 'De Asia'}


def nacionalidades(r, de=lambda c: CONTINENTES[c][0], oceania='Oceanía y Apátridas'):
    """Recuentos en el orden de NACIONALIDADES. r: {categoría: personas}; de(continente): categorías que dan su total."""
    n = {OCEANIA: r[oceania]}
    for c, (_, pp) in CONTINENTES.items():
        n.update({p: r[p] for p in pp})
        n[f'Otros países de {c}'] = sum(r[k] for k in de(c)) - sum(r[p] for p in pp)
    return [n[k] for k in NACIONALIDADES]


def perfil(edad, nac, c):
    """Perfil de la sección c, con la forma de datos/perfil.json. edad y nac: padron_recuentos.lee() de las dos tablas."""
    grupos = pr.SUMAN['0401'][1]
    x = {'p': [[edad[s, c][g] for g in grupos] for s in 'HM'], 'n': nacionalidades(nac['T', c]),
         't': edad['T', c]['Total'], 'e': nac['T', c]['Total Extranjeros']}
    if sum(map(sum, x['p'])) != x['t'] or sum(x['n']) != x['e'] or min(x['n']) < 0 or nac['T', c]['Españoles'] + x['e'] != x['t']:
        raise ValueError(f'{c}: la edad o la nacionalidad no suman el total')
    return x


def contrasta_municipios(u, municipales):
    """Número de recuentos municipales iguales a los del INE; se para con el primero distinto. municipales: {tabla: lee_municipal()}."""
    edad, nac, comparados = municipales['33645'], municipales['33658'], 0
    categorias = {k for *_, k in nac}
    for y in ANIOS:
        sumas = collections.defaultdict(list)
        for c, pp in u.items():
            if str(y) in pp:
                sumas['04'].append(pp[str(y)])
                sumas[c[:5]].append(pp[str(y)])
        for m, xx in sumas.items():
            r = {k: nac.get(('T', m, y, k), 0) for k in categorias}
            for que, suma, publicado in (
                    ('hombres por edad', [sum(v) for v in zip(*(x['p'][0] for x in xx))], [edad['H', m, y, g] for g in EDADES]),
                    ('mujeres por edad', [sum(v) for v in zip(*(x['p'][1] for x in xx))], [edad['M', m, y, g] for g in EDADES]),
                    ('nacionalidades', [sum(v) for v in zip(*(x['n'] for x in xx))], nacionalidades(r, lambda c: [MUNICIPAL[c]]))):
                if suma != publicado:
                    raise ValueError(f'{y}, {m}, {que}: las secciones suman {suma} y el INE da {publicado}')
                comparados += len(suma)
    return comparados


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('carpeta')
    ap.add_argument('--escribe', action='store_true')
    a = ap.parse_args()
    en = lambda n: os.path.join(a.carpeta, n)
    datos = lambda k: os.path.join(pr.REPO, 'datos', f'{k}.json')
    with open(datos('manifiesto'), encoding='utf-8') as f:
        man = json.load(f)
    with open(datos('padron_poblacion'), encoding='utf-8') as f:
        pdpob = json.load(f)['indicadores']['pdpob']
    origen = padron.lee(os.path.join(pr.REPO, 'construir', 'insumos'))[1]

    u, huellas = collections.defaultdict(dict), {}
    for y in ANIOS:
        edad, nac = (pr.lee(en(pr.fichero(y, t))) for t in ('0401', '0403'))
        huellas[y] = {t: pr.ine.sha256(en(pr.fichero(y, t))) for t in ('0401', '0403')}
        if huellas[y] != {t: origen['sha256_crudos'][str(y)][t] for t in huellas[y]}:
            raise SystemExit(f'{y}: las tablas no son las que se cargaron en construir/insumos/padron.json')
        i = pdpob['anios'].index(y)
        poblacion = {c: fila[i][0] for c, fila in pdpob['valores']['seccion'].items() if fila[i][1] == 'dato'}
        for _, c in edad:
            if c != '04' and str(y) not in u[c]:
                u[c][str(y)] = perfil(edad, nac, c)
        if {c: pp[str(y)]['t'] for c, pp in u.items() if str(y) in pp} != poblacion:
            raise SystemExit(f'{y}: las secciones o su población no son las de pdpob')
    comparados = contrasta_municipios(u, {t: pr.lee_municipal(en(f'{t}.csv')) for t in ('33645', '33658')})
    print(f'{sum(map(len, u.values()))} perfiles de sección; {comparados} recuentos municipales iguales a los del INE')

    doc = {'procedencia': {
        'fuente': padron.FUENTE, 'organismo': 'Instituto Nacional de Estadística', 'tabla': '0401 y 0403',
        'indicador': 'Perfil de la unidad: población por sexo y grupos quinquenales de edad y por nacionalidad', 'unidad': 'personas',
        'niveles': ambitos.NIVELES, 'anios': ANIOS, 'referencia': '1 de enero de cada año', 'consulta': origen['consulta'],
        'tablas': {'piramide': '0401 (sexo y grupos quinquenales de edad)', 'nacionalidades': '0403 (sexo y principales nacionalidades)'},
        'pagina': origen['pagina'], 'fichero_origen': origen['enlace'], 'sha256_crudos': huellas,
        'derivado': '«Otros países» de cada continente: su total menos los países que la tabla da por separado.',
        'agregados': 'Suma de los recuentos de las secciones de cada unidad en el seccionado del año. ' + ambitos.PERTENENCIA,
        'control': {'tablas_municipales': ['33645', '33658'], 'comparados': comparados},
        'construido_por': 'scripts/atlas-auditoria5/carga_piramide.py; los niveles por encima de la sección, construir/ambitos.py'},
        'grupos': EDADES, 'nacionalidades': NACIONALIDADES, 'anios': ANIOS, 'u': u}
    T = ag.Territorio(pr.REPO, os.path.join(pr.REPO, 'construir', 'insumos'), altas.casados(man, 'padron'))
    doc['u'] = ambitos.perfil_padron(T, pdpob, doc)
    print(f'{len(doc["u"])} unidades con perfil')
    man['ficheros']['perfil_padron'] = {'fuente': 'padron', 'consulta': origen['consulta'], 'tablas': TABLAS, 'anios': ANIOS,
                                        'ultimo': ANIOS[-1], 'aportado': None}
    if a.escribe:
        for k, d in (('perfil_padron', doc), ('manifiesto', man)):
            with open(datos(k), 'w', encoding='utf-8', newline='') as f:
                f.write(json.dumps(d, ensure_ascii=False, separators=(',', ':')))


if __name__ == '__main__':
    main()
