#!/usr/bin/env python3
"""P10 · e11_otros.py <sitio> <atlas-p11> <id> [<id> ...]
Integra en el borrador las convocatorias del Interior que no son Congreso (Senado, municipales, europeas), tras e10_interior.py.
- Copia datos/elec/<id>.json de P11, asigna familias (solo pp, psoe, vox, cs, up, sumar, con la regla declarada abajo), añade
  agregados propios (suma de municipios) y bloques sin_dato para lo que no tiene valor (distritos sin secciones con valor;
  europeas 2024 sin sección ni distrito).
- Controles (se detiene si fallan): provincia = suma de municipios en todos los campos; municipio = suma de sus secciones salvo
  municipios con secciones en sin_dato; distrito = suma de sus secciones; secciones y distritos (con valor o sin_dato) = seccionado.
- Manifiesto: convocatorias, periodos, casado, familias (nombres y estados), ficheros virtuales, notas. elec.js: rótulos de fuente.
Idempotente."""
import sys, json, re
from pathlib import Path
S, P11, IDS = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
TIPN = {'s': 'Senado', 'm': 'Municipales', 'e': 'Europeas'}
LARGA = {'s': 'las elecciones al Senado del {}', 'm': 'las elecciones municipales del {}', 'e': 'las elecciones al Parlamento Europeo del {}'}
MES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
fl = lambda f: f'{int(f[8:])} de {MES[int(f[5:7]) - 1]} de {f[:4]}'
# familias por siglas literales de la fuente. Regla: equivalencia entre tipos solo para PP, PSOE, VOX y Cs (confirmada por Juanse para
# autonómicas) y para las candidaturas que se llaman literalmente SUMAR o Unidos/Unidas Podemos; lo demás, sin equivalencia.
SIG = {'PP': 'pp', 'PSOE': 'psoe', 'PSOE-A': 'psoe', 'VOX': 'vox', 'CS': 'cs', "C'S": 'cs', 'SUMAR': 'sumar', 'SUMAR ANDALUCÍA': 'sumar'}
NOMUP = re.compile(r'^UNID[AO]S PODEMOS')
NC = 'no concurrió (no figura entre las candidaturas de Almería)'
SE = {'m': 'sin candidatura equivalente: en las municipales las candidaturas son locales y su composición cambia entre municipios',
      'e': 'sin candidatura equivalente con fuente en las europeas', 's': NC}
M = json.loads((S / 'datos/manifiesto.json').read_text(encoding='utf-8'))
UJ = json.loads((S / 'datos/unidades.json').read_text(encoding='utf-8'))
EL = M['fuentes']['elec']
mun = {c: x for c, x in UJ['unidades'].items() if x['l'] == 'municipio'}
NIV = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
PROP = [l for l, n in NIV.items() if n.get('origen', {}).get('elec') == 'propio']
def geocodes(lv, y):
    return {str(f['properties']['c']) for f in json.loads((S / f'geo/{lv}_{y}.json').read_text(encoding='utf-8'))['features']}
ctl, NUEVAS = {}, []
for cid in IDS:
    t = cid[0]
    D = json.loads((P11 / f'datos/elec/{cid}.json').read_text(encoding='utf-8'))
    V, n = D['valores'], len(D['campos'])
    y = D['procedencia']['casado']['seccionado']
    for x in D['candidaturas']:
        s = (x.get('siglas') or '').upper().strip()
        x['familia'] = SIG.get(s) or ('up' if NOMUP.match(x['nombre'].upper()) else None)
    fams = {x['familia'] for x in D['candidaturas'] if x['familia']}
    assert len([x for x in D['candidaturas'] if x['familia']]) == len(fams), (cid, 'dos candidaturas en una familia')
    sm = lambda d: [sum(v[i] for v in d.values()) for i in range(n)]
    prov = V['provincia']['04']
    assert sm(V['municipio']) == prov, (cid, 'provincia != suma de municipios', [(D['campos'][i], prov[i], sm(V['municipio'])[i]) for i in range(n) if prov[i] != sm(V['municipio'])[i]])
    assert set(V['municipio']) == set(mun), (cid, set(V['municipio']) ^ set(mun))
    SD = D.setdefault('sin_dato', {}) if ('seccion' in V or D.get('sin_dato')) else {}
    if 'seccion' in V:
        sds = set(SD.get('seccion', {}))
        bad = [m for m in V['municipio'] if not any(c[:5] == m for c in sds) and
               [sum(v[i] for c, v in V['seccion'].items() if c[:5] == m) for i in range(n)] != V['municipio'][m]]
        assert not bad, (cid, 'municipio != suma de secciones', bad)
        # distritos sin valor porque todas sus secciones están en sin_dato
        for c in sorted(sds):
            d7 = c[:7]
            if d7 not in V['distrito'] and d7 not in SD.get('distrito', {}): SD.setdefault('distrito', {})[d7] = 'sus secciones no tienen valor: ' + SD['seccion'][c]
        badd = [d for d in V['distrito'] if [sum(v[i] for c, v in V['seccion'].items() if c[:7] == d) for i in range(n)] != V['distrito'][d]]
        assert not badd, (cid, 'distrito != suma de secciones', badd)
        for lv in ('seccion', 'distrito'):
            g = geocodes(lv, y); d = set(V[lv]) | set(SD.get(lv, {}))
            assert d == g and not (set(V[lv]) & set(SD.get(lv, {}))), (cid, lv, sorted(d - g)[:5], sorted(g - d)[:5])
    else:
        # europeas 2024: solo municipio y provincia
        mot = (f'el Interior da este resultado por mesa, pero casa solo el {D["procedencia"]["casado"]["ratio"]:.1f} % de las secciones con el seccionado de {y} '
               'y el seccionado vigente el día de la elección (2025) no está cargado: no se publica por sección ni por distrito')
        mot = mot.replace('.', ',', 1)
        for lv in ('seccion', 'distrito'): SD[lv] = {c: mot for c in sorted(geocodes(lv, y))}
        D['sin_dato'] = SD
    for l in PROP:
        k = NIV[l]['clave']; A = {}
        for c, x in mun.items():
            tt = A.setdefault(x[k], [0] * n)
            for i, v in enumerate(V['municipio'][c]): tt[i] += v
        assert sm(A) == prov, (cid, l)
        V[l] = dict(sorted(A.items())); D['origen'][l] = 'suma de municipios (agregado propio)'
    (S / f'datos/elec/{cid}.json').write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    ctl[cid] = {'censo': prov[0], 'votantes': prov[1], 'participacion': round(100 * prov[1] / prov[0], 2), 'seccionado': y,
                'secciones': len(V.get('seccion', {})), 'sin_dato': {k: len(v) for k, v in SD.items()}, 'familias': sorted(fams)}
    NUEVAS.append((cid, D, fams))

# ---------- manifiesto
pres = {c['id'] for c in EL['convocatorias']}
for cid, D, fams in NUEVAS:
    t = cid[0]; f = D['convocatoria']['fecha']; y = D['procedencia']['casado']['seccionado']; zz = D['convocatoria']['resultado']['fuente']
    ent = {'id': cid, 'tipo': D['convocatoria']['tipo'], 'fecha': f, 'fichero': f'datos/elec/{cid}.json',
           'fuente_fichero': 'Ministerio del Interior, ' + zz.split(', ', 1)[1], 'aportado': '2026-12-10', 'seccionado': y,
           'casado_txt': (f"{ctl[cid]['secciones']} secciones con valor" + (f" y {ctl[cid]['sin_dato'].get('seccion', 0)} sin valor, de las del seccionado"
                          if ctl[cid]['sin_dato'].get('seccion') else ' de las del seccionado; casado 100 %')) if ctl[cid]['secciones'] else
                         f"solo municipio y provincia: casa el {str(D['procedencia']['casado']['ratio']).replace('.', ',')} % de las secciones con el seccionado de {y}"}
    EL['convocatorias'] = [c for c in EL['convocatorias'] if c['id'] != cid] + [ent]
    M['periodos'][cid] = {'fecha': f, 'corta': f'{TIPN[t]} {f[:4]}', 'larga': LARGA[t].format(fl(f))}
    for lv in ('seccion', 'distrito'): EL['casado'][lv][cid] = {'seccionado': y, 'fichero': f'geo/{lv}_{y}.json', 'ratio': D['procedencia']['casado']['ratio']}
    for fa in EL['familias']:
        fa['nombres'] = [x for x in fa['nombres'] if x['conv'] != cid]; fa['estados'].pop(cid, None)
        cs = [x for x in D['candidaturas'] if x['familia'] == fa['id']]
        if cs: fa['nombres'].append({'conv': cid, 'nombre': cs[0]['nombre']})
        else: fa['estados'][cid] = {'estado': 'no_concurrio' if t == 's' or fa['id'] in ('pp', 'psoe', 'vox', 'cs') else 'sin_equivalencia',
                                    'nota': NC if t == 's' or fa['id'] in ('pp', 'psoe', 'vox', 'cs') else SE[t]}
# dos convocatorias del mismo tipo y año: el mes en el rótulo corto, como en las generales
AB = ['ene.', 'feb.', 'mar.', 'abr.', 'may.', 'jun.', 'jul.', 'ago.', 'sep.', 'oct.', 'nov.', 'dic.']
for cid, D, fams in NUEVAS:
    f = D['convocatoria']['fecha']
    if [c for c in M['periodos'] if c[0] == cid[0] and c[1:5] == cid[1:5] and c != cid]:
        M['periodos'][cid]['corta'] = f'{TIPN[cid[0]]} {AB[int(f[5:7]) - 1]} {f[:4]}'
# orden: por tipo (generales, senado, autonómicas, municipales, europeas) y fecha
TO = ['generales', 'senado', 'autonomicas', 'municipales', 'europeas']
EL['convocatorias'].sort(key=lambda c: (TO.index(c['tipo']), c['fecha']))
ORD = [c['id'] for c in EL['convocatorias']]
for lv in ('seccion', 'distrito'): EL['casado'][lv] = {k: EL['casado'][lv][k] for k in ORD}
M['periodos'] = dict(sorted(M['periodos'].items(), key=lambda kv: (kv[1]['fecha'] if kv[0] in ORD else '0' + kv[1]['fecha'])))
for fa in EL['familias']:
    fa['nombres'].sort(key=lambda x: ORD.index(x['conv'])); fa['estados'] = {k: fa['estados'][k] for k in ORD if k in fa['estados']}
for k, F in M['ficheros'].items():
    if F.get('virtual') == 'elec': F['periodos'] = [{'id': c} for c in ORD]
# notas por tipo (se reescriben enteras)
EL['notas'] = [x for x in EL['notas'] if not x.startswith(('Senado', 'Municipales', 'Europeas', 'Tipos de elección: Senado'))]
NN = {
 's': ['Senado: cada elector vota hasta tres senadores; el voto de cada candidatura es el de su senador más votado en la provincia, el mismo en todas las unidades, '
       'para que los niveles sumen (decidido por Juanse). El porcentaje se calcula sobre los votos válidos que publica el Interior.'],
 'm': ['Municipales: cada municipio elige su propio ayuntamiento y las candidaturas son locales; se agrupan por su cabecera provincial de acumulación, como en el '
       'total provincial del Interior. Solo PP, PSOE, VOX y Cs se comparan con otras elecciones. En los municipios de menos de 250 habitantes (listas abiertas) la sección, '
       'única, toma el total municipal; los porcentajes usan los votos válidos que publica el Interior.',
       'Municipales de 2023: las secciones de Fiñana y Garrucha y sus distritos figuran sin valor porque las mesas del Interior no suman el resultado municipal '
       'publicado; los dos municipios sí tienen valor.'],
 'e': ['Europeas de 2019: la provincia sin CERA es la suma de los municipios publicados (472.077 electores); el fichero provincial del Interior, menos el censo de las mesas CERA, da 472.085, una diferencia de 8 que la fuente no explica.',
       'Europeas de 2024: solo municipio y provincia; las secciones del día de la elección no casan con ningún seccionado cargado (el de 2024 casa el 98,3 %).'],
}
for t in sorted({c[0] for c in IDS}, key='sme'.index): EL['notas'] += NN[t]
# Senado de 2016 y 2019: corrección de formato de P11
for cid, D, fams in NUEVAS:
    for c in D['procedencia'].get('correcciones', []):
        if 'alinead' in c and cid.startswith('s'):
            x = f'Senado de {fl(D["convocatoria"]["fecha"])}: {c[0].lower() + c[1:]}'
            if x not in EL['notas']: EL['notas'].append(x)
(S / 'datos/manifiesto.json').write_text(json.dumps(M, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
J = (S / 'js/elec.js').read_text(encoding='utf-8')
a = "const ETFU={generales:['Ministerio del Interior','Elecciones (Ministerio del Interior)'],"
b = a + "senado:['Ministerio del Interior','Elecciones (Ministerio del Interior)'],municipales:['Ministerio del Interior','Elecciones (Ministerio del Interior)'],europeas:['Ministerio del Interior','Elecciones (Ministerio del Interior)'],"
if b not in J: assert J.count(a) == 1; J = J.replace(a, b)
# candidaturas sin familia en la fuerza más votada: id calificado por convocatoria (los ids del Interior se repiten entre convocatorias) y su sigla como rótulo
a = "const id=x.familia||x.id;"
b = "const id=x.familia||(CATN[ECONV[i]+':'+x.id]??=(x.siglas||x.nombre),ECONV[i]+':'+x.id);"
if b not in J: assert J.count(a) == 1; J = J.replace(a, b)
(S / 'js/elec.js').write_text(J, encoding='utf-8')
print(json.dumps(ctl, ensure_ascii=False))
json.dump(ctl, open(Path(sys.argv[0]).resolve().parents[1] / 'trabajo/e11_control.json', 'w'), ensure_ascii=False, indent=1)
