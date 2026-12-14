"""P08 · Asignación municipio -> partido judicial (Almería) y contraste de fuentes.
Uso: python3 p08_asignacion.py BASE FUENTES.json AGRUPACIONES.xlsx SALIDA.json
Regla: Anexo I de la Ley 38/1988 (BOE), con la corrección de la Ley 3/1992 (Cóbdar al 8), Balanegra al partido de Berja
(Orden JUS/225/2016, art. 4.3.a Ley 38/1988) y Darrical retirado (incorporado a Alcolea, mismo partido).
Unión por código INE (columna CM del anexo = 04 + CM a tres cifras), comprobada contra el nombre con una tabla de alias explícita."""
import json, sys, re, unicodedata, collections, openpyxl
BASE, FJ, XL, OUT = sys.argv[1:5]
U = json.load(open(f'{BASE}/datos/unidades.json'))['unidades']
F = json.load(open(FJ))
MUN = {c: u['n'] for c, u in U.items() if u['l'] == 'municipio'}
def N(s):
    s = unicodedata.normalize('NFD', s.upper()); s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    m = re.match(r'^(.*?)[ ,]*\((LAS|LOS|LA|EL)\)$', s) or re.match(r'^(.*), (LAS|LOS|LA|EL)$', s)
    if m: s = m.group(2) + ' ' + m.group(1)
    return ' '.join(re.sub(r'[^A-Z ]', ' ', s).split())
IDX = {N(n): c for c, n in MUN.items()}
# alias explícitos: forma de la fuente -> forma normalizada del nombre INE en unidades.json; cada uno comprobado a mano
ALIAS = {'SANTA CRUZ': 'SANTA CRUZ DE MARCHENA', 'TURRILAS': 'TURRILLAS', 'CUEVAS DE ALMANZORA': 'CUEVAS DEL ALMANZORA',
         'ARMUNA': 'ARMUNA DE ALMANZORA', 'LUCAINENA': 'LUCAINENA DE LAS TORRES',
         'ULEILA CAMPO': 'ULEILA DEL CAMPO', 'C FILABRES': 'CASTRO DE FILABRES', 'OLULA CASTRO': 'OLULA DE CASTRO',
         'S FE MONDUJAR': 'SANTA FE DE MONDUJAR', 'ALHAMA ALMERIA': 'ALHAMA DE ALMERIA', 'HUERCAL DE A': 'HUERCAL DE ALMERIA',
         'ALCUDIA M': 'ALCUDIA DE MONTEAGUD', 'STA C MARCHENA': 'SANTA CRUZ DE MARCHENA', 'TRES VILLAS': 'LAS TRES VILLAS',
         'EJIDO EL': 'EL EJIDO', 'MOJONERA LA': 'LA MOJONERA', 'EL EJIDO': 'EL EJIDO', 'LA MOJONERA': 'LA MOJONERA', 'FELIX': 'FELIX'}
def cod(n):
    k = N(n); k = ALIAS.get(k, k)
    return IDX.get(k)
usados = collections.Counter()
def cod_u(n):
    k = N(n); 
    if k in ALIAS and ALIAS[k] != k: usados[(n, ALIAS[k])] += 1
    return cod(n)
NOM = {'1': 'Almería', '2': 'Berja', '3': 'Huércal-Overa', '4': 'Vera', '5': 'Roquetas de Mar', '6': 'Vélez-Rubio', '7': 'El Ejido', '8': 'Purchena'}
assert F['boe_ley_andalucia_3_1989']['capitalidad'] == NOM
# ---- 1. Anexo I (1988): por código y por nombre
anexo = F['boe_ley_38_1988_anexo_I']['filas']
union = []; anom = []
for pj, cm, n in anexo:
    c_cm = f'04{cm:03d}'; c_n = cod_u(n)
    union.append({'pj': pj, 'cm': cm, 'nombre_fuente': n, 'por_codigo': c_cm, 'nombre_ine_por_codigo': MUN.get(c_cm), 'por_nombre': c_n})
    if c_cm != c_n: anom.append({'fila': [pj, cm, n], 'por_codigo': [c_cm, MUN.get(c_cm)], 'por_nombre': [c_n, MUN.get(c_n)]})
# ---- 2. asignación final: por nombre (el código del anexo tiene una errata comprobada, ver anomalías)
asig = {}
for pj, cm, n in anexo:
    c = cod_u(n)
    if c is None: assert n == 'Darrical', n; continue  # retirado (04039): no está en unidades.json
    asig[c] = str(pj)
for x in F['boe_ley_3_1992']['almeria']['suprime']: assert asig[cod_u(x[2])] == str(x[0])
for x in F['boe_ley_3_1992']['almeria']['incorpora']: asig[cod_u(x[2])] = str(x[0])
assert '04904' not in asig; asig['04904'] = '2'   # Balanegra, segregado de Berja
fuera = sorted(set(MUN) - set(asig)); extra = sorted(set(asig) - set(MUN))
assert not fuera and not extra, (fuera, extra)
# ---- 3. contrastes
def contrasta(listas, nombre, completa=True):
    out = {'no_casan': [], 'diferencias': [], 'faltan': []}
    vistos = set()
    for p, ns in listas.items():
        pj = [k for k, v in NOM.items() if v == p][0]
        for n in ns:
            c = cod_u(n)
            if c is None: out['no_casan'].append([p, n]); continue
            vistos.add(c)
            if asig[c] != pj: out['diferencias'].append({'municipio': [c, MUN[c]], nombre: p, 'oficial': NOM[asig[c]]})
    if completa: out['faltan'] = [[c, MUN[c], NOM[asig[c]]] for c in sorted(set(MUN) - vistos)]
    return out
MJ = F['mjusticia_cartografia_2026']
mj_listas = {p: [r for r in v.get('rotulos', [])] for p, v in MJ['partidos'].items()}
mj_listas['Almería'] = MJ['rotulos_almeria']
C = {'mjusticia_2026': contrasta(mj_listas, 'mjusticia'),
     'blog': contrasta(F['blog_soytuabogado']['partidos'], 'blog'),
     'lista_usuario': contrasta({k: v for k, v in F['lista_usuario_2026_12_08'].items() if k != 'nota'}, 'lista_usuario', completa=False)}
C['mjusticia_2026']['recuentos'] = {p: {'mapa': v['municipios'], 'asignacion': sum(1 for x in asig.values() if NOM[x] == p)} for p, v in MJ['partidos'].items()}
wb = openpyxl.load_workbook(XL, read_only=True)
xl = {str(r[0]): r[4] for r in list(wb['Municipios'].iter_rows(values_only=True))[1:] if r[0]}
C['agrupaciones_xlsx'] = {'municipios': len(xl), 'diferencias': [[c, MUN.get(c), xl[c], NOM[asig[c]]] for c in sorted(xl) if c in asig and xl[c] != NOM[asig[c]]],
                          'sin_fila': sorted(set(MUN) - set(xl))}
json.dump({'nombres': NOM, 'municipio_partido': dict(sorted(asig.items())), 'union_anexo': union, 'anomalias_anexo': anom,
           'alias_usados': [[a, b, n] for (a, b), n in sorted(usados.items())], 'contrastes': C}, open(OUT, 'w'), ensure_ascii=False, indent=1)
print('anomalías del anexo', anom)
print('alias', sorted(usados))
for k, v in C.items(): print(k, json.dumps(v, ensure_ascii=False)[:900])
print(collections.Counter(NOM[v] for v in asig.values()))
