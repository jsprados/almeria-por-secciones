"""Lleva las convocatorias electorales de datos/elec/ a los ámbitos propios que parten municipios:
arciprestazgo, zona de servicios sociales, zona de la capital, barrio y zona ERACIS.

Regla: suma de recuentos de las unidades miembro, con la pertenencia de construir/agregados.py (Territorio),
casada con el seccionado de cada convocatoria (procedencia.casado.seccionado):
- zona de servicios sociales fuera de la capital: municipios enteros; centros de la capital (SZ01-SZ04):
  «no procede», porque reparten secciones por superficie y los votos no se prorratean;
- zona de la capital y barrio: sus secciones, solo si el seccionado de la convocatoria las conserva
  (asignacion_p06 / seccion_anual); zona ERACIS: la regla de cambios_seccionado.json;
- arciprestazgo: municipios enteros más las secciones de los municipios repartidos; si alguna de esas
  secciones cambia de contorno después del seccionado de la convocatoria (cambios_seccionado.json, regla
  de ERACIS) o no tiene arciprestazgo, «no procede»;
- una convocatoria sin resultados por sección (europeas de 2024) solo llega a los ámbitos de municipios enteros.
Todas las secciones miembro deben tener fila en la convocatoria; si falta alguna, «sin dato».
Escribe valores[nivel], no_procede[nivel], sin_dato[nivel], origen[nivel] y controles['ambitos_propios'].

Uso: python3 -I elec_ambitos.py RAIZ [--escribe]"""
import json, os, sys, collections, glob
RAIZ = sys.argv[1]
sys.path.insert(0, os.path.join(RAIZ, 'construir'))
import agregados as ag  # noqa: E402

NIV = ['arciprestazgo', 'zonass', 'zonacap', 'barrio', 'eracis']
T = ag.Territorio(RAIZ, os.path.join(RAIZ, 'construir', 'insumos'))
U = T.U
MOT_SIN_SECC = 'la convocatoria no tiene resultados por sección y la unidad se compone de secciones'
MOT_PRORR = 'el centro reparte secciones entre centros por superficie; los votos no se prorratean'
MOT_ARC = 'el seccionado de {s} no conserva con el contorno de 2026 {n} de las secciones con que la unidad parte municipios'
MOT_ARC_SIN = 'secciones del seccionado de {s} sin arciprestazgo asignado en los municipios que la unidad parte'
REP = sorted(m for m in T.MUN if 'a' not in U[m])
informe = {}
for f in sorted(glob.glob(os.path.join(RAIZ, 'datos', 'elec', '*.json'))):
    D = json.load(open(f, encoding='utf-8'))
    cid = D['convocatoria']['id']
    sd = D['procedencia']['casado']['seccionado']
    T.casado = {0: sd}
    V = D['valores']
    secc = V.get('seccion', {})
    nc = len(D['campos'])
    inf = {}
    for nv in NIV:
        val, np_, sd_ = {}, {}, {}
        for c in T.unidades(nv):
            if nv == 'zonass' and c in ag.CAPITAL:
                np_[c] = MOT_PRORR; continue
            if nv == 'arciprestazgo':
                rep = [m for m in REP if any(U[s].get('a') == c for s in T.SEC if s[:5] == m)]
                if rep and not secc:
                    np_[c] = MOT_SIN_SECC; continue
                pres = [s for s in secc if s[:5] in rep]
                sin = [s for s in pres if s not in U or 'a' not in U[s]]
                if sin:
                    np_[c] = MOT_ARC_SIN.format(s=sd); continue
                malas = [s for s in pres if U[s].get('a') == c and T._rompe_eracis(s, sd)]
                if malas:
                    np_[c] = MOT_ARC.format(s=sd, n=len(malas)); continue
                mm = [('municipio', m, 1.0) for m in T.MUN if U[m].get('a') == c] + \
                     [('seccion', s, 1.0) for s in pres if U[s].get('a') == c]
            else:
                if nv != 'zonass' and not secc:
                    np_[c] = MOT_SIN_SECC; continue
                mm, mot = T.miembros(nv, c, 0, list(secc))
                if mm is None:
                    np_[c] = mot; continue
            npm = [x for l, x, _ in mm if x in D.get('no_procede', {}).get(l, {})]
            if npm:
                np_[c] = f'{len(npm)} de sus secciones no existían el día de la elección: sus electores votaron en otra sección'; continue
            filas = [V.get(l, {}).get(x) for l, x, _ in mm]
            if not mm or any(r is None for r in filas):
                sd_[c] = 'alguna unidad miembro no tiene fila en la convocatoria'; continue
            val[c] = [sum(r[i] for r in filas) for i in range(nc)]
        V[nv] = val
        if np_: D.setdefault('no_procede', {})[nv] = np_
        if sd_: D.setdefault('sin_dato', {})[nv] = sd_
        D['origen'][nv] = 'suma (agregado propio)'
        inf[nv] = {'con_valor': len(val), 'no_procede': len(np_), 'sin_dato': len(sd_)}
    # controles: particiones completas frente a su nivel superior
    ctl = {}
    def suma(nv, cods):
        return [sum(V[nv][c][i] for c in cods) for i in range(nc)] if all(c in V[nv] for c in cods) and cods else None
    alm = '04013'
    s = suma('barrio', T.unidades('barrio'))
    ctl[f'barrio=municipio {alm}'] = None if s is None else (s == V['municipio'][alm])
    s = suma('zonacap', T.unidades('zonacap'))
    conzc = [x for x in secc if x[:5] == alm and U.get(x, {}).get('zc')]
    ctl['zonacap=secciones de la capital con zona'] = None if s is None else (s == [sum(secc[x][i] for x in conzc) for i in range(nc)])
    s = suma('zonass', [c for c in T.unidades('zonass') if c not in ag.CAPITAL])
    resto = [sum(V['municipio'][m][i] for m in T.MUN if U[m].get('z') and U[m]['z'] not in ag.CAPITAL) for i in range(nc)]
    ctl['zonass fuera de la capital=sus municipios'] = None if s is None else (s == resto)
    s = suma('arciprestazgo', T.unidades('arciprestazgo'))
    ctl['arciprestazgo=provincia'] = None if s is None else (s == V['provincia']['04'])
    D.setdefault('controles', {})['ambitos_propios'] = {'regla': 'suma de los recuentos; elec_ambitos.py (scripts/atlas-auditoria4)', **ctl}
    inf['controles'] = ctl
    informe[cid] = inf
    if '--escribe' in sys.argv:
        cab = open(f, encoding='utf-8').read(300)
        sep = (', ', ': ') if '": ' in cab else (',', ':')
        json.dump(D, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=sep)
for cid, inf in informe.items():
    print(cid, {k: (v if k == 'controles' else f"{v['con_valor']}/{v['no_procede']}/{v['sin_dato']}") for k, v in inf.items()})
json.dump(informe, open(os.path.join(RAIZ, 'informe_elec_ambitos.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1) if '--escribe' in sys.argv else None
