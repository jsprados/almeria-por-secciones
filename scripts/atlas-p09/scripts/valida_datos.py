#!/usr/bin/env python3
"""Valida el contrato de datos de «Almería por secciones» (P05).

Uso: python3 scripts/valida_datos.py [--sitio sitio] [--esquemas esquemas] [--json salida.json]

1. Valida con JSON Schema (draft 2020-12) cada fichero: datos/unidades.json, datos/manifiesto.json,
   los ficheros de indicador, los auxiliares (comprobaciones, extremos, perfil) y geo/*.json.
2. Cruza los códigos: con datos/unidades.json (registro de unidades actuales), con el manifiesto
   (ficheros, años, tablas, fechas, geometría y casado) y con la geometría del seccionado con el que
   casa cada año del dato (manifiesto: fuentes.<fuente>.casado.<nivel>.<año>).
Sale con código 1 si hay incumplimientos y los lista uno a uno; los avisos no cambian el código de salida.
Los códigos se tratan como texto en todo momento.
"""
import argparse, collections, glob, json, os, sys
from jsonschema import Draft202012Validator

NIVELES = ['provincia', 'comarca', 'arciprestazgo', 'areass', 'zonass', 'zonacap', 'pjud', 'dsalud', 'zbs', 'municipio', 'distrito', 'seccion']
AUX = {'comprobaciones', 'extremos', 'perfil'}
NO_MANIFIESTO = {'manifiesto', 'unidades', 'comprobaciones', 'extremos'}
LONG = {'provincia': 2, 'municipio': 5, 'distrito': 7, 'seccion': 10}


class Informe:
    def __init__(self):
        self.err, self.av, self.info = [], [], []

    def e(self, fichero, regla, detalle):
        self.err.append({'fichero': fichero, 'regla': regla, 'detalle': detalle})

    def a(self, fichero, regla, detalle):
        self.av.append({'fichero': fichero, 'regla': regla, 'detalle': detalle})


def carga(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def validador(dir_esq, nombre, defn=None):
    s = carga(os.path.join(dir_esq, nombre))
    if defn:
        s = {'$schema': s['$schema'], '$defs': s['$defs'], '$ref': '#/$defs/' + defn}
    Draft202012Validator.check_schema(s)
    return Draft202012Validator(s)


def esquema(inf, val, doc, fichero, tope=25):
    errs = sorted(val.iter_errors(doc), key=lambda e: list(e.absolute_path))
    for x in errs[:tope]:
        ruta = '/'.join(str(p) for p in x.absolute_path) or '(raíz)'
        inf.e(fichero, 'esquema', f'{ruta}: {x.message[:300]}')
    if len(errs) > tope:
        inf.e(fichero, 'esquema', f'… y {len(errs) - tope} incumplimientos más del mismo esquema')
    return len(errs)


def main():
    ap = argparse.ArgumentParser()
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument('--sitio', default=os.path.join(raiz, 'sitio'))
    ap.add_argument('--esquemas', default=os.path.join(raiz, 'esquemas'))
    ap.add_argument('--json')
    o = ap.parse_args()
    S, E, inf = o.sitio, o.esquemas, Informe()
    datos = sorted(glob.glob(os.path.join(S, 'datos', '*.json')))
    geos = sorted(glob.glob(os.path.join(S, 'geo', '*.json')))
    ids = [os.path.basename(p)[:-5] for p in datos]
    rel = lambda p: os.path.relpath(p, S)
    inf.info.append(f'Ficheros: {len(datos)} en datos/ y {len(geos)} en geo/.')

    V = {'ind': validador(E, 'indicador.schema.json'), 'geo': validador(E, 'geometria.schema.json'),
         'uni': validador(E, 'unidades.schema.json'), 'man': validador(E, 'manifiesto.schema.json')}
    for a in AUX:
        V[a] = validador(E, 'auxiliares.schema.json', a)

    D = {}
    for p, k in zip(datos, ids):
        try:
            D[k] = carga(p)
        except Exception as x:
            inf.e(rel(p), 'json', f'no se puede leer: {x}')
    G = {}
    for p in geos:
        try:
            G[rel(p)] = carga(p)
        except Exception as x:
            inf.e(rel(p), 'json', f'no se puede leer: {x}')

    # ---- 1. esquemas
    n_ok = 0
    for k, d in D.items():
        v = V['uni'] if k == 'unidades' else V['man'] if k == 'manifiesto' else V[k] if k in AUX else V['ind']
        n_ok += esquema(inf, v, d, f'datos/{k}.json') == 0
    for k, g in G.items():
        n_ok += esquema(inf, V['geo'], g, k) == 0
    inf.info.append(f'Esquema: {n_ok} de {len(D) + len(G)} ficheros sin incumplimientos.')

    U = D.get('unidades', {}).get('unidades', {})
    M = D.get('manifiesto', {})
    IND = {k: d for k, d in D.items() if k not in NO_MANIFIESTO | AUX and isinstance(d, dict) and 'valores' in d}
    porNivel = collections.defaultdict(set)
    for c, u in U.items():
        porNivel[u.get('l')].add(c)

    # ---- 2. unidades.json: integridad
    esq = D.get('unidades', {}).get('esquemas', {})
    decl = {n['id']: n for e in esq.get('lista', []) for n in e.get('niveles', [])}
    for lv in porNivel:
        if lv not in decl:
            inf.e('datos/unidades.json', 'registro', f'nivel «{lv}» usado por unidades y no declarado en esquemas')
    for lv, n in decl.items():
        cod = n.get('codigo', {})
        for c in porNivel.get(lv, ()):
            if not c.startswith(cod.get('prefijo', '')) or len(c) != cod.get('longitud', len(c)):
                inf.e('datos/unidades.json', 'registro', f'{c}: el código no sigue prefijo {cod.get("prefijo")} y longitud {cod.get("longitud")} de {lv}')
        for x in n.get('contenido_en', []) + n.get('contiene', []):
            if x not in decl:
                inf.e('datos/unidades.json', 'registro', f'{lv}: nivel relacionado «{x}» no declarado')
    claves = {n['clave']: lv for lv, n in decl.items() if n.get('clave')}
    for c, u in U.items():
        for k, lv in claves.items():
            if k in u and u[k] is None and decl[lv].get('sin_unidad'):
                continue  # P07: sin unidad en la fuente (el registro lo declara con sin_unidad)
            if k in u and U.get(u[k], {}).get('l') != lv:
                inf.e('datos/unidades.json', 'registro', f'{c}: «{k}» = {u[k]} no es una unidad de nivel {lv}')
        if u.get('l') == 'seccion' and not (c.startswith(u.get('d', '#')) and c.startswith(u.get('m', '#'))):
            inf.e('datos/unidades.json', 'registro', f'{c}: el código no empieza por su distrito {u.get("d")} y su municipio {u.get("m")}')
        if u.get('l') == 'distrito' and not c.startswith(u.get('m', '#')):
            inf.e('datos/unidades.json', 'registro', f'{c}: el código no empieza por su municipio {u.get("m")}')
    rec = {'ns': 'seccion', 'nm': 'municipio'}
    for c, u in U.items():
        for k, lv in rec.items():
            if k in u:
                if u['l'] == 'provincia':
                    n = len(porNivel[lv])
                else:
                    ck = decl[u['l']].get('clave')
                    if ck:
                        n = sum(1 for x in porNivel[lv] if U[x].get(ck) == c)
                    else:  # municipio o distrito: secciones cuyo código empieza por el suyo
                        n = sum(1 for x in porNivel[lv] if x.startswith(c))
                    if lv == 'municipio' and decl[u['l']].get('reparte'):
                        n = len({U[x]['m'] for x in porNivel['seccion'] if U[x].get(ck) == c})
                if n != u[k]:
                    inf.e('datos/unidades.json', 'registro', f'{c}: {k} = {u[k]} y se cuentan {n}')
    inf.info.append('Unidades: ' + ', '.join(f'{lv} {len(porNivel[lv])}' for lv in NIVELES) + f' (total {len(U)}).')

    # ---- 3. manifiesto ↔ ficheros
    MF = M.get('ficheros', {})
    for k in ids:
        if k not in NO_MANIFIESTO and k not in MF:
            inf.e(f'datos/{k}.json', 'manifiesto', 'el manifiesto no describe este fichero')
    for k in MF:
        if k not in D:
            inf.e('datos/manifiesto.json', 'manifiesto', f'ficheros.{k}: no existe datos/{k}.json')
    for k, d in IND.items():
        m, pr = MF.get(k, {}), d.get('procedencia', {})
        per = d.get('anios') or [p.get('id') for p in d.get('periodos', [])]
        if m:
            if m.get('anios') is not None and m.get('anios') != d.get('anios'):
                inf.e(f'datos/{k}.json', 'manifiesto', f'años del fichero {d.get("anios")} y del manifiesto {m.get("anios")}')
            if m.get('tabla') != pr.get('tabla'):
                inf.e(f'datos/{k}.json', 'manifiesto', f'tabla del fichero {pr.get("tabla")} y del manifiesto {m.get("tabla")}')
            if m.get('consulta') != pr.get('consulta'):
                inf.e(f'datos/{k}.json', 'manifiesto', f'consulta del fichero {pr.get("consulta")} y del manifiesto {m.get("consulta")}')
            if d.get('anios') and m.get('ultimo') != max(d['anios']):
                inf.e(f'datos/{k}.json', 'manifiesto', f'«ultimo» del manifiesto {m.get("ultimo")} y último año del fichero {max(d["anios"])}')
            if m.get('fuente') not in M.get('fuentes', {}):
                inf.e(f'datos/{k}.json', 'manifiesto', f'fuente «{m.get("fuente")}» sin entrada en fuentes')
        if pr.get('anios') is not None and pr.get('anios') != d.get('anios'):
            inf.e(f'datos/{k}.json', 'procedencia', f'procedencia.anios {pr.get("anios")} y anios {d.get("anios")}')
        if pr.get('niveles') and set(pr['niveles']) != set(d.get('valores', {})):
            inf.e(f'datos/{k}.json', 'procedencia', f'procedencia.niveles {sorted(pr["niveles"])} y niveles con valores {sorted(d.get("valores", {}))}')
        for lv, mm in d.get('valores', {}).items():
            malos = [c for c, a in mm.items() if not isinstance(a, list) or len(a) != len(per)]
            if malos:
                inf.e(f'datos/{k}.json', 'longitud', f'{lv}: {len(malos)} códigos con un número de registros distinto de {len(per)} años o periodos (p. ej. {malos[:3]})')
        if d.get('periodos'):
            for p in d['periodos']:
                if p.get('id') not in M.get('periodos', {}) and not str(p.get('id')).isdigit():
                    inf.e(f'datos/{k}.json', 'periodos', f'periodo {p.get("id")} sin declarar en el manifiesto')
    for g, F in M.get('fuentes', {}).items():
        for t in F.get('tablas', []):
            for f in t.get('ficheros', []):
                if f not in MF:
                    inf.e('datos/manifiesto.json', 'manifiesto', f'fuentes.{g}.tablas {t["tabla"]}: {f} sin entrada en ficheros')
                elif MF[f].get('tabla') not in (t['tabla'], None) and t['tabla'] not in (MF[f].get('tablas') or {}).values():
                    inf.e('datos/manifiesto.json', 'manifiesto', f'{f}: tabla {MF[f].get("tabla")} en ficheros y {t["tabla"]} en fuentes.{g}.tablas')

    # ---- 4. geometría: ficheros, niveles y códigos
    refs = set()
    for lv, x in M.get('geometria', {}).items():
        if lv in ('colecciones', 'distritos_union'):
            continue
        for y in ([x] if 'fichero' in x else x.values()):
            refs.add(y['fichero'])
            if y['fichero'] not in G:
                inf.e('datos/manifiesto.json', 'geometria', f'geometria.{lv}: no existe {y["fichero"]}')
    for g, F in M.get('fuentes', {}).items():
        for lv, ys in F.get('casado', {}).items():
            for y, c in ys.items():
                refs.add(c['fichero'])
                if c['fichero'] not in G:
                    inf.e('datos/manifiesto.json', 'casado', f'{g}.{lv}.{y}: no existe {c["fichero"]}')
    for n in decl.values():
        if (n.get('geometria') or {}).get('fichero'):
            refs.add(n['geometria']['fichero'])
    for k in G:
        if k not in refs:
            inf.a(k, 'geometria', 'ningún nivel ni año del manifiesto o del registro usa este fichero')
    GC = {}
    for k, g in G.items():
        cs = [f['properties'].get('c') for f in g.get('features', []) if not f['properties'].get('sin')]  # P07: sin:true no es unidad
        GC[k] = set(cs)
        if len(cs) != len(set(cs)):
            inf.e(k, 'geometria', f'{len(cs) - len(set(cs))} códigos repetidos')
        lv = g.get('procedencia', {}).get('nivel') or os.path.basename(k).split('_')[0]
        if lv in LONG and any(len(c) != LONG[lv] for c in cs):
            inf.e(k, 'geometria', f'códigos que no tienen {LONG[lv]} cifras: {[c for c in cs if len(c) != LONG[lv]][:5]}')
        if lv == 'seccion' and any(c.endswith('000') for c in cs):
            inf.e(k, 'geometria', 'contiene polígonos de distrito (CSEC 000)')
        for f in g.get('features', []):
            p = f['properties']
            if 'm' in p and not p['c'].startswith(p['m']) and lv in LONG:
                inf.e(k, 'geometria', f'{p["c"]}: no empieza por su municipio {p["m"]}')
    vig = {'seccion': 'geo/seccion_2026.json', 'distrito': 'geo/distrito_2026.json'}
    for lv, n in decl.items():
        f = (n.get('geometria') or {}).get('fichero') or vig.get(lv)
        if f and f in GC:
            falta, sobra = porNivel[lv] - GC[f], GC[f] - porNivel[lv]
            if falta or sobra:
                inf.e(f, 'unidades', f'{lv}: {len(falta)} unidades del registro sin polígono {sorted(falta)[:8]} y {len(sobra)} polígonos sin unidad {sorted(sobra)[:8]}')
            else:
                inf.info.append(f'{f}: {len(GC[f])} polígonos = {len(porNivel[lv])} unidades de {lv} del registro.')

    # ---- 5. códigos de los indicadores
    anual = {lv for lv, n in decl.items() if (n.get('geometria') or {}).get('anual')}
    casado = {g: F.get('casado', {}) for g, F in M.get('fuentes', {}).items()}
    fuera = collections.defaultdict(lambda: {'ficheros': set(), 'con_valor': False, 'anios_con_valor': set()})
    con = collections.defaultdict(set)  # (fuente, nivel, año) -> códigos con algún registro que no es sin_dato
    for k, d in IND.items():
        g = MF.get(k, {}).get('fuente')
        per = d.get('anios') or [p['id'] for p in d.get('periodos', [])]
        for lv, mm in d.get('valores', {}).items():
            presentes = set(mm)
            if lv not in anual:
                for c in sorted(presentes - porNivel[lv]):
                    vals = [r for r in mm[c] if r and r[1] != 'sin_dato']
                    x = fuera[(lv, c)]
                    x['ficheros'].add(k)
                    x['con_valor'] |= bool(vals)
                gf = (decl.get(lv, {}).get('geometria') or {}).get('fichero')
                if gf in GC:
                    sin = sorted(c for c in presentes & porNivel[lv] if c not in GC[gf])
                    if sin:
                        inf.e(f'datos/{k}.json', 'geometria', f'{lv}: {len(sin)} códigos sin polígono en {gf}: {sin[:8]}')
            for c, a in mm.items():
                for y, r in zip(per, a):
                    if r and r[1] != 'sin_dato':
                        con[(g, lv, str(y))].add(c)
                        if lv in anual and c not in U:
                            fuera[(lv, c)]['ficheros'].add(k)
                            fuera[(lv, c)]['con_valor'] = True
                            fuera[(lv, c)]['anios_con_valor'].add(str(y))
                if lv in anual and c not in U and not any(r and r[1] != 'sin_dato' for r in a):
                    fuera[(lv, c)]['ficheros'].add(k)
            falta = porNivel[lv] - presentes
            if falta:
                inf.a(f'datos/{k}.json', 'cobertura', f'{lv}: {len(falta)} unidades actuales sin código en el fichero: {sorted(falta)[:6]}')
    for (lv, c), x in sorted(fuera.items()):
        nf = len(x['ficheros'])
        if not x['con_valor']:
            inf.e(f'{nf} ficheros', 'registro', f'{lv} {c}: no es unidad de datos/unidades.json y no tiene ningún valor (todo sin_dato) en {nf} ficheros, p. ej. {sorted(x["ficheros"])[:4]}')
        elif lv not in anual:
            inf.e(f'{nf} ficheros', 'registro', f'{lv} {c}: no es unidad de datos/unidades.json y tiene valores en {sorted(x["ficheros"])[:4]}')
    ant = sorted((lv, c, sorted(x['anios_con_valor'])) for (lv, c), x in fuera.items() if lv in anual and x['con_valor'])
    if ant:
        inf.info.append(f'Códigos de sección o distrito que no son unidades actuales pero tienen valor en años anteriores (se comprueban con la geometría de esos años): {len(ant)}: ' + '; '.join(f'{c} ({a[0]}-{a[-1]})' for lv, c, a in ant))

    # ---- 6. casado de cada año con su seccionado (se recalcula y se compara con el manifiesto)
    for g, C in casado.items():
        for lv, ys in C.items():
            for y, cz in ys.items():
                cods, geo = con.get((g, lv, y), set()), GC.get(cz['fichero'], set())
                if not cods:
                    inf.a('datos/manifiesto.json', 'casado', f'{g}.{lv}.{y}: ningún fichero de la fuente tiene valores')
                    continue
                # ratio = casados / unidades de los dos lados (códigos con valor ∪ polígonos), la definición del manifiesto
                cas, sin, vac = cods & geo, sorted(cods - geo), sorted(geo - cods)
                r = round(100 * len(cas) / len(cods | geo), 2)
                txt = (f'{g} {lv} {y} con {cz["fichero"]}: {len(cods)} códigos con valor, {len(geo)} polígonos, {len(cas)} casados, '
                       f'{len(sin)} sin polígono{(" " + str(sin[:6])) if sin else ""}, {len(vac)} polígonos sin valor{(" " + str(vac[:6])) if vac else ""}; ratio {r} %')
                nota = M['fuentes'][g].get('notas_casado', {}).get(y, '')
                if abs(r - cz['ratio']) > 0.01:
                    inf.e('datos/manifiesto.json', 'casado', txt + f' y el manifiesto dice {cz["ratio"]} %')
                elif sin or r < 99.5:
                    inf.e('datos/manifiesto.json', 'casado', txt + ' (códigos con valor sin polígono o ratio por debajo del 99,5 %)')
                elif vac and not all(c in nota for c in vac):
                    inf.a('datos/manifiesto.json', 'casado', txt + ' (polígonos sin valor que notas_casado no explica)')
                else:
                    inf.info.append(txt + (' (explicado en notas_casado)' if vac else ''))

    # ---- 7. agregados propios: cobertura declarada
    for k, d in IND.items():
        ca = d.get('cobertura_agregado', {})
        if ca and set(ca) <= {'provincia', 'comarca', 'arciprestazgo', 'areass', 'zonass', 'zonacap', 'pjud', 'dsalud', 'zbs'}:
            pass  # P09: la página (bloques.js, kpis) ya lee la forma por nivel y año
        else:
            for c, x in ca.items():
                lv = U.get(c, {}).get('l')
                if lv is None:
                    inf.e(f'datos/{k}.json', 'cobertura_agregado', f'{c}: no es unidad de datos/unidades.json')
                p = x.get('pob_cubierta_pct')
                # P09: con la regla 4, una unidad sin valor declara su cobertura; solo es error si el agregado se publica
                if p is not None and p < 95 and x.get('estado', 'dato') == 'dato':
                    inf.e(f'datos/{k}.json', 'cobertura_agregado', f'{c}: cobertura de población {p} % (< 95 %)')
            ca = {}
        for lv, cc in ca.items():
            for c, ys in cc.items():
                if c not in porNivel.get(lv, ()):
                    inf.e(f'datos/{k}.json', 'cobertura_agregado', f'{lv} {c}: no es unidad de ese nivel')
                for y, x in ys.items():
                    for e in x.get('excluidos', []):
                        if e not in U:
                            inf.a(f'datos/{k}.json', 'cobertura_agregado', f'{lv} {c} {y}: excluido {e} no es unidad actual')
                    p = x.get('pob_cubierta_pct')
                    if x.get('estado') == 'dato' and p is not None and p < 95:
                        inf.e(f'datos/{k}.json', 'cobertura_agregado', f'{lv} {c} {y}: agregado publicado con cobertura de población {p} % (< 95 %)')

    # ---- 8. perfil
    # perfil.json: unidades actuales o, si no lo son, códigos con polígono en el seccionado de cada año (casado del Censo)
    cz = casado.get('censo', {})
    for c, ys in D.get('perfil', {}).get('u', {}).items():
        if c in U:
            continue
        lv = {10: 'seccion', 7: 'distrito'}.get(len(c))
        malos = [y for y in ys if not (lv and y in cz.get(lv, {}) and c in GC.get(cz[lv][y]['fichero'], set()))]
        if malos:
            inf.e('datos/perfil.json', 'registro', f'{c}: no es unidad actual y no tiene polígono en el seccionado de {malos}')
        else:
            inf.info.append(f'datos/perfil.json: {c} no es unidad actual; sus años {sorted(ys)} casan con el seccionado de cada año')

    res = {'errores': inf.err, 'avisos': inf.av, 'info': inf.info}
    print('VALIDACIÓN DEL CONTRATO DE DATOS')
    for t in inf.info:
        print('  · ' + t)
    print(f'\nINCUMPLIMIENTOS: {len(inf.err)}')
    for x in inf.err:
        print(f'  ✗ [{x["regla"]}] {x["fichero"]}: {x["detalle"]}')
    print(f'\nAVISOS: {len(inf.av)}')
    for x in inf.av:
        print(f'  ! [{x["regla"]}] {x["fichero"]}: {x["detalle"]}')
    if o.json:
        with open(o.json, 'w', encoding='utf-8') as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
    return 1 if inf.err else 0


if __name__ == '__main__':
    sys.exit(main())
