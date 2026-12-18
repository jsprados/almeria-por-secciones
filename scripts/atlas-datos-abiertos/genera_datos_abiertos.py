#!/usr/bin/env python3
"""Almería por secciones · fase P06 (datos abiertos), paso 2 de 3.

Escribe el paquete de datos abiertos en datos-abiertos/ a partir de datos/, geo/ y de los metadatos que
extrae_metadatos.mjs copia de la propia página (bloques, rótulos, fórmulas, origen por nivel y nombres).
No calcula ningún valor: cada fila de los CSV es una celda de un fichero de datos/, con su estado.

Uso, desde la raíz del repositorio:
  node scripts/atlas-datos-abiertos/extrae_metadatos.mjs --dir . --out /tmp/metadatos.json
  python3 scripts/atlas-datos-abiertos/genera_datos_abiertos.py --meta /tmp/metadatos.json
  python3 scripts/atlas-datos-abiertos/comprueba_datos_abiertos.py

Columnas de los CSV (una fila por unidad, indicador, categoría y periodo):
  nivel, codigo (texto), nombre, indicador, categoria, periodo, anio, valor, cota, estado, nota,
  origen, pob_cubierta_pct, unidad, fuente, tabla
«valor» solo lleva cifra con estado «dato». Las cotas del secreto estadístico van en «cota», con estado
«cota_inferior» (el valor real es igual o menor) o «cota_superior» (igual o mayor): nunca en «valor».
"""
import argparse, csv, gzip, hashlib, io, json, os, re, sys
from collections import defaultdict, OrderedDict

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SALIDA = os.path.join(RAIZ, 'datos-abiertos')
COLUMNAS = ['nivel', 'codigo', 'nombre', 'indicador', 'categoria', 'periodo', 'anio', 'valor', 'cota', 'estado',
            'nota', 'origen', 'pob_cubierta_pct', 'unidad', 'fuente', 'tabla']
ESTADOS = ['dato', 'cota_inferior', 'cota_superior', 'oculto', 'sin_dato', 'no_procede', 'no_calculable']
COTAS = ('cota_inferior', 'cota_superior')
MENCION = 'Seccionado cedido por el Instituto Nacional de Estadística'
# ficheros de la raíz de datos-abiertos/ que escribe este script (cualquier otro .csv de la raíz es de otra fase y se conserva)
PROPIOS = ('diccionario.csv', 'unidades.csv', 'niveles.csv', 'casado.csv', 'candidaturas.csv', 'categorias.csv',
           'datapackage.json', 'informe_generacion.json', 'comprobacion.json', 'index.html')
# origen de un nivel según la página (función orig de js/datos.js) → valor de la columna «origen»
ORIGEN = {'ine': 'publicado', 'ieca': 'publicado', 'suma': 'suma_de_secciones', 'propio': 'agregado_propio',
          'calc': 'calculo_propio'}
NOMBRE_FICHERO = {'desig': 'desigualdad', 'segreg': 'segregacion', 'trayect': 'trayectoria', 'vulner': 'vulnerabilidad',
                  'vtur': 'vivienda_turistica', 'nacion': 'nacionalidad', 'urban': 'urbanizacion',
                  'activ': 'actividad_economica', 'elec': 'elecciones', 'empleo': 'empleo_pensiones'}


def lee(p):
    with open(os.path.join(RAIZ, p), encoding='utf-8') as fh:
        return json.load(fh)


def num(v):
    """Número como lo trae el JSON de datos/ (json.dumps conserva 8029.0, 12.3 o 7)."""
    if v is None:
        return ''
    if isinstance(v, bool):
        raise ValueError('valor lógico inesperado')
    if isinstance(v, (int, float)):
        return json.dumps(v)
    return str(v)


def escribe_csv_gz(ruta, filas, columnas):
    """CSV UTF-8 comprimido con gzip, sin fecha en la cabecera para que la huella no cambie entre ejecuciones."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator='\n')
    w.writerow(columnas)
    for f in filas:
        w.writerow([f.get(c, '') for c in columnas])
    datos = buf.getvalue().encode('utf-8')
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'wb') as fh:
        with gzip.GzipFile(filename='', mode='wb', fileobj=fh, mtime=0, compresslevel=9) as gz:
            gz.write(datos)
    return len(datos)


def escribe_csv(ruta, filas, columnas):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(columnas)
        for f in filas:
            w.writerow([f.get(c, '') for c in columnas])


def sha(ruta):
    h = hashlib.sha256()
    with open(ruta, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--meta', required=True, help='salida de extrae_metadatos.mjs')
    a = ap.parse_args()
    meta = json.load(open(a.meta, encoding='utf-8'))
    MAN = lee('datos/manifiesto.json')
    MF, PER = MAN['ficheros'], MAN.get('periodos', {})
    NOM = meta['nombres']
    avisos = []

    def carga(f):
        p = MF.get(f, {}).get('paquete')
        if p:
            D = lee(f'datos/{p}.json')['indicadores'][f]
            ids = [str(x) for x in D['anios']]
            return D, ids, f'datos/{p}.json'
        D = lee(f'datos/{f}.json')
        ids = [str(x['id']) for x in D['periodos']] if D.get('periodos') else [str(x) for x in D['anios']]
        return D, ids, f'datos/{f}.json'

    def anio_de(p):
        if re.fullmatch(r'\d{4}', p):
            return p
        if p in PER and PER[p].get('fecha'):
            return str(PER[p]['fecha'])[:4]
        m = re.search(r'(\d{4})', p)
        return m.group(1) if m else ''

    def cobertura(D, lv, c, p):
        ca = D.get('cobertura_agregado')
        if not ca:
            return ''
        o = ca[lv].get(c, {}).get(p) if lv in ca else ca.get(c)
        if isinstance(o, dict) and isinstance(o.get('pob_cubierta_pct'), (int, float)):
            return num(o['pob_cubierta_pct'])
        return ''

    # ---------- indicadores de cada bloque y fichero de datos/ que los alimenta
    bloques = [b for b in meta['bloques']]
    fichero_bloques = defaultdict(list)   # fichero → bloques
    fichero_ind = defaultdict(list)       # fichero → indicadores de la página
    fichero_src = {}                      # fichero → primera fuente de la página que lo lee
    for b in bloques:
        if b['k'] == 'elec':
            continue
        for k in b['indicadores']:
            for s in meta['indicadores'][k]['fuentes']:
                f = s['f']
                if b['k'] not in fichero_bloques[f]:
                    fichero_bloques[f].append(b['k'])
                if k not in fichero_ind[f]:
                    fichero_ind[f].append(k)
                fichero_src.setdefault(f, s)
    # ppob (Padrón) es la población de referencia del bloque Nacionalidad por país (2016-2020) y no tiene indicador propio
    if 'ppob' in MF and 'ppob' not in fichero_bloques:
        fichero_bloques['ppob'] = ['nacion']
        fichero_src['ppob'] = {'f': 'ppob', 'g': 'simap', 'origen': {l['id']: ('ieca' if l['id'] == 'seccion' else 'suma') for l in meta['niveles']}, 'tabla_nivel': {}}
        avisos.append('ppob (Padrón, población de referencia de Nacionalidad 2016-2020) va en nacionalidad.csv.gz sin indicador de la página')

    def tabla_de(f, D, lv):
        s = fichero_src.get(f, {})
        t = (s.get('tabla_nivel') or {}).get(lv)
        return str(t if t else (D['procedencia'].get('tabla') or MF.get(f, {}).get('tabla') or ''))

    # ---------- filas por bloque
    resumen = OrderedDict()
    recurso = []
    filas_bloque = defaultdict(list)
    estados = defaultdict(int)
    for b in bloques:
        if b['k'] == 'elec':
            continue
        for f in [x for x in fichero_bloques if b['k'] in fichero_bloques[x]]:
            D, ids, _ = carga(f)
            pr = D['procedencia']
            ori = fichero_src[f]['origen']
            for lv in D['valores']:
                o = ORIGEN.get(ori.get(lv)) if ori.get(lv) else None
                if o is None:
                    o = 'no_declarado'
                for c, arr in D['valores'][lv].items():
                    if len(arr) != len(ids):
                        raise SystemExit(f'{f} {lv} {c}: {len(arr)} celdas para {len(ids)} periodos')
                    for i, cell in enumerate(arr):
                        v, e = cell[0], cell[1]
                        nota = cell[2] if len(cell) > 2 else ''
                        if e not in ESTADOS:
                            raise SystemExit(f'{f} {lv} {c} {ids[i]}: estado desconocido {e!r}')
                        if e not in ('dato',) + COTAS and v is not None:
                            raise SystemExit(f'{f} {lv} {c} {ids[i]}: estado {e} con valor {v!r}')
                        estados[e] += 1
                        filas_bloque[b['k']].append({
                            'nivel': lv, 'codigo': c, 'nombre': NOM.get(c) or '', 'indicador': f, 'categoria': '',
                            'periodo': ids[i], 'anio': anio_de(ids[i]),
                            'valor': num(v) if e == 'dato' else '', 'cota': num(v) if e in COTAS else '',
                            'estado': e, 'nota': nota if isinstance(nota, str) else json.dumps(nota, ensure_ascii=False),
                            'origen': o, 'pob_cubierta_pct': cobertura(D, lv, c, ids[i]),
                            'unidad': pr.get('unidad', ''), 'fuente': pr.get('fuente', ''), 'tabla': tabla_de(f, D, lv)})

    # ---------- perfil de población (pirámide y nacionalidades), del bloque Población
    P = lee('datos/perfil.json')
    pp = P['procedencia']
    nivel_de = {**meta['nivel_codigo'], **{c: u['nivel'] for c, u in meta['unidades'].items()}}
    niv_ori = {n['id']: n['origen'].get('censo') for n in meta['niveles']}
    perfil = []
    for c, poranio in P['u'].items():
        lv = nivel_de.get(c)
        if lv is None:
            raise SystemExit(f'perfil.json: código {c} sin nivel en datos/unidades.json')
        o = ORIGEN.get(niv_ori.get(lv), 'no_declarado')
        for y, d in poranio.items():
            base = {'nivel': lv, 'codigo': c, 'nombre': NOM.get(c) or '', 'periodo': y, 'anio': y,
                    'estado': 'dato', 'origen': o, 'unidad': 'personas', 'fuente': pp['fuente']}
            for sx, nombre_sx in ((0, 'hombres'), (1, 'mujeres')):
                for g, v in zip(P['grupos'], d['p'][sx]):
                    perfil.append({**base, 'indicador': f'perfil_edad_{nombre_sx}', 'categoria': g, 'valor': num(v), 'tabla': '69109'})
            for g, v in zip(P['nacionalidades'], d['n']):
                perfil.append({**base, 'indicador': 'perfil_nacionalidad', 'categoria': g, 'valor': num(v), 'tabla': '66475'})
            perfil.append({**base, 'indicador': 'perfil_total', 'valor': num(d['t']), 'tabla': '69109'})
            perfil.append({**base, 'indicador': 'perfil_extranjeros', 'valor': num(d['e']), 'tabla': '66475'})
    estados['dato'] += len(perfil)

    # ---------- elecciones: recuentos de cada convocatoria, tal como están en datos/elec/
    elec, cands = [], []
    ORI_E = lambda t: ('agregado_propio' if ('agregado propio' in t or t == 'suma') else 'suma_de_mesas' if t == 'suma de mesas'
                       else 'suma_de_secciones' if t == 'suma de secciones' else 'publicado' if t.startswith('fuente') else 'no_declarado')
    UNI_E = {'censo': 'electores', 'votantes': 'votantes'}
    for fn in sorted(os.listdir(os.path.join(RAIZ, 'datos/elec'))):
        E = lee(f'datos/elec/{fn}')
        cid = E['convocatoria']['id']
        y = str(E['convocatoria']['fecha'])[:4]
        fu = E['procedencia']['fuente']
        for ca in E['candidaturas']:
            cands.append({'convocatoria': cid, 'candidatura': ca['id'], 'siglas': ca.get('siglas', ''), 'nombre': ca.get('nombre', ''),
                          'familia': ca.get('familia') or '', 'codigo_fuente': ca.get('codigo_interior') or ca.get('codigo') or ''})
        parciales = E.get('parciales', {})

        def campo(k):
            return ('votos', k[2:]) if k.startswith('v_') else (k, '')
        for lv, cc in E['valores'].items():
            o = ORI_E(E['origen'].get(lv, ''))
            for c, arr in cc.items():
                nota = parciales.get(lv, {}).get(c, '')
                for k, v in zip(E['campos'], arr):
                    ind, cat = campo(k)
                    elec.append({'nivel': lv, 'codigo': c, 'nombre': NOM.get(c) or '', 'indicador': ind, 'categoria': cat,
                                 'periodo': cid, 'anio': y, 'valor': num(v), 'estado': 'dato', 'nota': nota, 'origen': o,
                                 'unidad': UNI_E.get(ind, 'votos'), 'fuente': fu, 'tabla': ''})
        for clave, est in (('sin_dato', 'sin_dato'), ('no_procede', 'no_procede')):
            for lv, cc in (E.get(clave) or {}).items():
                o = ORI_E(E['origen'].get(lv, ''))
                for c, motivo in cc.items():
                    for k in E['campos']:
                        ind, cat = campo(k)
                        elec.append({'nivel': lv, 'codigo': c, 'nombre': NOM.get(c) or '', 'indicador': ind, 'categoria': cat,
                                     'periodo': cid, 'anio': y, 'estado': est, 'nota': motivo, 'origen': o,
                                     'unidad': UNI_E.get(ind, 'votos'), 'fuente': fu, 'tabla': ''})
        for c, arr in (E.get('cera') or {}).items():
            for k, v in zip(E['campos'], arr):
                ind, cat = campo(k)
                elec.append({'nivel': 'cera', 'codigo': c, 'nombre': 'Residentes ausentes (CERA) de la provincia', 'indicador': ind,
                             'categoria': cat, 'periodo': cid, 'anio': y, 'valor': num(v), 'estado': 'dato', 'origen': 'publicado',
                             'unidad': UNI_E.get(ind, 'votos'), 'fuente': fu, 'tabla': ''})

    # ---------- escritura de los CSV de datos
    # solo se borran los ficheros que escribe este script: otras fases pueden dejar tablas propias en datos-abiertos/
    # (por ejemplo, P07: series_seccionado.csv y equivalencias_seccionado.csv), que se conservan y entran en datapackage.json
    if os.path.isdir(SALIDA):
        for sub, ext in (('datos', '.csv.gz'), ('geo', '.geojson')):
            d = os.path.join(SALIDA, sub)
            for x in (os.listdir(d) if os.path.isdir(d) else []):
                if x.endswith(ext):
                    os.remove(os.path.join(d, x))
        for x in PROPIOS:
            if os.path.isfile(os.path.join(SALIDA, x)):
                os.remove(os.path.join(SALIDA, x))
    orden = lambda r: (r['indicador'], r.get('categoria', ''), r['nivel'], r['codigo'], r['periodo'])
    titulos = {b['k']: b['titulo'] for b in bloques}
    for b in bloques:
        k = b['k']
        filas = sorted(elec if k == 'elec' else filas_bloque[k], key=orden)
        nombre = NOMBRE_FICHERO.get(k, k)
        ruta = f'datos/{nombre}.csv.gz'
        bytes_ = escribe_csv_gz(os.path.join(SALIDA, ruta), filas, COLUMNAS)
        resumen[ruta] = {'bloque': titulos[k], 'filas': len(filas), 'bytes_sin_comprimir': bytes_,
                         'indicadores': len({r['indicador'] for r in filas})}
        recurso.append((nombre, ruta, f'Bloque {titulos[k]}: una fila por unidad, indicador, categoría y periodo.'))
    ruta = 'datos/poblacion_perfil.csv.gz'
    bytes_ = escribe_csv_gz(os.path.join(SALIDA, ruta), sorted(perfil, key=orden), COLUMNAS)
    resumen[ruta] = {'bloque': 'Población (perfil de la unidad)', 'filas': len(perfil), 'bytes_sin_comprimir': bytes_, 'indicadores': 5}
    recurso.append(('poblacion_perfil', ruta, 'Bloque Población, perfil de la unidad: población por sexo y grupo quinquenal de edad (tabla 69109) y por nacionalidad (tabla 66475) del Censo Anual, en personas.'))

    # ---------- tablas auxiliares
    escribe_csv(os.path.join(SALIDA, 'candidaturas.csv'), cands, ['convocatoria', 'candidatura', 'siglas', 'nombre', 'familia', 'codigo_fuente'])
    uni = []
    for c, u in sorted(meta['unidades'].items(), key=lambda x: (x[1]['nivel'], x[0])):
        uni.append({'nivel': u['nivel'], 'codigo': c, 'nombre': u['nombre'], 'pertenece_a': ' '.join(u['pertenece'])})
    escribe_csv(os.path.join(SALIDA, 'unidades.csv'), uni, ['nivel', 'codigo', 'nombre', 'pertenece_a'])
    niv = [{'nivel': n['id'], 'nombre': n['nombre'], 'plural': n['plural'], 'contenido_en': ' '.join(n['contenido_en']),
            **{f'origen_{g}': ORIGEN.get(n['origen'].get(g), n['origen'].get(g) or '') for g in ('adrh', 'censo', 'elec')}}
           for n in meta['niveles']]
    escribe_csv(os.path.join(SALIDA, 'niveles.csv'), niv, ['nivel', 'nombre', 'plural', 'contenido_en', 'origen_adrh', 'origen_censo', 'origen_elec'])
    cat = []
    for f, x in sorted(MF.items()):
        for c in x.get('categorias') or []:
            cat.append({'indicador': f, 'categoria': c['id'], 'nombre': c.get('nombre', '')})
    escribe_csv(os.path.join(SALIDA, 'categorias.csv'), cat, ['indicador', 'categoria', 'nombre'])

    # ---------- geometrías por nivel y año (GeoJSON), con la mención del INE
    geos, cas = [], []
    for nivel in ('seccion', 'distrito'):
        A = lee(f'geo/{nivel}_anual.json')
        for y, x in sorted(A['anios'].items()):
            feats = [A['features'][i] for i in x['f']]
            pr = dict(x['procedencia'])
            pr.setdefault('mencion', MENCION)
            geos.append((nivel, y, {'type': 'FeatureCollection', 'name': f'{nivel}_{y}', 'procedencia': pr, 'features': feats}))
    for nivel, g in sorted(MAN['geometria'].items()):
        if nivel in ('seccion', 'distrito'):
            fic = g['2026']['fichero']
            y = '2026'
        elif isinstance(g, dict) and g.get('fichero'):
            fic, y = g['fichero'], str(g['anio'])
        else:
            continue
        G = lee(fic)
        pr = dict(G.get('procedencia', {}))
        pr.setdefault('mencion', MENCION)
        geos.append((nivel, y, {'type': 'FeatureCollection', 'name': f'{nivel}_{y}', 'procedencia': pr, 'features': G['features']}))
    resumen_geo = {}
    for nivel, y, G in geos:
        # copia de cada polígono (el almacén anual comparte el mismo objeto entre años); fuera las posiciones de rótulo
        feats = []
        for ft in G['features']:
            p = ft['properties']
            extra = {k: v for k, v in p.items() if k not in ('c', 'n', 'm', 'lx', 'ly')}
            feats.append({'type': 'Feature', 'properties': {'nivel': nivel, 'codigo': p['c'], 'nombre': NOM.get(p['c']) or p.get('n', ''),
                          **({'municipio': p['m']} if 'm' in p else {}), **extra}, 'geometry': ft['geometry']})
        G = {**G, 'features': feats}
        ruta = f'geo/{nivel}_{y}.geojson'
        os.makedirs(os.path.join(SALIDA, 'geo'), exist_ok=True)
        with open(os.path.join(SALIDA, ruta), 'w', encoding='utf-8') as fh:
            json.dump(G, fh, ensure_ascii=False, separators=(',', ':'))
        resumen_geo[ruta] = len(G['features'])
    for g, x in sorted(MAN['fuentes'].items()):
        for lv, d in sorted((x.get('casado') or {}).items()):
            for p, z in sorted(d.items()):
                cas.append({'fuente': g, 'nivel': lv, 'periodo': p, 'seccionado': z['seccionado'],
                            'geometria': f"geo/{lv}_{z['seccionado']}.geojson"})
    for c in cas:
        if c['geometria'] not in resumen_geo:
            raise SystemExit(f'casado: {c} remite a una geometría que no se ha escrito')
    escribe_csv(os.path.join(SALIDA, 'casado.csv'), cas, ['fuente', 'nivel', 'periodo', 'seccionado', 'geometria'])

    # ---------- diccionario
    dic = []
    texto = lambda x: '' if x in (None, '') else x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    defin = lambda x: ' '.join(str(y) for y in x if y) if isinstance(x, list) else '' if x in (None, '', 'None') else str(x)
    for f in sorted(fichero_bloques):
        D, ids, origen_fichero = carga(f)
        pr = D['procedencia']
        inds = fichero_ind.get(f, [])
        I = meta['indicadores'].get(inds[0]) if inds else None
        agregado = pr.get('agregado') or pr.get('agregados') or pr.get('agregado_propio')
        dic.append({
            'indicador': f, 'bloques': ' '.join(NOMBRE_FICHERO.get(b, b) for b in fichero_bloques[f]),
            'indicadores_pagina': ' '.join(inds), 'titulo': (I or {}).get('titulo') or pr.get('indicador', ''),
            'indicador_fuente': pr.get('indicador', ''), 'unidad': pr.get('unidad', ''),
            'unidad_rotulada_en_origen': texto(pr.get('unidad_fichero')),
            'definicion': defin(pr.get('definicion_literal')), 'definicion_origen': texto(pr.get('definicion_fuente')),
            'formula_derivado': texto(pr.get('derivado')), 'calculo_segun_la_pagina': texto((I or {}).get('definicion')),
            'formula_agregado': texto(agregado), 'no_se_agrega': texto((I or {}).get('no_se_agrega')),
            'niveles': ' '.join(D['valores'].keys()), 'periodos': ' '.join(ids),
            'fuente': pr.get('fuente', ''), 'organismo': pr.get('organismo', ''), 'tabla': str(pr.get('tabla') or MF.get(f, {}).get('tabla') or ''),
            'tabla_provincia': str(MF.get(f, {}).get('tabla_provincia') or ''), 'licencia_fuente': pr.get('licencia', ''),
            'consulta': texto(pr.get('consulta')), 'fichero_atlas': origen_fichero,
            'procedencia_completa': json.dumps(pr, ensure_ascii=False, sort_keys=True)})
    for k, t, u, d in (('perfil_edad_hombres', 'Hombres por grupo quinquenal de edad', 'personas', 'Recuento del Censo Anual, tabla 69109; «categoria» es el grupo de edad.'),
                       ('perfil_edad_mujeres', 'Mujeres por grupo quinquenal de edad', 'personas', 'Recuento del Censo Anual, tabla 69109; «categoria» es el grupo de edad.'),
                       ('perfil_nacionalidad', 'Población por nacionalidad (ambos sexos)', 'personas', 'Recuento del Censo Anual, tabla 66475; «categoria» es la nacionalidad o el grupo de países.'),
                       ('perfil_total', 'Población total', 'personas', 'Censo Anual, tabla 69109.'),
                       ('perfil_extranjeros', 'Población de nacionalidad extranjera', 'personas', 'Censo Anual, tabla 66475.')):
        dic.append({'indicador': k, 'bloques': 'poblacion_perfil', 'titulo': t, 'indicador_fuente': pp['indicador'], 'unidad': u,
                    'definicion': d, 'formula_agregado': 'Niveles propios y distrito: suma de los recuentos de sus secciones.',
                    'niveles': ' '.join(sorted({nivel_de[c] for c in P['u']})), 'periodos': ' '.join(sorted({y for v in P['u'].values() for y in v})),
                    'fuente': pp['fuente'], 'tabla': '69109' if 'edad' in k or k == 'perfil_total' else '66475',
                    'consulta': pp.get('consulta', ''), 'fichero_atlas': 'datos/perfil.json',
                    'procedencia_completa': json.dumps(pp, ensure_ascii=False, sort_keys=True)})
    for k, t, u, d in (('censo', 'Censo electoral', 'electores', 'Electores del censo de la convocatoria, sin residentes ausentes (CERA) salvo en el nivel «cera».'),
                       ('votantes', 'Votantes', 'votantes', 'Personas que votaron.'),
                       ('nulos', 'Votos nulos', 'votos', ''), ('blancos', 'Votos en blanco', 'votos', ''),
                       ('votos_candidaturas', 'Votos a candidaturas', 'votos', ''),
                       ('validos', 'Votos válidos', 'votos', 'Votos en blanco más votos a candidaturas.'),
                       ('votos', 'Votos a una candidatura', 'votos', '«categoria» es la candidatura; su nombre está en candidaturas.csv.')):
        dic.append({'indicador': k, 'bloques': 'elecciones', 'titulo': t, 'unidad': u, 'definicion': d,
                    'formula_derivado': 'Participación, abstención, voto en blanco, voto nulo y porcentaje de cada candidatura: la página los calcula al pintar desde estos recuentos (ver Método).',
                    'formula_agregado': 'Sección: suma de mesas; distrito: suma de secciones o valor de la fuente; comarca y demás agrupaciones: suma de los recuentos de sus municipios (agregado propio). Ver la columna «origen».',
                    'niveles': '', 'periodos': ' '.join(sorted({r['periodo'] for r in elec})),
                    'fuente': 'Ministerio del Interior (infoelectoral) y Junta de Andalucía (SIEL)', 'fichero_atlas': 'datos/elec/'})
    escribe_csv(os.path.join(SALIDA, 'diccionario.csv'), dic,
                ['indicador', 'bloques', 'indicadores_pagina', 'titulo', 'indicador_fuente', 'unidad', 'unidad_rotulada_en_origen', 'definicion', 'definicion_origen',
                 'formula_derivado', 'calculo_segun_la_pagina', 'formula_agregado', 'no_se_agrega', 'niveles', 'periodos', 'fuente', 'organismo', 'tabla',
                 'tabla_provincia', 'licencia_fuente', 'consulta', 'fichero_atlas', 'procedencia_completa'])

    # ---------- datapackage.json (Frictionless Data)
    campos = [
        {'name': 'nivel', 'type': 'string', 'description': 'Nivel territorial (niveles.csv); «cera» en Elecciones: voto de residentes ausentes de la provincia.'},
        {'name': 'codigo', 'type': 'string', 'description': 'Código de la unidad, como texto: los ceros a la izquierda forman parte del código.'},
        {'name': 'nombre', 'type': 'string', 'description': 'Nombre de la unidad, como lo escribe la página.'},
        {'name': 'indicador', 'type': 'string', 'description': 'Identificador del indicador (diccionario.csv).'},
        {'name': 'categoria', 'type': 'string', 'description': 'Categoría dentro del indicador: grupo de edad o nacionalidad (perfil) o candidatura (Elecciones, candidaturas.csv). Vacía en el resto.'},
        {'name': 'periodo', 'type': 'string', 'description': 'Periodo del dato: el año, o el identificador de la edición o de la convocatoria.'},
        {'name': 'anio', 'type': 'integer', 'description': 'Año del periodo.'},
        {'name': 'valor', 'type': 'any', 'description': 'Valor publicado (estado «dato»). Número, o código de categoría en los indicadores cualitativos (categorias.csv). Vacío en el resto de estados.'},
        {'name': 'cota', 'type': 'number', 'description': 'Cota del secreto estadístico (estados cota_inferior y cota_superior). No es un valor: no debe entrar en medias, tramos ni rankings.'},
        {'name': 'estado', 'type': 'string', 'constraints': {'required': True, 'enum': ESTADOS},
         'description': 'dato; cota_inferior (el valor real es igual o menor que la cota); cota_superior (igual o mayor); oculto (secreto estadístico); sin_dato; no_procede; no_calculable.'},
        {'name': 'nota', 'type': 'string', 'description': 'Motivo o nota de la celda, cuando la trae el fichero.'},
        {'name': 'origen', 'type': 'string', 'constraints': {'enum': ['publicado', 'suma_de_secciones', 'suma_de_mesas', 'agregado_propio', 'calculo_propio', 'no_declarado']},
         'description': 'publicado: valor que publica el organismo para ese nivel; suma_de_secciones o suma_de_mesas: suma propia de recuentos publicados; agregado_propio: agregado propio del atlas con la fórmula del diccionario; calculo_propio: índice propio.'},
        {'name': 'pob_cubierta_pct', 'type': 'number', 'description': 'En agregados propios, porcentaje de la población que cubren las unidades con dato (por debajo del 95 % el agregado no se publica).'},
        {'name': 'unidad', 'type': 'string', 'description': 'Unidad de medida, según la definición del indicador.'},
        {'name': 'fuente', 'type': 'string', 'description': 'Organismo y operación estadística de origen.'},
        {'name': 'tabla', 'type': 'string', 'description': 'Tabla o consulta de origen en ese nivel.'}]
    res = []
    for nombre, ruta, desc in recurso:
        res.append({'name': nombre.replace('_', '-'), 'path': ruta, 'format': 'csv', 'compression': 'gz', 'mediatype': 'text/csv',
                    'encoding': 'utf-8', 'description': desc, 'bytes': os.path.getsize(os.path.join(SALIDA, ruta)),
                    'hash': 'sha256:' + sha(os.path.join(SALIDA, ruta)), 'schema': {'fields': campos, 'missingValues': ['']}})
    aux = {
        'diccionario': ('diccionario.csv', 'Diccionario de indicadores: definición, unidad, fórmula de los derivados y de los agregados propios, fuente, tabla y procedencia completa.'),
        'unidades': ('unidades.csv', 'Unidades territoriales: nivel, código, nombre y unidades que la contienen.'),
        'niveles': ('niveles.csv', 'Niveles territoriales y origen de sus valores por fuente.'),
        'casado': ('casado.csv', 'Seccionado con el que casa cada periodo de cada fuente en sección y distrito, y la geometría que le corresponde.'),
        'candidaturas': ('candidaturas.csv', 'Candidaturas de cada convocatoria electoral.'),
        'categorias': ('categorias.csv', 'Nombres de las categorías de los indicadores cualitativos.')}
    for n, (ruta, desc) in aux.items():
        with open(os.path.join(SALIDA, ruta), encoding='utf-8') as fh:
            cab = next(csv.reader(fh))
        res.append({'name': n, 'path': ruta, 'format': 'csv', 'mediatype': 'text/csv', 'encoding': 'utf-8', 'description': desc,
                    'bytes': os.path.getsize(os.path.join(SALIDA, ruta)), 'hash': 'sha256:' + sha(os.path.join(SALIDA, ruta)),
                    'schema': {'fields': [{'name': c, 'type': 'string'} for c in cab]}})
    # tablas de otras fases en la raíz de datos-abiertos/: entran con su cabecera y, si existe, su nota .md del mismo nombre
    for x in sorted(os.listdir(SALIDA)):
        if not x.endswith('.csv') or x in PROPIOS:
            continue
        with open(os.path.join(SALIDA, x), encoding='utf-8') as fh:
            cab = next(csv.reader(fh))
        nota = x[:-4] + '.md'
        desc = f'Tabla añadida por otra fase del atlas; su método está en {nota}.' if os.path.isfile(os.path.join(SALIDA, nota)) else 'Tabla añadida por otra fase del atlas.'
        res.append({'name': x[:-4].replace('_', '-'), 'path': x, 'format': 'csv', 'mediatype': 'text/csv', 'encoding': 'utf-8', 'description': desc,
                    'bytes': os.path.getsize(os.path.join(SALIDA, x)), 'hash': 'sha256:' + sha(os.path.join(SALIDA, x)),
                    'schema': {'fields': [{'name': c, 'type': 'string'} for c in cab]}})
    for ruta in sorted(resumen_geo):
        nivel, y = os.path.basename(ruta)[:-8].rsplit('_', 1)
        res.append({'name': f'geo-{nivel}-{y}', 'path': ruta, 'format': 'geojson', 'mediatype': 'application/geo+json',
                    'encoding': 'utf-8', 'description': f'Geometría del nivel {nivel}, {y} (WGS 84, generalizada). {MENCION}.',
                    'bytes': os.path.getsize(os.path.join(SALIDA, ruta)), 'hash': 'sha256:' + sha(os.path.join(SALIDA, ruta))})
    cff = open(os.path.join(RAIZ, 'CITATION.cff'), encoding='utf-8').read()
    version = re.search(r'^version:\s*"?([^"\n]+)"?', cff, re.M).group(1)
    pkg = OrderedDict([
        ('$schema', 'https://datapackage.org/profiles/2.0/datapackage.json'),
        ('name', 'almeria-por-secciones'), ('title', 'Almería por secciones: paquete de datos abiertos'),
        ('description', 'Datos del atlas estadístico de la provincia de Almería por sección censal, en formato largo: un CSV por bloque temático, '
                        'el diccionario de indicadores y las geometrías por nivel y año. Cada fila es una celda de los ficheros de datos/ del atlas, sin cambios, '
                        'con su estado (dato, cota del secreto estadístico, oculto, sin dato, no procede o no calculable) y su origen (publicado o agregado propio). '
                        f'{MENCION}.'),
        ('version', version), ('homepage', 'https://jsprados.github.io/almeria-por-secciones/'),
        ('id', 'https://doi.org/10.5281/zenodo.25206360'),
        ('licenses', [{'name': 'CC-BY-SA-4.0', 'path': 'https://creativecommons.org/licenses/by-sa/4.0/', 'title': 'Creative Commons Reconocimiento-CompartirIgual 4.0 Internacional'}]),
        ('contributors', [{'title': 'Juan Sebastián Fernández-Prados', 'roles': ['creator'], 'organization': 'Universidad de Almería', 'path': 'https://orcid.org/0000-0002-7419-3998'}]),
        ('sources', [{'title': 'Instituto Nacional de Estadística (INE): Atlas de distribución de renta de los hogares, Censo Anual de Población, viviendas turísticas y seccionado censal', 'path': 'https://www.ine.es/'},
                     {'title': 'Instituto de Estadística y Cartografía de Andalucía (IECA): EPABRA, SIMA, BADEA (CC BY 4.0)', 'path': 'https://www.juntadeandalucia.es/institutodeestadisticaycartografia/'},
                     {'title': 'Ministerio del Interior: resultados electorales por mesa (infoelectoral)', 'path': 'https://infoelectoral.interior.gob.es/'},
                     {'title': 'Junta de Andalucía: Sistema de Información Electoral de Andalucía (SIEL)', 'path': 'https://www.juntadeandalucia.es/'},
                     {'title': 'Ministerio de Vivienda y Agenda Urbana: SERPAVI, vía IECA', 'path': 'https://www.mivau.gob.es/'},
                     {'title': 'Wikimedia Commons, «Zonas Almería» (Miguillen, 2010), CC BY-SA 3.0: delimitación de barrios de la capital', 'path': 'https://commons.wikimedia.org/'}]),
        ('keywords', ['Almería', 'secciones censales', 'renta', 'desigualdad', 'población', 'elecciones', 'estadística oficial']),
        ('created', str(MAN['pagina'].get('fecha', ''))[:10] + 'T00:00:00Z'),
        ('resources', res)])
    with open(os.path.join(SALIDA, 'datapackage.json'), 'w', encoding='utf-8') as fh:
        json.dump(pkg, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    escribe_indice(pkg, resumen, version)
    inf = {'version_atlas': version, 'columnas': COLUMNAS, 'csv': resumen, 'geometrias': resumen_geo,
           'filas_por_estado_sin_elecciones': dict(estados), 'filas_elecciones': len(elec), 'avisos': avisos,
           'ficheros_de_datos_en_el_paquete': len(fichero_bloques) + 1 + len(os.listdir(os.path.join(RAIZ, 'datos/elec')))}
    with open(os.path.join(SALIDA, 'informe_generacion.json'), 'w', encoding='utf-8') as fh:
        json.dump(inf, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    print(json.dumps(inf, ensure_ascii=False, indent=1))


def escribe_indice(pkg, resumen, version):
    """datos-abiertos/index.html: la página de descarga que abre el enlace «Datos abiertos» (GitHub Pages no lista carpetas)."""
    from html import escape as e
    mb = lambda n: f'{n / 1e6:.1f} MB'.replace('.', ',') if n >= 1e5 else f'{max(1, round(n / 1e3))} kB'
    filas = []
    for r in pkg['resources']:
        extra = resumen.get(r['path'], {})
        n = f"{extra['filas']:,}".replace(',', '.') + ' filas' if extra else ''
        filas.append(f"<tr><td><a href=\"{e(r['path'])}\">{e(r['path'])}</a></td><td>{e(r.get('description', ''))}</td>"
                     f"<td class=n>{e(n)}</td><td class=n>{e(mb(r['bytes']))}</td><td><code>{e(r['hash'][7:19])}</code></td></tr>")
    html = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Datos abiertos · Almería por secciones</title>
<meta name="description" content="Paquete de datos abiertos del atlas Almería por secciones: CSV largos por bloque, diccionario, geometrías y datapackage.json.">
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#1d1d1b}}
table{{border-collapse:collapse;width:100%;font-size:.9rem}}th,td{{border-bottom:1px solid #ccc;padding:.35rem .5rem;text-align:left;vertical-align:top}}
td.n{{text-align:right;white-space:nowrap}}code,pre{{font-size:.85rem}}pre{{background:#f3f3f1;padding:.75rem;overflow:auto}}
@media (prefers-color-scheme:dark){{body{{background:#161616;color:#eee}}pre{{background:#262626}}a{{color:#8ab4f8}}}}</style></head>
<body><h1>Datos abiertos de <i>Almería por secciones</i></h1>
<p>Los mismos valores que muestra el <a href="../">atlas</a>, versión {e(version)}, en formato largo: un CSV por bloque (comprimido con gzip), con una fila por unidad, indicador y periodo, su estado, su origen y su fuente; el diccionario de indicadores; las geometrías por nivel y año, y la descripción del paquete según <a href="https://datapackage.org/">Frictionless Data</a>. Cada fila es una celda de los ficheros de datos del atlas, sin cambios, y se comprueba valor a valor en cada versión.</p>
<p><b>Cómo leerlo.</b> El código es texto: los ceros a la izquierda forman parte de él. <code>valor</code> solo lleva cifra cuando <code>estado</code> es <code>dato</code>; las cotas del secreto estadístico van en <code>cota</code> (<code>cota_inferior</code>: el valor real es igual o menor; <code>cota_superior</code>: igual o mayor) y no deben entrar en medias, tramos ni rankings. Las columnas, los estados y el origen de cada nivel se explican en el <a href="https://github.com/jsprados/almeria-por-secciones/blob/main/datos-abiertos/LEEME.md">LEEME del paquete</a>.</p>
<pre>import pandas as pd
renta = pd.read_csv("https://jsprados.github.io/almeria-por-secciones/datos-abiertos/datos/renta.csv.gz",
                    dtype={{"codigo": str, "valor": str}})</pre>
<table><thead><tr><th>Fichero</th><th>Contenido</th><th>Filas</th><th>Tamaño</th><th>sha256</th></tr></thead><tbody>
{chr(10).join(filas)}
</tbody></table>
<p><b>Seccionado cedido por el Instituto Nacional de Estadística.</b> Fuentes: INE (Atlas de distribución de renta de los hogares, Censo Anual de Población, viviendas turísticas y seccionado censal), IECA (CC BY 4.0), Ministerio del Interior, Junta de Andalucía (SIEL), Ministerio de Vivienda y Agenda Urbana (SERPAVI, vía IECA) y Wikimedia Commons (barrios de la capital, CC BY-SA 3.0). Cada fila lleva su fuente y su tabla.</p>
<p>Licencia <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.es">CC BY-SA 4.0</a>; los datos de terceros conservan las condiciones de sus fuentes. Cita: Fernández-Prados, J. S. (2026). <i>Almería por secciones: atlas estadístico de la provincia de Almería por sección censal</i>. Zenodo. <a href="https://doi.org/10.5281/zenodo.25206360">https://doi.org/10.5281/zenodo.25206360</a></p>
</body></html>
"""
    with open(os.path.join(SALIDA, 'index.html'), 'w', encoding='utf-8') as fh:
        fh.write(html)


if __name__ == '__main__':
    main()
