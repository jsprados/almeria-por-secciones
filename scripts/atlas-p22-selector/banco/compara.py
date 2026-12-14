"""Compara dos ejecuciones del banco de regresión. Uso: python3 compara.py antes.json despues.json [informe.md]
Campos del criterio: cabecera, frase, kpi, leyenda (filas, nota y marcado), ranking (20 primeras filas y número de filas).
Campos de control (se informan aparte): aviso, vista completa, colores del mapa, errores de consola y peticiones bloqueadas."""
import json, sys
A = {c['id']: c for c in json.load(open(sys.argv[1]))['casos']}
B = {c['id']: c for c in json.load(open(sys.argv[2]))['casos']}
CRIT = [('cabecera', lambda c: c['cabecera']), ('frase', lambda c: c['frase']), ('kpi', lambda c: c['kpi']),
        ('leyenda', lambda c: [c['leyenda']['filas'], c['leyenda']['nota'], c['leyenda']['html']]),
        ('ranking', lambda c: [c['ranking'], c['ranking_filas']]),
        ('d2', lambda c: c.get('d2'))]
CTRL = [('aviso', lambda c: c['aviso']), ('vista', lambda c: c['extra']['vista']), ('mapa', lambda c: c['extra']['mapa']),
        ('tema', lambda c: c['extra']['tema']), ('errores', lambda c: c['errores']), ('red', lambda c: c['red']), ('estable', lambda c: c['estable'])]
lin, nc, nk = [], 0, 0
for i in sorted(set(A) | set(B)):
    if i not in A or i not in B: lin.append(f'- {i}: falta en una de las dos ejecuciones'); nc += 1; continue
    for nom, f in CRIT:
        if f(A[i]) != f(B[i]): nc += 1; lin.append(f'- {i} {A[i]["direccion"]}: cambia {nom}\n  antes: {json.dumps(f(A[i]), ensure_ascii=False)[:400]}\n  después: {json.dumps(f(B[i]), ensure_ascii=False)[:400]}')
    for nom, f in CTRL:
        if f(A[i]) != f(B[i]): nk += 1; lin.append(f'- {i} {A[i]["direccion"]}: (control) cambia {nom}\n  antes: {json.dumps(f(A[i]), ensure_ascii=False)[:300]}\n  después: {json.dumps(f(B[i]), ensure_ascii=False)[:300]}')
txt = f'Casos: {len(A)} antes, {len(B)} después. Diferencias en los campos del criterio: {nc}. Diferencias en campos de control: {nk}.\n' + '\n'.join(lin)
print(txt)
if len(sys.argv) > 3: open(sys.argv[3], 'w').write(txt + '\n')
sys.exit(1 if nc else 0)
