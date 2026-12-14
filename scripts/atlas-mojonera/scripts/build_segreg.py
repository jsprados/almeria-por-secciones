"""Bloque «Segregación» (Censo Anual 66475, nacionalidad, 1 de enero 2021-2026) para toda la provincia.
Uso: python3 -I build_segreg.py 66475.json SITIO_DATOS_DIR SALIDA_DIR
Ficheros (formato de indicador del atlas: valores[nivel][código] = [[valor, estado(, motivo)], ...] por año):
  cmar  % nacionalidad marroquí (recuento/total*100) — sección, distrito, municipio, comarca, provincia (sumas de recuentos)
  cafr  % «otros países de África» — mismos niveles
  clqm  cociente de localización marroquí de la sección y del distrito respecto a su municipio
  cidm  índice de disimilitud (Duncan) marroquí / española, calculado sobre las secciones de la unidad — distrito, municipio, comarca, provincia
  cidx  índice de disimilitud extranjera (total − española) / española — mismos niveles
  cism  índice de aislamiento (Lieberson) marroquí: sum (x_i/X)(x_i/t_i)
Umbrales (decisión técnica declarada): ID y aislamiento solo si la unidad tiene >= 5 secciones en el seccionado del año y
>= 100 personas del grupo; si no, estado «no_procede» con motivo. LQ: no_procede en municipios de 1 sección; no_calculable si el municipio no tiene marroquíes.
El Censo no tiene secreto estadístico: todos los recuentos son publicados.
"""
import json, sys, collections
SRC, DAT, OUT = sys.argv[1:4]
Y = [2021, 2022, 2023, 2024, 2025, 2026]
U = json.load(open(f'{DAT}/unidades.json'))['unidades']
COM = {c: u['k'] for c, u in U.items() if u['l'] == 'municipio'}
cpob = json.load(open(f'{DAT}/cpob.json'))
R = collections.defaultdict(lambda: collections.defaultdict(dict))  # R[sec][nac][anio]
MUNI = collections.defaultdict(lambda: collections.defaultdict(dict))
for x in json.load(open(SRC)):
    md = {m['T3_Variable']: (m['Nombre'], m.get('Codigo')) for m in x['MetaData']}
    if md['Sexo'][0] != 'Total' or md['Totales de edad'][0] != 'Todas las edades': continue
    nac = md['Nacionalidad'][0]
    if nac not in ('Total', 'Española', 'Marruecos', 'Otros países de África'): continue
    for lv, D in (('Secciones', R), ('Municipios', MUNI)):
        if lv in md:
            for o in x['Data']: D[md[lv][1]][nac][o['Anyo']] = o['Valor']
ctrl = []
def secs(y): return sorted(c for c in R if R[c]['Total'].get(y) is not None)
for y in Y:
    i = cpob['anios'].index(y); S = secs(y)
    cp = {c: v[i][0] for c, v in cpob['valores']['seccion'].items() if v[i][0] is not None}
    dif = [c for c in S if cp.get(c) != R[c]['Total'][y]]
    falta = sorted(set(cp) - set(S)); sobra = sorted(set(S) - set(cp))
    mm = [m for m in MUNI if MUNI[m]['Total'].get(y) is not None and sum(R[c]['Total'][y] for c in S if c[:5] == m) != MUNI[m]['Total'][y]]
    ctrl.append(dict(anio=y, secciones=len(S), total_distinto_cpob=dif, solo_cpob=falta, solo_66475=sobra, municipios_sin_cuadrar=mm))
    print(y, len(S), 'dif', len(dif), 'falta', len(falta), 'sobra', len(sobra), 'mun no cuadra', len(mm))
def grupos(y):
    G = collections.defaultdict(lambda: collections.defaultdict(list))
    for c in secs(y):
        G['seccion'][c].append(c); G['distrito'][c[:7]].append(c); G['municipio'][c[:5]].append(c)
        G['comarca'][COM[c[:5]]].append(c); G['provincia']['04'].append(c)
    return G
def g(c, n, y): return R[c][n].get(y) or 0.0
def ext(c, y): return g(c, 'Total', y) - g(c, 'Española', y)
LV = ['provincia', 'comarca', 'municipio', 'distrito', 'seccion']
out = {k: {lv: collections.defaultdict(lambda: [[None, 'sin_dato'] for _ in Y]) for lv in LV} for k in ['cmar', 'cafr', 'clqm', 'cidm', 'cidx', 'cism']}
def ID(cs, fx, y):
    X = sum(fx(c, y) for c in cs); E = sum(g(c, 'Española', y) for c in cs)
    return 0.5 * sum(abs(fx(c, y) / X - g(c, 'Española', y) / E) for c in cs), X
for j, y in enumerate(Y):
    G = grupos(y)
    for lv in LV:
        for u, cs in G[lv].items():
            T = sum(g(c, 'Total', y) for c in cs)
            for k, n in (('cmar', 'Marruecos'), ('cafr', 'Otros países de África')):
                out[k][lv][u][j] = [round(100 * sum(g(c, n, y) for c in cs) / T, 1), 'dato'] if T else [None, 'no_calculable', 'población 0']
            if lv in ('seccion', 'distrito'):
                m = u[:5]; ms = G['municipio'][m]; Tm = sum(g(c, 'Total', y) for c in ms); Xm = sum(g(c, 'Marruecos', y) for c in ms)
                if len(ms) < 2: out['clqm'][lv][u][j] = [None, 'no_procede', 'municipio de una sola sección']
                elif lv == 'distrito' and len({c[:7] for c in ms}) < 2: out['clqm'][lv][u][j] = [None, 'no_procede', 'municipio de un solo distrito']
                elif Xm == 0 or T == 0: out['clqm'][lv][u][j] = [None, 'no_calculable', 'sin población marroquí en el municipio']
                else: out['clqm'][lv][u][j] = [round((sum(g(c, 'Marruecos', y) for c in cs) / T) / (Xm / Tm), 2), 'dato']
            if lv != 'seccion':
                for k, fx in (('cidm', lambda c, yy: g(c, 'Marruecos', yy)), ('cidx', ext)):
                    X = sum(fx(c, y) for c in cs)
                    if len(cs) < 5: out[k][lv][u][j] = [None, 'no_procede', f'{len(cs)} secciones (mínimo 5)']
                    elif X < 100: out[k][lv][u][j] = [None, 'no_procede', f'{X:.0f} personas del grupo (mínimo 100)']
                    else: out[k][lv][u][j] = [round(ID(cs, fx, y)[0], 3), 'dato']
                X = sum(g(c, 'Marruecos', y) for c in cs)
                if len(cs) < 5: out['cism'][lv][u][j] = [None, 'no_procede', f'{len(cs)} secciones (mínimo 5)']
                elif X < 100: out['cism'][lv][u][j] = [None, 'no_procede', f'{X:.0f} marroquíes (mínimo 100)']
                else: out['cism'][lv][u][j] = [round(sum(g(c, 'Marruecos', y) / X * g(c, 'Marruecos', y) / g(c, 'Total', y) for c in cs if g(c, 'Total', y)), 3), 'dato']
META = {
 'cmar': ('Población de nacionalidad marroquí', 'porcentaje', 'Nacionalidad marroquí entre población total, por 100, con los recuentos. Distrito, municipio, comarca y provincia: suma de los recuentos de sus secciones.'),
 'cafr': ('Población de nacionalidad de otros países de África', 'porcentaje', 'Nacionalidad de «otros países de África» (África salvo Marruecos; el Censo no publica Senegal por separado) entre población total, por 100, con los recuentos.'),
 'clqm': ('Cociente de localización de la población marroquí', 'cociente', 'Porcentaje marroquí de la sección o del distrito entre el porcentaje marroquí de su municipio. 1 = igual que el municipio; 2 = el doble.'),
 'cidm': ('Índice de disimilitud, nacionalidad marroquí frente a española', 'índice 0-1', 'Duncan y Duncan (1955): ID = ½ Σ |m_i/M − e_i/E| sobre las secciones de la unidad (m: marroquíes; e: españoles). Parte de un grupo que tendría que cambiar de sección para repartirse como el otro.'),
 'cidx': ('Índice de disimilitud, nacionalidad extranjera frente a española', 'índice 0-1', 'ID = ½ Σ |x_i/X − e_i/E| sobre las secciones de la unidad; extranjeros = total menos española.'),
 'cism': ('Índice de aislamiento de la población marroquí', 'índice 0-1', 'Lieberson (1981): Σ (m_i/M)(m_i/t_i) sobre las secciones de la unidad: proporción media de marroquíes en la sección donde vive un marroquí. Se lee frente al peso marroquí de la unidad.'),
}
NIV = {'cmar': LV, 'cafr': LV, 'clqm': ['distrito', 'seccion'], 'cidm': LV[:4], 'cidx': LV[:4], 'cism': LV[:4]}
for k, (ind, uni, der) in META.items():
    val = {lv: dict(sorted(out[k][lv].items())) for lv in NIV[k]}
    d = {'procedencia': {'fuente': 'INE, Censo Anual de Población (CAP), resultados por secciones censales', 'tabla': '66475', 'indicador': ind, 'unidad': uni,
         'niveles': NIV[k], 'anios': Y, 'referencia': '1 de enero de cada año', 'consulta': '2026-12-06', 'fichero_origen': '66475.json, aportado por el usuario',
         'derivado': der, 'umbrales': 'ID y aislamiento: solo unidades con 5 o más secciones en el seccionado del año y 100 o más personas del grupo; si no, «no procede». El valor depende del número y del trazado de las secciones: compárese entre unidades de tamaño parecido.',
         'casado': 'El dato a 1 de enero del año t casa con el seccionado del año t.', 'calculado': 'atlas-mojonera/scripts/build_segreg.py, 2026-12-12'},
         'anios': Y, 'valores': val}
    json.dump(d, open(f'{OUT}/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(ctrl, open(f'{OUT}/control_66475.json', 'w'), ensure_ascii=False, indent=1)
for k in META:
    for lv in NIV[k]:
        c = collections.Counter(v[-1][1] for v in out[k][lv].values()); print(k, lv, len(out[k][lv]), dict(c))
