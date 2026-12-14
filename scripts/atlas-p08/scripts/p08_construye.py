"""P08 · Esquema «Partidos judiciales»: agregados, geometría disuelta, registro (P02), manifiesto y comprobaciones.
Uso: python3 -I p08_construye.py P06_AGREGADOS.py BASE ASIGNACION_P06.json CENSO_DIR P08_ASIGNACION.json FUENTES.json SALIDA_DIR
Reutiliza sin cambios las reglas y el control de método de p06_agregados.py (se ejecuta hasta «nuevos niveles»: reproduce
comarca, provincia y arciprestazgo publicados) y añade el nivel pjud. Los partidos son municipios enteros: mismas reglas que comarca.
Solo añade: no cambia ningún valor de otro nivel."""
import json, sys, os, collections, copy
P06, BASE, ASG6, CEN, ASG, FJ, OUT = sys.argv[1:8]
os.makedirs(OUT + '/datos', exist_ok=True); os.makedirs(OUT + '/geo', exist_ok=True)
SCR = OUT + '/_p06'; os.makedirs(SCR, exist_ok=True)
src = open(P06).read(); cut = src.index('# ======================= nuevos niveles')
sys.argv = [P06, BASE, ASG6, CEN, SCR]
g = {'__name__': 'p06_cabeza', '__file__': P06}
exec(compile(src[:cut], P06, 'exec'), g)
A = json.load(open(ASG)); F = json.load(open(FJ))
U, MUN, Y10, YC, D, CD, CK = (g[k] for k in ('U', 'MUN', 'Y10', 'YC', 'D', 'CD', 'CK'))
NOM = A['nombres']; PJ = [f'PJ{k}' for k in sorted(NOM, key=int)]
MP = {m: 'PJ' + p for m, p in A['municipio_partido'].items()}
assert sorted(MP) == MUN
# ---- pertenencia: municipios enteros
m0 = g['miembros']
def miembros(l, c, fuente, y):
    if l == 'pjud': return [('municipio', m) for m in MUN if MP[m] == c], None
    return m0(l, c, fuente, y)
g['miembros'] = miembros
agrega, cagg, ind_val, km2, G26 = (g[k] for k in ('agrega', 'cagg', 'ind_val', 'km2', 'G26'))
import shapely
def feat(c, n, gg):  # el mismo tratamiento que p06_agregados.py (arciprestazgo y zonas)
    rp = gg.representative_point(); gs = shapely.set_precision(gg.simplify(0.00012, preserve_topology=True), 1e-5)
    return {'type': 'Feature', 'properties': {'c': c, 'n': n, 'lx': round(rp.x, 4), 'ly': round(rp.y, 4)}, 'geometry': json.loads(shapely.to_geojson(gs))}
REP = json.load(open(SCR + '/informe_agregados_control.json'))
assert all(v['distintos'] == 0 for v in REP['control_metodo'].values()), REP['control_metodo']
# ---- superficie y secciones
KM = {p: round(sum(U[m]['km2'] for m in MUN if MP[m] == p), 5) for p in PJ}
SEC26 = {p: sorted(s for s in G26 if MP.get(s[:5]) == p) for p in PJ}
assert sum(len(v) for v in SEC26.values()) == len(G26) == 469
import shapely
from shapely.ops import unary_union
GP = {p: unary_union([G26[s] for s in SEC26[p]]) for p in PJ}
KM_UNION = {p: round(km2(GP[p]), 5) for p in PJ}
# ---- ADRH (mismas listas de ficheros y reglas que P06)
FLIP = g['FLIP']; TXT_ADRH = ('Partido judicial: las mismas reglas que comarca (municipios enteros). Recuentos sumados; medias por persona '
    'ponderadas por la población y por hogar por los hogares del mismo año; ocultos y cotas fuera, con cobertura mínima del 95 % de la población.')
out = {}; cobA = {}
for k in ('pob', 'edad', 'm18', 'm65a', 'thog', 'unip', 'rnp', 'rbp', 'rnh', 'rbh', 'ext', 'den', 'u5', 'u75', 'u10'):
    d = json.loads(json.dumps(D[k])); kk = 'esp' if k == 'ext' else ('pob' if k == 'den' else k)
    years = [2024] if k in ('u5', 'u75', 'u10') else Y10
    cob = d.setdefault('cobertura_agregado', {})
    assert 'pjud' not in d['valores']
    d['valores']['pjud'] = {}
    for c in PJ:
        row = []
        for i, y in enumerate(Y10):
            if y not in years: row.append([None, 'sin_dato']); continue
            r, info = agrega(kk, 'pjud', c, i)
            if k == 'ext' and r[0] is not None: r = [round(100 - r[0], 1), FLIP.get(r[1], r[1])]
            if k == 'den': r = [round(r[0] / KM[c], 1), r[1]] if r[0] is not None else [None, 'sin_dato']
            row.append(r)
            if k in ('u5', 'u75', 'u10'):
                cob[c] = {'unidades': info['miembros'], 'pob_cubierta_pct': info['pob_cubierta_pct'], 'excluidos': info['excluidos'], 'estado': info['estado'], 'regla': info['regla']}
            elif info['excluidos'] or (info['pob_cubierta_pct'] is not None and info['pob_cubierta_pct'] < 100) or r[1] != 'dato' or info.get('sin_poblacion_conocida'):
                cob.setdefault('pjud', {}).setdefault(c, {})[str(y)] = info
            cobA.setdefault(k, collections.Counter())[r[1]] += 1
        d['valores']['pjud'][c] = row
    p = d['procedencia']; p['niveles'] = list(d['valores']); p['agregado_partido_judicial'] = TXT_ADRH
    out[k] = d
CT = 'Partido judicial: suma de los recuentos de sus municipios; los porcentajes se calculan después de sumar.'
for k in CK:
    d = json.loads(json.dumps(CD[k])); assert 'pjud' not in d['valores']; d['valores']['pjud'] = {}
    for c in PJ:
        row = []
        for y in YC:
            dd, mot = cagg('pjud', c, y); assert dd is not None, (k, c, y, mot)
            v = ind_val(k, dd, KM[c]); row.append([v, 'dato'] if v is not None else [None, 'no_calculable', 'el denominador es 0'])
        d['valores']['pjud'][c] = row
    d['procedencia']['niveles'] = list(d['valores']); d['procedencia']['agregado_partido_judicial'] = CT
    out[k] = d
for k, d in out.items(): json.dump(d, open(f'{OUT}/datos/{k}.json', 'w'), separators=(',', ':'), ensure_ascii=False)
P = json.load(open(f'{BASE}/datos/perfil.json'))
for c in PJ:
    assert c not in P['u']
    for y in YC:
        dd, mot = cagg('pjud', c, y)
        P['u'].setdefault(c, {})[str(y)] = {'p': dd['pir'], 'n': [dd['nac'][n] for n in g['NACS']], 't': dd['t'], 'e': dd['ex']}
json.dump(P, open(f'{OUT}/datos/perfil.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# ---- cobertura y aceptación
C = g['C']
ctl = {}
for y in YC:
    t = {c: cagg('pjud', c, y)[0]['t'] for c in PJ}; prov = C[('provincia', '04', y)]['t']
    ctl[str(y)] = {'partidos': t, 'suma': sum(t.values()), 'provincia_ine': prov, 'diferencia': sum(t.values()) - prov}
adrh = {}
i24 = Y10.index(2024)
for i, y in enumerate(Y10):
    t = {c: out['pob']['valores']['pjud'][c][i] for c in PJ}; prov = D['pob']['valores']['provincia']['04'][i]
    adrh[str(y)] = {'partidos': {c: v[0] for c, v in t.items()}, 'estados': sorted({v[1] for v in t.values()}), 'suma': sum(v[0] for v in t.values() if v[0] is not None),
                    'provincia_publicada': prov[0], 'estado_provincia': prov[1]}
MJ = F['mjusticia_cartografia_2026']
mjc = {f'PJ{k}': MJ['partidos'][n] for k, n in NOM.items()}
cmp_mj = {c: {'municipios_mapa': mjc[c]['municipios'], 'municipios': sum(1 for m in MUN if MP[m] == c), 'pob_mapa': mjc[c]['poblacion'],
              'censo_2025': ctl['2025']['partidos'][c], 'censo_2026': ctl['2026']['partidos'][c], 'km2_mapa': mjc[c]['km2'], 'km2': round(KM[c], 1)} for c in PJ}
cober = {'municipios': {'total': len(MUN), 'asignados': len(MP), 'repartidos': 0, 'fuera': 0},
         'secciones_2026': {'total': len(G26), 'asignadas': sum(len(v) for v in SEC26.values()), 'repartidas': 0, 'fuera': 0},
         'poblacion_fuera': {'censo': {y: 0 for y in ctl}, 'adrh': {y: 0 for y in adrh}}}
REP2 = {'control_metodo': REP['control_metodo'], 'aceptacion_censo': ctl, 'aceptacion_adrh': adrh, 'cobertura': cober,
        'estados_adrh': {k: dict(v) for k, v in cobA.items()}, 'mjusticia_2026': cmp_mj,
        'superficie': {'suma_municipios': KM, 'union_secciones_2026': KM_UNION}}
json.dump(REP2, open(f'{OUT}/informe_p08.json', 'w'), ensure_ascii=False, indent=1)
# ---- geometría
PROC = {'consulta': '2026-12-08', 'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística'}
json.dump({'type': 'FeatureCollection', 'procedencia': {'fuente': 'Unión de secciones del seccionado INE 2026 por partido judicial (Ley 38/1988, Anexo I, con la corrección de la Ley 3/1992 para Cóbdar; Balanegra en Berja por la Orden JUS/225/2016).', **PROC},
           'features': [feat(c, NOM[c[2:]], GP[c]) for c in PJ]}, open(f'{OUT}/geo/pjud_2026.json', 'w'), separators=(',', ':'), ensure_ascii=False)
# ---- unidades y registro
UJ = json.load(open(f'{BASE}/datos/unidades.json')); UU = UJ['unidades']
for c in PJ:
    assert c not in UU
    UU[c] = {'l': 'pjud', 'n': NOM[c[2:]], 'km2': KM[c], 'ns': len(SEC26[c]), 'nm': sum(1 for m in MUN if MP[m] == c), 'sede': NOM[c[2:]], 'num': int(c[2:])}
for c, u in UU.items():
    if u['l'] in ('municipio', 'distrito', 'seccion'):
        m = c if u['l'] == 'municipio' else u['m']; assert 'pj' not in u; u['pj'] = MP[m]
ESQ = UJ['esquemas']
assert not any(e['id'] == 'judicial' for e in ESQ['lista'])
for n in ESQ['lista'][0]['niveles']:
    if n['id'] == 'provincia': n['contiene'] = [x for x in n['contiene'] if x not in ('municipio', 'distrito', 'seccion')] + ['pjud', 'municipio', 'distrito', 'seccion']
    if n['id'] in ('municipio', 'distrito', 'seccion'): n['contenido_en'] = [x for x in n['contenido_en'] if x != 'provincia'] + ['pjud', 'provincia']
FU = {'organismo': 'Cortes Generales', 'norma': 'Ley 38/1988', 'fecha': '1988-12-28', 'boletin': 'BOE 313, de 30 de diciembre de 1988', 'consulta': '2026-12-08',
      'url': 'https://www.boe.es/buscar/doc.php?id=BOE-A-1988-29622',
      'texto': 'Ley 38/1988, de 28 de diciembre, de Demarcación y de Planta Judicial, Anexo I ({boletin}), con la corrección de la Ley 3/1992 (Cóbdar, del partido 3 al 8); capitalidad: Ley andaluza 3/1989; Balanegra, en Berja (Orden JUS/225/2016); contrastado con la cartografía de partidos judiciales del Ministerio de Justicia (abril y mayo de 2026)',
      'pie': 'Ley 38/1988 de Demarcación y de Planta Judicial, Anexo I, y Ley 3/1992'}
cm = REP2['mjusticia_2026']
y_c = '2026'; tC = ctl[y_c]
def nf(x): return f'{int(round(x)):,}'.replace(',', '.')
METODO = (f'{{Plural}}: {{N}}, según el Anexo I de la Ley 38/1988, corregido por la Ley 3/1992 (Cóbdar pasa del partido de Huércal-Overa al de Purchena), '
          f'con Balanegra en Berja (Orden JUS/225/2016). Cubren los {len(MUN)} municipios y las {len(G26)} secciones del seccionado de 2026, sin repartir ninguno; '
          f'en el Censo de {y_c} suman {nf(tC["suma"])} habitantes, la población de la provincia. Sus recuentos son la suma de los de sus municipios y sus medias siguen las reglas de la comarca.')
ESQ['lista'].append({'id': 'judicial', 'nombre': 'Partidos judiciales (Ley 38/1988)', 'niveles': [{
  'id': 'pjud', 'nombre': 'Partido judicial', 'corto': 'Partido judicial', 'plural': 'partidos judiciales', 'plural_corto': 'partidos', 'genero': 'm',
  'codigo': {'prefijo': 'PJ', 'longitud': 3}, 'clave': 'pj', 'geometria': {'fichero': 'geo/pjud_2026.json', 'capa': 'partidos judiciales'},
  'contenido_en': ['provincia'], 'contiene': ['municipio', 'distrito', 'seccion'], 'origen': {'adrh': 'propio', 'censo': 'propio'},
  'ranking': True, 'filtro': True, 'control_censo': True, 'frase': 'el partido judicial de {n}', 'ambito': 'el partido judicial de {n}',
  'definicion': 'Demarcación judicial básica: uno o más municipios limítrofes de una provincia, con sede en uno de ellos. Los de la {norma}, Anexo I, con sus correcciones.',
  'metodo': METODO, 'atributos': {'sede': 'municipio sede (capitalidad, Ley andaluza 3/1989)', 'num': 'número del partido en el Anexo I de la Ley 38/1988'},
  'fuente': FU,
  'vigencia': {'fecha': '1992-03-20', 'tipo': 'fecha de la Ley 3/1992, última corrección del Anexo I en Almería; Balanegra, segregado de Berja en 2015, sigue en su partido',
               'fuente': 'Ley 3/1992 (BOE-A-1992-6576); los mapas del Ministerio de Justicia de abril y mayo de 2026 dan la misma composición (103 municipios, 8 partidos)'}}]})
UJ['procedencia']['partidos_judiciales'] = ('Ley 38/1988, Anexo I (BOE 30/12/1988), con la corrección de la Ley 3/1992 (Cóbdar al partido 8, Purchena); capitalidad, Ley andaluza 3/1989; '
  'Balanegra en Berja (Orden JUS/225/2016) y Darrical, extinguido, fuera. 8 partidos de municipios enteros: 103 municipios y 469 secciones de 2026. '
  'Contrastado con la cartografía de partidos judiciales del Ministerio de Justicia (abril y mayo de 2026): misma composición.')
json.dump(UJ, open(f'{OUT}/datos/unidades.json', 'w'), ensure_ascii=False, separators=(',', ':'))
M = json.load(open(f'{BASE}/datos/manifiesto.json')); assert 'pjud' not in M['geometria']
M['geometria']['pjud'] = {'fichero': 'geo/pjud_2026.json', 'anio': 2026}
json.dump(M, open(f'{OUT}/datos/manifiesto.json', 'w'), ensure_ascii=False, separators=(',', ':'))
CMP = json.load(open(f'{BASE}/datos/comprobaciones.json')); assert 'partidos_judiciales' not in CMP
CMP['partidos_judiciales'] = {
 'fuentes': {'anexo_i': FU['url'], 'ley_3_1992': F['boe_ley_3_1992']['url'], 'capitalidad': F['boe_ley_andalucia_3_1989']['url'],
             'balanegra': F['boe_orden_jus_225_2016']['url'], 'mjusticia': MJ['pagina'], 'blog_contrastado': F['blog_soytuabogado']['url']},
 'composicion': {c: {'sede': NOM[c[2:]], 'municipios': [m for m in MUN if MP[m] == c]} for c in PJ},
 'union': {'filas_anexo': len(A['union_anexo']), 'por_codigo_y_nombre_iguales': len(A['union_anexo']) - len(A['anomalias_anexo']),
           'anomalias': A['anomalias_anexo'], 'alias': A['alias_usados']},
 'contrastes': A['contrastes'], 'cobertura': cober, 'aceptacion_censo': ctl, 'aceptacion_adrh': adrh, 'mjusticia_2026': cmp_mj,
 'control_metodo': REP['control_metodo'], 'superficie_km2': REP2['superficie']}
json.dump(CMP, open(f'{OUT}/datos/comprobaciones.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('control método', {k: v['distintos'] for k, v in REP['control_metodo'].items()})
for y, x in ctl.items(): print('censo', y, x['suma'], x['provincia_ine'], x['diferencia'])
for y, x in adrh.items(): print('adrh', y, x['suma'], x['provincia_publicada'], x['estados'], x['estado_provincia'])
print(json.dumps(cmp_mj, ensure_ascii=False))
print('estados', REP2['estados_adrh'])
print('km2', KM, KM_UNION)
print(METODO)
