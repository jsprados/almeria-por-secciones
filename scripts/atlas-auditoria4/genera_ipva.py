"""Índice de Precios de Vivienda en Alquiler (IPVA, INE, operación 432), base 2015 = 100.
Tablas: 59058 (provincia), 59060 (municipios de más de 10.000 habitantes), 59061 (distritos de las capitales).
Serie «Total» (general), años 2015 a 2024. Dos indicadores: ipva (índice) e ipvav (variación anual, %).
Valor publicado por el INE en cada nivel; no se agrega (un índice encadenado no se combina sin sus ponderaciones).
Un año sin valor en la tabla queda «sin_dato». Casado: códigos INE como texto; municipio con municipio_lim2026,
distrito con distrito_2026 (los 8 distritos de Almería capital no cambian de contorno de 2014 a 2026,
datos/cambios_seccionado.json).
Uso: python3 -I genera_ipva.py CRUDOS DATOS SALIDA"""
import json, os, sys, hashlib, datetime, collections
CR, DATOS, OUT = sys.argv[1:4]
ANIOS = list(range(2015, 2025))
TAB = {'provincia': ('59058', 'Provincias'), 'municipio': ('59060', 'Municipios'), 'distrito': ('59061', 'Distritos')}
TIPO = {'ipva': 'Índice', 'ipvav': 'Variación anual'}
G = lambda n: {f['properties']['c'] for f in json.load(open(os.path.join(DATOS, '..', 'geo', n), encoding='utf-8'))['features']}
dib = {'municipio': G('municipio_lim2026.json'), 'distrito': G('distrito_2026.json'), 'provincia': {'04'}}
val = {k: {} for k in TIPO}
casado, sha = {}, {}
for nv, (t, var) in TAB.items():
    f = os.path.join(CR, f'{t}.json')
    sha[t] = hashlib.sha256(open(f, 'rb').read()).hexdigest()
    cods = set()
    for x in json.load(open(f, encoding='utf-8')):
        md = {m['T3_Variable']: (m['Nombre'], m.get('Codigo')) for m in x['MetaData']}
        if var not in md or not str(md[var][1]).startswith('04'): continue
        if md.get('Tamaño de la vivienda', ('',))[0] != 'Total' and md.get('Tipo de vivienda', ('Total',))[0] != 'Total': continue
        if 'Tamaño de la vivienda' not in md: continue  # 59058: la serie general va con «Tamaño de la vivienda: Total»
        k = next(k for k, n in TIPO.items() if md['Tipo de dato'][0] == n)
        c = md[var][1]; cods.add(c)
        por = {o['Anyo']: o['Valor'] for o in x['Data']}
        val[k].setdefault(nv, {})[c] = [[por[y], 'dato'] if por.get(y) is not None else [None, 'sin_dato', 'el INE no publica valor de ese año'] for y in ANIOS]
    cas = sorted(cods & dib[nv])
    casado[nv] = {'tabla': t, 'en_datos': len(cods), 'en_geometria': len(dib[nv]), 'casadas': len(cas),
                  'sin_casar_datos': sorted(cods - dib[nv]), 'ratio_datos': round(100 * len(cas) / len(cods), 2)}
hoy = datetime.date.today().isoformat()
TXT = {'ipva': ('Índice de Precios de Vivienda en Alquiler (general)', 'índice, base 2015 = 100'),
       'ipvav': ('Índice de Precios de Vivienda en Alquiler (general), variación anual', 'porcentaje')}
os.makedirs(OUT, exist_ok=True)
for k, (ind, uni) in TXT.items():
    cob = {nv: {str(y): sum(1 for r in v.values() if r[i][1] == 'dato') for i, y in enumerate(ANIOS)} for nv, v in val[k].items()}
    d = {'procedencia': {
        'fuente': 'INE, Índice de Precios de Vivienda en Alquiler (IPVA), base 2015', 'organismo': 'INE', 'operacion': 432,
        'tabla': '59058, 59060, 59061', 'tablas': {nv: TAB[nv][0] for nv in TAB}, 'indicador': ind, 'unidad': uni,
        'serie': 'General: «Tamaño de la vivienda» Total', 'niveles': ['provincia', 'municipio', 'distrito'], 'anios': ANIOS,
        'consulta': hoy, 'fichero_origen': 'https://www.ine.es/jaxiT3/files/t/es/json/<tabla>.json', 'sha256_crudos': sha,
        'universo': 'El INE publica municipios de más de 10.000 habitantes y los distritos de los municipios capitales de provincia; la tabla también da 2013 y 2014, fuera de la serie de la página.',
        'agregados': 'No se agrega: el índice de un ámbito no sale de los de sus partes sin las ponderaciones del INE; cada nivel lleva el valor que publica el INE.',
        'casado': 'Municipio con los límites de 2026; distrito con el seccionado de 2026: los 8 distritos de Almería capital tienen el mismo contorno en todos los seccionados de 2014 a 2026 (datos/cambios_seccionado.json).',
        'control_casado': casado, 'cobertura': cob,
        'calculado': 'scripts/atlas-auditoria4/genera_ipva.py, ' + hoy},
        'anios': ANIOS, 'valores': val[k]}
    json.dump(d, open(os.path.join(OUT, f'{k}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(k, {nv: len(v) for nv, v in val[k].items()}, cob)
print(json.dumps(casado, ensure_ascii=False))
