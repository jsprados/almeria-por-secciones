#!/usr/bin/env python3
"""Provincia de Almería en dos indicadores derivados del Atlas, a partir de la tabla 53776 del INE.

- ext (población extranjera, %): 100 menos el porcentaje de población española que publica el INE para la provincia,
  la misma regla que la página aplica a secciones, distritos y municipios (tabla 30850).
- den (densidad, hab./km²): población de la provincia publicada por el INE entre la superficie del límite provincial de
  2026 que usa la página (datos/unidades.json, km2), con un decimal, como el resto del fichero.

El valor anterior (agregado propio) y su cobertura quedan en procedencia.provincia_publicada.agregado_propio_anterior.
Uso: python3 derivados_provincia.py <raíz> <53776.json> --fecha AAAA-MM-DD
"""
import argparse, datetime, io, json, os


def lee(p):
    with io.open(p, encoding='utf-8') as f:
        return json.load(f)


def escribe(p, o):
    with io.open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(o, ensure_ascii=False, separators=(',', ':')))


def serie(t, nombre):
    for s in lee(t):
        md = {m['T3_Variable']: m for m in s['MetaData']}
        if md.get('Provincias', {}).get('Codigo') == '04' and md.get('Conceptos demógraficos', {}).get('Nombre') == nombre:
            return s['COD'], {int(d['Anyo']): d['Valor'] for d in s['Data']}
    raise SystemExit(f'no está «{nombre}»')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('raiz'); ap.add_argument('t53776'); ap.add_argument('--fecha', required=True)
    o = ap.parse_args(); datetime.date.fromisoformat(o.fecha)
    datos = os.path.join(o.raiz, 'datos'); man = lee(os.path.join(datos, 'manifiesto.json'))
    km2 = lee(os.path.join(datos, 'unidades.json'))['unidades']['04']['km2']
    ce, esp = serie(o.t53776, 'Porcentaje de población española')
    cp, pob = serie(o.t53776, 'Población')
    casos = {
        'ext': (lambda a: round(100 - esp[a], 1), f'100 menos el porcentaje de población española de la provincia (serie {ce}), la misma regla que en secciones, distritos y municipios.'),
        'den': (lambda a: round(pob[a] / km2, 1), f'Población de la provincia (serie {cp}) entre la superficie del límite provincial de 2026 ({km2} km²), con un decimal.'),
    }
    for k, (f, texto) in casos.items():
        ruta = os.path.join(datos, k + '.json'); D = lee(ruta)
        ya = D['valores']['provincia']['04']; fila = [[f(a), 'dato'] for a in D['anios']]
        pp = D['procedencia'].get('provincia_publicada')
        if pp is None:
            ca = D.get('cobertura_agregado') or {}
            pp = {'tabla': '53776', 'consulta': o.fecha, 'derivado': texto,
                  'agregado_propio_anterior': {'valores': ya, 'cobertura': ca.get('provincia', ca.get('04')),
                                               'nota': 'Agregado propio de la provincia que publicaba la página hasta el 15 de diciembre de 2026; se sustituye por el derivado del valor del INE.'},
                  'script': 'atlas-provincia/scripts/derivados_provincia.py'}
        D['procedencia']['provincia_publicada'] = pp
        D['valores']['provincia']['04'] = fila
        for clave in ('provincia', '04'):
            (D.get('cobertura_agregado') or {}).pop(clave, None)
        escribe(ruta, D)
        man['ficheros'][k].update({'tabla_provincia': '53776', 'consulta_provincia': o.fecha,
                                   'nota_provincia': ('Provincia: derivada del valor que publica el INE para ella (tabla 53776): ' + texto[0].lower() + texto[1:])})
        print(k, [r[0] for r in fila])
    escribe(os.path.join(datos, 'manifiesto.json'), man)


if __name__ == '__main__':
    main()
