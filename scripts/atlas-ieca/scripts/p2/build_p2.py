"""Prompt 2: ficheros datos/{i*}.json de EPABRA (IECA) por sección, 2016-2025 (2025 añadido el 16-12-2026), con topes, estados y casado.
Uso: python3 build_p2.py BASE SALIDA   (BASE: copia del borrador con geo/seccion_anual.json; SALIDA: carpeta del sitio nuevo)."""
import json, sys, re, collections as C, html
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ieca import badea as b
import yaml
R = Path(__file__).resolve().parents[2]
BASE, OUT = Path(sys.argv[1]), Path(sys.argv[2])
EP = {k: v for k, v in yaml.safe_load(open(R / 'config/anexo_a.yaml', encoding='utf-8'))['epabra'].items() if isinstance(k, int)}
TOP = json.load(open(R / 'p2/topes_andalucia.json'))
import os
ANIOS = sorted(a for a in EP if not os.environ.get('ANIOS') or str(a) in os.environ['ANIOS'].split(','))
# código: (columna shp, patrón de la medida BADEA, nombre, unidad, grupo)
IND = {
 'iact': ('I10', r'^Tasa de actividad registrada', 'Tasa de actividad registrada', 'porcentaje'),
 'iemp': ('I11', r'^Tasa de empleo registrado', 'Tasa de empleo registrado', 'porcentaje'),
 'ides': ('I12', r'^Tasa de desempleo registrado( \(%\))?$', 'Tasa de desempleo registrado', 'porcentaje'),
 'idld': ('I13', r'^Tasa de desempleo registrado de larga', 'Tasa de desempleo registrado de larga duración', 'porcentaje'),
 'ipld': ('I14', r'^Porcentaje de parados registrados de larga', 'Porcentaje de parados registrados de larga duración', 'porcentaje'),
 'ip60': ('I7', r'inferior al 60', 'Pensionistas de jubilación con pensión inferior al 60 % de la mediana', 'porcentaje'),
 'ipco': ('I8', r'^Índice de cobertura de las pensiones', 'Índice de cobertura de las pensiones contributivas en los mayores', 'porcentaje'),
 'ipaf': ('I9', r'afiliados a la Seguridad Social por pensionista', 'Afiliados a la Seguridad Social por cada 100 pensionistas', 'afiliados por 100 pensionistas'),
 'ipme': ('I20', r'^Mediana del importe bruto', 'Mediana del importe bruto de las pensiones contributivas', 'euros'),
 'ipso': ('I5', r'^Porcentaje de población (en hogares unipersonales|que vive sola)', 'Porcentaje de población que vive sola', 'porcentaje'),
 'isol': ('I6', r'^Índice de soledad', 'Índice de soledad (65 y más años que viven solos)', 'porcentaje'),
 'iemd': ('I2', r'^Edad mediana', 'Edad mediana de la población', 'años'),
 'ianc': ('I4', r'^Índice de ancianidad', 'Índice de ancianidad (85 y más por 100 de 65 y más)', 'porcentaje'),
 'idnh': ('I22', r'^Densidad nocturna', 'Densidad nocturna sobre superficie habitada', 'habitantes por km² de superficie habitada'),
 'iesu': ('I23', r'^Porcentaje de población con estudios superiores', 'Población de 25 a 64 años con estudios superiores', 'porcentaje'),
 'ifes': ('I24', r'^Índice de feminización de la población con estudios superiores', 'Índice de feminización de la población con estudios superiores', 'mujeres por hombre'),
}
P17 = r'^Porcentaje de personas mayores'
G = json.load(open(BASE / 'geo/seccion_anual.json'))
GEO = {int(a): [G['features'][i]['properties']['c'] for i in x['f']] for a, x in G['anios'].items()}
# seccionado vigente (2026): la página no carga el de 2025; sus códigos son los de 2026 (469 de 469, comprobado con Secciones_2025 de la API del INE)
GEO[2026] = [f['properties']['c'] for f in json.load(open(BASE / 'geo/seccion_2026.json'))['features']]
# seccionado con el que casa cada año (decisión pendiente de Juanse para 2022; por defecto, el recomendado: 2023)
CAS = {a: a for a in ANIOS}; CAS.update({int(k): int(v) for k, v in (x.split(':') for x in os.environ.get('CASADO', '2022:2023,2025:2026').split(',') if x)})
SECS = {a: GEO[CAS[a]] for a in ANIOS}
eq = lambda a, c: abs(a - c) <= 1e-6 * max(1, abs(c))
# ---------- carga
datos = C.defaultdict(dict)   # (k, año) -> cusec -> (valor, marca)
p17 = C.defaultdict(dict)
meta = {}; informe = {'casado': {}, 'medidas': {}, 'sin_medida': []}
for a in ANIOS:
    for id_ in EP[a]:
        t, inf = b.normaliza(id_)
        m = json.load(open(b.CACHE / str(id_) / 'metainfo.json')); meta[id_] = m
        for med in inf['medidas']:
            ks = [k for k, v in IND.items() if re.search(v[1], med)]
            if re.search(P17, med): ks.append('_p17')
            if len(ks) > 1: raise SystemExit(f'medida ambigua {med}: {ks}')
            if not ks: continue
            informe['medidas'].setdefault(ks[0], {})[a] = {'consulta': id_, 'medida': med}
        for x in t:
            ks = [k for k, v in IND.items() if re.search(v[1], x['medida'])]
            if re.search(P17, x['medida']): p17[a][x['cusec']] = (x['valor'], x['marca']); continue
            if ks: datos[(ks[0], a)][x['cusec']] = (x['valor'], x['marca'])
for k in IND:
    for a in ANIOS:
        if (k, a) not in datos: informe['sin_medida'].append([k, a])
# ---------- casado por año (secciones de datos frente a seccionado del año)
for a in ANIOS:
    ds = set().union(*[set(datos[(k, a)]) for k in IND if (k, a) in datos])
    gs = set(SECS[a])
    con_fila = {c for c in ds if any(datos[(k, a)].get(c, (None, 'sin_fila'))[1] != 'sin_fila' for k in IND if (k, a) in datos)}
    informe['casado'][a] = {'datos': len(ds), 'con_fila': len(con_fila), 'geometria': len(gs), 'casadas': len(con_fila & gs),
                            'solo_datos': sorted(ds - gs), 'geo_sin_fila': sorted(gs - con_fila), 'ratio': round(100 * len(con_fila & gs) / len(gs), 2), 'seccionado': CAS[a]}
    informe['casado'][a]['jerarquia_sin_fila_fuera'] = sorted(ds - con_fila - gs)
    informe['casado'][a]['solo_datos'] = sorted(con_fila - gs)
    if con_fila - gs: raise SystemExit(f'{a}: códigos con fila fuera del seccionado: {sorted(con_fila - gs)}')
# ---------- estados
SIN150 = 'secreto estadístico del IECA: la sección tiene menos de 150 habitantes'
comp = {}
def estado(k, a, c):
    v, mk = datos[(k, a)].get(c, (None, 'sin_fila'))
    if c not in SECS[a]: return [None, 'sin_dato']
    if mk == 'sin_fila': return [None, 'sin_dato', 'la fuente no publica la sección en ese año']
    if mk == 'se': return [None, 'oculto', SIN150]
    if mk == 'vacío': return [None, 'sin_dato', 'celda vacía en la fuente']
    if v <= -9000: return [None, 'no_calculable', 'la fuente marca el valor como no calculable']
    e = TOP[str(a)][k]
    if e.get('tope_inf') and eq(v, e['min']): return [v, 'cota_inferior', f"valor sustituido por el percentil 0,5 de Andalucía ({e['min']}): el real es igual o menor"]
    if e.get('tope_sup') and eq(v, e['max']): return [v, 'cota_superior', f"valor sustituido por el percentil 99,5 de Andalucía ({e['max']}): el real es igual o mayor"]
    return [v, 'dato']
todas = sorted(set().union(*SECS.values()))
notas = {}
for id_, m in meta.items(): notas[id_] = b.notas_literales(m)
def defin(k, a):
    """párrafo literal de metainfo.notes de la consulta del año que define el indicador"""
    id_ = informe['medidas'][k][a]['consulta']; nom = IND[k][2]
    pars = [p.strip() for p in notas[id_].split('\n\n') if p.strip()]
    clave = {'iact': 'Tasa de actividad', 'iemp': 'Tasa de empleo', 'ides': 'Tasa de desempleo registrado:', 'idld': 'larga duración', 'ipld': 'Porcentaje de parados',
             'ip60': '60', 'ipco': 'cobertura', 'ipaf': 'afiliados', 'ipme': 'Mediana del importe', 'ipso': 'unipersonales', 'isol': 'soledad', 'iemd': 'Edad mediana',
             'ianc': 'ancianidad', 'idnh': 'Densidad nocturna', 'iesu': 'estudios superiores', 'ifes': 'estudios superiores'}[k]
    hit = [p for p in pars if clave.lower() in p.lower()]
    return hit
salida = OUT / 'datos'; salida.mkdir(parents=True, exist_ok=True)
resumen = {}
for k, (col, pat, nom, uni) in IND.items():
    anios = [a for a in ANIOS if (k, a) in datos]
    val = {c: [estado(k, a, c) for a in anios] for c in todas}
    val = {c: v for c, v in val.items() if any(r[1] != 'sin_dato' or len(r) > 2 for r in v)}
    cnt = {a: C.Counter(val[c][i][1] for c in val) for i, a in enumerate(anios)}
    resumen[k] = {a: dict(cnt[a]) for a in anios}
    consultas = {str(a): informe['medidas'][k][a] for a in anios}
    d24 = defin(k, anios[-1])
    proc = {'fuente': 'IECA, EPABRA, Indicadores estadísticos de población de Andalucía por secciones censales',
            'organismo': 'Instituto de Estadística y Cartografía de Andalucía (IECA)',
            'actividad': meta[informe['medidas'][k][anios[-1]]['consulta']]['metainfo']['activity'],
            'licencia': 'CC BY 4.0', 'indicador': nom, 'unidad': uni, 'columna_fichero_espacial': col,
            'referencia': '1 de enero de cada año', 'anios': anios, 'consultas_badea': consultas,
            'definicion_literal': d24, 'definicion_fuente': f'metainfo.notes de la consulta {informe["medidas"][k][anios[-1]]["consulta"]}',
            'topes': 'El IECA sustituye por los percentiles 0,5 y 99,5 de Andalucía los valores que quedan por debajo o por encima. Con el fichero espacial de Andalucía de cada año (077-poblacion-registros-administrativos-DatosEspacialesIEPABRA-1a5e.zip para 2016-2024; 077-poblacion-registros-administrativos-DatosEspacialesIEPABRA-4l0z.zip para 2025, con 2016-2024 idénticos byte a byte): un extremo compartido por 15 o más secciones andaluzas es un tope y las secciones de Almería con ese valor son cota inferior (el real es igual o menor) o cota superior (igual o mayor); un extremo de menos de 15 secciones, o el 0 natural del indicador, es un dato exacto. El IECA no sustituye los ceros: si el mínimo es 0 y lo comparten menos de 15 secciones, la cota inferior es el menor valor positivo cuando lo comparten 15 o más (regla corregida el 16-12-2026; antes esas secciones figuraban como dato).',
            'secreto': 'El IECA oculta toda la sección cuando tiene menos de 150 habitantes («se»).',
            'niveles': ['seccion'], 'agregados': 'No se agrega: el IECA publica la tasa por sección sin numerador ni denominador.',
            'casado': {str(a): {'seccionado': CAS[a], 'ratio': informe['casado'][a]['ratio'], 'sin_fila': informe['casado'][a]['geo_sin_fila']} for a in anios},
            'consulta': b._ahora()[:10]}
    if k in ('iact', 'iemp', 'ides', 'idld', 'ipld'):
        proc['nota_empleo'] = 'El empleo registrado son las afiliaciones en alta a la Seguridad Social más los mutualistas activos de MUFACE: cuenta afiliaciones, no personas. El desempleo registrado son los demandantes no ocupados.'
    if k == 'ipme': proc['nota_tope'] = 'El mínimo (783,10 € en 2024 y 825,20 € en 2025) lo comparten 399 y 258 secciones andaluzas: algunas pueden tener ese importe, pero la cota inferior es cierta en todos los casos.'
    if k == 'ipaf': proc['unidad_fichero'] = 'BADEA rotula la medida «(%)»; es una razón por cada 100 pensionistas.'
    json.dump({'procedencia': proc, 'anios': anios, 'valores': {'seccion': val}}, open(salida / f'{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
# ---------- coherencia isol (paso 5) y BADEA frente al fichero espacial
from dbfread import DBF
SHP = {a: {r['CUSEC']: r for r in DBF(R / f'p2/shp/iepabra{a}.dbf', encoding='utf-8')} for a in ANIOS}
coh = {}
for k, (col, *_r) in IND.items():
    for a in ANIOS:
        if (k, a) not in datos: continue
        n = dif = 0; ej = []
        for c, (v, mk) in datos[(k, a)].items():
            if mk != 'dato': continue
            s = SHP[a].get(c, {}).get(col); n += 1
            if s is None or not eq(v, s): dif += 1; ej.append((c, v, s))
        coh.setdefault(k, {})[a] = {'comparadas': n, 'distintas': dif, 'ejemplos': ej[:5]}
isol = {}; TOL = 0.05
for a in ANIOS:
    f = []; f0 = []; nn = 0
    for c, (v6, m6) in datos[('isol', a)].items():
        v5, m5 = datos[('ipso', a)].get(c, (None, '')); v17, m17 = p17[a].get(c, (None, ''))
        if 'dato' != m6 or m5 != 'dato' or m17 != 'dato': continue
        nn += 1
        if v6 * v17 / 100 > v5 + TOL: f.append(c)
        if v6 * v17 / 100 > v5 + 1e-9: f0.append(c)
    fa = fa0 = 0; na = 0
    for c, r in SHP[a].items():
        if all(r.get(x) is not None and r.get(x) >= 0 for x in ('I5', 'I6', 'I17')):
            na += 1; fa += r['I6'] * r['I17'] / 100 > r['I5'] + TOL; fa0 += r['I6'] * r['I17'] / 100 > r['I5'] + 1e-9
    isol[a] = {'regla': 'falla si I6 x I17 / 100 > I5 + 0,05 (media unidad del redondeo de I5 a un decimal)', 'almeria_evaluadas': nn, 'almeria_fallan': len(f),
               'andalucia_evaluadas': na, 'andalucia_fallan': fa, 'sin_tolerancia': {'almeria_fallan': len(f0), 'andalucia_fallan': fa0}, 'secciones': f}
json.dump({'casado': informe['casado'], 'medidas': informe['medidas'], 'sin_medida': informe['sin_medida'], 'estados': resumen, 'coherencia_shp': coh, 'isol': isol},
          open(R / 'p2/informe_p2.json', 'w'), ensure_ascii=False, indent=1, default=str)
for a in ANIOS: print(a, {x: informe['casado'][a][x] for x in ('datos', 'con_fila', 'geometria', 'casadas', 'ratio')}, informe['casado'][a]['geo_sin_fila'][:5], 'isol', isol[a]['almeria_fallan'], '/', isol[a]['almeria_evaluadas'], isol[a]['andalucia_fallan'], '/', isol[a]['andalucia_evaluadas'])
print('sin medida', informe['sin_medida'])
for k in IND: print(k, resumen[k].get(2024), 'coh2024', coh[k].get(2024, {}).get('distintas'))
