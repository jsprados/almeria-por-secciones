"""Prompt 3: alquiler por sección y distrito (104203, 113204, 121064) y por municipio/provincia (102084, 87775)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ieca import badea as b
from descarga_p4 import nodos  # noqa
if __name__ == '__main__':
    for id_ in (104203, 113204):
        r = b.descarga_almeria(id_); t, inf = b.normaliza(id_)
        print(id_, r['jerarquia'], r['secciones'], inf['filas_crudas'], inf['claves_sin_fila'], flush=True)
    # distritos: miembros P1_ de la jerarquía de sección y distrito, para cada año
    for id_ in (104203, 113204, 121064):
        m = b.metainfo(id_); h = b.jerarquia_territorial(m)
        arbol = b.jerarquia(b._jid(h), id_, h['alias'])
        ds = [(i, c) for _, i, c, _, _ in nodos(arbol) if c.startswith('P1_04')]
        lotes = []
        for k in range(0, len(ds), 120):
            nm = f'dist_lote_{k // 120 + 1:03d}.json'; b.consulta(id_, {h['alias']: [i for i, _ in ds[k:k + 120]]}, nombre=nm); lotes.append(nm)
        (b.CACHE / str(id_) / 'dist_descarga.json').write_text(json.dumps({'distritos': [c for _, c in ds], 'lotes': lotes}))
        print(id_, 'distritos', len(ds), flush=True)
    for id_ in (102084, 87775):
        m = b.metainfo(id_)
        print(id_, m['metainfo']['title'], [(h['alias'], h['des'], [l['name'] for l in h['levels']]) for h in m['hierarchies']], [x['des'] for x in m['measures']], flush=True)
