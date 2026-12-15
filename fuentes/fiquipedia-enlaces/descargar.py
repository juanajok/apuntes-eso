#!/usr/bin/env python3
"""
Descarga a CUARENTENA los archivos enlazados desde las páginas ESO de
FiQuiPedia hacia OTROS dominios.

Esto es distinto del descargador de fuentes/fiquipedia/: aquel baja el
material de elaboración propia de Enrique García (CC BY-SA 4.0, centralizado
en su repositorio GitLab). Este baja lo que ÉL ENLAZA pero no aloja: apuntes
de fisiquimicamente.com, fisquiweb.es, blogs de otros profesores, portales
autonómicos... Cada enlace tiene su propio autor y su propia licencia, casi
nunca declarada, y alguna claramente NO reutilizable: en la propia página de
3º ESO hay un enlace a material que dice explícitamente "MATERIAL
FOTOCOPIABLE © SANTILLANA EDUCACIÓN, S.L.".

Por eso:
  - Todo lo que baja este script es "SIN VERIFICAR" hasta revisión humana.
  - Cae en fuentes/fiquipedia-enlaces/archivos/, nunca en fuentes/fiquipedia/.
  - scripts/validar.py rechaza cualquier apunte que cite un id de fuente que
    no esté en la lista blanca de fuentes/FUENTES.md, así que este material no
    puede colarse en un apunte sin que alguien lo revise y lo apruebe primero.
  - Se cataloga cada archivo con avisos heurísticos (© , "fotocopiable",
    nombres de editoriales) para priorizar la revisión, pero la heurística NO
    sustituye la revisión humana: es solo una señal.

Alcance de la búsqueda de enlaces:
  - Rastrea SOLO páginas internas de fiquipedia.es cuya ruta habla de ESO
    (mismo criterio que ya usamos: 2º/3º/4º ESO, ampliación).
  - Los enlaces que apuntan a un ARCHIVO (pdf, doc, odt...) en otro dominio
    se descargan.
  - Los enlaces que apuntan a una PÁGINA en otro dominio (un blog, la portada
    de una web) se CATALOGAN, no se seleccionan para descarga. Rastrear sitios
    de terceros con estructura desconocida es un problema distinto y bastante
    más grande: cada uno tiene su propio robots.txt, su paginación, su forma
    de organizar los PDFs. Revisa el catálogo y decide caso a caso.

Se respeta robots.txt de cada dominio externo antes de descargar nada de él.

Solo biblioteca estándar. Uso:

    python3 fuentes/fiquipedia-enlaces/descargar.py --listar   # solo catalogar
    python3 fuentes/fiquipedia-enlaces/descargar.py            # catalogar y descargar
    python3 fuentes/fiquipedia-enlaces/descargar.py --force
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

HOST_FIQUIPEDIA = {"www.fiquipedia.es", "fiquipedia.es"}
# El material propio ya se cubre con fuentes/fiquipedia/descargar.py; si algún
# enlace apunta ahí, no es "externo" en el sentido de este script.
HOST_YA_CUBIERTO = {"gitlab.com"}

SEMILLAS = [
    "https://www.fiquipedia.es/home/materias/eso/fisica-y-quimica-2-eso",
    "https://www.fiquipedia.es/home/materias/eso/fisica-y-quimica-3-eso",
    "https://www.fiquipedia.es/home/materias/eso/fisicayquimica-4eso",
    "https://www.fiquipedia.es/home/materias/eso/ampliacion-fisica-y-quimica-4-eso",
]

# Solo se sigue una página interna de fiquipedia.es si su ruta parece de ESO.
RUTA_INTERNA_RELEVANTE = re.compile(
    r"eso|ampliacion-fisica-y-quimica", re.IGNORECASE)
# Y explícitamente NO estas, aunque contengan "eso" (ej. "recursos-para-oposiciones").
RUTA_INTERNA_EXCLUIDA = re.compile(
    r"oposicion|bachillerato|selectividad|/pau|universidad|premios-extraord",
    re.IGNORECASE)

MAX_PAGINAS_INTERNAS = 40

EXT_ARCHIVO = {".pdf", ".doc", ".docx", ".odt", ".rtf",
              ".ppt", ".pptx", ".odp", ".xls", ".xlsx", ".ods", ".zip"}

# Señales de que el material puede ser propiedad de una editorial u otro
# tercero con derechos reservados. Heurística, no un veredicto: revisa a mano.
AVISOS = [
    (re.compile(r"santillana|anaya|sm\b|oxford|vicens\s*vives|edeb[eé]|"
               r"mcgraw|casals|editorial", re.IGNORECASE), "posible editorial"),
    (re.compile(r"fotocopiable|todos los derechos|copyright|©", re.IGNORECASE),
     "aviso de derechos reservados"),
]

USER_AGENT = ("Mozilla/5.0 (compatible; apuntes-ciencias-eso-cuarentena/1.0; "
              "contacto: revisar fuentes/FUENTES.md antes de reutilizar)")
TIMEOUT = 30
REINTENTOS = 2
PAUSA = 0.4


def log(m: str) -> None:
    print(m, flush=True)


# ---------------------------------------------------------------------------

class ExtractorEnlaces(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.enlaces: list[tuple[str, str]] = []   # (href, texto)
        self._en_a = False
        self._href = ""
        self._texto: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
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


def extension(url: str) -> str:
    nombre = urlsplit(url).path.rsplit("/", 1)[-1]
    return ("." + nombre.rsplit(".", 1)[-1].lower()) if "." in nombre else ""


# ---------------------------------------------------------------------------
# robots.txt — cortesía obligatoria antes de tocar un dominio ajeno
# ---------------------------------------------------------------------------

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
            rp.allow_all = True   # sin robots.txt accesible: se asume permitido
        _robots_cache[origen] = rp
    try:
        return rp.can_fetch(USER_AGENT, url)
    except Exception:
        return True


# ---------------------------------------------------------------------------
# Rastreo interno (solo fiquipedia.es) + recolección de enlaces externos
# ---------------------------------------------------------------------------

def rastrea_enlaces_externos(semillas: list[str]) -> list[dict]:
    """Devuelve una lista de {url, texto, pagina_origen} de enlaces que salen
    de fiquipedia.es hacia otros dominios (excepto los ya cubiertos)."""
    cola = [normaliza(s) for s in semillas]
    vistas: set[str] = set()
    externos: list[dict] = []
    vistos_externos: set[str] = set()

    while cola and len(vistas) < MAX_PAGINAS_INTERNAS:
        url = cola.pop(0)
        if url in vistas:
            continue
        vistas.add(url)

        try:
            html = pide(url).decode("utf-8", errors="replace")
        except Exception as e:
            log(f"  [aviso] página no accesible: {url} ({e})")
            continue

        parser = ExtractorEnlaces()
        try:
            parser.feed(html)
        except Exception:
            pass

        for href, texto in parser.enlaces:
            destino = normaliza(urljoin(url, href))
            host = urlsplit(destino).netloc.lower()

            if host in HOST_FIQUIPEDIA:
                ruta = urlsplit(destino).path
                if (RUTA_INTERNA_RELEVANTE.search(ruta)
                        and not RUTA_INTERNA_EXCLUIDA.search(ruta)
                        and destino not in vistas):
                    cola.append(destino)
                continue

            if host in HOST_YA_CUBIERTO or not host:
                continue

            if destino in vistos_externos:
                continue
            vistos_externos.add(destino)
            externos.append({"url": destino, "texto": texto, "pagina_origen": url})

        log(f"  páginas internas={len(vistas):3d}  cola={len(cola):3d}  "
            f"enlaces externos encontrados={len(externos):4d}")
        time.sleep(PAUSA)

    return externos


def avisos_de(entrada: dict) -> str:
    texto = f"{entrada['texto']} {entrada['url']}"
    hallados = [nombre for patron, nombre in AVISOS if patron.search(texto)]
    return "; ".join(hallados)


def ruta_local(url: str) -> Path:
    p = urlsplit(url)
    nombre = p.path.rsplit("/", 1)[-1] or "index"
    nombre = re.sub(r'[<>:"|?*\x00-\x1f]', "_", nombre)
    return DESTINO / p.netloc / nombre


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Enlaces externos de FiQuiPedia (ESO) — a cuarentena")
    ap.add_argument("--listar", action="store_true",
                    help="solo generar el catálogo, no descargar")
    ap.add_argument("--force", action="store_true",
                    help="re-descargar lo ya existente")
    args = ap.parse_args()

    log("Rastreando páginas ESO de fiquipedia.es en busca de enlaces externos...")
    externos = rastrea_enlaces_externos(SEMILLAS)

    archivos = [e for e in externos if extension(e["url"]) in EXT_ARCHIVO]
    paginas = [e for e in externos if extension(e["url"]) not in EXT_ARCHIVO]

    log(f"\n{len(externos)} enlaces externos: "
        f"{len(archivos)} apuntan a archivos, {len(paginas)} a páginas.")

    AQUI.mkdir(parents=True, exist_ok=True)

    # Catálogo de páginas externas: SOLO se lista, no se rastrea más allá.
    with (AQUI / "CATALOGO_paginas_externas.csv").open(
            "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["url", "texto_enlace",
                                          "pagina_origen", "aviso"])
        w.writeheader()
        for e in sorted(paginas, key=lambda x: x["url"]):
            w.writerow({"url": e["url"], "texto_enlace": e["texto"],
                       "pagina_origen": e["pagina_origen"], "aviso": avisos_de(e)})
    log(f"Catálogo de páginas (no descargadas, revisar a mano): "
        f"{AQUI / 'CATALOGO_paginas_externas.csv'}")

    if args.listar:
        for e in sorted(archivos, key=lambda x: x["url"]):
            marca = avisos_de(e)
            log(f"  {'⚠ ' if marca else '  '}{e['url']}"
                f"{f'  [{marca}]' if marca else ''}")
        log(f"\n{len(archivos)} archivos se descargarían. Nada descargado (--listar).")
        return 0

    filas, errores, bloqueados = [], [], []
    for i, e in enumerate(archivos, 1):
        url = e["url"]
        destino = ruta_local(url)
        if destino.exists() and destino.stat().st_size > 0 and not args.force:
            log(f"  [{i}/{len(archivos)}] . {destino.relative_to(DESTINO)}")
        else:
            if not permitido(url):
                bloqueados.append(url)
                log(f"  [{i}/{len(archivos)}] robots.txt lo prohíbe: {url}")
                continue
            try:
                datos = pide(quote(url, safe=":/%?=&"))
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(datos)
                log(f"  [{i}/{len(archivos)}] + {destino.relative_to(DESTINO)} "
                    f"({len(datos)/1024:.0f} KB)")
            except Exception as ex:
                errores.append((url, str(ex)))
                log(f"  [{i}/{len(archivos)}] ERROR {url}: {ex}")
                continue
            time.sleep(PAUSA)

        marca = avisos_de(e)
        filas.append({
            "ruta_local": str(destino.relative_to(DESTINO)) if destino.exists() else "",
            "url": url, "texto_enlace": e["texto"], "pagina_origen": e["pagina_origen"],
            "dominio": urlsplit(url).netloc, "licencia": "SIN VERIFICAR",
            "aviso": marca,
        })

    with (AQUI / "MANIFIESTO.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ruta_local", "url", "texto_enlace",
                                          "pagina_origen", "dominio", "licencia",
                                          "aviso"])
        w.writeheader()
        w.writerows(filas)

    con_aviso = [f for f in filas if f["aviso"]]
    log(f"\n=== Resumen ===")
    log(f"{len(filas)} archivos en cuarentena bajo {DESTINO}")
    log(f"Licencia: SIN VERIFICAR para todos — revisa antes de usar ninguno.")
    if con_aviso:
        log(f"\n⚠ {len(con_aviso)} con aviso de posibles derechos reservados "
            f"— empieza la revisión por estos:")
        for f in con_aviso[:15]:
            log(f"    {f['ruta_local']}  [{f['aviso']}]")
    if bloqueados:
        log(f"\n{len(bloqueados)} no descargados por robots.txt del sitio de origen.")
    if errores:
        log(f"{len(errores)} errores (relanza para reintentarlos).")
    log(f"\nManifiesto completo: {AQUI / 'MANIFIESTO.csv'}")
    log("Nada de esto es citable en un apunte hasta que apruebes su licencia "
        "y lo añadas a fuentes/FUENTES.md (ver scripts/validar.py).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("\nInterrumpido. Relanza para continuar donde ibas.")
        sys.exit(130)
