"""Prompt 4, pasos 2 y 3: cuadre total = partes y control sección a sección con el Censo del INE (66475 y 66474)."""
import json, sys, collections as C
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ieca import badea as b
from descarga_p4 import CONS
PF = Path('/mnt/project-files')
CEROS = ('vacío', 'sin_fila')


def ine(t):
    out = C.defaultdict(dict)
    for s in json.load(open(PF / f'{t}.json')):
        md = {m['T3_Variable']: m for m in s['MetaData']}
        if md['Sexo']['Nombre'] != 'Total': continue
        geo = md.get('Secciones')
        if not geo: continue
        k = (md.get('Países') or md.get('Nacionalidad'))['Nombre']
        for x in s['Data']:
            out[(geo['Codigo'], x['Anyo'])][k] = x['Valor']
    return out


def tabla_nac(id_):
    t, _ = b.normaliza(id_, 'p4')
    d = C.defaultdict(dict)
    for x in t:
        d[(x['cusec'], x['periodo'])][x['D_NACIONALIDAD_0_cod'], x['D_NACIONALIDAD_0_des']] = (x['valor'], x['marca'])
    return d


def cuadre_nac(d, padres):
    """padres: {cod padre: [cods hijos]} de la jerarquía de nacionalidad."""
    res = C.Counter(); fallos = []
    for k, v in d.items():
        vv = {c: (0.0 if m in CEROS else val) for (c, _), (val, m) in v.items()}
        marcas = {m for _, m in v.values()}
        if marcas - {'dato', 'vacío', 'sin_fila'}:
            res['con_oculto'] += 1; continue
        ok = all(abs(vv.get(p, 0) - sum(vv.get(h, 0) for h in hs)) < 0.5 for p, hs in padres.items())
        res['cuadra' if ok else 'no_cuadra'] += 1
        if not ok: fallos.append(k)
    return res, fallos


def padres_de(id_, alias='D_NACIONALIDAD_0'):
    d = b.CACHE / str(id_)
    f = next(p for p in d.glob(f'jerarquia_*_{alias}.json'))
    arbol = json.load(open(f))
    out = {}
    def rec(n, dep):
        hs = n.get('children') or []
        if dep >= 1 and hs:
            out[str(n['cod'])] = [str(h['cod']) for h in hs]
        for h in hs: rec(h, dep + 1)
    rec(arbol['data'], 0)
    return out


def lugar(id_):
    t, _ = b.normaliza(id_, 'p4')
    d = C.defaultdict(dict)
    for x in t:
        d[(x['cusec'], x['periodo'])][x['D_REL_RES_NAC_0_cod']] = (x['valor'], x['marca'])
    return d


if __name__ == '__main__':
    NAC, NX = ine('66475'), ine('66474')
    informe = {}
    for a in [int(x) for x in sys.argv[1:]]:
        idn, idl = CONS[a]
        pad = padres_de(idn)
        dn = tabla_nac(idn)
        res, fallos = cuadre_nac(dn, pad)
        dl = lugar(idl)
        rl = C.Counter(); fl = []
        for k, v in dl.items():
            vv = {c: (0.0 if m in CEROS else val) for c, (val, m) in v.items()}
            if {m for _, m in v.values()} - {'dato', 'vacío', 'sin_fila'}: rl['con_oculto'] += 1; continue
            ok = abs(vv['00'] - sum(vv[c] for c in ('2', '3', '4', '5', '6'))) < .5
            rl['cuadra' if ok else 'no_cuadra'] += 1
            if not ok: fl.append(k)
        # control con el INE, sección a sección
        comp = C.Counter(); dif = []
        for (s, p), v in dn.items():
            mar = v.get(('228', 'Marruecos'), (None, 'sin_fila'))
            mar = 0.0 if mar[1] in CEROS else mar[0]
            tot = v[('00', 'TOTAL')][0]
            i = NAC.get((s, a)); j = NX.get((s, a))
            if i is None: comp['sin_seccion_INE'] += 1; continue
            vl = dl.get((s, p), {})
            fx = vl.get('6', (None, 'sin_fila')); fx = 0.0 if fx[1] in CEROS else fx[0]
            fx_ine = j['Total'] - j['España']
            for nom, x, y in (('total', tot, i['Total']), ('marroquí', mar, i['Marruecos']), ('nacidos_extranjero', fx, fx_ine)):
                if x == y: comp[nom + '_igual'] += 1
                else: comp[nom + '_distinto'] += 1; dif.append((s, nom, x, y))
        s_ine = {s for (s, y) in NAC if y == a and len(s) == 10}
        s_sima = {s for (s, _) in dn}
        informe[a] = {'nac': dict(res), 'nac_fallos': fallos[:20], 'lugar': dict(rl), 'lugar_fallos': fl[:20],
                      'ine': dict(comp), 'dif': dif[:30], 'n_dif': len(dif),
                      'solo_sima': sorted(s_sima - s_ine), 'solo_ine': sorted(s_ine - s_sima)}
        print(a, json.dumps(informe[a], ensure_ascii=False))
    json.dump(informe, open(b.CACHE.parent / f'control_p4_{"_".join(sys.argv[1:])}.json', 'w'), ensure_ascii=False, indent=1)
