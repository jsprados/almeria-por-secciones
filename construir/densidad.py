"""Densidad de población (habitantes por km²): den, con la población del Atlas; cden, con la del Censo Anual, y pdden, con la
del Padrón continuo.

- Sección y distrito: población entre la superficie de la unidad en el seccionado con el que casa el dato
  (construir/insumos/superficies.json, calculada sin simplificar sobre los seccionados del INE con
  scripts/atlas-auditoria5/superficies.py).
- Municipio y niveles que reúnen municipios o repartos de la capital con superficie propia: superficie de
  datos/unidades.json, la del límite de 2026.
- Zona de la capital, barrio y zona ERACIS: no procede, con su motivo.
- La densidad de una población publicada como cota es otra cota del mismo sentido.
"""
import json
import os

SIN_DENSIDAD = {
    'zonacap': 'la superficie de la zona es la de sus secciones enteras, y en varias de ellas el mapa municipal solo zonifica '
               'una parte; la densidad no describe la zona',
    'barrio': 'la superficie del barrio es la de sus secciones enteras, que en varias incluye monte, puerto, rambla o suelo '
              'rústico; la densidad no describe el barrio',
    'eracis': 'la superficie de la zona es la de sus secciones enteras, que pueden incluir suelo rústico o barrios fuera de '
              'la zona; la densidad no describe la zona',
}
# El Atlas de 2021 y el Padrón de 2022 casan con el seccionado de 2023, en el que 0406603001 ya se había partido en dos: su
# población no corresponde a esa superficie (datos/manifiesto.json, notas_casado).
SIN_SUPERFICIE = {('adrh', '0406603001', 2021), ('padron', '0406603001', 2022)}


class Superficies:
    def __init__(self, raiz, insumos):
        L = lambda p: json.load(open(p, encoding='utf-8'))
        self.anuales = L(os.path.join(insumos, 'superficies.json'))
        self.unidades = L(os.path.join(raiz, 'datos', 'unidades.json'))['unidades']

    def km2(self, nivel, c, seccionado):
        if nivel in ('seccion', 'distrito'):
            anual = self.anuales[nivel].get(str(seccionado))
            if anual is None:
                raise ValueError(f'faltan las superficies del seccionado de {seccionado} en construir/insumos/superficies.json: '
                                 'scripts/atlas-auditoria5/superficies.py las calcula con el fichero del INE')
            return anual.get(c)
        return self.unidades[c].get('km2')


def construye(S, pob, casado, fuente):
    """pob: documento de población (pob o cpob) generado en la misma ejecución. casado: {año: seccionado}."""
    anios, V = pob['anios'], {}
    for nv, us in pob['valores'].items():
        V[nv] = {}
        for c, fila in us.items():
            out = []
            for y, celda in zip(anios, fila):
                v, estado = celda[:2]
                if nv in SIN_DENSIDAD:
                    out.append([None, 'no_procede', SIN_DENSIDAD[nv]])
                elif v is None:
                    out.append(list(celda))
                else:
                    km2 = None if (fuente, c, y) in SIN_SUPERFICIE else S.km2(nv, c, casado[y])
                    out.append([round(v / km2, 1), estado] if km2 else [None, 'sin_dato'])
            V[nv][c] = out
    # una suma sin valor lo está por la población de alguno de sus miembros, que la cobertura nombra
    cobertura = {}
    for nv, us in (pob.get('cobertura_agregado') or {}).items():
        for c, por_anio in us.items():
            sin = {y: x for y, x in por_anio.items() if x['estado'] == 'sin_dato'}
            if sin and nv not in SIN_DENSIDAD:
                cobertura.setdefault(nv, {})[c] = sin
    p = pob['procedencia']
    origen = {k: p[k] for k in ('consulta', 'fichero_origen', 'sha256_crudos', 'provincia_publicada') if k in p}
    return {'procedencia': {'fuente': p['fuente'], 'tabla': p['tabla'], 'indicador': 'Densidad de población',
                            'unidad': 'habitantes por km²', 'niveles': list(V), 'anios': anios, 'construido_por': 'construir/todo.py', **origen},
            'anios': anios, 'valores': V, **({'cobertura_agregado': cobertura} if cobertura else {})}
