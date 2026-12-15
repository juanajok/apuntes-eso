#!/usr/bin/env python3
"""
Descarga a CUARENTENA los PDF enlazados desde BioGeosfera (BioGeoPablo).

    https://biogeosfera.com/

ADVERTENCIA -- fuente sin licencia abierta. El pie de la web dice
explicitamente "Todos los derechos reservados" (no hay Creative Commons ni
ninguna otra licencia declarada), y el sitio activa ademas una proteccion
anti-copia en el navegador (aparece el texto "Content is protected !!" en el
HTML). Ese aviso es una medida de cara al usuario del navegador, no un
bloqueo tecnico de acceso (no hay login, no hay CAPTCHA, y robots.txt permite
expresamente rastrear todo el sitio) -- pero confirma que el autor no
autoriza la reutilizacion libre de su material.

Por eso este script:
  - Descarga TODO lo que encuentra (a peticion explicita, como con
    Palomeras-Vallecas), pero a cuarentena.
  - Marca cada archivo con licencia "Todos los derechos reservados" y un
    aviso de ALTO RIESGO.
  - NO añade "biogeosfera" a IDS_APROBADOS en scripts/validar.py: nada de
    aqui es citable en un apunte salvo como consulta en modo original (que
    no reproduce el texto de la fuente), nunca en modo derivado.

Los apuntes propiamente dichos no viven en el propio dominio: son
presentaciones/actividades alojadas en Google Drive y enlazadas desde las
paginas del blog (paginas de curso tipo "1-eso-biologia-geologia" y entradas
sueltas tipo "apuntes-examen-de-botanica"). Este script:
  1. Lee post-sitemap.xml y page-sitemap.xml (enlazados desde robots.txt) para
     encontrar todas las paginas del sitio sin tener que adivinar rutas.
  2. Visita cada pagina y extrae los enlaces a drive.google.com/file/d/...
  3. Descarga cada fichero de Drive saltando la pagina de aviso de "no se
     puede analizar en busca de virus" (mismo mecanismo que ya usa
     fuentes/mareaverde/descargar.py para su material de Lengua).

No sigue enlaces a YouTube ni a ningun otro dominio distinto de Drive.

Solo biblioteca estandar. Uso:

    python3 fuentes/biogeosfera/descargar.py --listar
    python3 fuentes/biogeosfera/descargar.py
    python3 fuentes/biogeosfera/descargar.py --force
"""

from __future__ import annotations

import argparse
import csv
import http.cookiejar
import re
import sys
import time
import urllib.robotparser as robotparser
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, urlencode
from urllib.request import Request, urlopen, build_opener, HTTPCookieProcessor
from urllib.error import HTTPError, URLError

AQUI = Path(__file__).resolve().parent
DESTINO = AQUI / "archivos"

DOMINIO = "biogeosfera.com"
SITIO = "https://biogeosfera.com/"
AUTOR_BLOG = "BioGeoPablo"
LICENCIA = "Todos los derechos reservados"
AVISO = ("ALTO RIESGO — fuente con copyright, sin licencia abierta "
         "declarada. Revisar antes de cualquier uso; nunca citable en "
         "modo derivado.")

SITEMAPS = [
    "https://biogeosfera.com/post-sitemap.xml",
    "https://biogeosfera.com/page-sitemap.xml",
]

RE_DRIVE_ID = re.compile(
    r"drive\.google\.com/file/d/([a-zA-Z0-9_-]+)", re.IGNORECASE)

USER_AGENT = ("Mozilla/5.0 (compatible; apuntes-ciencias-eso-cuarentena/1.0; "
              "material sin verificar, no citable sin revision)")
TIMEOUT = 30
REINTENTOS = 2
PAUSA = 0.4


def log(m: str) -> None:
    print(m, flush=True)


# ---------------------------------------------------------------------------

class ExtractorEnlaces(HTMLParser):
    """Extrae (href, texto) de todos los <a> de una pagina."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.enlaces: list[tuple[str, str]] = []
        self._en_a = False
        self._href = ""
        self._texto: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        d = dict(attrs)
        href = (d.get("href") or "").strip()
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


def paginas_del_sitio() -> list[str]:
    """Lee post-sitemap.xml y page-sitemap.xml y devuelve las URLs de
    paginas propias del sitio (mismo dominio)."""
    urls: set[str] = set()
    for sm in SITEMAPS:
        try:
            xml = pide(sm).decode("utf-8", errors="replace")
        except Exception as e:
            log(f"  [aviso] no se pudo leer {sm}: {e}")
            continue
        for m in re.finditer(r"<loc>\s*([^<]+?)\s*</loc>", xml):
            url = normaliza(m.group(1))
            if urlsplit(url).netloc.endswith(DOMINIO):
                urls.add(url)
    return sorted(urls)


def slugifica(texto: str, alt: str) -> str:
    base = texto or alt
    base = re.sub(r"[^\w\s-]", "", base, flags=re.UNICODE).strip().lower()
    base = re.sub(r"[\s_-]+", "-", base)
    return base[:80] or "archivo"


def descarga_drive(file_id: str) -> bytes:
    """Baja un fichero publico de Google Drive, saltando la pagina de aviso
    de 'no se puede analizar en busca de virus' que sale con archivos
    grandes (mismo mecanismo que fuentes/mareaverde/descargar.py)."""
    op = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
    op.addheaders = [("User-Agent", USER_AGENT)]
    url = ("https://drive.usercontent.google.com/download"
           f"?id={file_id}&export=download&confirm=t")

    ultimo = None
    for intento in range(REINTENTOS):
        try:
            with op.open(url, timeout=TIMEOUT) as r:
                datos = r.read()
                ctype = r.headers.get("Content-Type", "")
            if "html" not in ctype.lower():
                return datos
            html = datos.decode("utf-8", errors="replace")
            m = re.search(r'<form[^>]+action="([^"]+)"', html)
            if not m:
                raise RuntimeError("Drive devolvió HTML inesperado")
            accion = m.group(1).replace("&amp;", "&")
            campos = dict(re.findall(
                r'<input[^>]+name="([^"]+)"[^>]+value="([^"]*)"', html))
            with op.open(f"{accion}?{urlencode(campos)}", timeout=TIMEOUT) as r:
                return r.read()
        except Exception as e:
            ultimo = e
            time.sleep(1.5 * (intento + 1))
    raise ultimo if ultimo else RuntimeError("fallo desconocido")


def descubre_enlaces_drive(paginas: list[str]) -> list[dict]:
    """Visita cada página y devuelve una lista de
    {file_id, texto, pagina_origen, titulo_pagina}, deduplicada por
    (file_id, pagina_origen)."""
    vistos: set[tuple[str, str]] = set()
    entradas: list[dict] = []
    for i, pagina in enumerate(paginas, 1):
        try:
            html = pide(pagina).decode("utf-8", errors="replace")
        except Exception as e:
            log(f"  [{i}/{len(paginas)}] [aviso] no se pudo leer {pagina}: {e}")
            continue
        m = re.search(r"<title>([^<]*)</title>", html, re.IGNORECASE)
        titulo = (m.group(1).strip() if m else pagina).split(" - ")[0]

        parser = ExtractorEnlaces()
        try:
            parser.feed(html)
        except Exception:
            pass

        encontrados = 0
        for href, texto in parser.enlaces:
            destino = normaliza(urljoin(pagina, href))
            dm = RE_DRIVE_ID.search(destino)
            if not dm:
                continue
            file_id = dm.group(1)
            clave = (file_id, pagina)
            if clave in vistos:
                continue
            vistos.add(clave)
            entradas.append({"file_id": file_id, "texto": texto,
                              "pagina_origen": pagina, "titulo_pagina": titulo})
            encontrados += 1
        log(f"  [{i}/{len(paginas)}] {encontrados:2d} enlaces de Drive en {pagina}")
        time.sleep(PAUSA)
    return entradas


def ruta_local(entrada: dict) -> Path:
    carpeta = slugifica(entrada["titulo_pagina"], "pagina")
    nombre = slugifica(entrada["texto"], entrada["file_id"]) + ".pdf"
    return DESTINO / carpeta / nombre


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(
        description="PDF de BioGeosfera (Google Drive) — a cuarentena, alto riesgo")
    ap.add_argument("--listar", action="store_true",
                     help="solo catalogar, no descargar")
    ap.add_argument("--force", action="store_true",
                     help="re-descargar lo ya existente")
    args = ap.parse_args()

    log("⚠ Esta fuente es de ALTO RIESGO: copyright reservado, sin licencia")
    log("  abierta declarada (\"Todos los derechos reservados\" en el pie de")
    log("  la web). Todo lo que baje este script queda SIN citar en ningún")
    log("  apunte salvo como consulta en modo original.\n")

    log("Leyendo el mapa del sitio (post-sitemap.xml + page-sitemap.xml)...")
    paginas = paginas_del_sitio()
    log(f"{len(paginas)} páginas encontradas en el sitio.\n")
    if not paginas:
        log("No se pudo leer el mapa del sitio. ¿Ha cambiado la estructura?")
        return 1

    log("Buscando enlaces a Google Drive en cada página...")
    entradas = descubre_enlaces_drive(paginas)
    log(f"\n{len(entradas)} enlaces a Google Drive encontrados en total.")

    if args.listar:
        log("\nNada descargado (--listar). Detalle:")
        for e in entradas:
            log(f"  [{e['titulo_pagina']}] {e['texto'][:60]!r} "
                f"-> https://drive.google.com/file/d/{e['file_id']}/view")
        return 0

    if not entradas:
        log("Nada que descargar.")
        return 1

    AQUI.mkdir(parents=True, exist_ok=True)
    filas, errores = [], []
    for i, e in enumerate(entradas, 1):
        destino = ruta_local(e)
        if destino.exists() and destino.stat().st_size > 0 and not args.force:
            log(f"  [{i}/{len(entradas)}] . {destino.relative_to(DESTINO)}")
        else:
            try:
                datos = descarga_drive(e["file_id"])
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(datos)
                log(f"  [{i}/{len(entradas)}] + {destino.relative_to(DESTINO)} "
                    f"({len(datos)/1024:.0f} KB)")
            except Exception as ex:
                errores.append((e["file_id"], str(ex)))
                log(f"  [{i}/{len(entradas)}] ERROR {e['file_id']}: {ex}")
                continue
            time.sleep(PAUSA)

        filas.append({
            "ruta_local": str(destino.relative_to(DESTINO)) if destino.exists() else "",
            "file_id": e["file_id"],
            "url": f"https://drive.google.com/file/d/{e['file_id']}/view",
            "texto_enlace": e["texto"], "pagina_origen": e["pagina_origen"],
            "autor_blog": AUTOR_BLOG, "licencia": LICENCIA, "aviso": AVISO,
        })

    with (AQUI / "MANIFIESTO.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ruta_local", "file_id", "url",
                                          "texto_enlace", "pagina_origen",
                                          "autor_blog", "licencia", "aviso"])
        w.writeheader()
        w.writerows(filas)

    log(f"\n=== Resumen ===")
    log(f"{len(filas)} archivos en cuarentena bajo {DESTINO}")
    log(f"TODOS marcados '{LICENCIA}' y aviso de alto riesgo.")
    if errores:
        log(f"{len(errores)} errores (relanza para reintentarlos).")
    log(f"\nManifiesto completo: {AQUI / 'MANIFIESTO.csv'}")
    log("Nada de esto está en la lista blanca de scripts/validar.py. Para "
        "usar un archivo concreto: verifica su licencia real y añádelo a "
        "mano a fuentes/FUENTES.md y a IDS_APROBADOS (poco probable dado el "
        "\"todos los derechos reservados\" del sitio).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("\nInterrumpido. Relanza para continuar donde ibas.")
        sys.exit(130)
