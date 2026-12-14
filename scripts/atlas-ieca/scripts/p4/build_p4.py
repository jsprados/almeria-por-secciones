"""Prompt 4: nacionalidad por país y lugar de nacimiento (IECA, SIMA, explotación del Censo Anual 2021-2025) por sección,
sumas exactas a todos los niveles e índices de segregación por país.
Uso: python3 build_p4.py BASE SALIDA
Decisión de Juanse (13-12): nacidos en el extranjero = cnx del INE; de SIMA solo las otras cuatro categorías de lugar de nacimiento y los países.
Celdas vacías y combinaciones sin fila = 0 personas: el total cuadra con la suma de las partes en el 100 % de las secciones de cada año (control_p4)."""
import json, sys, collections as C
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from ieca import badea as b
from agrega import Agregador
from descarga_p4 import CONS
from control_p4 import padres_de
R = Path(__file__).resolve().parents[2]
BASE, OUT = Path(sys.argv[1]), Path(sys.argv[2]); (OUT / 'datos').mkdir(parents=True, exist_ok=True)
A = Agregador(BASE)
Y = [2021, 2022, 2023, 2024, 2025]; YF = Y + [2026]
CERO = ('vacío', 'sin_fila')
G = json.load(open(BASE / 'geo/seccion_anual.json'))
SEC = {y: {G['features'][i]['properties']['c'] for i in G['anios'][str(y)]['f']} for y in Y if str(y) in G['anios']}
SEC[2025] = {f['properties']['c'] for f in json.load(open(BASE / 'geo/seccion_2026.json'))['features']}
ESP = '108'
# ---------- carga
nac, lug, hj = {}, {}, {}
for y in Y:
    idn, idl = CONS[y]
    t, _ = b.normaliza(idn, 'p4'); d = C.defaultdict(C.Counter)
    for x in t:
        if x['marca'] not in CERO and x['marca'] != 'dato': raise SystemExit(f'{y} marca inesperada {x}')
        d[x['cusec']][x['D_NACIONALIDAD_0_cod']] += x['valor'] if x['marca'] == 'dato' else 0
    nac[y] = d
    t, _ = b.normaliza(idl, 'p4'); d = C.defaultdict(C.Counter)
    al = next(k for k in t[0] if k.endswith('_cod') and 'NAC' in k)
    for x in t:
        if x['marca'] not in CERO and x['marca'] != 'dato': raise SystemExit(f'{y} marca inesperada {x}')
        d[x['cusec']][x[al]] += x['valor'] if x['marca'] == 'dato' else 0
    lug[y] = d
    hj[y] = {}
    for x in t[:0]: pass
nom = {}
for x in b.normaliza(CONS[2025][0], 'p4')[0]: nom[x['D_NACIONALIDAD_0_cod']] = x['D_NACIONALIDAD_0_des']
pad = padres_de(CONS[2025][0])
tot25 = C.Counter()
for s, v in nac[2025].items(): tot25.update(v)
PAISES = sorted([c for c, v in tot25.items() if v > 1000 and c not in pad and c not in ('00', ESP)], key=lambda c: -tot25[c])
# ---------- casado
cas = {}
for y in Y:
    ds = set(nac[y]); gs = SEC[y]
    cas[y] = {'datos': len(ds), 'geometria': len(gs), 'casadas': len(ds & gs), 'solo_datos': sorted(ds - gs), 'solo_geometria': sorted(gs - ds), 'ratio': round(100 * len(ds & gs) / len(gs), 2),
              'seccionado': 2026 if y == 2025 else y}
    if ds - gs or gs - ds: raise SystemExit(f'{y}: casado incompleto {cas[y]}')
    for s in ds:
        if abs(nac[y][s]['00'] - lug[y][s]['00']) > .5: raise SystemExit(f'{y} {s}: total nacionalidad != total lugar')
# ---------- recuentos por unidad (sumas exactas con control de población)
LUG = {'2': ('lnmm', 'Nacida en el mismo municipio de residencia'), '3': ('lnmp', 'Nacida en otro municipio de la misma provincia'),
       '4': ('lnpc', 'Nacida en otra provincia de Andalucía'), '5': ('lnoc', 'Nacida en otra comunidad autónoma')}
agg = {}
for y in Y:
    cnt = {}
    for s in nac[y]:
        c = C.Counter({'t': nac[y][s]['00'], 'esp': nac[y][s][ESP]})
        for p in PAISES: c['p' + p] = nac[y][s][p]
        for l in LUG: c['l' + l] = lug[y][s][l]
        cnt[s] = c
    agg[y] = A.agrega(cnt, y)
    for s in cnt:  # secciones: el valor de la propia fila, sin control
        pass
def serie(fn):
    out = {}
    for lv in A.LEVELS:
        out[lv] = {}
        us = set().union(*[agg[y][lv] for y in Y])
        for u in sorted(us):
            row = []
            for y in Y:
                x = agg[y][lv].get(u)
                if x is None: row.append([None, 'sin_dato']); continue
                row.append(fn(x[0], y) if x[0] is not None else list(x[1]))
            row.append([None, 'sin_dato', 'SIMA no publica todavía el Censo a 1 de enero de 2026 (el Anexo A no tiene consulta de 2026)'])
            if any(r[1] != 'sin_dato' for r in row): out[lv][u] = row
    return out
def pct(k):
    return lambda d, y: [round(100 * d[k] / d['t'], 2), 'dato', int(d[k])] if d['t'] else [None, 'no_calculable', 'población 0']
# ---------- índices de segregación (sobre las secciones del seccionado del año de cada unidad)
def miembros(y):
    M = {lv: C.defaultdict(list) for lv in ('provincia', 'comarca', 'municipio', 'distrito')}
    for s in nac[y]:
        for lv in M:
            u = A.unidad(s, lv)
            if u: M[lv][u].append(s)
    return M
MI = {y: miembros(y) for y in Y}
def indices(p):
    ID, IS, LQ = ({lv: {} for lv in L} for L in (MI[2025], MI[2025], ('distrito', 'seccion')))
    for j, y in enumerate(Y):
        g = lambda s, k: nac[y][s][k]
        for lv, M in MI[y].items():
            for u, cs in M.items():
                X = sum(g(s, p) for s in cs); E = sum(g(s, ESP) for s in cs)
                r1 = ID[lv].setdefault(u, [[None, 'sin_dato'] for _ in YF]); r2 = IS[lv].setdefault(u, [[None, 'sin_dato'] for _ in YF])
                if len(cs) < 5: r1[j] = r2[j] = [None, 'no_procede', f'{len(cs)} secciones (mínimo 5)']
                elif X < 100: r1[j] = r2[j] = [None, 'no_procede', f'{X:.0f} personas del grupo (mínimo 100)']
                else:
                    r1[j] = [round(0.5 * sum(abs(g(s, p) / X - g(s, ESP) / E) for s in cs), 3), 'dato']
                    r2[j] = [round(sum(g(s, p) / X * g(s, p) / g(s, '00') for s in cs if g(s, '00')), 3), 'dato']
        Mm = MI[y]['municipio']
        for lv in ('distrito', 'seccion'):
            grp = C.defaultdict(list)
            for s in nac[y]: grp[s[:7] if lv == 'distrito' else s].append(s)
            for u, cs in grp.items():
                r = LQ[lv].setdefault(u, [[None, 'sin_dato'] for _ in YF]); ms = Mm[u[:5]]
                T = sum(g(s, '00') for s in cs); Tm = sum(g(s, '00') for s in ms); Xm = sum(g(s, p) for s in ms)
                if len(ms) < 2: r[j] = [None, 'no_procede', 'municipio de una sola sección']
                elif lv == 'distrito' and len({s[:7] for s in ms}) < 2: r[j] = [None, 'no_procede', 'municipio de un solo distrito']
                elif Xm == 0 or T == 0: r[j] = [None, 'no_calculable', 'sin población del grupo en el municipio' if T else 'población 0']
                else: r[j] = [round((sum(g(s, p) for s in cs) / T) / (Xm / Tm), 2), 'dato']
    for D in (ID, IS, LQ):
        for lv in D:
            for u in D[lv]: D[lv][u][-1] = [None, 'sin_dato', 'SIMA no publica todavía el Censo a 1 de enero de 2026 (el Anexo A no tiene consulta de 2026)']
    return ID, IS, LQ
# ---------- procedencia
def hs(y, id_):
    ix = json.load(open(b.CACHE / str(id_) / 'indice.json'))
    return {k: v for k, v in ix.items() if k.startswith('p4_')} if isinstance(ix, dict) else ix
def meta(id_): return json.load(open(b.CACHE / str(id_) / 'metainfo.json'))
def base_pro(ind, uni, cual):
    ids = {str(y): CONS[y][cual] for y in Y}; m = meta(CONS[2025][cual])
    h = next(x for x in m['hierarchies'] if x['alias'].startswith('D_NAC' if cual == 0 else 'D_REL'))
    return {'fuente': 'IECA, Sistema de Información Multiterritorial de Andalucía (SIMA), explotación del Censo Anual de Población del INE por secciones censales',
            'organismo': 'Instituto de Estadística y Cartografía de Andalucía (IECA)', 'actividad': m['metainfo'].get('activity'), 'licencia': 'CC BY 4.0',
            'indicador': ind, 'unidad': uni, 'referencia': '1 de enero de cada año', 'anios': YF, 'consultas_badea': ids,
            'jerarquia': {'alias': h['alias'], 'descripcion': h['des']}, 'sha256_crudos': {str(y): hs(y, CONS[y][cual]) for y in Y},
            'definicion_literal': b.notas_literales(m) or None, 'definicion_fuente': f'metainfo.notes de la consulta {CONS[2025][cual]}',
            'niveles': A.LEVELS, 'agregados': 'Recuentos sumados exactamente desde las secciones a todos los niveles; los porcentajes, después de sumar. Pertenencia: datos/unidades.json o, si la sección ya no existe, la de su municipio; si la población sumada no es la de cpob de la unidad y el año, no se calcula.',
            'casado': 'Cada año con el seccionado del INE de ese año; 2025 con el de 2026 (geo/seccion_2026.json), como el Censo del INE del Atlas. Códigos idénticos, ratio 100 % (ver manifiesto).',
            'celdas_vacias': 'Celda vacía o combinación sin fila = 0 personas: el total cuadra con la suma de las partes en todas las secciones de cada año.',
            'anio_2026': 'Sin dato: SIMA no publica todavía 2026 (el Anexo A no tiene consulta de 2026).',
            'otra_fuente': 'No se compara ni se encadena con el Censo del INE del Atlas ni con el Padrón 2016-2020.', 'consulta': '2026-12-13'}
UMB = 'Disimilitud y aislamiento: solo unidades con 5 o más secciones en el seccionado del año y 100 o más personas del grupo; si no, «no procede». El valor depende del número y del trazado de las secciones: compárese entre unidades de tamaño parecido.'
res = {'paises': [(p, nom[p], int(tot25[p])) for p in PAISES], 'casado': cas, 'control_agregado': dict(A.info), 'control_falla': A.dif[:50], 'ficheros': {}}
def guarda(k, pro, val):
    json.dump({'procedencia': pro, 'anios': YF, 'valores': val}, open(OUT / f'datos/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    res['ficheros'][k] = {lv: dict(C.Counter(v[-2][1] for v in val[lv].values())) for lv in val}
for p in PAISES:
    n = nom[p]
    guarda(f'np{p}', base_pro(f'Población de nacionalidad de {n}', 'porcentaje', 0) | {'derivado': f'Personas de nacionalidad de {n} entre población total, por 100; el tercer elemento es el recuento.'}, serie(pct('p' + p)))
    ID, IS, LQ = indices(p)
    pr = base_pro('', '', 0)
    guarda(f'nd{p}', pr | {'indicador': f'Índice de disimilitud, nacionalidad de {n} frente a española', 'unidad': 'índice 0-1', 'niveles': list(ID), 'umbrales': UMB,
           'derivado': 'Duncan y Duncan (1955): ID = ½ Σ |x_i/X − e_i/E| sobre las secciones de la unidad (x: el grupo; e: españoles).'}, ID)
    guarda(f'ni{p}', pr | {'indicador': f'Índice de aislamiento, nacionalidad de {n}', 'unidad': 'índice 0-1', 'niveles': list(IS), 'umbrales': UMB,
           'derivado': 'Lieberson (1981): Σ (x_i/X)(x_i/t_i) sobre las secciones de la unidad: proporción media del grupo en la sección donde vive una persona del grupo. Se lee frente al peso del grupo en la unidad.'}, IS)
    guarda(f'nq{p}', pr | {'indicador': f'Cociente de localización, nacionalidad de {n}', 'unidad': 'cociente', 'niveles': ['distrito', 'seccion'],
           'derivado': 'Porcentaje del grupo en la sección o el distrito entre el de su municipio. 1 = igual que el municipio; 2 = el doble.'}, LQ)
for l, (k, nm) in LUG.items():
    guarda(k, base_pro(f'Población {nm.lower()}', 'porcentaje', 1) | {'derivado': f'{nm} entre población total, por 100; el tercer elemento es el recuento.'}, serie(pct('l' + l)))
# ---------- totales de control
tp = {y: {'t': sum(nac[y][s]['00'] for s in nac[y]), **{nom[p]: int(sum(nac[y][s][p] for s in nac[y])) for p in PAISES[:4]}, **{LUG[l][0]: int(sum(lug[y][s][l] for s in lug[y])) for l in LUG}} for y in Y}
res['totales'] = tp
json.dump(res, open(R / 'p4/informe_p4.json', 'w'), ensure_ascii=False, indent=1, default=str)
print(len(PAISES), [nom[p] for p in PAISES]); print(cas); print(A.info, A.dif[:6]); print(tp[2025])
for k in ('np228', 'nd228', 'ni228', 'nq228', 'lnmm'): print(k, res['ficheros'][k])
