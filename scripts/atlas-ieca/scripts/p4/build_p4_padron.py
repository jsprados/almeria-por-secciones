"""Prompt 4: Padrón 2016-2020 (IECA, SIMA, explotación del Padrón) por país, fuente aparte: no se encadena con el Censo 2021-2025.
Mismos 26 países que el Censo 2025. Niveles: sección, distrito, municipio, comarca y provincia (pertenencia por código y comarca del municipio: exacta).
Uso: python3 build_p4_padron.py BASE SALIDA"""
import json, sys, collections as C
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from ieca import badea as b
from descarga_p4 import CONS
R = Path(__file__).resolve().parents[2]
BASE, OUT = Path(sys.argv[1]), Path(sys.argv[2])
Y = [2016, 2017, 2018, 2019, 2020]; CERO = ('vacío', 'sin_fila')
I4 = json.load(open(R / 'p4/informe_p4.json')); PA = [p for p, _, _ in I4['paises']]; NOM = {p: n for p, n, _ in I4['paises']}
G = json.load(open(BASE / 'geo/seccion_anual.json'))
SEC = {y: {G['features'][i]['properties']['c'] for i in G['anios'][str(y)]['f']} for y in Y}
U = json.load(open(BASE / 'datos/unidades.json'))['unidades']; COM = {c: u['k'] for c, u in U.items() if u['l'] == 'municipio'}
nac, cas = {}, {}
for y in Y:
    t, _ = b.normaliza(CONS[y][0], 'p4'); d = C.defaultdict(C.Counter); mk = C.Counter()
    al = next(k for k in t[0] if k.endswith('_cod') and k.startswith('D_NAC'))
    for x in t:
        mk[x['marca']] += 1
        if x['marca'] not in CERO and x['marca'] != 'dato': raise SystemExit(f'{y} marca {x}')
        d[x['cusec']][x[al]] += x['valor'] if x['marca'] == 'dato' else 0
    nac[y] = d; ds = set(d); gs = SEC[y]
    cas[y] = {'datos': len(ds), 'geometria': len(gs), 'casadas': len(ds & gs), 'solo_datos': sorted(ds - gs), 'solo_geometria': sorted(gs - ds), 'ratio': round(100 * len(ds & gs) / len(gs), 2), 'marcas': dict(mk)}
    if ds ^ gs: raise SystemExit(f'{y}: casado {cas[y]}')
    for p in PA:
        if p not in {c for v in d.values() for c in v}: raise SystemExit(f'{y}: falta el país {p}')
LV = ['provincia', 'comarca', 'municipio', 'distrito', 'seccion']
def u(s, lv): return {'seccion': s, 'distrito': s[:7], 'municipio': s[:5], 'comarca': COM.get(s[:5]), 'provincia': '04'}[lv]
tot = {}
for p in PA:
    val = {lv: C.defaultdict(lambda: [[None, 'sin_dato'] for _ in Y]) for lv in LV}
    for j, y in enumerate(Y):
        agg = {lv: C.defaultdict(C.Counter) for lv in LV}
        for s, v in nac[y].items():
            for lv in LV:
                k = u(s, lv)
                if not k: raise SystemExit(f'sin {lv} para {s}')
                agg[lv][k]['t'] += v['00']; agg[lv][k]['x'] += v[p]
        for lv in LV:
            for k, c in agg[lv].items():
                val[lv][k][j] = [round(100 * c['x'] / c['t'], 2), 'dato', int(c['x'])] if c['t'] else [None, 'no_calculable', 'población 0']
        tot.setdefault(str(y), {})[NOM[p]] = int(agg['provincia']['04']['x'])
    pro = {'fuente': 'IECA, Sistema de Información Multiterritorial de Andalucía (SIMA), explotación del Padrón municipal por secciones censales', 'organismo': 'Instituto de Estadística y Cartografía de Andalucía (IECA)',
           'actividad': 'Sistema de Información Multiterritorial de Andalucía (SIMA)', 'licencia': 'CC BY 4.0', 'indicador': f'Población con nacionalidad de {NOM[p]} (Padrón)', 'unidad': 'porcentaje',
           'referencia': '1 de enero de cada año', 'anios': Y, 'consultas_badea': {str(y): CONS[y][0] for y in Y}, 'niveles': LV,
           'derivado': 'Personas con esa nacionalidad entre la población total, por 100, después de sumar los recuentos de las secciones; el tercer elemento es el recuento.',
           'agregados': 'Distrito y municipio por el código de la sección; comarca, la del municipio; provincia, todas. Sumas exactas.',
           'casado': 'Cada año con el seccionado del INE de ese año; códigos idénticos, ratio 100 %.', 'celdas_vacias': 'Celda vacía o sin fila = 0 personas.',
           'otra_fuente': 'Fuente aparte: el Padrón no se encadena con el Censo Anual 2021-2025 ni se compara con él.', 'consulta': '2026-12-13'}
    json.dump({'procedencia': pro, 'anios': Y, 'valores': {lv: dict(sorted(val[lv].items())) for lv in LV}}, open(OUT / f'datos/pp{p}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# población del Padrón por unidad (base de los indicadores del Padrón: marca de base pequeña y mínimo del ranking)
pv = {lv: C.defaultdict(lambda: [[None, 'sin_dato'] for _ in Y]) for lv in LV}
for j, y in enumerate(Y):
    acc = {lv: C.Counter() for lv in LV}
    for s_, v in nac[y].items():
        for lv in LV: acc[lv][u(s_, lv)] += v['00']
    for lv in LV:
        for k, n in acc[lv].items(): pv[lv][k][j] = [int(n), 'dato']
json.dump({'procedencia': {'fuente': 'IECA, SIMA, explotación del Padrón municipal por secciones censales', 'organismo': 'Instituto de Estadística y Cartografía de Andalucía (IECA)', 'licencia': 'CC BY 4.0',
           'indicador': 'Población (Padrón)', 'unidad': 'personas', 'referencia': '1 de enero de cada año', 'anios': Y, 'consultas_badea': {str(y): CONS[y][0] for y in Y}, 'niveles': LV,
           'derivado': 'Total de la jerarquía de nacionalidad de cada sección; distrito, municipio, comarca y provincia, suma de secciones.', 'consulta': '2026-12-13'},
           'anios': Y, 'valores': {lv: dict(sorted(pv[lv].items())) for lv in LV}}, open(OUT / 'datos/ppob.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump({'casado': cas, 'totales_provincia': tot, 'poblacion_provincia': {str(y): int(sum(v['00'] for v in nac[y].values())) for y in Y}}, open(R / 'p4/informe_p4_padron.json', 'w'), ensure_ascii=False, indent=1)
print({y: (cas[y]['casadas'], cas[y]['ratio']) for y in Y}); print({y: int(sum(v['00'] for v in nac[y].values())) for y in Y}); print({y: tot[str(y)]['Marruecos'] for y in Y})
