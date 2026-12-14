"""P08 · Salud. Transcripción de las fuentes y contraste.
Fuente A: Orden de 7 de junio de 2002 (BOJA 70, 15/06/2002), Anexo I, provincia de Almería (pp. 10.369-10.370; imagen, transcrita a vista
  desde el PDF oficial https://www.juntadeandalucia.es/boja/2002/70/d6.pdf, consultado 2026-12-08 con Chrome).
Fuente B: Orden de 17 de junio de 2020 (BOJA 119, 23/06/2020), Anexo (sustituye el Anexo II de 2002): distritos y ZBS de Almería
  (texto extraído con pdf.js de https://juntadeandalucia.es/boja/2020/119/BOJA20-119-00008-6488-01_00173857.pdf).
Fuente C: PDF aportado por Juanse = SAS, «Mapa de Atención Primaria de Salud de Andalucía», Almería, pp. 31-39 (metadatos: creado 2003-09-15,
  modificado 2004-07-20); mismo fichero que publica el SAS en .../2020/MapaAPAlmeria.pdf (14 páginas y metadatos idénticos).
Uso: python3 -I p08_fuentes.py TEXTO_PDF SALIDA.json"""
import json, sys, re, unicodedata
TXT, OUT = sys.argv[1:3]
# A: Anexo I de 2002, tal como lo escribe el BOJA (orden y grafía de la fuente)
ANEXO_I = {
 'Adra': ['Adra'],
 'Albox': ['Albánchez', 'Albox', 'Arboleas', 'Cantoria', 'Cóbdar', 'Oria', 'Partaloa'],
 'Almería': ['Almería'],
 'Alto Andarax': ['Alboloduy', 'Alhabia', 'Alhama de Almería', 'Alicún', 'Almócita', 'Alsodux', 'Beires', 'Bentarique', 'Canjáyar', 'Huécija',
                  'Illar', 'Instinción', 'Ohanes', 'Padules', 'Rágol', 'Santa Cruz', 'Terque'],
 'Bajo Andarax': ['Benahadux', 'Gádor', 'Huércal de Almería', 'Pechina', 'Rioja', 'Santa Fe de Mondújar', 'Viator'],
 'Berja': ['Alcolea', 'Bayárcal', 'Berja', 'Dalias', 'Fondón', 'Láujar de Andarax', 'Paterna del Río'],
 'Carboneras': ['Carboneras'],
 'Cuevas de Almanzora': ['Cuevas del Almanzora'],
 'El Ejido': ['Ejido (El)'],
 'Huércal-Overa': ['Huércal-Overa', 'Pulpí', 'Taberno', 'Zurgena'],
 'Los Vélez': ['Chirivel', 'María', 'Vélez-Blanco', 'Vélez-Rubio'],
 'Mármol': ['Chercos', 'Fines', 'Laroya', 'Líjar', 'Macael', 'Olula del Río', 'Purchena', 'Sierro', 'Somontín', 'Suflí', 'Urrácal'],
 'Níjar': ['Níjar'],
 'Río Nacimiento': ['Abla', 'Abrucena', 'Fiñana', 'Gérgal', 'Nacimiento', 'Olula de Castro', 'Tres Villas (Las)'],
 'Roquetas de Mar': ['Enix', 'Félix', 'Roquetas de Mar'],
 'Serón': ['Alcóntar', 'Armuña de Almanzora', 'Bacares', 'Bayarque', 'Lúcar', 'Serón', 'Tíjola'],
 'Sorbas': ['Benizalón', 'Lubrín', 'Lucainena de las Torres', 'Sorbas', 'Uleila del Campo'],
 'Tabernas': ['Alcudia de Monteagud', 'Benitagla', 'Castro de Filabres', 'Senés', 'Tabernas', 'Tahal', 'Turrillas', 'Velefique'],
 'Vera': ['Antas', 'Bédar', 'Gallardos (Los)', 'Garrucha', 'Mojácar', 'Turre', 'Vera'],
 'Vícar': ['Mojonera (La)', 'Vícar'],
}
# B: Anexo de 2020, provincia de Almería (orden de la fuente)
ANEXO_2020 = [
 {'distrito': 'Almería', 'ags': None, 'zbs': ['Tabernas', 'Sorbas', 'Río Nacimiento', 'Níjar', 'Carboneras', 'Bajo Andarax', 'Alto Andarax', 'Almería']},
 {'distrito': 'Levante-Alto Almanzora', 'ags': 'Área de Gestión Sanitaria Norte de Almería',
  'zbs': ['Vera', 'Serón', 'Mármol', 'Los Vélez', 'Huércal-Overa', 'Cuevas del Almanzora', 'Albox']},
 {'distrito': 'Poniente de Almería', 'ags': None, 'zbs': ['Vícar', 'Roquetas de Mar', 'El Ejido', 'Berja', 'Adra']},
]
# C: PDF del SAS, páginas 35, 37 y 39: listas numeradas por distrito, transcritas del texto extraído con pdftotext -layout
#    (fuentes/mapa_ap_almeria_pdf_texto.txt); se comprueba abajo que cada municipio transcrito aparece en ese texto.
PDF = {
 'Levante-Alto Almanzora': {
  'Los Vélez': ['Chirivel', 'María', 'Vélez–Blanco', 'Vélez–Rubio'],
  'Serón': ['Alcóntar', 'Armuña de Almanzora', 'Bacares', 'Bayarque', 'Lúcar', 'Serón', 'Tíjola'],
  'Mármol': ['Chercos', 'Fines', 'Laroya', 'Líjar', 'Macael', 'Olula del Río', 'Purchena', 'Sierro', 'Somontín', 'Suflí', 'Urrácal'],
  'Albox': ['Albánchez', 'Albox', 'Arboleas', 'Cantoria', 'Cóbdar', 'Oria', 'Partaloa'],
  'Huércal–Overa': ['Huércal–Overa', 'Pulpí', 'Taberno', 'Zurgena'],
  'Cuevas de Almanzora': ['Cuevas del Almanzora'],
  'Vera': ['Antas', 'Bédar', 'Los Gallardos', 'Garrucha', 'Mojácar', 'Turre', 'Vera']},
 'Almería': {
  'Almería': ['Almería'],
  'Bajo Andarax': ['Benahadux', 'Gádor', 'Huércal de Almería', 'Pechina', 'Rioja', 'Santa Fe de Mondújar', 'Viator'],
  'Alto Andarax': ['Alboloduy', 'Alhabia', 'Alhama de Almería', 'Alicún', 'Almócita', 'Alsodux', 'Beires', 'Bentarique', 'Canjáyar', 'Huécija',
                   'Illar', 'Instinción', 'Ohanes', 'Padules', 'Rágol', 'Santa Cruz', 'Terque'],
  'Río Nacimiento': ['Abla', 'Abrucena', 'Fiñana', 'Gérgal', 'Nacimiento', 'Olula de Castro', 'Las Tres Villas'],
  'Tabernas': ['Alcudia de Monteagud', 'Benitagla', 'Castro de Filabres', 'Senés', 'Tabernas', 'Tahal', 'Turrillas', 'Velefique'],
  'Sorbas': ['Benizalón', 'Lubrín', 'Lucainena de las Torres', 'Sorbas', 'Uleila del Campo'],
  'Carboneras': ['Carboneras'],
  'Níjar': ['Níjar']},
 'Poniente de Almería': {
  'Adra': ['Adra'],
  'Berja': ['Alcolea', 'Bayárcal', 'Berja', 'Dalías', 'Fondón', 'Laujar de Andarax', 'Paterna del Río'],
  'Roquetas de Mar': ['Enix', 'Félix', 'Roquetas de Mar'],
  'Vícar': ['La Mojonera', 'Vícar'],
  'El Ejido': ['El Ejido']},
}
t = open(TXT, encoding='utf-8').read()
falta = [m for d in PDF.values() for ms in d.values() for m in ms if m not in t]
assert not falta, falta
print('PDF: distritos', len(PDF), 'zonas', sum(len(d) for d in PDF.values()), 'municipios', sum(len(ms) for d in PDF.values() for ms in d.values()))
json.dump({'anexo_I_2002': ANEXO_I, 'anexo_2020': ANEXO_2020, 'pdf_sas': PDF}, open(OUT, 'w'), ensure_ascii=False, indent=1)
