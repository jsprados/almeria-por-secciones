"""Agregación exacta de recuentos por sección a todos los niveles, con la misma regla que build_oda.py:
pertenencia = datos/unidades.json o, si la sección ya no existe, la de su municipio; control = la población sumada
de las secciones de la unidad debe ser igual a la publicada en cpob para la unidad y el año; si no, no se calcula."""
import json, collections as C
from pathlib import Path


class Agregador:
    def __init__(self, base):
        base = Path(base)
        rd = lambda k: json.load(open(base / f'datos/{k}.json'))
        UJ = rd('unidades'); self.U = UJ['unidades']
        self.LVS = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
        self.CPOB = rd('cpob'); self.YC = self.CPOB['anios']; self.LEVELS = list(self.CPOB['valores'])
        self.info = C.Counter(); self.dif = []

    def unidad(self, s, lv):
        if lv == 'seccion': return s
        if lv == 'distrito': return s[:7]
        if lv == 'municipio': return s[:5]
        if lv == 'provincia': return '04'
        k = self.LVS[lv]['clave']; U = self.U
        if s in U and U[s].get(k): return U[s][k]
        if s in U: return None
        return U.get(s[:5], {}).get(k)

    def ref(self, lv, u, y):
        if y not in self.YC: return None
        r = self.CPOB['valores'][lv].get(u, [None] * len(self.YC))[self.YC.index(y)]
        return r

    def agrega(self, cnt, y, pob_key='t', control=True):
        """cnt: {cusec: {clave: recuento}} de las secciones del seccionado del año y (incluye la población en pob_key).
        Devuelve {nivel: {unidad: (dict_suma | None, estado_si_no)}}."""
        out = {}
        miem = {lv: C.defaultdict(list) for lv in self.LEVELS}
        for s in cnt:
            for lv in self.LEVELS:
                u = self.unidad(s, lv)
                if u: miem[lv][u].append(s)
        for lv in self.LEVELS:
            out[lv] = {}
            for u in self.CPOB['valores'][lv]:
                r = self.ref(lv, u, y)
                mm = miem[lv].get(u, [])
                if control and (not r or r[1] != 'dato'):
                    out[lv][u] = (None, r or [None, 'sin_dato']); continue
                if not mm:
                    out[lv][u] = (None, [None, 'sin_dato']); continue
                d = C.Counter()
                for s in mm: d.update(cnt[s])
                if control and abs(d[pob_key] - r[0]) > 0.5:
                    self.info['control_falla'] += 1; self.dif.append((lv, u, y, r[0], d[pob_key]))
                    out[lv][u] = (None, [None, 'no_calculable', 'las secciones de la unidad no se pueden asignar en el seccionado de ese año sin prorrateo; este indicador no se prorratea']); continue
                self.info['control_ok'] += 1
                out[lv][u] = (dict(d), None, len(mm))
        return out
