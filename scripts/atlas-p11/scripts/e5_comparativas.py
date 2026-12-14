#!/usr/bin/env python3
"""P11 · e5_comparativas.py <intermedio.json> <comparativas_ieca.json> <id_conv>
Resuelve la composición de las secciones comparativas del IECA: busca, para cada comparativa, los subconjuntos de las secciones
no publicadas como ordinarias cuyos recuentos del Interior (votantes, nulos, blancos, votos a candidaturas y cada fuerza nombrada)
suman exactamente los del IECA; después, las particiones que cubren todas las secciones sin solaparse. Solo se acepta solución única."""
import sys, json, itertools
I = json.load(open(sys.argv[1])); C = json.load(open(sys.argv[2]))['convocatorias'][sys.argv[3]]
S = I['secciones']; cand = {c: v for c, v in I['candidaturas'].items() if c in I['provincia_07']['votos']}  # solo las que concurren en la provincia
# fuerza IECA -> código Interior por nombre literal o siglas
def cod(nombre):
    m = [c for c, v in cand.items() if v['nombre'].upper() == nombre.upper() or v['siglas'].upper() == nombre.upper()]
    return m
secs = C['secciones_en_comparativas']
def vec(r, fz):
    v = [r['blancos'] + r['nulos'] + r['vcand'], r['nulos'], r['blancos'], r['vcand']]
    for f, cs in fz: v.append(sum(r['votos'].get(c, 0) for c in cs))
    return v
res = {}; opciones = {}
for sc, x in C['comparativas'].items():
    fz = []
    for f in x['fuerzas']:
        if f == 'Resto': continue
        cs = cod(f)
        if not cs and x['fuerzas'][f] != 0:
            cs = [c for c, v in cand.items() if f.upper() in v['nombre'].upper()]
        fz.append((f, cs))
    obj = [x['votantes'], x['nulos'], x['blancos'], x['candidaturas']] + [x['fuerzas'][f] for f, _ in fz]
    pool = [s for s in secs if s[2:7] == x['municipio'][2:] or s[2:5] == x['municipio'][2:5]]
    ok = []
    for n in range(1, len(pool) + 1):
        for sub in itertools.combinations(pool, n):
            t = [sum(col) for col in zip(*[vec(S[s], fz) for s in sub])]
            if t == obj: ok.append(sub)
    opciones[sc] = dict(objetivo=obj, fuerzas=[(f, cs) for f, cs in fz], soluciones=ok)
# particiones
scs = list(opciones); parts = []
def rec(i, usados, acc):
    if i == len(scs):
        if usados == set(secs): parts.append(dict(acc))
        return
    for sub in opciones[scs[i]]['soluciones']:
        if usados & set(sub): continue
        acc[scs[i]] = sub; rec(i + 1, usados | set(sub), acc); del acc[scs[i]]
rec(0, set(), {})
for sc in scs: print(sc, 'soluciones', len(opciones[sc]['soluciones']), opciones[sc]['soluciones'][:4], 'fuerzas', opciones[sc]['fuerzas'])
print('particiones válidas', len(parts))
out = {'convocatoria': sys.argv[3], 'particiones_validas': len(parts), 'composicion': parts[0] if len(parts) == 1 else None,
       'opciones': {k: {'n': len(v['soluciones']), 'soluciones': v['soluciones']} for k, v in opciones.items()}}
if len(parts) == 1:
    out['censo'] = {sc: {'ieca': C['comparativas'][sc]['censo'], 'interior_censo_ine': sum(S[s]['censo_ine'] for s in sub),
                         'interior_censo_escrutinio': sum(S[s]['censo_esc'] for s in sub)} for sc, sub in parts[0].items()}
    print(json.dumps(out['composicion']), json.dumps(out['censo']))
json.dump(out, open(sys.argv[1].replace('.json', '_comparativas.json'), 'w'), ensure_ascii=False, indent=1)
