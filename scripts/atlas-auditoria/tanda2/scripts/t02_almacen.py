"""T02: almacén de geometrías únicas por nivel con índice por año.
Uso: python3 t02_almacen.py <sitio>
Lee geo/<nivel>_<año>.json de cada nivel anual del manifiesto, guarda cada objeto Feature distinto una sola vez
en geo/<nivel>_anual.json con, por año, su procedencia y la lista ordenada de índices, y comprueba que cada año
se reconstruye idéntico (mismo JSON, mismo orden). Escribe en manifiesto.json la clave almacen_geometria.
No borra los ficheros por año: eso se hace al publicar (remove)."""
import json, sys, os
SITIO = sys.argv[1]
P = lambda *a: os.path.join(SITIO, *a)
man = json.load(open(P('datos/manifiesto.json')))
can = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
alm = {}
for niv, g in man['geometria'].items():
    anios = {y: v for y, v in g.items() if y.isdigit() and isinstance(v, dict) and 'fichero' in v}
    if len(anios) < 2:
        continue
    vig = max(anios)  # el seccionado vigente sigue en su fichero propio: es el de las vistas por defecto
    anios = {y: v for y, v in anios.items() if y != vig}
    feats, idx, out, b0 = [], {}, {}, 0
    for y in sorted(anios):
        f = anios[y]['fichero']; b0 += os.path.getsize(P(f))
        d = json.load(open(P(f)))
        assert set(d) == {'type', 'procedencia', 'features'}, (f, set(d))
        lst = []
        for ft in d['features']:
            k = can(ft)
            if k not in idx:
                idx[k] = len(feats); feats.append(ft)
            lst.append(idx[k])
        out[y] = {'fichero': f, 'procedencia': d['procedencia'], 'f': lst}
    nombre = f'geo/{niv}_anual.json'
    A = {'type': 'AlmacenGeometria', 'nivel': niv,
         'nota': 'Seccionados anteriores al vigente. Cada polígono figura una vez; cada año lista, en su orden, los polígonos de su seccionado. La página reconstruye el fichero del año sin cambiar nada.',
         'anios': out, 'features': feats}
    json.dump(A, open(P(nombre), 'w'), ensure_ascii=False, separators=(',', ':'))
    # comprobación: reconstrucción idéntica
    A2 = json.load(open(P(nombre)))
    for y, a in A2['anios'].items():
        orig = json.load(open(P(a['fichero'])))
        rec = {'type': 'FeatureCollection', 'procedencia': a['procedencia'], 'features': [A2['features'][i] for i in a['f']]}
        assert can(rec) == can(orig), (niv, y)
    b1 = os.path.getsize(P(nombre))
    alm[niv] = {'fichero': nombre, 'vigente_fuera': vig, 'anios': sorted(out), 'poligonos': sum(len(a['f']) for a in out.values()), 'unicos': len(feats), 'bytes_antes': b0, 'bytes_despues': b1}
    print(niv, alm[niv])
man['almacen_geometria'] = alm
json.dump(man, open(P('datos/manifiesto.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
