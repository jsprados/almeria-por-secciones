#!/usr/bin/env python3
"""Comprobaciones de integridad del repositorio de «ATLAS ALMERÍA».

Uso: python3 herramientas/comprueba_repositorio.py [raíz] [--json salida.json]

No sustituye al validador del contrato de datos (P05): comprueba que lo que se publica en
GitHub Pages es coherente consigo mismo, con reglas que no cambian al añadir bloques.

Errores (salida con código 1):
  E01  un fichero .json no se puede leer
  E02  una entrada de manifiesto.ficheros no tiene fichero ni paquete ni es virtual
  E03  una ruta de geometría del manifiesto no existe y no la cubre el almacén anual
  E04  un módulo de js/carga.js no existe
  E05  una lámina de fondo/indice.json no existe
  E06  un fichero de indicador no declara procedencia (fuente, indicador, unidad, niveles, consulta)
  E07  estado de un valor fuera de la lista admitida
  E08  «dato» sin número (salvo indicadores de categoría con sus categorías declaradas)
  E09  estado sin valor (oculto, sin_dato, no_procede, no_calculable) que trae un valor
  E10  código del INE con formato distinto del de su nivel (texto de 2, 5, 7 o 10 cifras)
  E11  fila de valores con longitud distinta del número de años o periodos del fichero
  E12  agregado propio publicado como «dato» con cobertura de población inferior al 95 %
  E13  la versión no coincide en CITATION.cff, .zenodo.json, el JSON-LD de index.html y la última entrada de CHANGELOG.md
  E14  control de totales: un recuento de personas de un ámbito propio formado por secciones enteras (comarca,
       arciprestazgo, área de servicios sociales, partido judicial, salud, zona de la capital, barrio, ERACIS)
       publicado como «dato» no es la suma de sus secciones, en los años casados con el seccionado de 2026
  E15  ficha.json, extremos.json o zona.json no están al día con los ficheros que repiten o resumen (se rehacen con
       python3 construir/compendios.py --escribe)
  E16  los ámbitos propios (barrio, zona ERACIS, comarca…) de los datos cargados una sola vez no salen de sus
       secciones con la pertenencia vigente (se rehacen con python3 construir/ambitos.py --escribe)
  E17  «≤» o «≥» de un agregado propio sin justificar: su cobertura no da las unidades acotadas, deja alguna fuera o nombra
       alguna que no lleva esa misma cota (salvo DE_AGREGADOS, que heredan la de los agregados de los que salen)
  E18  contornos del INE que no son los de su código (construir/insumos/contornos_corregidos.json): una fuente no casa con la
       cartografía que le toca, la ficha o Método no hablan de las mismas secciones, o una sección cambia de superficie en la
       mitad o más con la misma población, en una fuente que cuenta por código, y nadie ha mirado por qué. Se mira con
       scripts/atlas-auditoria6/prueba_portales.py y se anota en CASOS o en REVISADOS de contornos_corregidos.py
Avisos (no cambian el código de salida):
  A01  fichero de datos/ que el manifiesto no lista (auxiliares conocidos aparte)
  A02  cota sin valor publicado (la cota es el valor publicado: debería traerlo), salvo las de COTAS_SIN_VALOR_EN_ORIGEN,
       comprobadas en la tabla del INE: el INE las publica así (nota de cota superior y valor nulo)
  A03  tabla de manifiesto.fuentes (número de cinco o seis cifras) que README.md no cita, ni suelta ni en un tramo «N a M»
  A05  control de totales en municipio y distrito (valores del INE): el recuento publicado no es la suma de sus secciones
  A04  script que un fichero de datos/ nombra (en la procedencia de un indicador o en un fichero auxiliar) y no está en scripts/, herramientas/ ni construir/
  A06  un fichero que escribe un script no está al día: scripts/INDICE.json (se rehace con python3
       herramientas/indice_scripts.py --escribe) o datos/glosario.json (python3 scripts/atlas-p14/glosario_fuente.py)
"""
import glob, importlib.util, json, os, pathlib, re, sys

import indice_scripts

# Cotas que el INE publica sin valor: en la tabla 37680 (consulta del 15-12-2026, fichero JSON de la API Tempus,
# sha256 d03b4685548c7e8d55ea06c1fa989c1ef7fe052f21d466275b75388195eb4ff3) estas celdas de 2015 traen «Valor»: null con la nota
# «Dato bajo secreto estadístico, por encima de la cota superior. Se proporciona la cota superior.». La página las conserva
# como cota superior sin valor, tal como llegan, y quedan fuera de tramos, medias y rankings.
COTAS_SIN_VALOR_EN_ORIGEN = {
    ('gini.json', 'seccion', '0401306021', '2015'),
    ('p8020.json', 'municipio', '04017', '2015'), ('p8020.json', 'distrito', '0401701', '2015'),
    ('p8020.json', 'distrito', '0410004', '2015'), ('p8020.json', 'seccion', '0401303010', '2015'),
    ('p8020.json', 'seccion', '0401701001', '2015'), ('p8020.json', 'seccion', '0410004001', '2015'),
}

ESTADOS = {'dato', 'cota_inferior', 'cota_superior', 'oculto', 'sin_dato', 'no_procede', 'no_calculable'}
SIN_VALOR = {'oculto', 'sin_dato', 'no_procede', 'no_calculable'}
COTAS = {'cota_inferior', 'cota_superior'}
DE_AGREGADOS = {'den', 'rrh', 'bpn', 'bps'}
SALTO, MISMA = 1.5, 1.25  # E18: veces que cambia la superficie, y las que como mucho cambia la población
COD_INE = {'provincia': r'04', 'municipio': r'04\d{3}', 'distrito': r'04\d{5}', 'seccion': r'04\d{8}'}
PROPIOS = {'comarca', 'provincia', 'arciprestazgo', 'areass', 'zonass', 'zonacap', 'pjud', 'dsalud', 'zbs', 'barrio', 'eracis'}
PROC = ('fuente', 'indicador', 'unidad', 'niveles', 'consulta')
GLOSARIO = 'scripts/atlas-p14/glosario_fuente.py'
AUX = {'manifiesto', 'unidades', 'comprobaciones', 'extremos', 'ficha', 'zona', 'perfil', 'cambios_seccionado', 'agrupaciones_desactivadas', 'glosario', 'callejero', 'enlaces'}
UMBRAL = 95.0


def main():
    args = sys.argv[1:]
    salida = None
    if '--json' in args:
        i = args.index('--json'); salida = args[i + 1]; del args[i:i + 2]
    R = os.path.abspath(args[0] if args else os.path.join(os.path.dirname(__file__), '..'))
    err, av, info = [], [], []
    E = lambda c, f, d: err.append({'regla': c, 'fichero': f, 'detalle': d})
    A = lambda c, f, d: av.append({'regla': c, 'fichero': f, 'detalle': d})
    rel = lambda p: os.path.relpath(p, R).replace(os.sep, '/')

    # E01: todos los .json se leen
    J = {}
    for p in sorted(glob.glob(os.path.join(R, '**', '*.json'), recursive=True)) + [os.path.join(R, '.zenodo.json')]:
        if '/.git/' in p or not os.path.exists(p):
            continue
        try:
            with open(p, encoding='utf-8') as f:
                J[rel(p)] = json.load(f)
        except Exception as e:  # noqa: BLE001
            E('E01', rel(p), str(e)[:200])
    info.append(f'{len(J)} ficheros .json leídos')
    M = J.get('datos/manifiesto.json')
    if not isinstance(M, dict):
        E('E01', 'datos/manifiesto.json', 'no existe o no es un objeto')
        return fin(err, av, info, salida)

    # E02 / A01: manifiesto.ficheros frente a datos/
    fich = M.get('ficheros', {})
    for k, v in fich.items():
        if os.path.exists(os.path.join(R, 'datos', k + '.json')) or v.get('virtual'):
            continue
        paq = v.get('paquete')
        P = J.get(f'datos/{paq}.json') if paq else None
        if not (isinstance(P, dict) and k in P.get('indicadores', {})):
            E('E02', 'datos/manifiesto.json', f'ficheros.{k}: sin datos/{k}.json' + (f' ni datos/{paq}.json con ese indicador' if paq else ''))
    paquetes = {v.get('paquete') for v in fich.values() if v.get('paquete')}
    for r_, D in J.items():
        if not r_.startswith('datos/') or r_.count('/') != 1:
            continue
        k = r_[6:-5]
        if k not in fich and k not in AUX and k not in paquetes:
            A('A01', r_, 'el manifiesto no lo lista en «ficheros»')

    # E03: geometría
    alm = set()
    for n, a in (M.get('almacen_geometria') or {}).items():
        if not os.path.exists(os.path.join(R, a['fichero'])):
            E('E03', 'datos/manifiesto.json', f'almacen_geometria.{n}: no existe {a["fichero"]}')
        for y in a.get('anios', []):
            g = (M['geometria'].get(n) or {}).get(str(y))
            if g:
                alm.add(g['fichero'])

    def rutas(o):
        if isinstance(o, dict):
            for x in o.values():
                yield from rutas(x)
        elif isinstance(o, list):
            for x in o:
                yield from rutas(x)
        elif isinstance(o, str) and re.fullmatch(r'geo/[\w.-]+\.json', o):
            yield o
    geo = set(rutas(M.get('geometria', {}))) | set(rutas(M.get('fuentes', {})))
    for g in sorted(geo):
        if not os.path.exists(os.path.join(R, g)) and g not in alm:
            E('E03', 'datos/manifiesto.json', f'{g} no existe y el almacén anual no lo cubre')
    info.append(f'{len(geo)} rutas de geometría en el manifiesto, {len(alm)} servidas por el almacén anual')

    # E04: módulos JS
    carga = open(os.path.join(R, 'js', 'carga.js'), encoding='utf-8').read()
    m = re.search(r'MODULOS\s*=\s*\[([^\]]*)\]', carga)
    mods = re.findall(r'"(\w+)"', m.group(1)) if m else []
    for n in mods:
        if not os.path.exists(os.path.join(R, 'js', n + '.js')):
            E('E04', 'js/carga.js', f'no existe js/{n}.js')
    info.append(f'{len(mods)} módulos en js/carga.js')

    # E05: láminas del fondo
    F = J.get('fondo/indice.json') or {}
    nl = 0
    for capa, zs in F.items():
        if not isinstance(zs, dict):
            continue
        for z, ls in zs.items():
            for k in (ls if isinstance(ls, dict) else {}):
                nl += 1
                if not os.path.exists(os.path.join(R, 'fondo', capa, z, k + '.webp')):
                    E('E05', 'fondo/indice.json', f'no existe fondo/{capa}/{z}/{k}.webp')
    info.append(f'{nl} láminas en fondo/indice.json')

    # E06-E12: ficheros de indicador (sueltos o dentro de un paquete)
    def indicadores():
        for r_, D in J.items():
            if not r_.startswith('datos/') or not isinstance(D, dict):
                continue
            if 'valores' in D and 'procedencia' in D and r_.count('/') == 1:
                yield r_, D
            elif 'indicadores' in D:
                for k, X in D['indicadores'].items():
                    if isinstance(X, dict) and 'valores' in X:
                        X.setdefault('procedencia', D.get('procedencia'))
                        yield f'{r_}#{k}', X
    n_ind = n_val = n_cob = n_cota_origen = n_acotados = 0
    for r_, D in indicadores():
        n_ind += 1
        P = D.get('procedencia') or {}
        falta = [k for k in PROC if k not in P]
        if falta:
            E('E06', r_, 'procedencia sin ' + ', '.join(falta))
        cats = {c['id'] for c in P.get('categorias', []) if isinstance(c, dict)}
        ids = [str(p['id']) for p in D['periodos']] if D.get('periodos') else [str(y) for y in D.get('anios', [])]
        cob = D.get('cobertura_agregado') or {}
        for lv, us in D['valores'].items():
            pat = COD_INE.get(lv)
            for u, fila in us.items():
                if pat and not re.fullmatch(pat, u):
                    E('E10', r_, f'{lv} {u!r}')
                if len(fila) != len(ids):
                    E('E11', r_, f'{lv} {u}: {len(fila)} valores para {len(ids)} periodos')
                miembro = lambda m, i: (D['valores']['municipio' if len(m) == 5 else 'seccion'].get(m) or [[None, None]] * len(ids))[i][1]
                c_u = cob[lv].get(u) if isinstance(cob.get(lv), dict) and u in cob[lv] else cob.get(u)
                for i, c in enumerate(fila):
                    n_val += 1
                    v, s = c[0], c[1]
                    y = ids[i] if i < len(ids) else '?'
                    if s not in ESTADOS:
                        E('E07', r_, f'{lv} {u} {y}: estado {s!r}')
                    elif s == 'dato' and not (isinstance(v, (int, float)) and not isinstance(v, bool)) and not (v in cats):
                        E('E08', r_, f'{lv} {u} {y}: {v!r}')
                    elif s in SIN_VALOR and v is not None:
                        E('E09', r_, f'{lv} {u} {y}: {s} con valor {v!r}')
                    elif s in COTAS and v is None:
                        if (os.path.basename(r_), lv, u, str(y)) in COTAS_SIN_VALOR_EN_ORIGEN:
                            n_cota_origen += 1
                        else:
                            A('A02', r_, f'{lv} {u} {y}: {s} sin valor')
                    if s == 'dato' and lv in PROPIOS and isinstance(c_u, dict):
                        x = c_u.get(y) if y in c_u else (c_u if 'pob_cubierta_pct' in c_u else None)
                        if isinstance(x, dict) and x.get('pob_cubierta_pct') is not None:
                            n_cob += 1
                            if x['pob_cubierta_pct'] < UMBRAL:
                                E('E12', r_, f'{lv} {u} {y}: publicado con {x["pob_cubierta_pct"]} % de población cubierta')
                    x = c_u.get(y) if isinstance(c_u, dict) else None
                    x = x if isinstance(x, dict) else {}
                    if 'acotados' in x or s in COTAS and (lv in PROPIOS or lv in cob) and r_[6:-5] not in DE_AGREGADOS:
                        n_acotados += 1
                        if x.get('estado') != s or x.get('excluidos') or not x.get('acotados') or any(miembro(m, i) != s for m in x['acotados']):
                            E('E17', r_, f'{lv} {u} {y}: {s} sin unidades acotadas que la justifiquen')
    info.append(f'{n_ind} series de indicadores en datos/ (un indicador con dos o tres fuentes tiene una por fuente), {n_val} valores, {n_cob} agregados propios con cobertura declarada, {n_acotados} con «≤» o «≥»')
    if n_cota_origen:
        info.append(f'{n_cota_origen} cotas sin valor que el INE publica así (tabla 37680, comprobadas el 15-12-2026)')

    # A03: el README cita cada tabla del manifiesto, por su número o dentro de un tramo «N a M»
    lee = os.path.join(R, 'README.md')
    if os.path.exists(lee):
        with open(lee, encoding='utf-8') as f:
            txt = f.read()
        citadas = set(re.findall(r'\b\d{5,6}\b', txt))
        for a, b in re.findall(r'\b(\d{5,6}) a (\d{5,6})\b', txt):
            if 0 < int(b) - int(a) <= 50:
                citadas.update(str(n) for n in range(int(a), int(b) + 1))
        n_tab = 0
        for fk, fv in (M.get('fuentes') or {}).items():
            for t in (fv.get('tablas') or []) if isinstance(fv, dict) else []:
                tab = str(t.get('tabla', ''))
                if re.fullmatch(r'\d{5,6}', tab):
                    n_tab += 1
                    if tab not in citadas:
                        A('A03', 'README.md', f'no cita la tabla {tab} (fuente «{fk}» del manifiesto)')
        info.append(f'{n_tab} tablas del manifiesto contrastadas con README.md')

    # A04: scripts que datos/ nombra y no están en el repositorio
    en_repo = {os.path.basename(p) for d in ('scripts', 'herramientas', 'construir')
               for p in glob.glob(os.path.join(R, d, '**', '*'), recursive=True) if os.path.isfile(p)}
    pat = re.compile(r'[\w./-]*\b[\w-]+\.(?:py|mjs|cjs|sh)\b')
    nombrados = {}
    for r_, D in sorted(J.items()):
        if not r_.startswith('datos/') or not isinstance(D, dict):
            continue
        # en los ficheros de indicador basta la procedencia (el resto son valores); los auxiliares se miran enteros
        if 'valores' in D or 'indicadores' in D or r_ in ('datos/perfil.json', 'datos/perfil_padron.json'):
            D = [D.get('procedencia')] + [X.get('procedencia') for X in (D.get('indicadores') or {}).values() if isinstance(X, dict)]
        for m in set(pat.findall(json.dumps(D, ensure_ascii=False))):
            if os.path.basename(m) not in en_repo:
                nombrados.setdefault(m, []).append(r_)
    for m, fs in sorted(nombrados.items()):
        A('A04', fs[0], f'nombra {m}, que no está en scripts/, herramientas/ ni construir/' + (f' (y {len(fs) - 1} ficheros más)' if len(fs) > 1 else ''))
    info.append(f'{len(nombrados)} scripts nombrados en datos/ que no están en el repositorio')

    # A06: ficheros que escribe un script y que nadie más debe tocar
    if 'scripts/INDICE.json' in J:
        desfase = indice_scripts.compara(pathlib.Path(R))[2]
        if desfase:
            A('A06', 'scripts/INDICE.json', f'{len(desfase)} scripts sin indexar, con otra huella o que ya no están ({", ".join(desfase[:3])}…)')
    if os.path.exists(os.path.join(R, GLOSARIO)) and 'datos/glosario.json' in J:
        espec = importlib.util.spec_from_file_location('glosario_fuente', os.path.join(R, GLOSARIO))
        fuente = importlib.util.module_from_spec(espec)
        espec.loader.exec_module(fuente)
        if json.loads(fuente.texto()) != J['datos/glosario.json']:
            A('A06', 'datos/glosario.json', f'no es el que escribe {GLOSARIO}: volver a ejecutarlo borraría el cambio')

    # E14 / A05: control de totales de los recuentos de personas, en los años casados con el seccionado de 2026
    # (la pertenencia de datos/unidades.json es la de ese seccionado). Las zonas de servicios sociales de la
    # capital se prorratean por superficie y no entran.
    UJ = (J.get('datos/unidades.json') or {}).get('unidades') or {}
    CLAVES = {'comarca': 'k', 'arciprestazgo': 'a', 'areass': 'sa', 'pjud': 'pj', 'dsalud': 'ds', 'zbs': 'zb',
              'zonacap': 'zc', 'barrio': 'ba', 'eracis': 'zd', 'municipio': 'm', 'distrito': 'd'}
    secc = {c: u for c, u in UJ.items() if u.get('l') == 'seccion'}
    n_tot = 0
    for r_, D in sorted(J.items()):
        if not (r_.startswith('datos/') and isinstance(D, dict) and isinstance(D.get('valores'), dict)):
            continue
        k = os.path.basename(r_)[:-5]
        P = D.get('procedencia') or {}
        fu = ((M or {}).get('ficheros') or {}).get(k, {}).get('fuente')
        cas = (((M or {}).get('fuentes') or {}).get(fu) or {}).get('casado', {}).get('seccion', {}) if fu else {}
        if P.get('unidad') != 'personas' or 'seccion' not in D['valores'] or not cas:
            continue
        V, an = D['valores'], D.get('anios') or []
        for i, y in enumerate(an):
            if (cas.get(str(y)) or {}).get('seccionado') != 2026:
                continue
            for lv, cl in CLAVES.items():
                if lv not in V:
                    continue
                suma, completa = {}, {}
                for c, u in secc.items():
                    g = u.get(cl)
                    if g is None:
                        continue
                    fila = V['seccion'].get(c)
                    x = fila[i] if fila and i < len(fila) else None
                    if x and x[1] == 'dato' and isinstance(x[0], (int, float)):
                        suma[g] = suma.get(g, 0) + x[0]
                        completa.setdefault(g, True)
                    else:
                        completa[g] = False
                for g, fila in V[lv].items():
                    x = fila[i] if fila and i < len(fila) else None
                    if not (x and x[1] == 'dato' and completa.get(g)):
                        continue
                    n_tot += 1
                    if abs(x[0] - suma[g]) > 0.5:
                        (A if lv in ('municipio', 'distrito') else E)('A05' if lv in ('municipio', 'distrito') else 'E14',
                                                                      r_, f'{lv} {g} {y}: publicado {x[0]}, suma de secciones {round(suma[g], 1)}')
    info.append(f'{n_tot} controles de totales de recuentos de personas (seccionado de 2026)')

    # E15: la pestaña Ficha, los recuentos de cotas de Método y la zona a medida salen de ficheros que copian o resumen otros
    compendios = lee_modulo('compendios')
    if compendios and os.path.isdir(os.path.join(R, 'datos')):
        try:
            for n, viejo in compendios.rehace(os.path.join(R, 'datos'), False).items():
                if viejo:
                    E('E15', 'datos/' + n, 'no está al día con los ficheros de datos/: rehacer con python3 construir/compendios.py --escribe')
        except (OSError, KeyError, ValueError) as e:
            E('E15', 'datos/', f'no se pueden rehacer los compendios: {type(e).__name__}: {e}')

    # E16: nacionalidades, establecimientos, Censo a medida y elecciones se cargaron una vez; sus agregados se rehacen aquí
    ambitos = lee_modulo('ambitos')
    if ambitos and os.path.isdir(os.path.join(R, 'datos', 'elec')):
        try:
            for n in ambitos.rehace(R, False):
                E('E16', 'datos/' + n, 'sus ámbitos propios no salen de sus secciones: rehacer con python3 construir/ambitos.py --escribe')
        except (OSError, KeyError, ValueError) as e:
            E('E16', 'datos/', f'no se pueden rehacer los ámbitos propios: {type(e).__name__}: {e}')

    # E18: contornos que el seccionado del INE da a otro código
    if 'construir/insumos/contornos_corregidos.json' in J:
        info.append(f'{contornos(J, M, E)} superficies de sección comparadas con las del seccionado anterior')

    # E13: una sola versión en los metadatos
    V = versiones(R)
    for n, x in V.items():
        if x is None:
            E('E13', n, 'no declara versión')
    if len({x for x in V.values() if x}) > 1:
        E('E13', 'CHANGELOG.md', 'versiones distintas: ' + ', '.join(f'{n} {x}' for n, x in V.items()))
    info.append('versión de los metadatos: ' + ', '.join(f'{n} {x}' for n, x in V.items()))
    return fin(err, av, info, salida)


def contornos(J, M, E):
    """E18. Devuelve cuántas superficies compara."""
    X, km2 = J['construir/insumos/contornos_corregidos.json'], J['construir/insumos/superficies.json']['seccion']
    casado = {f: x.get('casado', {}).get('seccion', {}) for f, x in M['fuentes'].items()}
    for f, periodos in casado.items():
        for y, x in periodos.items():
            k = f'{x["seccionado"]}{X["fuentes"].get(f, {}).get("cartografia", "")}'
            if x.get('cartografia', str(x['seccionado'])) != (k if k in X['cartografias'] else str(x['seccionado'])):
                E('E18', 'datos/manifiesto.json', f'{f} {y} casa con {x.get("cartografia", x["seccionado"])} y le toca {k}')
    casos = {(c, y) for k in X['casos'] for c in k['de'] for y in range(k['seccionados'][0], k['seccionados'][1] + 1)}
    for n, bloque in (('datos/manifiesto.json', M['geometria'].get('contornos_corregidos')), ('datos/comprobaciones.json', J.get('datos/comprobaciones.json', {}).get('contornos'))):
        dice = {(c, y) for c, filas in (bloque or {}).get('secciones', {}).items() if c != 'campos' for x in filas for y in range(x[0], x[1] + 1)}
        if dice != casos:
            E('E18', n, f'no corrige las mismas secciones y años que el insumo: {sorted(dice ^ casos)[:4]}')
    n = 0
    for f, k in (('padron', 'pdpob'), ('adrh', 'pob')):
        paquete = M['ficheros'][k].get('paquete')
        d = J[f'datos/{paquete}.json']['indicadores'][k] if paquete else J[f'datos/{k}.json']
        poblacion = [{c: fila[i][0] for c, fila in d['valores']['seccion'].items() if fila[i][0]} for i in range(len(d['anios']))]
        for i in range(1, len(d['anios'])):
            antes, ahora = (casado[f][str(y)] for y in d['anios'][i - 1:i + 1])
            A, B = (km2[str(x.get('cartografia', x['seccionado']))] for x in (antes, ahora))
            for c in set(A) & set(B) & set(poblacion[i - 1]) & set(poblacion[i]):
                n += 1
                veces, gente = B[c] / A[c], poblacion[i][c] / poblacion[i - 1][c]
                if max(veces, 1 / veces) >= SALTO and max(gente, 1 / gente) <= MISMA and c not in X['revisados'].get(str(ahora['seccionado']), {}):
                    E('E18', f'datos/{paquete or k}.json', f'sección {c}: {A[c]:.3g} km² en el seccionado de {antes["seccionado"]} y {B[c]:.3g} en el de '
                                                           f'{ahora["seccionado"]}, con {poblacion[i - 1][c]:.0f} y {poblacion[i][c]:.0f} habitantes, sin revisar')
    return n


def lee_modulo(nombre):
    """Módulo de construir/ de este mismo repositorio, o None si la copia no trae esa carpeta."""
    carpeta = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'construir')
    if not os.path.exists(os.path.join(carpeta, nombre + '.py')):
        return None
    sys.path.insert(0, carpeta)
    try:
        return importlib.import_module(nombre)
    finally:
        sys.path.pop(0)


def versiones(R):
    """E13: versión declarada en cada fichero de metadatos (None si no se encuentra)."""
    def lee(n):
        p = os.path.join(R, n)
        if not os.path.exists(p):
            return None
        with open(p, encoding='utf-8') as f:
            return f.read()
    v = {}
    t = lee('CITATION.cff')
    m = t and re.search(r'^version:\s*["\']?([^"\'\s]+)', t, re.M)
    v['CITATION.cff'] = m.group(1) if m else None
    t = lee('.zenodo.json')
    try:
        v['.zenodo.json'] = json.loads(t).get('version') if t else None
    except ValueError:
        v['.zenodo.json'] = None
    t = lee('index.html')
    m = t and re.search(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)
    try:
        v['index.html (JSON-LD)'] = json.loads(m.group(1)).get('version') if m else None
    except ValueError:
        v['index.html (JSON-LD)'] = None
    t = lee('CHANGELOG.md')
    m = t and re.search(r'^##\s+(\d+\.\d+\.\d+)\b', t, re.M)
    v['CHANGELOG.md'] = m.group(1) if m else None
    return v


def fin(err, av, info, salida):
    print('COMPROBACIONES DEL REPOSITORIO')
    for i in info:
        print('  ·', i)
    for t, xs, s in (('ERRORES', err, '✗'), ('AVISOS', av, '!')):
        print(f'\n{t}: {len(xs)}')
        for x in xs[:200]:
            print(f'  {s} [{x["regla"]}] {x["fichero"]}: {x["detalle"]}')
        if len(xs) > 200:
            print(f'  … y {len(xs) - 200} más')
    if salida:
        with open(salida, 'w', encoding='utf-8') as f:
            json.dump({'errores': err, 'avisos': av, 'info': info}, f, ensure_ascii=False, indent=1)
    return 1 if err else 0


if __name__ == '__main__':
    sys.exit(main())
