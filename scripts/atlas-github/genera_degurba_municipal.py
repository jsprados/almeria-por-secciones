#!/usr/bin/env python3
"""Grado de urbanización oficial del IECA por municipio y provincia (14-12-2026).

Uso: python3 scripts/atlas-github/genera_degurba_municipal.py <carpeta_consultas> [<LAU_shp_sin_extension>] [raíz]

<carpeta_consultas> tiene las respuestas JSON del API de BADEA (IECA), guardadas el 14-12-2026:
  ieca_consulta_6803_2026-12-14.json   grado de urbanización de los municipios, nivel 1, 2002 y 2024
  ieca_consulta_83338_2026-12-14.json  grado de urbanización a nivel 2 por municipio, 2024
  ieca_consulta_19824_2026-12-14.json  % de población por tipología de celda, por municipio, 2024
  ieca_consulta_19825_2026-12-14.json  % de población por tipología de celda, por provincia, 2024
  (https://www.juntadeandalucia.es/institutodeestadisticaycartografia/intranet/admin/rest/v1.0/consulta/<id>)
<LAU_shp>: Eurostat GISCO, ES_LAU_DEGURBA_2024 (aportado por el usuario el 14-12-2026); solo para el contraste.

Escribe datos/dgm1.json, dgm2.json, dgmcu.json, dgmau.json, dgmru.json y añade sus entradas y la
fuente «degurbam» a datos/manifiesto.json. Los códigos se tratan como texto. No agrega nada: cada
valor es el que publica el IECA para ese municipio o esa provincia. Los controles quedan en
manifiesto.fuentes.degurbam.control.
"""
import collections, hashlib, json, os, sys

CONSULTA = '2026-12-14'
CONS = {'n1': 6803, 'n2': 83338, 'pm': 19824, 'pp': 19825}
# nombre en singular para la página; el IECA rotula en plural algunas clases («Ciudades», «Aldeas»): ese rótulo literal va en «ieca»
CAT1 = [('mciu', 'Ciudad', 'Ciudades'), ('mint', 'Zona de densidad intermedia', 'Zona de densidad intermedia'), ('mrur', 'Zona rural', 'Zona rural')]
CAT2 = [('m2ciu', 'Ciudad', 'Ciudades'), ('m2den', 'Localidad densa', 'Localidades densas'),
        ('m2sem', 'Localidad semidensa', 'Localidades semidensas'), ('m2per', 'Zona periurbana', 'Zonas periurbanas'),
        ('m2ald', 'Aldea', 'Aldeas'), ('m2dis', 'Zona rural dispersa', 'Zonas rurales dispersas'),
        ('m2des', 'Zona mayoritariamente deshabitada', 'Zonas mayoritariamente deshabitadas')]
PCT = [('dgmcu', 1, 'Población en celdas de centro urbano', '% de población en centros urbanos'),
       ('dgmau', 2, 'Población en celdas de agrupación urbana', '% de población en agrupaciones urbanas'),
       ('dgmru', 3, 'Población en celdas rurales', '% de población en celdas de malla rurales')]
URL = 'https://www.juntadeandalucia.es/institutodeestadisticaycartografia/intranet/admin/rest/v1.0/consulta/'
WEB = 'https://www.juntadeandalucia.es/institutodeestadisticaycartografia/dega/clasificacion-del-grado-de-urbanizacion'


def main():
    dc = sys.argv[1]
    lau = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != '-' else None
    R = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(__file__), '..', '..')
    C, SHA = {}, {}
    for k, n in CONS.items():
        p = os.path.join(dc, f'ieca_consulta_{n}_{CONSULTA}.json')
        C[k] = json.load(open(p, encoding='utf-8'))
        SHA[str(n)] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    U = json.load(open(os.path.join(R, 'datos', 'unidades.json'), encoding='utf-8'))
    MUN = sorted(c for c, x in U['unidades'].items() if x.get('l') == 'municipio') if isinstance(U.get('unidades'), dict) else None
    if MUN is None:
        raise SystemExit('datos/unidades.json: no encuentro el registro de municipios')

    def filas(D):
        h = [x['des'] for x in D['hierarchies']]
        it, ia = h.index('Territorio'), h.index('Anual')
        for r in D['data']:
            yield r[it]['cod'][0], r[it]['des'], r[ia]['des'], r[len(h):]

    # nivel 1 (2002, 2024) y nivel 2 (2024), por municipio
    n1 = collections.defaultdict(dict)
    nom = {}
    for c, d, y, m in filas(C['n1']):
        if c.startswith('04') and len(c) == 5:
            n1[c][y] = m[0]['format']; nom[c] = d
    n2 = {c: m[0]['format'] for c, d, y, m in filas(C['n2']) if c.startswith('04') and len(c) == 5 and y == '2024'}
    pm = {c: m for c, d, y, m in filas(C['pm']) if c.startswith('04') and len(c) == 5 and y == '2024'}
    pp = [m for c, d, y, m in filas(C['pp']) if c == 'P1_04' and y == '2024']
    # casado con el registro de unidades
    for t, s in (('6803', set(n1)), ('83338', set(n2)), ('19824', set(pm))):
        falta, sobra = sorted(set(MUN) - s), sorted(s - set(MUN))
        print(f'consulta {t}: {len(s)} municipios de Almería; registro {len(MUN)}; sin dato {falta}; fuera del registro {sobra}')
        if falta or sobra:
            raise SystemExit('casado incompleto: no se escribe nada')
    if len(pp) != 1:
        raise SystemExit('consulta 19825: falta la provincia de Almería en 2024')

    id1 = {l: i for i, n, l in CAT1}; id2 = {l: i for i, n, l in CAT2}
    anios1 = [2002, 2024]

    def cel1(c, y):
        f = n1[c].get(y, '')
        if f == '':
            return [None, 'no_procede', 'el municipio se segregó de Berja en 2015']  # n.e.: no existía ese año (Balanegra, 2002)
        return [id1[f], 'dato']

    base = {'fuente': 'IECA, Clasificación del grado de urbanización (DEGURBA) de los municipios andaluces',
            'organismo': 'Instituto de Estadística y Cartografía de Andalucía (IECA)', 'licencia': 'CC BY 4.0',
            'consulta': CONSULTA, 'url': WEB, 'sha256_crudos': SHA,
            'casado': 'Códigos de municipio del INE como texto: 103 de 103 con el registro de unidades.'}
    out = {}
    out['dgm1'] = {'procedencia': {**base, 'tabla': '6803', 'consultas_badea': {'2002': 6803, '2024': 6803},
                   'indicador': 'Grado de urbanización del municipio, nivel 1', 'unidad': 'categoría',
                   'niveles': ['municipio'], 'anios': anios1, 'categorias': [{'id': i, 'nombre': n, 'ieca': l} for i, n, l in CAT1],
                   'nota': 'Clasificación oficial del IECA con la metodología de Eurostat. Balanegra (04904) no existía en 2002: no procede.'},
                   'anios': anios1, 'valores': {'municipio': {c: [cel1(c, str(y)) for y in anios1] for c in MUN}}}
    out['dgm2'] = {'procedencia': {**base, 'tabla': '83338', 'consultas_badea': {'2024': 83338},
                   'indicador': 'Grado de urbanización del municipio, nivel 2', 'unidad': 'categoría',
                   'niveles': ['municipio'], 'anios': [2024], 'categorias': [{'id': i, 'nombre': n, 'ieca': l} for i, n, l in CAT2]},
                   'anios': [2024], 'valores': {'municipio': {c: [[id2[n2[c]], 'dato']] for c in MUN}}}
    for k, j, ind, lit in PCT:
        out[k] = {'procedencia': {**base, 'tabla': '19824, 19825', 'consultas_badea': {'municipio': 19824, 'provincia': 19825},
                  'indicador': ind, 'definicion_fuente': lit, 'unidad': '% de la población en la malla',
                  'niveles': ['municipio', 'provincia'], 'anios': [2024],
                  'nota': 'Porcentaje de la población de la malla estadística del IECA, no del Padrón ni del Censo.'},
                  'anios': [2024], 'valores': {
                      'municipio': {c: [[round(float(pm[c][j]['val']), 2), 'dato']] for c in MUN},
                      'provincia': {'04': [[round(float(pp[0][j - 1]['val']), 2), 'dato']]}}}

    # controles
    ctl = {}
    e1 = {c: id1[n1[c]['2024']] for c in MUN}
    ctl['clases_2024'] = dict(collections.Counter(e1.values()))
    ctl['clases_2002'] = dict(collections.Counter(id1[n1[c]['2002']] if n1[c].get('2002') else 'no_procede' for c in MUN))
    if lau:
        import shapefile  # pyshp
        EU = {r['GISCO_ID'][3:]: r['DEGURBA'] for r in shapefile.Reader(lau).records() if r['GISCO_ID'].startswith('ES_04')}
        M3 = {'mciu': 1, 'mint': 2, 'mrur': 3}
        dif = sorted(c for c in MUN if EU.get(c) != M3[e1[c]])
        ctl['eurostat_lau_2024'] = {'fuente': 'Eurostat GISCO, ES_LAU_DEGURBA_2024 (shapefile aportado el 14-12-2026)',
                                    'coinciden': len(MUN) - len(dif), 'de': len(MUN),
                                    'distintos': [{'municipio': c, 'ieca': e1[c], 'eurostat': EU.get(c)} for c in dif]}
    sec = json.load(open(os.path.join(R, 'datos', 'ideg1.json'), encoding='utf-8'))['valores']['seccion']
    pob = json.load(open(os.path.join(R, 'datos', 'pob.json'), encoding='utf-8'))
    ip = pob['anios'].index(2024)
    peso = collections.defaultdict(collections.Counter); sinpob = []
    for s, f in sec.items():
        r = (pob['valores']['seccion'].get(s) or [[None, 'sin_dato']] * len(pob['anios']))[ip]
        if r[1] != 'dato':
            sinpob.append(s); continue
        peso[s[:5]][f[-1][0]] += r[0]
    S3 = {'dciu': 'mciu', 'dint': 'mint', 'drur': 'mrur'}
    dom = {m: S3[max(c, key=c.get)] for m, c in peso.items()}
    dif = sorted(m for m in MUN if dom.get(m) != e1[m])
    ctl['secciones_propias'] = {'regla': 'clase de sección (ideg1) en la que vive más población del municipio, con la población del Atlas 2024 (tabla 30850)',
                                'coinciden': len(MUN) - len(dif), 'de': len(MUN), 'secciones_sin_poblacion': sinpob,
                                'distintos': [{'municipio': m, 'ieca': e1[m], 'secciones': dom.get(m)} for m in dif]}
    D = {}
    for k, j, *_ in PCT:
        sv = json.load(open(os.path.join(R, 'datos', k.replace('dgm', 'idg') + '.json'), encoding='utf-8'))['valores']['seccion']
        num, den = collections.Counter(), collections.Counter()
        for s, f in sv.items():
            r = (pob['valores']['seccion'].get(s) or [[None, 'sin_dato']] * len(pob['anios']))[ip]
            if f[-1][1] == 'dato' and r[1] == 'dato':
                num[s[:5]] += f[-1][0] * r[0]; den[s[:5]] += r[0]
        d = sorted(abs(num[m] / den[m] - float(pm[m][j]['val'])) for m in MUN if den[m])
        D[k] = {'municipios': len(d), 'dif_mediana_pp': round(d[len(d) // 2], 2), 'dif_max_pp': round(d[-1], 2)}
    ctl['porcentajes_desde_secciones'] = {'regla': 'media de las secciones ponderada por la población del Atlas 2024, frente al valor municipal del IECA',
                                          'nota': 'El IECA pondera por la población de la malla, no por la del Atlas: la diferencia mide esa distinción, no un error.',
                                          **D}
    print(json.dumps(ctl, ensure_ascii=False, indent=1))

    for k, X in out.items():
        with open(os.path.join(R, 'datos', k + '.json'), 'w', encoding='utf-8') as f:
            json.dump(X, f, ensure_ascii=False, separators=(',', ':'))
    pm_ = os.path.join(R, 'datos', 'manifiesto.json')
    M = json.load(open(pm_, encoding='utf-8'))
    for k, X in out.items():
        P = X['procedencia']
        e = {'fuente': 'degurbam', 'tabla': P['tabla'], 'anios': X['anios'], 'agregado_propio': [], 'consulta': CONSULTA,
             'aportado': None, 'ultimo': max(X['anios'])}
        if P['unidad'] == 'categoría':
            e.update({'escala': 'categorica', 'categorias': P['categorias']})
        M['ficheros'][k] = e
    M['fuentes']['degurbam'] = {
        'fuente': 'IECA, Clasificación del grado de urbanización de los municipios andaluces (metodología DEGURBA de Eurostat)',
        'organismo': 'IECA', 'anios': [2002, 2024], 'ultimo': 2024, 'consulta': [CONSULTA], 'aportado': [], 'agregado_propio': [],
        'licencia': 'CC BY 4.0', 'consultas': {k: v for k, v in CONS.items()}, 'url': WEB,
        'pie': 'Grado de urbanización de los municipios: IECA, Clasificación del grado de urbanización, consultas BADEA 6803 (nivel 1, 2002 y 2024), 83338 (nivel 2, 2024), 19824 y 19825 (población por tipo de celda, municipio y provincia, 2024) (CC BY 4.0), consulta del 14 de diciembre de 2026',
        'control': ctl}
    with open(pm_, 'w', encoding='utf-8') as f:
        json.dump(M, f, ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
