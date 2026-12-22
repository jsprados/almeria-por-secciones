"""Índice de Precios de Vivienda en Alquiler (IPVA, INE, operación 432), base 2015 = 100.

Tablas 59058 (provincia), 59060 (municipios de más de 10.000 habitantes) y 59061 (distritos de las capitales),
serie general. Dos indicadores: ipva (índice) e ipvav (variación anual, %). Cada nivel lleva el valor que publica
el INE: un índice encadenado no se agrega sin sus ponderaciones. Antes, scripts/atlas-auditoria4/genera_ipva.py.

Años desde 2015. Los códigos con dato tienen que estar dibujados (municipio_lim2026, distrito_2026); los distritos
de Almería capital no cambian de contorno en los seccionados cargados (datos/cambios_seccionado.json).
"""
import json
import os

TABLAS = {'provincia': ('59058', 'Provincias'), 'municipio': ('59060', 'Municipios'), 'distrito': ('59061', 'Distritos')}
INDICADORES = {'ipva': ('Índice', 'Índice de Precios de Vivienda en Alquiler (general)'),
               'ipvav': ('Variación anual', 'Índice de Precios de Vivienda en Alquiler (general), variación anual')}
FUENTE = 'INE, Índice de Precios de Vivienda en Alquiler (IPVA), base 2015'
SIN_VALOR = [None, 'sin_dato', 'el INE no publica valor de ese año']
MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split()


def registra(man, doc):
    """Fuente «ipva» del manifiesto (en memoria) con los años y la consulta de doc: pie, tablas y casado. Los distritos de
    un año nuevo se dibujan con el último seccionado cargado, como los demás años."""
    F, anios, consulta = man['fuentes']['ipva'], doc['anios'], doc['procedencia']['consulta']
    for t in F['tablas']:
        t.update({'ficheros': list(INDICADORES), 'anios': anios, 'agregado_propio': [], 'consulta': [consulta], 'aportado': []})
    casado = F['casado']['distrito']
    for y in anios:
        casado.setdefault(str(y), dict(casado[max(casado)]))
    y, m, d = map(int, consulta.split('-'))
    F.update({'anios': anios, 'ultimo': anios[-1], 'consulta': [consulta],
              'pie': f'Índice de precios del alquiler: {FUENTE}, tablas 59058, 59060 y 59061, {anios[0]} a {anios[-1]}, '
                     f'consulta del {d} de {MESES[m - 1]} de {y}'})


def construye(raiz, crudos):
    dib = {nv: {f['properties']['c'] for f in json.load(open(os.path.join(raiz, 'geo', n), encoding='utf-8'))['features']}
           for nv, n in (('municipio', 'municipio_lim2026.json'), ('distrito', 'distrito_2026.json'))}
    dib['provincia'] = {'04'}
    crudo = {k: {nv: {} for nv in TABLAS} for k in INDICADORES}
    for nv, (t, variable) in TABLAS.items():
        for x in json.load(open(os.path.join(crudos, f'{t}.json'), encoding='utf-8')):
            md = {m['T3_Variable']: m for m in x['MetaData']}
            # La serie general es la de «Tamaño de la vivienda: Total»; la provincial trae otras por tipo de vivienda.
            if variable not in md or not str(md[variable]['Codigo']).startswith('04') or \
                    md.get('Tamaño de la vivienda', {}).get('Nombre') != 'Total':
                continue
            c = str(md[variable]['Codigo'])
            if c not in dib[nv]:
                raise ValueError(f'IPVA, tabla {t}: el código {c} no está dibujado')
            for k, (tipo, _) in INDICADORES.items():
                if md['Tipo de dato']['Nombre'] == tipo:
                    crudo[k][nv][c] = {o['Anyo']: o['Valor'] for o in x['Data'] if o['Anyo'] >= 2015}
    docs = {}
    for k, (_, nombre) in INDICADORES.items():
        anios = sorted({y for us in crudo[k].values() for pa in us.values() for y in pa})
        if not all(crudo[k].values()):
            raise ValueError(f'IPVA: {k} sin series en algún nivel')
        docs[k] = {'procedencia': {'fuente': FUENTE, 'tabla': ', '.join(t for t, _ in TABLAS.values()), 'indicador': nombre,
                                   'niveles': list(TABLAS), 'anios': anios, 'construido_por': 'construir/todo.py'},
                   'anios': anios,
                   'valores': {nv: {c: [[pa[y], 'dato'] if pa.get(y) is not None else list(SIN_VALOR) for y in anios]
                                    for c, pa in us.items()} for nv, us in crudo[k].items()}}
    return docs
