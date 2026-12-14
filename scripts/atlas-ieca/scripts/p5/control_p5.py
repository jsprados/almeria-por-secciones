"""Prompt 5: coherencia ITAEPA trimestral frente a EPABRA anual (1 de enero). Para cada año y trimestre del ITAEPA, cuántas secciones
coinciden exactamente con EPABRA del mismo año y del año siguiente en las cinco tasas de empleo. Mantiene las dos dataciones posibles."""
import json, sys, collections as C, yaml
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ieca import badea as b
R = Path(__file__).resolve().parents[2]
A = yaml.safe_load(open(R / 'config/anexo_a.yaml', encoding='utf-8'))
IT, EP = A['itaepa'], {k: v for k, v in A['epabra'].items() if isinstance(k, int)}
MED = ['Tasa de actividad registrada', 'Tasa de empleo registrado', 'Tasa de desempleo registrado', 'Tasa de desempleo registrado de larga duración', 'Porcentaje de parados registrados de larga duración']
def epabra(y):
    d = C.defaultdict(dict)
    for id_ in EP.get(y, []):
        t, _ = b.normaliza(id_)
        for x in t:
            m = next((mm for mm in MED if x['medida'].startswith(mm) and (mm != 'Tasa de desempleo registrado' or not 'larga' in x['medida'])), None)
            if m and x['marca'] == 'dato': d[x['cusec']][m] = x['valor']
    return d
E = {y: epabra(y) for y in range(2016, 2025)}
out = {}
for y, id_ in sorted(IT.items()):
    t, inf = b.normaliza(id_)
    q = C.defaultdict(lambda: C.defaultdict(dict)); mk = C.Counter(x['marca'] for x in t)
    for x in t:
        if x['marca'] == 'dato': q[x['periodo']][x['cusec']][x['medida']] = x['valor']
    for p in sorted(q):
        r = {}
        for ye in (y, y + 1):
            if ye not in E: r[str(ye)] = None; continue
            n = ig = 0
            for s, v in q[p].items():
                e = E[ye].get(s)
                if not e or set(v) != set(e): continue
                n += 1; ig += all(abs(v[m] - e[m]) < 1e-9 for m in v)
            r[str(ye)] = {'comparadas': n, 'iguales_en_las_cinco': ig}
        out[p] = {'consulta': id_, 'secciones_con_valor': len(q[p]), 'frente_a_epabra': r}
    out[f'marcas_{y}'] = dict(mk)
json.dump(out, open(R / 'p5/coherencia_p5.json', 'w'), ensure_ascii=False, indent=1)
for p, v in out.items():
    if not p.startswith('marcas'): print(p, v['secciones_con_valor'], v['frente_a_epabra'])
