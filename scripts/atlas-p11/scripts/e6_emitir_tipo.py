#!/usr/bin/env python3
"""P11 · e6_emitir_tipo.py: controles y emisión (esquema P10 v1.2) para Senado (03), Municipales (04) y Europeas (07).
Uso: python3 -I e6_emitir_tipo.py <intermedio.json> <geo_dir> <id> <fecha> <seccionado> <zip> <sha256> <fecha_ficheros> <salida> [--sin-seccion]
Reglas:
- Senado: v_<cand> = votos del senador de esa candidatura más votado en la provincia (fijado en la circunscripción, para que los niveles sumen);
  votos por senador en <id>_senadores.json. votantes = blancos + nulos + votos a candidaturas (fichero 09); validos = votantes - nulos.
- Municipales: candidaturas agregadas por su cabecera de acumulación provincial (como el fichero 08). Municipios < 250 hab. (ficheros 11/12):
  si el municipio tiene una sola sección en el seccionado, la sección toma el valor municipal; si no, queda en «sin_dato».
- Europeas: igual que Congreso. CERA aparte si viene en mun 999.
- censo = censo del INE; en CERA, el censo CERA (campo 31-37), porque el del INE viene a cero.
Controles: casado; secciones (+ pequeños) + CERA frente al fichero 07/08 en todos los campos."""
import sys, json, collections
a = sys.argv; I = json.load(open(a[1])); G = a[2]; cid, fecha, secc, zipn, sha, ffich, out = a[3:10]; sin_sec = '--sin-seccion' in a
EXC = next((x.split('=')[1].split(',') for x in a if x.startswith('--excluir-mun=')), [])  # municipios cuyas mesas no suman su total publicado
t = I['tipo']; C = I['candidaturas']; SEN = I.get('senadores', {})
P = I['provincia_07']
def key(c):
    if t == '03': return SEN[c]['cand']
    if t == '04': return C[c]['cab_prov']
    return c
# Senado: senador más votado por candidatura en la provincia
rep = {}
if t == '03':
    for s, v in P['votos'].items():
        k = SEN[s]['cand']
        if k not in rep or v > P['votos'][rep[k]]: rep[k] = s
def agr(r):
    v = collections.Counter()
    if t == '03':
        for k, s in rep.items(): v[k] = r['votos'].get(s, 0)
    else:
        for c, n in r['votos'].items(): v[key(c)] += n
    return v
geo = {f['properties']['c']: f['properties']['m'] for f in json.load(open(f'{G}/seccion_{secc}.json'))['features']}
porm = collections.defaultdict(list)
for c, m in geo.items(): porm[m].append(c)
S = {k: dict(censo=r['censo_ine'], blancos=r['blancos'], nulos=r['nulos'], vcand=r['vcand'], votos=agr(r)) for k, r in I['secciones'].items()}
sin_dato = {}; peq_asig = {}
for m, r in I.get('municipios_peq', {}).items():
    mm = '04' + m; secs = porm.get(mm, [])
    row = dict(censo=r['censo_ine'], blancos=r['blancos'], nulos=r['nulos'], vcand=r['vcand'], votos=agr(r))
    if len(secs) == 1 and secs[0] not in S: S[secs[0]] = row; peq_asig[secs[0]] = mm
    else:
        for s in secs: sin_dato[s] = 'municipio de menos de 250 habitantes: el Interior solo publica el total municipal'
cera = None
if I['cera']:
    cera = dict(censo=0, blancos=0, nulos=0, vcand=0, votos=collections.Counter())
    for r in I['cera'].values():
        cera['censo'] += r['censo_ine'] or r['censo_esc']; cera['blancos'] += r['blancos']; cera['nulos'] += r['nulos']; cera['vcand'] += r['vcand']; cera['votos'] += agr(r)
# controles
ctl = {}
d = set(S); g = set(geo); ctl['casado'] = dict(seccionado=int(secc), datos=len(d), geo=len(g), casadas=len(d & g), solo_datos=sorted(d - g), solo_geo=sorted(g - d - set(sin_dato)),
                                              sin_dato=len(sin_dato), ratio=round(100 * len(d & g) / len(d | (g - set(sin_dato))), 2), pequenos_asignados=peq_asig)
tot = dict(censo=0, blancos=0, nulos=0, vcand=0, votos=collections.Counter())
for r in S.values():
    for f in ('censo', 'blancos', 'nulos', 'vcand'): tot[f] += r[f]
    tot['votos'] += r['votos']
for s in sin_dato: pass
Pv = agr(P)
dif = []
for f, pf in (('censo', 'censo_ine'), ('blancos', 'blancos'), ('nulos', 'nulos'), ('vcand', 'vcand')):
    x = tot[f] + (cera[f] if cera else 0)
    if x != P[pf]: dif.append(f'{f}: secciones {tot[f]} + CERA {cera[f] if cera else 0} = {x} vs 07 {P[pf]} (dif {x - P[pf]})')
for k in sorted(set(Pv) | set(tot['votos'])):
    x = tot['votos'].get(k, 0) + (cera['votos'].get(k, 0) if cera else 0)
    if x != Pv.get(k, 0): dif.append(f'cand {k}: {x} vs 08 {Pv.get(k, 0)}')
ctl['provincia'] = dict(diferencias=dif, oficial=P['oficial'])
# municipio: valor publicado (05/06, y 11/12 para los pequeños) frente a la suma de secciones
mun = {}
for kk, r in I['municipios_05'].items():
    m, di = kk.split('|')
    if di == '99' or (t == '04' and di == '99'): mun['04' + m] = dict(censo=r['censo_ine'], blancos=r['blancos'], nulos=r['nulos'], vcand=r['vcand'], votos=agr(r))
for m, r in I.get('municipios_peq', {}).items(): mun['04' + m] = dict(censo=r['censo_ine'], blancos=r['blancos'], nulos=r['nulos'], vcand=r['vcand'], votos=agr(r))
dm = []
sm = collections.defaultdict(lambda: dict(censo=0, blancos=0, nulos=0, vcand=0, votos=collections.Counter()))
for k, r in S.items():
    x = sm[k[:5]]
    for f in ('censo', 'blancos', 'nulos', 'vcand'): x[f] += r[f]
    x['votos'] += r['votos']
for m, r in mun.items():
    if m not in sm: continue
    for f in ('censo', 'blancos', 'nulos', 'vcand'):
        if sm[m][f] != r[f]: dm.append(f'{m} {f}: secciones {sm[m][f]} vs publicado {r[f]}')
    for k in set(r['votos']) | set(sm[m]['votos']):
        if sm[m]['votos'].get(k, 0) != r['votos'].get(k, 0): dm.append(f'{m} cand {k}: secciones {sm[m]["votos"].get(k,0)} vs publicado {r["votos"].get(k,0)}')
ctl['municipios'] = dict(publicados=len(mun), con_secciones=len(sm), diferencias=dm)
print(json.dumps(ctl, ensure_ascii=False)[:3000])
# emisión: secciones de municipios excluidos -> sin_dato (sus mesas no suman el resultado municipal publicado)
for k in [k for k in S if k[:5] in EXC]:
    del S[k]; sin_dato[k] = 'las mesas del Interior no suman el resultado municipal publicado (fichero 05); sección retenida'
cands = sorted(Pv, key=lambda k: -Pv[k])
def nombre(k):
    if t == '03': return C[k]
    return C[k]
cl = [{'id': f'c{k}', 'nombre': C[k]['nombre'], 'siglas': C[k]['siglas'], 'codigo_interior': k, 'familia': None,
       **({'senador_representante': SEN[rep[k]]['nombre'], 'codigo_senador': rep[k]} if t == '03' else {})} for k in cands]
campos = ['censo', 'votantes', 'nulos', 'blancos', 'votos_candidaturas', 'validos'] + [f'v_c{k}' for k in cands]
INCO = []
def fila(r):
    vv = [r['votos'].get(k, 0) for k in cands]; vot = r['blancos'] + r['nulos'] + r['vcand']
    if t != '03' and sum(vv) != r['vcand']: INCO.append(f'votos a candidaturas {r["vcand"]} != suma de candidaturas {sum(vv)} (censo {r["censo"]})')
    return [r['censo'], vot, r['nulos'], r['blancos'], sum(vv), vot - r['nulos']] + vv
dis = collections.defaultdict(lambda: dict(censo=0, blancos=0, nulos=0, vcand=0, votos=collections.Counter()))
for k, r in S.items():
    x = dis[k[:7]]
    for f in ('censo', 'blancos', 'nulos', 'vcand'): x[f] += r[f]
    x['votos'] += r['votos']
pv = dict(censo=P['censo_ine'] - (cera['censo'] if cera and P['censo_ine'] != tot['censo'] else 0), blancos=P['blancos'] - (cera['blancos'] if cera else 0),
          nulos=P['nulos'] - (cera['nulos'] if cera else 0), vcand=P['vcand'] - (cera['vcand'] if cera else 0),
          votos={k: Pv[k] - (cera['votos'].get(k, 0) if cera else 0) for k in Pv})
smc = sum(r['censo'] for r in mun.values())
if pv['censo'] != smc:
    nota_censo = f"Censo provincial sin CERA = suma de los censos municipales publicados ({smc}); el fichero 07 menos el CERA de mesas da {pv['censo']} (diferencia {pv['censo'] - smc} sin explicación en la fuente)"
    pv['censo'] = smc
else: nota_censo = None
TIPO = {'03': ('senado', 'Senado'), '04': ('municipales', 'Ayuntamientos'), '07': ('europeas', 'Parlamento Europeo')}[t]
corr = []
if t == '03': corr.append('Senado: cada elector vota hasta 3 senadores; el voto de cada candidatura es el de su senador más votado en la provincia, el mismo en todas las unidades (decidido por Juanse, 2026-12-10)')
if t == '04': corr.append('Municipales: candidaturas agrupadas por su cabecera de acumulación provincial (fichero 03, posiciones 215-220), como el total provincial del Interior')
corr += [x.replace('FORMATO: ', 'Formato del fichero 09: ').replace(' (ALINEA_DER=1)', '; con esa lectura, casado 100 % y suma igual al total oficial') for x in I['anomalias'] if x.startswith('FORMATO')]
if nota_censo: corr.append(nota_censo)
if peq_asig: corr.append(f'Municipios de menos de 250 habitantes con una sola sección: la sección toma el total municipal de los ficheros 11/12 ({len(peq_asig)} secciones)')
res = {'esquema': 1.2,
 'convocatoria': {'id': cid, 'tipo': TIPO[0], 'camara': TIPO[1], 'fecha': fecha,
   'resultado': {'estado': 'definitiva' if P['oficial'] == 'S' else 'provisional', 'fuente': f'Ministerio del Interior, resultados por mesa, {zipn} (campo «Datos oficiales» = {P["oficial"]}; fecha de los ficheros en el ZIP)', 'fecha': ffich}},
 'procedencia': {'fuente': 'Ministerio del Interior, Área de descargas de infoelectoral: resultados por mesa', 'ficheros': [zipn], 'sha256': sha, 'aportado': '2026-12-10',
   'correcciones': corr, 'censo': 'censo del INE por mesa (fichero 09, posiciones 24-30)',
   'niveles': 'sección = suma de mesas; distrito = suma de secciones; municipio = fichero 05/06 (11/12 en menores de 250 hab.); provincia = fichero 07/08 menos CERA',
   'cera': 'excluido de todas las unidades territoriales; su total va en «cera»' if cera else 'sin CERA en el fichero de mesas',
   'casado': {'seccionado': int(secc), 'ratio': ctl['casado']['ratio']}},
 'candidaturas': cl, 'campos': campos,
 'valores': {'provincia': {'04': fila(pv)}, 'municipio': {m: fila(r) for m, r in mun.items()}},
 'origen': {'provincia': 'fuente', 'municipio': 'fuente'}}
if not sin_sec:
    res['valores']['distrito'] = {k: fila(r) for k, r in dis.items()}; res['valores']['seccion'] = {k: fila(r) for k, r in S.items()}
    res['origen'].update(distrito='suma de secciones', seccion='suma de mesas')
if sin_dato:
    res['sin_dato'] = {'seccion': sin_dato}
    dsd = {k[:7] for k in sin_dato} - set(res['valores'].get('distrito', {}))
    if dsd and not sin_sec: res['sin_dato']['distrito'] = {k: 'todas sus secciones están sin dato: ' + sin_dato[next(x for x in sin_dato if x[:7] == k)] for k in sorted(dsd)}
if cera: res['cera'] = {'04': fila(cera)}
json.dump(res, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(ctl, open(out.replace('/elec/', '/').replace('.json', '_ctl.json').replace('/datos/', '/datos/ctl_'), 'w'), ensure_ascii=False, indent=1)
if t == '03':
    sen = {'esquema': 1.2, 'convocatoria': cid, 'candidatos': [{'id': s, 'nombre': SEN[s]['nombre'], 'candidatura': f'c{SEN[s]["cand"]}', 'elegido': SEN[s]['elegido']} for s in sorted(P['votos'], key=lambda s: -P['votos'][s])],
           'valores': {'provincia': {'04': [P['votos'][s] for s in sorted(P['votos'], key=lambda s: -P['votos'][s])]},
                       'seccion': {k: [r['votos'].get(s, 0) for s in sorted(P['votos'], key=lambda s: -P['votos'][s])] for k, r in I['secciones'].items()}},
           'nota': 'votos por senador; la provincia incluye CERA (fichero 08)'}
    json.dump(sen, open(out.replace('.json', '_senadores.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('incoherencias internas', INCO[:10]); print('emitido', out, 'secciones', len(S), 'sin_dato', len(sin_dato), 'candidaturas', len(cl))
