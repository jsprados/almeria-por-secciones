"""Prompt 5: descarga ITAEPA trimestral (Anexo A) por sección para Almería."""
import sys, time, yaml
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ieca import badea as b
R = Path(__file__).resolve().parents[2]
IT = yaml.safe_load(open(R / 'config/anexo_a.yaml', encoding='utf-8'))['itaepa']
for a in sorted(IT, reverse=True):
    id_ = IT[a]; t = time.time()
    if a != 2023:
        r = b.descarga_almeria(id_)
    tb, inf = b.normaliza(id_)
    print(a, id_, inf['titulo'], inf['filas_crudas'], inf['claves_sin_fila'], sorted({x['periodo'] for x in tb}), f'{time.time()-t:.0f}s', flush=True)
