"""Agregados propios con la regla 4: unidades con cota u oculto fuera, cobertura
mínima del 95 % del ponderador del mismo año. Comarca, provincia (cuando el INE
no la publica), arciprestazgo, área y zona de servicios sociales, zona de la
capital, partido judicial, distrito sanitario, zona básica de salud, barrio y
zona desfavorecida de la ERACIS.

Reglas (instrucciones del proyecto, <niveles> 3 y 4):
- un recuento se suma, y solo si todas sus unidades son dato;
- una media por persona se pondera por la población del mismo año; una media por
  hogar, por los hogares (población / tamaño medio del hogar); un peso de una
  fuente de ingreso, por la renta bruta total (renta bruta media por persona por
  población); un porcentaje de un grupo, por la población del grupo;
- una mediana, un índice de Gini o un P80/P20 no se agregan.

Pertenencia: datos/unidades.json (seccionado de 2026). Unidades que parten un
municipio (zonas de Almería capital, centros de servicios sociales, barrios y
arciprestazgos de municipios repartidos) se forman con secciones, y solo en los
años cuyo seccionado conserva sus secciones (insumos/asignacion_p06.json,
insumos/asignacion_capital_p07.json; casado año-seccionado en datos/manifiesto.json).
"""
import json
import os

REGLA = 'regla 4: cotas y ocultos fuera'
CLAVE = {'comarca': 'k', 'pjud': 'pj', 'dsalud': 'ds', 'zbs': 'zb', 'areass': 'sa', 'zonass': 'z',
         'arciprestazgo': 'a', 'zonacap': 'zc', 'barrio': 'ba', 'eracis': 'zd'}
PROPIOS = ['comarca', 'provincia', 'arciprestazgo', 'areass', 'zonass', 'zonacap', 'pjud', 'dsalud', 'zbs', 'barrio', 'eracis']
CAPITAL = ['SZ01', 'SZ02', 'SZ03', 'SZ04']
MOTIVO_PUENTE = ('el seccionado de {s} cambia {n} de sus secciones respecto al de la tabla puente (2025); '
                 'la asignación de secciones no se traslada a otro seccionado')
MOTIVO_BARRIO = ('el seccionado de {s} cambia {n} de sus secciones respecto al de 2025-2026 con el que se asignaron '
                 'los barrios; la asignación no se traslada a otro seccionado')
MOTIVO_ERACIS = ('el seccionado de {s} no conserva con el contorno de 2026 {n} de sus secciones; '
                 'la zona se reconstruyó sobre el seccionado de 2026 y no se traslada a otro')


class Territorio:
    def __init__(self, raiz, insumos):
        L = lambda p: json.load(open(p, encoding='utf-8'))
        self.U = L(os.path.join(raiz, 'datos', 'unidades.json'))['unidades']
        self.P06 = L(os.path.join(insumos, 'asignacion_p06.json'))
        self.P07 = L(os.path.join(insumos, 'asignacion_capital_p07.json'))
        man = L(os.path.join(raiz, 'datos', 'manifiesto.json'))
        self.casado = {int(y): v['seccionado'] for y, v in man['fuentes']['adrh']['casado']['seccion'].items()}
        alm = L(os.path.join(raiz, 'geo', 'seccion_anual.json'))
        self.codigos = {int(y): {alm['features'][i]['properties']['c'] for i in v['f']} for y, v in alm['anios'].items()}
        self.codigos[2026] = {f['properties']['c'] for f in L(os.path.join(raiz, 'geo', 'seccion_2026.json'))['features']}
        # Zonas ERACIS: validez por seccionado según datos/cambios_seccionado.json (fase P10, e_agregados.py):
        # una sección rompe la zona en el seccionado g si después de g es nueva, suprimida o cambia con 1 - IoU > 1 %.
        self.CB = L(os.path.join(raiz, 'datos', 'cambios_seccionado.json'))['niveles']['seccion']
        self.MUN = sorted(c for c, u in self.U.items() if u['l'] == 'municipio')
        self.SEC = sorted(c for c, u in self.U.items() if u['l'] == 'seccion')

    def unidades(self, nivel):
        return sorted(c for c, u in self.U.items() if u['l'] == nivel)

    def _validez(self, secciones, seccionado, barrio=False):
        """None si el seccionado conserva todas las secciones; si no, el motivo."""
        x = self.P06['seccionado'][str(seccionado)]
        malas = [s for s in secciones if s in x['no_validas'] or s not in self.codigos[seccionado]]
        if not malas:
            return None
        return (MOTIVO_BARRIO if barrio else MOTIVO_PUENTE).format(s=seccionado, n=len(malas))

    def _rompe_eracis(self, s, seccionado):
        for y, ev in self.CB.get(s, {}).items():
            if int(y) > seccionado and (ev['tipo'] in ('nueva', 'suprimida') or (ev['tipo'] == 'cambio' and 1 - ev['iou'] > 0.01)):
                return True
        return False

    def miembros(self, nivel, c, anio, secciones_con_fila):
        """([(nivel, código, peso)], motivo_no_procede) para el año."""
        U = self.U
        sd = self.casado[anio]
        if nivel == 'provincia':
            return [('municipio', m, 1.0) for m in self.MUN], None
        if nivel == 'zonacap':
            z = self.P07['zonas'][c]
            if not z['seccionado'][str(sd)]:
                nv = self.P06['seccionado'][str(sd)]['no_validas']
                n = sum(1 for s in z['secciones'] if nv.get(s, [None])[0] == 'contorno')
                return None, MOTIVO_PUENTE.format(s=sd, n=n)
            return [('seccion', s, 1.0) for s in z['secciones']], None
        if nivel == 'zonass' and c in CAPITAL:
            ss = sorted((s, x['pesos'][c]) for s, x in self.P07['secciones'].items() if c in x['pesos'])
            if not self.P07['centros'][c]['seccionado'][str(sd)]:
                nv = self.P07['centros'][c].get('seccionado_no_validas', {}).get(str(sd), {})
                n = sum(1 for t in nv.values() if t[0] == 'contorno')
                return None, MOTIVO_PUENTE.format(s=sd, n=n)
            return [('seccion', s, w) for s, w in ss], None
        if nivel == 'barrio':
            ss = [s for s in self.SEC if U[s].get('ba') == c]
            mot = self._validez(ss, sd, barrio=True)
            if mot:
                return None, mot
            return [('seccion', s, 1.0) for s in ss], None
        if nivel == 'eracis':
            ss = [s for s in self.SEC if U[s].get('zd') == c]
            malas = [s for s in ss if self._rompe_eracis(s, sd)]
            if malas:
                return None, MOTIVO_ERACIS.format(s=sd, n=len(malas))
            return [('seccion', s, 1.0) for s in ss], None
        if nivel == 'arciprestazgo':
            mm = [('municipio', m, 1.0) for m in self.MUN if U[m].get('a') == c]
            rep = [m for m in self.MUN if 'a' not in U[m]]
            pres = [s for s in secciones_con_fila if s[:5] in rep]
            sin = [s for s in pres if s not in U or 'a' not in U[s]]
            if sin and c in {U[x]['a'] for x in U if U[x]['l'] == 'seccion' and x[:5] in {q[:5] for q in sin} and 'a' in U[x]}:
                return [], None  # secciones sin asignar en el seccionado del año: sin dato
            return mm + [('seccion', s, 1.0) for s in pres if s in U and U[s].get('a') == c], None
        return [('municipio', m, 1.0) for m in self.MUN if U[m].get(CLAVE[nivel]) == c], None


def _celda(V, nivel, c, i):
    r = V.get(nivel, {}).get(c)
    if not r or i >= len(r) or r[i] is None:
        return [None, 'sin_dato']
    return r[i][:2]


def media4(vals, pesos, pesos_ok):
    inc = [(v, w) for (v, s), w, ok in zip(vals, pesos, pesos_ok) if v is not None and s == 'dato' and w and ok]
    wt = sum(w for w in pesos if w)
    wi = sum(w for _, w in inc)
    if not inc or not wt:
        return None, 0.0
    cov = 100 * wi / wt
    if cov < 95:
        return None, round(cov, 2)
    return sum(v * w for v, w in inc) / wi, round(cov, 2)


def suma4(vals, pesos):
    if vals and all(s == 'dato' for _, s in vals):
        return sum(v * p for (v, _), p in zip(vals, pesos)), 100.0
    return None, None


class Ponderador:
    """Peso de cada unidad miembro en el año: población, hogares, renta bruta total o población de un grupo."""
    def __init__(self, V):
        self.V = V  # {fichero: {nivel: {código: fila}}} con pob, thog, rbp, ext, m18, m65a

    def __call__(self, modo, nivel, c, i):
        V = self.V
        p = _celda(V['pob'], nivel, c, i)
        if modo == 'p':
            return p[0], p[1] == 'dato'
        if modo == 'h':
            t = _celda(V['thog'], nivel, c, i)
            return (p[0] / t[0] if p[0] is not None and t[0] else None), p[1] == 'dato' and t[1] == 'dato'
        if modo == 'rb':
            r = _celda(V['rbp'], nivel, c, i)
            return (p[0] * r[0] if p[0] is not None and r[0] is not None else None), p[1] == 'dato' and r[1] == 'dato'
        if modo in ('esp', 'ext'):
            e = _celda(V['ext'], nivel, c, i)
            if p[0] is None or e[0] is None:
                return None, False
            return p[0] * (e[0] if modo == 'ext' else 100 - e[0]) / 100, p[1] == 'dato' and e[1] == 'dato'
        if modo in ('a18', 'a65', 'a1864'):
            a = _celda(V['m18'], nivel, c, i)
            b = _celda(V['m65a'], nivel, c, i)
            if p[0] is None or a[0] is None or b[0] is None:
                return None, False
            f = {'a18': a[0], 'a65': b[0], 'a1864': 100 - a[0] - b[0]}[modo]
            return p[0] * f / 100, p[1] == 'dato' and a[1] == 'dato' and b[1] == 'dato'
        raise ValueError(modo)


def agrega(T, V, anios, modo, decimales, ponderador, anios_pob, niveles=PROPIOS):
    """V: {nivel: {código: fila}} del indicador en sección y municipio. Devuelve (valores, cobertura)."""
    out, cob = {}, {}
    for nivel in niveles:
        out[nivel], cob[nivel] = {}, {}
        for c in T.unidades(nivel):
            fila, cc = [], {}
            for i, y in enumerate(anios):
                ip = anios_pob.index(y)
                con_fila = [s for s, r in ponderador.V['pob']['seccion'].items() if r[ip][1] != 'sin_dato']
                mm, motivo = T.miembros(nivel, c, y, con_fila)
                if motivo:
                    fila.append([None, 'no_procede', motivo])
                    continue
                if not mm:
                    fila.append([None, 'sin_dato'])
                    cc[str(y)] = {'miembros': None, 'excluidos': [], 'pob_cubierta_pct': None, 'estado': 'sin_dato',
                                  'regla': REGLA, 'motivo': 'secciones sin asignar en el seccionado del año'}
                    continue
                vals = [_celda(V, ml, mc, i) for ml, mc, _ in mm]
                if modo == 'suma':
                    v, cov = suma4(vals, [w for *_, w in mm])
                    exc = [mc for (ml, mc, _), (vv, s) in zip(mm, vals) if s != 'dato']
                else:
                    ww = [ponderador(modo, ml, mc, ip) for ml, mc, _ in mm]
                    v, cov = media4(vals, [(a or 0) * w for (a, _), (*_, w) in zip(ww, mm)], [ok for _, ok in ww])
                    exc = [mc for (ml, mc, _), (vv, s), (_, ok) in zip(mm, vals, ww) if vv is None or s != 'dato' or not ok]
                if v is None:
                    fila.append([None, 'sin_dato'])
                else:
                    fila.append([round(v, decimales) if decimales else int(round(v)), 'dato'])
                cc[str(y)] = {'miembros': len(mm), 'excluidos': exc, 'pob_cubierta_pct': cov,
                              'estado': fila[-1][1], 'regla': REGLA}
            out[nivel][c] = fila
            cob[nivel][c] = cc
    return out, cob
