#!/usr/bin/env python3
"""Vigilancia de datos nuevos en las fuentes del manifiesto (P04).

Comprueba, sin tocar datos/, si el INE y el IECA han publicado datos nuevos o
revisados de las tablas que usa la página:

- INE, tablas Tempus del ADRH y del Censo Anual (fuentes «adrh» y «censo» del
  manifiesto): último año publicado (DATOS_TABLA/<id>?nult=1) frente a los
  años de datos/; fecha de última modificación de la tabla (TABLAS_OPERACION)
  frente a la fecha de consulta de la procedencia; huella SHA-256 del último
  año normalizado frente a la referencia.
- INE, estadística experimental de viviendas turísticas, tabla 5 (fuente
  «vt»): ediciones de la página de descarga frente a la referencia, y fecha y
  tamaño de los ficheros de las ediciones cargadas.
- IECA, consultas BADEA de la procedencia (EPABRA, SIMA, SERPAVI vía SIMA,
  DEGURBA): repite cada petición cuya huella consta (sha256_crudos de datos/
  o índice de la caché de descarga) y compara la huella SHA-256 de la
  respuesta.

Uso:
  python3 herramientas/vigila_fuentes.py               # comprueba e informa
  python3 herramientas/vigila_fuentes.py --incidencias # además abre incidencias en GitHub
  python3 herramientas/vigila_fuentes.py referencia --cache-ieca DIR  # regenera la referencia

Salidas: vigilancia.json y vigilancia.md (informe). Código de salida 0 si se
pudo comprobar todo y no hay cambios, 1 si hay cambios, 2 si algún servidor
no respondió (y no hay cambios), 3 por error de uso.

Solo biblioteca estándar. Respeta HTTPS_PROXY y SSL_CERT_FILE.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "datos"
REFERENCIA = RAIZ / "herramientas" / "vigilancia" / "referencia.json"

INE_TEMPUS = "https://www.ine.es/wstempus/js/ES/"
INE_JAXI = "https://www.ine.es/jaxiT3/files/t/es/json/{id}.json"
VT_BASE = "https://www.ine.es/experimental/viv_turistica/"
VT_DESCARGA = VT_BASE + "exp_viv_turistica_descarga.htm"
IECA = "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/intranet/admin/rest/v1.0/"
# Intermedio de la FNMT que www.ine.es no siempre envía (campo AIA de su certificado).
FNMT_INTERMEDIO = "http://www.cert.fnmt.es/certs/ACCOMP.crt"
OPERACIONES_INE = {"adrh": 353, "censo": 463}  # ADRH y Censo de Población (CENSOP)
MESES = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7, "Aug": 8,
         "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
PAUSA = 0.3
AGENTE = "almeria-por-secciones-vigilancia/1.0 (+https://github.com/jsprados/almeria-por-secciones)"


def ahora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ red

class Red:
    """GET con reintentos, pausa entre peticiones y registro de cada servidor."""

    def __init__(self):
        self.ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or None)
        self.intermedio = False
        self.servidores: dict[str, dict] = {}
        self._ultima = 0.0

    def _anota(self, url, estado, detalle=""):
        host = urllib.parse.urlsplit(url).hostname
        s = self.servidores.setdefault(host, {"peticiones": 0, "correctas": 0, "fallos": []})
        s["peticiones"] += 1
        if estado == "ok":
            s["correctas"] += 1
        elif len(s["fallos"]) < 5:
            s["fallos"].append(f"{detalle} ({url[:120]})")

    def _carga_intermedio(self):
        """Añade el intermedio FNMT al contexto. Solo se acepta si encadena con una raíz del sistema."""
        if self.intermedio:
            return False
        self.intermedio = True
        try:
            der = urllib.request.urlopen(FNMT_INTERMEDIO, timeout=30).read()
            pem = ssl.DER_cert_to_PEM_cert(der)
            self.ctx.load_verify_locations(cadata=pem)
            self._anota(FNMT_INTERMEDIO, "ok")
            return True
        except Exception as e:  # noqa: BLE001
            self._anota(FNMT_INTERMEDIO, "error", type(e).__name__)
            return False

    def get(self, url, metodo="GET", intentos=3, tiempo=90):
        """Devuelve (estado HTTP, cabeceras, cuerpo bytes) o lanza RuntimeError."""
        espera = 2.0
        ultimo = ""
        for n in range(1, intentos + 1):
            dt = time.monotonic() - self._ultima
            if dt < PAUSA:
                time.sleep(PAUSA - dt)
            req = urllib.request.Request(url, method=metodo, headers={"User-Agent": AGENTE})
            try:
                t0 = time.monotonic()
                with urllib.request.urlopen(req, timeout=tiempo, context=self.ctx) as r:
                    cuerpo = r.read() if metodo == "GET" else b""
                    self._ultima = time.monotonic()
                    self._anota(url, "ok")
                    if os.environ.get("VIGILA_TRAZA"):
                        print(f"{ahora()} {r.status} {len(cuerpo)} B {self._ultima - t0:.1f} s {url[:110]}",
                              file=sys.stderr, flush=True)
                    return r.status, dict(r.headers), cuerpo
            except urllib.error.HTTPError as e:
                self._ultima = time.monotonic()
                ultimo = f"HTTP {e.code}"
                if e.code < 500 and e.code != 429:
                    break
            except urllib.error.URLError as e:
                self._ultima = time.monotonic()
                razon = e.reason
                ultimo = f"{type(razon).__name__}: {razon}"
                if isinstance(razon, ssl.SSLCertVerificationError) and self._carga_intermedio():
                    continue
            except (TimeoutError, ConnectionError, OSError) as e:
                self._ultima = time.monotonic()
                ultimo = type(e).__name__
            if n < intentos:
                time.sleep(espera)
                espera *= 2
        self._anota(url, "error", ultimo)
        raise RuntimeError(f"{ultimo} en {url}")


# ------------------------------------------------------------------ procedencia

def manifiesto() -> dict:
    return json.loads((DATOS / "manifiesto.json").read_text(encoding="utf-8"))


def _fecha_max(fechas) -> str | None:
    fs = [f for f in (fechas or []) if f]
    return max(fs) if fs else None


def tablas_ine(m: dict) -> dict:
    """{id: {fuente, anios, ultimo, consulta}} de las fuentes adrh y censo del manifiesto."""
    out = {}
    for fuente in OPERACIONES_INE:
        for t in m["fuentes"][fuente]["tablas"]:
            anios = [int(a) for a in t.get("anios", [])]
            out[str(t["tabla"])] = {"fuente": fuente, "anios": anios, "ultimo": max(anios) if anios else None,
                                    "consulta": _fecha_max(t.get("consulta")), "ficheros": t.get("ficheros", [])}
    return out


def _ints(x):
    if isinstance(x, bool):
        return
    if isinstance(x, int):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _ints(v)
    elif isinstance(x, list):
        for v in x:
            yield from _ints(v)


def consultas_ieca(m: dict) -> dict:
    """{id: {fuentes:set, ficheros:set, peticiones:{url: sha}}} desde manifiesto y procedencia de datos/."""
    ids: dict[int, dict] = {}

    def alta(i, fuente=None, fichero=None):
        e = ids.setdefault(int(i), {"fuentes": set(), "ficheros": set(), "peticiones": {}})
        if fuente:
            e["fuentes"].add(fuente)
        if fichero:
            e["ficheros"].add(fichero)
        return e

    for fuente, v in m["fuentes"].items():
        if "consultas" in v:
            for i in _ints(v["consultas"]):
                alta(i, fuente)
    for f in sorted(DATOS.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        p = d.get("procedencia") if isinstance(d, dict) else None
        if not isinstance(p, dict):
            continue
        cb = p.get("consultas_badea")
        if cb:
            for i in _ints(cb):
                alta(i, fichero=f.stem)
            if isinstance(cb, dict):
                for a, v in cb.items():
                    if re.fullmatch(r"\d{4}", str(a)):
                        for i in _ints(v):
                            ids[int(i)].setdefault("anio", int(a))
        crudos = p.get("sha256_crudos")
        if isinstance(crudos, dict):
            for k, v in crudos.items():
                if isinstance(v, str) and re.fullmatch(r"\d+", k):  # {id: sha} de la consulta completa
                    alta(k, fichero=f.stem)["peticiones"].setdefault(IECA + f"consulta/{k}", v)
                elif isinstance(v, dict):  # {anio: {nombre: {url, sha256}}}
                    for x in v.values():
                        if isinstance(x, dict) and "url" in x and "sha256" in x:
                            mm = re.search(r"/consulta/(\d+)", x["url"])
                            if mm:
                                alta(mm.group(1), fichero=f.stem)["peticiones"].setdefault(x["url"], x["sha256"])
    return ids


# ------------------------------------------------------------------ INE

def _fecha_ine(s: str) -> str | None:
    """'Thu Oct 15 09:00:00 CEST 2026' -> '2026-10-15'."""
    mm = re.match(r"\w{3} (\w{3}) (\d{1,2}) [\d:]+ \w+ (\d{4})", s or "")
    if not mm:
        return None
    return f"{mm.group(3)}-{MESES[mm.group(1)]:02d}-{int(mm.group(2)):02d}"


def ine_tablas_operacion(red: Red, op: int) -> dict:
    _, _, b = red.get(INE_TEMPUS + f"TABLAS_OPERACION/{op}")
    return {str(t["Id"]): t for t in json.loads(b)}


def ine_ultimo(red: Red, tabla: str) -> dict:
    _, _, b = red.get(INE_TEMPUS + f"DATOS_TABLA/{tabla}?nult=1", tiempo=240)
    series = json.loads(b)
    norm, anios, con_dato, secretos = [], {}, 0, 0
    for s in sorted(series, key=lambda x: x["COD"]):
        datos = [(x.get("Anyo"), x.get("FK_Periodo"), x.get("FK_TipoDato"), x.get("Valor"), bool(x.get("Secreto")))
                 for x in s.get("Data") or []]
        norm.append([s["COD"], datos])
        for a, _p, _t, v, sec in datos:
            anios[a] = anios.get(a, 0) + 1
            con_dato += v is not None
            secretos += sec
    huella = hashlib.sha256(json.dumps(norm, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    ultimo = max((a for a in anios if a is not None), default=None)
    return {"ultimo_anio": ultimo, "series": len(series), "series_ultimo_anio": anios.get(ultimo, 0),
            "con_valor": con_dato, "secretos": secretos, "huella_ultimo_anio": huella}


def comprueba_ine(red, m, ref, cambios, avisos):
    tabs = tablas_ine(m)
    meta = {}
    for fuente, op in OPERACIONES_INE.items():
        try:
            meta.update(ine_tablas_operacion(red, op))
        except RuntimeError as e:
            avisos.append(f"INE: no responde TABLAS_OPERACION/{op} ({e})")
    filas = []
    for tid, t in tabs.items():
        fila = {"tabla": tid, "fuente": t["fuente"], "anios_datos": f"{min(t['anios'])}-{t['ultimo']}" if t["anios"] else "",
                "consulta": t["consulta"]}
        mt = meta.get(tid)
        if mt:
            fila["nombre"] = mt.get("Nombre")
            fila["ultima_modificacion"] = _fecha_ine(mt.get("Ultima_Modificacion"))
        elif meta:
            avisos.append(f"INE: la tabla {tid} ya no figura en su operación")
        try:
            u = ine_ultimo(red, tid)
            fila.update(u)
        except RuntimeError as e:
            avisos.append(f"INE: no responde DATOS_TABLA/{tid} ({e})")
            filas.append(fila)
            continue
        r = (ref.get("ine") or {}).get(tid, {})
        motivos = []
        if u["ultimo_anio"] and t["ultimo"] and u["ultimo_anio"] > t["ultimo"]:
            motivos.append(f"año nuevo: el INE publica {u['ultimo_anio']} y datos/ llega a {t['ultimo']}")
        if fila.get("ultima_modificacion") and t["consulta"] and fila["ultima_modificacion"] > t["consulta"]:
            motivos.append(f"tabla modificada el {fila['ultima_modificacion']}, después de la consulta de datos/ ({t['consulta']})")
        if r.get("huella_ultimo_anio") and r["huella_ultimo_anio"] != u["huella_ultimo_anio"]:
            motivos.append(f"la huella del año {u['ultimo_anio']} cambia respecto a la referencia del {ref.get('fecha', '?')}")
        if not r:
            avisos.append(f"INE: la tabla {tid} no tiene referencia de huella")
        fila["estado"] = "cambio" if motivos else "sin_cambios"
        if motivos:
            cambios.append({"titulo": f"Datos nuevos: tabla {tid}", "origen": "INE", "tabla": tid,
                            "nombre": fila.get("nombre"), "motivos": motivos, "fila": fila, "referencia": r,
                            "ficheros": t["ficheros"],
                            "enlace": f"https://www.ine.es/jaxiT3/Tabla.htm?t={tid}"})
        filas.append(fila)
    return filas


# ------------------------------------------------------------------ vivienda turística

def vt_ediciones(red) -> list[str]:
    _, _, b = red.get(VT_DESCARGA)
    return sorted(set(re.findall(r"exp_viv_turistica_tabla5_([A-Z]{3}\d{4})\.xlsx", b.decode("utf-8", "replace"))))


def vt_fichero(red, edicion) -> dict:
    url = VT_BASE + f"exp_viv_turistica_tabla5_{edicion}.xlsx"
    _, h, _ = red.get(url, metodo="HEAD")
    h = {k.lower(): v for k, v in h.items()}
    lm = h.get("last-modified")
    return {"url": url, "last_modified": parsedate_to_datetime(lm).strftime("%Y-%m-%dT%H:%M:%SZ") if lm else None,
            "bytes": int(h["content-length"]) if h.get("content-length") else None}


def _edicion_periodo(e: str) -> str:
    return "vt" + e[3:] + {"FEB": "02", "MAY": "05", "AGO": "08", "NOV": "11"}.get(e[:3], "??")


def comprueba_vt(red, m, ref, cambios, avisos):
    rv = ref.get("vt") or {}
    cargadas = m["fuentes"]["vt"].get("periodos", [])
    try:
        eds = vt_ediciones(red)
    except RuntimeError as e:
        avisos.append(f"INE viviendas turísticas: no responde la página de descarga ({e})")
        return {}
    nuevas = [e for e in eds if e not in rv.get("ediciones", [])]
    ficheros, motivos = {}, []
    for e in eds:
        if _edicion_periodo(e) not in cargadas:
            continue
        try:
            ficheros[e] = vt_fichero(red, e)
        except RuntimeError as er:
            avisos.append(f"INE viviendas turísticas: no responde {e} ({er})")
            continue
        r = (rv.get("ficheros") or {}).get(e)
        if r and (r.get("last_modified"), r.get("bytes")) != (ficheros[e]["last_modified"], ficheros[e]["bytes"]):
            motivos.append(f"el fichero de {e} cambia: {r.get('last_modified')} / {r.get('bytes')} B → "
                           f"{ficheros[e]['last_modified']} / {ficheros[e]['bytes']} B")
    if nuevas:
        motivos.insert(0, "edición nueva en la página de descarga: " + ", ".join(nuevas))
    faltan = [p for p in cargadas if p not in {_edicion_periodo(e) for e in eds}]
    if faltan:
        avisos.append("INE viviendas turísticas: ediciones cargadas que ya no figuran en la página: " + ", ".join(faltan))
    if motivos:
        cambios.append({"titulo": "Datos nuevos: tabla 5 de viviendas turísticas", "origen": "INE", "tabla": "5",
                        "nombre": "Viviendas turísticas, plazas y porcentaje. Distritos y secciones (estadística experimental)",
                        "motivos": motivos, "fila": {"ediciones_pagina": eds, "periodos_datos": cargadas},
                        "referencia": {"ediciones": rv.get("ediciones")}, "ficheros": m["fuentes"]["vt"]["tablas"][0]["ficheros"],
                        "enlace": VT_BASE + "exp_viv_turistica_tablas.htm"})
    return {"ediciones_pagina": eds, "periodos_datos": cargadas, "nuevas": nuevas, "ficheros": ficheros,
            "estado": "cambio" if motivos else "sin_cambios"}


# ------------------------------------------------------------------ IECA

def _filas_ieca(cuerpo: bytes) -> int | None:
    try:
        d = json.loads(cuerpo)
    except json.JSONDecodeError:
        return None
    return len(d.get("data") or []) if isinstance(d, dict) else None


def comprueba_ieca(red, ref, cambios, avisos):
    filas = []
    for cid, r in sorted((ref.get("ieca") or {}).items(), key=lambda x: int(x[0])):
        pet = r.get("peticiones") or []
        fila = {"consulta": cid, "fuentes": r.get("fuentes"), "anio": r.get("anio"), "titulo": r.get("titulo"),
                "peticiones": len(pet), "iguales": 0, "distintas": 0, "sin_respuesta": 0, "filas": 0}
        distintas = []
        for p in pet:
            try:
                _, h, b = red.get(p["url"])
            except RuntimeError as e:
                fila["sin_respuesta"] += 1
                continue
            tipo = {k.lower(): v for k, v in h.items()}.get("content-type", "")
            if "json" not in tipo:  # BADEA responde 200 con HTML cuando falla
                fila["sin_respuesta"] += 1
                red._anota(p["url"], "error", f"respuesta no JSON ({tipo})")
                continue
            sha = hashlib.sha256(b).hexdigest()
            fila["filas"] += _filas_ieca(b) or 0
            if sha == p["sha256"]:
                fila["iguales"] += 1
            else:
                fila["distintas"] += 1
                distintas.append({"url": p["url"], "antes": p["sha256"], "ahora": sha, "origen": p.get("origen")})
        if fila["sin_respuesta"]:
            avisos.append(f"IECA: la consulta {cid} no respondió en {fila['sin_respuesta']} de {len(pet)} peticiones")
        fila["estado"] = "cambio" if distintas else ("sin_respuesta" if fila["sin_respuesta"] == len(pet) and pet else "sin_cambios")
        if distintas:
            cambios.append({"titulo": f"Datos nuevos: tabla {cid}", "origen": "IECA", "tabla": cid,
                            "nombre": r.get("titulo"),
                            "motivos": [f"{len(distintas)} de {len(pet)} respuestas de la consulta BADEA {cid} "
                                        f"({r.get('anio') or 'año sin declarar'}) tienen otra huella SHA-256 que la de la procedencia"],
                            "fila": fila, "referencia": {"distintas": distintas[:10]}, "ficheros": r.get("ficheros", []),
                            "enlace": IECA + f"consulta/metainfo/{cid}"})
        filas.append(fila)
    return filas


# ------------------------------------------------------------------ referencia

def genera_referencia(red: Red, cache_ieca: Path | None) -> dict:
    m = manifiesto()
    ref = {"fecha": ahora()[:10], "generado": ahora(), "script": "herramientas/vigila_fuentes.py referencia",
           "nota": ("Huellas de referencia. INE: estado del servidor el día de «fecha» (la procedencia de datos/ no guarda "
                    "huella de las descargas del INE); al generarla se comprueba que el último año y la fecha de "
                    "modificación de cada tabla cuadran con datos/. IECA: huellas SHA-256 de las respuestas con las "
                    "que se construyó datos/ (sha256_crudos de la procedencia o índice de la caché de descarga), no "
                    "las de hoy. Vivienda turística: ediciones y cabeceras de los ficheros el día de «fecha»."),
           "ine": {}, "vt": {}, "ieca": {}}
    for tid in tablas_ine(m):
        ref["ine"][tid] = ine_ultimo(red, tid)
    meta = {}
    for op in OPERACIONES_INE.values():
        meta.update(ine_tablas_operacion(red, op))
    for tid in ref["ine"]:
        if tid in meta:
            ref["ine"][tid]["ultima_modificacion"] = _fecha_ine(meta[tid]["Ultima_Modificacion"])
    eds = vt_ediciones(red)
    cargadas = m["fuentes"]["vt"].get("periodos", [])
    ref["vt"] = {"ediciones": eds,
                 "ficheros": {e: vt_fichero(red, e) for e in eds if _edicion_periodo(e) in cargadas}}
    for cid, e in sorted(consultas_ieca(m).items()):
        pet = [{"url": u, "sha256": s, "origen": "procedencia de datos/ (sha256_crudos)"} for u, s in sorted(e["peticiones"].items())]
        vistas = {p["url"] for p in pet}
        titulo = None
        if cache_ieca:
            idx_p = cache_ieca / str(cid) / "indice.json"
            if idx_p.exists():
                idx = json.loads(idx_p.read_text(encoding="utf-8"))
                for nombre, x in sorted(idx.items()):
                    if nombre.startswith("jerarquia") or x["url"] in vistas:
                        continue
                    if nombre == "metainfo.json" or re.fullmatch(r"(p\d+_|dist_)?lote_\d+\.json|descarga_completa\.json", nombre):
                        pet.append({"url": x["url"], "sha256": x["sha256"],
                                    "origen": f"caché de descarga ({nombre}, {x.get('fecha_consulta', '')[:10]})"})
                        vistas.add(x["url"])
                mi = cache_ieca / str(cid) / "metainfo.json"
                if mi.exists():
                    titulo = json.loads(mi.read_text(encoding="utf-8"))["metainfo"].get("title")
        anio = e.get("anio")
        for fuente in e["fuentes"]:
            for a, v in (m["fuentes"][fuente].get("consultas") or {}).items():
                if cid in set(_ints(v)) and re.fullmatch(r"\d{4}", str(a)):
                    anio = int(a)
        ref["ieca"][str(cid)] = {"fuentes": sorted(e["fuentes"]), "ficheros": sorted(e["ficheros"]), "anio": anio,
                                 "titulo": titulo, "peticiones": pet}
    return ref


# ------------------------------------------------------------------ informe e incidencias

def informe_md(res: dict) -> str:
    L = [f"# Vigilancia de fuentes, {res['fecha']}", "",
         f"Referencia: {res['referencia']}. Cambios: {len(res['cambios'])}. Avisos: {len(res['avisos'])}.", ""]
    L += ["## Servidores", "", "| Servidor | Peticiones | Correctas | Fallos |", "|---|---:|---:|---|"]
    for h, s in sorted(res["servidores"].items()):
        L.append(f"| {h} | {s['peticiones']} | {s['correctas']} | {'; '.join(s['fallos']) or ''} |")
    L += ["", "## INE, tablas Tempus", "",
          "| Tabla | Fuente | Años en datos/ | Último año INE | Modificada | Consulta datos/ | Series | Series último año | Estado |",
          "|---|---|---|---:|---|---|---:|---:|---|"]
    for f in res["ine"]:
        L.append(f"| {f['tabla']} | {f['fuente']} | {f.get('anios_datos', '')} | {f.get('ultimo_anio', '')} | "
                 f"{f.get('ultima_modificacion', '')} | {f.get('consulta', '')} | {f.get('series', '')} | "
                 f"{f.get('series_ultimo_anio', '')} | {f.get('estado', 'sin_respuesta')} |")
    vt = res.get("vt") or {}
    if vt:
        L += ["", "## INE, viviendas turísticas (tabla 5)", "",
              f"Ediciones en la página: {', '.join(vt.get('ediciones_pagina', []))}. Cargadas en datos/: "
              f"{', '.join(vt.get('periodos_datos', []))}. Nuevas respecto a la referencia: {', '.join(vt.get('nuevas', [])) or 'ninguna'}. "
              f"Estado: {vt.get('estado')}."]
    L += ["", "## IECA, consultas BADEA", "",
          "| Consulta | Fuente | Año | Peticiones | Iguales | Distintas | Sin respuesta | Filas | Estado |",
          "|---:|---|---:|---:|---:|---:|---:|---:|---|"]
    for f in res["ieca"]:
        L.append(f"| {f['consulta']} | {', '.join(f['fuentes'] or [])} | {f.get('anio') or ''} | {f['peticiones']} | "
                 f"{f['iguales']} | {f['distintas']} | {f['sin_respuesta']} | {f['filas']} | {f['estado']} |")
    if res["avisos"]:
        L += ["", "## Avisos", ""] + [f"- {a}" for a in res["avisos"]]
    if res["cambios"]:
        L += ["", "## Cambios", ""]
        for c in res["cambios"]:
            L.append(f"- **{c['titulo']}**: " + "; ".join(c["motivos"]))
    return "\n".join(L) + "\n"


def cuerpo_incidencia(c: dict, res: dict) -> str:
    f = c["fila"]
    huella = hashlib.sha256(json.dumps(c["motivos"], ensure_ascii=False).encode()).hexdigest()[:16]
    L = [f"La vigilancia semanal del {res['fecha']} detecta un cambio en **{c['origen']}, tabla {c['tabla']}**"
         + (f" ({c['nombre']})" if c.get("nombre") else "") + ".", "",
         "**Qué cambia**", ""] + [f"- {x}" for x in c["motivos"]]
    L += ["", "**Recuentos**", ""]
    if c["origen"] == "INE" and "series" in f:
        L += [f"- Último año publicado: {f.get('ultimo_anio')} (datos/: {f.get('anios_datos')})",
              f"- Fecha de última modificación de la tabla en el INE: {f.get('ultima_modificacion')}; consulta de datos/: {f.get('consulta')}",
              f"- Series de la tabla: {f.get('series')}; con dato en el último año: {f.get('series_ultimo_anio')}; "
              f"valores no nulos: {f.get('con_valor')}; marcados como secreto: {f.get('secretos')}",
              f"- Huella SHA-256 del último año: `{f.get('huella_ultimo_anio')}` (referencia: `{c['referencia'].get('huella_ultimo_anio')}`)"]
    elif c["origen"] == "IECA":
        L += [f"- Peticiones repetidas: {f['peticiones']}; iguales: {f['iguales']}; distintas: {f['distintas']}; "
              f"sin respuesta: {f['sin_respuesta']}; filas devueltas: {f['filas']}"]
        L += [f"- `{d['url'][:150]}`: `{d['antes'][:12]}…` → `{d['ahora'][:12]}…`" for d in c["referencia"].get("distintas", [])]
    else:
        L += [f"- Ediciones en la página: {', '.join(f.get('ediciones_pagina', []))}",
              f"- Periodos cargados en datos/: {', '.join(f.get('periodos_datos', []))}"]
    L += ["", f"Ficheros de datos/ afectados: {', '.join(c['ficheros']) or 'ninguno declarado'}.",
          f"Fuente: {c['enlace']}", "",
          "La vigilancia no toca datos/. Para incorporar el cambio: descargar la tabla, cargarla con las reglas del "
          "proyecto (unión, secreto, agregación), revisar el informe de diferencias y publicar con el sí del autor.",
          "", f"<!-- vigilancia:{c['titulo']}:{huella} -->"]
    return "\n".join(L)


def abre_incidencias(red: Red, res: dict, repo: str, token: str) -> list:
    api = f"https://api.github.com/repos/{repo}/issues"
    cab = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": AGENTE,
           "X-GitHub-Api-Version": "2022-11-28"}

    def llama(url, datos=None, metodo="GET"):
        req = urllib.request.Request(url, data=json.dumps(datos).encode() if datos else None, method=metodo, headers=cab)
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"null")

    abiertas = []
    pagina = 1
    while True:
        lote = llama(f"{api}?state=open&per_page=100&page={pagina}")
        abiertas += [i for i in lote if "pull_request" not in i]
        if len(lote) < 100:
            break
        pagina += 1
    hechas = []
    for c in res["cambios"]:
        cuerpo = cuerpo_incidencia(c, res)
        marca = cuerpo.rsplit("<!-- ", 1)[1]
        ya = next((i for i in abiertas if i["title"] == c["titulo"]), None)
        if ya:
            comentarios = llama(ya["comments_url"] + "?per_page=100")
            if marca in (ya.get("body") or "") or any(marca in (x.get("body") or "") for x in comentarios):
                hechas.append({"titulo": c["titulo"], "accion": "ya abierta, sin novedad", "url": ya["html_url"]})
                continue
            llama(ya["comments_url"], {"body": cuerpo}, "POST")
            hechas.append({"titulo": c["titulo"], "accion": "comentario", "url": ya["html_url"]})
        else:
            i = llama(api, {"title": c["titulo"], "body": cuerpo}, "POST")
            hechas.append({"titulo": c["titulo"], "accion": "abierta", "url": i["html_url"]})
    return hechas


# ------------------------------------------------------------------ principal

def comprueba(args) -> int:
    red = Red()
    m = manifiesto()
    ref = json.loads(REFERENCIA.read_text(encoding="utf-8")) if REFERENCIA.exists() else {}
    cambios, avisos = [], []
    if not ref:
        avisos.append("No hay referencia de huellas: solo se comparan años y fechas con datos/")
    res = {"fecha": ahora()[:10], "inicio": ahora(), "referencia": ref.get("fecha", "ninguna")}
    res["ine"] = comprueba_ine(red, m, ref, cambios, avisos) if "ine" in args.fuentes else []
    res["vt"] = comprueba_vt(red, m, ref, cambios, avisos) if "vt" in args.fuentes else {}
    res["ieca"] = comprueba_ieca(red, ref, cambios, avisos) if "ieca" in args.fuentes else []
    res.update(fin=ahora(), cambios=cambios, avisos=avisos, servidores=red.servidores)
    if args.incidencias and cambios:
        token, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
        if not (token and repo):
            avisos.append("--incidencias sin GITHUB_TOKEN o GITHUB_REPOSITORY: no se abre ninguna")
        else:
            res["incidencias"] = abre_incidencias(red, res, repo, token)
    Path(args.json).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    md = informe_md(res)
    Path(args.md).write_text(md, encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(md)
    print(f"Cambios: {len(cambios)}. Avisos: {len(avisos)}.")
    for c in cambios:
        print(" -", c["titulo"], "|", "; ".join(c["motivos"]))
    for a in avisos:
        print(" !", a)
    for h, s in sorted(red.servidores.items()):
        print(f"   {h}: {s['correctas']}/{s['peticiones']} correctas")
    if cambios:
        return 1
    return 2 if any(s["correctas"] < s["peticiones"] for s in red.servidores.values()) else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("orden", nargs="?", default="comprueba", choices=["comprueba", "referencia"])
    ap.add_argument("--fuentes", default="ine,vt,ieca", type=lambda s: set(s.split(",")))
    ap.add_argument("--incidencias", action="store_true", help="abre o comenta incidencias en GitHub si hay cambios")
    ap.add_argument("--json", default="vigilancia.json")
    ap.add_argument("--md", default="vigilancia.md")
    ap.add_argument("--cache-ieca", type=Path, help="caché de descarga del IECA (cache/ieca/<id>/indice.json)")
    args = ap.parse_args(argv)
    if args.orden == "referencia":
        ref = genera_referencia(Red(), args.cache_ieca)
        REFERENCIA.parent.mkdir(parents=True, exist_ok=True)
        REFERENCIA.write_text(json.dumps(ref, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        n = sum(len(v["peticiones"]) for v in ref["ieca"].values())
        print(f"Referencia: {len(ref['ine'])} tablas INE, {len(ref['vt']['ediciones'])} ediciones VT, "
              f"{len(ref['ieca'])} consultas IECA con {n} peticiones")
        return 0
    return comprueba(args)


if __name__ == "__main__":
    sys.exit(main())
