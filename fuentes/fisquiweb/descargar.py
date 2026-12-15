#!/usr/bin/env python3
"""
Descarga los apuntes de ESO de FisQuiWeb (Luis Ignacio Garcia Gonzalez).

    https://fisquiweb.es/Apuntes/apuntes.htm

Web personal de un profesor de Fisica y Quimica (IES La Magdalena, Aviles),
premiada varias veces (CNICE, Educared, RSEF). Material de elaboracion propia
con licencia declarada en cada pagina de apuntes:

    CC BY-NC-SA 2.5 Espana
    http://creativecommons.org/licenses/by-nc-sa/2.5/es/

OJO con la version: es 2.5 Espana, no 4.0. La familia es la misma (NC-SA) y
sigue siendo compatible con Marea Verde y Descartes ED@D en modo derivado,
pero NO con las fuentes CC BY-SA. En modo original, que es el flujo por
defecto del proyecto, esto es irrelevante.

Cobertura: apuntes de 2o, 3o y 4o ESO, tema a tema, en PDF y DOC. Con
--bachillerato se incluyen ademas 1o y 2o de Bachillerato.

Detalle tecnico: la web esta hecha con FrontPage y sirve el HTML en
Latin-1 sin declararlo bien, asi que hay que probar varias codificaciones
al decodificar (mismo problema que ya aparecio en Marea Verde).

Solo biblioteca estandar. Uso:

    python3 fuentes/fisquiweb/descargar.py --listar
    python3 fuentes/fisquiweb/descargar.py
    python3 fuentes/fisquiweb/descargar.py --bachillerato
    python3 fuentes/fisquiweb/descargar.py --force
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import time
import urllib.robotparser as robotparser
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

AQUI = Path(__file__).resolve().parent
DESTINO = AQUI / "archivos"

DOMINIO = "fisquiweb.es"
BASE = "https://fisquiweb.es/Apuntes/"

AUTOR = "Luis Ignacio García González"
LICENCIA = "CC BY-NC-SA 2.5 España"
SITIO = "https://fisquiweb.es/"

# (pagina, curso)
PAGINAS_ESO = [
    ("apun2.htm", "2º ESO"),
    ("apun3.htm", "3º ESO"),
    ("apun4.htm", "4º ESO"),
]
PAGINAS_BACH = [
    ("apun1B.htm", "1º Bachillerato"),
    ("apun2BFis.htm", "2º Bachillerato (Física)"),
    ("apun2BQui.htm", "2º Bachillerato (Química)"),
]

EXT_VALIDAS = {".pdf", ".doc", ".docx"}

# Codificaciones a probar, en orden. La web es FrontPage antiguo: declara
# utf-8 en unas paginas y en otras nada, pero sirve Latin-1 de verdad.
CODIFICACIONES = ["utf-8", "cp1252", "latin-1"]

USER_AGENT = ("Mozilla/5.0 (compatible; apuntes-ciencias-eso/1.0; "
              "uso educativo)")
TIMEOUT = 30
REINTENTOS = 2
PAUSA = 0.4


def log(m: str) -> None:
    print(m, flush=True)


# ---------------------------------------------------------------------------

class ExtractorEnlaces(HTMLParser):
    """Extrae (href, texto) de todos los <a>."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.enlaces: list[tuple[str, str]] = []
        self._en_a = False
        self._href = ""
        self._texto: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        href = (dict(attrs).get("href") or "").strip()
        if href and not href.lower().startswith(
                ("mailto:", "javascript:", "tel:", "#")):
            self._en_a = True
            self._href = href
            self._texto = []

    def handle_data(self, data):
        if self._en_a:
            self._texto.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._en_a:
            self.enlaces.append((self._href, " ".join(self._texto).strip()))
            self._en_a = False


def pide(url: str) -> bytes:
    ultimo = None
    for intento in range(REINTENTOS):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=TIMEOUT) as r:
                return r.read()
        except HTTPError as e:
            ultimo = e
            if e.code in (403, 404, 410):
                raise
        except (URLError, TimeoutError, OSError) as e:
            ultimo = e
        time.sleep(1.0 * (intento + 1))
    raise ultimo if ultimo else RuntimeError("fallo desconocido")


def decodifica(datos: bytes) -> str:
    """Prueba varias codificaciones; se queda con la primera que no rompa.

    No basta con errors='replace' sobre utf-8: eso 'funciona' siempre pero
    deja los acentos convertidos en basura, y luego los nombres de archivo y
    los títulos del manifiesto salen ilegibles."""
    for cod in CODIFICACIONES:
        try:
            return datos.decode(cod)
        except UnicodeDecodeError:
            continue
    return datos.decode("utf-8", errors="replace")


def normaliza(url: str) -> str:
    p = urlsplit(url)
    if not p.scheme:
        p = p._replace(scheme="https")
    return urlunsplit(p._replace(fragment=""))


_robots_cache: dict[str, robotparser.RobotFileParser] = {}


def permitido(url: str) -> bool:
    p = urlsplit(url)
    origen = f"{p.scheme}://{p.netloc}"
    rp = _robots_cache.get(origen)
    if rp is None:
        rp = robotparser.RobotFileParser()
        rp.set_url(urljoin(origen, "/robots.txt"))
        try:
            rp.parse(decodifica(pide(rp.url)).splitlines())
        except Exception:
            rp.allow_all = True
        _robots_cache[origen] = rp
    try:
        return rp.can_fetch(USER_AGENT, url)
    except Exception:
        return True


def extension(url: str) -> str:
    nombre = urlsplit(url).path.rsplit("/", 1)[-1]
    return ("." + nombre.rsplit(".", 1)[-1].lower()) if "." in nombre else ""


def catalogo(paginas: list[tuple[str, str]]) -> list[dict]:
    """[{url, titulo, curso, formato}] de los documentos de cada curso."""
    vistos: set[str] = set()
    encontrados: list[dict] = []
    for pagina, curso in paginas:
        url_pagina = BASE + pagina
        try:
            html = decodifica(pide(url_pagina))
        except Exception as e:
            log(f"  [aviso] no se pudo leer {pagina}: {e}")
            continue
        parser = ExtractorEnlaces()
        try:
            parser.feed(html)
        except Exception:
            pass

        n = 0
        for href, texto in parser.enlaces:
            destino = normaliza(urljoin(url_pagina, href))
            if DOMINIO not in urlsplit(destino).netloc:
                continue                       # enlaces a terceros: fuera
            ext = extension(destino)
            if ext not in EXT_VALIDAS or destino in vistos:
                continue
            vistos.add(destino)
            encontrados.append({
                "url": destino, "titulo": texto or Path(destino).stem,
                "curso": curso, "formato": ext.lstrip("."),
                "pagina_origen": url_pagina,
            })
            n += 1
        log(f"  {n:3d} documentos — {curso}")
        time.sleep(PAUSA)
    return encontrados


def ruta_local(entrada: dict) -> Path:
    curso = re.sub(r"[^a-z0-9]+", "-",
                   entrada["curso"].lower().replace("º", "")).strip("-")
    nombre = urlsplit(entrada["url"]).path.rsplit("/", 1)[-1]
    nombre = re.sub(r'[<>:"|?*\x00-\x1f]', "_", nombre)
    return DESTINO / curso / nombre


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Apuntes de FisQuiWeb (CC BY-NC-SA 2.5 España)")
    ap.add_argument("--listar", action="store_true",
                    help="no descargar, solo listar")
    ap.add_argument("--bachillerato", action="store_true",
                    help="incluir también 1º y 2º de Bachillerato")
    ap.add_argument("--solo-pdf", action="store_true",
                    help="omitir los .doc (hay versión PDF de casi todo)")
    ap.add_argument("--force", action="store_true",
                    help="re-descargar lo ya existente")
    args = ap.parse_args()

    paginas = PAGINAS_ESO + (PAGINAS_BACH if args.bachillerato else [])

    log("Leyendo las páginas de apuntes de FisQuiWeb...")
    docs = catalogo(paginas)
    if args.solo_pdf:
        docs = [d for d in docs if d["formato"] == "pdf"]
    log(f"\n{len(docs)} documentos en total.")

    if args.listar:
        log("")
        for d in docs:
            log(f"  [{d['curso']}] ({d['formato']}) {d['titulo'][:60]}")
            log(f"      {d['url']}")
        return 0

    if not docs:
        log("Nada que descargar. ¿Ha cambiado la estructura de la web?")
        return 1

    filas, errores = [], []
    for i, d in enumerate(docs, 1):
        destino = ruta_local(d)
        if destino.exists() and destino.stat().st_size > 0 and not args.force:
            log(f"  [{i}/{len(docs)}] . {destino.relative_to(DESTINO)}")
            tam = destino.stat().st_size
        else:
            if not permitido(d["url"]):
                errores.append((d["url"], "robots.txt lo prohíbe"))
                log(f"  [{i}/{len(docs)}] robots.txt lo prohíbe")
                continue
            try:
                datos = pide(quote(d["url"], safe=":/%?=&"))
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(datos)
                tam = len(datos)
                log(f"  [{i}/{len(docs)}] + {destino.relative_to(DESTINO)} "
                    f"({tam/1024:.0f} KB)")
            except Exception as e:
                errores.append((d["url"], str(e)))
                log(f"  [{i}/{len(docs)}] ERROR {d['url']}: {e}")
                continue
            time.sleep(PAUSA)

        filas.append({
            "ruta_local": str(destino.relative_to(DESTINO)),
            "url": d["url"], "titulo": d["titulo"], "curso": d["curso"],
            "formato": d["formato"], "pagina_origen": d["pagina_origen"],
            "autoria": AUTOR, "licencia": LICENCIA, "bytes": tam,
        })

    DESTINO.mkdir(parents=True, exist_ok=True)
    with (AQUI / "MANIFIESTO.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ruta_local", "url", "titulo",
                                          "curso", "formato", "pagina_origen",
                                          "autoria", "licencia", "bytes"])
        w.writeheader()
        w.writerows(filas)

    mb = sum(x["bytes"] for x in filas) / (1024 * 1024)
    log(f"\n=== Resumen ===")
    log(f"{len(filas)} documentos ({mb:.1f} MB) en {DESTINO}")
    for _, curso in paginas:
        n = sum(1 for x in filas if x["curso"] == curso)
        if n:
            log(f"  {n:3d}  {curso}")
    log(f"Autoría: {AUTOR}")
    log(f"Licencia: {LICENCIA} — {SITIO}")
    log("\nNC-SA (versión 2.5 España): compatible en modo derivado con Marea")
    log("Verde y Descartes, NO con las fuentes CC BY-SA. En modo original da")
    log("igual, que es el flujo normal del proyecto.")
    if errores:
        log(f"\nErrores: {len(errores)} (relanza para reintentarlos)")
        for u, e in errores[:10]:
            log(f"  - {u}: {e}")
    log(f"\nSiguiente paso:\n"
        f"  python3 extraccion/extraer.py fuentes/fisquiweb/archivos")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("\nInterrumpido. Relanza para continuar donde ibas.")
        sys.exit(130)
