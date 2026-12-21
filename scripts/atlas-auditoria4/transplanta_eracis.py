"""Añade el nivel zona ERACIS (eracis) a indicadores de datos/ que ya llegan a barrio, con los valores
que han rehecho los scripts archivados de cada fase (sus niveles «LEVELS» salen de cpob, que ya incluye eracis).

Para cada indicador de cada --fuente:
- comprueba que el nivel barrio generado es idéntico al publicado (mismo método, mismas reglas); si no, no
  lo toca y lo declara;
- copia valores['eracis'] y, si la fuente la da, cobertura_agregado['eracis'];
- añade «eracis» a procedencia.niveles, el texto agregado_eracis de pob y, si la procedencia declara
  «aproximado» para barrio, también para eracis.
--densidad k: el indicador k es una densidad; en ERACIS va como «no procede» con el motivo de den.
--sin-control-barrio k: el indicador k no se publica en barrio dentro de la fuente (solo eracis).

Uso: python3 -I transplanta_eracis.py --datos DATOS --fuente DIR[:k1,k2] ... [--densidad vtd] [--informe RUTA]"""
import argparse, collections, glob, json, os

ap = argparse.ArgumentParser()
ap.add_argument('--datos', required=True)
ap.add_argument('--fuente', action='append', default=[])
ap.add_argument('--densidad', action='append', default=[])
ap.add_argument('--sin-control-barrio', action='append', default=[])
ap.add_argument('--informe')
a = ap.parse_args()
D = a.datos
L = lambda f: json.load(open(f, encoding='utf-8'))

# dónde está cada indicador publicado (fichero propio o paquete)
donde = {}
for f in sorted(glob.glob(os.path.join(D, '*.json'))):
    d = L(f)
    if isinstance(d, dict) and isinstance(d.get('indicadores'), dict):
        for k in d['indicadores']: donde[k] = (f, k)
    elif isinstance(d, dict) and isinstance(d.get('valores'), dict):
        donde[os.path.basename(f)[:-5]] = (f, None)

def fuente_indicadores(dirr):
    out = {}
    for f in sorted(glob.glob(os.path.join(dirr, '*.json'))):
        d = L(f)
        if isinstance(d, dict) and isinstance(d.get('indicadores'), dict): out.update(d['indicadores'])
        elif isinstance(d, dict) and isinstance(d.get('valores'), dict): out[os.path.basename(f)[:-5]] = d
    return out

pob = L(os.path.join(D, 'pob.json'))['procedencia']
TXT = pob['agregado_eracis']
den = L(os.path.join(D, 'den.json'))['valores']['eracis']
MOT_DEN = next(iter(den.values()))[0][2]
abiertos, inf = {}, {'aplicados': {}, 'rechazados': {}, 'ya_tenian': []}

def doc(k):
    f, clave = donde[k]
    if f not in abiertos: abiertos[f] = L(f)
    return abiertos[f]['indicadores'][k] if clave else abiertos[f]

for spec in a.fuente:
    dirr, _, filt = spec.partition(':')
    filt = set(filt.split(',')) if filt else None
    for k, g in fuente_indicadores(dirr).items():
        if (filt and k not in filt) or 'eracis' not in g.get('valores', {}): continue
        if k not in donde: inf['rechazados'][k] = 'no está en datos/'; continue
        m = doc(k)
        if 'eracis' in m['valores']: inf['ya_tenian'].append(k); continue
        if 'barrio' not in m['valores']: inf['rechazados'][k] = 'no se publica en barrio'; continue
        if g.get('anios') != m.get('anios'): inf['rechazados'][k] = 'años distintos'; continue
        if k not in a.sin_control_barrio:
            dif = sum(1 for c, f in m['valores']['barrio'].items() if g['valores'].get('barrio', {}).get(c) != f)
            if dif: inf['rechazados'][k] = f'barrio: {dif} filas distintas de las publicadas'; continue
        ev = g['valores']['eracis']
        if k in a.densidad:
            ev = {c: [[None, 'no_procede', MOT_DEN] for _ in fila] for c, fila in ev.items()}
        m['valores']['eracis'] = ev
        cob = (g.get('cobertura_agregado') or {}).get('eracis')
        if cob and k not in a.densidad:
            m.setdefault('cobertura_agregado', {})['eracis'] = cob
        p = m['procedencia']
        if 'niveles' in p and 'eracis' not in p['niveles']: p['niveles'].append('eracis')
        p['agregado_eracis'] = TXT
        if isinstance(p.get('aproximado'), dict) and 'barrio' in p['aproximado']: p['aproximado']['eracis'] = 'todas'
        inf['aplicados'][k] = dict(collections.Counter(x[1] for r in ev.values() for x in r))

for f, d in abiertos.items():
    cab = open(f, encoding='utf-8').read(400)
    sep = (', ', ': ') if '": ' in cab else (',', ':')  # conserva el estilo del fichero
    json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=sep)
print('aplicados', len(inf['aplicados']), 'rechazados', inf['rechazados'], 'ya tenían', len(inf['ya_tenian']))
if a.informe: json.dump(inf, open(a.informe, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
