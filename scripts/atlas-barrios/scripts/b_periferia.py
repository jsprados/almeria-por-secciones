"""Barrios: cubre las secciones que el plano deja fuera (estado «fuera» de b_asignacion.py) con el callejero del INE a 31-12-2024.
Uso: python3 -I b_periferia.py ASIGNACION_BARRIOS.json TRAM.P04.D241231.G250304 (latin-1; se reescribe ASIGNACION_BARRIOS.json)
Regla (encargo de Juanse, 10/12/2026: agrupar por la entidad singular del callejero):
  - Cada sección «fuera» se lee en el fichero TRAM: entidad singular de cada tramo (columna NENTSI), cuota = tramos de la entidad / tramos de la sección.
  - Si la entidad mayoritaria es ALMERIA (núcleo principal) y la parte dibujada de la sección cae en un barrio del plano -> ese barrio
    (estado «periurbana_mayoria»: se relaja el 95 % de la regla periurbana a mayoría simple).
  - Si no -> unidad periférica de delimitación propia = entidad singular mayoritaria (estado «periferica»), códigos BA35 en adelante.
  - Ninguna sección queda sin unidad.
"""
import json, sys, collections
ASG, TRAM = sys.argv[1:3]
X = json.load(open(ASG)); BAR, SEC = X['barrios'], X['secciones']
FU = sorted(c for c, s in SEC.items() if s['estado'] == 'fuera')
CNT = collections.defaultdict(collections.Counter)
with open(TRAM, encoding='latin-1') as f:
    for l in f:
        c = l[:10]
        if c in FU: CNT[c][l[110:135].strip()] += 1
NOMBRE = {'CAÑADA DE SAN URBANO (LA)': 'La Cañada de San Urbano', 'COSTACABANA': 'Costacabana', 'LOMA CABRERA': 'Loma Cabrera',
          'ALQUIAN (EL)': 'El Alquián', 'RETAMAR': 'Retamar', 'CABO DE GATA': 'Cabo de Gata'}
nuevo = {}; sig = max(int(k[2:]) for k in BAR) + 1
for c in FU:
    t = sum(CNT[c].values()); assert t, c
    ent, n = CNT[c].most_common(1)[0]; s = SEC[c]
    cuotas = {e: round(v / t, 3) for e, v in CNT[c].most_common()}
    s['callejero_2024'] = {'tramos': t, 'entidad_mayoritaria': ent, 'cuota': round(n / t, 3), 'cuotas': cuotas}
    if ent == 'ALMERIA' and s['cuotas']:
        b = max(s['cuotas'], key=s['cuotas'].get)
        s.update(estado='periurbana_mayoria', barrio=b, barrio_n=BAR[b]['n'])
    else:
        nm = NOMBRE[ent]
        if nm not in nuevo: nuevo[nm] = f'BA{sig:02d}'; sig += 1
        s.update(estado='periferica', barrio=nuevo[nm], barrio_n=nm)
for nm, b in nuevo.items():
    BAR[b] = {'n': nm, 'zona': 'P', 'tipo': 'periferica',
              'fuente': 'callejero del INE a 31-12-2024 (fichero TRAM, entidad singular mayoritaria por número de tramos)'}
json.dump(X, open(ASG, 'w'), ensure_ascii=False, indent=1)
for c in FU:
    s = SEC[c]; print(c, s['estado'], s['barrio'], s['barrio_n'], s['callejero_2024']['cuota'], list(s['callejero_2024']['cuotas'].items())[:3])
print({b: BAR[b]['n'] for b in nuevo.values()}, collections.Counter(s['estado'] for s in SEC.values()))
