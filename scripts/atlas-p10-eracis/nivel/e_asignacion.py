"""ERACIS: asignación sección (seccionado 2026) -> zona desfavorecida, con fuente y regla por zona, y controles de población.
Uso: python3 -I e_asignacion.py SITIO TRAM04 BARRIOS_CSV ROQUETAS_CSV SALIDA.json
  SITIO: copia de la página (datos/, geo/); TRAM04: líneas de la provincia 04 del fichero TRAM del callejero del INE a 31-12-2025
  (caj_esp_012026.zip, TRAM.D251231.G260303); BARRIOS_CSV: atlas-barrios/salida/tabla_secciones_barrios.csv;
  ROQUETAS_CSV: atlas-p10-eracis/roquetas_secciones_2018.csv.
Reglas (decisión de Juanse, 19-12-2026: reconstruir las 11 zonas):
  - Cada sección entra entera o no entra. Sección partida: entra si la zona reúne la mayoría de su población (si la fuente la da),
    de su superficie en el mapa del plan o de sus tramos del callejero, en ese orden de preferencia; la regla usada se anota.
  - Lo que la fuente incluye y no se puede situar en ninguna sección queda declarado como «fuera».
"""
import json, sys, csv, collections
SITIO, TRAM, BCSV, RCSV, OUT = sys.argv[1:6]
U = json.load(open(f'{SITIO}/datos/unidades.json'))['unidades']
CP = json.load(open(f'{SITIO}/datos/cpob.json'))['valores']['seccion']; YC = json.load(open(f'{SITIO}/datos/cpob.json'))['anios']
pob = lambda s, y: (CP.get(s) or [[None]] * 6)[YC.index(y)][0]
# callejero: tramos por sección y entidad singular (columnas 111-135) y núcleo o diseminado (136-160)
T = collections.defaultdict(collections.Counter)
for l in open(TRAM, encoding='latin-1'):
    T[l[:10]][l[110:135].strip()] += 1
def cuota(s, ents): t = sum(T[s].values()); return round(sum(T[s][e] for e in ents) / t, 3) if t else None
BAR = collections.defaultdict(list)
for r in csv.DictReader(open(BCSV)): BAR[r['unidad_codigo']].append(r)
ROQ = {r['seccion']: r for r in csv.DictReader(open(RCSV))}
Z = {}
def zona(cod, mun, nombre, fuente, regla, secciones, fuera=None, control=None, nota=None):
    Z[cod] = dict(codigo=cod, municipio=mun, zona=nombre, fuente=fuente, regla=regla, secciones=secciones, fuera=fuera, control=control, nota=nota)
# Almería capital: barrios del atlas (plano de Wikimedia Commons), por el nombre de los barrios que enumera el plan local 2024-2027
def bsec(*bs):
    out = {}
    for b in bs:
        for r in BAR[b]: out[r['CUSEC']] = {'regla': f"barrio {r['unidad']} del atlas ({r['estado']}, {float(r['cuota_barrio_principal']):.0%} de su superficie en el plano en ese barrio)".replace('%', ' %')}
    return out
PLAN_ALM = 'Plan local de intervención en zonas desfavorecidas 2024-2027, Ayuntamiento de Almería (apartados 2.1 a 2.4)'
REG_ALM = 'la zona se nombra por sus barrios; secciones del barrio o barrios del atlas con ese nombre (asignación del nivel barrio, regla de superficie)'
zona('ZD040131', '04013', 'Araceli-Piedras Redondas-Los Almendros', PLAN_ALM, REG_ALM, bsec('BA12', 'BA17', 'BA15'))
zona('ZD040132', '04013', 'El Puche', PLAN_ALM, REG_ALM, bsec('BA30'))
zona('ZD040133', '04013', 'Fuentecica-Quemadero', PLAN_ALM, REG_ALM, bsec('BA25'))
zona('ZD040134', '04013', 'La Chanca-Pescadería', PLAN_ALM, REG_ALM, bsec('BA10'))
# El Ejido: II Plan local 2024, mapas 1 a 3 y tabla 4 (padrón municipal, enero de 2024)
PLAN_EJ = 'II Plan local de intervención en zonas desfavorecidas de El Ejido (ERACIS+), 2024: mapas 1 a 3 y tablas 1 y 4 (padrón municipal, enero de 2024)'
EJC = ['0490201004', '0490201006', '0490201017', '0490201023', '0490201027', '0490201030', '0490201033', '0490201034']
zona('ZD049021', '04902', 'El Ejido Centro', PLAN_EJ,
     'secciones con la mayor parte de sus calles dentro del contorno del mapa 1 (calles del callejero del INE leídas sobre el mapa)',
     {s: {'regla': 'mapa 1: mayoría de sus calles dentro del contorno'} for s in EJC},
     fuera={'texto': 'franjas de 0490201049 (entre Menéndez Pelayo y Zorrilla) y 0490201005 (junto a la iglesia) dentro del contorno, minoritarias en su sección'},
     control={'fuente': 'padrón municipal, enero de 2024 (tabla 4 del plan)', 'valor': 15578, 'anio_cap': 2024})
NOR = ['0490201011', '0490201012', '0490201029']
zona('ZD049022', '04902', 'Las Norias-San Agustín', PLAN_EJ,
     'núcleos de Las Norias y San Agustín: secciones cuya entidad singular mayoritaria en el callejero es Las Norias o San Agustín (mapa 2)',
     {**{s: {'regla': f'callejero: {cuota(s, ["NORIAS (LAS)"]):.0%} de los tramos en Las Norias'.replace('%', ' %')} for s in NOR},
      '0490201013': {'regla': f'callejero: {cuota("0490201013", ["SAN AGUSTÍN"]):.0%} de los tramos en San Agustín'.replace('%', ' %')}},
     fuera={'texto': 'la «parte del barrio de Santo Domingo» del núcleo de El Ejido que el plan incluye sin dibujarla, y la parte de Las Norias en 0490201010 (27 de 106 tramos; mayoría de Santa María del Águila)',
            'pob_plan_nucleos': {'Las Norias': 8913, 'San Agustín': 2975}},
     control={'fuente': 'padrón municipal, enero de 2024 (tabla 4 del plan)', 'valor': 17246, 'anio_cap': 2024})
zona('ZD049023', '04902', 'Pampanico (100 viviendas)', PLAN_EJ,
     'núcleos de Pampanico y Tarambana: la sección cuyas entidades singulares en el callejero son solo Pampanico y Tarambana (mapa 3)',
     {'0490201001': {'regla': f'callejero: {cuota("0490201001", ["PAMPANICO", "TARAMBANA"]):.0%} de los tramos en Pampanico y Tarambana'.replace('%', ' %')}},
     fuera={'texto': 'la «parte del barrio de Ejido Norte» que el plan incluye sin dibujarla aparte'},
     control={'fuente': 'padrón municipal, enero de 2024 (tabla 4 del plan; = núcleos de Pampanico 1.190 y Tarambana 1.135 de la tabla 1)', 'valor': 2325, 'anio_cap': 2024})
# Níjar: plan local ERACIS+ 2024-2028 (firmado 10-5-2024): núcleo de El Barranquete y diseminados
zona('ZD040661', '04066', 'El Barranquete', 'Plan local de intervención en zonas desfavorecidas ERACIS+ de Níjar, 2024-2028 (firmado el 10-5-2024): mapa de delimitación, callejero y población',
     'entidad singular El Barranquete; la sección que la contiene entra por mayoría de población (1.300 de sus 1.973 habitantes en 2023)',
     {'0406603002': {'regla': f'mayoría de población: El Barranquete, 1.300 hab. (INE 2023, según el plan) de 1.973 en la sección (Censo Anual 2023); {cuota("0406603002", ["BARRANQUETE (EL)"]):.0%} de los tramos del callejero'.replace('%', ' %')}},
     fuera={'texto': 'la sección incluye también Pujaire, Ruescas y El Nazareno'},
     control={'fuente': 'INE 2023 según el plan (1.300 personas, 43 % en el núcleo)', 'valor': 1300, 'anio_cap': 2023})
# Roquetas de Mar: I Plan local (15-11-2018), anexo XIV: lista de secciones con población en la zona; el II Plan 2024-2028 no trae sus anexos 3 y 4
ROQS = {s: {'regla': f"lista del I Plan (2018): {int(r['pob_zona'])} de {int(r['pob_seccion'])} habitantes de la sección en la zona ({float(r['cuota']):.0%})".replace('%', ' %')} for s, r in ROQ.items() if r['mayoria'] == '1'}
zona('ZD040791', '04079', 'Ctra. La Mojonera-Roquetas', 'I Plan local de intervención en zonas desfavorecidas de Roquetas de Mar (firmado el 15-11-2018), anexo XIV; el II Plan 2024-2028 describe la misma zona con texto',
     'secciones de la lista del plan en las que la zona reúne la mayoría de su población', ROQS,
     fuera={'texto': 'parte en la zona de 5 secciones de la lista en las que es minoritaria', 'secciones': {s: int(r['pob_zona']) for s, r in ROQ.items() if r['mayoria'] == '0'}},
     control={'fuente': 'padrón municipal del anexo XIV (2018)', 'valor': sum(int(r['pob_zona']) for r in ROQ.values()), 'cubierta_por_mayoria': sum(int(r['pob_zona']) for r in ROQ.values() if r['mayoria'] == '1')},
     nota='La lista es de 2018 y se aplica al seccionado de 2026: las 10 secciones conservan su código.')
# Vícar: reformulación del plan local (ERACIS+, 28-6-2024): zona nombrada La Gangosa-Vistasol; datos por la unidad poblacional La Gangosa
GAN = ['0410201001', '0410201006', '0410201007', '0410201010']
zona('ZD041021', '04102', 'La Gangosa-Vistasol', 'Reformulación del Plan local de intervención en zonas desfavorecidas «La Gangosa-Vistasol», Vícar (ERACIS+, 28-6-2024): tabla I (nomenclátor 2024)',
     'entidad singular La Gangosa (Vistasol es parte de su núcleo): secciones cuya entidad mayoritaria en el callejero es La Gangosa',
     {s: {'regla': f'callejero: {cuota(s, ["GANGOSA (LA)"]):.0%} de los tramos en La Gangosa'.replace('%', ' %')} for s in GAN},
     fuera={'texto': 'la parte de La Gangosa en 0410201013 (22 de 96 tramos; mayoría de Barrio de Archilla)'},
     control={'fuente': 'nomenclátor 2024 según el plan (La Gangosa, 10.167 personas)', 'valor': 10167, 'anio_cap': 2024},
     nota='Supuesto: la zona es la entidad singular La Gangosa entera; el plan no dibuja contorno.')
# La Mojonera: sin plan local aportado; la Estrategia y la Orden de 2023 nombran la zona por la entidad singular Venta del Viso
zona('ZD049031', '04903', 'Venta del Viso', 'Estrategia ERACIS (2018), anexo I, y Orden de 15-11-2023, anexo I: nombre de la zona; sin plan local aportado',
     'entidad singular Venta del Viso: la sección cuya entidad mayoritaria en el callejero es Venta del Viso',
     {'0490301001': {'regla': f'callejero: {cuota("0490301001", ["VENTA DEL VISO"]):.0%} de los tramos en Venta del Viso'.replace('%', ' %')}},
     nota='Sin plan local: la delimitación sale solo del nombre de la zona.')
# controles
for z in Z.values():
    ss = list(z['secciones'])
    for s in ss: assert U.get(s, {}).get('l') == 'seccion' and U[s]['m'] == z['municipio'], (z['codigo'], s)
    z['pob_cap'] = {str(y): (sum(pob(s, y) for s in ss) if all(pob(s, y) is not None for s in ss) else None) for y in YC}
    c = z['control']
    if c and c.get('anio_cap'):
        v = z['pob_cap'][str(c['anio_cap'])]; c['cap'] = v; c['ratio_pct'] = round(100 * v / c['valor'], 1) if v else None
todas = [s for z in Z.values() for s in z['secciones']]; assert len(todas) == len(set(todas)), 'sección en dos zonas'
json.dump({'callejero': 'INE, callejero del censo electoral a 31-12-2025 (caj_esp_012026.zip, TRAM.D251231.G260303)', 'zonas': Z}, open(OUT, 'w'), ensure_ascii=False, indent=1)
for z in Z.values():
    print(z['codigo'], z['zona'], len(z['secciones']), 'CAP2026', z['pob_cap']['2026'], 'control', (z['control'] or {}).get('valor'), (z['control'] or {}).get('cap'), (z['control'] or {}).get('ratio_pct'))
print('secciones', len(todas))
