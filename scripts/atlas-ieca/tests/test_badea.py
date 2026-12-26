"""Pruebas contra la API real de BADEA (requieren red hacia www.juntadeandalucia.es).

Ejecutar desde atlas-ieca/:  python3 -m pytest -q tests/test_badea.py
Cifras de control del Prompt 1 (Juanse, 2026-12-13). No se ajustan a lo que salga.
"""
import collections as C
import os
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from ieca import badea as b  # noqa: E402

CAT = yaml.safe_load(open(Path(__file__).resolve().parents[1] / "config" / "ieca_consultas.yaml", encoding="utf-8"))
ESP = {c["id"]: c for c in CAT["consultas"]}
_cache = {}


def datos(id_):
    if id_ not in _cache:
        if not os.environ.get("IECA_SIN_RED"):
            b.descarga_almeria(id_)
        _cache[id_] = b.normaliza(id_)
    return _cache[id_]


@pytest.mark.parametrize("id_", sorted(ESP))
def test_jerarquia_y_secciones(id_):
    meta = b.metainfo(id_)
    h = b.jerarquia_territorial(meta)
    assert h["alias"] == ESP[id_]["jerarquia_esperada"]["alias"]
    assert h["des"] == ESP[id_]["jerarquia_esperada"]["des"]
    _, pares = b.secciones_almeria(id_, meta)
    assert len(pares) == ESP[id_]["secciones_esperadas"]
    assert all(isinstance(c, str) and len(c) == 10 for _, c in pares)


def test_118456_epabra_2024():
    t, _ = datos(118456)
    secs = {x["cusec"] for x in t}
    assert len(secs) == 462
    se = {x["cusec"] for x in t if x["marca"] == "se"}
    assert se == {"0400901001", "0401501001", "0402301001", "0402601001", "0403301001"}
    # una sección «se» lo es en todas sus medidas
    assert all(x["marca"] == "se" for x in t if x["cusec"] in se)
    assert len({x["cusec"] for x in t if x["marca"] == "dato"}) == 457


def test_108535_itaepa_2023():
    t, _ = datos(108535)
    assert len({x["cusec"] for x in t}) == 459
    periodos = sorted({x["periodo"] for x in t})
    assert periodos == ["20231", "20232", "20233", "20234"]
    for p in periodos:
        assert len({x["cusec"] for x in t if x["periodo"] == p and x["marca"] == "dato"}) == 454


def test_121064_alquiler_2024():
    t, _ = datos(121064)
    con_fila = {x["cusec"] for x in t if x["marca"] != "sin_fila"}
    assert len(con_fila) == 441
    por_sec = C.Counter((x["cusec"]) for x in t if x["marca"] != "sin_fila" and x["medida"] == "Renta media (€/m2 mes)")
    assert set(por_sec.values()) == {2}  # colectiva y unifamiliar
    renta = {x["cusec"] for x in t if x["medida"] == "Renta media (€/m2 mes)" and x["marca"] == "dato"}
    assert len(renta) == 345


def test_120413_nacionalidad_2025():
    t, _ = datos(120413)
    assert len({x["cusec"] for x in t}) == 469
    d = C.defaultdict(dict)
    for x in t:
        if x["D_SEXO_0_des"] == "Ambos sexos":
            d[x["cusec"]][x["D_NACIONALIDAD_0_des"]] = x
    partes = ["Española", "Europa", "África", "América", "Asia", "Oceanía", "Apátridas"]
    ok = 0
    for c, v in d.items():
        assert v["TOTAL"]["marca"] == "dato"
        suma = sum((v[p]["valor"] or 0) for p in partes if v[p]["marca"] in ("dato", "vacío"))
        ok += suma == v["TOTAL"]["valor"]
    assert ok == 469
