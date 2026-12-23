"""Indicadores derivados del ADRH (análisis de los informes V y VI del Observatorio
de Desigualdad de Andalucía; antes en scripts/atlas-oda/scripts/build_oda.py).

- rrh: renta neta media por hogar de la unidad entre la de su municipio, por 100. Una cota se redondea hacia su lado.
- bpn: brecha de pobreza relativa por nacionalidad (n60x menos n60e), desde 2024.
- bps: brecha de pobreza relativa por sexo, de 18 a 64 años (xr60Ma1864 menos xr60Ha1864), desde 2024.
"""
import collections

from agregados import redondea

GIRA = {'cota_inferior': 'cota_superior', 'cota_superior': 'cota_inferior'}
SIN_RENTA = [None, 'sin_dato', 'el agregado de la renta media por hogar de la unidad cubre menos del 95 % de su población']


def _unidad(U, clave, s, nivel):
    if nivel == 'seccion':
        return s
    if nivel == 'distrito':
        return s[:7]
    if nivel == 'municipio':
        return s[:5]
    if nivel == 'provincia':
        return '04'
    k = clave[nivel]
    if s in U and U[s].get(k):
        return U[s][k]
    if s in U:
        return None
    return U.get(s[:5], {}).get(k)


def rrh(rnh, anios, unidades_json):
    """rnh: {nivel: {código: fila}} completo (niveles del INE y agregados propios)."""
    U = unidades_json['unidades']
    clave = {n['id']: n.get('clave') for e in unidades_json['esquemas']['lista'] for n in e['niveles']}
    secciones = [s for s, x in U.items() if x['l'] == 'seccion']

    def submun(nivel, u):
        mm = [s for s in secciones if _unidad(U, clave, s, nivel) == u]
        ms = {s[:5] for s in mm}
        if len(ms) != 1:
            return None
        m = ms.pop()
        tot = [s for s in secciones if s[:5] == m]
        return m if len(mm) < len(tot) else None

    out = {}
    for nivel, V in rnh.items():
        if nivel in ('municipio', 'provincia'):
            continue
        out[nivel] = {}
        n_por_mun = None
        if nivel in ('seccion', 'distrito'):
            n_por_mun = [collections.Counter(c[:5] for c, a in V.items() if a[i] and a[i][1] != 'sin_dato')
                         for i in range(len(anios))]
        for c, a in V.items():
            m = c[:5] if nivel in ('seccion', 'distrito') else submun(nivel, c)
            fila = []
            for i, r in enumerate(a):
                mv = rnh['municipio'].get(m, [None] * len(anios))[i] if m else None
                if r and r[1] == 'no_procede':
                    fila.append(list(r))
                elif m is None:
                    # Antes que sin_dato: en una unidad que no es parte de un municipio el índice no procede
                    # aunque su renta agregada no tenga dato ese año. Así lo dejó la auditoría 2 (13-12-2026,
                    # P1-P5, publicada como v 1797151871-da09): 41 celdas de rrh pasaron de sin_dato a no_procede.
                    fila.append([None, 'no_procede', 'la unidad no es una parte de un municipio'])
                elif not r or r[1] == 'sin_dato':
                    fila.append([None, 'sin_dato'] if nivel in ('seccion', 'distrito') else list(SIN_RENTA))
                elif n_por_mun and n_por_mun[i][m] < 2:
                    fila.append([None, 'no_procede', 'municipio de una sola sección' if nivel == 'seccion' else 'municipio de un solo distrito'])
                elif r[1] == 'oculto' or r[0] is None:
                    fila.append([None, 'oculto'])
                elif not mv or mv[1] != 'dato':
                    fila.append([None, 'no_calculable', 'la renta del municipio no está publicada como valor (cota u oculto)'])
                else:
                    fila.append([redondea(100 * r[0] / mv[0], r[1], 1), r[1]])
            out[nivel][c] = fila
    return out


def brecha(a, b, quien='del INE'):
    """a menos b, con cotas: a ≤ x da diferencia ≤; b ≤ y da diferencia ≥; con las dos, solo si van en sentidos opuestos."""
    if not a or not b or a[1] == 'sin_dato' or b[1] == 'sin_dato':
        return [None, 'sin_dato']
    if a[0] is None or b[0] is None:
        return [None, 'no_calculable', 'uno de los dos valores está oculto por secreto estadístico']
    sa, sb = a[1], b[1]
    if sa != 'dato' and sa == sb:
        return [None, 'no_calculable', f'los dos valores son cotas {quien}']
    v = round(a[0] - b[0], 1)
    if sa == 'dato' and sb == 'dato':
        return [v, 'dato']
    return [v, sa if sa != 'dato' else GIRA[sb]]


def brechas(A, B, anios, niveles=('seccion', 'distrito', 'municipio')):
    """A, B: {nivel: {código: fila}} con los mismos años."""
    nada = [None] * len(anios)
    return {nv: {c: [brecha(a, b) for a, b in zip(A[nv].get(c, nada), B[nv].get(c, nada))]
                 for c in set(A[nv]) | set(B[nv])} for nv in niveles}


def _brecha_propia(a, b, grupos):
    if a[0] is not None and b[0] is not None:
        return brecha(a, b, 'del mismo signo')
    otro = next((x for x in (a, b) if x[0] is None and x[1] != 'sin_dato'), None)
    if otro:
        return list(otro)
    faltan = [g for x, g in zip((a, b), grupos) if x[1] == 'sin_dato']
    return [None, 'sin_dato', (f'el agregado de {faltan[0]} cubre' if len(faltan) == 1 else f'los agregados de {" y de ".join(faltan)} cubren')
            + ' menos del 95 % de esa población']


def brechas_propias(A, B, niveles, grupos):
    """Ámbitos propios: diferencia de los dos agregados propios, solo si los dos tienen valor o cota. grupos: qué población mide cada uno."""
    return {nv: {c: [_brecha_propia(a, b, grupos) for a, b in zip(A[nv][c], B[nv][c])] for c in sorted(A[nv])} for nv in niveles}
