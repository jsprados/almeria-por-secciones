#!/usr/bin/env python3
"""Cambia en datos/comprobaciones.json los recuentos de la regla de pertenencia anterior por los de la vigente.

Hasta la versión 1.4.0 una zona de la capital, un barrio o una zona ERACIS solo tenían dato en los años cuyo seccionado
conservaba todas sus secciones, y cada bloque llevaba su recuento (validez_seccionado, no_validas y, en cada zona de la
capital, seccionado). Ahora la pertenencia de cada año sale de construir/insumos/territorio_anual.json y el recuento es
uno para los cuatro ámbitos: el bloque «territorio», que rehace construir/controles.py.

Uso, una sola vez: python3 scripts/atlas-auditoria5/comprobaciones_territorio.py
"""
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, 'construir'))
import controles  # noqa: E402

ruta = os.path.join(RAIZ, 'datos', 'comprobaciones.json')
with open(ruta, encoding='utf-8') as f:
    c = json.load(f)
for bloque in ('barrios', 'eracis'):
    for campo in ('validez_seccionado', 'no_validas'):
        c[bloque].pop(campo, None)
for zona in c['servicios_sociales']['capital']['zonas'].values():
    for campo in ('seccionado', 'seccionado_no_validas'):
        zona.pop(campo, None)
c['territorio'] = controles.territorio()
with open(ruta, 'w', encoding='utf-8', newline='') as f:
    f.write(json.dumps(c, ensure_ascii=False, separators=(',', ':')))
for nivel, x in c['territorio'].items():
    print(nivel, {s: x['unidades'] - len(v) for s, v in x['sin_componer'].items()})
