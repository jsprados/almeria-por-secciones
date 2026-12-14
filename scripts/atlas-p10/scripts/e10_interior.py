#!/usr/bin/env python3
"""P10 · e10_interior.py <sitio> <atlas-p11>
Sustituye las generales del IECA (g20160626, g20191110) por las cuatro generales del Ministerio del Interior por mesa (P11):
g20160626, g20190428, g20191110, g20230723. Conserva lo de autonómicas (P12) en manifiesto y elec.js.
- datos/elec/g*.json: copia de P11 + agregados propios (suma de municipios, niveles con origen elec «propio») + familias
  solo de las familias del manifiesto (las demás candidaturas compiten por su id); sin el bloque «comparativas» (ya no hay
  secciones comparativas: el Interior da todas las secciones).
- manifiesto: convocatorias, periodos, casado, familias (nombres y estados), categorías de efue, ficheros virtuales, fuente, pie, notas.
- js/elec.js: etiqueta de fuente de las generales = Ministerio del Interior.
Controles (se detiene si fallan): provincia = suma de municipios = suma de distritos = suma de secciones; municipio = suma de
sus secciones; cada nivel propio suma la provincia; secciones y distritos casan 100 % con su seccionado.
Idempotente."""
import sys, json, copy, re
from pathlib import Path
S, P11 = Path(sys.argv[1]), Path(sys.argv[2])
CONV = ['g20160626', 'g20190428', 'g20191110', 'g20230723']
SECC = {'g20160626': 2016, 'g20190428': 2019, 'g20191110': 2019, 'g20230723': 2024}
CORTA = {'g20160626': 'Generales 2016', 'g20190428': 'Generales abr. 2019', 'g20191110': 'Generales nov. 2019', 'g20230723': 'Generales 2023'}
LARGA = {'g20160626': 'las elecciones generales del 26 de junio de 2016', 'g20190428': 'las elecciones generales del 28 de abril de 2019',
         'g20191110': 'las elecciones generales del 10 de noviembre de 2019', 'g20230723': 'las elecciones generales del 23 de julio de 2023'}
FAMG = ['pp', 'psoe', 'vox', 'up', 'cs', 'mp', 'sumar']
ESTG = {  # estados de familia en las generales (comprobado contra la lista de candidaturas de cada fichero del Interior)
    ('mp', 'g20160626'): ('no_concurrio', 'no concurrió (no figura entre las candidaturas de Almería)'),
    ('mp', 'g20190428'): ('no_concurrio', 'no concurrió (no figura entre las candidaturas de Almería)'),
    ('mp', 'g20191110'): ('no_concurrio', 'no concurrió en Almería (no figura entre las candidaturas)'),
    ('mp', 'g20230723'): ('no_concurrio', 'no concurrió con candidatura propia (no figura entre las candidaturas de Almería)'),
    ('up', 'g20230723'): ('no_concurrio', 'no concurrió con candidatura propia; SUMAR se trata como familia aparte'),
    ('cs', 'g20230723'): ('no_concurrio', 'no concurrió (no figura entre las candidaturas de Almería)'),
    ('sumar', 'g20160626'): ('no_concurrio', 'no concurrió (no figura entre las candidaturas de Almería)'),
    ('sumar', 'g20190428'): ('no_concurrio', 'no concurrió (no figura entre las candidaturas de Almería)'),
    ('sumar', 'g20191110'): ('no_concurrio', 'no concurrió (no figura entre las candidaturas de Almería)'),
}
SINEQ = 'sin candidatura equivalente con fuente en las autonómicas'
M = json.loads((S / 'datos/manifiesto.json').read_text(encoding='utf-8'))
UJ = json.loads((S / 'datos/unidades.json').read_text(encoding='utf-8'))
EL = M['fuentes']['elec']
AUT = [c for c in EL['convocatorias'] if c['tipo'] != 'generales']
mun = {c: x for c, x in UJ['unidades'].items() if x['l'] == 'municipio'}
NIV = {n['id']: n for e in UJ['esquemas']['lista'] for n in e['niveles']}
PROP = [l for l, n in NIV.items() if n.get('origen', {}).get('elec') == 'propio']
ctl = {}

def geocodes(lv, y):
    G = json.loads((S / f'geo/{lv}_{y}.json').read_text(encoding='utf-8'))
    out = set()
    for f in G['features']:
        p = f['properties']
        out.add(str(p.get('c') or p.get('cod') or p.get('CUSEC') or p.get('id')))
    return out

for cid in CONV:
    D = json.loads((P11 / f'datos/elec/{cid}.json').read_text(encoding='utf-8'))
    V, n = D['valores'], len(D['campos'])
    for x in D['candidaturas']:
        if x.get('familia') not in FAMG: x['familia'] = None
    D.pop('comparativas', None)
    for k in ('secciones_en_comparativas', 'parciales'): assert k not in D, (cid, k)
    s = lambda d: [sum(v[i] for v in d.values()) for i in range(n)]
    prov = V['provincia']['04']
    assert s(V['municipio']) == prov and s(V['distrito']) == prov and s(V['seccion']) == prov, (cid, 'jerarquía provincia')
    assert set(V['municipio']) == set(mun), (cid, set(V['municipio']) ^ set(mun))
    bad = [m for m in V['municipio'] if [sum(v[i] for c, v in V['seccion'].items() if c[:5] == m) for i in range(n)] != V['municipio'][m]]
    assert not bad, (cid, 'municipio != suma de secciones', bad)
    badd = [d for d in V['distrito'] if [sum(v[i] for c, v in V['seccion'].items() if c[:7] == d) for i in range(n)] != V['distrito'][d]]
    assert not badd, (cid, 'distrito != suma de secciones', badd)
    for l in PROP:
        k = NIV[l]['clave']; A = {}
        for c, x in mun.items():
            t = A.setdefault(x[k], [0] * n)
            for i, v in enumerate(V['municipio'][c]): t[i] += v
        assert s(A) == prov, (cid, l)
        V[l] = dict(sorted(A.items())); D['origen'][l] = 'suma de municipios (agregado propio)'
    y = SECC[cid]; cas = {}
    for lv in ('seccion', 'distrito'):
        g = geocodes(lv, y); d = set(V[lv])
        assert d == g, (cid, lv, len(d - g), len(g - d), sorted(d - g)[:5], sorted(g - d)[:5])
        cas[lv] = len(d)
    ctl[cid] = {'censo': prov[0], 'votantes': prov[1], 'participacion': round(100 * prov[1] / prov[0], 2), 'secciones': cas['seccion'], 'distritos': cas['distrito'],
                'propios': {l: len(V[l]) for l in PROP}, 'familias': sorted({x['familia'] for x in D['candidaturas'] if x['familia']})}
    (S / f'datos/elec/{cid}.json').write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    ctl[cid]['D'] = D

# ---------- manifiesto
FUENTE_G = ('Generales (Congreso): Ministerio del Interior, resultados por mesa de la circunscripción de Almería (ficheros 02AAAAMM_MESA.zip del área '
            'de descargas de infoelectoral.interior.gob.es, aportados el 10 de diciembre de 2026 y comprobados por su huella SHA-256)')
EL['fuente'] = FUENTE_G + ('. Autonómicas: ' + EL['fuente'].split('Autonómicas:', 1)[1].strip() if 'Autonómicas:' in EL['fuente'] else '')
EL['pie'] = ('Elecciones: Ministerio del Interior, generales al Congreso de 2016, abril y noviembre de 2019 y 2023 por mesa, agregadas a sección' +
             ('; ' + EL['pie'].split('; ', 1)[1] if 'Junta de Andalucía' in EL['pie'] else '; sin voto CERA'))
gen = []
for cid in CONV:
    D = ctl[cid]['D']; pr = D['procedencia']
    gen.append({'id': cid, 'tipo': 'generales', 'fecha': D['convocatoria']['fecha'], 'fichero': f'datos/elec/{cid}.json',
                'fuente_fichero': f"Ministerio del Interior, {D['convocatoria']['resultado']['fuente'].split(', ', 1)[1]}",
                'aportado': '2026-12-10', 'seccionado': SECC[cid],
                'casado_txt': f"{ctl[cid]['secciones']} de {ctl[cid]['secciones']} secciones y {ctl[cid]['distritos']} de {ctl[cid]['distritos']} distritos casados"})
EL['convocatorias'] = gen + AUT
ORD = [c['id'] for c in sorted(EL['convocatorias'], key=lambda c: (c['tipo'] != 'generales', c['fecha']))]
EL['convocatorias'].sort(key=lambda c: ORD.index(c['id']))
for cid in CONV: M['periodos'][cid] = {'fecha': ctl[cid]['D']['convocatoria']['fecha'], 'corta': CORTA[cid], 'larga': LARGA[cid]}
M['periodos'] = dict(sorted(M['periodos'].items(), key=lambda kv: (kv[1]['fecha'] if kv[0] in ORD else '0' + kv[1]['fecha'])))
for lv in ('seccion', 'distrito'):
    C = EL['casado'][lv]
    for cid in CONV: C[cid] = {'seccionado': SECC[cid], 'fichero': f'geo/{lv}_{SECC[cid]}.json', 'ratio': 100.0}
    EL['casado'][lv] = {k: C[k] for k in ORD}
# familias: nombres de las generales desde las candidaturas del Interior; estados de las generales según ESTG
NOMS = {'sumar': ('SUMAR', 'SUMAR')}
fams = {f['id']: f for f in EL['familias']}
if 'sumar' not in fams:
    fams['sumar'] = {'id': 'sumar', 'nombre': 'SUMAR', 'sigla': 'SUMAR', 'nombres': [], 'estados': {c['id']: {'estado': 'sin_equivalencia', 'nota': SINEQ} for c in AUT}}
for fid in FAMG:
    f = fams[fid]
    f['nombres'] = [x for x in f['nombres'] if not x['conv'].startswith('g')]
    f['estados'] = {k: v for k, v in (f.get('estados') or {}).items() if not k.startswith('g')}
    for cid in CONV:
        cs = [x for x in ctl[cid]['D']['candidaturas'] if x['familia'] == fid]
        if cs: f['nombres'].append({'conv': cid, 'nombre': ' + '.join(x['nombre'] for x in cs)})
        elif (fid, cid) in ESTG: f['estados'][cid] = dict(zip(('estado', 'nota'), ESTG[(fid, cid)]))
        else: raise SystemExit(f'familia {fid} sin candidatura ni estado en {cid}')
    f['nombres'].sort(key=lambda x: ORD.index(x['conv']))
    f['estados'] = {k: f['estados'][k] for k in ORD if k in f['estados']}
EL['familias'] = [fams[k] for k in FAMG] + [f for k, f in fams.items() if k not in FAMG]
# ficheros virtuales
virt = [k for k, v in M['ficheros'].items() if v.get('virtual') == 'elec']
for k in ['ep' + f['id'] for f in EL['familias']]:
    if k not in M['ficheros']: M['ficheros'][k] = copy.deepcopy(M['ficheros']['eppp']); virt.append(k)
for k in virt:
    F = M['ficheros'][k]; F['periodos'] = [{'id': c} for c in ORD]; F['consulta'] = '2026-12-10'; F['aportado'] = '2026-12-10'
    if k == 'efue': F['categorias'] = [{'id': f['id'], 'nombre': f['sigla']} for f in EL['familias']]
# notas: fuera las del IECA, dentro las del Interior; las de autonómicas se conservan
EL['notas'] = [x for x in EL['notas'] if not (x.startswith('Generales') or re.search(r'IECA|«Resto»|comparativ|01-06', x))]
NG = [
    'Generales: el Ministerio del Interior publica los resultados por mesa; el valor de cada sección es la suma de sus mesas, y el municipio y la provincia son los que publica el Interior para esos niveles, que coinciden con la suma de las secciones en las cuatro convocatorias.',
    'Generales: el Interior no publica resultados por distrito censal; el valor de distrito es la suma de sus secciones (agregado propio).',
    'Generales: el censo es el censo electoral del INE que acompaña a cada mesa (el mismo que publica el IECA); el voto de residentes ausentes (CERA) no se asigna a ninguna unidad territorial y el total provincial lo excluye.',
    'Generales de 2016 y de noviembre de 2019: contrastadas con las exportaciones del IECA por seccionado comparativo, sin diferencias en censo, votantes, blancos, nulos ni votos por fuerza en las secciones comunes.',
    'Generales de 2023: se dibujan con el seccionado de 2024, que casa todas sus secciones (el de 2023 casa el 99,35 %).',
    'Generales: SUMAR (2023) se compara como familia propia, separada de Unidos Podemos / Unidas Podemos. Las demás candidaturas sin familia compiten por su nombre en la fuerza más votada.',
]
EL['notas'] = NG + EL['notas']
(S / 'datos/manifiesto.json').write_text(json.dumps(M, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
# elec.js: rótulo de fuente de las generales
J = (S / 'js/elec.js').read_text(encoding='utf-8')
J = J.replace("generales:['IECA','Elecciones (IECA)']", "generales:['Ministerio del Interior','Elecciones (Ministerio del Interior)']")
assert "generales:['Ministerio del Interior'" in J
(S / 'js/elec.js').write_text(J, encoding='utf-8')
# distrito de las generales = suma de secciones: el rótulo de origen depende del tipo de elección
EL['origen_tipo'] = {'generales': {'distrito': 'suma'}}
(S / 'datos/manifiesto.json').write_text(json.dumps(M, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
a, b = "get per(){", "get orig(){return (EL.origen_tipo||{})[ETIPO]||null},get per(){"
if b not in J: assert J.count(a) == 1; J = J.replace(a, b)
(S / 'js/elec.js').write_text(J, encoding='utf-8')
T = (S / 'js/datos.js').read_text(encoding='utf-8')
a, b = "orig=(s,lv)=>LV[lv]?.origen?.[s.g]", "orig=(s,lv)=>s.orig?.[lv]??LV[lv]?.origen?.[s.g]"
if b not in T: assert T.count(a) == 1; T = T.replace(a, b)
(S / 'js/datos.js').write_text(T, encoding='utf-8')
for c in ctl: ctl[c].pop('D')
print(json.dumps(ctl, ensure_ascii=False, indent=1))
json.dump(ctl, open(Path(sys.argv[0]).resolve().parents[1] / 'trabajo/e10_control.json', 'w'), ensure_ascii=False, indent=1)
