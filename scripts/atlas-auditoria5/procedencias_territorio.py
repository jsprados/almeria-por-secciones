"""Pone en las procedencias publicadas la regla de pertenencia vigente.

Hasta la versión 1.4.0 un barrio, una zona de la capital o una zona ERACIS solo se calculaba en los años cuyo seccionado
conservaba todas las secciones con que se delimitó en 2026. La cadena (construir/agregados.py, Territorio) la forma ahora en
cada periodo con las secciones de su seccionado que componen el mismo territorio, y los textos de los ficheros repetían la
regla antigua. Cambia solo texto: ningún valor.

Uso: python3 procedencias_territorio.py REPO. Una segunda ejecución no cambia nada.
Después, python3 construir/compendios.py --escribe: datos/ficha.json guarda la huella de los ficheros que repite."""
import collections
import glob
import json
import os
import re
import sys

VIGENTE = 'en cada periodo, con las secciones de su seccionado que componen el mismo territorio (si alguna cruza el límite, «no procede»)'
CAMBIOS = [
    ('solo en los años cuyo seccionado conserva todas sus secciones', VIGENTE),
    ('En la capital, solo los años cuyo seccionado conserva las secciones asignadas.',
     f'Las unidades que parten un municipio se forman {VIGENTE}; los centros de la capital, solo en los años cuyo seccionado conserva '
     'las secciones asignadas.'),
    ('sus municipios enteros o sus secciones, casadas con el seccionado de cada convocatoria; solo cuando ese seccionado conserva las '
     'secciones asignadas con el de 2026 (las mismas reglas que el Censo), y en los arciprestazgos que parten municipios, solo si sus '
     'secciones no cambian de contorno después del seccionado de la convocatoria.',
     'sus municipios enteros o las secciones del seccionado de cada convocatoria que componen el mismo territorio (las mismas reglas que el '
     'Censo); si alguna cruza el límite, «no procede».')]
SUPERFICIE = re.compile(r'\((\d+)\.(\d+) km²\)')


def cambia(texto, cuenta):
    for antes, ahora in CAMBIOS:
        if antes in texto:
            texto = texto.replace(antes, ahora)
            cuenta[antes[:60]] += 1
    m = SUPERFICIE.search(texto)
    if m:
        km2 = f'{float(f"{m[1]}.{m[2]}"):,.2f}'.replace(',', ' ').replace('.', ',').replace(' ', '.')
        texto = texto.replace(m[0], f'({km2} km²)')
        cuenta['superficie con coma decimal'] += 1
    return texto


def recorre(x, cuenta):
    if isinstance(x, dict):
        return {k: v if k in ('valores', 'cobertura_agregado') else recorre(v, cuenta) for k, v in x.items()}
    if isinstance(x, list):
        return [recorre(v, cuenta) for v in x]
    return cambia(x, cuenta) if isinstance(x, str) else x


def main():
    cuenta, ficheros = collections.Counter(), 0
    for ruta in sorted(glob.glob(os.path.join(sys.argv[1], 'datos', '*.json'))):
        with open(ruta, encoding='utf-8', newline='') as f:
            texto = f.read()
        doc = json.loads(texto)
        n = sum(cuenta.values())
        nuevo = recorre(doc, cuenta)
        if sum(cuenta.values()) == n:
            continue
        if json.dumps(doc, ensure_ascii=False, separators=(',', ':')) != texto:
            sys.exit(f'{ruta}: el fichero no está en el formato compacto de datos/')
        with open(ruta, 'w', encoding='utf-8', newline='') as f:
            f.write(json.dumps(nuevo, ensure_ascii=False, separators=(',', ':')))
        ficheros += 1
    print(ficheros, 'ficheros;', dict(cuenta))


if __name__ == '__main__':
    main()
