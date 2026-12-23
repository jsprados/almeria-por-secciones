#!/usr/bin/env python3
"""Escribe construir/insumos/padron_grupos.json: hombres y mujeres de cada sección por grupos quinquenales de edad a 1 de enero
de 2022, del Padrón continuo (tabla 0401), que casa con el seccionado de 2023. Con ellos construir/grupos.py da peso a los
porcentajes de un grupo de esa fecha. Las pirámides de 2011 a 2020 están en datos/perfil_padron.json; las de los demás años son
del Censo Anual (datos/perfil.json).

Se para si la tabla no es la que se cargó en construir/insumos/padron.json o si algún recuento no suma lo que dice ese fichero.

Uso: python3 padron_grupos.py CARPETA REPOSITORIO
CARPETA: la de padron_2022_0401.csv, como lo baja scripts/atlas-auditoria5/padron_recuentos.py.
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'scripts', 'atlas-auditoria5'))
import padron_recuentos as pr  # noqa: E402  deja construir/ en la ruta de módulos

ANIO, TABLA = '2022', '0401'


def main():
    carpeta, repo = sys.argv[1:3]
    with open(os.path.join(repo, 'construir', 'insumos', 'padron.json'), encoding='utf-8') as f:
        base = json.load(f)
    origen, esperado = base['procedencia'], {s: dict(zip(base['columnas'], fila)) for s, fila in base['secciones'][ANIO].items()}
    csv = os.path.join(carpeta, pr.fichero(int(ANIO), TABLA))
    huella = pr.ine.sha256(csv)
    if huella != origen['sha256_crudos'][ANIO][TABLA]:
        raise SystemExit('la tabla no es la que se cargó en construir/insumos/padron.json')
    R, grupos = pr.lee(csv), pr.SUMAN[TABLA][1]
    piramide = {s: [[R[g, s][e] for e in grupos] for g in 'HM'] for s in esperado}
    for s, (h, m) in piramide.items():
        r, dos = esperado[s], [a + b for a, b in zip(h, m)]
        if (sum(h), sum(m), sum(dos[:3]), sum(dos[13:])) != (r['hombres'], r['mujeres'], r['de_0_a_14'], r['de_65_y_mas']):
            raise SystemExit(f'{s}: la pirámide no suma los recuentos de construir/insumos/padron.json')
    doc = {'procedencia': {'fuente': origen['fuente'], 'pagina': origen['pagina'], 'enlace': origen['enlace'], 'tabla': TABLA,
                           'consulta': origen['consulta'], 'unidad': 'personas a 1 de enero', 'sha256_crudos': {ANIO: {TABLA: huella}},
                           'contenido': 'piramide: [hombres, mujeres] por grupos quinquenales de edad, de «De 0 a 4 años» a «100 y más años».',
                           'script': 'scripts/atlas-agregados-pendientes/padron_grupos.py'},
           'piramide': {ANIO: piramide}}
    with open(os.path.join(repo, 'construir', 'insumos', 'padron_grupos.json'), 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    print(ANIO, len(piramide), 'secciones')


if __name__ == '__main__':
    main()
