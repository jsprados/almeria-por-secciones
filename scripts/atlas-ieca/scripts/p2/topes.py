"""Prompt 2, paso 4: mínimo y máximo válidos de Andalucía por indicador y año (shapefile EPABRA) y cuántas secciones los comparten."""
import json, sys, collections as C
from pathlib import Path
from dbfread import DBF
R = Path(__file__).resolve().parents[2] / 'p2'
IND = {'iact': 'I10', 'iemp': 'I11', 'ides': 'I12', 'idld': 'I13', 'ipld': 'I14', 'ip60': 'I7', 'ipco': 'I8', 'ipaf': 'I9', 'ipme': 'I20',
       'ipso': 'I5', 'isol': 'I6', 'iemd': 'I2', 'ianc': 'I4', 'idnh': 'I22', 'iesu': 'I23', 'ifes': 'I24'}
NATURAL0 = {'I4', 'I7', 'I13', 'I14'}
UMBRAL = 15
def valido(v): return v is not None and v != -1 and v > -9000
out = {}
for a in range(2016, 2025):
    rows = list(DBF(R / f'shp/iepabra{a}.dbf', encoding='utf-8'))
    out[a] = {'secciones_andalucia': len(rows)}
    for k, col in IND.items():
        if col not in rows[0]: out[a][k] = {'columna_ausente': col}; continue
        vals = [(r['CUSEC'], r[col]) for r in rows]
        ok = [(c, v) for c, v in vals if valido(v)]
        if not ok: out[a][k] = {'sin_valores': True}; continue
        mn = min(v for _, v in ok); mx = max(v for _, v in ok)
        nmn = sum(1 for _, v in ok if v == mn); nmx = sum(1 for _, v in ok if v == mx)
        e = {'min': mn, 'n_min': nmn, 'max': mx, 'n_max': nmx, 'validas': len(ok),
             'no_calculable': sum(1 for _, v in vals if v is not None and v <= -9000),
             'menos1': sum(1 for _, v in vals if v == -1), 'nulos': sum(1 for _, v in vals if v is None),
             'tope_inf': nmn >= UMBRAL and not (col in NATURAL0 and mn == 0), 'tope_sup': nmx >= UMBRAL,
             'alm_min': sum(1 for c, v in ok if c.startswith('04') and v == mn), 'alm_max': sum(1 for c, v in ok if c.startswith('04') and v == mx)}
        out[a][k] = e
json.dump(out, open(R / 'topes_andalucia.json', 'w'), indent=1)
for k in IND:
    e = out[2024][k]; print(k, IND[k], e.get('min'), e.get('n_min'), e.get('max'), e.get('n_max'), 'tope', e.get('tope_inf'), e.get('tope_sup'), 'alm', e.get('alm_min') if e.get('tope_inf') else 0, e.get('alm_max') if e.get('tope_sup') else 0, 'nc', e.get('no_calculable'), e.get('menos1'), e.get('nulos'))
