"""P09 · Regenera cobertura_agregado de todas las celdas propias con la regla 4, con el código de la cadena (no cambia ningún valor).
Uso: python3 -I p09_cobertura.py SITIO CADENA_DIR SALIDA_SITIO
  SITIO: sitio publicado (7ef2). CADENA_DIR: salidas de p09_prueba_cadena.py (out_p07, out_p08pj, out_p08salud).
Comarca, provincia y arciprestazgo: agrega() de p06_agregados.py (la misma regla que build_30850.py) sobre SITIO.
Áreas y zonas de servicios sociales, zonas de la capital, partidos, distritos sanitarios y zonas básicas: las entradas que escribe la cadena.
Criterio de entrada (el de la cadena): unidades excluidas, cobertura < 100 %, estado distinto de dato o unidades sin población conocida.
30844 (u5, u75, u10): entrada por código para todas las unidades propias, solo 2024."""
import json, sys, os, shutil
SITIO, CAD, OUT = sys.argv[1:4]; P = '/mnt/project-files/'
P06 = P + 'atlas-p06/scripts/p06_agregados.py'; src = open(P06).read(); cut = src.index('# ======================= Censo Anual')
SCR = '/tmp/p09_cob_scr'; os.makedirs(SCR, exist_ok=True)
sys.argv = [P06, SITIO, P + 'atlas-p06/asignacion.json', P + 'uploads/hearth', SCR]
g = {'__name__': 'p06_cabeza', '__file__': P06}; exec(compile(src[:cut], P06, 'exec'), g)
assert all(v['distintos'] == 0 for v in g['REP']['control_metodo'].values()), 'el control de método no reproduce la 7ef2'
agrega, Y10, FLIP, COD = g['agrega'], g['Y10'], g['FLIP'], g['COD']
KS = ['pob', 'den', 'ext', 'edad', 'm18', 'm65a', 'thog', 'unip', 'rnp', 'rbp', 'rnh', 'rbh', 'u5', 'u75', 'u10']; U3 = ('u5', 'u75', 'u10')
CADL = {'areass': 'out_p07', 'zonass': 'out_p07', 'zonacap': 'out_p07', 'pjud': 'out_p08pj', 'dsalud': 'out_p08salud', 'zbs': 'out_p08salud'}
def entra(info, r): return info['excluidos'] or (info['pob_cubierta_pct'] is not None and info['pob_cubierta_pct'] < 100) or r[1] != 'dato' or info.get('sin_poblacion_conocida')
if os.path.exists(OUT): shutil.rmtree(OUT)
shutil.copytree(SITIO, OUT); REP = {}
for k in KS:
    d = json.load(open(f'{SITIO}/datos/{k}.json')); kk = 'esp' if k == 'ext' else ('pob' if k == 'den' else k)
    viejo = d.get('cobertura_agregado', {}); nuevo = {}; n = 0
    for l, cc in COD.items():
        for c in cc:
            for i, y in enumerate(Y10):
                if k in U3 and y != 2024: continue
                pub = d['valores'][l][c][i]
                r, info = agrega(kk, l, c, i)
                if 'motivo' in info: info = {'miembros': (viejo.get(l, {}).get(c, {}).get(str(y)) or {}).get('miembros', 0),  # recuento de miembros asignados, el de build_30850
                                                'excluidos': [], 'pob_cubierta_pct': None, 'estado': 'sin_dato', 'motivo': info['motivo'], 'regla': 'regla 4: cotas y ocultos fuera'}
                if k == 'ext' and r[0] is not None: r = [round(100 - r[0], 1), FLIP.get(r[1], r[1])]
                if k == 'den': r = [None, r[1]] if r[0] is None else [pub[0], r[1]]   # la densidad sigue a la población
                assert r[:2] == pub[:2], (k, l, c, y, r, pub)
                if k in U3: nuevo[c] = {'unidades': info['miembros'], 'pob_cubierta_pct': info['pob_cubierta_pct'], 'excluidos': info['excluidos'], 'estado': info['estado'], 'regla': info['regla']}; n += 1
                elif entra(info, r): nuevo.setdefault(l, {}).setdefault(c, {})[str(y)] = info; n += 1
    for l, dd in CADL.items():
        o = json.load(open(f'{CAD}/{dd}/datos/{k}.json'))
        assert o['valores'][l] == d['valores'][l], (k, l, 'la cadena no reproduce los valores')
        oc = o.get('cobertura_agregado', {})
        if k in U3:
            for c in d['valores'][l]: nuevo[c] = oc[c]; n += 1
        elif l in oc: nuevo[l] = oc[l]; n += sum(len(v) for v in oc[l].values())
    # coherencia: el estado de cada entrada es el de la celda
    for l, cc in nuevo.items():
        if k in U3:
            lv = next(x for x in d['valores'] if l in d['valores'][x]); assert cc['estado'] == d['valores'][lv][l][Y10.index(2024)][1], (k, l)
        else:
            for c, yy in cc.items():
                for y, e in yy.items(): assert e['estado'] == d['valores'][l][c][Y10.index(int(y))][1], (k, l, c, y, e)
    d['cobertura_agregado'] = nuevo
    json.dump(d, open(f'{OUT}/datos/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    REP[k] = {'entradas_antes': sum((1 if k in U3 or 'miembros' in v or 'unidades' in v else sum(len(z) for z in v.values())) for v in viejo.values()), 'entradas_ahora': n}
print(json.dumps(REP, ensure_ascii=False))
