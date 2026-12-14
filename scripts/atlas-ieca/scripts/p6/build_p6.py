"""Prompt 6: indicadores de establecimientos de personas jurídicas por sección (agregado propio), 2024.
Uso: python3 build_p6.py BASE SALIDA"""
import json, sys, collections as C, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agrega import Agregador
R = Path(__file__).resolve().parents[2] / 'p6'
BASE, OUT = Path(sys.argv[1]), Path(sys.argv[2]); (OUT / 'datos').mkdir(parents=True, exist_ok=True)
A = Agregador(BASE); Y = 2024
P = {str(p['ID']): p for p in json.load(open(R / 'almeria_puntos.json'))}
AS = json.load(open(R / 'asignacion.json')); AUD = json.load(open(R / 'auditoria.json'))
SECT = {'Actividades inmobiliarias, profesionales, auxiliares, artísticas y otros servicios': ('eserv', 'Inmobiliarias, profesionales, auxiliares y otros servicios'),
        'Comercio': ('ecom', 'Comercio'), 'Construcción': ('econ', 'Construcción'), 'Agricultura, ganadería, silvicultura y pesca': ('eagr', 'Agricultura, ganadería, silvicultura y pesca'),
        'Administración pública, educación y sanidad': ('eadm', 'Administración pública, educación y sanidad'), 'Hostelería': ('ehos', 'Hostelería'),
        'Industria, energía, agua y gestión de residuos': ('eind', 'Industria, energía, agua y residuos'), 'Transporte y almacenamiento': ('etra', 'Transporte y almacenamiento'),
        'Banca y seguros': ('eban', 'Banca y seguros'), 'Información y comunicaciones': ('einf', 'Información y comunicaciones')}
G10 = {'De 10 a 19 asalariados', 'De 20 a 49 asalariados', 'De 50 a 99 asalariados', 'De 100 a 249 asalariados', '250 o más asalariados'}
# secciones del seccionado de 2024 (las mismas 462 que la colección Secciones_2024 usada en la asignación)
G = json.load(open(BASE / 'geo/seccion_anual.json')); S24 = [G['features'][i]['properties']['c'] for i in G['anios']['2024']['f']]
cpob = A.CPOB['valores']['seccion']; iy = A.YC.index(Y)
cnt = {s: C.Counter() for s in S24}
for s in S24:
    r = cpob.get(s, [None] * len(A.YC))[iy]
    cnt[s]['t'] = r[0] if r and r[1] == 'dato' else 0
    if not (r and r[1] == 'dato'): raise SystemExit(f'sección {s} sin población 2024 en cpob')
for pid, s in AS.items():
    p = P[pid]; k = SECT[p['SECTOR ACTIVIDAD']][0]
    cnt[s]['est'] += 1; cnt[s][k] += 1; cnt[s]['e10'] += p['ESTRATO EMPLEO'] in G10
agg = A.agrega(cnt, Y)
def f_pct(d): return [round(100 * d['e10'] / d['est'], 1), 'dato'] if d['est'] else [None, 'no_procede', 'sin establecimientos de personas jurídicas']
def f_mil(d): return [round(1000 * d['est'] / d['t'], 1), 'dato'] if d['t'] else [None, 'no_calculable', 'sin población residente']
IND = {'est': ('Establecimientos de personas jurídicas', 'establecimientos', lambda d: [d['est'], 'dato']),
       'e10p': ('Establecimientos con 10 o más asalariados', 'porcentaje de los establecimientos', f_pct),
       'emil': ('Establecimientos por 1.000 habitantes', 'establecimientos por 1.000 habitantes', f_mil)}
for sec, (k, nom) in SECT.items(): IND[k] = (f'Establecimientos de {nom.lower()}' if k != 'eadm' else 'Establecimientos de administración pública, educación y sanidad', 'establecimientos', (lambda kk: lambda d: [d.get(kk, 0), 'dato'])(k))
NI = AUD['puntos'] - AUD['asignados_sin_incidencia']
PRO = {'fuente': 'Agregado propio a partir de IECA, Directorio de empresas y establecimientos con actividad económica en Andalucía, geolocalización a 1 de enero de 2024; contornos: INE, Secciones_2024',
       'organismo': 'Instituto de Estadística y Cartografía de Andalucía (IECA)', 'actividad': 'Directorio de empresas y establecimientos con actividad económica en Andalucía', 'licencia': 'CC BY 4.0',
       'agregado_propio': True, 'universo': 'Establecimientos de personas jurídicas con actividad económica: no incluye a los autónomos ni a otras personas físicas.',
       'referencia': '1 de enero de 2024', 'anios': [Y], 'niveles': A.LEVELS,
       'fichero_origen': '084-directorio-empresas-y-establecimientos-geolocalizacion-1-enero-2024.xlsx (hoja «2024», cabecera en la fila 12), sha256 ' + hashlib.sha256(open(R / 'crudo/directorio_2024.xlsx', 'rb').read()).hexdigest(),
       'contornos': 'INE, API OGC Features, colección WMS_INE_SECCIONES_G01:Secciones_2024, sin simplificar (CRS84 reproyectado a EPSG:25830), 462 secciones (TIPO SECCIONADO)',
       'auditoria': {'puntos_almeria': AUD['puntos'], 'asignados_sin_incidencia': AUD['asignados_sin_incidencia'], 'pct': AUD['pct'], 'fuera_de_toda_seccion': AUD['fuera'], 'en_varias_secciones': AUD['varias'], 'seccion_de_otro_municipio': AUD['otro_municipio'],
                     'regla': f'Las {NI} incidencias se listan en comprobaciones.json y no entran en ningún recuento (no se corrigen a mano).'},
       'agregados': 'Recuentos sumados exactamente a todos los niveles; porcentajes y tasas, después de sumar. Pertenencia de las secciones de 2024: la de datos/unidades.json o, si la sección ya no existe, la de su municipio; con la población sumada distinta de cpob 2024 de la unidad, no se calcula. No se mezcla con los totales municipales del Directorio en BADEA, que incluyen personas físicas.',
       'privacidad': 'Solo recuentos: ninguna razón social, domicilio ni punto individual.', 'consulta': '2026-12-13'}
res = {}
for k, (nom, uni, fn) in IND.items():
    vals = {}
    for lv in A.LEVELS:
        vals[lv] = {}
        for u, x in agg[lv].items():
            d, st = x[0], x[1]
            vals[lv][u] = [fn(d) if d else st]
    pro = dict(PRO, indicador=nom + ' (agregado propio)', unidad=uni)
    if k == 'emil': pro['aviso'] = 'El establecimiento se cuenta donde está y la población donde reside: en las secciones comerciales o de polígonos la cifra se dispara. Población: INE, Censo Anual de Población a 1 de enero de 2024 (cpob), de la misma sección o unidad.'
    if k == 'e10p': pro['derivado'] = 'Establecimientos con 10 o más asalariados (estratos de 10 a 19 y superiores) entre el total de establecimientos de personas jurídicas, por 100.'
    json.dump({'procedencia': pro, 'anios': [Y], 'valores': vals}, open(OUT / f'datos/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    res[k] = {lv: dict(C.Counter(v[0][1] for v in vals[lv].values())) for lv in vals}
tot = C.Counter()
for s in S24: tot.update(cnt[s])
json.dump({'totales_secciones': dict(tot), 'estados': res, 'control': dict(A.info), 'control_falla': A.dif, 'incidencias': AUD['detalle']}, open(R / 'informe_p6.json', 'w'), ensure_ascii=False, indent=1, default=str)
print(dict(tot)); print(A.info); print(A.dif[:10]); print(res['est']); print(res['emil']['seccion'])
