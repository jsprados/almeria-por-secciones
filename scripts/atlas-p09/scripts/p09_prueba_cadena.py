"""Prueba de la cadena con regla 4: cada etapa sobre su base histórica, con los agregados propios ya existentes en esa base
sustituidos por los de la 7ef2 (regla 4); compara lo que produce con la 7ef2."""
import json, os, shutil, subprocess, sys, collections
P = '/mnt/project-files/'; PUB = P + 'atlas-p09/sitio'; T = '/tmp/p9pipe'
KS = ['pob', 'den', 'ext', 'edad', 'm18', 'm65a', 'thog', 'unip', 'rnp', 'rbp', 'rnh', 'rbh', 'u5', 'u75', 'u10']
INE = {'seccion', 'distrito', 'municipio'}
rd = lambda p: json.load(open(p))
def overlay(base, dst):
    if os.path.exists(dst): shutil.rmtree(dst)
    shutil.copytree(base, dst); rep = {}
    for k in KS:
        b = rd(f'{dst}/datos/{k}.json'); q = rd(f'{PUB}/datos/{k}.json')
        assert b['anios'] == q['anios'], k
        dif_ine = sum(1 for l in INE & set(b['valores']) for c in set(b['valores'][l]) | set(q['valores'][l]) if b['valores'][l].get(c) != q['valores'][l].get(c))
        cam = 0
        for l in set(b['valores']) - INE:
            assert set(b['valores'][l]) == set(q['valores'][l]), (k, l)
            cam += sum(1 for c in b['valores'][l] for i in range(len(b['anios'])) if b['valores'][l][c][i][:2] != q['valores'][l][c][i][:2])
            b['valores'][l] = q['valores'][l]
        json.dump(b, open(f'{dst}/datos/{k}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
        rep[k] = {'ine_distintas': dif_ine, 'propias_sustituidas': cam}
    return rep
def compara(out, niveles=None):
    res = {}
    for fn in sorted(os.listdir(out + '/datos')):
        o = rd(f'{out}/datos/{fn}'); q = rd(f'{PUB}/datos/{fn}')
        if 'valores' not in o: res[fn] = 'igual' if o == q else 'DISTINTO (sin valores)'; continue
        n = d = 0; mu = []
        for l in o['valores']:
            if niveles and l not in niveles: continue
            for c, row in o['valores'][l].items():
                qr = q['valores'].get(l, {}).get(c)
                for i, x in enumerate(row):
                    n += 1; y = qr[i] if qr else None
                    if y is None or x != y: d += 1; len(mu) < 5 and mu.append((l, c, o['anios'][i], x, y))
        cob = 'igual' if o.get('cobertura_agregado') == q.get('cobertura_agregado') else 'distinta'
        proc = 'igual' if o.get('procedencia') == q.get('procedencia') else 'distinta'
        res[fn] = {'celdas': n, 'distintas': d, 'muestra': mu, 'cobertura_agregado': cob, 'procedencia': proc}
    return res
def corre(nombre, cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    open(f'{T}/{nombre}.log', 'w').write(r.stdout + '\n--- stderr\n' + r.stderr)
    print(nombre, 'salida', r.returncode, r.stderr.strip().splitlines()[-1:] if r.returncode else '')
    return r.returncode
INF = {}
etapas = [
 ('p06', P + 'atlas-p05/sitio', lambda B, O: ['python3', '-I', P + 'atlas-p06/scripts/p06_agregados.py', B, P + 'atlas-p06/asignacion.json', P + 'uploads/hearth', O], None),
 ('p07', P + 'atlas-p06/sitio', lambda B, O: ['python3', '-I', P + 'atlas-p07/scripts/p07_agregados.py', P + 'atlas-p06/scripts/p06_agregados.py', B, P + 'atlas-p06/asignacion.json', P + 'uploads/hearth', P + 'atlas-p07/salida/asignacion_capital_p07.json', O], None),
 ('p08pj', P + 'atlas-p07/sitio_rev2', lambda B, O: ['python3', '-I', P + 'atlas-p08/scripts/p08_construye.py', P + 'atlas-p06/scripts/p06_agregados.py', B, P + 'atlas-p06/asignacion.json', P + 'uploads/hearth', P + 'atlas-p08/asignacion.json', P + 'atlas-p08/fuentes/partidos_judiciales_almeria_fuentes.json', O], None),
 ('p08salud', P + 'atlas-p08-salud/fusion/sup_pj', lambda B, O: ['python3', '-I', P + 'atlas-p08-salud/scripts/p08_agregados.py', B, P + 'atlas-p08-salud/asignacion_salud.json', P + 'uploads/hearth', O], None)]
for nom, base, cmd, niv in etapas:
    B = f'{T}/base_{nom}'; O = f'{T}/out_{nom}'
    if os.path.exists(O): shutil.rmtree(O)
    os.makedirs(O)
    INF[nom] = {'base': base, 'overlay': overlay(base, B)}
    rc = corre(nom, cmd(B, O)); INF[nom]['rc'] = rc
    if rc == 0: INF[nom]['compara'] = compara(O)
json.dump(INF, open(f'{T}/prueba.json', 'w'), ensure_ascii=False, indent=1, default=str)
for nom, x in INF.items():
    print('==', nom, 'rc', x['rc'], 'INE distintas', sum(v['ine_distintas'] for v in x['overlay'].values()), 'propias sustituidas', sum(v['propias_sustituidas'] for v in x['overlay'].values()))
    for fn, c in x.get('compara', {}).items():
        if isinstance(c, str): print('  ', fn, c)
        else: print('  ', fn, c['celdas'], 'distintas', c['distintas'], 'cob', c['cobertura_agregado'], 'proc', c['procedencia'], c['muestra'][:2] if c['distintas'] else '')
