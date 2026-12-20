#!/usr/bin/env python3
"""Carga de unas elecciones municipales por mesa del Ministerio del Interior en el bloque Elecciones (fase P11 del plan de mejora).

Prepara de antemano las municipales de mayo de 2027 con el mismo método que las de 2019 y 2023: reúne en un solo script lo que en
diciembre de 2026 se hizo en cuatro pasos (scripts/atlas-p11/scripts/e2_interior.py, e6_emitir_tipo.py y
scripts/atlas-p10/scripts/e11_otros.py, más la exclusión manual de Fiñana y Garrucha en 2023), sin cambiar ninguna regla.

Uso:
  python3 -I herramientas/elecciones/carga_municipales.py --zip 04AAAAMM_MESA.zip --id mAAAAMMDD [opciones]

Opciones:
  --sitio DIR          raíz de la página (por defecto, la del repositorio)
  --seccionado AAAA    seccionado con el que casar; si no se da, se prueban el del año de la elección y el del siguiente, y se toma el
                       primero que casa al 100 %; otro año solo se usa si se pide aquí, y queda declarado en la procedencia
  --aportado AAAA-MM-DD  fecha en que se aportó el ZIP (por defecto, hoy)
  --escribir           escribe datos/elec/<id>.json; sin esta opción solo comprueba
  --registrar          además, da de alta la convocatoria en datos/manifiesto.json (convocatorias, periodos, casado, familias, notas)
  --compara FICHERO    compara el resultado con un fichero ya publicado (prueba de reproducción)
  --informe FICHERO    guarda el informe de controles en JSON (por defecto, <id>_controles.json en el directorio actual)

Reglas (las mismas de 2019 y 2023):
- Sección = suma de sus mesas (ficheros 09 y 10); distrito = suma de secciones; municipio = valor publicado (ficheros 05 y 06; 11 y 12 en los
  municipios de menos de 250 habitantes, que no vienen por mesa); provincia = fichero 07 y 08 menos CERA; comarca y demás niveles con origen
  «propio» = suma de municipios (agregado propio).
- Candidaturas agrupadas por su cabecera de acumulación provincial (fichero 03, posiciones 215-220).
- Municipio de menos de 250 habitantes con una sola sección en el seccionado: la sección toma el total municipal; con varias, sus secciones
  quedan sin dato.
- Municipio cuyas mesas no suman su resultado publicado en algún campo: sus secciones y distritos quedan sin dato y el municipio conserva su
  valor publicado (en 2023, Fiñana y Garrucha). No se reparte ni se estima nada.
- Censo = censo del INE por mesa (fichero 09, posiciones 24-30).
- Familias: solo PP, PSOE, VOX y Cs (siglas literales), SUMAR y Unidos/Unidas Podemos (nombre literal); lo demás compite por su id.

Se detiene sin escribir si: el ZIP no trae los ficheros 03, 05, 06, 07, 08, 09 y 10; la fecha del fichero 02 no es la del id; un registro no
tiene la longitud de FICHEROS.doc; ningún seccionado casa al 100 %; hay un código sin casar que la regla de los pequeños no explica; la provincia
no es la suma de los municipios; un municipio con valor por sección no es la suma de sus secciones; un distrito no es la suma de sus secciones.
"""
import argparse, collections, datetime, hashlib, json, os, re, sys, tempfile, zipfile
from pathlib import Path

PROV = '04'
SCRIPT = 'herramientas/elecciones/carga_municipales.py'
MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
AB = ['ene.', 'feb.', 'mar.', 'abr.', 'may.', 'jun.', 'jul.', 'ago.', 'sep.', 'oct.', 'nov.', 'dic.']
SIG = {'PP': 'pp', 'PSOE': 'psoe', 'PSOE-A': 'psoe', 'VOX': 'vox', 'CS': 'cs', "C'S": 'cs', 'SUMAR': 'sumar', 'SUMAR ANDALUCÍA': 'sumar'}
NOMUP = re.compile(r'^UNID[AO]S PODEMOS')
NC = 'no concurrió (no figura entre las candidaturas de Almería)'
SE = 'sin candidatura equivalente: en las municipales las candidaturas son locales y su composición cambia entre municipios'
NOTA_GENERAL = ('Municipales: cada municipio elige su propio ayuntamiento y las candidaturas son locales; se agrupan por su cabecera provincial de '
                'acumulación, como en el total provincial del Interior. Solo PP, PSOE, VOX y Cs se comparan con otras elecciones. En los municipios de '
                'menos de 250 habitantes (listas abiertas) la sección, única, toma el total municipal; los porcentajes usan los votos válidos que '
                'publica el Interior.')
MOT_EXC = 'las mesas del Interior no suman el resultado municipal publicado (fichero 05); sección retenida'
MOT_PEQ = 'municipio de menos de 250 habitantes: el Interior solo publica el total municipal'
CAMPOS = ('censo', 'blancos', 'nulos', 'vcand')


class Parada(Exception):
    pass


def fl(f):
    return f'{int(f[8:])} de {MES[int(f[5:7]) - 1]} de {f[:4]}'


# ---------------------------------------------------------------- lectura (diseño de registros: FICHEROS.doc del ZIP, posiciones 1-based)
def rd(path):
    with open(path, 'rb') as fh:
        for n, raw in enumerate(fh, 1):
            yield n, raw.rstrip(b'\r\n').decode('latin-1')


def F(s, a, b):
    return s[a - 1:b]


def N(s, a, b):
    v = F(s, a, b)
    if not v.strip().isdigit():
        raise Parada(f'campo no numérico {a}-{b}: {v!r}')
    return int(v)


def largo(path, L, rec):
    if len(rec[1]) != L:
        raise Parada(f'formato: {Path(path).name} línea {rec[0]} mide {len(rec[1])} y FICHEROS.doc dice {L}')


def leer(d, aamm):
    f = lambda nn: f'{d}/{nn}04{aamm}.DAT'
    falta = [nn for nn in ('02', '03', '05', '06', '07', '08', '09', '10') if not os.path.exists(f(nn))]
    if falta:
        raise Parada(f'el ZIP no trae los ficheros {", ".join(falta)} de municipales {aamm}')
    anom = []
    # 02: fecha de la elección
    s = next(rd(f('02')))[1]
    fecha02 = f'{F(s, 17, 20)}-{F(s, 15, 16)}-{F(s, 13, 14)}'
    # 03: candidaturas
    cand = {}
    for rec in rd(f('03')):
        largo(f('03'), 232, rec); s = rec[1]
        cand[F(s, 9, 14)] = {'siglas': F(s, 15, 64).strip(), 'nombre': F(s, 65, 214).strip(),
                             'cab_prov': F(s, 215, 220), 'cab_aut': F(s, 221, 226), 'cab_nac': F(s, 227, 232)}
    # 09: mesas
    mesas = {}
    for rec in rd(f('09')):
        largo(f('09'), 101, rec); s = rec[1]
        if F(s, 12, 13) != PROV:
            continue
        if F(s, 1, 8) != '0420' + aamm:
            anom.append(f'09 l{rec[0]} cabecera {F(s, 1, 8)}')
        r = dict(censo_ine=N(s, 24, 30), censo_esc=N(s, 31, 37), cere=N(s, 38, 44), vot_cere=N(s, 45, 51), av1=N(s, 52, 58), av2=N(s, 59, 65),
                 blancos=N(s, 66, 72), nulos=N(s, 73, 79), vcand=N(s, 80, 86), oficial=F(s, 101, 101), votos={})
        key = (F(s, 14, 16), F(s, 17, 18), F(s, 19, 22), F(s, 23, 23))
        if key in mesas:
            anom.append(f'09 l{rec[0]} mesa duplicada {key}')
        mesas[key] = r
    # 10: votos por candidatura y mesa
    nv = 0
    for rec in rd(f('10')):
        largo(f('10'), 36, rec); s = rec[1]
        if F(s, 12, 13) != PROV:
            continue
        key = (F(s, 14, 16), F(s, 17, 18), F(s, 19, 22), F(s, 23, 23))
        if key not in mesas:
            anom.append(f'10 l{rec[0]} mesa sin registro 09 {key}'); continue
        c, v = F(s, 24, 29), N(s, 30, 36)
        if c not in cand:
            anom.append(f'10 l{rec[0]} candidatura desconocida {c}')
        mesas[key]['votos'][c] = mesas[key]['votos'].get(c, 0) + v; nv += 1
    for k, r in mesas.items():
        if sum(r['votos'].values()) != r['vcand']:
            anom.append(f'mesa {k}: votos a candidaturas {r["vcand"]} != suma del fichero 10 {sum(r["votos"].values())}')
    # secciones (CUSEC = provincia + municipio + distrito + sección) y CERA (municipio 999)
    sec, ceras = collections.OrderedDict(), {}
    for (mun, dis, s4, mesa), r in sorted(mesas.items()):
        if mun == '999':
            ceras[dis] = r; continue
        if s4[3] != ' ':
            anom.append(f'sección con sufijo {mun}{dis}{s4!r} mesa {mesa}')
        a = sec.setdefault(PROV + mun + dis + s4[:3], dict(mesas=0, censo_ine=0, censo_esc=0, cere=0, vot_cere=0, blancos=0, nulos=0, vcand=0,
                                                            votos=collections.Counter()))
        a['mesas'] += 1
        for k2 in ('censo_ine', 'censo_esc', 'cere', 'vot_cere', 'blancos', 'nulos', 'vcand'):
            a[k2] += r[k2]
        a['votos'].update(r['votos'])
    # 05 y 06: municipios y distritos publicados
    mun5 = {}
    for rec in rd(f('05')):
        largo(f('05'), 233, rec); s = rec[1]
        if F(s, 12, 13) != PROV:
            continue
        mun5[(F(s, 14, 16), F(s, 17, 18))] = dict(nombre=F(s, 19, 118).strip(), mesas=N(s, 137, 141), censo_ine=N(s, 142, 149), censo_esc=N(s, 150, 157),
                                                  cere=N(s, 158, 165), vot_cere=N(s, 166, 173), blancos=N(s, 190, 197), nulos=N(s, 198, 205),
                                                  vcand=N(s, 206, 213), oficial=F(s, 233, 233), votos={})
    for rec in rd(f('06')):
        largo(f('06'), 33, rec); s = rec[1]
        if F(s, 10, 11) != PROV:
            continue
        k = (F(s, 12, 14), F(s, 15, 16))
        if k in mun5:
            mun5[k]['votos'][F(s, 17, 22)] = N(s, 23, 30)
        else:
            anom.append(f'06 l{rec[0]} sin 05 {k}')
    # 11 y 12: municipios de menos de 250 habitantes (solo total municipal)
    peq = {}
    if os.path.exists(f('11')):
        for rec in rd(f('11')):
            s = rec[1]
            if F(s, 12, 13) != PROV:
                continue
            peq[F(s, 14, 16)] = dict(nombre=F(s, 17, 116).strip(), mesas=N(s, 129, 130), censo_ine=N(s, 131, 133), censo_esc=N(s, 134, 136),
                                     cere=N(s, 137, 139), vot_cere=N(s, 140, 142), blancos=N(s, 149, 151), nulos=N(s, 152, 154),
                                     vcand=N(s, 155, 157), oficial=F(s, 160, 160), votos={})
        for rec in rd(f('12')):
            s = rec[1]
            if F(s, 10, 11) != PROV:
                continue
            m, c = F(s, 12, 14), F(s, 15, 20)
            if m not in peq:
                anom.append(f'12 l{rec[0]} sin 11 {m}'); continue
            vc = N(s, 21, 23)
            if c in peq[m]['votos'] and peq[m]['votos'][c] != vc:
                anom.append(f'12 l{rec[0]} votos de candidatura distintos entre candidatos {m} {c}')
            peq[m]['votos'][c] = vc
    # 07 y 08: provincia (distrito electoral 9 = total provincial)
    prov = None
    for rec in rd(f('07')):
        largo(f('07'), 172, rec); s = rec[1]
        if F(s, 12, 13) == PROV and F(s, 14, 14) == '9':
            prov = dict(mesas=N(s, 73, 77), censo_ine=N(s, 78, 85), censo_esc=N(s, 86, 93), cere=N(s, 94, 101), vot_cere=N(s, 102, 109),
                        blancos=N(s, 126, 133), nulos=N(s, 134, 141), vcand=N(s, 142, 149), oficial=F(s, 172, 172), votos={})
    if prov is None:
        raise Parada('el fichero 07 no trae el total de la provincia 04')
    for rec in rd(f('08')):
        s = rec[1]
        if F(s, 12, 13) == PROV and F(s, 14, 14) == '9':
            prov['votos'][F(s, 15, 20)] = N(s, 21, 28)
    return dict(fecha02=fecha02, candidaturas=cand, mesas=mesas, n_registros_10=nv, anomalias=anom, secciones=sec, cera=ceras,
                municipios_05={f'{a}|{b}': v for (a, b), v in mun5.items()}, municipios_peq=peq, provincia_07=prov)


# ---------------------------------------------------------------- geometría de la página
def codigos(sitio, lv, y):
    p = sitio / f'geo/{lv}_{y}.json'
    if p.exists():
        return [(str(x['properties']['c']), x['properties'].get('m')) for x in json.loads(p.read_text(encoding='utf-8'))['features']]
    A = json.loads((sitio / f'geo/{lv}_anual.json').read_text(encoding='utf-8'))
    if str(y) not in A['anios']:
        return None
    fe = A['features']
    return [(str(fe[i]['properties']['c']), fe[i]['properties'].get('m')) for i in A['anios'][str(y)]['f']]


def anios_cargados(sitio):
    ys = set(json.loads((sitio / 'geo/seccion_anual.json').read_text(encoding='utf-8'))['anios'])
    ys |= {p.stem.split('_')[1] for p in (sitio / 'geo').glob('seccion_[0-9][0-9][0-9][0-9].json')}
    return sorted(int(y) for y in ys)


def prueba_casado(I, geo):
    """Casado de las secciones con mesas frente a un seccionado. Las secciones de municipios sin mesas (menos de 250 hab.) no cuentan como
    sin casar en el lado de la geometría: su valor sale de los ficheros 11 y 12."""
    d = set(I['secciones']); g = {c for c, _ in geo}
    peqm = {PROV + m for m in I['municipios_peq']}
    sg = {c for c in g - d if c[:5] not in peqm}
    return dict(datos=len(d), geo=len(g), casadas=len(d & g), solo_datos=sorted(d - g), solo_geo=sorted(sg), ratio=round(100 * len(d & g) / len(d | sg), 2))


# ---------------------------------------------------------------- proceso
def procesa(zipp, cid, sitio, secc=None, aportado=None):
    if not re.fullmatch(r'm\d{8}', cid):
        raise Parada(f'id {cid!r}: debe ser m + AAAAMMDD')
    fecha = f'{cid[1:5]}-{cid[5:7]}-{cid[7:9]}'; aamm = cid[3:7]
    zipn = Path(zipp).name
    sha = hashlib.sha256(Path(zipp).read_bytes()).hexdigest()
    ctl = {'convocatoria': cid, 'zip': zipn, 'sha256': sha}
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(zipp) as z:
        nombres = z.namelist()
        for n in nombres:
            if '/' in n or '\\' in n or n.startswith('.'):
                raise Parada(f'el ZIP trae una ruta inesperada: {n!r}')
        z.extractall(tmp)
        I = leer(tmp, aamm)
        # fecha de los ficheros: la más reciente de los ficheros de mesa (09 y 10)
        ff = max(datetime.date(*z.getinfo(f'{nn}04{aamm}.DAT').date_time[:3]) for nn in ('09', '10')).isoformat()
    if I['fecha02'] != fecha:
        raise Parada(f'el fichero 02 da la fecha {I["fecha02"]} y el id dice {fecha}')
    ctl['lectura'] = dict(mesas=len(I['mesas']), registros_10=I['n_registros_10'], secciones_con_mesas=len(I['secciones']), cera=len(I['cera']),
                          municipios_menos_250=len(I['municipios_peq']), anomalias=I['anomalias'], fecha_ficheros=ff)
    if I['anomalias']:
        raise Parada('anomalías de lectura: ' + '; '.join(I['anomalias'][:10]))
    C = I['candidaturas']; P = I['provincia_07']

    # seccionado
    Y = int(fecha[:4]); cargados = anios_cargados(sitio)
    # solo el seccionado del año de la elección o el del año siguiente (2019: 2019; 2023: 2024); otro año, solo a mano y declarado
    cand_y = [secc] if secc else [y for y in (Y, Y + 1) if y in cargados]
    if not cand_y:
        raise Parada(f'no está cargado el seccionado {Y} ni el {Y + 1} (cargados: {cargados}); cárgalo en geo/ antes, o elige otro con --seccionado, '
                     'que queda declarado en la procedencia')
    pruebas, elegido = {}, None
    for y in cand_y:
        geo = codigos(sitio, 'seccion', y)
        if geo is None:
            raise Parada(f'el seccionado {y} no está cargado en geo/')
        pruebas[y] = prueba_casado(I, geo)
        if not pruebas[y]['solo_datos'] and not pruebas[y]['solo_geo'] and elegido is None:
            elegido = y
            if not secc:
                break
    ctl['seccionados_probados'] = {str(y): {k: v for k, v in p.items()} for y, p in pruebas.items()}
    if elegido is None:
        raise Parada('ningún seccionado cargado casa al 100 %: ' + ', '.join(f'{y}: {p["ratio"]} % ({len(p["solo_datos"])} solo en datos, '
                                                                          f'{len(p["solo_geo"])} solo en geometría)' for y, p in pruebas.items()))
    secc = elegido
    geo = codigos(sitio, 'seccion', secc)
    gmun = dict(geo); porm = collections.defaultdict(list)
    for c, m in geo:
        porm[m].append(c)
    # mesas sin casar: mesas de secciones que no están en el seccionado elegido
    gset = set(gmun)
    ctl['mesas_sin_casar'] = sorted(f'{PROV}{m}{d}{s[:3]} mesa {x}' for (m, d, s, x) in I['mesas'] if m != '999' and PROV + m + d + s[:3] not in gset)

    def agr(r):
        v = collections.Counter()
        for c, n in r['votos'].items():
            v[C[c]['cab_prov']] += n
        return v

    def row(r):
        return dict(censo=r['censo_ine'], blancos=r['blancos'], nulos=r['nulos'], vcand=r['vcand'], votos=agr(r))

    S = {k: row(r) for k, r in I['secciones'].items()}
    sin_dato, peq_asig = {}, {}
    for m, r in I['municipios_peq'].items():
        mm = PROV + m; secs = porm.get(mm, [])
        if len(secs) == 1 and secs[0] not in S:
            S[secs[0]] = row(r); peq_asig[secs[0]] = mm
        else:
            for s in secs:
                sin_dato[s] = MOT_PEQ
    cera = None
    if I['cera']:
        cera = dict(censo=0, blancos=0, nulos=0, vcand=0, votos=collections.Counter())
        for r in I['cera'].values():
            cera['censo'] += r['censo_ine'] or r['censo_esc']
            for k in ('blancos', 'nulos', 'vcand'):
                cera[k] += r[k]
            cera['votos'] += agr(r)
    d, g = set(S), set(gmun)
    ctl['casado'] = dict(seccionado=secc, datos=len(d), geo=len(g), casadas=len(d & g), solo_datos=sorted(d - g), solo_geo=sorted(g - d - set(sin_dato)),
                         sin_dato=len(sin_dato), ratio=round(100 * len(d & g) / len(d | (g - set(sin_dato))), 2), pequenos_asignados=peq_asig)
    if ctl['casado']['solo_datos'] or ctl['casado']['solo_geo']:
        raise Parada(f'códigos sin casar con el seccionado {secc}: {ctl["casado"]["solo_datos"][:5]} {ctl["casado"]["solo_geo"][:5]}')

    # control provincial: secciones (+ pequeños) + CERA frente a 07/08
    tot = dict(censo=0, blancos=0, nulos=0, vcand=0, votos=collections.Counter())
    for r in S.values():
        for k in CAMPOS:
            tot[k] += r[k]
        tot['votos'] += r['votos']
    Pv = agr(P); dif = []
    for k, pk in (('censo', 'censo_ine'), ('blancos', 'blancos'), ('nulos', 'nulos'), ('vcand', 'vcand')):
        x = tot[k] + (cera[k] if cera else 0)
        if x != P[pk]:
            dif.append(f'{k}: secciones {tot[k]} + CERA {cera[k] if cera else 0} = {x} frente a 07 {P[pk]} (diferencia {x - P[pk]})')
    for k in sorted(set(Pv) | set(tot['votos'])):
        x = tot['votos'].get(k, 0) + (cera['votos'].get(k, 0) if cera else 0)
        if x != Pv.get(k, 0):
            dif.append(f'candidatura {k}: {x} frente a 08 {Pv.get(k, 0)}')
    ctl['provincia_mesas_frente_a_07'] = dict(diferencias=dif, oficial=P['oficial'])

    # control municipal: votantes y votos de las mesas frente al resultado municipal publicado (05/06; 11/12)
    mun = {}
    for kk, r in I['municipios_05'].items():
        m, di = kk.split('|')
        if di == '99':
            mun[PROV + m] = row(r)
    for m, r in I['municipios_peq'].items():
        mun[PROV + m] = row(r)
    sm = collections.defaultdict(lambda: dict(censo=0, blancos=0, nulos=0, vcand=0, votos=collections.Counter()))
    for k, r in S.items():
        x = sm[k[:5]]
        for f in CAMPOS:
            x[f] += r[f]
        x['votos'] += r['votos']
    dm, EXC = [], {}
    for m, r in mun.items():
        if m not in sm:
            continue
        dd = []
        vm = lambda z: z['blancos'] + z['nulos'] + z['vcand']
        if vm(sm[m]) != vm(r):
            dd.append(f'votantes: mesas {vm(sm[m])} frente a publicado {vm(r)}')
        for f in CAMPOS:
            if sm[m][f] != r[f]:
                dd.append(f'{f}: mesas {sm[m][f]} frente a publicado {r[f]}')
        for k in sorted(set(r['votos']) | set(sm[m]['votos'])):
            if sm[m]['votos'].get(k, 0) != r['votos'].get(k, 0):
                dd.append(f'candidatura {k}: mesas {sm[m]["votos"].get(k, 0)} frente a publicado {r["votos"].get(k, 0)}')
        if dd:
            EXC[m] = dd; dm += [f'{m} {x}' for x in dd]
    nom = {PROV + k.split('|')[0]: v['nombre'] for k, v in I['municipios_05'].items() if k.endswith('|99')}
    nom.update({PROV + m: v['nombre'] for m, v in I['municipios_peq'].items()})
    ctl['municipios_mesas_frente_a_publicado'] = dict(publicados=len(mun), con_secciones=len(sm), con_diferencias={m: {'nombre': nom.get(m), 'diferencias': x}
                                                                                                                for m, x in EXC.items()})

    # emisión: las secciones de los municipios cuyas mesas no suman su resultado publicado quedan sin dato
    for k in [k for k in S if k[:5] in EXC]:
        del S[k]; sin_dato[k] = MOT_EXC
    cands = sorted(Pv, key=lambda k: -Pv[k])
    cl = [{'id': f'c{k}', 'nombre': C[k]['nombre'], 'siglas': C[k]['siglas'], 'codigo_interior': k, 'familia': None} for k in cands]
    campos = ['censo', 'votantes', 'nulos', 'blancos', 'votos_candidaturas', 'validos'] + [f'v_c{k}' for k in cands]
    inco = []

    def fila(r, u=''):
        vv = [r['votos'].get(k, 0) for k in cands]; vot = r['blancos'] + r['nulos'] + r['vcand']
        if sum(vv) != r['vcand']:
            inco.append(f'{u}: votos a candidaturas {r["vcand"]} frente a suma de candidaturas {sum(vv)}')
        return [r['censo'], vot, r['nulos'], r['blancos'], sum(vv), vot - r['nulos']] + vv

    dis = collections.defaultdict(lambda: dict(censo=0, blancos=0, nulos=0, vcand=0, votos=collections.Counter()))
    for k, r in S.items():
        x = dis[k[:7]]
        for f in CAMPOS:
            x[f] += r[f]
        x['votos'] += r['votos']
    pv = dict(censo=P['censo_ine'] - (cera['censo'] if cera and P['censo_ine'] != tot['censo'] else 0), blancos=P['blancos'] - (cera['blancos'] if cera else 0),
              nulos=P['nulos'] - (cera['nulos'] if cera else 0), vcand=P['vcand'] - (cera['vcand'] if cera else 0),
              votos={k: Pv[k] - (cera['votos'].get(k, 0) if cera else 0) for k in Pv})
    smc = sum(r['censo'] for r in mun.values())
    nota_censo = None
    if pv['censo'] != smc:
        nota_censo = (f'Censo provincial sin CERA = suma de los censos municipales publicados ({smc}); el fichero 07 menos el CERA de mesas da '
                      f'{pv["censo"]} (diferencia {pv["censo"] - smc} sin explicación en la fuente)')
        pv['censo'] = smc
    corr = ['Municipales: candidaturas agrupadas por su cabecera de acumulación provincial (fichero 03, posiciones 215-220), como el total provincial del Interior']
    if nota_censo:
        corr.append(nota_censo)
    if secc not in (Y, Y + 1):
        corr.append(f'Seccionado {secc} elegido a mano: no estaba cargado el del año de la elección ni el del siguiente; casado {str(ctl["casado"]["ratio"]).replace(".", ",")} % de códigos, '
                    'sin comprobar que los contornos sean los del día de la elección')
    if peq_asig:
        corr.append(f'Municipios de menos de 250 habitantes con una sola sección: la sección toma el total municipal de los ficheros 11/12 ({len(peq_asig)} secciones)')
    D = {'esquema': 1.2,
         'convocatoria': {'id': cid, 'tipo': 'municipales', 'camara': 'Ayuntamientos', 'fecha': fecha,
                          'resultado': {'estado': 'definitiva' if P['oficial'] == 'S' else 'provisional',
                                        'fuente': f'Ministerio del Interior, resultados por mesa, {zipn} (campo «Datos oficiales» = {P["oficial"]}; fecha de los ficheros en el ZIP)',
                                        'fecha': ff}},
         'procedencia': {'fuente': 'Ministerio del Interior, Área de descargas de infoelectoral: resultados por mesa', 'ficheros': [zipn], 'sha256': sha,
                         'aportado': aportado, 'correcciones': corr, 'censo': 'censo del INE por mesa (fichero 09, posiciones 24-30)',
                         'niveles': 'sección = suma de mesas; distrito = suma de secciones; municipio = fichero 05/06 (11/12 en menores de 250 hab.); provincia = fichero 07/08 menos CERA',
                         'cera': 'excluido de todas las unidades territoriales; su total va en «cera»' if cera else 'sin CERA en el fichero de mesas',
                         'casado': {'seccionado': secc, 'ratio': ctl['casado']['ratio']}, 'script': SCRIPT},
         'candidaturas': cl, 'campos': campos,
         'valores': {'provincia': {PROV: fila(pv, PROV)}, 'municipio': {m: fila(r, m) for m, r in mun.items()}},
         'origen': {'provincia': 'fuente', 'municipio': 'fuente'}}
    D['valores']['distrito'] = {k: fila(r, k) for k, r in dis.items()}
    D['valores']['seccion'] = {k: fila(r, k) for k, r in S.items()}
    D['origen'].update(distrito='suma de secciones', seccion='suma de mesas')
    ctl['incoherencias_internas'] = inco
    if sin_dato:
        D['sin_dato'] = {'seccion': sin_dato}
        dsd = {k[:7] for k in sin_dato} - set(D['valores']['distrito'])
        if dsd:
            D['sin_dato']['distrito'] = {k: 'todas sus secciones están sin dato: ' + sin_dato[next(x for x in sin_dato if x[:7] == k)] for k in sorted(dsd)}
    if cera:
        D['cera'] = {PROV: fila(cera)}

    # integración en la página: familias, agregados propios, controles de suma y de casado del distrito
    UJ = json.loads((sitio / 'datos/unidades.json').read_text(encoding='utf-8'))
    munU = {c: x for c, x in UJ['unidades'].items() if x['l'] == 'municipio'}
    NIV = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
    PROP = [l for l, n in NIV.items() if n.get('origen', {}).get('elec') == 'propio']
    V, n = D['valores'], len(D['campos'])
    for x in D['candidaturas']:
        s = (x.get('siglas') or '').upper().strip()
        x['familia'] = SIG.get(s) or ('up' if NOMUP.match(x['nombre'].upper()) else None)
    fams = [x['familia'] for x in D['candidaturas'] if x['familia']]
    if len(fams) != len(set(fams)):
        raise Parada('dos candidaturas caen en la misma familia: ' + ', '.join(sorted(f for f in set(fams) if fams.count(f) > 1)))
    smv = lambda dd: [sum(v[i] for v in dd.values()) for i in range(n)]
    prov = V['provincia'][PROV]
    if smv(V['municipio']) != prov:
        raise Parada('provincia != suma de municipios: ' + str([(D['campos'][i], prov[i], smv(V['municipio'])[i]) for i in range(n) if prov[i] != smv(V['municipio'])[i]]))
    if set(V['municipio']) != set(munU):
        raise Parada(f'municipios distintos de los de la página: {sorted(set(V["municipio"]) ^ set(munU))}')
    SD = D.setdefault('sin_dato', {})
    sds = set(SD.get('seccion', {}))
    bad = [m for m in V['municipio'] if not any(c[:5] == m for c in sds) and
           [sum(v[i] for c, v in V['seccion'].items() if c[:5] == m) for i in range(n)] != V['municipio'][m]]
    if bad:
        raise Parada(f'municipio distinto de la suma de sus secciones: {bad}')
    for c in sorted(sds):
        d7 = c[:7]
        if d7 not in V['distrito'] and d7 not in SD.get('distrito', {}):
            SD.setdefault('distrito', {})[d7] = 'sus secciones no tienen valor: ' + SD['seccion'][c]
    badd = [dd for dd in V['distrito'] if [sum(v[i] for c, v in V['seccion'].items() if c[:7] == dd) for i in range(n)] != V['distrito'][dd]]
    if badd:
        raise Parada(f'distrito distinto de la suma de sus secciones: {badd}')
    cas_ctl = {}
    for lv in ('seccion', 'distrito'):
        gg = {c for c, _ in (codigos(sitio, lv, secc) or [])}; dd = set(V[lv]) | set(SD.get(lv, {}))
        cas_ctl[lv] = dict(datos_y_sin_dato=len(dd), geo=len(gg), solo_datos=sorted(dd - gg), solo_geo=sorted(gg - dd), con_valor_y_sin_dato=sorted(set(V[lv]) & set(SD.get(lv, {}))))
        if dd != gg or set(V[lv]) & set(SD.get(lv, {})):
            raise Parada(f'{lv}: no casa con el seccionado {secc}: {cas_ctl[lv]}')
    ctl['casado_final'] = cas_ctl
    for l in PROP:
        k = NIV[l]['clave']; A = {}
        for c, x in munU.items():
            tt = A.setdefault(x[k], [0] * n)
            for i, v in enumerate(V['municipio'][c]):
                tt[i] += v
        if smv(A) != prov:
            raise Parada(f'el nivel {l} no suma la provincia')
        V[l] = dict(sorted(A.items())); D['origen'][l] = 'suma de municipios (agregado propio)'
    ctl['resumen'] = {'censo': prov[0], 'votantes': prov[1], 'participacion': round(100 * prov[1] / prov[0], 2), 'seccionado': secc,
                      'secciones': len(V['seccion']), 'sin_dato': {k: len(v) for k, v in SD.items()}, 'familias': sorted(set(fams)),
                      'candidaturas': len(cl), 'municipios_sin_valor_por_seccion': {m: nom.get(m) for m in EXC}}
    return D, ctl, {m: nom.get(m) for m in EXC}


# ---------------------------------------------------------------- alta en el manifiesto
def lista_es(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' y ' + xs[-1]


def nombre_mun(n):
    # el Interior escribe algunos nombres en mayúsculas o con el artículo pospuesto («Ejido, El»)
    m = re.fullmatch(r'(.*), (El|La|Los|Las)', n.strip())
    return f'{m.group(2)} {m.group(1)}' if m else n.strip()


def registra(sitio, D, exc, aportado, nombres_pagina):
    M = json.loads((sitio / 'datos/manifiesto.json').read_text(encoding='utf-8'))
    EL = M['fuentes']['elec']; cid = D['convocatoria']['id']; f = D['convocatoria']['fecha']; y = D['procedencia']['casado']['seccionado']
    zz = D['convocatoria']['resultado']['fuente']
    nsec = len(D['valores']['seccion']); nsd = len(D.get('sin_dato', {}).get('seccion', {}))
    ent = {'id': cid, 'tipo': 'municipales', 'fecha': f, 'fichero': f'datos/elec/{cid}.json', 'fuente_fichero': 'Ministerio del Interior, ' + zz.split(', ', 1)[1],
           'aportado': aportado, 'seccionado': y,
           'casado_txt': f'{nsec} secciones con valor' + (f' y {nsd} sin valor, de las del seccionado' if nsd else ' de las del seccionado; casado 100 %')}
    old = [i for i, c in enumerate(EL['convocatorias']) if c['id'] == cid]
    if old:
        EL['convocatorias'][old[0]] = ent
    else:
        EL['convocatorias'].append(ent)
    M['periodos'][cid] = {'fecha': f, 'corta': f'Municipales {f[:4]}', 'larga': f'las elecciones municipales del {fl(f)}'}
    for lv in ('seccion', 'distrito'):
        EL['casado'][lv][cid] = {'seccionado': y, 'fichero': f'geo/{lv}_{y}.json', 'ratio': D['procedencia']['casado']['ratio']}
    for fa in EL['familias']:
        fa['nombres'] = [x for x in fa['nombres'] if x['conv'] != cid]; fa['estados'].pop(cid, None)
        cs = [x for x in D['candidaturas'] if x['familia'] == fa['id']]
        if cs:
            fa['nombres'].append({'conv': cid, 'nombre': cs[0]['nombre']})
        elif fa['id'] in ('pp', 'psoe', 'vox', 'cs'):
            fa['estados'][cid] = {'estado': 'no_concurrio', 'nota': NC}
        else:
            fa['estados'][cid] = {'estado': 'sin_equivalencia', 'nota': SE}
    otras = [c for c in M['periodos'] if c[0] == 'm' and c[1:5] == cid[1:5] and c != cid]
    if otras:
        M['periodos'][cid]['corta'] = f'Municipales {AB[int(f[5:7]) - 1]} {f[:4]}'
    TO = ['generales', 'senado', 'autonomicas', 'municipales', 'europeas']
    EL['convocatorias'].sort(key=lambda c: (TO.index(c['tipo']), c['fecha']))
    ORD = [c['id'] for c in EL['convocatorias']]
    for lv in ('seccion', 'distrito'):
        EL['casado'][lv] = {k: EL['casado'][lv][k] for k in ORD}
    # periodos: primero las convocatorias por fecha; después los demás periodos del manifiesto, en el orden en que estaban
    pos = {k: i for i, k in enumerate(M['periodos'])}
    M['periodos'] = dict(sorted(M['periodos'].items(), key=lambda kv: (0, kv[1]['fecha'], 0) if kv[0] in ORD else (1, '', pos[kv[0]])))
    for fa in EL['familias']:
        fa['nombres'].sort(key=lambda x: ORD.index(x['conv'])); fa['estados'] = {k: fa['estados'][k] for k in ORD if k in fa['estados']}
    for k, Fi in M['ficheros'].items():
        if Fi.get('virtual') == 'elec':
            Fi['periodos'] = [{'id': c} for c in ORD]
    # notas: la general de municipales (si falta) y la de esta convocatoria si hay municipios sin valor por sección
    if NOTA_GENERAL not in EL['notas']:
        EL['notas'].append(NOTA_GENERAL)
    pre = f'Municipales de {f[:4]}:'
    nota = None
    if exc:
        nm = [nombres_pagina.get(m) or nombre_mun(exc[m]) for m in sorted(exc)]
        cuantos = {1: 'el municipio sí tiene valor', 2: 'los dos municipios sí tienen valor'}.get(len(nm), f'los {len(nm)} municipios sí tienen valor')
        nota = (f'{pre} las secciones de {lista_es(nm)} y sus distritos figuran sin valor porque las mesas del Interior no suman el resultado municipal '
                f'publicado; {cuantos}.')
    idx = [i for i, x in enumerate(EL['notas']) if x.startswith(pre)]
    if nota and idx:
        EL['notas'][idx[0]] = nota
    elif nota:
        EL['notas'].append(nota)
    elif idx:
        del EL['notas'][idx[0]]
    return M


# ---------------------------------------------------------------- comparación
def compara(nuevo, viejo):
    """Diferencias entre dos ficheros de convocatoria, campo a campo; procedencia.script no cuenta (la versión publicada es anterior al script)."""
    a = json.loads(json.dumps(nuevo)); b = json.loads(json.dumps(viejo))
    a.get('procedencia', {}).pop('script', None); b.get('procedencia', {}).pop('script', None)
    out = []

    def rec(x, y, p):
        if type(x) != type(y):
            out.append(f'{p}: tipo {type(x).__name__} frente a {type(y).__name__}'); return
        if isinstance(x, dict):
            if list(x) != list(y):
                if set(x) != set(y):
                    out.append(f'{p}: claves solo en nuevo {sorted(set(x) - set(y))[:5]}, solo en publicado {sorted(set(y) - set(x))[:5]}')
                else:
                    out.append(f'{p}: mismo contenido de claves en otro orden')
            for k in x:
                if k in y:
                    rec(x[k], y[k], f'{p}.{k}')
        elif isinstance(x, list):
            if len(x) != len(y):
                out.append(f'{p}: longitud {len(x)} frente a {len(y)}')
            for i, (u, v) in enumerate(zip(x, y)):
                rec(u, v, f'{p}[{i}]')
        elif x != y:
            out.append(f'{p}: {x!r} frente a {y!r}')
    rec(a, b, '')
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--zip', required=True); ap.add_argument('--id', required=True)
    ap.add_argument('--sitio', default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument('--seccionado', type=int); ap.add_argument('--aportado', default=datetime.date.today().isoformat())
    ap.add_argument('--escribir', action='store_true'); ap.add_argument('--registrar', action='store_true')
    ap.add_argument('--compara'); ap.add_argument('--informe')
    a = ap.parse_args()
    sitio = Path(a.sitio)
    try:
        D, ctl, exc = procesa(a.zip, a.id, sitio, a.seccionado, a.aportado)
    except Parada as e:
        print(f'PARADA: {e}', file=sys.stderr); sys.exit(2)
    texto = json.dumps(D, ensure_ascii=False, separators=(',', ':'))
    if a.compara:
        V = json.loads(Path(a.compara).read_text(encoding='utf-8'))
        dif = compara(D, V)
        sinscript = json.loads(texto); sinscript['procedencia'].pop('script', None)
        igual_bytes = json.dumps(sinscript, ensure_ascii=False, separators=(',', ':')) == Path(a.compara).read_text(encoding='utf-8')
        ctl['comparacion'] = {'fichero': a.compara, 'diferencias': len(dif), 'detalle': dif[:50], 'identico_en_bytes_sin_procedencia_script': igual_bytes}
    if a.registrar:
        UJ = json.loads((sitio / 'datos/unidades.json').read_text(encoding='utf-8'))
        nombres = {c: x.get('n') for c, x in UJ['unidades'].items() if x['l'] == 'municipio'}
        M = registra(sitio, D, exc, a.aportado, nombres)
    if a.escribir or a.registrar:
        (sitio / 'datos/elec').mkdir(exist_ok=True)
        (sitio / f'datos/elec/{a.id}.json').write_text(texto, encoding='utf-8')
        ctl['escrito'] = f'datos/elec/{a.id}.json'
    if a.registrar:
        (sitio / 'datos/manifiesto.json').write_text(json.dumps(M, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        ctl['registrado'] = 'datos/manifiesto.json'
    inf = Path(a.informe or f'{a.id}_controles.json')
    inf.write_text(json.dumps(ctl, ensure_ascii=False, indent=1), encoding='utf-8')
    r = ctl['resumen']
    print(f"{a.id}: seccionado {r['seccionado']}, {r['secciones']} secciones con valor, sin dato {r['sin_dato']}, censo {r['censo']}, votantes {r['votantes']} "
          f"({r['participacion']} %), {r['candidaturas']} candidaturas, familias {r['familias']}")
    print(f"  mesas {ctl['lectura']['mesas']}, mesas sin casar {len(ctl['mesas_sin_casar'])}, municipios cuyas mesas no suman lo publicado: "
          f"{r['municipios_sin_valor_por_seccion'] or 'ninguno'}; provincia mesas frente a 07: {ctl['provincia_mesas_frente_a_07']['diferencias'] or 'sin diferencias'}")
    if a.compara:
        c = ctl['comparacion']
        print(f"  comparación con {a.compara}: {c['diferencias']} diferencias; idéntico en bytes salvo procedencia.script: {c['identico_en_bytes_sin_procedencia_script']}")
        for x in c['detalle'][:20]:
            print('   ', x)
    print(f'  informe: {inf}')


if __name__ == '__main__':
    main()
