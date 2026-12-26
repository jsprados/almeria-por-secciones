"""Contornos que los seccionados del INE de 2011 a 2022 asignan a otro código, y cartografías corregidas para las fuentes que
siguen al código.

En catorce grupos de secciones, el fichero del INE de algunos años da a un código el contorno de la sección vecina, o pone la
linde en otro sitio, y un fichero posterior lo arregla. No es un cambio de sección: la unión del grupo no cambia y los portales
que el callejero del INE da a cada código ese mismo año caen fuera de su contorno, y dentro del posterior (prueba_portales.py,
que tiene el criterio y falla si CASOS no es lo que lo cumple). El Atlas de renta, el Padrón y las mesas electorales asignan la
población por el código, así que su dato se dibujaba en el polígono vecino y su densidad salía de una superficie ajena. El Censo
Anual, SERPAVI, las viviendas turísticas y EPABRA la asignan por el contorno, y con el fichero del INE están bien: por eso el
arreglo va por fuente.

Un contorno se sustituye por el que el propio INE publica después (CASOS), entero y sin retocar. No cambia ningún código ni
ningún dato. EPABRA de 2022 es otro caso: el IECA la calcula con el seccionado de 2022 y las altas y bajas de 2023, y no con uno
de los dos (EPABRA_2022, contrastado con los contornos que publica el IECA: 458 de 458).

Cartografías: «2016c» es el seccionado de 2016 con los contornos corregidos, y «2022f», el de EPABRA de 2022. En la página se
nombran por su año. Escribe:
- construir/insumos/contornos_corregidos.json: casos, qué contorno lleva cada código en cada cartografía y qué fuente la usa;
- geo/seccion_anual.json: cada cartografía, como una lista más de polígonos del almacén;
- datos/manifiesto.json: su entrada en geometria, qué secciones y años corrige (lo que avisa la página) y, en el casado de cada
  fuente, «cartografia»;
- construir/insumos/superficies.json: la superficie de sus secciones;
- datos/cambios_seccionado.json, «corregidos»: los cambios de contorno de esas secciones en la serie de las fuentes que usan cada
  cartografía («c» y «f»).
Después hay que ejecutar prueba_portales.py, prueba_contornos.py, scripts/atlas-auditoria5/territorio_anual.py y la cadena.

Uso: python3 contornos_corregidos.py CARPETA_DE_ZIPS REPO"""
import collections
import datetime
import json
import os
import sys

from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, 'atlas-auditoria5'))
import cambios_desde_2011  # noqa: E402
import geometria_anual  # noqa: E402
import seccionado_ine as si  # noqa: E402

CAMBIADO, LINDE = 'el código de una lleva el contorno de la otra', 'la linde entre las dos está en otro sitio'
# de: el seccionado posterior que da a cada código su contorno; une: los códigos en los que se había partido ese año
CASOS = [
    {'id': 'vicar-001-011', 'que': CAMBIADO, 'seccionados': [2014, 2022],
     'de': {'0410201001': 2023, '0410201007': 2023, '0410201011': 2023, '0410201013': 2023},
     'nota': 'El INE retoca en 2023, a la vez, la linde de 0410201001 y 0410201011 con 0410201007 y 0410201013: van los cuatro contornos.'},
    {'id': 'el-ejido-028-045', 'que': CAMBIADO, 'seccionados': [2014, 2017], 'de': {'0490201028': 2018, '0490201045': 2018}},
    {'id': 'almeria-023-040', 'que': LINDE, 'seccionados': [2011, 2017], 'de': {'0401307023': 2018, '0401307040': 2018},
     'nota': 'De 2011 a 2013, el código 0401307023 lleva el contorno de 0401307024 y al revés. En el callejero de 2014, varias calles pasan de '
             '0401307040 a 0401307023: la linde que tenían antes no la dibuja ningún fichero del INE, y por eso la primera sigue con portales fuera.'},
    {'id': 'almeria-024-041', 'que': LINDE, 'seccionados': [2011, 2018], 'de': {'0401307024': 2019, '0401307041': 2019}},
    {'id': 'almeria-021-022', 'que': LINDE, 'seccionados': [2011, 2013], 'de': {'0401307021': 2014, '0401307022': 2016},
     'nota': 'En 2014 y 2015, 0401307022 está partida en dos, con 0401307046: su contorno es el de 2016.'},
    {'id': 'el-ejido-018-039', 'que': LINDE, 'seccionados': [2011, 2013], 'de': {'0490201018': 2014, '0490201039': 2014}},
    {'id': 'dalias-001-002', 'que': LINDE, 'seccionados': [2011, 2013], 'de': {'0403801001': 2014, '0403801002': 2014}},
    {'id': 'gador-001-002', 'que': LINDE, 'seccionados': [2011, 2013], 'de': {'0404701001': 2014, '0404701002': 2014}},
    {'id': 'huercal-003-006', 'que': LINDE, 'seccionados': [2011, 2013], 'de': {'0405201003': 2014, '0405201006': 2014},
     'une': {'0405201006': ['0405201006', '0405201010']}, 'nota': 'En 2014 se parte 0405201006 y nace 0405201010: su contorno es la unión de las dos.'},
    {'id': 'velez-blanco-1001-2001', 'que': LINDE, 'seccionados': [2011, 2013], 'de': {'0409801001': 2014, '0409802001': 2014}},
    {'id': 'almeria-014-035', 'que': LINDE, 'seccionados': [2011, 2013], 'de': {'0401307014': 2014, '0401307035': 2014}},
    {'id': 'almeria-8001-8005', 'que': LINDE, 'seccionados': [2011, 2013], 'de': {'0401308001': 2014, '0401308005': 2014},
     'une': {'0401308005': ['0401308005', '0401308009']}, 'nota': 'En 2014 se parte 0401308005 y nace 0401308009: su contorno es la unión de las dos.'},
    {'id': 'chirivel-001-002', 'que': LINDE, 'seccionados': [2011, 2013], 'de': {'0403701001': 2014, '0403701002': 2014}},
    {'id': 'adra-004', 'que': LINDE, 'seccionados': [2011, 2013],
     'de': {f'04003{c}': 2014 for c in ('01002', '01004', '01005', '02001', '02002', '02003', '03001', '03002', '04001')},
     'nota': 'El INE retoca en 2014, a la vez, las lindes de 0400301004 y de otras ocho del casco: van los nueve contornos.'},
]
# EPABRA de 2022: seccionado de 2022 con las secciones que el de 2023 une a otra
EPABRA_2022 = {'seccionado': 2022, 'cambia': {c: {'de': 2023} for c in ('0401302002', '0401306024', '0401306031', '0405901001')},
               'quita': ['0401302003', '0401306023', '0405902001']}
# Cartografía que usa cada fuente. Las que no están aquí siguen al contorno del INE.
FUENTES = {'adrh': 'c', 'padron': 'c', 'simap': 'c', 'elec': 'c', 'epabra': 'f'}
SIN_USO = '2022c'  # ninguna fuente que siga al código casa con el seccionado de 2022: solo enlaza el de 2021 con el de 2023
# Secciones cuya superficie se multiplica o divide por 1,5 o más con la misma población y que no son un error. La regla E18 del
# comprobador falla si aparece otra; prueba_portales.py mide cuántos de sus portales caen dentro de la linde de antes y de la nueva.
HUERCAL_OVERA = 'Huércal-Overa se reorganiza: once secciones cambian de linde, con un alta y una baja, y el contorno posterior no mejora el conjunto'
REVISADOS = {
    2014: {**{c: 'linde nueva entre 0401306020 y 0401306021: el suelo que cambia de manos no tiene portales' for c in ('0401306020', '0401306021')},
           **{c: HUERCAL_OVERA for c in ('0405301001', '0405302001', '0405302003', '0405303003', '0405304001')},
           '0410201007': 'nacen 0410201011 y 0410201013'},
    2016: {'0400305001': 'linde nueva con 0400304001: sus portales caen dentro de las dos', '0401307044': 'nace 0401307048'},
    2019: {'0401307020': 'nace 0401307049'},
    2023: {'0401306031': 'recibe parte de 0401306023, que desaparece', '0406603001': 'nace 0406603002'},
    2026: {c: 'linde nueva: sus portales caen dentro de la de 2024 y de la de 2026' for c in ('0405302001', '0405303002')},
}
UNION_MINIMA = 0.998  # parte del suelo del grupo que tienen que compartir los contornos del año y los corregidos


# lo que declaran en su procedencia los ficheros de las densidades (construir/padron.py lleva la misma frase)
SUPERFICIE = ('Las secciones a las que el seccionado del INE da el contorno de otra llevan la superficie del suyo '
              '(datos/manifiesto.json, geometria.contornos_corregidos).')


def cartografias():
    """{clave: {seccionado, cambia: {código: {de, une}}, quita}}."""
    out = {}
    for caso in CASOS:
        for y in range(caso['seccionados'][0], caso['seccionados'][1] + 1):
            x = out.setdefault(f'{y}c', {'seccionado': y, 'cambia': {}, 'quita': []})
            for c, de in caso['de'].items():
                if c in x['cambia']:
                    raise ValueError(f'{y}: {c} está en dos casos')
                x['cambia'][c] = {'de': de, **({'une': caso['une'][c]} if c in caso.get('une', {}) else {})}
    return {**dict(sorted(out.items())), '2022f': EPABRA_2022}


def comprueba(clave, base, G):
    """Mismo suelo antes y después en cada grupo, y ningún solape con las vecinas."""
    cambian = [c for c in G if c not in base or not G[c].equals(base[c])]
    for m in sorted({c[:5] for c in cambian}):
        de_m = {c: g for c, g in G.items() if c[:5] == m}
        antes, ahora = unary_union([g for c, g in base.items() if c[:5] == m]), unary_union(list(de_m.values()))
        comun = antes.intersection(ahora).area
        solape = sum(g.area for g in de_m.values()) - ahora.area
        if comun / antes.union(ahora).area < UNION_MINIMA or solape > 100:
            raise ValueError(f'{clave}, {m}: el grupo no ocupa el mismo suelo ({comun / antes.union(ahora).area:.5f}; solape de {solape:.0f} m²)')
        yield m, sum(c[:5] == m for c in cambian), round((1 - comun / antes.union(ahora).area) * antes.area), round(solape)


def tramos(todas, S):
    """{sección: [[desde, hasta, seccionado que da su contorno, km² del contorno del INE, km² del suyo]]}: van juntos los años seguidos
    en los que el INE le da el mismo contorno, con menos de un 1 % de diferencia."""
    out = collections.defaultdict(list)
    for clave, x in todas.items():
        if clave.endswith('c'):
            y, G = x['seccionado'], si.corregida(x, S)
            for c, k in x['cambia'].items():
                ine, ultima = float(f'{si.km2(S[y][c]):.3g}'), out[c][-1] if out[c] else None
                if ultima and ultima[1] == y - 1 and ultima[2] == k['de'] and S[y][c].symmetric_difference(S[y - 1][c]).area < 0.01 * S[y][c].area:
                    ultima[1] = y
                else:
                    out[c].append([y, y, k['de'], ine, float(f'{si.km2(G[c]):.3g}')])
    return dict(sorted(out.items()))


def main():
    carpeta, repo = sys.argv[1:]
    ruta = lambda *p: os.path.join(repo, *p)
    L = lambda *p: json.load(open(ruta(*p), encoding='utf-8'))
    todas = cartografias()
    C = {clave: x for clave, x in todas.items() if clave != SIN_USO}
    de = {x['seccionado'] for x in C.values()} | {k['de'] for x in C.values() for k in x['cambia'].values()}
    S = {y: {c: g for c, (g, _) in si.secciones(carpeta, y).items()} for y in sorted(de | set(cambios_desde_2011.ANIOS))}
    G = {clave: si.corregida(x, S) for clave, x in C.items()}
    for clave, x in C.items():
        for m, n, m2, solape in comprueba(clave, S[x['seccionado']], G[clave]):
            print(f'{clave} {m}: {n} contornos cambian; el grupo ocupa el mismo suelo, salvo {m2} m²; solape {solape} m²')

    almacen, man, sup = L('geo', 'seccion_anual.json'), L('datos', 'manifiesto.json'), L('construir', 'insumos', 'superficies.json')
    indice = {y: {almacen['features'][i]['properties']['c']: i for i in a['f']} for y, a in almacen['anios'].items()}
    unidas = {tuple(f['properties']['une']): i for i, f in enumerate(almacen['features']) if 'une' in f['properties']}
    for clave, x in C.items():
        y, lista = str(x['seccionado']), []
        for c in sorted(G[clave]):
            k = x['cambia'].get(c)
            if not k:
                lista.append(indice[y][c])
            elif 'une' not in k:
                lista.append(indice[str(k['de'])][c])
            else:
                if tuple(k['une']) not in unidas:
                    unidas[tuple(k['une'])] = len(almacen['features'])
                    p = almacen['features'][indice[y][c]]['properties']
                    almacen['features'].append({'type': 'Feature', 'properties': {**p, 'une': k['une']},
                                                'geometry': geometria_anual.simplifica(si.proyecta(G[clave][c], si.A_4326))})
                lista.append(unidas[tuple(k['une'])])
        fichero, que = f'geo/seccion_{clave}.json', 'contornos corregidos con los de seccionados posteriores' if clave.endswith('c') else 'altas y bajas del de 2023'
        nota = f'seccionado de {y} con {que} (construir/insumos/contornos_corregidos.json)'
        almacen['anios'][clave] = {'fichero': fichero, 'procedencia': {**almacen['anios'][y]['procedencia'], 'nota': nota}, 'f': lista}
        man['geometria']['seccion'][clave] = {'fichero': fichero, 'coleccion': f'Secciones_{y}', 'nota': nota}
        sup['seccion'][clave] = {c: round(si.km2(g), 8) if c in x['cambia'] else sup['seccion'][y][c] for c, g in sorted(G[clave].items())}
        sup['distrito'][clave] = {d: sup['distrito'][y].get(d) or sup['distrito']['2023'][d] for d in sorted({c[:7] for c in G[clave]})}
    for x, k in ((almacen, 'anios'), (man['geometria'], 'seccion'), (sup, 'seccion'), (sup, 'distrito')):
        x[k] = dict(sorted(x[k].items()))
    texto = geometria_anual._compacto(almacen)
    man['almacen_geometria']['seccion'].update({'anios': list(almacen['anios']), 'poligonos': sum(len(a['f']) for a in almacen['anios'].values()),
                                                'unicos': len(almacen['features']), 'bytes_despues': len(texto.encode())})
    usadas = collections.defaultdict(dict)
    for f, letra in FUENTES.items():
        for t, x in man['fuentes'][f]['casado']['seccion'].items():
            clave = f'{2022 if letra == "f" and t == "2022" else x["seccionado"]}{letra}'
            if clave not in C:
                continue
            x.update({'seccionado': C[clave]['seccionado'], 'cartografia': clave, 'fichero': f'geo/seccion_{clave}.json'})
            if letra == 'f':
                x.update({'ratio': 100.0, 'codigos_identicos': True})
            usadas[clave].setdefault(f, []).append(t)
    if set(usadas) != set(C):
        raise ValueError(f'cartografías que no usa ninguna fuente: {sorted(set(C) - set(usadas))}')

    man['geometria']['contornos_corregidos'] = {
        'contenido': 'secciones cuyo contorno no es el de su código en algún seccionado del INE: [desde, hasta, seccionado que da el suyo, km² del contorno '
                     'del INE, km² del suyo, % de sus portales que queda fuera del contorno del INE]',
        'insumo': 'construir/insumos/contornos_corregidos.json', 'secciones': tramos(todas, S)}

    # cambios de contorno en la serie de cada cartografía: los de 2024 en adelante son los del INE
    cam = L('datos', 'cambios_seccionado.json')
    cam['corregidos'] = {}
    for letra, propias in (('c', {c for caso in CASOS for c in caso['de']}), ('f', set(EPABRA_2022['cambia']) | set(EPABRA_2022['quita']))):
        serie = {y: si.corregida(todas[f'{y}{letra}'], S) if f'{y}{letra}' in todas else S[y] for y in range(2011, 2024)}
        clases = collections.defaultdict(dict)
        for y in range(2012, 2024):
            ine = cambios_desde_2011.clases(S[y - 1], S[y])
            for c, x in cambios_desde_2011.clases(serie[y - 1], serie[y]).items():
                if c in propias:
                    clases[c][str(y)] = x
                elif ine.get(c) != x or cam['niveles']['seccion'].get(c, {}).get(str(y), {}).get('tipo') != x['tipo']:
                    raise ValueError(f'{y}{letra}, {c}: la clase no es la publicada: {x}, {ine.get(c)}')
        cam['corregidos'][letra] = {'seccion': {c: {**clases[c], **{k: v for k, v in cam['niveles']['seccion'].get(c, {}).items() if int(k) > 2023}} for c in sorted(propias)}}
    robusta = lambda c, L: all(int(k) < 2016 and v['tipo'] != 'suprimida' for k, v in L.get(c, {}).items())
    vigentes = {f['properties']['c'] for f in L(*man['geometria']['seccion'][man['almacen_geometria']['seccion']['vigente_fuera']]['fichero'].split('/'))['features']}
    cam['corregidos']['c']['robustas_de_mas'] = sorted(c for c, x in cam['corregidos']['c']['seccion'].items()
                                                       if c in vigentes and robusta(c, cam['corregidos']['c']['seccion']) and not robusta(c, cam['niveles']['seccion']))
    cam['procedencia']['corregidos'] = {
        'contenido': 'Clases de las secciones cuyo contorno corrige construir/insumos/contornos_corregidos.json, por cartografía: «c», la de las fuentes que '
                     'siguen al código (Atlas de renta, Padrón y elecciones), y «f», la de EPABRA, que en 2022 lleva las altas y bajas de 2023. Sustituyen a '
                     'las de «niveles», que comparan los ficheros del INE tal como se publicaron y valen para las demás fuentes. robustas_de_mas: las que con '
                     'el contorno corregido no cambian de 2016 a 2026.',
        'script': 'scripts/atlas-auditoria6/contornos_corregidos.py'}

    # las dos densidades que siguen al código dicen de qué contorno es la superficie
    for nombre, saca, campo in (('den.json', lambda d: d, 'derivado'), ('padron_poblacion.json', lambda d: d['indicadores']['pdden'], 'formula')):
        d = L('datos', nombre)
        p = saca(d)['procedencia']
        if SUPERFICIE not in p[campo]:
            p[campo] = f'{p[campo]} {SUPERFICIE}'
            with open(ruta('datos', nombre), 'w', encoding='utf-8', newline='') as f:
                f.write(geometria_anual._compacto(d))

    ins = ruta('construir', 'insumos', 'contornos_corregidos.json')
    anterior = L('construir', 'insumos', 'contornos_corregidos.json') if os.path.exists(ins) else {}
    doc = {'procedencia': {'contenido': 'Secciones cuyo contorno no es el de su código en algún seccionado del INE, y el que lo corrige',
                           'fuente': 'INE, seccionado censal anual', 'enlace': si.URL, 'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística',
                           'regla': 'Se sustituye el contorno de un código por el de un seccionado posterior del INE si, en el callejero del INE de ese año, más de '
                                    'la mitad de sus portales cae fuera de su contorno, o al menos la quinta parte y la densidad sale una vez y media mayor o menor, '
                                    'y el posterior los devuelve a su sección sin cambiar la unión del grupo. Solo para las fuentes que asignan la población por el código.',
                           'script': 'scripts/atlas-auditoria6/contornos_corregidos.py', 'consulta': datetime.date.today().isoformat()},
           'fuentes': {f: {'cartografia': x, 'periodos': sorted(t for u in usadas.values() for t in u.get(f, ()))} for f, x in FUENTES.items()},
           'casos': CASOS, 'cartografias': todas, 'revisados': {str(y): x for y, x in REVISADOS.items()}, **{k: anterior[k] for k in ('portales', 'prueba', 'reparto') if k in anterior}}
    for nombre, x in ((ins, doc), (ruta('construir', 'insumos', 'superficies.json'), sup)):
        with open(nombre, 'w', encoding='utf-8') as f:
            json.dump(x, f, ensure_ascii=False, separators=(',', ':'))
    for nombre, t in ((ruta('geo', 'seccion_anual.json'), texto), (ruta('datos', 'manifiesto.json'), geometria_anual._compacto(man)),
                      (ruta('datos', 'cambios_seccionado.json'), geometria_anual._compacto(cam))):
        with open(nombre, 'w', encoding='utf-8', newline='') as f:
            f.write(t)
    print('fuentes y periodos con cartografía corregida:', {f: len(x['periodos']) for f, x in doc['fuentes'].items()})
    for letra, x in cam['corregidos'].items():
        print(f'cambios de contorno que quedan en la serie {letra}:', {c: list(v) for c, v in x['seccion'].items() if v}, x.get('robustas_de_mas', ''))


if __name__ == '__main__':
    main()
