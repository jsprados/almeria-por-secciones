"""Control (no genera datos). Compara la población del ADRH (30850, datos/pob.json) del año t con la del
Censo Anual (69106, datos/cpob.json) a 1 de enero de t y de t+1, por nivel.
Uso: python3 compara_pob.py RUTA_REPO"""
import json, sys, statistics as st
R = sys.argv[1]
A = json.load(open(f'{R}/datos/pob.json')); C = json.load(open(f'{R}/datos/cpob.json'))
def v(s, i):
    x = s[i] if i < len(s) else None
    return x[0] if x and x[1] == 'dato' and x[0] is not None else None
for niv in ['provincia', 'municipio', 'distrito', 'seccion']:
    for t in [y for y in A['anios'] if y in C['anios']]:
        for lag in (0, 1):
            if t + lag not in C['anios']: continue
            ia, ic = A['anios'].index(t), C['anios'].index(t + lag)
            p = [(k, v(A['valores'][niv][k], ia), v(C['valores'][niv][k], ic)) for k in A['valores'][niv] if k in C['valores'][niv]]
            p = [x for x in p if x[1] is not None and x[2] is not None]
            sa, sc = sum(x[1] for x in p), sum(x[2] for x in p)
            print(f'{niv};ADRH {t};Censo {t+lag};casadas {len(p)};ADRH {sa:.0f};Censo {sc:.0f};dif {sc-sa:+.0f};{(sc-sa)/sc*100:+.2f} %;'
                  f'ADRH>Censo {sum(1 for x in p if x[1] > x[2])};iguales {sum(1 for x in p if x[1] == x[2])}')
