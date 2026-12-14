"""Prompt 4: descarga «Ambos sexos» de nacionalidad (todos los nodos) y lugar de nacimiento, 2016-2025."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ieca import badea as b

CONS = {  # año: (nacionalidad, lugar de nacimiento) — ids del Prompt 4 de Juanse (2026-12-13 12:54)
    2025: (120413, 120421), 2024: (120389, 120397), 2023: (112052, 112061), 2022: (80367, 80368),
    2021: (66698, 66699), 2020: (51311, 51314), 2019: (39494, 39495), 2018: (37446, 37448),
    2017: (37475, 37477), 2016: (37512, 37513)}


def nodos(arbol):
    out = []
    def rec(n, d):
        out.append((d, str(n["id"]), str(n["cod"]), n["des"], bool(n.get("isLastLevel"))))
        for c in n.get("children") or []:
            rec(c, d + 1)
    rec(arbol["data"], 0)
    return out


def filtros(id_):
    m = b.metainfo(id_)
    f, info = {}, {}
    for h in m["hierarchies"]:
        if h["alias"] == "D_SEXO_0":
            ns = nodos(b.jerarquia(b._jid(h), id_, h["alias"]))
            amb = [n for n in ns if n[3] == "Ambos sexos"]
            assert len(amb) == 1, amb
            f[h["alias"]] = [amb[0][1]]
        elif h["alias"].startswith("D_NACIONALIDAD") or (h["alias"].startswith("D_REL_RES_NAC") or h["alias"].startswith("D_RELAC_RESID_NAC")):
            ns = nodos(b.jerarquia(b._jid(h), id_, h["alias"]))
            f[h["alias"]] = [n[1] for n in ns if n[0] > 0]  # todo menos la raíz técnica
            info[h["alias"]] = len(f[h["alias"]])
    return f, info


if __name__ == "__main__":
    args = sys.argv[1:]
    salta = {int(x[1:]) for x in args if x.startswith('-')}
    anios = [int(a) for a in args if not a.startswith('-')] or sorted(CONS, reverse=True)
    for a in anios:
        for id_ in CONS[a]:
            if id_ in salta: continue
            t = time.time()
            f, info = filtros(id_)
            lote = 120 if max(info.values()) < 30 else 40
            r = b.descarga_almeria(id_, f, tag="p4", lote=lote)
            print(a, id_, r["jerarquia"]["des"], r["secciones"], info, f"{time.time()-t:.0f}s", flush=True)
