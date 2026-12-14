#!/usr/bin/env python3
"""P11 · e2_interior.py: lee los ficheros por mesa del Ministerio del Interior (Congreso) de la provincia 04.
Uso: python3 -I e2_interior.py <dir_con_DAT> <AAMM> <salida_json_intermedio> [tipo: 02 Congreso | 03 Senado | 04 Municipales | 07 Europeas]
Senado: en 09/10/06/08 el código de candidatura es el del senador (prov+distrito+orden); se traduce a candidatura con el fichero 04 y se guardan también los votos por senador.
Municipales: los municipios de menos de 250 habitantes no vienen por mesa; se leen de 11/12 (solo municipio).
Diseño de registros: FICHEROS.doc del propio ZIP (posiciones 1-based inclusivas).
Salida intermedia (no es aún el fichero de P10): mesas, secciones, CERA, municipios (05), provincia (07/08), candidaturas (03).
"""
import sys, json, collections
PROV = '04'
def rd(path):
    with open(path, 'rb') as fh:
        for n, raw in enumerate(fh, 1):
            yield n, raw.rstrip(b'\r\n').decode('latin-1')
def F(s, a, b): return s[a-1:b]
def N(s, a, b):
    v = F(s, a, b)
    if not v.strip().isdigit(): raise ValueError(f'campo no numérico {a}-{b}: {v!r}')
    return int(v)
def chk_len(path, L, rec):
    if len(rec[1]) != L: raise SystemExit(f'ANOMALIA formato {path} línea {rec[0]}: longitud {len(rec[1])} != {L}: {rec[1]!r}')

import os
ALINEA_DER = os.environ.get('ALINEA_DER') == '1'  # Senado 2016-2019: código de sección « NNN» alineado a la derecha, contra FICHEROS.doc
nder = [0]
def main(d, aamm, out, t='02'):
    f = lambda nn: f'{d}/{nn}{t}{aamm}.DAT'
    # 03 candidaturas
    cand = {}
    for rec in rd(f('03')):
        chk_len(f('03'), 232, rec); s = rec[1]
        cand[F(s,9,14)] = {'siglas': F(s,15,64).strip(), 'nombre': F(s,65,214).strip(),
                           'cab_prov': F(s,215,220), 'cab_aut': F(s,221,226), 'cab_nac': F(s,227,232)}
    sen = {}
    if t == '03':
        for rec in rd(f('04')):
            s = rec[1]
            if F(s,10,11) == PROV: sen[PROV + F(s,12,12) + F(s,13,15)] = dict(cand=F(s,16,21), nombre=' '.join(x.strip() for x in (F(s,26,50), F(s,51,75), F(s,76,100))), elegido=F(s,120,120))
        if not sen: raise SystemExit('ANOMALIA: Senado sin candidatos de la provincia en 04')
    def tc(c):
        if t != '03': return c
        if c not in sen: raise SystemExit(f'ANOMALIA: senador {c} sin fila en 04')
        return c
    # 09 mesas (comunes)
    mesas = {}; cera = None; anom = []
    for rec in rd(f('09')):
        chk_len(f('09'), 101, rec); s = rec[1]
        if F(s,12,13) != PROV: continue
        if F(s,1,8) != t+'20'+aamm: anom.append(f'09 l{rec[0]} cabecera {F(s,1,8)}')
        mun, dis, sec, mesa = F(s,14,16), F(s,17,18), F(s,19,22), F(s,23,23)
        if ALINEA_DER and sec[0] == ' ' and sec[1:].isdigit(): sec = sec[1:] + ' '; nder[0] += 1
        r = dict(censo_ine=N(s,24,30), censo_esc=N(s,31,37), cere=N(s,38,44), vot_cere=N(s,45,51),
                 av1=N(s,52,58), av2=N(s,59,65), blancos=N(s,66,72), nulos=N(s,73,79), vcand=N(s,80,86),
                 afirm=N(s,87,93), neg=N(s,94,100), oficial=F(s,101,101), votos={})
        key = (mun, dis, sec, mesa)
        if key in mesas: anom.append(f'09 l{rec[0]} mesa duplicada {key}')
        mesas[key] = r
    # 10 mesas (candidaturas)
    nv = 0
    for rec in rd(f('10')):
        chk_len(f('10'), 36, rec); s = rec[1]
        if F(s,12,13) != PROV: continue
        sc = F(s,19,22)
        if ALINEA_DER and sc[0] == ' ' and sc[1:].isdigit(): sc = sc[1:] + ' '
        key = (F(s,14,16), F(s,17,18), sc, F(s,23,23))
        if key not in mesas: anom.append(f'10 l{rec[0]} mesa sin registro 09 {key}'); continue
        c = tc(F(s,24,29)); v = N(s,30,36)
        if t != '03' and c not in cand: anom.append(f'10 l{rec[0]} candidatura desconocida {c}')
        mesas[key]['votos'][c] = mesas[key]['votos'].get(c, 0) + v; nv += 1
    # coherencia interna por mesa: vcand = suma votos
    for k, r in mesas.items():
        sv = sum(r['votos'].values())
        if t != '03' and sv != r['vcand']: anom.append(f'mesa {k}: votos a candidaturas {r["vcand"]} != suma 10 {sv}')
    # sumas por sección (CUSEC = prov+mun+dis+sec[0:3]); CERA = mun 999
    sec = collections.OrderedDict(); ceras = {}
    for (mun, dis, s4, mesa), r in sorted(mesas.items()):
        if mun == '999':
            ceras[f'{dis}'] = r; continue
        if s4[3] != ' ': anom.append(f'sección con sufijo {mun}{dis}{s4!r} mesa {mesa}')
        cusec = PROV + mun + dis + s4[:3]
        a = sec.setdefault(cusec, dict(mesas=0, censo_ine=0, censo_esc=0, cere=0, vot_cere=0, blancos=0, nulos=0, vcand=0, votos=collections.Counter()))
        a['mesas'] += 1
        for k2 in ('censo_ine','censo_esc','cere','vot_cere','blancos','nulos','vcand'): a[k2] += r[k2]
        a['votos'].update(r['votos'])
    # 05 municipios y distritos (comunes) y 06 (candidaturas)
    mun5 = {}
    for rec in rd(f('05')):
        chk_len(f('05'), 233, rec); s = rec[1]
        if F(s,12,13) != PROV: continue
        mun5[(F(s,14,16), F(s,17,18))] = dict(nombre=F(s,19,118).strip(), mesas=N(s,137,141), censo_ine=N(s,142,149), censo_esc=N(s,150,157),
            cere=N(s,158,165), vot_cere=N(s,166,173), blancos=N(s,190,197), nulos=N(s,198,205), vcand=N(s,206,213), oficial=F(s,233,233), votos={})
    for rec in rd(f('06')):
        s = rec[1]
        if len(s) != 33: raise SystemExit(f'ANOMALIA 06 l{rec[0]} longitud {len(s)}')
        if F(s,10,11) != PROV: continue
        k = (F(s,12,14), F(s,15,16))
        if k in mun5: mun5[k]['votos'][tc(F(s,17,22))] = N(s,23,30)
        else: anom.append(f'06 l{rec[0]} sin 05 {k}')
    peq = {}
    if t == '04':
        import os
        if os.path.exists(f('11')):
            for rec in rd(f('11')):
                s = rec[1]
                if F(s,12,13) != PROV: continue
                peq[F(s,14,16)] = dict(tipo_mun=F(s,1,2), nombre=F(s,17,116).strip(), mesas=N(s,129,130), censo_ine=N(s,131,133), censo_esc=N(s,134,136),
                    cere=N(s,137,139), vot_cere=N(s,140,142), blancos=N(s,149,151), nulos=N(s,152,154), vcand=N(s,155,157), oficial=F(s,160,160), votos={}, votos_candidatos={})
            for rec in rd(f('12')):
                s = rec[1]
                if F(s,10,11) != PROV: continue
                m = F(s,12,14); c = F(s,15,20)
                if m not in peq: anom.append(f'12 l{rec[0]} sin 11 {m}'); continue
                vc = N(s,21,23)
                if c in peq[m]['votos'] and peq[m]['votos'][c] != vc: anom.append(f'12 l{rec[0]} votos de candidatura distintos entre candidatos {m} {c}')
                peq[m]['votos'][c] = vc
                peq[m]['votos_candidatos'][' '.join(x.strip() for x in (F(s,26,50), F(s,51,75), F(s,76,100))) + f' ({c})'] = N(s,120,122)
    # 07/08 provincia (distrito electoral 9 = total provincial)
    prov = None
    for rec in rd(f('07')):
        chk_len(f('07'), 172, rec); s = rec[1]
        if F(s,12,13) == PROV and F(s,14,14) == '9':
            prov = dict(nombre=F(s,15,64).strip(), mesas=N(s,73,77), censo_ine=N(s,78,85), censo_esc=N(s,86,93), cere=N(s,94,101),
                        vot_cere=N(s,102,109), blancos=N(s,126,133), nulos=N(s,134,141), vcand=N(s,142,149), escanos=N(s,150,155), oficial=F(s,172,172), votos={})
    for rec in rd(f('08')):
        s = rec[1]
        if F(s,12,13) == PROV and F(s,14,14) == '9': prov['votos'][tc(F(s,15,20))] = N(s,21,28)
    if nder[0]: anom.append(f'FORMATO: {nder[0]} registros 09 con código de sección alineado a la derecha, leídos como NNN + espacio (ALINEA_DER=1)')
    res = dict(tipo=t, senadores=sen, municipios_peq=peq, aamm=aamm, candidaturas=cand, n_mesas=len(mesas), n_registros_10=nv, anomalias=anom,
               secciones={k: {**v, 'votos': dict(v['votos'])} for k, v in sec.items()}, cera=ceras,
               municipios_05={f'{a}|{b}': v for (a, b), v in mun5.items()}, provincia_07=prov)
    json.dump(res, open(out, 'w'), ensure_ascii=False, indent=0)
    print(f'mesas {len(mesas)} (CERA {len(ceras)}), secciones {len(sec)}, registros 10: {nv}, anomalías {len(anom)}')
    for a in anom[:20]: print('  ', a)
if __name__ == '__main__': main(*sys.argv[1:5])
