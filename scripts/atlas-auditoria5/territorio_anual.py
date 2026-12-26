"""Secciones de cada seccionado anual con las que se calculan los ámbitos propios que parten un municipio: barrio, zona de la
capital, zona ERACIS, la parte de cada arciprestazgo en los municipios repartidos y los centros de servicios sociales de
Almería capital.

Esos ámbitos se delimitan con secciones del seccionado de referencia (datos/unidades.json). Con las de otro año, comparadas
con los polígonos del INE sin simplificar:
- una sección del año es de la unidad si al menos el 1 - TOLERANCIA de su superficie cae dentro de ella y no lleva más de la
  tolerancia de ninguna sección de referencia de otra;
- las demás cruzan el límite, y cada una se asigna entera a la unidad donde vive la mayoría de su población (instrucciones del
  proyecto, <niveles> 5);
- la unidad que se calcula con alguna lleva qué parte de su población es de fuera y qué parte de la suya queda en otras
  secciones, si llega a media décima del porcentaje;
- la unidad que un año no tiene ninguna sección con la mayoría de su población dentro no se calcula ese año.
Que cambien los códigos o los contornos de dentro no importa: si una sección se partió en dos y las dos siguen en el barrio,
la población del barrio es la misma suma.

La tolerancia es del 1 % de la sección en barrios, zonas de la capital y zonas ERACIS, y del 5 % en los arciprestazgos, que
reúnen más de 45.000 habitantes: hasta el seccionado de 2024, una sección de El Ejido llega al 3,4 % de la superficie de otra.

Qué parte de la población de una sección vive en cada unidad se sabe por el seccionado siguiente: si conserva su contorno, la
misma; si no, la de las secciones que ocupan su suelo el año siguiente, con la población de ese año (Padrón continuo hasta 2021;
Censo Anual después) y, si solo entra una parte de una sección, en proporción a la superficie. Se empieza por el de referencia y
se va hacia atrás, así que cuenta la población que tenían las partes la primera vez que el INE las separó, no la de hoy.

Un cociente cuyos dos términos van con seccionados distintos necesita el mismo territorio en los dos. Es el caso de las viviendas
turísticas, repartidas en un seccionado, sobre las viviendas del Censo de 2021: el bloque «viviendas» dice qué parte de cada
sección de 2021 cae en las secciones con las que se calcula cada unidad en ese otro seccionado, por el mismo camino.

Los cuatro centros de servicios sociales de la capital comparten secciones, y sus recuentos se prorratean: las cuotas de las
secciones de referencia son las de construir/insumos/asignacion_capital_p07.json, y las de los demás años salen de ellas por el
mismo camino.

La zona a medida, que el visitante forma con secciones de referencia, necesita lo mismo para cualquier conjunto: el bloque
«equivalencia» dice, por el mismo camino y desde el seccionado de EQUIVALENCIA, qué parte de la población de cada sección vive en
cada sección de referencia. Solo lleva las que no son una sección de referencia entera con el mismo código.

Las fuentes que asignan la población por el código de la sección, y no por su contorno, casan con las cartografías corregidas de
construir/insumos/contornos_corregidos.json («2016c»), y las que siguen al contorno, con las del INE. Cada serie se recorre
entera por separado, con la población que vive dentro de sus contornos: la del Padrón va por código, y en los contornos del INE
que llevan otro código se reparte como dice ese insumo. EPABRA de 2022 lleva la suya, «2022f».

Uso: python3 territorio_anual.py CARPETA_DE_ZIPS REPO REFERENCIA AÑO [AÑO…]
Los años son todos los seccionados anteriores a la referencia que usa algún dato: cada uno se calcula con el siguiente. El del INE
que solo usan fuentes que siguen al código no se escribe: va su cartografía corregida. Escribe
construir/insumos/territorio_anual.json, que lee construir/agregados.py (así la cadena no necesita shapely), y en
datos/unidades.json, para la página, la parte ajena y la que falta de cada unidad (clave «aproximacion»)."""
import collections
import datetime
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from shapely.strtree import STRtree

import seccionado_ine as si

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, os.pardir, 'construir'))
import contornos  # noqa: E402

TOLERANCIA = {'arciprestazgo': 0.05, 'barrio': 0.01, 'eracis': 0.01, 'zonacap': 0.01}
CLAVE = {'arciprestazgo': 'a', 'barrio': 'ba', 'eracis': 'zd', 'zonacap': 'zc'}
MENOR = 0.01  # solape que no cuenta: menos de esta parte de las dos secciones
CENSO = 2021  # seccionado de las viviendas del Censo (construir/insumos/vivienda_2021.json)
CAPITAL = '04013'
EQUIVALENCIA = 2016  # primer seccionado que usan los indicadores de la zona a medida (el Atlas de renta de 2015)


def solapes(de, con):
    """{sección de «de»: {sección de «con»: (parte de la primera, parte de la segunda)}}, sin los solapes menores."""
    codigos = list(con)
    arbol, S = STRtree([con[r] for r in codigos]), {}
    for s, g in de.items():
        comun = {codigos[i]: g.intersection(con[codigos[i]]).area for i in arbol.query(g)}
        if sum(comun.values()) < 0.9 * g.area:
            raise ValueError(f'la sección {s} tiene más del 10 % de su superficie fuera del municipio en el otro seccionado')
        S[s] = {r: (a / g.area, a / con[r].area) for r, a in comun.items() if a >= MENOR * min(g.area, con[r].area)}
    return S


def reparto(S, siguiente, habitantes):
    """{sección: {unidad: parte de su población}}, desde las partes de las secciones del seccionado siguiente. S: solapes() con él."""
    out = {}
    for s, partes in S.items():
        misma = [t for t, (a, b) in partes.items() if min(a, b) >= 1 - MENOR]
        if misma:
            out[s] = siguiente[misma[0]]
            continue
        personas = collections.Counter()
        for t, (_, b) in partes.items():
            for u, w in siguiente[t].items():
                personas[u] += habitantes[t] * b * w
        out[s] = {u: p / sum(personas.values()) for u, p in personas.most_common() if p}
    return out


def composicion(S, unidad, partes, habitantes, tolerancia):
    """Un nivel en un municipio. S: solapes() con las secciones de referencia; unidad: {sección de referencia: unidad}; partes:
    reparto() del año. Devuelve ({unidad: secciones}, {sección que cruza: {unidad: parte de su población}}, {unidad con alguna:
    [secciones que cruzan, % de la población reunida que es de fuera, % de la propia que falta]})."""
    componen, parten, tocadas = collections.defaultdict(list), {}, collections.defaultdict(set)
    reunida, ajena, falta, propia = (collections.Counter() for _ in range(4))
    for s, comun in S.items():
        superficie = collections.Counter()
        for r, (a, _) in comun.items():
            superficie[unidad[r]] += a
        u = superficie.most_common(1)[0][0]
        otras = {unidad[r] for r, (_, b) in comun.items() if unidad[r] != u and b > tolerancia}
        otras |= {v for v, a in superficie.items() if v != u and a / sum(superficie.values()) > tolerancia}
        if otras:
            parten[s] = {v: p for v, p in partes[s].items() if p >= 0.0005}
            for v in {u, *otras}:
                tocadas[v].add(s)
            u = max(parten[s], key=parten[s].get)
            tocadas[u].add(s)
        componen[u].append(s)
        for v, p in (parten.get(s) or {u: 1}).items():
            propia[v] += p * habitantes[s]
            (reunida if v == u else ajena)[u] += p * habitantes[s]
            if v != u:
                falta[v] += p * habitantes[s]
    componen.pop('', None)
    pct = lambda a, b: round(100 * a / b, 1)
    aproximan = {u: [len(ss), pct(ajena[u], reunida[u] + ajena[u]) if u in componen else None, pct(falta[u], propia[u])] for u, ss in tocadas.items() if u}
    return componen, parten, {u: x for u, x in aproximan.items() if any(x[1:])}


def equivalencia(con_ref, con_sig, siguiente, habitantes):
    """{sección: {sección de referencia: parte de su población}}. Si conserva el contorno de una de referencia, es ella, aunque
    entre medias cambiara. con_ref y con_sig: solapes() con las de referencia y con las del seccionado siguiente."""
    out = reparto(con_sig, siguiente, habitantes)
    for s, partes in con_ref.items():
        out.update({s: {r: 1.0} for r, (a, b) in partes.items() if min(a, b) >= 1 - MENOR})
    return out


def poligonos(carpeta, y):
    return y, {c: g for c, (g, _) in si.secciones(carpeta, y).items()}


def que_parten(U):
    """{nivel: municipios que reparte entre sus unidades}."""
    return {nv: sorted({c[:5] for c, u in U.items() if u['l'] == 'seccion' and u.get(k) and k not in U[c[:5]]}) for nv, k in CLAVE.items()}


def calcula(G, U, cuotas, habitantes):
    """({seccionado: {nivel: composición}}, {seccionado: equivalencia()}). En el segundo solo están las secciones que no son una de
    referencia entera con el mismo código. G: {seccionado: {sección: polígono}}, con el de referencia; cuotas: {sección de
    referencia: {centro: cuota}}; habitantes: {seccionado: {sección: personas}}."""
    referencia, *anteriores = sorted(G, reverse=True)
    municipios = que_parten(U)
    en = lambda q, m: {c: g for c, g in G[q].items() if c[:5] == m}
    partes = {nv: partes_de_hoy(U, k, G[referencia]) for nv, k in CLAVE.items()}
    partes['zonass'] = cuotas
    todos = sorted({m for mm in municipios.values() for m in mm} | {CAPITAL})
    provincia = sorted({c[:5] for c in G[referencia]})
    equivalen, equivale = {}, {c: {c: 1.0} for c in G[referencia]}
    out, siguiente = {}, referencia
    for y in anteriores:
        mm = provincia if y >= EQUIVALENCIA else todos
        con_ref, con_sig = ({m: solapes(en(y, m), en(q, m)) for m in mm} for q in (referencia, siguiente))
        if y >= EQUIVALENCIA:
            equivale = {s: pp for m in mm for s, pp in equivalencia(con_ref[m], con_sig[m], equivale, habitantes[siguiente]).items()}
            equivalen[y] = {s: {r: round(p, 4) for r, p in pp.items() if p >= 0.0005} for s, pp in sorted(equivale.items()) if pp != {s: 1.0}}
        x = {}
        for nv, k in CLAVE.items():
            nuevas, x[nv] = {}, {'componen': {}, 'parten': {}, 'aproximan': {}}
            for m in municipios[nv]:
                nuevas.update(reparto(con_sig[m], partes[nv], habitantes[siguiente]))
                componen, parten, aproximan = composicion(con_ref[m], {c: U[c].get(k) or '' for c in en(referencia, m)}, nuevas, habitantes[y], TOLERANCIA[nv])
                nuevas.update({s: {u: 1.0} for u, ss in componen.items() for s in ss if s not in parten})
                for u, ss in componen.items():
                    x[nv]['componen'].setdefault(u, []).extend(ss)
                x[nv]['parten'].update(parten)
                if set(aproximan) & set(x[nv]['aproximan']):
                    raise ValueError(f'{y}, {nv}: una unidad con secciones que cruzan su límite en dos municipios')
                x[nv]['aproximan'].update(aproximan)
            partes[nv] = nuevas
            x[nv] = {'componen': {u: sorted(ss) for u, ss in sorted(x[nv]['componen'].items())},
                     'parten': {s: {u: round(p, 4) for u, p in pp.items()} for s, pp in sorted(x[nv]['parten'].items())},
                     'aproximan': dict(sorted(x[nv]['aproximan'].items()))}
        partes['zonass'] = reparto(con_sig[CAPITAL], partes['zonass'], habitantes[siguiente])
        x['zonass'] = {s: redondea(pp) for s, pp in sorted(partes['zonass'].items())}
        out[y], siguiente = x, y
    return dict(sorted(out.items())), dict(sorted(equivalen.items()))


def reparte_viviendas(G, U, out, habitantes):
    """{seccionado: {nivel: {unidad: {sección del Censo de 2021: parte}}}}, solo con las unidades que no son las mismas secciones
    enteras que en 2021. out: las composiciones de calcula()."""
    referencia, municipios = max(G), que_parten(U)
    todos = sorted({m for mm in municipios.values() for m in mm} | {CAPITAL})
    en = lambda q, m: {c: g for c, g in G[q].items() if c[:5] == m}
    asignada = {nv: {referencia: partes_de_hoy(U, k, G[referencia])} for nv, k in CLAVE.items()}
    for y, x in out.items():
        for nv in CLAVE:
            asignada[nv][y] = {s: {u: 1.0} for u, ss in x[nv]['componen'].items() for s in ss}
    viviendas = {}
    for y in G:
        S = {m: solapes(en(CENSO, m), en(y, m)) for m in todos} if y != CENSO else {}
        viviendas[y] = {}
        for nv in CLAVE:
            de = asignada[nv][y]
            r = {s: pp for m in municipios[nv] if S for s, pp in reparto(S[m], {t: de.get(t, {'': 1.0}) for t in G[y]}, habitantes[y]).items()}
            unidades = {}
            for s, pp in r.items():
                for u, p in pp.items():
                    if u and p >= 0.0005:
                        unidades.setdefault(u, {})[s] = round(p, 4)
            viviendas[y][nv] = {u: dict(sorted(ss.items())) for u, ss in sorted(unidades.items())
                                if ss != dict.fromkeys(out[CENSO][nv]['componen'].get(u, ()), 1.0)}
    return dict(sorted(viviendas.items()))


def partes_de_hoy(U, clave, secciones):
    return {c: {U[c].get(clave) or '': 1.0} for c in secciones}


def redondea(pp):
    """Cuotas con tres decimales que siguen sumando 1, como las de la tabla de origen."""
    r = {c: round(p, 3) for c, p in sorted(pp.items()) if p >= 0.0005}
    mayor = max(r, key=r.get)
    r[mayor] = round(r[mayor] + 1 - sum(r.values()), 3)
    return r


def con_poblacion_de_hoy(G, U, por_anio, habitantes, referencia, letra=''):
    """Secciones que irían a otra unidad si contara la población actual de sus partes: [[nivel, sección, primer seccionado, último,
    unidad asignada, su parte, unidad con la población actual, su parte]]. letra: la de las cartografías corregidas."""
    out = {}
    for y, x in por_anio.items():
        for nv, k in CLAVE.items():
            for s, pp in x[nv]['parten'].items():
                hoy = collections.Counter()
                for r, (_, b) in solapes({s: G[y][s]}, {c: g for c, g in G[referencia].items() if c[:5] == s[:5]})[s].items():
                    hoy[U[r].get(k) or ''] += habitantes[referencia][r] * b
                u, v = max(pp, key=pp.get), hoy.most_common(1)[0][0]
                if u != v:
                    out.setdefault((nv, s, u, pp[u], v, round(hoy[v] / sum(hoy.values()), 4)), []).append(y)
    return [[nv, s, f'{min(yy)}{letra}', f'{max(yy)}{letra}', *resto] for (nv, s, *resto), yy in out.items()]


def series(G, poblacion, ins, cartografias):
    """{letra: ({seccionado: polígonos}, {seccionado: habitantes dentro de ellos})} de las tres series: la del INE, «c» y «f». G: los
    seccionados del INE; poblacion: {'codigo': {año: Padrón por código}, 'contorno': {año: Censo Anual}}."""
    codigo, contorno = poblacion['codigo'], poblacion['contorno']
    dentro = lambda y: {**codigo[y], **contornos.en_contorno(ins, y, codigo[y].get)}
    corregida = lambda clave: si.corregida(cartografias[clave], G)
    con = {letra: {int(k[:-1]) for k in cartografias if k.endswith(letra)} for letra in 'cf'}
    padron = [y for y in G if y not in contorno]
    # el Censo de 2022 va por contorno: en las secciones corregidas de ese año, el Padrón
    c22 = {y: {c: codigo[y][c] for c in cartografias[f'{y}c']['cambia']} for y in con['c'] if y in contorno}
    primero = min(con['f'])
    return {'': (G, {**contorno, **{y: dentro(y) for y in padron}}),
            'c': ({y: corregida(f'{y}c') if y in con['c'] else g for y, g in G.items()},
                  {**{y: {**h, **c22.get(y, {})} for y, h in contorno.items()}, **{y: codigo[y] for y in padron}}),
            'f': ({y: corregida(f'{y}f') if y in con['f'] else g for y, g in G.items() if y >= primero},
                  {**contorno, **{y: dentro(y) for y in con['f']}})}


def main():
    carpeta, repo, referencia, *anios = sys.argv[1:]
    L = lambda *p: json.load(open(os.path.join(repo, *p), encoding='utf-8'))
    referencia, anios, unidades = int(referencia), sorted(map(int, anios)), L('datos', 'unidades.json')
    U, censo, padron = unidades['unidades'], L('datos', 'cpob.json'), L('construir', 'insumos', 'padron.json')
    cuotas = {s: x['pesos'] for s, x in L('construir', 'insumos', 'asignacion_capital_p07.json')['secciones'].items()}
    ins = os.path.join(repo, 'construir', 'insumos')
    cartografias, fuentes = contornos.lee(ins)['cartografias'], L('datos', 'manifiesto.json')['fuentes']
    i, j = (padron['columnas'].index(k) for k in ('hombres', 'mujeres'))
    poblacion = {'codigo': {int(y): {c: f[i] + f[j] for c, f in ss.items()} for y, ss in padron['secciones'].items()},
                 'contorno': {y: {c: f[n][0] for c, f in censo['valores']['seccion'].items() if f[n][1] == 'dato'} for n, y in enumerate(censo['anios']) if y > 2021}}
    salida = os.path.join(ins, 'territorio_anual.json')
    faltan = {contornos.anio(y) for y in L('construir', 'insumos', 'territorio_anual.json')['seccionado']} - {*anios} if os.path.exists(salida) else ()
    if faltan:
        raise SystemExit(f'cada seccionado se calcula con el siguiente: pásalos todos. Faltan {" ".join(map(str, sorted(faltan)))}')

    seccionados = [*anios, referencia]
    with ProcessPoolExecutor(2) as ex:  # cada fichero nacional ocupa varios cientos de MB mientras se lee
        G = dict(ex.map(poligonos, [carpeta] * len(seccionados), seccionados))
    S = series(G, poblacion, ins, cartografias)
    for letra, (g, habitantes) in S.items():
        for y in g:
            sin = [c for c in g[y] if c not in habitantes[y]]
            if sin:
                raise SystemExit(f'{y}{letra}: secciones sin población: {sin}')
    with ProcessPoolExecutor(3) as ex:
        hechas = dict(zip(S, ex.map(calcula, *zip(*((g, U, cuotas, h) for g, h in S.values())))))
    # el seccionado del INE que tiene cartografía corregida solo va si lo usa alguna fuente; y las corregidas, igual
    usa = {str(contornos.de_casado(x)) for f in fuentes.values() for x in f.get('casado', {}).get('seccion', {}).values()}
    va = lambda y, letra: f'{y}{letra}' in usa or not letra and f'{y}c' not in cartografias
    por_anio, equivalen, otra = {}, {}, []
    for letra, (g, habitantes) in S.items():
        out, equivale = hechas[letra]
        out = {y: x for y, x in out.items() if va(y, letra)}
        por_anio.update({f'{y}{letra}': x for y, x in out.items()})
        equivalen.update({f'{y}{letra}': x for y, x in equivale.items() if va(y, letra)})
        otra += con_poblacion_de_hoy(g, U, out, habitantes, referencia, letra)
    por_anio, equivalen = (dict(sorted(x.items())) for x in (por_anio, equivalen))
    viviendas = reparte_viviendas(G, U, hechas[''][0], S[''][1])
    doc = {'procedencia': {'contenido': 'Secciones de cada seccionado con las que se calculan barrios, zonas de la capital, zonas ERACIS, arciprestazgos (solo '
                                        'su parte en municipios repartidos) y centros de servicios sociales de Almería capital',
                           'fuente': 'INE, seccionado censal anual, Padrón continuo y Censo Anual de Población', 'enlace': si.URL,
                           'mencion': 'Seccionado cedido por el Instituto Nacional de Estadística',
                           'claves': 'cada seccionado del INE («2016») y, para las fuentes que asignan la población por el código de la sección, su cartografía '
                                     'corregida («2016c»); «2022f», la de EPABRA de 2022 (construir/insumos/contornos_corregidos.json)',
                           'regla': 'componen: secciones de cada unidad, con al menos 1 - tolerancia de su superficie dentro o, si cruzan el límite, con la mayoría '
                                    'de su población dentro. parten: secciones que cruzan, con la parte de su población en cada unidad; «» es fuera de todas. '
                                    'aproximan: unidades con secciones que cruzan: cuántas, qué porcentaje de la población reunida es de fuera y qué porcentaje '
                                    'de la propia falta. zonass: cuotas de cada sección en los centros de la capital. viviendas: parte de la población de '
                                    f'cada sección de {CENSO} que cae en las secciones de la unidad en ese seccionado, solo si no son las mismas. '
                                    'equivalencia: parte de la población de cada sección en cada sección de referencia, solo si no es una entera '
                                    f'con el mismo código, desde el seccionado de {EQUIVALENCIA}',
                           'con_poblacion_de_hoy': 'secciones que irían a otra unidad con la población actual de sus partes: nivel, sección, primer y último '
                                                   'seccionado, unidad asignada y su parte, unidad con la población actual y su parte',
                           'script': 'scripts/atlas-auditoria5/territorio_anual.py', 'consulta': datetime.date.today().isoformat()},
           'referencia': referencia, 'censo_viviendas': CENSO, 'tolerancia': TOLERANCIA, 'con_poblacion_de_hoy': otra, 'seccionado': por_anio,
           'viviendas': {str(y): x for y, x in viviendas.items()}, 'equivalencia': equivalen}
    with open(salida, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    aproximacion = collections.defaultdict(dict)
    for y, x in por_anio.items():
        for nv in CLAVE:
            for u, valor in x[nv]['aproximan'].items():
                aproximacion[u][y] = valor
    unidades['aproximacion'] = dict(sorted(aproximacion.items()))
    with open(os.path.join(repo, 'datos', 'unidades.json'), 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(unidades, ensure_ascii=False, separators=(',', ':')))
    for y, x in por_anio.items():
        print(y, {nv: f"{len(x[nv]['componen'])} unidades, {len(x[nv]['parten'])} secciones cruzan, {len(x[nv]['aproximan'])} aproximadas, sin sección "
                      f"{[u for u in x[nv]['aproximan'] if u not in x[nv]['componen']]}" for nv in CLAVE})
    print('secciones que no son una de referencia con el mismo código:', {y: len(x) for y, x in equivalen.items()})
    print('irían a otra unidad con la población de hoy:', *otra, sep='\n')


if __name__ == '__main__':
    main()
