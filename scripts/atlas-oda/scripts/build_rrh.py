"""A1: renta neta media por hogar relativa al municipio (índice, municipio = 100).
Lee datos/rnh.json del sitio (tabla 30842 del INE, valores publicados por el INE para sección, distrito y municipio),
escribe datos/rrh.json y añade la entrada al manifiesto. Uso: python3 -I build_rrh.py <carpeta del sitio>"""
import json, sys, collections, os
S = sys.argv[1]
rnh = json.load(open(os.path.join(S, 'datos/rnh.json')))
A = rnh['anios']; V = rnh['valores']
mun = V['municipio']
out = {lv: {} for lv in ('seccion', 'distrito')}
inf = {'por_anio': {}}
for lv in out:
    n_por_mun = [collections.Counter(c[:5] for c, a in V[lv].items() if a[i] and a[i][1] != 'sin_dato') for i in range(len(A))]
    for c, a in V[lv].items():
        fila = []
        for i, r in enumerate(a):
            m = mun.get(c[:5], [None] * len(A))[i]
            if not r or r[1] == 'sin_dato':
                fila.append([None, 'sin_dato'])
            elif n_por_mun[i][c[:5]] < 2:
                fila.append([None, 'no_procede', 'municipio de una sola sección' if lv == 'seccion' else 'municipio de un solo distrito'])
            elif r[1] == 'oculto' or r[0] is None:
                fila.append([None, 'oculto'])
            elif not m or m[1] != 'dato':
                fila.append([None, 'no_calculable', 'la renta del municipio no está publicada como valor (cota u oculto)'])
            else:
                fila.append([round(100 * r[0] / m[0], 1), r[1]])
        out[lv][c] = fila
for i, y in enumerate(A):
    inf['por_anio'][y] = {lv: dict(collections.Counter(out[lv][c][i][1] for c in out[lv])) for lv in out}
proc = {
    'fuente': 'INE, Atlas de distribución de renta de los hogares (ADRH)', 'tabla': '30842',
    'indicador': 'Renta neta media por hogar relativa al municipio', 'unidad': 'índice, municipio = 100',
    'niveles': ['seccion', 'distrito'], 'anios': A, 'consulta': rnh['procedencia']['consulta'],
    'fichero_origen': 'datos/rnh.json (tabla 30842)',
    'derivado': 'Renta neta media por hogar de la sección o del distrito entre la del municipio que la contiene, por 100, con los valores que publica el INE para cada nivel y año. Una cota de la unidad da una cota del índice con el mismo signo; si la renta del municipio es una cota o está oculta, no se calcula; en municipios de una sola sección (o de un solo distrito) no procede.',
    'motivo': 'Propuesta A1 del análisis de los informes V (2023) y VI (2025) del Observatorio de Desigualdad de Andalucía: lee la posición relativa de cada unidad sin depender del crecimiento nominal de la renta.',
    'calculado': 'atlas-oda/scripts/build_rrh.py, 2026-12-12',
}
json.dump({'procedencia': proc, 'anios': A, 'valores': out}, open(os.path.join(S, 'datos/rrh.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
M = json.load(open(os.path.join(S, 'datos/manifiesto.json')))
base = M['ficheros']['rnh']
M['ficheros']['rrh'] = {'fuente': 'adrh', 'consulta': base['consulta'], 'tabla': '30842', 'agregado_propio': [], 'anios': A, 'ultimo': base['ultimo'], 'aportado': None}
for t in M['fuentes']['adrh']['tablas']:
    if t['tabla'] == '30842' and 'rrh' not in t['ficheros']:
        t['ficheros'].append('rrh')
json.dump(M, open(os.path.join(S, 'datos/manifiesto.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print(json.dumps(inf, ensure_ascii=False, indent=0))
