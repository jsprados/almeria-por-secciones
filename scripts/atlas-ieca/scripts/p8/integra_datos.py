"""P8 (1/2): monta sitio_final = base_2d38 + ficheros IECA; añade fuentes y ficheros al manifiesto y los controles a comprobaciones.json.
No existe scripts/manifiesto.py en el proyecto: el manifiesto se amplía aquí, sin tocar las entradas existentes.
Uso: python3 integra_datos.py BASE IECA SALIDA"""
import json, sys, shutil, hashlib, collections as C
from pathlib import Path
R = Path(__file__).resolve().parents[2]
BASE, IE, OUT = map(Path, sys.argv[1:4])
if OUT.exists(): shutil.rmtree(OUT)
shutil.copytree(BASE, OUT)
D = OUT / 'datos'; M = json.load(open(D / 'manifiesto.json')); CMP = json.load(open(D / 'comprobaciones.json'))
HOY = '2026-12-13'
rd = lambda p: json.load(open(p))
I2, I3, I4, I6 = rd(R / 'p2/informe_p2.json'), rd(R / 'p3/informe_p3.json'), rd(R / 'p4/informe_p4.json'), rd(R / 'p6/informe_p6.json')
EP = ['iact', 'iemp', 'ides', 'idld', 'ipld', 'ip60', 'ipco', 'ipaf', 'ipme', 'ipso', 'iemd', 'ianc', 'idnh', 'iesu', 'ifes']   # isol queda fuera (paso 5 de P2)
AL = [f'alq{t}_{m}' for t in 'cu' for m in ('m2', 'mes', 'sup', 'n')]
PA = [p for p, _, _ in I4['paises']]
SI = [f'{x}{p}' for p in PA for x in ('np', 'nd', 'ni', 'nq')] + ['lnmm', 'lnmp', 'lnpc', 'lnoc']
ES = ['est', 'e10p', 'emil', 'eserv', 'ecom', 'econ', 'eagr', 'eadm', 'ehos', 'eind', 'etra', 'eban', 'einf']
def cp(k):
    shutil.copy(IE / f'datos/{k}.json', D / f'{k}.json'); return rd(D / f'{k}.json')
def sha(k): return hashlib.sha256(open(D / f'{k}.json', 'rb').read()).hexdigest()
geo = lambda lv, y: M['geometria'][lv][str(y)]['fichero']
# ---------------- EPABRA
an = sorted(int(y) for y in I2['casado'])
cas = {str(y): {'seccionado': I2['casado'][str(y)]['seccionado'], 'fichero': geo('seccion', I2['casado'][str(y)]['seccionado']), 'ratio': I2['casado'][str(y)]['ratio'],
                'codigos_identicos': I2['casado'][str(y)]['seccionado'] == y} for y in an}
M['fuentes']['epabra'] = {'fuente': 'IECA, Explotación estadística del Padrón y registros administrativos de Andalucía (EPABRA), indicadores por secciones censales', 'organismo': 'IECA',
    'consultas': {str(y): [I2['medidas'][k][str(y)]['consulta'] for k in ('iemd', 'ipme', 'iact', 'ipso') if str(y) in I2['medidas'][k]] for y in an},
    'anios': an, 'ultimo': 2024, 'consulta': [HOY], 'aportado': [], 'agregado_propio': [], 'licencia': 'CC BY 4.0',
    'pie': 'Empleo y pensiones: IECA, EPABRA, indicadores por secciones censales, 2016 a 2024 (CC BY 4.0), consulta BADEA del 13 de diciembre de 2026',
    'casado': {'seccion': cas}, 'retenido': {'isol': 'Índice de soledad: falla la coherencia con la población que vive sola y la de 65 y más en 28 de 457 secciones de Almería y 993 de 6.003 de Andalucía (2024); queda fuera hasta que responda el IECA.'}}
for k in EP:
    d = cp(k); M['ficheros'][k] = {'fuente': 'epabra', 'tabla': ', '.join(str(v['consulta']) for v in d['procedencia']['consultas_badea'].values()), 'anios': d['anios'], 'agregado_propio': [], 'consulta': HOY, 'aportado': None}
# ---------------- alquiler
y3 = [2022, 2023, 2024]
M['fuentes']['alq'] = {'fuente': 'Ministerio de Vivienda y Agenda Urbana, SERPAVI, vía IECA, SIMA', 'organismo': 'IECA', 'consultas': {'seccion_distrito': {'2022': 104203, '2023': 113204, '2024': 121064}, 'municipio_provincia': [102084, 87775]},
    'anios': y3, 'ultimo': 2024, 'consulta': [HOY], 'aportado': [], 'agregado_propio': [], 'licencia': 'CC BY 4.0',
    'pie': 'Alquiler de vivienda: Ministerio de Vivienda y Agenda Urbana, Sistema Estatal de Referencia del Precio del Alquiler de Vivienda, vía IECA, SIMA, 2022 a 2024 (CC BY 4.0), consulta BADEA del 13 de diciembre de 2026',
    'casado': {lv: {str(y): {'seccionado': 2021, 'fichero': geo(lv, 2021), 'ratio': I3['casado'][f'{lv}_{y}']['ratio'], 'codigos_identicos': False} for y in y3} for lv in ('seccion', 'distrito')},
    'base': {'medida': 'inmuebles', 'minimo_ranking': [0, 25, 50, 250], 'base_pequena': 25}}
for k in AL:
    d = cp(k); M['ficheros'][k] = {'fuente': 'alq', 'tabla': '104203, 113204, 121064, 102084 y 87775', 'anios': y3, 'agregado_propio': [], 'consulta': HOY, 'aportado': None,
                                    'periodos_sin_valor': {'municipio': ['2022', '2023'], 'provincia': ['2022', '2023']}}
# ---------------- SIMA nacionalidad y lugar de nacimiento (Censo)
y6 = [2021, 2022, 2023, 2024, 2025, 2026]
casS = {lv: {str(y): {'seccionado': 2026 if y >= 2025 else y, 'fichero': M['fuentes']['censo']['casado'][lv][str(y)]['fichero'], 'ratio': I4['casado'].get(str(y), {}).get('ratio'), 'codigos_identicos': True} for y in y6[:-1]} for lv in ('seccion', 'distrito')}
M['fuentes']['sima'] = {'fuente': 'IECA, SIMA, explotación del Censo Anual de Población del INE por secciones censales', 'organismo': 'IECA', 'anios': y6[:-1], 'ultimo': 2025, 'consulta': [HOY], 'aportado': [],
    'agregado_propio': y6[:-1], 'licencia': 'CC BY 4.0', 'consultas': rd(IE / 'datos/np228.json')['procedencia']['consultas_badea'],
    'pie': 'Nacionalidad por país y lugar de nacimiento: IECA, SIMA, explotación del Censo Anual de Población, 2021 a 2025 (CC BY 4.0), consulta BADEA del 13 de diciembre de 2026',
    'casado': casS, 'decision': 'Nacidos en el extranjero: se mantiene el del INE (cnx); de SIMA, los países y las otras cuatro categorías de lugar de nacimiento (decisión del usuario, 13-12-2026).'}
for k in SI:
    d = cp(k); M['ficheros'][k] = {'fuente': 'sima', 'tabla': ', '.join(str(v) for v in d['procedencia']['consultas_badea'].values()), 'anios': y6, 'agregado_propio': y6[:-1], 'consulta': HOY, 'aportado': None,
                                    'periodos_sin_valor': {lv: ['2026'] for lv in d['valores']}}
# ---------------- SIMA Padrón 2016-2020 (fuente aparte)
IP = rd(R / 'p4/informe_p4_padron.json'); yp = [2016, 2017, 2018, 2019, 2020]
M['fuentes']['simap'] = {'fuente': 'IECA, SIMA, explotación del Padrón municipal por secciones censales', 'organismo': 'IECA', 'anios': yp, 'ultimo': 2020, 'consulta': [HOY], 'aportado': [], 'agregado_propio': yp, 'licencia': 'CC BY 4.0',
    'pie': 'Nacionalidad por país, Padrón: IECA, SIMA, explotación del Padrón municipal, 2016 a 2020 (CC BY 4.0), consulta BADEA del 13 de diciembre de 2026; no se encadena con el Censo',
    'casado': {lv: {str(y): {'seccionado': y, 'fichero': geo(lv, y), 'ratio': IP['casado'][str(y)]['ratio'], 'codigos_identicos': True} for y in yp} for lv in ('seccion', 'distrito')}}
for p in PA + ['ob']:
    d = cp(f'pp{p}'); M['ficheros'][f'pp{p}'] = {'fuente': 'simap', 'tabla': ', '.join(str(v) for v in d['procedencia']['consultas_badea'].values()), 'anios': yp, 'agregado_propio': yp, 'consulta': HOY, 'aportado': None}
# ---------------- establecimientos (agregado propio)
casE = {lv: {'2024': {'seccionado': 2024, 'fichero': geo(lv, 2024), 'ratio': 100.0, 'codigos_identicos': True}} for lv in ('seccion', 'distrito')}
M['fuentes']['est'] = {'fuente': 'Agregado propio a partir del Directorio de empresas y establecimientos con actividad económica en Andalucía (IECA), geolocalización a 1 de enero de 2024', 'organismo': 'IECA',
    'anios': [2024], 'ultimo': 2024, 'consulta': [HOY], 'aportado': [], 'agregado_propio': [2024], 'licencia': 'CC BY 4.0',
    'pie': 'Actividad económica: agregado propio a partir del Directorio de empresas y establecimientos con actividad económica en Andalucía (IECA), 1 de enero de 2024 (CC BY 4.0), con los contornos Secciones_2024 del INE',
    'casado': casE}
for k in ES:
    d = cp(k); M['ficheros'][k] = {'fuente': 'est', 'tabla': 'Directorio 2024', 'anios': [2024], 'agregado_propio': [2024], 'consulta': HOY, 'aportado': None}
# ---------------- comprobaciones
P1 = (R / 'INFORME_P1.md').read_text(encoding='utf-8')
CMP['ieca'] = {
 'cliente': {'pruebas': '8 de 8 pruebas contra la API real (tests/test_badea.py)', 'informe': 'INFORME_P1.md', 'catalogo': 'config/ieca_consultas.yaml: 169 consultas del Anexo A, 0 errores de metainformación'},
 'epabra': {'casado': I2['casado'], 'estados_2024': {k: I2['estados'][k].get('2024') for k in EP}, 'coherencia_fichero_espacial': {k: {a: v['distintas'] for a, v in I2['coherencia_shp'][k].items()} for k in EP},
            'isol': I2['isol'], 'topes': 'p2/topes_andalucia.json (los 16 controles de 2024 del usuario coinciden)', 'sin_medida': I2['sin_medida']},
 'alquiler': {'casado': I3['casado'], 'serpavi_2024': 'Renta, cuantía, superficie y número de inmuebles de 121064 = base SERPAVI 2011-2024 en 450 de 450 secciones (mediana «M»); provincia 2024 y Almería capital, iguales.',
              'control_distrito_0401301_2024': I3['control_distrito_0401301_2024'], 'suma_inmuebles_colectiva_2024': 'Las secciones suman 20.668 inmuebles de vivienda colectiva, el valor provincial de 102084.',
              'municipio_2022_2023': 'Las consultas 102084 y 87775 solo publican 2024.', 'marcas': I3['marcas']},
 'sima': {'casado': I4['casado'], 'totales': I4['totales'], 'paises': I4['paises'], 'control_agregado': I4['control_agregado'], 'control_falla': I4['control_falla'],
          'control_ine': 'Población total y nacionalidad marroquí iguales al Censo del INE (66475) en todas las secciones de 2021 a 2025; nacidos en el extranjero: SIMA supera al INE (66474) en 65 a 72 secciones por año (+101 a +122 personas), por eso se usa el del INE.'},
 'padron': {'casado': IP['casado'], 'poblacion_provincia': IP['poblacion_provincia'], 'totales_provincia': IP['totales_provincia']},
 'itaepa': rd(R / 'p5/coherencia_p5.json'),
 'establecimientos': {'auditoria': {k: v for k, v in rd(R / 'p6/auditoria.json').items() if k != 'detalle'}, 'incidencias': I6['incidencias'], 'totales': I6['totales_secciones'], 'control': I6['control'], 'control_falla': I6['control_falla']},
}
json.dump(M, open(D / 'manifiesto.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(CMP, open(D / 'comprobaciones.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('ficheros', len(EP) + len(AL) + len(SI) + len(ES) + len(PA), 'total', sum(1 for _ in OUT.rglob('*') if _.is_file()))
