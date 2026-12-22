#!/usr/bin/env python3
"""Vigilancia de datos nuevos en las fuentes del manifiesto (P04).

Comprueba, sin tocar datos/, si el INE y el IECA han publicado datos nuevos o
revisados de las tablas que usa la página:

- INE, tablas Tempus del ADRH, del Censo Anual, del IPVA y de viviendas
  turísticas (fuentes «adrh», «censo», «ipva» y «vt» del manifiesto): último
  año publicado (DATOS_TABLA/<id>?nult=1) frente a los años de datos/; fecha
  de última modificación de la tabla (TABLAS_OPERACION) y huella SHA-256 del
  último año normalizado frente a la referencia.
- INE, seccionado y callejero: si ya se puede descargar el fichero de un año
  posterior al último cargado (se descarga aparte y hay que casarlo a mano).
- INE, estadística experimental de viviendas turísticas, tabla 5 (fuente
  «vt»), que no está en Tempus: ediciones de la página de descarga y fecha y
  tamaño de sus ficheros frente a la referencia.
- Ministerio de Vivienda, base de datos SERPAVI del alquiler (fuente «alq»):
  enlace de la página del Ministerio, fecha y tamaño del fichero frente a la
  referencia.
- IECA, consultas BADEA de la procedencia (EPABRA, SIMA, DEGURBA): repite
  cada petición cuya huella consta (sha256_crudos de datos/ o índice de la
  caché de descarga) y compara la huella SHA-256 de la respuesta.
- Fuentes cuyo año nuevo no se puede descubrir desde aquí (cada año del IECA
  es una consulta con otro número): si hace un año o más de la última
  consulta, avisa de que toca mirarlas a mano.

Uso:
  python3 herramientas/vigila_fuentes.py               # comprueba e informa
  python3 herramientas/vigila_fuentes.py --incidencias # además abre incidencias en GitHub
  python3 herramientas/vigila_fuentes.py referencia --cache-ieca DIR  # regenera la referencia entera
  python3 herramientas/vigila_fuentes.py referencia-cadena  # pone al día solo la de las tablas de la cadena

La referencia de lo que rehace la cadena (tablas y viviendas turísticas del INE
y base SERPAVI) la renueva el flujo «Actualización de datos» en la misma pull
request que lleva los cambios a datos/: hasta que se fusiona, la vigilancia
sigue avisando del mismo cambio.

Salidas: vigilancia.json y vigilancia.md (informe). Código de salida 0 si se
pudo comprobar todo y no hay cambios, 1 si hay cambios, 2 si algún servidor
no respondió (y no hay cambios), 3 por error de uso.

Solo biblioteca estándar. Respeta HTTPS_PROXY y SSL_CERT_FILE. La variable de
entorno ATLAS_AGENTE cambia el agente HTTP con el que se identifica.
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

import incidencia

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "construir"))
import serpavi  # noqa: E402
import turisticas  # noqa: E402

DATOS = RAIZ / "datos"
REFERENCIA = RAIZ / "herramientas" / "vigilancia" / "referencia.json"

INE_TEMPUS = "https://www.ine.es/wstempus/js/ES/"
INE_JAXI = "https://www.ine.es/jaxiT3/files/t/es/json/{id}.json"
IECA = "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/intranet/admin/rest/v1.0/"
# Intermedio de la FNMT que www.ine.es no siempre envía (campo AIA de su certificado).
FNMT_INTERMEDIO = "http://www.cert.fnmt.es/certs/ACCOMP.crt"
OPERACIONES_INE = {"adrh": 353, "censo": 463, "ipva": 432, "vt": 410}  # ADRH, Censo de Población (CENSOP), IPVA y VTE
TABLA_VT = "5"  # libros xlsx, uno por edición: comprueba_vt()
MESES = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6, "Jul": 7, "Aug": 8,
         "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
PAUSA = 0.3
CODIGO_FINO, NOMBRE_FINO = re.compile(r"SECC|DIST"), re.compile(r"\bsecci[oó]n(es)?\b|\bdistritos?\b", re.I)
# Forma habitual de los robots: la página del Ministerio de Vivienda responde 404 a los agentes que no la llevan.
AGENTE = "Mozilla/5.0 (compatible; {})".format(
    os.environ.get("ATLAS_AGENTE") or "almeria-por-secciones-vigilancia/1.0; +https://github.com/jsprados/almeria-por-secciones")
INE_SECCIONADO = "https://www.ine.es/prodyser/cartografia/seccionado_{anio}.zip"
INE_CALLEJERO = "https://www.ine.es/prodyser/callejero/caj_esp/caj_esp_01{anio}.zip"
# Fuentes con un identificador nuevo por año: no hay forma de descubrirlo desde la consulta conocida.
REVISION_ANUAL = {
    "epabra": ("EPABRA (IECA), indicadores por secciones censales", "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/dega/"),
    "sima": ("SIMA (IECA), Censo Anual de Población por secciones censales", "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/dega/sistema-de-informacion-multiterritorial-de-andalucia-sima"),
    "est": ("Directorio de empresas y establecimientos (IECA)", "https://www.juntadeandalucia.es/institutodeestadisticaycartografia/dega/"),
}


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

    def existe(self, url) -> bool:
        """True si el fichero está publicado (200) y False si no (404). Otra respuesta es un fallo."""
        dt = time.monotonic() - self._ultima
        if dt < PAUSA:
            time.sleep(PAUSA - dt)
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": AGENTE})
        try:
            with urllib.request.urlopen(req, timeout=60, context=self.ctx):
                self._ultima = time.monotonic()
                self._anota(url, "ok")
                return True
        except urllib.error.HTTPError as e:
            self._ultima = time.monotonic()
            if e.code == 404:
                self._anota(url, "ok")
                return False
            detalle = f"HTTP {e.code}"
        except OSError as e:
            detalle = type(e).__name__
        self._anota(url, "error", detalle)
        raise RuntimeError(f"{detalle} en {url}")


# ------------------------------------------------------------------ procedencia

def manifiesto() -> dict:
    return json.loads((DATOS / "manifiesto.json").read_text(encoding="utf-8"))


def _fecha_max(fechas) -> str | None:
    fs = [f for f in (fechas or []) if f]
    return max(fs) if fs else None


def tablas_ine(m: dict) -> dict:
    """{id: {fuente, anios, ultimo, consulta}} de las fuentes del manifiesto que salen de Tempus."""
    out = {}
    for fuente in OPERACIONES_INE:
        for t in m["fuentes"][fuente]["tablas"]:
            if not str(t["tabla"]).isdigit() or t["tabla"] == TABLA_VT:
                continue
            anios = [int(a) for a in t.get("anios", [])] or sorted({int(p[2:6]) for p in t.get("periodos", [])})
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
    del_ine = set(tablas_ine(m))  # la cadena también anota la huella de sus tablas en sha256_crudos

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
                if isinstance(v, str) and k.isdigit() and k not in del_ine:  # {id: sha} de la consulta completa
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
        base = r.get("ultima_modificacion") or t["consulta"]
        if fila.get("ultima_modificacion") and base and fila["ultima_modificacion"] > base:
            motivos.append(f"tabla modificada el {fila['ultima_modificacion']}, después de la última comprobada ({base})")
        if r.get("huella_ultimo_anio") and r["huella_ultimo_anio"] != u["huella_ultimo_anio"]:
            motivos.append(f"la huella del año {u['ultimo_anio']} cambia respecto a la referencia del "
                           f"{r.get('fecha') or ref.get('fecha', '?')}")
        if not r:
            avisos.append(f"INE: la tabla {tid} no tiene referencia de huella")
        fila["estado"] = "cambio" if motivos else "sin_cambios"
        if motivos:
            cambios.append({"titulo": f"Datos nuevos: tabla {tid}", "origen": "INE", "tabla": tid,
                            "nombre": fila.get("nombre"), "motivos": motivos, "fila": fila, "referencia": r,
                            "ficheros": t["ficheros"], "cadena": True,
                            "enlace": f"https://www.ine.es/jaxiT3/Tabla.htm?t={tid}"})
        filas.append(fila)
    return filas


# ------------------------------------------------------------------ catálogo de tablas por sección del INE

def ine_catalogo(red: Red, avisos: list) -> dict:
    """Tablas por sección o distrito censal de todas las operaciones de Tempus:
    {id: {"operacion": nombre, "nombre": nombre de la tabla, "codigo": código territorial}}.
    El INE publica las tablas por sección en juegos de una por provincia, con el mismo nombre."""
    _, _, b = red.get(INE_TEMPUS + "OPERACIONES_DISPONIBLES")
    out = {}
    for op in json.loads(b):
        try:
            tablas = ine_tablas_operacion(red, op["Id"])
        except json.JSONDecodeError:  # operación sin tablas: respuesta vacía
            continue
        except RuntimeError as e:
            avisos.append(f"INE: no responde TABLAS_OPERACION/{op['Id']} ({e})")
            continue
        for tid, t in tablas.items():
            if CODIGO_FINO.search(t.get("Codigo") or "") or NOMBRE_FINO.search(t.get("Nombre") or ""):
                out[tid] = {"operacion": op["Nombre"], "nombre": (t.get("Nombre") or "").strip(), "codigo": t.get("Codigo")}
    return out


def ine_es_de_almeria(red: Red, tabla: str) -> bool:
    """True si la tabla trae distritos o secciones de la provincia de Almería."""
    _, _, b = red.get(INE_TEMPUS + f"GRUPOS_TABLA/{tabla}")
    for g in json.loads(b):
        if not re.search(r"territorial|municipio|secci|distrito|provincia", g["Nombre"], re.I):
            continue
        _, _, v = red.get(INE_TEMPUS + f"VALORES_GRUPOSTABLA/{tabla}/{g['Id']}")
        if any(re.fullmatch(r"04\d{5}(\d{3})?", str(x.get("Codigo") or "")) for x in json.loads(v)):
            return True
    return False


def comprueba_catalogo(red, ref, cambios, avisos) -> dict:
    """Avisa de las tablas por sección o distrito que el INE añade a su catálogo y que nadie ha revisado."""
    conocidas = set((ref.get("catalogo") or {}).get("tablas") or [])
    try:
        cat = ine_catalogo(red, avisos)
    except (RuntimeError, json.JSONDecodeError) as e:
        avisos.append(f"INE: no responde el catálogo de operaciones ({e})")
        return {}
    if not conocidas:
        avisos.append("INE: el catálogo de tablas por sección no tiene referencia")
        return {"tablas": len(cat), "nuevas": 0, "estado": "sin_referencia"}
    juegos: dict[tuple, list] = {}
    for tid, t in cat.items():
        if int(tid) not in conocidas:
            juegos.setdefault((t["operacion"], t["nombre"], t["codigo"]), []).append(tid)
    for (operacion, nombre, codigo), ids in sorted(juegos.items(), key=str):
        ids.sort(key=int)
        # una tabla por provincia y en orden de código: la de Almería suele ser la cuarta
        propia = None
        for tid in sorted(ids, key=lambda x: abs(ids.index(x) - 3))[:12]:
            try:
                if ine_es_de_almeria(red, tid):
                    propia = tid
                    break
            except (RuntimeError, json.JSONDecodeError) as e:
                avisos.append(f"INE: no se pudo leer el territorio de la tabla {tid} ({e})")
        cambios.append({"titulo": f"Tabla nueva por secciones: {nombre}"[:200], "origen": "INE", "tabla": propia or ids[0],
                        "nombre": nombre, "ficheros": [], "referencia": {}, "fila": {},
                        "motivos": [f"el INE añade {len(ids)} tablas «{nombre}» ({codigo}) en «{operacion}»: {', '.join(ids[:6])}"
                                    + ("…" if len(ids) > 6 else "")],
                        "recuentos": [f"Tabla con secciones o distritos de Almería: {propia or 'no localizada entre las doce primeras'}"],
                        "siguiente": "No está en la página. Para incorporarla: aprobar la fuente, añadirla a la cadena "
                                     "(construir/censo_seccion.py o construir/adrh.py) y pasar la unión con su seccionado. "
                                     "Si no interesa, basta con cerrar esta incidencia: no se vuelve a abrir.",
                        "enlace": f"https://www.ine.es/jaxiT3/Tabla.htm?t={propia or ids[0]}"})
    return {"tablas": len(cat), "nuevas": sum(map(len, juegos.values())), "estado": "cambio" if juegos else "sin_cambios"}


# ------------------------------------------------------------------ ficheros anuales y revisión a mano

def comprueba_anuales(red, m, cambios, avisos) -> dict:
    """Seccionado y callejero del INE del año siguiente al último cargado."""
    ultimo = max(int(a) for a in m["geometria"]["seccion"])
    callejero = json.loads((DATOS / "callejero.json").read_text(encoding="utf-8"))["procedencia"]["seccionado"] \
        if (DATOS / "callejero.json").exists() else ultimo
    out = {}
    for clave, titulo, plantilla, anio, siguiente in (
            ("seccionado", "Seccionado", INE_SECCIONADO, ultimo + 1,
             "Las secciones nuevas o partidas hay que asignarlas a mano a barrios, zonas de servicios sociales, zonas ERACIS "
             "y arciprestazgos, y añadir sus superficies: construir/LEEME.md, «Un seccionado nuevo». Hasta entonces la cadena "
             "deja fuera, con su motivo, los años que lo necesitan."),
            ("callejero", "Callejero del censo electoral", INE_CALLEJERO, int(callejero) + 1,
             "Se rehace con scripts/atlas-callejero/genera_callejero.py cuando el seccionado del mismo año esté cargado.")):
        url = plantilla.format(anio=anio)
        try:
            esta = red.existe(url)
        except RuntimeError as e:
            avisos.append(f"INE: no se pudo comprobar {clave} {anio} ({e})")
            continue
        out[clave] = {"ultimo_cargado": anio - 1, "siguiente": anio, "publicado": esta, "url": url}
        if esta:
            cambios.append({"titulo": f"Datos nuevos: {clave} {anio}", "origen": "INE", "tabla": f"{clave} {anio}",
                            "nombre": f"{titulo} de {anio}", "motivos": [f"el INE ya publica el {clave} de {anio}: {url}"],
                            "recuentos": [f"Último cargado en la página: {anio - 1}"], "siguiente": siguiente,
                            "fila": {}, "referencia": {}, "ficheros": [], "enlace": url})
    return out


def comprueba_revision(m, cambios, hoy: str) -> dict:
    """Fuentes que no anuncian su año nuevo: aviso cuando la última consulta cumple un año."""
    out = {}
    for fuente, (nombre, enlace) in REVISION_ANUAL.items():
        f = m["fuentes"].get(fuente)
        consulta = _fecha_max((f or {}).get("consulta"))
        if not consulta:
            continue
        dias = (datetime.fromisoformat(hoy) - datetime.fromisoformat(consulta)).days
        out[fuente] = {"ultimo": f.get("ultimo"), "consulta": consulta, "dias": dias}
        if dias >= 365:
            cambios.append({"titulo": f"Revisión anual: {nombre}", "origen": "IECA", "tabla": fuente, "nombre": nombre,
                            "motivos": [f"la última consulta es del {consulta} y la página llega a {f.get('ultimo')}"],
                            "recuentos": ["Cada año de esta fuente es una consulta BADEA con otro número: la vigilancia "
                                          "repite las conocidas, pero no puede descubrir la nueva"],
                            "siguiente": "Mirar si hay un año más. Si lo hay, cargarlo con su constructor de scripts/ y "
                                         "regenerar la referencia; si no, cerrar esta incidencia.",
                            "fila": {}, "referencia": {}, "ficheros": [], "enlace": enlace})
    return out


# ------------------------------------------------------------------ vivienda turística

def cabeceras(red, url) -> dict:
    """Fecha y tamaño que declara el servidor de un fichero, sin descargarlo."""
    _, h, _ = red.get(url, metodo="HEAD")
    h = {k.lower(): v for k, v in h.items()}
    lm = h.get("last-modified")
    return {"url": url, "last_modified": parsedate_to_datetime(lm).strftime("%Y-%m-%dT%H:%M:%SZ") if lm else None,
            "bytes": int(h["content-length"]) if h.get("content-length") else None}


def vt_estado(red) -> dict:
    """Ediciones de la tabla 5 que enlaza hoy la página del INE, con la fecha y el tamaño de cada libro."""
    _, _, b = red.get(turisticas.PAGINA)
    eds = sorted(set(turisticas.ENLACE.findall(b.decode("utf-8", "replace"))), key=turisticas.periodo)
    if not eds:
        raise RuntimeError(f"{turisticas.PAGINA} no enlaza ningún libro de la tabla 5")
    return {"ediciones": eds, "ficheros": {e: cabeceras(red, turisticas.URL.format(e)) for e in eds}}


def comprueba_vt(red, m, ref, cambios, avisos) -> dict:
    r, cargadas = ref.get("vt") or {}, m["fuentes"]["vt"]["periodos"]
    try:
        hoy = vt_estado(red)
    except RuntimeError as e:
        avisos.append(f"INE viviendas turísticas: no se pudo leer la página de descarga o alguno de sus libros ({e})")
        return {}
    if not r:
        avisos.append("INE viviendas turísticas: la tabla 5 no tiene referencia")
    motivos, antes = [], r.get("ficheros") or {}
    nuevas = [e for e in hoy["ediciones"] if turisticas.periodo(e) not in cargadas]
    if nuevas:
        motivos.append("edición nueva en la página de descarga: " + ", ".join(nuevas))
    for e, x in hoy["ficheros"].items():
        if e in antes and (antes[e]["last_modified"], antes[e]["bytes"]) != (x["last_modified"], x["bytes"]):
            motivos.append(f"el fichero de {e} cambia: {antes[e]['last_modified']} / {antes[e]['bytes']} B → {x['last_modified']} / {x['bytes']} B")
    faltan = [p for p in cargadas if turisticas.edicion(p) not in hoy["ediciones"]]
    if faltan:
        avisos.append("INE viviendas turísticas: ediciones cargadas que ya no figuran en la página: " + ", ".join(faltan))
    if motivos:
        cambios.append({"titulo": "Datos nuevos: tabla 5 de viviendas turísticas", "origen": "INE", "tabla": "5 de viviendas turísticas",
                        "nombre": "Viviendas turísticas, plazas y porcentaje. Distritos y secciones (estadística experimental)",
                        "motivos": motivos, "fila": {}, "referencia": {}, "cadena": True, "ficheros": list(turisticas.INDICADORES),
                        "recuentos": [f"Ediciones en la página: {', '.join(hoy['ediciones'])}", f"Periodos cargados en datos/: {', '.join(cargadas)}"],
                        "enlace": turisticas.PAGINA})
    return {"ediciones_pagina": hoy["ediciones"], "periodos_datos": cargadas, "nuevas": nuevas, "ficheros": hoy["ficheros"],
            "estado": "cambio" if motivos else "sin_cambios" if r else "sin_referencia"}


# ------------------------------------------------------------------ alquiler (SERPAVI)

def serpavi_base(red) -> dict:
    """Enlace, fecha y tamaño de la base de datos que enlaza hoy la página del Ministerio."""
    _, _, b = red.get(serpavi.PAGINA)
    return cabeceras(red, serpavi.enlace_en(b.decode("utf-8", "replace")))


def comprueba_serpavi(red, m, ref, cambios, avisos) -> dict:
    r = ref.get("serpavi") or {}
    try:
        hoy = serpavi_base(red)
    except (RuntimeError, ValueError) as e:
        avisos.append(f"SERPAVI: no se pudo leer la base de datos que enlaza el Ministerio ({e})")
        return {}
    motivos = []
    if not r:
        avisos.append("SERPAVI: la base de datos no tiene referencia")
    elif r["url"] != hoy["url"]:
        motivos.append(f"la página del Ministerio enlaza otro fichero: {hoy['url']} (antes, {r['url']})")
    elif (r["last_modified"], r["bytes"]) != (hoy["last_modified"], hoy["bytes"]):
        motivos.append(f"el fichero cambia: {r['last_modified']} / {r['bytes']} B → {hoy['last_modified']} / {hoy['bytes']} B")
    if motivos:
        F = m["fuentes"]["alq"]
        cambios.append({"titulo": "Datos nuevos: base SERPAVI del alquiler", "origen": "Ministerio de Vivienda", "tabla": "serpavi",
                        "nombre": "Sistema Estatal de Referencia del Precio del Alquiler de Vivienda", "motivos": motivos,
                        "recuentos": [f"Años en datos/: {F['anios'][0]}-{F['ultimo']}", f"Última consulta: {_fecha_max(F['consulta'])}"],
                        "fila": {}, "referencia": r, "cadena": True, "enlace": serpavi.PAGINA,
                        "ficheros": sorted(k for k, e in m["ficheros"].items() if e.get("fuente") == "alq")})
    return {**hoy, "estado": "cambio" if motivos else "sin_cambios" if r else "sin_referencia"}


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

def referencia_ine(red: Red, tablas) -> dict:
    """{id: estado del servidor hoy} de las tablas Tempus pedidas."""
    meta = {}
    for op in OPERACIONES_INE.values():
        meta.update(ine_tablas_operacion(red, op))
    out = {}
    for tid in tablas:
        out[tid] = ine_ultimo(red, tid)
        if tid in meta:
            out[tid]["ultima_modificacion"] = _fecha_ine(meta[tid]["Ultima_Modificacion"])
    return out


def renueva_cadena(red: Red, ref: dict) -> list:
    """Pone al día en la referencia lo que rehace la cadena (tablas y viviendas turísticas del INE, base SERPAVI) y ha
    cambiado. Lo que sigue igual no se toca (ni su fecha), para que el fichero solo cambie cuando hay algo que registrar.
    Devuelve lo renovado."""
    renovadas = []

    def pon(donde, clave, nuevo):
        if {k: v for k, v in (donde.get(clave) or {}).items() if k != "fecha"} != nuevo:
            donde[clave] = {**nuevo, "fecha": ahora()[:10]}
            renovadas.append(clave)
    for tid, nuevo in referencia_ine(red, tablas_ine(manifiesto())).items():
        pon(ref["ine"], tid, nuevo)
    pon(ref, "vt", vt_estado(red))
    pon(ref, "serpavi", serpavi_base(red))
    return renovadas


def catalogo_referencia(red: Red) -> dict:
    avisos = []
    cat = ine_catalogo(red, avisos)
    if avisos:
        raise RuntimeError("; ".join(avisos))
    return {"fecha": ahora()[:10], "tablas": sorted(map(int, cat))}


def genera_referencia(red: Red, cache_ieca: Path | None) -> dict:
    m = manifiesto()
    ref = {"fecha": ahora()[:10], "generado": ahora(), "script": "herramientas/vigila_fuentes.py referencia",
           "nota": ("Huellas de referencia. INE: estado del servidor el día de «fecha» (la procedencia de datos/ no guarda "
                    "huella de las descargas del INE); al generarla se comprueba que el último año y la fecha de "
                    "modificación de cada tabla cuadran con datos/; una tabla con «fecha» propia se renovó ese día (orden "
                    "referencia-cadena). SERPAVI: enlace, fecha y tamaño de la base del Ministerio. Catálogo: identificadores de las tablas por sección o distrito de todas las "
                    "operaciones del INE ya revisadas. IECA: huellas SHA-256 de las respuestas con las "
                    "que se construyó datos/ (sha256_crudos de la procedencia o índice de la caché de descarga), no "
                    "las de hoy. Vivienda turística: ediciones de la tabla 5 y cabeceras de sus libros."),
           "ine": referencia_ine(red, tablas_ine(m)), "serpavi": serpavi_base(red),
           "catalogo": catalogo_referencia(red), "vt": vt_estado(red), "ieca": {}}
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
    cat = res.get("catalogo") or {}
    if cat:
        L += ["", "## INE, catálogo de tablas por sección o distrito", "",
              f"Tablas en el catálogo: {cat.get('tablas')}. Sin revisar: {cat.get('nuevas')}. Estado: {cat.get('estado')}."]
    if res.get("anuales"):
        L += ["", "## INE, ficheros anuales", "", "| Fichero | Último cargado | Siguiente | Publicado |", "|---|---:|---:|---|"]
        L += [f"| {k} | {v['ultimo_cargado']} | {v['siguiente']} | {'sí' if v['publicado'] else 'no'} |" for k, v in res["anuales"].items()]
    vt = res.get("vt") or {}
    if vt:
        L += ["", "## INE, viviendas turísticas (tabla 5)", "",
              f"Ediciones en la página: {', '.join(vt.get('ediciones_pagina', []))}. Cargadas en datos/: "
              f"{', '.join(vt.get('periodos_datos', []))}. Nuevas respecto a la referencia: {', '.join(vt.get('nuevas', [])) or 'ninguna'}. "
              f"Estado: {vt.get('estado')}."]
    sp = res.get("serpavi") or {}
    if sp:
        L += ["", "## Ministerio de Vivienda, base SERPAVI del alquiler", "",
              f"{sp['url']}, del {(sp['last_modified'] or '')[:10]}, {sp['bytes']} B. Estado: {sp['estado']}."]
    L += ["", "## IECA, consultas BADEA", "",
          "| Consulta | Fuente | Año | Peticiones | Iguales | Distintas | Sin respuesta | Filas | Estado |",
          "|---:|---|---:|---:|---:|---:|---:|---:|---|"]
    for f in res["ieca"]:
        L.append(f"| {f['consulta']} | {', '.join(f['fuentes'] or [])} | {f.get('anio') or ''} | {f['peticiones']} | "
                 f"{f['iguales']} | {f['distintas']} | {f['sin_respuesta']} | {f['filas']} | {f['estado']} |")
    if res.get("revision"):
        L += ["", "## Fuentes que se revisan a mano una vez al año", "", "| Fuente | Último año | Última consulta | Días |", "|---|---:|---|---:|"]
        L += [f"| {k} | {v['ultimo']} | {v['consulta']} | {v['dias']} |" for k, v in res["revision"].items()]
    if res["avisos"]:
        L += ["", "## Avisos", ""] + [f"- {a}" for a in res["avisos"]]
    if res["cambios"]:
        L += ["", "## Cambios", ""]
        for c in res["cambios"]:
            L.append(f"- **{c['titulo']}**: " + "; ".join(c["motivos"]))
    return "\n".join(L) + "\n"


def cuerpo_incidencia(c: dict, res: dict) -> str:
    f = c["fila"]
    huella = incidencia.huella(json.dumps(c["motivos"], ensure_ascii=False))
    L = [f"La vigilancia semanal del {res['fecha']} detecta un cambio en **{c['origen']}, {'tabla ' if str(c['tabla']).isdigit() else ''}{c['tabla']}**"
         + (f" ({c['nombre']})" if c.get("nombre") else "") + ".", "",
         "**Qué cambia**", ""] + [f"- {x}" for x in c["motivos"]]
    L += ["", "**Recuentos**", ""]
    if "recuentos" in c:
        L += [f"- {x}" for x in c["recuentos"]]
    elif c["origen"] == "INE" and "series" in f:
        L += [f"- Último año publicado: {f.get('ultimo_anio')} (datos/: {f.get('anios_datos')})",
              f"- Fecha de última modificación de la tabla en el INE: {f.get('ultima_modificacion')}; consulta de datos/: {f.get('consulta')}",
              f"- Series de la tabla: {f.get('series')}; con dato en el último año: {f.get('series_ultimo_anio')}; "
              f"valores no nulos: {f.get('con_valor')}; marcados como secreto: {f.get('secretos')}",
              f"- Huella SHA-256 del último año: `{f.get('huella_ultimo_anio')}` (referencia: `{c['referencia'].get('huella_ultimo_anio')}`)"]
    elif c["origen"] == "IECA":
        L += [f"- Peticiones repetidas: {f['peticiones']}; iguales: {f['iguales']}; distintas: {f['distintas']}; "
              f"sin respuesta: {f['sin_respuesta']}; filas devueltas: {f['filas']}"]
        L += [f"- `{d['url'][:150]}`: `{d['antes'][:12]}…` → `{d['ahora'][:12]}…`" for d in c["referencia"].get("distintas", [])]
    if c.get("cadena"):
        siguiente = ("La vigilancia no toca datos/: lanza el flujo «Actualización de datos», que rehace la tabla con la cadena. "
                     "Si algo cambia en datos/, abre una pull request en borrador que cierra esta incidencia al fusionarse; si lo "
                     "que cambia no afecta a Almería, la pull request solo renueva la referencia de la vigilancia.")
    else:
        siguiente = c.get("siguiente") or (
            "La vigilancia no toca datos/. Para incorporar el cambio: descargar la tabla, cargarla con las reglas del "
            "proyecto (unión, secreto, agregación), revisar el informe de diferencias y publicar con el sí del autor.")
    L += ["", f"Ficheros de datos/ afectados: {', '.join(c['ficheros']) or 'ninguno'}.",
          f"Fuente: {c['enlace']}", "", siguiente,
          "", f"<!-- vigilancia:{c['titulo']}:{huella} -->"]
    return "\n".join(L)


def abre_incidencias(res: dict, repo: str, token: str) -> list:
    r = incidencia.Repo(repo, token)
    avisadas = r.con_titulo({c["titulo"] for c in res["cambios"]})
    hechas = []
    for c in res["cambios"]:
        cuerpo = cuerpo_incidencia(c, res)
        hechas.append(r.avisa(c["titulo"], cuerpo, cuerpo.rsplit("\n", 1)[1], avisadas))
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
    res["catalogo"] = comprueba_catalogo(red, ref, cambios, avisos) if "catalogo" in args.fuentes else {}
    res["anuales"] = comprueba_anuales(red, m, cambios, avisos) if "anuales" in args.fuentes else {}
    res["revision"] = comprueba_revision(m, cambios, res["fecha"]) if "revision" in args.fuentes else {}
    res["vt"] = comprueba_vt(red, m, ref, cambios, avisos) if "vt" in args.fuentes else {}
    res["serpavi"] = comprueba_serpavi(red, m, ref, cambios, avisos) if "serpavi" in args.fuentes else {}
    res["ieca"] = comprueba_ieca(red, ref, cambios, avisos) if "ieca" in args.fuentes else []
    # tablas con cambios que la cadena sabe rehacer: el flujo solo la lanza si hay alguna
    res["tablas_cadena"] = [c["tabla"] for c in cambios if c.get("cadena")]
    res.update(fin=ahora(), cambios=cambios, avisos=avisos, servidores=red.servidores)
    if args.incidencias and cambios:
        token, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
        if not (token and repo):
            avisos.append("--incidencias sin GITHUB_TOKEN o GITHUB_REPOSITORY: no se abre ninguna")
        else:
            res["incidencias"] = abre_incidencias(res, repo, token)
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
    ap.add_argument("orden", nargs="?", default="comprueba",
                    choices=["comprueba", "referencia", "referencia-cadena", "referencia-catalogo"])
    ap.add_argument("--fuentes", default="ine,catalogo,anuales,revision,vt,serpavi,ieca", type=lambda s: set(s.split(",")))
    ap.add_argument("--destino", type=Path, default=REFERENCIA, help="con referencia-cadena y referencia-catalogo: fichero de salida")
    ap.add_argument("--incidencias", action="store_true", help="abre o comenta incidencias en GitHub si hay cambios")
    ap.add_argument("--json", default="vigilancia.json")
    ap.add_argument("--md", default="vigilancia.md")
    ap.add_argument("--cache-ieca", type=Path, help="caché de descarga del IECA (cache/ieca/<id>/indice.json)")
    args = ap.parse_args(argv)
    if args.orden in ("referencia-cadena", "referencia-catalogo"):
        ref = json.loads(REFERENCIA.read_text(encoding="utf-8"))
        red = Red()
        if args.orden == "referencia-cadena":
            hechas = renueva_cadena(red, ref)
            print(f"Referencia de las tablas de la cadena: {len(hechas)} renovadas" + (f" ({', '.join(hechas)})" if hechas else ""))
        else:
            antes = set((ref.get("catalogo") or {}).get("tablas") or [])
            nuevo = catalogo_referencia(red)
            if set(nuevo["tablas"]) != antes:
                ref["catalogo"] = nuevo
            print(f"Catálogo por sección: {len(nuevo['tablas'])} tablas, {len(set(nuevo['tablas']) - antes)} nuevas")
        args.destino.parent.mkdir(parents=True, exist_ok=True)
        args.destino.write_text(json.dumps(ref, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return 0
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
