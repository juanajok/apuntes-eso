#!/usr/bin/env python3
"""
Descarga los REA de ciencias de ESO del Proyecto EDIA (Cedec / INTEF).

    https://cedec.intef.es/proyecto-edia/

Fuente institucional del Ministerio de Educacion, con licencia CC BY-SA 4.0
declarada en cada recurso ("Creditos y descarga"). Es la licencia mas
permisiva de todo el catalogo del proyecto: permite consulta en modo original
y tambien adaptacion real en modo derivado.

Los REA son webs estaticas multipagina generadas con eXeLearning y servidas
desde descargas.intef.es, con esta estructura:

    https://descargas.intef.es/cedec/proyectoedia/<materia>/contenidos/<rea>/index.html
    https://descargas.intef.es/cedec/proyectoedia/<materia>/contenidos/<rea>/<pagina>.html
    https://descargas.intef.es/cedec/proyectoedia/<materia>/contenidos/<rea>/<rea>.elp

No hay indice navegable ni listado de directorios en descargas.intef.es, y la
pagina de "Recursos" de cedec.intef.es se genera con JavaScript. Pero el blog
de Cedec es un WordPress con su API REST abierta, y cada articulo del Proyecto
EDIA enlaza el REA que presenta. Asi que el catalogo se construye solo:

    1. Enumerar los articulos de la categoria "Proyecto EDIA" via
       /wp-json/wp/v2/posts?categories=599
    2. Extraer de su contenido las URLs de descargas.intef.es
    3. Filtrar por materia de ciencias y quedarse con los REA unicos

De cada REA se guardan las dos cosas (ver fuentes/FUENTES.md):

    - archivos/<materia>/<rea>/*.html  -> las paginas publicadas, y de ahi
      extraccion/extraer_html.py saca el texto para solapamiento.py
    - archivos/<materia>/<rea>/<rea>.elp -> el fuente eXeLearning, que es lo
      que permite reeditar el recurso de verdad si algun dia se adapta

Solo biblioteca estandar. Uso:

    python3 fuentes/edia/descargar.py --listar
    python3 fuentes/edia/descargar.py
    python3 fuentes/edia/descargar.py --materia biologia_geologia
    python3 fuentes/edia/descargar.py --force
"""

from __future__ import annotations

import argparse
import csv
import json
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

API = "https://cedec.intef.es/wp-json/wp/v2/posts"
CATEGORIA_EDIA = 599                     # categoría "Proyecto EDIA"
HOST_REA = "descargas.intef.es"

AUTOR = "Cedec (Centro Nacional de Desarrollo Curricular en Sistemas no Propietarios) / INTEF"
LICENCIA = "CC BY-SA 4.0"
SITIO = "https://cedec.intef.es/proyecto-edia/"

MATERIAS = {
    "aicle": "AICLE (bilingüe)",
    "biologia_geologia": "Biología y Geología",
    "ciencias": "Ciencias",
    "educacion_fisica": "Educación Física",
    "filosofia": "Filosofía",
    "fisica_quimica": "Física y Química",
    "geografiaehistoria": "Geografía e Historia",
    "guias": "Guías didácticas",
    "infantil": "Educación Infantil",
    "ingles": "Inglés",
    "matematicas": "Matemáticas",
    "musica": "Música",
    "pmar": "PMAR / Ámbitos",
    "realengua": "Lengua Castellana y Literatura",
    "reanaturales": "Ciencias de la Naturaleza",
    "reaprimariaciencias": "Ciencias (Primaria)",
    "reasociales": "Ciencias Sociales",
    "tecnologia": "Tecnología",
}
MATERIAS_CIENCIAS_ESO = {"biologia_geologia", "fisica_quimica", "matematicas", "reanaturales"}

# URL de un REA: .../proyectoedia/<materia>/contenidos/<rea>/index.html
RE_REA = re.compile(
    r"https://" + re.escape(HOST_REA) +
    r"/cedec/proyectoedia/([a-z0-9_]+)/contenidos/([a-z0-9_\-]+)/",
    re.IGNORECASE)

# Cursos o etapas mencionados en el título del artículo, para anotar el manifiesto.
RE_CURSO = re.compile(
    r"(?:(\d)\s*º?\s*(?:de\s+)?(Primaria|ESO|Bachillerato)|"
    r"\b(Primaria|ESO|Bachillerato)\b)",
    re.IGNORECASE,
)


def extrae_curso(titulo: str) -> str:
    m = RE_CURSO.search(titulo)
    if not m:
        return ""
    if m.group(1):
        etapa = m.group(2).capitalize()
        etapa = "ESO" if etapa.upper() == "ESO" else etapa
        return f"{m.group(1)}º {etapa}"
    etapa = m.group(3)
    return "ESO" if etapa.upper() == "ESO" else etapa.capitalize()

USER_AGENT = ("Mozilla/5.0 (compatible; apuntes-ciencias-eso/1.0; "
              "uso educativo)")
TIMEOUT = 30
REINTENTOS = 2
PAUSA = 0.3
MAX_PAGINAS_POR_REA = 80          # tope de seguridad por recurso


def log(m: str) -> None:
    print(m, flush=True)


# ---------------------------------------------------------------------------

class ExtractorEnlaces(HTMLParser):
    """Extrae todos los href de una página."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.enlaces: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        href = (dict(attrs).get("href") or "").strip()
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
    return urlunsplit(p._replace(fragment="", query=""))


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


# --- 1. Catálogo: qué REA existen -------------------------------------------

def articulos_edia() -> list[dict]:
    """Todos los artículos de la categoría Proyecto EDIA, paginados."""
    todo: list[dict] = []
    pagina = 1
    while True:
        url = (f"{API}?categories={CATEGORIA_EDIA}&per_page=100&page={pagina}"
               f"&_fields=id,link,title,content")
        try:
            datos = json.loads(pide(url).decode("utf-8"))
        except HTTPError as e:
            if e.code == 400:            # se acabaron las páginas
                break
            raise
        if not datos:
            break
        todo.extend(datos)
        log(f"  listados {len(todo)} artículos...")
        pagina += 1
        time.sleep(PAUSA)
        if pagina > 40:
            log("  [aviso] demasiadas páginas, corto el listado")
            break
    return todo


def catalogo(materias: set[str] | None) -> list[dict]:
    """Devuelve [{materia, rea, base, titulo_articulo, curso}] sin repetir."""
    vistos: set[tuple[str, str]] = set()
    encontrados: list[dict] = []
    for art in articulos_edia():
        titulo = re.sub(r"<[^>]+>", "", art.get("title", {}).get("rendered", ""))
        contenido = art.get("content", {}).get("rendered", "")
        curso = extrae_curso(titulo)
        for m in RE_REA.finditer(contenido):
            materia, rea = m.group(1).lower(), m.group(2).lower()
            if materias is not None and materia not in materias:
                continue
            if (materia, rea) in vistos:
                continue
            vistos.add((materia, rea))
            encontrados.append({
                "materia": materia, "rea": rea,
                "base": (f"https://{HOST_REA}/cedec/proyectoedia/"
                         f"{materia}/contenidos/{rea}/"),
                "titulo_articulo": titulo.strip(), "curso": curso,
            })
    encontrados.sort(key=lambda x: (x["materia"], x["rea"]))
    return encontrados


# --- 2. Páginas de cada REA --------------------------------------------------

def paginas_del_rea(base: str) -> tuple[list[str], list[str]]:
    """Rastrea el REA desde su index.html. Devuelve (paginas_html, elps).

    Solo sigue enlaces que cuelgan del propio directorio del REA: la
    navegación lateral de eXeLearning los enlaza todos entre sí, así que con
    una BFS acotada al prefijo se recorre el recurso completo sin salirse a
    otros REA ni a dominios externos."""
    vistos: set[str] = set()
    paginas: list[str] = []
    elps: set[str] = set()
    pendientes = [base + "index.html"]

    while pendientes and len(paginas) < MAX_PAGINAS_POR_REA:
        url = normaliza(pendientes.pop(0))
        if url in vistos:
            continue
        vistos.add(url)
        try:
            html = pide(url).decode("utf-8", errors="replace")
        except Exception as e:
            log(f"    [aviso] no se pudo leer {url}: {e}")
            continue
        paginas.append(url)

        parser = ExtractorEnlaces()
        try:
            parser.feed(html)
        except Exception:
            pass
        for href in parser.enlaces:
            destino = normaliza(urljoin(url, href))
            if not destino.startswith(base):
                continue                      # fuera del REA: ignorar
            bajo = destino.lower()
            if bajo.endswith(".elp"):
                elps.add(destino)
            elif bajo.endswith((".html", ".htm")) and destino not in vistos:
                pendientes.append(destino)
        time.sleep(PAUSA)

    return paginas, sorted(elps)


def guarda(url: str, destino: Path, force: bool) -> tuple[bool, int]:
    """Descarga url a destino. Devuelve (descargado, bytes)."""
    if destino.exists() and destino.stat().st_size > 0 and not force:
        return False, destino.stat().st_size
    if not permitido(url):
        raise RuntimeError("robots.txt lo prohíbe")
    datos = pide(quote(url, safe=":/%?=&"))
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(datos)
    return True, len(datos)


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(
        description="REA de Primaria, ESO y Bachillerato del Proyecto EDIA (CC BY-SA 4.0)")
    ap.add_argument("--listar", action="store_true",
                    help="no descargar, solo listar el catálogo")
    ap.add_argument("--materia", action="append", choices=sorted(MATERIAS),
                    help="limitar a una materia (repetible)")
    ap.add_argument("--solo-ciencias-eso", action="store_true",
                    help="limitar a Ciencias y Matemáticas")
    ap.add_argument("--force", action="store_true",
                    help="re-descargar lo ya existente")
    args = ap.parse_args()

    if args.materia:
        materias: set[str] | None = set(args.materia)
    elif args.solo_ciencias_eso:
        materias = set(MATERIAS_CIENCIAS_ESO)
    else:
        materias = None

    log("Construyendo el catálogo desde la API de cedec.intef.es...")
    reas = catalogo(materias)
    log(f"\n{len(reas)} REA encontrados:")
    por_materia: dict[str, int] = {}
    for r in reas:
        por_materia[r["materia"]] = por_materia.get(r["materia"], 0) + 1
    for mat, n in sorted(por_materia.items()):
        log(f"  {n:3d}  {MATERIAS.get(mat, mat)}")

    if args.listar:
        log("")
        for r in reas:
            curso = f" [{r['curso']}]" if r["curso"] else ""
            log(f"  {r['materia']}/{r['rea']}{curso}")
            log(f"      {r['base']}index.html")
        return 0

    if not reas:
        log("\nNada que descargar. ¿Ha cambiado la estructura de Cedec?")
        return 1

    filas, errores = [], []
    for i, r in enumerate(reas, 1):
        log(f"\n[{i}/{len(reas)}] {MATERIAS.get(r['materia'], r['materia'])} — {r['rea']}")
        carpeta = DESTINO / r["materia"] / r["rea"]
        try:
            paginas, elps = paginas_del_rea(r["base"])
        except Exception as e:
            errores.append((r["base"], str(e)))
            log(f"    ERROR rastreando: {e}")
            continue
        log(f"    {len(paginas)} páginas, {len(elps)} fichero(s) .elp")

        n_nuevos = 0
        for url in paginas + elps:
            nombre = urlsplit(url).path.rsplit("/", 1)[-1] or "index.html"
            destino = carpeta / nombre
            try:
                nuevo, tam = guarda(url, destino, args.force)
                n_nuevos += 1 if nuevo else 0
                filas.append({
                    "ruta_local": str(destino.relative_to(DESTINO)),
                    "url": url, "materia": MATERIAS.get(r["materia"], r["materia"]),
                    "rea": r["rea"], "curso": r["curso"],
                    "tipo": "fuente elp" if nombre.lower().endswith(".elp")
                            else "página publicada",
                    "autoria": AUTOR, "licencia": LICENCIA, "bytes": tam,
                })
            except Exception as e:
                errores.append((url, str(e)))
                log(f"    ERROR {nombre}: {e}")
            time.sleep(PAUSA)
        log(f"    {n_nuevos} nuevos, {len(paginas) + len(elps) - n_nuevos} ya estaban")

    DESTINO.mkdir(parents=True, exist_ok=True)
    with (AQUI / "MANIFIESTO.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ruta_local", "url", "materia", "rea",
                                          "curso", "tipo", "autoria",
                                          "licencia", "bytes"])
        w.writeheader()
        w.writerows(filas)

    mb = sum(x["bytes"] for x in filas) / (1024 * 1024)
    n_elp = sum(1 for x in filas if x["tipo"] == "fuente elp")
    log(f"\n=== Resumen ===")
    log(f"{len(filas)} ficheros ({mb:.1f} MB) de {len(reas)} REA en {DESTINO}")
    log(f"  {len(filas) - n_elp} páginas publicadas + {n_elp} fuentes .elp")
    log(f"Autoría: {AUTOR}")
    log(f"Licencia: {LICENCIA} — {SITIO}")
    if errores:
        log(f"\nErrores: {len(errores)} (relanza para reintentarlos)")
        for u, e in errores[:10]:
            log(f"  - {u}: {e}")
    log(f"\nSiguiente paso: extraer el texto de las páginas para poder "
        f"comprobar el solapamiento:\n"
        f"  python3 extraccion/extraer_html.py fuentes/edia/archivos")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("\nInterrumpido. Relanza para continuar donde ibas.")
        sys.exit(130)
