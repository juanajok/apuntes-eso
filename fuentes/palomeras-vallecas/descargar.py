#!/usr/bin/env python3
"""
Descarga a CUARENTENA la página de descargas del blog "Recursos
Palomeras-Vallecas" (Abel Carenas, IES Palomeras-Vallecas).

    https://palomeras-vallecas.blogspot.com/p/descargas.html

ADVERTENCIA — esta fuente es de mayor riesgo que las demás del proyecto.

La página no tiene NINGUNA declaración de licencia (se ha comprobado: no
aparecen las palabras "licencia", "creative commons", "copyright", "©" ni
"derechos" en ningún sitio). Y a diferencia de FiQuiPedia, donde el material
propio del autor está claramente separado de lo que enlaza, aquí la mayor
parte del contenido son bancos de ejercicios ESCANEADOS DE LIBROS DE TEXTO
COMERCIALES, organizados literalmente bajo epígrafes como "Ejercicios de
Anaya", "Ejercicios de Santillana", "Ejercicios SM", "Ejercicios Editex".
También hay un libro de texto completo de la editorial Elzevir, exámenes
oficiales de la Comunidad de Madrid (PAU, Grado Medio, Grado Superior) y
documentos administrativos internos del centro (decreto de convivencia,
partes disciplinarios) que no son "apuntes" en ningún sentido útil para este
proyecto.

Por eso este script:
  - Descarga TODO lo que encuentra en la página (a petición explícita, para
    tener un archivo personal de referencia), pero a cuarentena.
  - Marca CADA archivo como licencia "SIN VERIFICAR" y con un aviso de ALTO
    RIESGO por defecto — no solo los que coinciden con la heurística.
  - Añade una categoría heurística (editorial concreta / prueba oficial /
    documento administrativo / sin clasificar) para priorizar la revisión,
    pero la heurística es una ayuda, no un veredicto.
  - NO añade "palomeras-vallecas" a IDS_APROBADOS en scripts/validar.py: sigue
    sin poder citarse en ningún apunte hasta que TÚ revises cada archivo
    concreto y lo apruebes en fuentes/FUENTES.md. Dado lo que hay aquí, es muy
    probable que la inmensa mayoría de este material no sea aprobable nunca
    (el copyright de un banco de ejercicios de Anaya o Santillana no es del
    profesor que lo cuelga, así que él no puede darte licencia sobre eso).

No rastrea otras páginas del blog (los apuntes de FyQ 2º/3º/4º ESO del propio
blog, que podrían ser de elaboración propia y estar en mejor situación, son
otra página y quedan fuera de este script a propósito).

Solo biblioteca estándar. Uso:

    python3 fuentes/palomeras-vallecas/descargar.py --listar
    python3 fuentes/palomeras-vallecas/descargar.py
    python3 fuentes/palomeras-vallecas/descargar.py --force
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

PAGINA_ORIGEN = "https://palomeras-vallecas.blogspot.com/p/descargas.html"
AUTOR_BLOG = "Abel Carenas (IES Palomeras-Vallecas)"

EXT_ARCHIVO = {".pdf", ".doc", ".docx", ".odt", ".ppt", ".pptx", ".xls", ".xlsx"}

# --- Categorización heurística. Ayuda a priorizar la revisión, no decide. ---

EDITORIALES = [
    "anaya", "santillana", r"\bsm\b", "editex", "oxford", "mcgraw",
    r"vicens\s*vives", "edeb[eé]", "casals", "bru[ñn]o", "teide", "akal",
    "algaida", "elzevir",
]
RE_EDITORIAL = re.compile("|".join(EDITORIALES), re.IGNORECASE)

RE_PRUEBA_OFICIAL = re.compile(
    r"\bpau\b|grado medio|grado superior|selectividad|cient[íi]fico-t[ée]cnica|"
    r"sociolingü[íi]stica", re.IGNORECASE)

RE_ADMINISTRATIVO = re.compile(
    r"decreto|convivencia|modelo parte|acta de reconocimiento|"
    r"hoja de seguimiento|hoja examen|ficha del alumn|autoregistro",
    re.IGNORECASE)

RE_DERECHOS = re.compile(
    r"copyright|todos los derechos|fotocopiable|©|libro.?alumno", re.IGNORECASE)

USER_AGENT = ("Mozilla/5.0 (compatible; apuntes-ciencias-eso-cuarentena/1.0; "
              "material sin verificar, no citable sin revision)")
TIMEOUT = 30
REINTENTOS = 2
PAUSA = 0.4


def log(m: str) -> None:
    print(m, flush=True)


# ---------------------------------------------------------------------------

class ExtractorConContexto(HTMLParser):
    """Extrae enlaces junto con el epígrafe (negrita) más reciente bajo el que
    aparecen, para poder detectar secciones como "Ejercicios de Anaya" aunque
    el propio enlace no lleve el nombre de la editorial en su texto ni en su
    URL. El contexto es el ÚLTIMO texto en negrita visto, no una ventana
    acumulativa: si se usara una ventana de varias frases, el nombre de una
    editorial "se arrastraría" a los enlaces de la sección siguiente, que es
    justo el tipo de error que este script no se puede permitir aquí."""

    ETIQUETAS_CABECERA = {"b", "strong"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.enlaces: list[dict] = []
        self._cabecera = ""
        self._en_cabecera = False
        self._buffer_cabecera: list[str] = []
        self._en_a = False
        self._href = ""
        self._texto_enlace: list[str] = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self.ETIQUETAS_CABECERA:
            self._en_cabecera = True
            self._buffer_cabecera = []
        elif tag == "a":
            d = dict(attrs)
            href = (d.get("href") or "").strip()
            if href and not href.lower().startswith(
                    ("mailto:", "javascript:", "tel:", "#")):
                self._en_a = True
                self._href = href
                self._texto_enlace = []

    def handle_data(self, data):
        if self._en_cabecera:
            self._buffer_cabecera.append(data)
        if self._en_a:
            self._texto_enlace.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self.ETIQUETAS_CABECERA and self._en_cabecera:
            texto = " ".join(self._buffer_cabecera).strip()
            if texto:
                self._cabecera = texto   # reemplaza, no acumula
            self._en_cabecera = False
        elif tag == "a" and self._en_a:
            self.enlaces.append({
                "href": self._href,
                "texto": " ".join(self._texto_enlace).strip(),
                "contexto": self._cabecera,
            })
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


def categoriza(entrada: dict) -> str:
    texto = f"{entrada['contexto']} {entrada['texto']} {entrada['href']}"
    m = RE_EDITORIAL.search(texto)
    if m:
        return f"editorial: {m.group(0).strip()}"
    if RE_PRUEBA_OFICIAL.search(texto):
        return "prueba oficial (administración educativa)"
    if RE_ADMINISTRATIVO.search(texto):
        return "documento administrativo / interno del centro"
    if RE_DERECHOS.search(texto):
        return "aviso explícito de derechos reservados"
    return "sin clasificar"


def ruta_local(url: str, categoria: str) -> Path:
    carpeta = re.sub(r"[^a-z0-9]+", "_", categoria.lower()).strip("_")
    nombre = urlsplit(url).path.rsplit("/", 1)[-1] or "archivo"
    nombre = re.sub(r'[<>:"|?*\x00-\x1f]', "_", nombre)
    return DESTINO / carpeta / nombre


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Descargas de Palomeras-Vallecas — a cuarentena, alto riesgo")
    ap.add_argument("--listar", action="store_true",
                    help="solo catalogar, no descargar")
    ap.add_argument("--force", action="store_true",
                    help="re-descargar lo ya existente")
    args = ap.parse_args()

    log("⚠ Esta fuente es de ALTO RIESGO: mayoritariamente material editorial")
    log("  con copyright (Anaya, Santillana, SM, Editex...), sin licencia")
    log("  declarada. Todo lo que baje este script queda SIN VERIFICAR y no")
    log("  es citable en ningún apunte sin revisión y aprobación manual.\n")

    log(f"Descargando la página: {PAGINA_ORIGEN}")
    try:
        html = pide(PAGINA_ORIGEN).decode("utf-8", errors="replace")
    except Exception as e:
        log(f"No se ha podido acceder a la página: {e}")
        return 1

    parser = ExtractorConContexto()
    try:
        parser.feed(html)
    except Exception:
        pass

    vistos: set[str] = set()
    entradas, omitidos_box = [], []
    for e in parser.enlaces:
        destino = normaliza(urljoin(PAGINA_ORIGEN, e["href"]))
        if destino in vistos:
            continue
        vistos.add(destino)
        if extension(destino) in EXT_ARCHIVO:
            entradas.append({**e, "href": destino})
        elif "box.com" in urlsplit(destino).netloc:
            # Los enlaces de Box.com son páginas de previsualización, no
            # descargas directas: no tienen extensión de archivo en la URL y
            # este script no los sigue. Se listan para revisión manual.
            omitidos_box.append((destino, e["texto"]))

    log(f"\n{len(entradas)} enlaces a archivos encontrados en la página.")
    if omitidos_box:
        log(f"{len(omitidos_box)} enlaces de Box.com NO descargados "
            f"(son páginas de previsualización, no descargas directas):")
        for url, texto in omitidos_box:
            log(f"    {texto!r} -> {url}")
    por_cat: dict[str, int] = {}
    for e in entradas:
        cat = categoriza(e)
        por_cat[cat] = por_cat.get(cat, 0) + 1
    for cat, n in sorted(por_cat.items(), key=lambda x: -x[1]):
        log(f"  {n:4d}  {cat}")

    if args.listar:
        log("\nNada descargado (--listar). Detalle:")
        for e in entradas:
            log(f"  [{categoriza(e)}] {e['texto'][:60]!r} -> {e['href']}")
        return 0

    AQUI.mkdir(parents=True, exist_ok=True)
    filas, errores, bloqueados = [], [], []

    for i, e in enumerate(entradas, 1):
        url = e["href"]
        categoria = categoriza(e)
        destino = ruta_local(url, categoria)

        if destino.exists() and destino.stat().st_size > 0 and not args.force:
            log(f"  [{i}/{len(entradas)}] . {destino.relative_to(DESTINO)}")
        else:
            if not permitido(url):
                bloqueados.append(url)
                log(f"  [{i}/{len(entradas)}] robots.txt lo prohíbe: {url}")
                continue
            try:
                datos = pide(quote(url, safe=":/%?=&"))
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(datos)
                log(f"  [{i}/{len(entradas)}] + {destino.relative_to(DESTINO)} "
                    f"({len(datos)/1024:.0f} KB)  [{categoria}]")
            except Exception as ex:
                errores.append((url, str(ex)))
                log(f"  [{i}/{len(entradas)}] ERROR {url}: {ex}")
                continue
            time.sleep(PAUSA)

        filas.append({
            "ruta_local": str(destino.relative_to(DESTINO)) if destino.exists() else "",
            "url": url, "texto_enlace": e["texto"], "contexto": e["contexto"],
            "pagina_origen": PAGINA_ORIGEN, "autor_blog": AUTOR_BLOG,
            "categoria": categoria, "licencia": "SIN VERIFICAR",
            "aviso": "ALTO RIESGO — fuente sin licencia declarada, revisar "
                     "individualmente antes de cualquier uso",
        })

    with (AQUI / "MANIFIESTO.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ruta_local", "url", "texto_enlace",
                                          "contexto", "pagina_origen",
                                          "autor_blog", "categoria", "licencia",
                                          "aviso"])
        w.writeheader()
        w.writerows(filas)

    log(f"\n=== Resumen ===")
    log(f"{len(filas)} archivos en cuarentena bajo {DESTINO}")
    log(f"TODOS marcados licencia SIN VERIFICAR y aviso de alto riesgo.")
    editoriales = [f for f in filas if f["categoria"].startswith("editorial")]
    if editoriales:
        log(f"\n{len(editoriales)} son material editorial identificado — con "
            f"copyright de terceros, muy probablemente NO aprobables nunca:")
        vistos_ed = {}
        for f in editoriales:
            vistos_ed[f["categoria"]] = vistos_ed.get(f["categoria"], 0) + 1
        for cat, n in sorted(vistos_ed.items(), key=lambda x: -x[1]):
            log(f"    {n:4d}  {cat}")
    if bloqueados:
        log(f"\n{len(bloqueados)} no descargados por robots.txt del sitio de origen.")
    if errores:
        log(f"{len(errores)} errores (relanza para reintentarlos).")
    log(f"\nManifiesto completo: {AQUI / 'MANIFIESTO.csv'}")
    log("Nada de esto está en la lista blanca de scripts/validar.py. Para usar "
        "un archivo concreto: verifica su licencia real y añádelo a mano a "
        "fuentes/FUENTES.md y a IDS_APROBADOS.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("\nInterrumpido. Relanza para continuar donde ibas.")
        sys.exit(130)
