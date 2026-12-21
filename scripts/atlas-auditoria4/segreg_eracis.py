"""Índices de segregación del Censo 66475 (cidm, cidx, cism) en zona ERACIS, con el método de
atlas-agregados/scripts/genera_segreg.py: secciones enteras de la zona (datos/unidades.json, clave zd,
seccionado 2026), solo en los años en que cpob publica la zona (los demás copian su «no procede»);
5 o más secciones y 100 o más personas del grupo.
Uso: python3 -I segreg_eracis.py 66475.json DATOS SALIDA_DIR"""
import json, sys, collections, os
SRC, DATOS, OUT = sys.argv[1:4]
Y = [2021, 2022, 2023, 2024, 2025, 2026]
R = collections.defaultdict(lambda: collections.defaultdict(dict))
for x in json.load(open(SRC, encoding='utf-8')):
    md = {m['T3_Variable']: (m['Nombre'], m.get('Codigo')) for m in x['MetaData']}
    if md['Sexo'][0] != 'Total' or md.get('Totales de edad', ('Todas las edades',))[0] != 'Todas las edades':
        continue
    nac = md['Nacionalidad'][0]
    if nac not in ('Total', 'Española', 'Marruecos') or 'Secciones' not in md:
        continue
    for o in x['Data']:
        R[md['Secciones'][1]][nac][o['Anyo']] = o['Valor']
g = lambda c, n, y: R[c][n].get(y) or 0.0
GR = {'Marruecos': lambda c, y: g(c, 'Marruecos', y), 'ext': lambda c, y: g(c, 'Total', y) - g(c, 'Española', y)}
U = json.load(open(os.path.join(DATOS, 'unidades.json'), encoding='utf-8'))['unidades']
cpob = json.load(open(os.path.join(DATOS, 'cpob.json'), encoding='utf-8'))
VAL = {k: {} for k in ('cidm', 'cidx', 'cism')}
for c, fila in cpob['valores']['eracis'].items():
    cs = sorted(s for s, u in U.items() if u.get('l') == 'seccion' and u.get('zd') == c)
    rows = {k: [] for k in VAL}
    for y in Y:
        tr = fila[cpob['anios'].index(y)]
        if tr[1] == 'no_procede':
            for k in VAL: rows[k].append(list(tr))
            continue
        if any(R[s]['Total'].get(y) is None for s in cs):
            for k in VAL: rows[k].append([None, 'sin_dato'])
            continue
        E = sum(g(s, 'Española', y) for s in cs)
        for k, n in (('cidm', 'Marruecos'), ('cidx', 'ext')):
            X = sum(GR[n](s, y) for s in cs)
            if len(cs) < 5: rows[k].append([None, 'no_procede', f'{len(cs)} secciones (mínimo 5)'])
            elif X < 100: rows[k].append([None, 'no_procede', f'{X:.0f} personas del grupo (mínimo 100)'])
            else: rows[k].append([round(0.5 * sum(abs(GR[n](s, y) / X - g(s, 'Española', y) / E) for s in cs), 3), 'dato'])
        X = sum(g(s, 'Marruecos', y) for s in cs)
        if len(cs) < 5: rows['cism'].append([None, 'no_procede', f'{len(cs)} secciones (mínimo 5)'])
        elif X < 100: rows['cism'].append([None, 'no_procede', f'{X:.0f} marroquíes (mínimo 100)'])
        else: rows['cism'].append([round(sum(g(s, 'Marruecos', y) / X * g(s, 'Marruecos', y) / g(s, 'Total', y) for s in cs if g(s, 'Total', y)), 3), 'dato'])
    for k in VAL: VAL[k][c] = rows[k]
os.makedirs(OUT, exist_ok=True)
for k in VAL:
    json.dump({'anios': Y, 'valores': {'eracis': VAL[k]}}, open(os.path.join(OUT, f'{k}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(k, collections.Counter(x[1] for r in VAL[k].values() for x in r))
