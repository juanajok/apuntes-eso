#!/usr/bin/env python3
"""
Descarga los apuntes de ESO de FisiQuímicamente (Rodrigo Alcaraz de la Osa).

    https://fisiquimicamente.com/recursos-fisica-quimica/apuntes/

A diferencia de FiQuiPedia o Palomeras-Vallecas, esta es una fuente de
elaboracion propia con licencia clara, pero NO uniforme: el propio autor
separa dos licencias distintas dentro de la seccion de apuntes (ver
https://fisiquimicamente.com/licencia/):

    Posters, ejercicios, tablas...  -> CC BY-SA 4.0            (id: fisiquimicamente)
    Frikiexamenes                   -> CC BY-NC-ND 4.0         (id: fisiquimicamente-frikiexamenes)

Por eso este script baja ambos bloques, pero los cataloga con IDs distintos
en MANIFIESTO.csv (columna fuente_id) para que cada uno se cite con su
licencia real:

  - "fisiquimicamente": posters y hojas de ejercicios/tablas. CC BY-SA 4.0,
    esta EN la lista blanca de scripts/validar.py (IDS_APROBADOS): se puede
    citar en modo original y tambien adaptar en modo derivado.
  - "fisiquimicamente-frikiexamenes": los examenes con marca de la casa.
    CC BY-NC-ND 4.0 -- la clausula "SinDerivadas" prohibe adaptarlos bajo
    cualquier circunstancia. Por eso este ID NO esta en IDS_APROBADOS: sigue
    citandose sin problema como consulta en modo original (ahi no importa la
    licencia, porque no se reproduce nada), pero modo derivado con esta
    fuente debe fallar siempre, y asi lo hace el validador al no reconocer
    el ID.

Ademas excluye, aunque esten en el mismo dominio:
  - "unidad-didactica-CERN.pdf" (material de un tercero -- el CERN --
    republicado en la web, no elaboracion propia del autor).
  - enlaces a otros dominios (p.ej. la guia del CSN en csn.es): esos quedan
    fuera del rastreo, no se catalogan ni se descargan.
  - las paginas de "Diapositivas" (son HTML interactivo tipo reveal.js que
    incrusta recursos de terceros -- PhET, IUPAC, ECHA, Google Drive... --,
    no un documento propio autocontenido).

Solo biblioteca estandar. Uso:

    python3 fuentes/fisiquimicamente/descargar.py --listar
    python3 fuentes/fisiquimicamente/descargar.py
    python3 fuentes/fisiquimicamente/descargar.py --force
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

DOMINIO = "fisiquimicamente.com"
SEMILLAS = [
    "https://fisiquimicamente.com/recursos-fisica-quimica/apuntes/2eso/",
    "https://fisiquimicamente.com/recursos-fisica-quimica/apuntes/3eso/",
    "https://fisiquimicamente.com/recursos-fisica-quimica/apuntes/4eso/",
]
RUTA_APUNTES = "/recursos-fisica-quimica/apuntes/"

AUTOR = "Rodrigo Alcaraz de la Osa"
SITIO = "https://fisiquimicamente.com/"

ID_BASE = "fisiquimicamente"
LICENCIA_BASE = "CC BY-SA 4.0"
ID_FRIKIEXAMENES = "fisiquimicamente-frikiexamenes"
LICENCIA_FRIKIEXAMENES = "CC BY-NC-ND 4.0"

# Nunca, aunque esten en el dominio y bajo /apuntes/: material de un tercero
# republicado (no elaboracion propia del autor, licencia no verificada aqui).
EXCLUIR_NOMBRE = [
    r"cern",
]

USER_AGENT = ("Mozilla/5.0 (compatible; apuntes-ciencias-eso/1.0; "
              "uso educativo)")
TIMEOUT = 30
REINTENTOS = 2
PAUSA = 0.4


def log(m: str) -> None:
    print(m, flush=True)


# ---------------------------------------------------------------------------

class ExtractorEnlaces(HTMLParser):
    """Extrae todos los href de una pagina."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.enlaces: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        d = dict(attrs)
        href = (d.get("href") or "").strip()
        if href and not href.lower().startswith(
                ("mailto:", "javascript:", "tel:", "#")):
            self.enlaces.append(href)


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
            datos = pide(rp.url).decode("utf-8", errors="replace")
            rp.parse(datos.splitlines())
        except Exception:
            rp.allow_all = True
        _robots_cache[origen] = rp
    try:
        return rp.can_fetch(USER_AGENT, url)
    except Exception:
        return True


def es_pdf_de_apuntes(url: str) -> bool:
    p = urlsplit(url)
    if p.netloc and DOMINIO not in p.netloc:
        return False                                  # otro dominio: fuera
    if not p.path.lower().endswith(".pdf"):
        return False
    if RUTA_APUNTES not in p.path:
        return False
    nombre = p.path.rsplit("/", 1)[-1].lower()
    if any(re.search(pat, nombre) for pat in EXCLUIR_NOMBRE):
        return False
    return True


def clasifica(url: str) -> tuple[str, str]:
    """Devuelve (fuente_id, licencia) según el nombre del archivo."""
    nombre = urlsplit(url).path.rsplit("/", 1)[-1].lower()
    if "frikiexamen" in nombre:
        return ID_FRIKIEXAMENES, LICENCIA_FRIKIEXAMENES
    return ID_BASE, LICENCIA_BASE


def ruta_local(url: str) -> Path:
    """.../apuntes/2eso/movimiento/movimiento-poster.pdf -> archivos/2eso/..."""
    p = urlsplit(url)
    idx = p.path.find(RUTA_APUNTES)
    resto = p.path[idx + len(RUTA_APUNTES):]
    resto = resto.lstrip("/")
    return DESTINO / resto


def descubre_pdfs() -> list[str]:
    vistos_pag: set[str] = set()
    pdfs: set[str] = set()
    pendientes = list(SEMILLAS)
    while pendientes:
        pagina = pendientes.pop(0)
        pagina = normaliza(pagina)
        if pagina in vistos_pag:
            continue
        vistos_pag.add(pagina)
        try:
            html = pide(pagina).decode("utf-8", errors="replace")
        except Exception as e:
            log(f"  [aviso] no se pudo leer {pagina}: {e}")
            continue
        parser = ExtractorEnlaces()
        try:
            parser.feed(html)
        except Exception:
            pass
        for href in parser.enlaces:
            destino = normaliza(urljoin(pagina, href))
            if es_pdf_de_apuntes(destino):
                pdfs.add(destino)
        time.sleep(PAUSA)
    return sorted(pdfs)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Apuntes ESO de FisiQuímicamente (CC BY-SA 4.0)")
    ap.add_argument("--listar", action="store_true",
                     help="no descargar, solo listar")
    ap.add_argument("--force", action="store_true",
                     help="re-descargar lo ya existente")
    args = ap.parse_args()

    log("Rastreando las páginas de apuntes de 2º, 3º y 4º ESO...")
    pdfs = descubre_pdfs()
    n_friki = sum(1 for u in pdfs if clasifica(u)[0] == ID_FRIKIEXAMENES)
    log(f"\n{len(pdfs)} PDF encontrados: {len(pdfs) - n_friki} con licencia "
        f"{LICENCIA_BASE} (id: {ID_BASE}) y {n_friki} frikiexámenes con "
        f"licencia {LICENCIA_FRIKIEXAMENES} (id: {ID_FRIKIEXAMENES}).")
    log("Excluido por diseño: material de terceros como la unidad didáctica")
    log("del CERN (republicada aquí, no elaboración propia del autor).\n")

    if args.listar:
        for u in pdfs:
            log(f"  {u}")
        return 0

    if not pdfs:
        log("Nada que descargar. ¿Ha cambiado la estructura de la web?")
        return 1

    filas, errores, bloqueados = [], [], []
    for i, url in enumerate(pdfs, 1):
        destino = ruta_local(url)
        fuente_id, licencia = clasifica(url)
        if destino.exists() and destino.stat().st_size > 0 and not args.force:
            log(f"  [{i}/{len(pdfs)}] . {destino.relative_to(DESTINO)}")
        else:
            if not permitido(url):
                bloqueados.append(url)
                log(f"  [{i}/{len(pdfs)}] robots.txt lo prohíbe: {url}")
                continue
            try:
                datos = pide(quote(url, safe=":/%?=&"))
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(datos)
                log(f"  [{i}/{len(pdfs)}] + {destino.relative_to(DESTINO)} "
                    f"({len(datos)/1024:.0f} KB)")
            except Exception as e:
                errores.append((url, str(e)))
                log(f"  [{i}/{len(pdfs)}] ERROR {url}: {e}")
                continue
            time.sleep(PAUSA)

        filas.append({
            "ruta_local": str(destino.relative_to(DESTINO)) if destino.exists() else "",
            "url": url, "autor": AUTOR, "fuente_id": fuente_id,
            "licencia": licencia,
            "bytes": destino.stat().st_size if destino.exists() else 0,
        })

    DESTINO.mkdir(parents=True, exist_ok=True)
    with (AQUI / "MANIFIESTO.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ruta_local", "url", "autor",
                                          "fuente_id", "licencia", "bytes"])
        w.writeheader()
        w.writerows(filas)

    mb = sum(x["bytes"] for x in filas) / (1024 * 1024)
    n_friki_ok = sum(1 for x in filas if x["fuente_id"] == ID_FRIKIEXAMENES)
    log(f"\n=== Resumen ===")
    log(f"{len(filas)} ficheros ({mb:.1f} MB) en {DESTINO}")
    log(f"  {len(filas) - n_friki_ok} con id '{ID_BASE}' — {LICENCIA_BASE}")
    log(f"  {n_friki_ok} con id '{ID_FRIKIEXAMENES}' — {LICENCIA_FRIKIEXAMENES} "
        f"(NO está en IDS_APROBADOS: solo citable en modo original)")
    log(f"Autoría: {AUTOR} — {SITIO}")
    if bloqueados:
        log(f"{len(bloqueados)} no descargados por robots.txt.")
    if errores:
        log(f"Errores: {len(errores)} (relanza para reintentarlos)")
        for u, e in errores[:10]:
            log(f"  - {u}: {e}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("\nInterrumpido. Relanza para continuar donde ibas.")
        sys.exit(130)
