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
- IECA, índices de consultas de EPABRA y de SIMA: años nuevos (cada año es una
  consulta con otro número) y tablas por sección que no estaban.
- IECA, consultas BADEA que usa la página (EPABRA, SIMA, DEGURBA): repite las
  peticiones de la referencia y compara la huella SHA-256 de la respuesta. El
  último año, cada semana; los anteriores, por turnos de cuatro semanas.
- IECA, establecimientos y malla del grado de urbanización, que se descargan como
  fichero: si su página ofrece ya una edición posterior a la cargada.
- BOJA: normas publicadas desde la última revisión que pueden cambiar un ámbito
  de la página (servicios sociales, salud, comarcas, ERACIS, municipios).

Uso:
  python3 herramientas/vigila_fuentes.py               # comprueba e informa
  python3 herramientas/vigila_fuentes.py --incidencias # además abre incidencias en GitHub
  python3 herramientas/vigila_fuentes.py --completa    # repite todas las consultas del IECA: unas dos horas
  python3 herramientas/vigila_fuentes.py referencia         # regenera la del INE y la de SERPAVI
  python3 herramientas/vigila_fuentes.py referencia-cadena  # pone al día solo la de las tablas de la cadena
  python3 herramientas/vigila_fuentes.py referencia-ieca --crudos DIR  # y la de los años del IECA que ha descargado
  python3 herramientas/vigila_fuentes.py referencia-catalogo  # da por vistas las tablas por sección y las normas de hoy

La referencia de lo que rehace la cadena la renueva el flujo «Actualización de
datos» en la misma pull request que lleva los cambios a datos/: hasta que se
fusiona, la vigilancia sigue avisando del mismo cambio.

Salidas: vigilancia.json y vigilancia.md (informe). Código de salida 0 si se
pudo comprobar todo y no hay cambios, 1 si hay cambios, 2 si algún servidor
no respondió, o respondió con algo que no se puede leer (y no hay cambios), y 3
si una comprobación ha fallado por otra causa o el programa no ha podido
terminar, haya cambios o no: el flujo queda entonces en rojo. El fallo de una
fuente no impide comprobar las demás.

Solo biblioteca estándar. Respeta HTTPS_PROXY y SSL_CERT_FILE. La variable de
entorno ATLAS_AGENTE cambia el agente HTTP con el que se identifica.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import http.client
import json
import os
import re
import ssl
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import incidencia

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "construir"))
import ieca  # noqa: E402
import serpavi  # noqa: E402
import turisticas  # noqa: E402

DATOS = RAIZ / "datos"
REFERENCIA = RAIZ / "herramientas" / "vigilancia" / "referencia.json"

INE_TEMPUS = "https://www.ine.es/wstempus/js/ES/"
INE_JAXI = "https://www.ine.es/jaxiT3/files/t/es/json/{id}.json"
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
    os.environ.get("ATLAS_AGENTE") or "atlas-almeria-vigilancia/1.0; +https://github.com/jsprados/atlasalmeria.es")
INE_SECCIONADO = "https://www.ine.es/prodyser/cartografia/seccionado_{anio}.zip"
INE_CALLEJERO = "https://www.ine.es/prodyser/callejero/caj_esp/caj_esp_01{anio}.zip"
TURNOS_IECA = 4  # semanas en las que se reparten las consultas del IECA de años anteriores
# Fuentes del IECA que se descargan como fichero: su página y lo que en ella dice de qué año es la edición.
EDICIONES = {
    "est": ("Establecimientos con actividad económica, geolocalización",
            "directorio-de-empresas-y-establecimientos-con-actividad-economica-en-andalucia", r"geolocalizacion-1-enero-(20\d\d)"),
    "degurba": ("Clasificación del grado de urbanización, malla de 250 m",
                "clasificacion-del-grado-de-urbanizacion", r"\b1[ -](?:de[ -])?enero[ -](?:de[ -])?(20\d\d)"),
}
# Normas que fijan ámbitos de la página: ámbito, frase que se busca en el BOJA y tiene que estar en el título, y qué más
# tiene que decir el título. El buscador llega hasta mayo de 2012.
BOJA = "https://www.juntadeandalucia.es/eboja/buscador/search.do?"
NORMAS = (
    ("zonas de servicios sociales", "mapa de servicios sociales", ""),
    ("distritos sanitarios y zonas básicas de salud", "mapa de atención primaria", ""),
    ("comarcas", "mapa de comarcas", ""),
    ("zonas desfavorecidas (ERACIS)", "estrategia regional andaluza para la cohesión", ""),
    ("municipios", "creación del municipio", "almería"),
)
RESULTADO_BOJA = re.compile(r'<p class="mb-0">\s*<a href="([^"]+)">([\s\S]*?)</a>[\s\S]*?Boletín número\s+(\d+)\s+de\s+([\d/]+)')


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
            except (OSError, http.client.HTTPException) as e:  # sin respuesta a tiempo, conexión cortada, respuesta a medias
                self._ultima = time.monotonic()
                ultimo = type(e).__name__
            if n < intentos:
                time.sleep(espera)
                espera *= 2
        self._anota(url, "error", ultimo)
        raise RuntimeError(f"{ultimo} en {url}")

    def json(self, url, tipo=list, vacio=None, **pide):
        """El JSON de la respuesta. Una página de mantenimiento, un JSON a medias o un mensaje de error en lugar de los datos
        cuentan como un servidor que no responde, después de pedirlo otra vez. tipo: lo que tiene que ser. vacio: lo que se
        devuelve si la respuesta viene sin nada, para las direcciones en las que eso es normal."""
        for _ in range(2):
            cuerpo = self.get(url, **pide)[2]
            if not cuerpo.strip() and vacio is not None:
                return vacio
            try:
                leido = json.loads(cuerpo)
                if isinstance(leido, tipo):
                    return leido
                causa = f"la respuesta no trae los datos ({cuerpo[:80]!r})"
            except ValueError:
                causa = f"la respuesta no es un JSON completo ({len(cuerpo)} B)"
            self._anota(url, "error", causa)
        raise RuntimeError(f"{causa} en {url}")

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
        except (OSError, http.client.HTTPException) as e:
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


# ------------------------------------------------------------------ INE

def _fecha_ine(s: str) -> str | None:
    """'Thu Oct 15 09:00:00 CEST 2026' -> '2026-10-15'."""
    mm = re.match(r"\w{3} (\w{3}) (\d{1,2}) [\d:]+ \w+ (\d{4})", s or "")
    if not mm:
        return None
    return f"{mm.group(3)}-{MESES[mm.group(1)]:02d}-{int(mm.group(2)):02d}"


def ine_tablas_operacion(red: Red, op: int) -> dict:
    return {str(t["Id"]): t for t in red.json(INE_TEMPUS + f"TABLAS_OPERACION/{op}", vacio=[])}  # vacía: operación sin tablas


def ine_ultimo(red: Red, tabla: str) -> dict:
    url = INE_TEMPUS + f"DATOS_TABLA/{tabla}?nult=1"
    series = red.json(url, tiempo=240)
    if not series:
        red._anota(url, "error", "ninguna serie")
        raise RuntimeError(f"la respuesta no trae ninguna serie en {url}")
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
    out = {}
    for op in red.json(INE_TEMPUS + "OPERACIONES_DISPONIBLES"):
        try:
            tablas = ine_tablas_operacion(red, op["Id"])
        except RuntimeError as e:
            avisos.append(f"INE: no responde TABLAS_OPERACION/{op['Id']} ({e})")
            continue
        for tid, t in tablas.items():
            if CODIGO_FINO.search(t.get("Codigo") or "") or NOMBRE_FINO.search(t.get("Nombre") or ""):
                out[tid] = {"operacion": op["Nombre"], "nombre": (t.get("Nombre") or "").strip(), "codigo": t.get("Codigo")}
    return out


def ine_es_de_almeria(red: Red, tabla: str) -> bool:
    """True si la tabla trae distritos o secciones de la provincia de Almería."""
    for g in red.json(INE_TEMPUS + f"GRUPOS_TABLA/{tabla}"):
        if not re.search(r"territorial|municipio|secci|distrito|provincia", g["Nombre"], re.I):
            continue
        valores = red.json(INE_TEMPUS + f"VALORES_GRUPOSTABLA/{tabla}/{g['Id']}")
        if any(re.fullmatch(r"04\d{5}(\d{3})?", str(x.get("Codigo") or "")) for x in valores):
            return True
    return False


def comprueba_catalogo(red, ref, cambios, avisos) -> dict:
    """Avisa de las tablas por sección o distrito que el INE añade a su catálogo y que nadie ha revisado."""
    conocidas = set((ref.get("catalogo") or {}).get("tablas") or [])
    try:
        cat = ine_catalogo(red, avisos)
    except RuntimeError as e:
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
            except RuntimeError as e:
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


# ------------------------------------------------------------------ ficheros anuales, ediciones y normas

def ultimo_seccionado(m) -> int:
    """El del INE más reciente que está cargado; «2016c» es el de 2016 con contornos corregidos."""
    return max(int(a) for a in m["geometria"]["seccion"] if a.isdigit())


def comprueba_anuales(red, m, cambios, avisos) -> dict:
    """Seccionado y callejero del INE del año siguiente al último cargado."""
    ultimo = ultimo_seccionado(m)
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


def comprueba_ediciones(red, m, cambios, avisos) -> dict:
    """Fuentes que se descargan como fichero: última edición que ofrece su página frente a la cargada."""
    out = {}
    for fuente, (nombre, pagina, anio) in EDICIONES.items():
        url, cargada = f"{ieca.WEB}dega/{pagina}", m["fuentes"][fuente]["ultimo"]
        try:
            publicada = max(map(int, re.findall(anio, red.get(url)[2].decode("utf-8", "replace"))), default=None)
        except RuntimeError as e:
            avisos.append(f"IECA: no responde la página de {nombre} ({e})")
            continue
        if publicada is None or publicada < cargada:
            avisos.append(f"IECA: la página de {nombre} ya no dice de qué año es: puede haber cambiado de forma")
        out[fuente] = {"nombre": nombre, "publicada": publicada, "cargada": cargada}
        if publicada and publicada > cargada:
            cambios.append({"titulo": f"Datos nuevos: {nombre} {publicada}", "origen": "IECA", "tabla": f"{nombre} {publicada}",
                            "nombre": None, "motivos": [f"su página ofrece ya la edición a 1 de enero de {publicada}"],
                            "recuentos": [f"Edición cargada en la página: 1 de enero de {cargada}"],
                            "siguiente": "Se descarga como fichero y la cadena no lo rehace: se carga con su constructor de scripts/, "
                                         "con el seccionado del mismo año.",
                            "fila": {}, "referencia": {}, "enlace": url,
                            "ficheros": sorted(k for k, e in m["ficheros"].items() if e.get("fuente") == fuente)})
    return out


def comprueba_normas(red, ref, cambios, avisos) -> dict:
    """Normas publicadas en el BOJA desde la última revisión que pueden cambiar un ámbito de la página."""
    desde, nuevas = (ref.get("boja") or {}).get("hasta"), 0
    if not desde:
        avisos.append("BOJA: las normas no tienen referencia")
        return {}
    for ambito, frase, ademas in NORMAS:
        pide = {"eboja": "on", "q": f'"{frase}"', "startDate": desde, "ordenacion": "bojaDateNormalized",
                "sentido_ordenacion": "descendente"}  # diez por página: las más recientes
        try:
            t = red.get(BOJA + urllib.parse.urlencode(pide))[2].decode("utf-8", "replace")
        except RuntimeError as e:
            avisos.append(f"BOJA: el buscador no responde a «{frase}» ({e})")
            continue
        hallado = RESULTADO_BOJA.findall(t)
        if not hallado and "No se han encontrado resultados" not in t:
            avisos.append(f"BOJA: no se ha podido leer la búsqueda de «{frase}»: el buscador puede haber cambiado de forma")
        for enlace, titulo, numero, dia in hallado:
            titulo = html.unescape(re.sub(r"\s+", " ", titulo)).strip()
            bajo = titulo.casefold()
            if frase not in bajo or ademas not in bajo or re.match(r"(corrección de errores del )?extracto", bajo):
                continue  # el extracto repite la norma
            nuevas += 1
            cambios.append({"titulo": f"Norma nueva en el BOJA: {titulo}"[:200], "origen": "BOJA", "tabla": ambito, "nombre": None,
                            "motivos": [f"BOJA {numero}, de {dia}: {titulo}"],
                            "recuentos": [f"Normas buscadas desde el {desde} con «{frase}» en el título"],
                            "siguiente": "Leerla y ver si cambia la composición de este ámbito en Almería. Si no la cambia, basta con "
                                         "cerrar esta incidencia: no se vuelve a abrir.",
                            "fila": {}, "referencia": {}, "ficheros": [], "enlace": enlace.replace("http:", "https:", 1)})
    return {"desde": desde, "nuevas": nuevas}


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

def comprueba_indices(red, m, ref, cambios, avisos) -> dict:
    """Años de EPABRA y de SIMA que no están en datos/ y tablas por sección que el IECA añade a sus índices."""
    out = {}
    for fuente, nodo in ieca.NODO.items():
        nombre, url = ieca.NOMBRE[fuente], ieca.INDICE.format(nodo)
        cargadas = {int(a): set(v if isinstance(v, list) else [v]) for a, v in m["fuentes"][fuente]["consultas"].items()}
        try:
            indice = red.json(url, tipo=dict)
            publicadas, temas = ieca.por_anio(fuente, indice), ieca.temas(indice)
        except (RuntimeError, ValueError, KeyError) as e:
            avisos.append(f"IECA: no se pudo leer el índice de {nombre} ({type(e).__name__}: {e})")
            continue
        if not set(cargadas) <= set(publicadas):
            avisos.append(f"IECA: el índice de {nombre} ya no trae todos los años cargados: puede haber cambiado de forma")
        pendientes = {}
        for anio, consultas in sorted(publicadas.items()):
            if anio not in cargadas and anio > min(cargadas):
                pendientes[anio] = f"año nuevo: el IECA publica {anio} y datos/ llega a {max(cargadas)}"
            elif anio in cargadas and set(consultas) != cargadas[anio]:
                pendientes[anio] = f"los datos de {anio} salen ahora de otras consultas"
        for anio, motivo in pendientes.items():
            numeros = ", ".join(map(str, sorted(publicadas[anio])))
            cambios.append({"titulo": f"Datos nuevos: {nombre} {anio}", "origen": "IECA", "tabla": f"{nombre} {anio}", "anio": anio,
                            "nombre": m["fuentes"][fuente]["fuente"], "motivos": [f"{motivo} (consultas BADEA {numeros})"],
                            "recuentos": [f"Años en datos/: {min(cargadas)}-{max(cargadas)}"], "fila": {}, "referencia": {}, "cadena": True,
                            "ficheros": [k for k, e in m["ficheros"].items() if e.get("fuente") == fuente], "enlace": url})
        conocidos = (ref.get("temas_ieca") or {}).get(fuente)
        nuevos = sorted(set(temas) - set(conocidos)) if conocidos else []
        if not conocidos:
            avisos.append(f"IECA: las tablas de {nombre} no tienen referencia")
        if nuevos:
            cambios.append({"titulo": f"Tablas nuevas por secciones en {nombre}", "origen": "IECA", "tabla": nombre, "nombre": None,
                            "motivos": [f"«{t}»" for t in nuevos], "recuentos": [f"Tablas distintas en el índice: {len(temas)}"],
                            "siguiente": "No están en la página. Para incorporar una: aprobarla y escribir su lectura en "
                                         "construir/ieca.py. Si no interesan, basta con cerrar esta incidencia: no se vuelve a abrir.",
                            "fila": {}, "referencia": {}, "ficheros": [], "enlace": url})
        out[fuente] = {"publicado": max(publicadas, default=None), "cargado": max(cargadas), "pendientes": sorted(pendientes),
                       "tablas": len(temas), "nuevas": len(nuevos), "estado": "cambio" if pendientes or nuevos else "sin_cambios"}
    return out


def _filas_ieca(cuerpo: bytes) -> int | None:
    try:
        d = json.loads(cuerpo)
    except json.JSONDecodeError:
        return None
    return len(d.get("data") or []) if isinstance(d, dict) else None


def turno_ieca(consultas: dict, dia: date) -> dict:
    """Consultas que toca repetir esa semana: el último año de EPABRA y de SIMA, siempre; las demás, la cuarta parte, sin partir
    ningún año. El servidor del IECA atiende las peticiones de una en una y todas juntas rondan las dos horas."""
    grupos = {}
    for cid, r in consultas.items():
        grupos.setdefault((",".join(r.get("fuentes") or []), r.get("anio") or 0), []).append(cid)
    ultimos = {max(g for g in grupos if g[0] == f) for f in ieca.NODO if any(g[0] == f for g in grupos)}
    toca = ultimos | set(sorted(set(grupos) - ultimos)[dia.toordinal() // 7 % TURNOS_IECA::TURNOS_IECA])
    return {cid: consultas[cid] for g in toca for cid in grupos[g]}


def comprueba_ieca(red, m, consultas, cambios, avisos):
    filas, revisados = [], {}  # revisados: {título de la incidencia: [(fila, huellas distintas)]}
    for cid, r in sorted(consultas.items(), key=lambda x: int(x[0])):
        pet = r.get("peticiones") or []
        fila = {"consulta": cid, "fuentes": r.get("fuentes"), "anio": r.get("anio"), "titulo": r.get("titulo"),
                "peticiones": len(pet), "iguales": 0, "distintas": 0, "sin_respuesta": 0, "filas": 0}
        distintas = []
        for p in pet:
            try:
                _, h, b = red.get(p["url"], tiempo=180)
            except RuntimeError:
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
                distintas.append(f"`{p['url'][:150]}`: `{p['sha256'][:12]}…` → `{sha[:12]}…`")
        if fila["sin_respuesta"]:
            avisos.append(f"IECA: la consulta {cid} no respondió en {fila['sin_respuesta']} de {len(pet)} peticiones")
        fila["estado"] = "cambio" if distintas else ("sin_respuesta" if fila["sin_respuesta"] == len(pet) and pet else "sin_cambios")
        if distintas:
            # la cadena rehace el año entero de EPABRA o de SIMA: una sola incidencia por año
            fuente = next((f for f in r["fuentes"] if f in ieca.NODO), None)
            revisados.setdefault((fuente, r["anio"] if fuente else cid), []).append((fila, distintas))
        filas.append(fila)
    for (fuente, clave), casos in revisados.items():
        consultas = {f["consulta"] for f, _ in casos}
        tabla = f"{ieca.NOMBRE[fuente]} {clave}" if fuente else f"tabla {clave}"
        cambios.append({"titulo": f"Datos nuevos: {tabla}", "origen": "IECA", "tabla": tabla, "nombre": casos[0][0]["titulo"],
                        "motivos": [f"{f['distintas']} de {f['peticiones']} respuestas de la consulta BADEA {f['consulta']} "
                                    f"({f['anio'] or 'año sin declarar'}) tienen otra huella SHA-256 que la de la referencia" for f, _ in casos],
                        "recuentos": [f"Consulta {f['consulta']}: {f['peticiones']} peticiones repetidas, {f['iguales']} iguales, "
                                      f"{f['distintas']} distintas, {f['sin_respuesta']} sin respuesta, {f['filas']} filas" for f, _ in casos]
                                     + [x for _, dd in casos for x in dd[:10]],
                        "fila": {}, "referencia": {}, "cadena": bool(fuente), "anio": clave if fuente else None,
                        "ficheros": [k for k, e in m["ficheros"].items() if consultas & set((e.get("tabla") or "").split(", "))],
                        "enlace": f"{ieca.API}consulta/metainfo/{casos[0][0]['consulta']}"})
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


def _pon(donde: dict, clave: str, nuevo: dict) -> list:
    """Renueva una entrada de la referencia si ha cambiado. Lo que sigue igual no se toca (ni su fecha), para que el
    fichero solo cambie cuando hay algo que registrar. Devuelve [clave] si la ha renovado."""
    if {k: v for k, v in (donde.get(clave) or {}).items() if k != "fecha"} == nuevo:
        return []
    donde[clave] = {**nuevo, "fecha": ahora()[:10]}
    return [clave]


def renueva_cadena(red: Red, ref: dict) -> list:
    """Pone al día en la referencia las tablas y viviendas turísticas del INE y la base SERPAVI. Devuelve lo renovado."""
    renovadas = []
    for tid, nuevo in referencia_ine(red, tablas_ine(manifiesto())).items():
        renovadas += _pon(ref["ine"], tid, nuevo)
    return renovadas + _pon(ref, "vt", vt_estado(red)) + _pon(ref, "serpavi", serpavi_base(red))


def renueva_ieca(ref: dict, crudos: Path) -> list:
    """Pone al día en la referencia las consultas del IECA descargadas en la carpeta de la cadena, con las huellas de esas
    mismas respuestas. Los años que no han entrado en datos/ se dejan fuera. Devuelve las consultas renovadas."""
    m, renovadas = manifiesto(), []
    for f in sorted(crudos.glob(ieca.fichero("*", "*"))):
        d = json.loads(f.read_text(encoding="utf-8"))
        if str(d["anio"]) not in m["fuentes"][d["fuente"]]["consultas"]:
            continue
        for c in d["consultas"]:
            renovadas += _pon(ref["ieca"], str(c["consulta"]), {"fuentes": [d["fuente"]], "anio": d["anio"],
                                                               "titulo": c["metainfo"]["metainfo"].get("title"), "peticiones": c["huellas"]})
        # una consulta que el IECA ha sustituido por otra ya no se vigila
        vigentes = {str(c["consulta"]) for c in d["consultas"]}
        for cid in [k for k, r in ref["ieca"].items() if r["fuentes"] == [d["fuente"]] and r["anio"] == d["anio"] and k not in vigentes]:
            del ref["ieca"][cid]
            renovadas.append(cid)
    return renovadas


def referencia_catalogo(red: Red) -> dict:
    """Tablas por sección que hay hoy en el INE y en los índices del IECA, y normas del BOJA hasta hoy."""
    avisos = []
    cat = ine_catalogo(red, avisos)
    if avisos:
        raise RuntimeError("; ".join(avisos))
    return {"catalogo": {"fecha": ahora()[:10], "tablas": sorted(map(int, cat))},
            "temas_ieca": {"fecha": ahora()[:10], **{f: ieca.temas(red.json(ieca.INDICE.format(n), tipo=dict)) for f, n in ieca.NODO.items()}},
            "boja": {"hasta": ahora()[:10]}}


def genera_referencia(red: Red, ref: dict) -> dict:
    """La referencia con el estado de hoy del INE y de SERPAVI. Las huellas del IECA se conservan: son las de las respuestas
    con las que se construyó datos/."""
    m = manifiesto()
    return {"fecha": ahora()[:10], "generado": ahora(), "script": "herramientas/vigila_fuentes.py referencia",
            "nota": ("Huellas de referencia. INE: estado del servidor el día de «fecha» (la procedencia de datos/ no guarda "
                     "huella de las descargas del INE); al generarla se comprueba que el último año y la fecha de "
                     "modificación de cada tabla cuadran con datos/. Una entrada con «fecha» propia se renovó ese día. SERPAVI: "
                     "enlace, fecha y tamaño de la base del Ministerio. Vivienda turística: ediciones de la tabla 5 y cabeceras de "
                     "sus libros. IECA: dirección y huella SHA-256 de las respuestas con las que se construyó datos/, por número "
                     "de consulta. Catálogo y temas_ieca: tablas por sección o distrito del INE y del IECA ya revisadas. BOJA: día "
                     "hasta el que se han revisado las normas."),
            "ine": referencia_ine(red, tablas_ine(m)), "serpavi": serpavi_base(red), **referencia_catalogo(red), "vt": vt_estado(red),
            "ieca": ref["ieca"]}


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
    if res.get("indices"):
        L += ["", "## IECA, índices de consultas", "", "| Fuente | Último año publicado | Último cargado | Años pendientes | Tablas | Nuevas | Estado |",
              "|---|---:|---:|---|---:|---:|---|"]
        L += [f"| {ieca.NOMBRE[k]} | {v['publicado']} | {v['cargado']} | {', '.join(map(str, v['pendientes'])) or 'ninguno'} | {v['tablas']} | "
              f"{v['nuevas']} | {v['estado']} |" for k, v in res["indices"].items()]
    n = res["consultas_ieca"]
    L += ["", "## IECA, consultas BADEA", "", f"Repetidas {n['hoy']} de {n['todas']}: el último año, cada semana; los anteriores, en turnos de {TURNOS_IECA} semanas.", "",
          "| Consulta | Fuente | Año | Peticiones | Iguales | Distintas | Sin respuesta | Filas | Estado |",
          "|---:|---|---:|---:|---:|---:|---:|---:|---|"]
    for f in res["ieca"]:
        L.append(f"| {f['consulta']} | {', '.join(f['fuentes'] or [])} | {f.get('anio') or ''} | {f['peticiones']} | "
                 f"{f['iguales']} | {f['distintas']} | {f['sin_respuesta']} | {f['filas']} | {f['estado']} |")
    if res.get("ediciones"):
        L += ["", "## IECA, ficheros que se descargan", "", "| Fichero | Edición publicada | Edición cargada |", "|---|---:|---:|"]
        L += [f"| {v['nombre']} | {v['publicada']} | {v['cargada']} |" for v in res["ediciones"].values()]
    if res.get("normas"):
        L += ["", "## BOJA, normas que fijan ámbitos", "", f"Publicadas desde el {res['normas']['desde']}: {res['normas']['nuevas']}."]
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
    cambios, avisos, fallos = [], [], []

    def aparte(nombre, vacio, hace):
        """Lo que devuelve hace(). Si falla por una causa imprevista, lo dice en el informe y las demás comprobaciones siguen."""
        try:
            return hace()
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            fallos.append(nombre)
            avisos.append(f"{nombre}: ha fallado y no se sabe si hay algo nuevo ({type(e).__name__}: {e})")
            return vacio

    if not ref:
        avisos.append("No hay referencia de huellas: solo se comparan años y fechas con datos/")
    res = {"fecha": ahora()[:10], "inicio": ahora(), "referencia": ref.get("fecha", "ninguna")}
    todas = ref.get("ieca") or {} if "ieca" in args.fuentes else {}
    toca = todas if args.completa else turno_ieca(todas, datetime.now(timezone.utc).date())
    res["consultas_ieca"] = {"hoy": len(toca), "todas": len(todas)}
    for clave, nombre, vacio, hace in (
            ("ine", "INE, tablas de la página", [], lambda: comprueba_ine(red, m, ref, cambios, avisos)),
            ("catalogo", "INE, catálogo de tablas por sección", {}, lambda: comprueba_catalogo(red, ref, cambios, avisos)),
            ("anuales", "INE, seccionado y callejero", {}, lambda: comprueba_anuales(red, m, cambios, avisos)),
            ("ediciones", "IECA, ficheros que se descargan", {}, lambda: comprueba_ediciones(red, m, cambios, avisos)),
            ("normas", "BOJA, normas", {}, lambda: comprueba_normas(red, ref, cambios, avisos)),
            ("vt", "INE, viviendas turísticas", {}, lambda: comprueba_vt(red, m, ref, cambios, avisos)),
            ("serpavi", "Ministerio de Vivienda, SERPAVI", {}, lambda: comprueba_serpavi(red, m, ref, cambios, avisos)),
            ("indices", "IECA, índices de consultas", {}, lambda: comprueba_indices(red, m, ref, cambios, avisos)),
            ("ieca", "IECA, consultas", [], lambda: comprueba_ieca(red, m, toca, cambios, avisos))):
        res[clave] = aparte(nombre, vacio, hace) if clave in args.fuentes else vacio
    # tablas con cambios que la cadena sabe rehacer: el flujo solo la lanza si hay alguna, con los años del IECA que tocan
    res["tablas_cadena"] = [c["tabla"] for c in cambios if c.get("cadena")]
    res["anios_ieca"] = sorted({c["anio"] for c in cambios if c.get("cadena") and c.get("anio")})
    res.update(fin=ahora(), cambios=cambios, avisos=avisos, servidores=red.servidores)
    if args.incidencias and cambios:
        token, repo = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_REPOSITORY")
        if not (token and repo):
            avisos.append("--incidencias sin GITHUB_TOKEN o GITHUB_REPOSITORY: no se abre ninguna")
        else:
            res["incidencias"] = aparte("Incidencias en GitHub", [], lambda: abre_incidencias(res, repo, token))
    res["fallos"] = fallos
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
    if os.environ.get("GITHUB_ACTIONS"):  # nota en la página de la ejecución
        print(f"::notice title=Vigilancia de datos nuevos::Cambios: {len(cambios)}. Avisos: {len(avisos)}. Peticiones correctas: "
              + "; ".join(f"{h}, {s['correctas']} de {s['peticiones']}" for h, s in sorted(red.servidores.items()))
              + f". Consultas del IECA repetidas: {len(toca)} de {len(todas)}")
    if fallos:
        return 3
    if cambios:
        return 1
    return 2 if any(s["correctas"] < s["peticiones"] for s in red.servidores.values()) else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("orden", nargs="?", default="comprueba",
                    choices=["comprueba", "referencia", "referencia-cadena", "referencia-ieca", "referencia-catalogo"])
    ap.add_argument("--fuentes", default="ine,catalogo,anuales,ediciones,normas,vt,serpavi,indices,ieca", type=lambda s: set(s.split(",")))
    ap.add_argument("--destino", type=Path, default=REFERENCIA, help="con las órdenes de la referencia: fichero de salida")
    ap.add_argument("--crudos", type=Path, default=Path("crudos"), help="con referencia-ieca: carpeta de descargas de la cadena")
    ap.add_argument("--completa", action="store_true", help="repite todas las consultas del IECA, no solo las de esta semana")
    ap.add_argument("--incidencias", action="store_true", help="abre o comenta incidencias en GitHub si hay cambios")
    ap.add_argument("--json", default="vigilancia.json")
    ap.add_argument("--md", default="vigilancia.md")
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:  # argparse sale con 2, que aquí es un servidor que no responde
        return 3 if e.code else 0
    if args.orden == "comprueba":
        return comprueba(args)
    ref = json.loads(REFERENCIA.read_text(encoding="utf-8"))
    if args.orden == "referencia":
        ref = genera_referencia(Red(), ref)
        print(f"Referencia: {len(ref['ine'])} tablas del INE y {len(ref['vt']['ediciones'])} ediciones de viviendas turísticas")
    elif args.orden == "referencia-catalogo":
        nuevo = referencia_catalogo(Red())
        for clave, x in nuevo.items():
            if {k: v for k, v in x.items() if k != "fecha"} != {k: v for k, v in (ref.get(clave) or {}).items() if k != "fecha"}:
                ref[clave] = x
        print(f"Tablas por sección: {len(ref['catalogo']['tablas'])} del INE y {sum(len(ref['temas_ieca'][f]) for f in ieca.NODO)} del IECA")
    else:
        hechas = renueva_cadena(Red(), ref) if args.orden == "referencia-cadena" else renueva_ieca(ref, args.crudos)
        print(f"Referencia de la cadena: {len(hechas)} renovadas" + (f" ({', '.join(hechas)})" if hechas else ""))
    args.destino.parent.mkdir(parents=True, exist_ok=True)
    args.destino.write_text(json.dumps(ref, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    try:
        codigo = main()
    except Exception:  # noqa: BLE001  Python saldría con 1, que aquí es «hay cambios»
        traceback.print_exc()
        codigo = 3
    sys.exit(codigo)
