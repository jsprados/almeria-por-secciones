"""P10 ERACIS. Genera datos/agrupaciones_desactivadas.json: registro de agrupaciones territoriales que la página
muestra desactivadas, con su motivo. Primera entrada: zonas desfavorecidas de la ERACIS en Almería.
Fuentes leídas el 18-12-2026 (ver scripts/atlas-p10-eracis/INFORME_P10_ERACIS.md en el proyecto):
 - Estrategia (Acuerdo de 28-8-2018, BOJA 172 de 5-9-2018), documento ESTRATEGIA_ZONAS_2018_01_24.pdf, anexo de indicadores
   (población de cada zona, Censo 2011).
 - Orden de 15-11-2023 (BOJA extraordinario 25 de 16-11-2023), anexo I: código, municipio, entidad local y zona.
 - Planes locales de intervención de cada municipio (enlaces abajo).
Uso: python3 -I build_eracis.py <salida.json>"""
import json, sys
Z = [
 ('040131','04013','Ayto. Almería','Araceli-Piedras Redondas-Los Almendros',8820),
 ('040132','04013','Ayto. Almería','El Puche',13255),
 ('040133','04013','Ayto. Almería','Fuentecica-Quemadero',12265),
 ('040134','04013','Ayto. Almería','La Chanca-Pescadería',11170),
 ('049021','04902','Ayto. El Ejido','El Ejido Centro',14610),
 ('049022','04902','Ayto. El Ejido','Las Norias-San Agustín',14175),
 ('049023','04902','Ayto. El Ejido','Pampanico (100 viviendas)',4480),
 ('049031','04903','Diputación de Almería','Venta del Viso',8475),
 ('040661','04066','Ayto. Níjar','El Barranquete',12390),
 ('040791','04079','Ayto. Roquetas de Mar','Ctra. La Mojonera-Roquetas',12990),
 ('041021','04102','Ayto. Vícar','La Gangosa-Vistasol',11430)]
P = {
 '04013': dict(plan='Plan local de intervención en zonas desfavorecidas 2024-2027 (aprobado en Junta de Gobierno Local el 24-5-2024; el anterior es de 2018)',
   url='https://almeriaciudad.es/uploads/media/document/plan-local-de-intervencion-en-zonas-desfavorecidas..pdf',
   delimitacion='texto', nota='Límites descritos con texto (río, vía férrea, carreteras, cerro, puerto); sin secciones ni calles.'),
 '04902': dict(plan='Plan local de intervención en zonas desfavorecidas 2024 (el anterior es de 2019)',
   url='https://serviciossociales.elejido.es/wp-content/uploads/2024/08/Definitivo-PLZD.pdf',
   delimitacion='mapa', nota='Un mapa por zona con el contorno sobre el callejero; dice que explotó el padrón por secciones, pero no da sus códigos.'),
 '04903': dict(plan=None, url=None, delimitacion='sin_plan',
   nota='No se ha localizado plan local publicado. La Diputación desistió de la convocatoria de 2018; la Orden de 2023 le asigna la zona.'),
 '04066': dict(plan='Plan local de intervención en zonas desfavorecidas ERACIS+ 2024-2028',
   url='https://nijar.es/wp-content/uploads/2026/02/PLAN-LOCAL-DE-INTERVENCION-EN-ZONAS-DESFAVORECIDAS.pdf',
   delimitacion='mapa', nota='Mapa y callejero del núcleo de El Barranquete, entre las ramblas del Hornillo y del Artal; sin secciones.'),
 '04079': dict(plan='1.er Plan local de intervención en zonas desfavorecidas (firmado el 15-11-2018), anexo XIV',
   url='https://roquetasdemar.es/sites/default/files/2025-05/Anexos.pdf',
   delimitacion='secciones', nota='Lista 15 secciones del seccionado de 2018 (15 de 15 casadas), varias solo en parte: la zona se trazó por sección, distrito y vía.'),
 '04102': dict(plan='Plan local ERACIS 2018-2022 y ERACIS+ 2024-2028', url=None, delimitacion='no_accesible',
   nota='Los documentos enlazados desde la web municipal devolvían error 404 el 18-12-2026.')}
MUN = {'04013':'Almería','04902':'El Ejido','04903':'La Mojonera','04066':'Níjar','04079':'Roquetas de Mar','04102':'Vícar'}
out = {
 'procedencia': {
  'organismo': 'Junta de Andalucía, Consejería de Inclusión Social, Juventud, Familias e Igualdad',
  'fuentes': ['Estrategia Regional Andaluza para la Cohesión e Inclusión Social. Intervención en zonas desfavorecidas (ERACIS), Acuerdo de 28 de agosto de 2018, BOJA 172 de 5-9-2018; documento de la Estrategia, anexo de indicadores',
              'Orden de 15 de noviembre de 2023, BOJA extraordinario 25 de 16-11-2023, anexo I (ERACIS+)',
              'Acuerdo de 14 de noviembre de 2023, BOJA 236 de 12-12-2023 (vigencia)',
              'Planes locales de intervención en zonas desfavorecidas de cada municipio'],
  'consulta': '2026-12-18', 'generado_por': 'scripts/atlas-p10-eracis/build_eracis.py',
  'nota': 'Población de cada zona: la del área estadística de la Estrategia (Censo 2011), que la propia Estrategia declara más amplia que la zona. No se pinta ni se agrega.'},
 'agrupaciones': [{
  'id': 'eracis', 'nombre': 'Zonas desfavorecidas (ERACIS)', 'estado': 'desactivado',
  'motivo': 'La Junta de Andalucía no publica qué secciones forman cada zona, y de los planes locales solo el de Roquetas de Mar las lista (1 de 11 zonas).',
  'regla': 'Como el barrio: el nivel solo se activa con una asignación sección-zona de fuente citada para todas las zonas, o con las que falten declaradas.',
  'zonas': [dict(codigo=c, municipio=m, municipio_nombre=MUN[m], entidad=e, zona=n, pob_censo2011=p, delimitacion=P[m]['delimitacion']) for c,m,e,n,p in Z],
  'planes': [dict(municipio=m, municipio_nombre=MUN[m], **P[m]) for m in P]}]}
json.dump(out, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
print('zonas', len(out['agrupaciones'][0]['zonas']), 'con secciones', sum(z['delimitacion']=='secciones' for z in out['agrupaciones'][0]['zonas']))
