"""Nombre de lugar de las secciones censales: su entidad singular con más tramos de calle.

Una sección se nombra con su municipio y su código («Roquetas de Mar 02-003»), que no dice dónde está. Este script añade el
lugar («Aguadulce») en el campo «e» de datos/unidades.json, con la misma regla con la que se asignaron los arciprestazgos:

- La entidad singular de cada tramo sale de datos/callejero.json (Callejero del Censo Electoral del INE). La de la sección es
  la que reúne más tramos.
- No se pone cuando es la que da nombre al municipio, que ya está en el nombre de la sección.
- Lleva «y otras» cuando reúne menos de la mitad de los tramos.
- El callejero escribe en mayúsculas, casi siempre sin acentos y con nombres recortados: la grafía es la de la capa de
  entidades singulares de los Datos Espaciales de Referencia de Andalucía (DERA) del IECA, casada por municipio y nombre.

Deja el recuento de cada sección en datos/comprobaciones.json, «entidades».

Uso: python3 entidades_secciones.py REPO 07_02_EntidadSingular.dbf
El .dbf está dentro de 094-dera-7-sistema-urbano.zip, en
https://www.juntadeandalucia.es/institutodeestadisticaycartografia/dega/datos-espaciales-de-referencia-de-andalucia-dera/descarga-de-informacion
Una segunda ejecución no cambia nada."""
import collections
import hashlib
import json
import os
import re
import struct
import sys
import unicodedata

# nombres que el callejero recorta y no casan con los de DERA
RECORTADOS = {('04052', 'FUENSANTA (LA)-VILLA INES'): 'La Fuensanta', ('04079', 'PARADOR HORTICHUELAS (EL)'): 'El Parador de las Hortichuelas',
              ('04079', 'URBANIZACION ROQUETAS MAR'): 'Urbanización Roquetas de Mar'}
REGLA = ('entidad singular con más tramos de calle de la sección en el callejero del INE; no se pone si es la que da nombre al municipio; '
         'con «y otras» si reúne menos de la mitad de los tramos')
FUENTES = {'entidad': 'INE, Callejero del Censo Electoral, enero de 2026 (datos/callejero.json)',
           'grafia': 'IECA, Datos Espaciales de Referencia de Andalucía (DERA), 07 Sistema urbano, capa 07_02_EntidadSingular'}


def clave(nombre):
    """Nombre sin acentos ni signos, en mayúsculas y con el artículo delante."""
    nombre = re.sub(r'^(.+?),? \((.+?)\)|^(.+), (El|La|Los|Las)$', lambda m: f'{m[2]} {m[1]}' if m[2] else f'{m[4]} {m[3]}', nombre)
    plano = unicodedata.normalize('NFD', nombre).encode('ascii', 'ignore').decode().upper()
    return re.sub(r'[^A-Z0-9]+', ' ', plano).strip()


def lee_dbf(ruta, codificacion='utf-8'):
    """Filas de un .dbf como diccionarios de texto."""
    with open(ruta, 'rb') as f:
        datos = f.read()
    n, inicio, largo = struct.unpack('<IHH', datos[4:12])
    campos, p = [], 32
    while datos[p] != 0x0D:
        campos.append((datos[p:p + 11].split(b'\0')[0].decode(), datos[p + 16]))
        p += 32
    for i in range(n):
        fila, q = {}, inicio + i * largo + 1
        for nombre, ancho in campos:
            fila[nombre] = datos[q:q + ancho].decode(codificacion).strip()
            q += ancho
        yield fila


def main(repo, dbf, consulta):
    def ruta(n):
        return os.path.join(repo, 'datos', n)

    def lee(n):
        with open(ruta(n), encoding='utf-8') as f:
            return json.load(f)

    U, C, K = lee('unidades.json'), lee('callejero.json'), lee('comprobaciones.json')
    grafia = {(x['cod_mun'], clave(x['nombre'])): re.sub(r'^(.+) \((El|La|Los|Las)\)$', r'\2 \1', x['nombre'])
              for x in lee_dbf(dbf) if x['cod_mun'].startswith('04')}
    tramos = collections.defaultdict(collections.Counter)
    for m, vias in C['m'].items():
        for *_, tt in vias:
            for t in tt:
                tramos[m + t[0]][C['lugares'][m][t[6]].split(' · ')[0]] += 1

    secciones, puestas, iguales, distintas = U['unidades'], {}, 0, []
    for c in sorted(k for k, u in secciones.items() if u['l'] == 'seccion'):
        (e, n), m, total = tramos[c].most_common(1)[0], c[:5], sum(tramos[c].values())
        nombre = RECORTADOS.get((m, e)) or grafia.get((m, clave(e)))
        previa = secciones[c].pop('e', None)
        if previa:
            igual = clave(previa.removesuffix(' y otras')) in (clave(e), clave(nombre or e))
            iguales += igual
            distintas += [] if igual else [c]
        if clave(e) == clave(secciones[m]['n']):
            continue
        if nombre is None:
            raise SystemExit(f'{c}: «{e}» no está entre las entidades singulares de DERA del municipio {m}')
        secciones[c]['e'] = nombre + (' y otras' if 2 * n < total else '')
        puestas[c] = [nombre, n, total]
    if distintas:
        raise SystemExit(f'la regla da otra entidad que la publicada en {", ".join(distintas)}')

    n = sum(u['l'] == 'seccion' for u in secciones.values())
    U['procedencia']['entidades'] = (
        f'Nombre de lugar de {len(puestas)} de las {n} secciones: {REGLA}. Las demás tienen como principal la entidad que da nombre al '
        f'municipio. Entidad: {FUENTES["entidad"]}. Grafía: {FUENTES["grafia"]}, consulta del {consulta}. Recuento de cada sección en '
        'datos/comprobaciones.json, entidades.')
    with open(dbf, 'rb') as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    K['entidades'] = {'regla': REGLA, 'fuentes': FUENTES, 'consulta': consulta, 'sha256_dbf': sha,
                      'campos': ['entidad', 'tramos de la entidad en la sección', 'tramos de la sección'], 'secciones': puestas}
    for nombre, doc in (('unidades.json', U), ('comprobaciones.json', K)):
        with open(ruta(nombre), 'w', encoding='utf-8') as f:
            f.write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
    print(f'{len(puestas)} secciones con nombre de lugar en {len({c[:5] for c in puestas})} municipios, '
          f'{sum(2 * a < b for _, a, b in puestas.values())} con «y otras»; {iguales} de las publicadas, iguales')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else '2026-12-22')
