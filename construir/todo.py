#!/usr/bin/env python3
"""Cadena reproducible de datos/ desde las tablas de origen.

Fase 1: Atlas de distribución de renta de los hogares (ADRH) del INE. Fase 2: Censo Anual de Población, bloque de
población. Fase 3: los demás bloques del Censo Anual por secciones, el perfil demográfico, las densidades, el
Índice de Precios de Vivienda en Alquiler (IPVA), el índice propio de nivel y trayectoria, el alquiler de vivienda de
la base de datos SERPAVI del Ministerio de Vivienda y Agenda Urbana, las viviendas turísticas del INE y el Padrón continuo.
Fase 5: los indicadores por secciones de EPABRA y la nacionalidad por país de SIMA, del IECA (la fase 4 es ambitos.py).

Uso:
  python3 construir/todo.py --crudos <carpeta> [--descargar] [--salida <carpeta>] [--esperadas <json>] [--ieca <años>]

  --crudos      carpeta con las tablas del INE en JSON (<id>.json), la base SERPAVI (serpavi.xlsx), un libro por edición
                de viviendas turísticas (vt_MAY2026.xlsx…) y un fichero por año del IECA (ieca_epabra_2025.json…); la lista
                está en piezas(). Allí se guarda registro.json con la URL, la fecha, los bytes y la huella sha256 de cada
                fichero (no va al repositorio).
  --descargar   descarga las que falten (con --forzar, todas): las tablas, de www.ine.es/jaxiT3/files/t/es/json/<id>.json;
                la base SERPAVI, del enlace de la página del Ministerio; las ediciones de viviendas turísticas, las que
                enlace la página del INE; las consultas del IECA, de su índice por años.
  --salida      carpeta donde se escriben datos/ generados y el informe (por omisión, ./salida_construir).
  --esperadas   informe de diferencias ya presentadas: la orden termina con error solo si
                aparece una diferencia que no está en él. Sin este argumento, cualquier diferencia es error.
  --ieca        años ya cargados del IECA que hay que rehacer además del último, separados por comas: los que la vigilancia
                haya visto revisados.

Insumos territoriales, leídos del repositorio y no de las tablas: datos/unidades.json,
datos/manifiesto.json (casado año-seccionado), geo/seccion_anual.json, geo/distrito_anual.json, geo/seccion_2026.json,
construir/insumos/ (asignaciones de P06 y P07, superficies por seccionado y secciones comparables con 2016).
Los recuentos del Padrón continuo, una serie terminada en 2022, están en construir/insumos/padron.json y no se descargan.

Años: los que ya están casados en el manifiesto y los que entran solos con las condiciones de altas.py. Las ediciones de
viviendas turísticas, con las de turisticas.py. Los años del IECA, con las de ieca.py.

El índice de precios del alquiler, la base SERPAVI, las viviendas turísticas, EPABRA y SIMA van aparte: si una no se puede
descargar o ha cambiado de estructura, sus ficheros se quedan como están, se dice en pendientes.md y el resto sigue.

No toca datos/ del repositorio: escribe en --salida y compara con datos/ valor a valor y estado a estado.

Códigos de salida: 0 sin diferencias; 1 con diferencias; 3 la cadena no ha podido terminar (falta una tabla, el INE ha
cambiado una etiqueta o una estructura…), con el motivo en <salida>/fallo.txt; 4 sin diferencias, pero con algo pendiente:
un año o una edición que no puede entrar solo, o una fuente que no se ha podido rehacer. Con cualquier código,
<salida>/pendientes.md dice qué falta en cada caso. Con --esperadas, una fuente sin rehacer es un error (código 1): sus
ficheros no se han comprobado.
"""
import argparse
import datetime
import json
import os
import sys
import traceback

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
import adrh  # noqa: E402
import agregados as ag  # noqa: E402
import altas  # noqa: E402
import censo  # noqa: E402
import censo_seccion  # noqa: E402
import compara  # noqa: E402
import densidad  # noqa: E402
import derivados  # noqa: E402
import escritura  # noqa: E402
import grupos  # noqa: E402
import ieca  # noqa: E402
import ine  # noqa: E402
import ipva  # noqa: E402
import manifiesto  # noqa: E402
import padron  # noqa: E402
import serpavi  # noqa: E402
import trayectoria  # noqa: E402
import turisticas  # noqa: E402

# Zona ERACIS: todos los indicadores agregables del ADRH llegan a ella con las mismas reglas que el barrio
# (fase 2 del plan del 21-12-2026, G1). Un derivado solo llega a ERACIS si llega a barrio.

# Tablas que cubren la serie completa de cada fuente: un año nuevo solo entra si lo traen todas.
SERIE = {'adrh': adrh.TABLAS + list(adrh.TABLAS_PROVINCIA.values()), 'censo': censo.TABLAS + ['66474', '66475', '69108']}
# Tablas del INE de cada fuente. Si falla una fuente que no está en APARTE, la cadena se para.
TABLAS = {'adrh': SERIE['adrh'], 'censo': censo.TABLAS + list(censo_seccion.TABLAS), 'ipva': [t for t, _ in ipva.TABLAS.values()],
          'vt': turisticas.TABLAS}
APARTE = ('ipva', 'alq', 'vt', 'epabra', 'sima')

FUERA = {
    'vnp, vprop, valq, votr': 'Censo 2021 de viviendas: consulta a medida, sin tabla descargable; no cambia',
    'ficha, extremos, zona': 'compendios de datos/: los rehace construir/compendios.py, que actualiza.py ejecuta siempre',
}


class Fallo(Exception):
    """La cadena no puede seguir por una causa conocida: el texto es para el responsable."""


def _publicado(k):
    with open(os.path.join(RAIZ, 'datos', f'{k}.json'), encoding='utf-8') as f:
        return json.load(f)


def _procedencia_publicada(k):
    return _publicado(k)['procedencia']


def piezas(crudos, descargar, pedidos):
    """Ficheros de origen de la cadena: ({clave del registro: (fuente, fichero, enlace, nombre, descarga)},
    {fuente del IECA: {año: consultas}} que se rehacen, [avisos]). pedidos: años del IECA que se quieren rehacer."""
    P = {t: (fuente, f'{t}.json', ine.URL.format(id=t), f'la tabla {t} del INE', lambda t=t: ine.descargar(t, crudos))
         for fuente, tt in TABLAS.items() for t in tt}
    enlace = _procedencia_publicada('alqc_n').get('fichero_origen')
    P['serpavi'] = ('alq', serpavi.LIBRO, serpavi.PAGINA, 'la base SERPAVI del Ministerio de Vivienda', lambda: serpavi.descargar(crudos, enlace))
    ediciones, aviso = turisticas.ediciones(crudos, turisticas.publicadas(_procedencia_publicada('vtn')), descargar)
    for p in ediciones:
        P[p] = ('vt', turisticas.libro(p), turisticas.URL.format(turisticas.edicion(p)),
                f'la edición de {turisticas.nombres(p)["larga"]} de viviendas turísticas del INE', lambda p=p: turisticas.descargar(p, crudos))
    avisos, anios_ieca = [aviso], {}
    for fuente, k in ieca.TESTIGO.items():
        anios_ieca[fuente], aviso = ieca.anios(fuente, crudos, _procedencia_publicada(k), descargar, pedidos)
        avisos.append(aviso)
        for y, consultas in anios_ieca[fuente].items():
            P[f'{fuente} {y}'] = (fuente, ieca.fichero(fuente, y), ieca.INDICE.format(ieca.NODO[fuente]), f'el año {y} de {compara.NOMBRE[fuente]}',
                                  lambda f=fuente, y=y, c=consultas: ieca.descargar(f, y, c, crudos))
    return P, anios_ieca, [a for a in avisos if a]


def registro_de(crudos, P, descargar, forzar):
    """({clave: entrada del registro de la descarga}, {fuente de APARTE que no se ha podido completar: motivo})."""
    ruta = os.path.join(crudos, 'registro.json')
    reg = json.load(open(ruta, encoding='utf-8')) if os.path.exists(ruta) else {}
    faltan = {}
    for t, (fuente, fichero, url, nombre, baja) in P.items():
        f, motivo = os.path.join(crudos, fichero), None
        if descargar and (forzar or not os.path.exists(f)):
            print(f'descarga {t}', flush=True)
            try:
                reg[t] = baja()
            except Exception as e:  # noqa: BLE001
                motivo = f'no se pudo descargar {nombre} ({url}): {type(e).__name__}: {e}'
        elif not os.path.exists(f):
            motivo = f'falta {f}: {nombre} ({url}); use --descargar o apórtela'
        if motivo and fuente not in APARTE:
            raise Fallo(motivo)
        if motivo:
            faltan.setdefault(fuente, motivo)
            continue
        h = ine.sha256(f)
        if t not in reg or reg[t].get('sha256') != h:
            mt = datetime.datetime.fromtimestamp(os.path.getmtime(f), datetime.timezone.utc)
            reg[t] = {'tabla': t, 'url': url, 'fecha': mt.strftime('%Y-%m-%dT%H:%M:%SZ'),
                      'fecha_origen': 'fecha de modificación del fichero', 'bytes': os.path.getsize(f), 'sha256': h}
    with open(ruta, 'w', encoding='utf-8') as fo:
        json.dump(reg, fo, ensure_ascii=False, indent=1)
    return reg, faltan


def construye_adrh(T, crudos, registro, G):
    """Documentos del ADRH: niveles del INE, agregados propios y derivados. G: grupos.Grupos, para los pesos por sexo. Devuelve
    (documentos, avisos de unidad)."""
    anios = sorted(T.casado)
    S = {t: ine.leer(os.path.join(crudos, f'{t}.json')) for t in adrh.TABLAS}
    S.update({t: ine.leer(os.path.join(crudos, f'{t}.json'), solo_provincia=adrh.PROVINCIA)
              for t in adrh.TABLAS_PROVINCIA.values()})
    codigos = lambda n: {f['properties']['c'] for f in json.load(open(os.path.join(RAIZ, 'geo', n), encoding='utf-8'))['features']}
    dib = {'seccion': codigos('seccion_2026.json'), 'distrito': codigos('distrito_2026.json'), 'municipio': codigos('municipio_lim2026.json')}
    V, avisos = adrh.niveles_ine(S, anios, dib)
    P = ag.Ponderador(V, G, anios)
    docs, cobs = {}, {}
    for k, sp in adrh.catalogo(anios).items():
        an = sp['anios']
        vals = dict(V[k])
        espec = adrh.especificacion_agregado(k)
        if espec:
            niv = [nv for nv in ag.PROPIOS if not (nv == 'provincia' and 'provincia' in vals)]
            o, cob = ag.agrega(T, V[k], an, espec[0], espec[1], P, anios, niv, k)
            vals.update(o)
            cobs[k] = cob
        prov = adrh.TABLAS_PROVINCIA.get(sp['tabla']) if 'provincia' in V[k] else None
        d = {'procedencia': escritura.procedencia(k, sp, list(vals), an, registro, espec, prov), 'anios': an, 'valores': vals}
        if espec:
            d['cobertura_agregado'] = cobs[k]
        if k in avisos:
            d['procedencia']['aviso_unidad'] = avisos[k]
        docs[k] = d
    # derivados
    UJ = json.load(open(os.path.join(RAIZ, 'datos', 'unidades.json'), encoding='utf-8'))
    ac = docs['n60x']['anios']
    brecha = lambda a, b, grupos: {**derivados.brechas(docs[a]['valores'], docs[b]['valores'], ac),
                                   **derivados.brechas_propias(docs[a]['valores'], docs[b]['valores'], ag.PROPIOS, grupos)}
    der = {
        'rrh': ('30842', derivados.rrh(docs['rnh']['valores'], anios, UJ), anios,
                'Renta neta media por hogar de la unidad entre la de su municipio, por 100.'),
        'bpn': ('30849', brecha('n60x', 'n60e', ('la población extranjera', 'la población española')), ac,
                'Porcentaje bajo el 60 % de la mediana de n60x menos el de n60e, en puntos; en los ámbitos propios, '
                'diferencia de los dos agregados propios, con las mismas reglas de cotas.'),
        'bps': ('30848', brecha('xr60Ma1864', 'xr60Ha1864', ('las mujeres de 18 a 64 años', 'los hombres de 18 a 64 años')), ac,
                'Porcentaje bajo el 60 % de la mediana de xr60Ma1864 menos el de xr60Ha1864, en puntos; en los ámbitos propios, '
                'diferencia de los dos agregados propios, con las mismas reglas de cotas.'),
    }
    for k, (t, vals, an, txt) in der.items():
        if 'barrio' not in vals:
            vals.pop('eracis', None)
        sp = {'tabla': t, 'filtro': {'derivado': k}, 'unidad': 'índice' if k == 'rrh' else 'puntos porcentuales'}
        docs[k] = {'procedencia': escritura.procedencia(k, sp, list(vals), an, registro, derivado=txt), 'anios': an, 'valores': vals}
    return docs, avisos


def anota_origen(d, registro, tablas=None):
    """Consulta, fichero de origen y huellas de las tablas del documento, desde el registro de la descarga."""
    ts = tablas or d['procedencia']['tabla'].split(', ')
    d['procedencia'].update({'consulta': max((registro[t].get('fecha') or '')[:10] for t in ts) or None,
                             'fichero_origen': registro[ts[0]]['url'] if len(ts) == 1 else [registro[t]['url'] for t in ts],
                             'sha256_crudos': {t: registro[t]['sha256'] for t in ts}})
    return d


def construye_aparte(crudos, registro, faltan, man, TC, cpob, perfil, G, anios_ieca):
    """Las fuentes de APARTE, cada una por su lado. faltan: las que no se han podido descargar, con su motivo.
    Devuelve (documentos, controles para datos/comprobaciones.json, {fuente: {año nuevo: unión}}, pendientes,
    {fuente del IECA: {año rehecho: consultas}})."""
    ins, controles, nuevas, pendientes, hechas = os.path.join(AQUI, 'insumos'), {}, {}, [], {}

    def de_ipva():
        return {k: anota_origen(d, registro) for k, d in ipva.construye(RAIZ, crudos).items()}

    def de_alq():
        dd, controles['alquiler_serpavi'] = serpavi.construye(RAIZ, ins, crudos)
        return {k: anota_origen(d, registro, ['serpavi']) for k, d in dd.items()}

    def de_vt():
        publicadas = turisticas.publicadas(_procedencia_publicada('vtn'))
        dd, controles['viv_turistica'], sin_entrar = turisticas.construye(RAIZ, ins, crudos, publicadas, {sd: x for sd, x in altas.dibujados(RAIZ).items() if isinstance(sd, int)}, cpob)
        pendientes.extend(sin_entrar)
        for d in dd.values():
            anota_origen(d, registro, [t for t in d['procedencia']['tabla'].split(', ') if t in turisticas.TABLAS] + compara.periodos(d))
        return dd

    def de_ieca(fuente):
        rehacer, casado = sorted(anios_ieca[fuente]), altas.casados(man, fuente)
        dd, uniones, sin_entrar, control = (
            ieca.construye_epabra(RAIZ, crudos, rehacer, casado, altas.dibujados(RAIZ), grupos.EnContorno(G, ins)) if fuente == 'epabra'
            else ieca.construye_sima(RAIZ, crudos, rehacer, casado, TC, cpob, perfil))
        for d in dd.values():
            d['procedencia']['consulta'] = max(registro[f'{fuente} {y}']['fecha'] for y in rehacer)[:10]
        hechas[fuente] = {y: ieca.consultas_de(crudos, fuente, y) for y in rehacer if str(y) in control}
        # los años que no se rehacen conservan su control
        controles[fuente] = dict(sorted({**_publicado('comprobaciones').get(fuente, {}), **control}.items()))
        if uniones:
            nuevas[fuente] = uniones
        pendientes.extend(sin_entrar)
        return dd

    docs = {}
    for fuente, hace in (('ipva', de_ipva), ('alq', de_alq), ('vt', de_vt), ('epabra', lambda: de_ieca('epabra')),
                         ('sima', lambda: de_ieca('sima'))):
        motivo = faltan.get(fuente)
        if not motivo:
            try:
                docs.update(hace())
            except (ValueError, KeyError, OSError) as e:
                motivo = f'sus ficheros de origen no son como se esperaba: {type(e).__name__}: {e}'
        if motivo:
            pendientes.append({'fuente': fuente, 'anio': None, 'motivo': motivo})
    return docs, controles, nuevas, pendientes, hechas


def construye(crudos, registro, faltan, man, anios_ieca):
    """Todos los documentos de la cadena. man: manifiesto con las altas ya registradas.
    Devuelve (documentos, perfil, sensibilidad del índice de trayectoria, avisos de unidad, controles, altas del IECA, pendientes,
    años del IECA rehechos con sus consultas)."""
    ins = os.path.join(AQUI, 'insumos')
    TA = ag.Territorio(RAIZ, ins, altas.casados(man, 'adrh'))
    TC = ag.Territorio(RAIZ, ins, altas.casados(man, 'censo'))
    propios = censo.construye(TC, crudos, ag.PROPIOS)
    propios.update(censo_seccion.construye(TC, crudos, propios['cpob']))
    pub = _publicado('perfil')
    anios, u, extranjeros = censo_seccion.perfil(TC, crudos, pub['nacionalidades'])
    perfil = {'procedencia': {'fuente': pub['procedencia']['fuente'], 'tabla': '69109, 66475, 69107', 'anios': anios},
              'grupos': pub['grupos'], 'nacionalidades': pub['nacionalidades'], 'u': u}
    G = grupos.Grupos(grupos.lee_insumo(ins), perfil, _publicado('perfil_padron'), extranjeros)
    docs, avisos = construye_adrh(TA, crudos, registro, grupos.EnCodigo(G, ins))
    for k, d in propios.items():
        docs[k] = anota_origen(d, registro)
    aparte, controles, nuevas, pendientes, hechas = construye_aparte(crudos, registro, faltan, man, TC, docs['cpob'], perfil, G, anios_ieca)
    docs.update(aparte)
    S = densidad.Superficies(RAIZ, ins)
    docs['den'] = densidad.construye(S, docs['pob'], TA.casado, 'adrh')
    docs['cden'] = densidad.construye(S, docs['cpob'], TC.casado, 'censo')
    del_padron, controles['padron'] = padron.construye(RAIZ, ins, docs)
    docs.update(del_padron)
    unidades = {'seccion': TA.SEC, 'distrito': {s[:7] for s in TA.SEC}, 'municipio': TA.MUN, **{nv: TA.unidades(nv) for nv in ag.PROPIOS}}
    tray, sensibilidad = trayectoria.construye(ins, {'ides': docs.get('ides') or _publicado('ides'),
                                                     **{k: docs[k] for k in ('rnp', 'r60', 'pob')}}, unidades)
    docs.update(tray)
    return docs, anota_origen(perfil, registro), sensibilidad, avisos, controles, nuevas, pendientes, hechas


def escribe_salida(carpeta, docs, perfil, man):
    """Escribe los documentos como en datos/: sueltos o en el paquete que declara el manifiesto."""
    os.makedirs(carpeta, exist_ok=True)
    for f in os.listdir(carpeta):  # la carpeta es solo de la cadena: se vacía de una ejecución anterior
        if f.endswith('.json'):
            os.remove(os.path.join(carpeta, f))
    cat, paquetes = adrh.catalogo(), {}
    for k, d in docs.items():
        pq = cat.get(k, {}).get('paquete') or padron.PAQUETE.get(k) or man['ficheros'].get(k, {}).get('paquete')
        if pq:
            paquetes.setdefault(pq, {})[k] = d
        else:
            escritura.escribe(os.path.join(carpeta, f'{k}.json'), d)
    for pq, dd in paquetes.items():
        escritura.escribe(os.path.join(carpeta, f'{pq}.json'),
                          escritura.paquete(pq, dd, sorted({t for d in dd.values() for t in d['procedencia']['tabla'].split(', ')})))
    escritura.escribe(os.path.join(carpeta, 'perfil.json'), perfil)


def ejecuta(a):
    man = json.load(open(os.path.join(RAIZ, 'datos', 'manifiesto.json'), encoding='utf-8'))
    os.makedirs(a.crudos, exist_ok=True)
    P, anios_ieca, avisos_descarga = piezas(a.crudos, a.descargar, a.ieca)
    reg, faltan = registro_de(a.crudos, P, a.descargar, a.forzar)
    nuevas, pendientes = altas.decide(RAIZ, a.crudos, man, SERIE)
    base = json.loads(json.dumps(man))
    altas.registra(man, nuevas)
    docs, perfil, sensibilidad, avisos, controles, nuevas_ieca, sin_entrar, hechas = construye(a.crudos, reg, faltan, man, anios_ieca)
    nuevas.update(nuevas_ieca)
    pendientes += sin_entrar
    sal = os.path.join(a.salida, 'datos')
    escribe_salida(sal, docs, perfil, man)
    inf = compara.compara(compara.indicadores(sal), compara.indicadores(os.path.join(RAIZ, 'datos')))
    inf['perfil'] = compara.compara_perfil(perfil, json.load(open(os.path.join(RAIZ, 'datos', 'perfil.json'), encoding='utf-8')))
    ent = manifiesto.entradas(sal)
    inf['manifiesto'] = {'entradas': len(ent), 'diferencias_estructurales': manifiesto.compara_con(ent, base)}
    inf['sensibilidad_trayectoria'] = {'generada': sensibilidad, 'main': base['ficheros']['ittipo'].get('sensibilidad')}
    inf['avisos_unidad'] = avisos
    inf['avisos_descarga'] = avisos_descarga + [reg[t]['aviso'] for t in P if reg.get(t, {}).get('aviso')]
    inf['crudos'] = {t: {c: reg[t][c] for c in ('url', 'fecha', 'bytes', 'sha256')} for t in P if t in reg}
    inf['comprobaciones'] = controles
    inf['fuera_de_esta_fase'] = FUERA
    inf['altas'], inf['pendientes'], inf['consultas_ieca'] = nuevas, pendientes, hechas
    escritura.escribe(os.path.join(a.salida, 'informe_diferencias.json'), inf)
    with open(os.path.join(a.salida, 'informe_diferencias.md'), 'w', encoding='utf-8') as f:
        f.write(compara.markdown(inf, FUERA))
    if pendientes:
        with open(os.path.join(a.salida, 'pendientes.md'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(['Hay datos de origen que la cadena no ha incorporado. Qué falta en cada caso:', '']
                              + compara.lista_pendientes(pendientes)) + '\n')
    resumen = (f'indicadores {inf["indicadores_generados"]}, celdas {inf["celdas_comparadas"]}, iguales {inf["celdas_iguales"]}, '
               f'diferencias {inf["diferencias"]}, perfil con diferencias {inf["perfil"]["distintas"]} de {inf["perfil"]["comparadas"]}, '
               f'manifiesto con diferencias {len(inf["manifiesto"]["diferencias_estructurales"])}')
    print(resumen)
    if os.environ.get('GITHUB_ACTIONS'):  # nota en la página de la ejecución
        print(f'::notice title=Cadena de datos::{resumen}, pendientes {len(pendientes)}')
    for fuente, por_anio in nuevas.items():
        print(f'año nuevo que entra solo en {compara.NOMBRE[fuente]}:', ', '.join(map(str, por_anio)))
    for x in inf['avisos_descarga']:
        print('aviso:', x)
    for p in pendientes:
        print('pendiente:', compara.pendiente(p))
    dif = inf['diferencias'] or inf['perfil']['distintas'] or inf['manifiesto']['diferencias_estructurales']
    if a.esperadas:
        esp = json.load(open(a.esperadas, encoding='utf-8'))
        distintas = {t: v for t, v in inf['tipos'].items() if esp.get('tipos', {}).get(t) != v}
        distintas_m = {k: v for k, v in inf['manifiesto']['diferencias_estructurales'].items()
                    if esp.get('manifiesto', {}).get(k) != v}
        sin_rehacer = [compara.NOMBRE[p['fuente']] for p in pendientes if not p['anio']]
        if distintas or distintas_m or inf['perfil']['distintas'] or sin_rehacer:
            print('diferencias no presentadas:', json.dumps({'datos': distintas, 'manifiesto': distintas_m, 'fuentes sin rehacer': sin_rehacer},
                                                            ensure_ascii=False)[:4000])
            return 1
        return 0
    return 1 if dif else (4 if pendientes else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--crudos', required=True)
    ap.add_argument('--descargar', action='store_true')
    ap.add_argument('--forzar', action='store_true')
    ap.add_argument('--salida', default='salida_construir')
    ap.add_argument('--esperadas')
    ap.add_argument('--ieca', default=(), type=lambda s: [int(y) for y in s.split(',') if y])
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    fallo = os.path.join(a.salida, 'fallo.txt')
    for f in (fallo, os.path.join(a.salida, 'pendientes.md')):  # de una ejecución anterior
        if os.path.exists(f):
            os.remove(f)
    try:
        return ejecuta(a)
    except Exception as e:  # noqa: BLE001  una causa imprevista también tiene que verse: nunca termina como «sin cambios»
        texto = str(e) if isinstance(e, Fallo) else f'{type(e).__name__}: {e}\n\n{traceback.format_exc()}'
        with open(fallo, 'w', encoding='utf-8') as f:
            f.write(texto + '\n')
        print('la cadena no ha terminado:', texto, file=sys.stderr)
        return 3


if __name__ == '__main__':
    sys.exit(main())
