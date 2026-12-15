#!/usr/bin/env python3
"""Umbrales fijos por sexo del Atlas (INE, tabla 30844; provincia, tabla 53690).

Crea datos/u5H.json, u5M.json, u75H.json, u75M.json, u10H.json y u10M.json con municipio, distrito y sección
(tabla 30844) y provincia (tabla 53690), y sus entradas en datos/manifiesto.json. Antes de escribir comprueba que el
total de ambos sexos del fichero coincide celda a celda con datos/u5.json, u75.json y u10.json.

Estados, de las notas del INE: «Se oculta» -> oculto; «por encima de la cota superior» -> cota_superior (con su valor);
«por debajo de la cota inferior» -> cota_inferior; unidad del fichero de ambos sexos sin fila en la tabla -> sin_dato.
No hay agregados propios: harían falta la población por sexo de cada unidad, que el Atlas no publica.

Uso: python3 umbrales_sexo.py <raíz> <30844.json> <53690.json> --fecha AAAA-MM-DD
"""
import argparse, datetime, io, json, os

NV = {'Municipios': 'municipio', 'Distritos': 'distrito', 'Secciones': 'seccion'}
UM = {'Población con ingresos por unidad de consumo por debajo de 5.000 Euros': ('u5', '5.000 €'),
      'Población con ingresos por unidad de consumo por debajo de 7.500 Euros': ('u75', '7.500 €'),
      'Población con ingresos por unidad de consumo por debajo de 10.000 Euros': ('u10', '10.000 €')}
SX = {'Hombres': ('H', 'hombres'), 'Mujeres': ('M', 'mujeres'), 'Total': ('T', None)}


def lee(p):
    with io.open(p, encoding='utf-8') as f:
        return json.load(f)


def escribe(p, o):
    with io.open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(o, ensure_ascii=False, separators=(',', ':')))


def celda(d):
    notas = ' '.join(n.get('texto', '') for n in d.get('Notas', []))
    v = d.get('Valor')
    if 'Se oculta' in notas:
        return [None, 'oculto']
    if 'cota superior' in notas:
        return [v, 'cota_superior']
    if 'cota inferior' in notas:
        return [v, 'cota_inferior']
    if notas:
        raise SystemExit(f'nota desconocida: {notas}')
    if not isinstance(v, (int, float)):
        raise SystemExit(f'celda sin valor y sin nota: {d}')
    return [v, 'dato']


def tabla(ruta):
    out = {}
    for s in lee(ruta):
        md = {m['T3_Variable']: m for m in s['MetaData']}
        if md.get('Tipo de dato', {}).get('Nombre') != 'Dato base':
            continue
        u, _ = UM[md['Distribución de la renta']['Nombre']]
        sx = SX[md['Sexo']['Nombre']][0]
        if 'Provincias' in md:
            if md['Provincias']['Codigo'] != '04':
                continue
            lv, c = 'provincia', '04'
        else:
            lv = next(NV[k] for k in NV if k in md)
            c = md[[k for k in NV if k in md][0]]['Codigo']
        for d in s['Data']:
            if d.get('T3_TipoDato') != 'Definitivo':
                raise SystemExit(f'{s["COD"]} {d["Anyo"]} no es definitivo')
            out[(u, sx, lv, c, int(d['Anyo']))] = celda(d)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raiz'); ap.add_argument('t30844'); ap.add_argument('t53690')
    ap.add_argument('--fecha', required=True)
    o = ap.parse_args()
    datetime.date.fromisoformat(o.fecha)
    datos = os.path.join(o.raiz, 'datos')
    T = tabla(o.t30844); P = tabla(o.t53690)
    man = lee(os.path.join(datos, 'manifiesto.json'))
    nuevos = []
    for nombre_ine, (u, etiqueta) in UM.items():
        base = lee(os.path.join(datos, u + '.json'))
        anios = base['anios']
        # control: el total de ambos sexos reproduce el fichero de la página en los tres niveles publicados
        for lv in ('municipio', 'distrito', 'seccion'):
            for c, fila in base['valores'][lv].items():
                for a, r in zip(anios, fila):
                    t = T.get((u, 'T', lv, c, a))
                    if t is None:
                        if r[1] != 'sin_dato':
                            raise SystemExit(f'{u} {lv} {c} {a}: falta en 30844 y la página tiene {r}')
                    elif t != r:
                        raise SystemExit(f'{u} {lv} {c} {a}: 30844 da {t} y la página {r}')
        for sx, (s1, sl) in SX.items():
            if s1 == 'T':
                continue
            k = u + s1
            val = {'provincia': {'04': [P[(u, s1, 'provincia', '04', a)] for a in anios]}}
            for lv in ('municipio', 'distrito', 'seccion'):
                val[lv] = {c: [T.get((u, s1, lv, c, a), [None, 'sin_dato']) for a in anios] for c in base['valores'][lv]}
            proc = {'fuente': base['procedencia']['fuente'], 'tabla': '30844',
                    'indicador': f'Ingresos por unidad de consumo bajo {etiqueta}, {sl}', 'umbral': u, 'sexo': s1, 'grupo': 'total',
                    'unidad': '% de la población', 'niveles': ['provincia', 'municipio', 'distrito', 'seccion'], 'anios': anios,
                    'consulta': o.fecha,
                    'fichero_origen': f'30844.json (municipios, distritos y secciones, ambos sexos y por sexo), aportado por el usuario el {o.fecha}',
                    'control': 'El total de ambos sexos del mismo fichero coincide celda a celda (valor y estado) con datos/' + u + '.json.',
                    'agregados': 'No se agrega a comarca ni a los demás ámbitos propios: haría falta la población por sexo de cada unidad, que el Atlas no publica.',
                    'provincia_publicada': {'tabla': '53690', 'consulta': o.fecha,
                                            'texto': 'Provincia: valor que publica el INE en los resultados nacionales, por comunidades autónomas y provincias del Atlas; no es un agregado de la página.'},
                    'script': 'atlas-umbrales-sexo/scripts/umbrales_sexo.py'}
            escribe(os.path.join(datos, k + '.json'), {'procedencia': proc, 'anios': anios, 'valores': val})
            man['ficheros'][k] = {'fuente': 'adrh', 'consulta': o.fecha, 'tabla': '30844', 'agregado_propio': [], 'anios': anios,
                                  'ultimo': anios[-1], 'aportado': o.fecha, 'tabla_provincia': '53690', 'consulta_provincia': o.fecha}
            nuevos.append(k)
    a = man['fuentes']['adrh']
    for t in a['tablas']:
        if t['tabla'] == '30844':
            t['ficheros'] = sorted(set(t['ficheros']) | set(nuevos)); t['consulta'] = sorted(set(t['consulta']) | {o.fecha}); t['aportado'] = sorted(set(t['aportado']) | {o.fecha})
        if t['tabla'] == '53690':
            t['ficheros'] = sorted(set(t['ficheros']) | set(nuevos))
    escribe(os.path.join(datos, 'manifiesto.json'), man)
    print('creados:', ', '.join(nuevos))


if __name__ == '__main__':
    main()
