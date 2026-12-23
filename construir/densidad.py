"""Densidad de población (habitantes por km²): den, con la población del Atlas; cden, con la del Censo Anual, y pdden, con la
del Padrón continuo.

- Sección y distrito: población entre la superficie de la unidad en el seccionado con el que casa el dato
  (construir/insumos/superficies.json, calculada sin simplificar sobre los seccionados del INE con
  scripts/atlas-auditoria5/superficies.py).
- Municipio y niveles que reúnen municipios o centros de servicios sociales de la capital: superficie de
  datos/unidades.json, la del límite de 2026.
- Barrio, zona de la capital y zona ERACIS: la suma de las superficies de las mismas secciones con las que se calcula su
  población en ese seccionado (agregados.Territorio), y lo mismo en el arciprestazgo cuando alguna cruza su límite. Es la
  densidad bruta de secciones enteras: varias incluyen monte, puerto, rambla o suelo rústico, y la densidad del suelo
  habitado es mayor.
- La densidad de una población publicada como cota es otra cota del mismo sentido, redondeada hacia su lado
  (agregados.redondea). La de una suma sin alguno de sus miembros (regla 4) descuenta también la superficie de esos miembros.
"""
import json
import os

import agregados

POR_SECCIONES = ('barrio', 'zonacap', 'eracis')
# El Atlas de 2021 y el Padrón de 2022 casan con el seccionado de 2023, en el que 0406603001 ya se había partido en dos: su
# población no corresponde a esa superficie (datos/manifiesto.json, notas_casado).
SIN_SUPERFICIE = {('adrh', '0406603001', 2021), ('padron', '0406603001', 2022)}


class Superficies:
    def __init__(self, raiz, insumos):
        L = lambda p: json.load(open(p, encoding='utf-8'))
        self.anuales = L(os.path.join(insumos, 'superficies.json'))
        self.T = agregados.Territorio(raiz, insumos, {})
        self.unidades = self.T.U

    def _anual(self, nivel, seccionado):
        anual = self.anuales[nivel].get(str(seccionado))
        if anual is None:
            raise ValueError(f'faltan las superficies del seccionado de {seccionado} en construir/insumos/superficies.json: '
                             'scripts/atlas-auditoria5/superficies.py las calcula con el fichero del INE')
        return anual

    def km2(self, nivel, c, seccionado):
        if nivel in ('seccion', 'distrito'):
            return self._anual(nivel, seccionado).get(c)
        if nivel in POR_SECCIONES or self.T.aproximada(nivel, c, seccionado):
            de_seccion = self._anual('seccion', seccionado)
            return (sum(de_seccion[s] for s in self.T.secciones(nivel, c, seccionado))
                    + sum(self.unidades[m]['km2'] for m in self.T.MUN if self.unidades[m].get(agregados.CLAVE[nivel]) == c))
        return self.unidades[c].get('km2')


def construye(S, pob, casado, fuente):
    """pob: documento de población (pob o cpob) generado en la misma ejecución. casado: {año: seccionado}."""
    anios, V, declarada = pob['anios'], {}, pob.get('cobertura_agregado') or {}
    for nv, us in pob['valores'].items():
        V[nv] = {}
        for c, fila in us.items():
            out = []
            for y, celda in zip(anios, fila):
                v, estado = celda[:2]
                if v is None:
                    out.append(list(celda))
                else:
                    km2 = None if (fuente, c, y) in SIN_SUPERFICIE else S.km2(nv, c, casado[y])
                    for m in declarada.get(nv, {}).get(c, {}).get(str(y), {}).get('excluidos', ()):
                        km2 -= S.km2('municipio' if len(m) == 5 else 'seccion', m, casado[y])
                    out.append([agregados.redondea(v / km2, estado, 1), estado] if km2 else [None, 'sin_dato'])
            V[nv][c] = out
    cobertura = {}
    for nv, us in declarada.items():
        for c, por_anio in us.items():
            sin = {y: x for y, x in por_anio.items() if x['excluidos']}
            if sin:
                cobertura.setdefault(nv, {})[c] = sin
    p = pob['procedencia']
    origen = {k: p[k] for k in ('consulta', 'fichero_origen', 'sha256_crudos', 'provincia_publicada') if k in p}
    return {'procedencia': {'fuente': p['fuente'], 'tabla': p['tabla'], 'indicador': 'Densidad de población',
                            'unidad': 'habitantes por km²', 'niveles': list(V), 'anios': anios, 'construido_por': 'construir/todo.py', **origen},
            'anios': anios, 'valores': V, **({'cobertura_agregado': cobertura} if cobertura else {})}
