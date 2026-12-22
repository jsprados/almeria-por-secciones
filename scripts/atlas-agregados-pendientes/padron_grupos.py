#!/usr/bin/env python3
"""Escribe construir/insumos/padron_grupos.json: los recuentos del Padrón continuo por sección que hacen falta como peso de los
porcentajes de un grupo (construir/grupos.py) y que no están ya en datos/ ni en insumos/padron.json.

- extranjeros: hombres y mujeres de nacionalidad extranjera a 1 de enero de 2016 a 2020 y de 2022 (tabla 0402).
- piramide: hombres y mujeres por grupos quinquenales de edad a 1 de enero de 2022 (tabla 0401), que casa con el seccionado de
  2023. Las de 2011 a 2020 están en datos/perfil_padron.json; las de los demás años son del Censo Anual (datos/perfil.json).

Se para si las tablas no son las que se cargaron en insumos/padron.json o si algún recuento no suma lo que dice ese fichero.

Uso: python3 padron_grupos.py CARPETA REPOSITORIO
CARPETA: padron_<año>_0402.csv de esos años y padron_2022_0401.csv, como los baja scripts/atlas-auditoria5/padron_recuentos.py.
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'scripts', 'atlas-auditoria5'))
import padron_recuentos as pr  # noqa: E402  deja construir/ en la ruta de módulos

ANIOS, PIRAMIDE = [2016, 2017, 2018, 2019, 2020, 2022], 2022
CONTINENTES = ['Africana', 'Americana', 'Asiática', 'Europea (excepto Española)', 'Resto']


def main():
    carpeta, repo = sys.argv[1:3]
    ruta = os.path.join(repo, 'construir', 'insumos', 'padron.json')
    with open(ruta, encoding='utf-8') as f:
        base = json.load(f)
    origen, recuento = base['procedencia'], {y: {s: dict(zip(base['columnas'], fila)) for s, fila in ss.items()} for y, ss in base['secciones'].items()}
    huellas = {}

    def tabla(anio, t):
        f = os.path.join(carpeta, pr.fichero(anio, t))
        huellas.setdefault(str(anio), {})[t] = pr.ine.sha256(f)
        if huellas[str(anio)][t] != origen['sha256_crudos'][str(anio)][t]:
            raise SystemExit(f'{anio}, {t}: la tabla no es la que se cargó en construir/insumos/padron.json')
        return pr.lee(f)

    extranjeros = {}
    for y in ANIOS:
        R, esperado = tabla(y, '0402'), recuento[str(y)]
        x = {s: [sum(R[g, s][c] for c in CONTINENTES) for g in 'HM'] for s in esperado}
        mal = [s for s, r in esperado.items() if sum(x[s]) != sum(r['nac_' + c] for c in ('europa', 'africa', 'america', 'asia', 'resto'))]
        if mal or {s for g, s in R if s != '04'} != set(esperado):
            raise SystemExit(f'{y}: la población extranjera no es la de construir/insumos/padron.json en {mal[:5]}')
        extranjeros[y] = x
    R, esperado = tabla(PIRAMIDE, '0401'), recuento[str(PIRAMIDE)]
    grupos = pr.SUMAN['0401'][1]
    piramide = {s: [[R[g, s][e] for e in grupos] for g in 'HM'] for s in esperado}
    for s, (h, m) in piramide.items():
        r, dos = esperado[s], [a + b for a, b in zip(h, m)]
        if (sum(h), sum(m), sum(dos[:3]), sum(dos[13:])) != (r['hombres'], r['mujeres'], r['de_0_a_14'], r['de_65_y_mas']):
            raise SystemExit(f'{PIRAMIDE}, {s}: la pirámide no suma los recuentos de construir/insumos/padron.json')
    doc = {'procedencia': {'fuente': origen['fuente'], 'pagina': origen['pagina'], 'enlace': origen['enlace'], 'tablas': ['0401', '0402'],
                           'consulta': origen['consulta'], 'unidad': 'personas a 1 de enero', 'sha256_crudos': huellas,
                           'contenido': 'extranjeros: [hombres, mujeres] de nacionalidad extranjera por sección. piramide: [hombres, mujeres] por grupos '
                                        'quinquenales de edad, de «De 0 a 4 años» a «100 y más años».',
                           'script': 'scripts/atlas-agregados-pendientes/padron_grupos.py'},
           'extranjeros': extranjeros, 'piramide': {PIRAMIDE: piramide}}
    with open(os.path.join(repo, 'construir', 'insumos', 'padron_grupos.json'), 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    print({y: len(x) for y, x in extranjeros.items()}, {PIRAMIDE: len(piramide)})


if __name__ == '__main__':
    main()
