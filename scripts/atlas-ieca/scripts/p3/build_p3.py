"""Prompt 3: alquiler de vivienda (SERPAVI vía IECA, SIMA) 2022-2024 por sección y distrito (seccionado 2021) y por municipio y provincia.
Uso: python3 build_p3.py BASE SALIDA
Comprobado (13-12): la «Renta media» y la «Cuantía media» de BADEA son la mediana «M» de SERPAVI (450/450 secciones en 2024)."""
import json, sys, re, collections as C
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ieca import badea as b
R = Path(__file__).resolve().parents[2]
BASE, OUT = Path(sys.argv[1]), Path(sys.argv[2]); (OUT / 'datos').mkdir(parents=True, exist_ok=True)
SEC = {2022: 104203, 2023: 113204, 2024: 121064}
Y = sorted(SEC)
G = json.load(open(BASE / 'geo/seccion_anual.json'))
S21 = {G['features'][i]['properties']['c'] for i in G['anios']['2021']['f']}
TIPO = {'Vivienda colectiva': 'c', 'Vivienda unifamiliar': 'u'}
MED = {r'^Renta media': ('m2', 'Renta mensual mediana por m²', '€/m² al mes'), r'^Cuantía media': ('mes', 'Renta mensual mediana', '€ al mes'),
       r'^Superficie construida media': ('sup', 'Superficie construida mediana', 'm²'), r'^Nº de bienes inmuebles': ('n', 'Viviendas en alquiler (base)', 'inmuebles')}
def med(m):
    k = [v for p, v in MED.items() if re.search(p, m)]
    if len(k) != 1: raise SystemExit(f'medida sin clasificar: {m}')
    return k[0]
OC = 'oculto por la fuente: menos de 10 inmuebles'
def estado(v, mk):
    if mk == 'dato': return [v, 'dato']
    if mk == '*': return [None, 'oculto', OC]
    if mk == 'vacío': return [None, 'sin_dato', 'dato nulo en la fuente («-» o celda vacía)']
    if mk == 'sin_fila': return [None, 'sin_dato', 'la fuente no la publica']
    raise SystemExit(f'marca desconocida {mk}')
val = C.defaultdict(lambda: C.defaultdict(dict))   # val[k][nivel][cod][año] = registro
inf = {'casado': {}, 'marcas': {}, 'medidas': {}}
def carga(id_, y, lv, tag=''):
    t, info = b.normaliza(id_, tag)
    alias = next(k[:-4] for k in t[0] if k.endswith('_cod') and 'TIPOVIVEN' in k)
    codes = set()
    for x in t:
        tp = TIPO[x[alias + '_des']]; k = 'alq' + tp + '_' + med(x['medida'])[0]
        c = x['cusec']; codes.add(c)
        val[k][lv].setdefault(c, {})[y] = estado(x['valor'], x['marca'])
        inf['medidas'][x['medida']] = med(x['medida'])[0]
    inf['marcas'][f'{lv}_{y}'] = dict(C.Counter(x['marca'] for x in t))
    return codes
for y, id_ in SEC.items():
    cs = carga(id_, y, 'seccion')
    inf['casado'][f'seccion_{y}'] = {'datos': len(cs), 'geometria_2021': len(S21), 'casadas': len(cs & S21), 'solo_datos': sorted(cs - S21), 'solo_geometria': sorted(S21 - cs),
                                    'ratio': round(100 * len(cs & S21) / len(S21), 2)}
    if cs - S21: raise SystemExit(f'{y}: códigos fuera del seccionado 2021 {sorted(cs - S21)}')
def crudo(id_, fich, pref, lv, y, cods):
    """lee un lote crudo de BADEA: celdas = territorio, tipo, año y las cuatro medidas en el orden de metainfo"""
    m = json.load(open(b.CACHE / str(id_) / 'metainfo.json')); meds = [x['des'] for x in m['measures']]
    vistos = set(); mk = C.Counter()
    for f in fich:
        r = json.load(open(b.CACHE / str(id_) / f))
        for row in r['data']:
            terr, tp, per = row[0], row[1], row[2]
            c = terr['cod'][-1]
            if pref and c.startswith(pref): c = c[len(pref):]
            if int(per['cod'][-1]) != y: continue
            t = TIPO[tp['des']]
            for j, cel in enumerate(row[3:]):
                v = cel.get('val', ''); fm = cel.get('format', '')
                marca = 'dato' if v not in ('', None) else ('*' if fm == '*' else 'vacío')
                k = 'alq' + t + '_' + med(meds[j])[0]
                val[k][lv].setdefault(c, {})[y] = estado(float(v) if marca == 'dato' else None, marca); vistos.add((c, t, j)); mk[marca] += 1
    for c in cods:
        for t in 'cu':
            for j, md in enumerate(meds):
                if (c, t, j) not in vistos:
                    val['alq' + t + '_' + med(md)[0]][lv].setdefault(c, {})[y] = estado(None, 'sin_fila'); mk['sin_fila'] += 1
    inf['marcas'][f'{lv}_{y}'] = dict(mk)
GD = json.load(open(BASE / 'geo/distrito_anual.json'))
D21 = {GD['features'][i]['properties']['c'] for i in GD['anios']['2021']['f']}
for y, id_ in SEC.items():
    dd = json.load(open(b.CACHE / str(id_) / 'dist_descarga.json')); ds = {c[3:] for c in dd['distritos']}
    crudo(id_, dd['lotes'], 'P1_', 'distrito', y, ds)
    inf['casado'][f'distrito_{y}'] = {'datos': len(ds), 'geometria_2021': len(D21), 'casadas': len(ds & D21), 'solo_datos': sorted(ds - D21), 'solo_geometria': sorted(D21 - ds), 'ratio': round(100 * len(ds & D21) / len(D21), 2)}
    if ds - D21: raise SystemExit(f'{y}: distritos fuera del seccionado 2021 {sorted(ds - D21)}')
# municipio y provincia: 102084 (colectiva) y 87775 (unifamiliar) solo publican 2024 (sin filtro temporal devuelven 2024; con filtro de año, 0 filas)
MUNS = sorted(c for c, u in json.load(open(BASE / 'datos/unidades.json'))['unidades'].items() if u['l'] == 'municipio')
for id_, tp in ((102084, 'c'), (87775, 'u')):
    m = json.load(open(b.CACHE / str(id_) / 'metainfo.json')); meds = [x['des'] for x in m['measures']]
    r = json.load(open(b.CACHE / str(id_) / 'almeria_mun.json')); vistos = set(); mk = C.Counter()
    for row in r['data']:
        c = row[0]['cod'][-1]; c = '04' if c == 'P1_04' else c; y = int(row[1]['cod'][-1]); lv = 'provincia' if c == '04' else 'municipio'
        if TIPO[row[2]['des']] != tp or y != 2024: raise SystemExit(f'fila inesperada {row[:3]}')
        for j, cel in enumerate(row[3:]):
            v = cel.get('val', ''); marca = 'dato' if v not in ('', None) else ('*' if cel.get('format') == '*' else 'vacío')
            val['alq' + tp + '_' + med(meds[j])[0]][lv].setdefault(c, {})[y] = estado(float(v) if marca == 'dato' else None, marca); vistos.add(c); mk[marca] += 1
    for c in MUNS + ['04']:
        lv = 'provincia' if c == '04' else 'municipio'
        for md in meds:
            k = 'alq' + tp + '_' + med(md)[0]; d = val[k][lv].setdefault(c, {})
            if c not in vistos: d[2024] = estado(None, 'sin_fila'); mk['sin_fila'] += 1
            for y in (2022, 2023): d[y] = [None, 'sin_dato', 'la consulta municipal y provincial del IECA solo publica 2024']
    inf['marcas'][f'municipio_{tp}_2024'] = dict(mk); inf[f'filas_{id_}'] = len(r['data'])
    inf['casado'][f'municipio_{tp}_2024'] = {'con_fila': len(vistos - {'04'}), 'municipios': len(MUNS), 'fuera': sorted(vistos - set(MUNS) - {'04'})}
    if vistos - set(MUNS) - {'04'}: raise SystemExit('municipio fuera')
x = {k: val[k]['distrito']['0401301'][2024] for k in ('alqc_m2', 'alqc_mes', 'alqc_sup', 'alqc_n')}
inf['control_distrito_0401301_2024'] = x; print('control 0401301 colectiva 2024', x)
json.dump(inf, open(R / 'p3/informe_p3.json', 'w'), ensure_ascii=False, indent=1)
# cobertura por sección
for k in sorted(val):
    for lv in val[k]: print(k, lv, {y: dict(C.Counter(v.get(y, [None, 'sin_dato'])[1] for v in val[k][lv].values())) for y in Y})
print(inf['casado'])

LV = ['provincia', 'municipio', 'distrito', 'seccion']
NOM = {'c': 'vivienda colectiva', 'u': 'vivienda unifamiliar'}
PRO = {'fuente': 'Ministerio de Vivienda y Agenda Urbana, Sistema Estatal de Referencia del Precio del Alquiler de Vivienda (SERPAVI), vía IECA, SIMA',
       'organismo': 'Instituto de Estadística y Cartografía de Andalucía (IECA)', 'actividad': 'Sistema de Información Multiterritorial de Andalucía (SIMA)', 'licencia': 'CC BY 4.0',
       'referencia': 'año natural (arrendamientos de vivienda habitual según los depósitos de fianzas y el IRPF; metodología SERPAVI 4.3 a)',
       'anios': Y, 'niveles': LV,
       'consultas_badea': {'seccion_distrito': {str(y): i for y, i in SEC.items()}, 'municipio_provincia': {'colectiva': 102084, 'unifamiliar': 87775}},
       'jerarquia': {'alias': 'D_SECC2021_0', 'descripcion': 'Seccionado 2021'},
       'definicion_literal': b.notas_literales(json.load(open(b.CACHE / '121064' / 'metainfo.json'))),
       'mediana': 'BADEA rotula «Renta media» y «Cuantía media»; comprobado con la base de datos SERPAVI 2011-2024 del Ministerio (sha256 f00ca4d7…): son la mediana «M» en las 450 secciones con valor de 2024 (columnas ALQM2_LV_M_VC_24, ALQM2_LV_M_VU_24, ALQTBID12_M_*, SLVM2_M_*).',
       'secreto': '«*»: la fuente no publica valores con menos de 10 inmuebles (oculto). «-» o vacío: dato nulo (sin dato). Sin fila: la fuente no la publica.',
       'casado': 'Sección y distrito: seccionado de 2021 (jerarquía de la fuente) en 2022, 2023 y 2024; códigos idénticos, ratio 100 %.',
       'agregados': 'No se agrega: la fuente publica un valor central sin los datos para combinarlo. Municipio y provincia, valor publicado por el IECA (solo 2024).',
       'otra_fuente': 'No se compara con el Atlas de renta ni con el Censo.', 'consulta': '2026-12-13'}
res = {}
for k in sorted(val):
    tp, mm = k[3], k.split('_')[1]; mk, nom, uni = {v[0]: v for v in MED.values()}[mm]
    v = {lv: {c: [d.get(y, [None, 'sin_dato', 'la fuente no la publica']) for y in Y] for c, d in sorted(val[k][lv].items())} for lv in LV if lv in val[k]}
    pro = dict(PRO, indicador=f'{nom}, {NOM[tp]}', unidad=uni)
    if mm == 'n': pro['uso'] = 'Base de los indicadores de alquiler: sustituye a los habitantes en el mínimo del ranking y en la marca de base pequeña.'
    json.dump({'procedencia': pro, 'anios': Y, 'valores': v}, open(OUT / f'datos/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    res[k] = {lv: {y: dict(C.Counter(r[i][1] for r in v[lv].values())) for i, y in enumerate(Y)} for lv in v}
inf['estados'] = res
json.dump(inf, open(R / 'p3/informe_p3.json', 'w'), ensure_ascii=False, indent=1)
print(res['alqc_m2']['municipio'], res['alqc_m2']['provincia'], res['alqu_m2']['municipio'][2024], inf['casado']['municipio_c_2024'], inf['casado']['municipio_u_2024'])
print('provincia 2024', {k: val[k]['provincia']['04'][2024] for k in sorted(val)})
