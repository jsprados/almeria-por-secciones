"""Prompt 3b: municipio y provincia de 102084 (colectiva) y 87775 (unifamiliar); como control, municipio y provincia (P2_, P3_) de las consultas por sección."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ieca import badea as b
from descarga_p4 import nodos
for id_ in (102084, 87775):
    m = b.metainfo(id_); h = [x for x in m['hierarchies'] if x['alias'] == 'D_TERRITORIO_0'][0]
    ns = [(i, c, d) for _, i, c, d, _ in nodos(b.jerarquia(b._jid(h), id_, h['alias'])) if c.startswith('04') or c == 'P1_04']
    b.consulta(id_, {'D_TERRITORIO_0': [i for i, _, _ in ns]}, nombre='almeria_mun.json')
    (b.CACHE / str(id_) / 'almeria_nodos.json').write_text(json.dumps(ns, ensure_ascii=False))
    print(id_, len(ns), flush=True)
for id_ in (104203, 113204, 121064):
    m = b.metainfo(id_); h = b.jerarquia_territorial(m)
    ns = [(i, c, d) for _, i, c, d, _ in nodos(b.jerarquia(b._jid(h), id_, h['alias'])) if c.startswith('P2_04') or c == 'P3_04']
    b.consulta(id_, {h['alias']: [i for i, _, _ in ns]}, nombre='mun_control.json')
    print(id_, 'control', len(ns), flush=True)
