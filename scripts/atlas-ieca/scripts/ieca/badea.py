"""Cliente de la API BADEA del IECA para las secciones censales de Almería.

Convenciones:
- Los códigos territoriales (CUSEC de 10 dígitos y demás) son siempre texto.
- Cada respuesta cruda se guarda en cache/ieca/{id}/ con su SHA-256 en un índice.
- Cada URL pedida queda en cache/ieca/peticiones.log (fecha UTC, estado, bytes, sha256, url).
- 0,3 s entre peticiones; reintentos con espera exponencial.
- No se rellena nada: una celda vacía queda con valor nulo y marca «vacío»; una
  combinación que la respuesta no trae, con marca «sin_fila».
"""
from __future__ import annotations

import fcntl
import hashlib
import html
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

import requests

BASE = "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/intranet/admin/rest/v1.0/"
RAIZ = Path(os.environ.get("IECA_RAIZ", Path(__file__).resolve().parents[2]))
CACHE = RAIZ / "cache" / "ieca"
PAUSA = 0.3
LOTE = 120
REINTENTOS = 5
_ultima = [0.0]
_sesion = requests.Session()


class BadeaError(RuntimeError):
    pass


def _ahora():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _registro(linea: str):
    CACHE.mkdir(parents=True, exist_ok=True)
    with open(CACHE / "peticiones.log", "a", encoding="utf-8") as f:
        f.write(linea + "\n")


def _get(ruta: str, params: dict | None = None) -> tuple[bytes, str]:
    """Pide BASE+ruta y devuelve (bytes crudos, url). Falla si no llega JSON."""
    url = BASE + ruta + (("?" + urlencode(params, safe=",")) if params else "")
    espera = 1.0
    for intento in range(1, REINTENTOS + 1):
        dt = time.monotonic() - _ultima[0]
        if dt < PAUSA:
            time.sleep(PAUSA - dt)
        try:
            r = _sesion.get(url, timeout=180)
            _ultima[0] = time.monotonic()
            cuerpo = r.content
            sha = hashlib.sha256(cuerpo).hexdigest()
            _registro(f"{_ahora()}\t{r.status_code}\t{len(cuerpo)}\t{sha}\t{url}")
            tipo = r.headers.get("content-type", "")
            if r.status_code == 200 and "json" in tipo:
                return cuerpo, url
            if r.status_code == 200:
                # BADEA responde 200 con una página HTML de error («Fallo en el acceso de datos»).
                raise BadeaError(f"respuesta no JSON ({tipo}) para {url}")
            if r.status_code < 500 and r.status_code != 429:
                raise BadeaError(f"HTTP {r.status_code} para {url}")
        except (requests.ConnectionError, requests.Timeout) as e:
            _ultima[0] = time.monotonic()
            _registro(f"{_ahora()}\tERR\t0\t-\t{url}\t{type(e).__name__}")
        if intento == REINTENTOS:
            raise BadeaError(f"agotados {REINTENTOS} intentos para {url}")
        time.sleep(espera)
        espera *= 2
    raise BadeaError(url)


def _guarda(id_: int | str, nombre: str, cuerpo: bytes, url: str) -> str:
    d = CACHE / str(id_)
    d.mkdir(parents=True, exist_ok=True)
    (d / nombre).write_bytes(cuerpo)
    sha = hashlib.sha256(cuerpo).hexdigest()
    idx_p = d / "indice.json"
    with open(d / ".indice.lock", "w") as lk:  # varios procesos pueden escribir el mismo índice
        fcntl.flock(lk, fcntl.LOCK_EX)
        idx = json.loads(idx_p.read_text(encoding="utf-8")) if idx_p.exists() and idx_p.stat().st_size else {}
        idx[nombre] = {"url": url, "sha256": sha, "bytes": len(cuerpo), "fecha_consulta": _ahora()}
        tmp = d / f".indice.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, idx_p)
    return sha


# ---------------------------------------------------------------- API básica

def metainfo(id_: int) -> dict:
    cuerpo, url = _get(f"consulta/metainfo/{id_}")
    _guarda(id_, "metainfo.json", cuerpo, url)
    return json.loads(cuerpo)


def jerarquia(jid: int | str, id_: int, alias: str) -> dict:
    cuerpo, url = _get(f"jerarquia/{jid}", {"consultaId": id_, "alias": alias})
    _guarda(id_, f"jerarquia_{jid}_{alias}.json", cuerpo, url)
    return json.loads(cuerpo)


def consulta(id_: int, filtros: dict | None = None, posord=None, nombre: str | None = None) -> dict:
    """filtros: {alias: [ids internos]}. posord se pasa tal cual si se da."""
    params = {}
    for alias, ids in (filtros or {}).items():
        params[alias] = ",".join(str(i) for i in ids)
    if posord is not None:
        params["posord"] = posord
    cuerpo, url = _get(f"consulta/{id_}", params or None)
    _guarda(id_, nombre or "consulta_sin_filtro.json", cuerpo, url)
    return json.loads(cuerpo)


# ---------------------------------------------------------------- jerarquías

def notas_literales(meta: dict) -> str:
    """metainfo.notes con las entidades HTML resueltas y <br /> como salto de línea (texto literal)."""
    t = meta["metainfo"].get("notes") or ""
    t = re.sub(r"<br\s*/?>", "\n", t)
    return html.unescape(t).strip()


def _jid(h: dict) -> str:
    return h["url"].split("/jerarquia/")[1].split("?")[0]


def jerarquia_territorial(meta: dict) -> dict:
    cand = [h for h in meta["hierarchies"]
            if re.search(r"Secci[oó]n|Secciones|Seccionado", h["des"])
            or (h["levels"] and h["levels"][-1]["name"] == "Secciones")]
    if len(cand) != 1:
        raise BadeaError(f"jerarquías territoriales candidatas: {[h['des'] for h in cand]}")
    return cand[0]


def es_temporal(h: dict) -> bool:
    return h["alias"].startswith("D_TEMPORAL")


def _hojas(nodo, out):
    if nodo.get("isLastLevel"):
        out.append(nodo)
    for c in nodo.get("children") or []:
        _hojas(c, out)


def hojas(arbol: dict) -> list[dict]:
    out: list[dict] = []
    _hojas(arbol["data"], out)
    return out


def secciones_almeria(id_: int, meta: dict | None = None) -> tuple[dict, list[tuple[str, str]]]:
    """Devuelve (jerarquía territorial, [(id interno, CUSEC)]) de las hojas cuyo cod empieza por «04»."""
    meta = meta or metainfo(id_)
    h = jerarquia_territorial(meta)
    arbol = jerarquia(_jid(h), id_, h["alias"])
    pares = []
    for n in hojas(arbol):
        cod = str(n["cod"])
        if cod.startswith("04"):
            if not re.fullmatch(r"04\d{8}", cod):
                raise BadeaError(f"hoja de Almería con código no CUSEC: {cod!r}")
            pares.append((str(n["id"]), cod))
    if len({c for _, c in pares}) != len(pares):
        raise BadeaError("CUSEC repetidos en la jerarquía")
    return h, pares


# ---------------------------------------------------------------- descarga

def descarga_almeria(id_: int, filtros_extra: dict | None = None, tag: str = "", lote: int = LOTE) -> dict:
    """Pide la consulta en lotes de 120 secciones; guarda cada respuesta cruda. Devuelve un resumen."""
    meta = metainfo(id_)
    h, pares = secciones_almeria(id_, meta)
    lotes = []
    pre = f"{tag}_" if tag else ""
    for k in range(0, len(pares), lote):
        ids = [i for i, _ in pares[k:k + lote]]
        filtros = {h["alias"]: ids, **(filtros_extra or {})}
        nombre = f"{pre}lote_{k // lote + 1:03d}.json"
        consulta(id_, filtros, nombre=nombre)
        lotes.append(nombre)
    res = {"id": id_, "jerarquia": {"alias": h["alias"], "des": h["des"], "jid": _jid(h)},
           "secciones": len(pares), "cusec": [c for _, c in pares], "lotes": lotes, "filtros_extra": filtros_extra or {},
           "fecha": _ahora()}
    (CACHE / str(id_) / f"{pre}descarga.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


# ---------------------------------------------------------------- normalización

def _marca(celda: dict) -> str:
    v, f = celda.get("val", ""), celda.get("format", "")
    if v not in ("", None):
        return "dato"
    if f == "se":
        return "se"
    if f == "*":
        return "*"
    if f in ("", None):
        return "vacío"
    raise BadeaError(f"marca desconocida: {celda!r}")


_PRIOR = {"dato": 3, "se": 2, "*": 2, "vacío": 0, "sin_fila": -1}


def normaliza(id_: int, tag: str = "") -> tuple[list[dict], dict]:
    """Tabla larga desde los lotes en caché: cusec, periodo, {alias}_cod/{alias}_des, medida, valor, marca.

    Reagrupa el formato largo (una fila por medida con las demás vacías): por clave
    (cusec, periodo, dimensiones) toma, para cada medida, la celda no vacía. Dos celdas
    no vacías distintas para la misma clave y medida detienen el proceso.
    Solo conserva filas de sección (cod de 10 dígitos que empieza por 04).
    """
    d = CACHE / str(id_)
    pre = f"{tag}_" if tag else ""
    desc = json.loads((d / f"{pre}descarga.json").read_text(encoding="utf-8"))
    meta = json.loads((d / "metainfo.json").read_text(encoding="utf-8"))
    acumulado: dict = {}
    orden_dims = None
    medidas = None
    filas_crudas = 0
    descartadas = {"no_seccion": 0}
    for nombre in desc["lotes"]:
        r = json.loads((d / nombre).read_text(encoding="utf-8"))
        hs = [h for h in r["hierarchies"]]
        if orden_dims is None:
            orden_dims = hs
            medidas = [m["des"] for m in r["measures"]]
        elif [h["alias"] for h in hs] != [h["alias"] for h in orden_dims]:
            raise BadeaError("el orden de jerarquías cambia entre lotes")
        nd = len(hs)
        for fila in r["data"]:
            filas_crudas += 1
            if len(fila) != nd + len(medidas):
                raise BadeaError(f"fila con {len(fila)} celdas; se esperaban {nd + len(medidas)}")
            clave = []
            cusec = periodo = None
            for h, c in zip(hs, fila[:nd]):
                cod = str(c["cod"][-1])
                if h["alias"] == desc["jerarquia"]["alias"]:
                    cusec = cod
                elif es_temporal(h):
                    periodo = cod
                else:
                    clave.append((h["alias"], cod, c["des"]))
            if not re.fullmatch(r"04\d{8}", cusec or ""):
                descartadas["no_seccion"] += 1
                continue
            k = (cusec, periodo, tuple(clave))
            slot = acumulado.setdefault(k, {})
            for m, celda in zip(medidas, fila[nd:]):
                mk = _marca(celda)
                val = float(celda["val"]) if mk == "dato" else None
                prev = slot.get(m)
                if prev is None or _PRIOR[mk] > _PRIOR[prev[1]]:
                    if prev and prev[1] != "vacío":
                        raise BadeaError(f"dos celdas no vacías para {k} {m}: {prev} y {(val, mk)}")
                    slot[m] = (val, mk)
                elif mk != "vacío" and (val, mk) != prev:
                    raise BadeaError(f"dos celdas no vacías distintas para {k} {m}: {prev} y {(val, mk)}")
    # Completitud: cada sección de la jerarquía x periodo x combinación de dimensiones observada.
    # Lo que la respuesta no trae queda con marca «sin_fila» (no se convierte en 0 ni en vacío).
    periodos = sorted({k[1] for k in acumulado}, key=lambda x: (x is None, x))
    combos = sorted({k[2] for k in acumulado})
    sin_fila = 0
    for cusec in desc.get("cusec", sorted({k[0] for k in acumulado})):
        for periodo in periodos:
            for clave in combos:
                k = (cusec, periodo, clave)
                if k not in acumulado:
                    acumulado[k] = {m: (None, "sin_fila") for m in medidas}
                    sin_fila += 1
    tabla = []
    for (cusec, periodo, clave), slot in sorted(acumulado.items()):
        base = {"cusec": cusec, "periodo": periodo}
        for alias, cod, des in clave:
            base[f"{alias}_cod"] = cod
            base[f"{alias}_des"] = des
        for m in medidas:
            val, mk = slot[m]
            tabla.append({**base, "medida": m, "valor": val, "marca": mk})
    info = {"id": id_, "filas_crudas": filas_crudas, "claves": len(acumulado), "filas_largas": len(tabla), "claves_sin_fila": sin_fila,
            "descartadas": descartadas, "medidas": medidas,
            "dimensiones": [h["alias"] for h in orden_dims if not es_temporal(h) and h["alias"] != desc["jerarquia"]["alias"]],
            "titulo": meta["metainfo"]["title"], "actividad": meta["metainfo"]["activity"]}
    (d / f"{pre}normalizada.json").write_text(json.dumps({"info": info, "tabla": tabla}, ensure_ascii=False), encoding="utf-8")
    return tabla, info


def nodos_por_cod(arbol: dict) -> dict:
    """{cod: id interno} de todo el árbol (para filtrar dimensiones no territoriales)."""
    out = {}

    def rec(n):
        out.setdefault(str(n["cod"]), []).append(str(n["id"]))
        for c in n.get("children") or []:
            rec(c)
    rec(arbol["data"])
    return out
