"""P10 ERACIS. Casado de la lista de secciones del Plan Local de Roquetas de Mar (Anexo XIV.1,
firmado 15/11/2018) con el seccionado INE 2018 y comparación de contornos con 2024 y 2026.
Uso: python3 -I roquetas_eracis.py <dir_geo> <salida_csv>"""
import json, sys, csv, hashlib
geo, out = sys.argv[1], sys.argv[2]
# (distrito, sección): (población en la zona, población total de la sección) según el padrón municipal del anexo
Z = {('01',1):(394,2839),('01',2):(39,1468),('01',3):(2854,2854),('01',4):(2305,2400),('01',6):(1691,1691),
     ('01',7):(2910,2954),('01',8):(3754,3864),('01',9):(1522,1549),('01',12):(3224,3229),('01',15):(2068,2069),
     ('01',18):(2876,2876),('02',2):(5,2349),('02',8):(12,1894),('02',15):(737,1927),('02',29):(832,1602)}
def load(y):
    g = json.load(open(f'{geo}/seccion_{y}.json'))
    return {f['properties']['c']: hashlib.sha1(json.dumps(f['geometry'], sort_keys=True).encode()).hexdigest() for f in g['features']}
S = {y: load(y) for y in (2018, 2024, 2026)}
filas = []; tz = 0; tmay = 0
for (d, s), (pz, pt) in sorted(Z.items()):
    c = '04079' + d + '%03d' % s
    cuota = pz / pt; tz += pz
    may = cuota > 0.5
    if may: tmay += pz
    filas.append(dict(seccion=c, pob_zona=pz, pob_seccion=pt, cuota=round(cuota, 4), mayoria=int(may),
        en_2018=int(c in S[2018]), mismo_contorno_2024=int(S[2018].get(c) == S[2024].get(c)),
        mismo_contorno_2026=int(S[2018].get(c) == S[2026].get(c))))
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
print('secciones', len(filas), 'casadas 2018', sum(r['en_2018'] for r in filas))
print('poblacion zona', tz, 'cubierta por secciones de mayoria', tmay, round(100*tmay/tz, 1), '%')
print('secciones de mayoria', sum(r['mayoria'] for r in filas), 'parciales', [r['seccion'] for r in filas if 0 < r['cuota'] < 0.99])
print('mismo contorno 2024', sum(r['mismo_contorno_2024'] for r in filas if r['mayoria']), '2026', sum(r['mismo_contorno_2026'] for r in filas if r['mayoria']))
for r in filas: print(r)
