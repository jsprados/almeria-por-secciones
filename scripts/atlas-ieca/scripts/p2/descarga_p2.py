"""Prompt 2: descarga las 36 consultas EPABRA (Anexo A) para Almería."""
import sys, time, yaml
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ieca import badea as b
R = Path(__file__).resolve().parents[2]
EP = {k: v for k, v in yaml.safe_load(open(R / 'config/anexo_a.yaml', encoding='utf-8'))['epabra'].items() if isinstance(k, int)}
if __name__ == '__main__':
    for a in sorted(EP, reverse=True):
        for id_ in EP[a]:
            t = time.time()
            r = b.descarga_almeria(id_)
            tb, inf = b.normaliza(id_)
            print(a, id_, r['jerarquia']['des'], r['secciones'], inf['titulo'], inf['filas_crudas'], inf['claves_sin_fila'], f'{time.time()-t:.0f}s', flush=True)
