import sys, re
P = '/mnt/project-files/'
R4_SUM = '''def agg_sum(vals):  # regla 4 (Juanse, 2026-12-08): un recuento solo se publica si todas sus unidades son dato
    if all(s == 'dato' for v, s, *_ in vals): return [sum(v for v, s, *_ in vals), 'dato'], 100.0
    return [None, 'sin_dato'], None'''
R4_MEAN = '''def agg_mean(vals, ws, wok=None):  # regla 4: entra una unidad solo si su valor y su ponderador son dato; cobertura sobre el ponderador conocido de todas; < 95 % sin valor
    if wok is None: wok = [True] * len(ws)
    inc = [(v, w) for (v, s, *_), w, ok in zip(vals, ws, wok) if v is not None and s == 'dato' and w and ok]
    wt = sum(w for w in ws if w); wi = sum(w for v, w in inc)
    if not inc or not wt: return [None, 'sin_dato'], 0
    cov = 100 * wi / wt
    if cov < 95: return [None, 'sin_dato'], round(cov, 2)
    return [sum(v * w for v, w in inc) / wi, 'dato'], round(cov, 2)'''
def sub_fn(s, name, new):
    # sustituye la definición completa de una función de nivel superior (hasta la siguiente línea sin sangría)
    m = re.search(rf'^def {name}\(.*?(?=^\S)', s, re.S | re.M); assert m, name
    return s[:m.start()] + new + '\n' + s[m.end():]
def rep(s, a, b, n=1):
    assert s.count(a) == n, (a[:80], s.count(a)); return s.replace(a, b)
TXT = [('Ocultos fuera, con la población cubierta declarada (mínimo 95 %); las cotas entran con su valor y el agregado hereda su sentido; con cotas de los dos sentidos queda sin dato. Una suma a la que le falta una unidad se marca como cota (el valor real es igual o mayor).',
        'Ocultos y cotas fuera (regla 4), con la población cubierta declarada (mínimo 95 %); un recuento con alguna unidad en cota u oculto queda sin dato.'),
       ('Ocultos fuera, con la población cubierta declarada (mínimo 95 %); las cotas entran con su valor y el agregado hereda su sentido.', 'Ocultos y cotas fuera (regla 4), con la población cubierta declarada (mínimo 95 %).'),
       ('ocultos fuera con cobertura declarada (mínimo 95 %); las cotas entran con su valor y el agregado hereda su sentido.', 'ocultos y cotas fuera (regla 4) con cobertura declarada (mínimo 95 %).')]
WOK = "def pesa_ok(k, l, c, i): return cell('pob', l, c, i)[1] == 'dato' and (WGT[k] == 'p' or cell('thog', l, c, i)[1] == 'dato')  # regla 4: ponderador dato\n"
# ---------- p06 y p08 salud (misma estructura)
for f in ('atlas-p06/scripts/p06_agregados.py', 'atlas-p08-salud/scripts/p08_agregados.py'):
    s = open(P + f).read()
    s = rep(s, '# ---------------- reglas (las de build_30850.py)', '# ---------------- reglas: regla 4 del proyecto (cotas y ocultos fuera), decidida por Juanse el 2026-12-08')
    s = sub_fn(s, 'agg_sum', R4_SUM); s = sub_fn(s, 'agg_mean', R4_MEAN)
    s = rep(s, "def agrega(k, l, c, i, fuente='adrh'):", WOK + "def agrega(k, l, c, i, fuente='adrh'):")
    s = rep(s, "        r, cov = agg_mean(vals, ws)\n", "        r, cov = agg_mean(vals, ws, [pesa_ok(k, ml, mc, i) for ml, mc in mm])\n")
    s = rep(s, "    excl = [mc for (ml, mc), v in zip(mm, vals) if v[0] is None]", "    excl = [mc for (ml, mc), v in zip(mm, vals) if v[0] is None or v[1] != 'dato']")
    open(P + f, 'w').write(s)
# ---------- p07 (usa agg_sum, agg_mean, cell, hog y WGT de p06)
f = 'atlas-p07/scripts/p07_agregados.py'; s = open(P + f).read()
s = rep(s, "las cotas heredan su sentido (reglas de P06).", "cotas fuera (regla 4, reglas de P06).")
s = rep(s, "        r, cov = agg_mean(vals, ws)\n", "        r, cov = agg_mean(vals, ws, [g['pesa_ok'](k, 'seccion', s, i) for s, w in mm])\n")
s = rep(s, "'excluidos': [s for (s, w), v in zip(mm, vals) if v[0] is None]", "'excluidos': [s for (s, w), v in zip(mm, vals) if v[0] is None or v[1] != 'dato']")
open(P + f, 'w').write(s)
# ---------- build_30850 (atlas-sid)
f = 'atlas-sid/build_30850.py'; s = open(P + f).read()
s = sub_fn(s, 'agg_sum', R4_SUM); s = sub_fn(s, 'agg_mean', R4_MEAN)
s = rep(s, "RND={'pob'", "pesa_ok=lambda k,l,c,i: cell('pob',l,c,i)[1]=='dato' and (WGT[k]=='p' or cell('thog',l,c,i)[1]=='dato')  # regla 4\nRND={'pob'")
s = rep(s, "                r,cov=agg_mean(vals,ws)", "                r,cov=agg_mean(vals,ws,[pesa_ok(k,ml,mc,i) for ml,mc in mm])")
s = rep(s, "excl=[mc for (ml,mc),v in zip(mm,vals) if v[0] is None]", "excl=[mc for (ml,mc),v in zip(mm,vals) if v[0] is None or v[1]!='dato']")
for a, b in TXT[:2]: s = rep(s, a, b)
open(P + f, 'w').write(s)
# ---------- build_adrh2_write (30844, solo 2024; sustituido después por p06 para u5/u75/u10)
f = 'atlas-sid/build_adrh2_write.py'; s = open(P + f).read()
s = rep(s, "    ok=[(r,p) for r,p in zip(rows,pops) if r[1] in ('dato','cota_inferior','cota_superior') and r[0] is not None]\n    dirs={r[1] for r,p in ok if r[1]!='dato'}\n    pt=sum(pops); po=sum(p for r,p in ok)\n    if len(dirs)>1 or not pt or po/pt<0.95: return [None,'sin_dato'],round(100*po/pt,2) if pt else 0\n    return [round(sum(r[0]*p for r,p in ok)/po,1),dirs.pop() if dirs else 'dato'],round(100*po/pt,2)",
        "    ok=[(r,p) for r,p in zip(rows,pops) if r[1]=='dato' and r[0] is not None]  # regla 4: cotas y ocultos fuera\n    pt=sum(pops); po=sum(p for r,p in ok)\n    if not pt or po/pt<0.95: return [None,'sin_dato'],round(100*po/pt,2) if pt else 0\n    return [round(sum(r[0]*p for r,p in ok)/po,1),'dato'],round(100*po/pt,2)")
s = rep(s, "'excluidos':[c for c,r in zip(mem,rows) if r[1] not in ('dato','cota_inferior','cota_superior')]", "'excluidos':[c for c,r in zip(mem,rows) if r[1]!='dato']")
s = rep(s, TXT[2][0], TXT[2][1])
open(P + f, 'w').write(s)
# ---------- build_arc_adrh (arciprestazgo 2024, sustituido después por build_30850)
f = 'atlas-sid/build_arc_adrh.py'; s = open(P + f).read()
s = rep(s, "        if cot and len(est)==1:   # la cota se propaga: el agregado es otra cota del mismo sentido\n            inc=okk+cot; row[i]=[round(sum(R[s][i][0]*P[s][0][0] for s in inc)/sum(P[s][0][0] for s in inc)),est.pop()]; okk=inc; po=sum(P[s][0][0] for s in okk)\n        else: row[i]=[round(sum(R[s][i][0]*P[s][0][0] for s in okk)/po),'dato']",
        "        # regla 4: las cotas no entran; por debajo del 95 % de la población no hay valor\n        row[i]=[round(sum(R[s][i][0]*P[s][0][0] for s in okk)/po),'dato'] if pt and 100*po/pt>=95 else [None,'sin_dato']")
open(P + f, 'w').write(s)
print('ok')
