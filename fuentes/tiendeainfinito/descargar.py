#!/usr/bin/env python3
"""
Descarga los apuntes de "Proyecto Tiende a infinito" (Manuel Del Reino
Iniesta).

    https://tiendeainfinito.com/

Apuntes de Matematicas, Fisica y Quimica para ESO y Bachillerato, con un
formato muy cuidado: teoria resumida, ejemplos resueltos paso a paso y
ejercicios clasificados por dificultad, con soluciones.

LICENCIA: CC BY-NC-ND 4.0 -- ATENCION A LA CLAUSULA "ND".

    https://creativecommons.org/licenses/by-nc-nd/4.0/

El "SinDerivadas" prohibe publicar obras derivadas de este material. El autor
lo dice en sus propias palabras: "Imprime, fotocopia, lo que necesites, pero
conserva mi nombre". Es decir: permite redistribuir el PDF tal cual, no
adaptarlo.

Por eso el id "tiendeainfinito" NO esta en IDS_APROBADOS de
scripts/validar.py -- igual que "fisiquimicamente-frikiexamenes", y por la
misma razon:

  - En modo original es citable sin problema como fuente consultada. Ahi la
    licencia da igual, porque no se reproduce nada de su texto: se lee para
    entender alcance, secuencia y nivel, y el apunte se escribe desde cero.
  - En modo derivado el validador falla, y debe fallar siempre. No es una
    cuarentena pendiente de revisar: la clausula ND lo prohibe de forma
    permanente, no hay aprobacion posible que lo desbloquee.

Detalle tecnico: la web es WordPress.com y los PDF cuelgan de
wp-content/uploads/. Las paginas de materia usan modales, asi que los
enlaces reales estan en el propio HTML aunque no se vean hasta pulsar. Hay
ademas enlaces marcadores de posicion ("CAMBIAR-URL-TEORIA", "Todavia en
revision") de temas que el autor aun no ha publicado: se ignoran.

Solo biblioteca estandar. Uso:

    python3 fuentes/tiendeainfinito/descargar.py --listar
    python3 fuentes/tiendeainfinito/descargar.py
    python3 fuentes/tiendeainfinito/descargar.py --force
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

DOMINIO = "tiendeainfinito.com"
AUTOR = "Manuel Del Reino Iniesta"
LICENCIA = "CC BY-NC-ND 4.0"
SITIO = "https://tiendeainfinito.com/"
AVISO = ("SinDerivadas: solo consulta en modo original, nunca modo derivado "
         "ni adaptación de su texto")

# (url, materia)
SEMILLAS = [
    ("https://tiendeainfinito.com/mates/", "Matemáticas"),
    ("https://tiendeainfinito.com/fisica/", "Física"),
    ("https://tiendeainfinito.com/quimica/", "Química"),
]

# Enlaces marcadores de posición de temas aún sin publicar.
RE_PLACEHOLDER = re.compile(r"CAMBIAR-(URL|TITULO)", re.IGNORECASE)

# El curso no está en la URL del PDF, pero sí en el encabezado de sección
# de la página ("Contenidos generales de ESO:", "1º de Bachillerato:"...).
RE_NIVEL = re.compile(
    r"(contenidos generales de eso|\dº?\s*(?:de\s+)?(?:eso|bachillerato))",
    re.IGNORECASE)

USER_AGENT = ("Mozilla/5.0 (compatible; apuntes-ciencias-eso/1.0; "
              "uso educativo)")
TIMEOUT = 30
REINTENTOS = 2
PAUSA = 0.4


def log(m: str) -> None:
    print(m, flush=True)


# ---------------------------------------------------------------------------

class ExtractorConNivel(HTMLParser):
    """Extrae, EN ORDEN, los enlaces de la página junto con su tema.

    El nivel no se resuelve aquí: ver asigna_niveles(). El motivo es que la
    página no sirve para deducirlo por encabezado. Los recuadros de cada tema
    llevan un ancla (#modal-densidad) y el enlace real al PDF vive en un
    modal al FINAL del documento, después del último <h2> de nivel. Si se
    tomara "el último encabezado visto", como haría lo obvio, los PDF de
    todos los niveles acabarían etiquetados con el último — que es
    exactamente lo que pasaba: los 65 salían como "2º Bach"."""

    ENCABEZADOS = {"h1", "h2", "h3", "h4"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.enlaces: list[dict] = []
        self._tema = ""
        self._en_h = False
        self._buf_h: list[str] = []
        self._en_a = False
        self._href = ""
        self._texto: list[str] = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self.ENCABEZADOS:
            self._en_h = True
            self._buf_h = []
        elif tag == "a":
            href = (dict(attrs).get("href") or "").strip()
            if href and not href.lower().startswith(
                    ("mailto:", "javascript:", "tel:")):
                self._en_a = True
                self._href = href
                self._texto = []

    def handle_data(self, data):
        if self._en_h:
            self._buf_h.append(data)
        if self._en_a:
            self._texto.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self.ENCABEZADOS and self._en_h:
            texto = " ".join(self._buf_h).strip()
            if texto and not RE_NIVEL.search(texto):
                self._tema = texto           # p. ej. "Densidad"
            self._en_h = False
        elif tag == "a" and self._en_a:
            self.enlaces.append({
                "href": self._href,
                "texto": " ".join(self._texto).strip(),
                "tema": self._tema,
            })
            self._en_a = False


# Cada modal se cierra con un enlace "Cerrar" que apunta al bloque de nivel
# del que salió: #esofisica, #1bachfisica, #2bachquimica... Ese ancla es la
# única marca de nivel fiable de la página, porque el nombre del fichero no
# lo lleva en la mayoría de los casos (41 de 65 no dicen nada).
RE_ANCLA_NIVEL = re.compile(r"#(eso|1bach|2bach)[a-z]*$", re.IGNORECASE)

NIVEL_DE_ANCLA = {"eso": "ESO", "1bach": "1º Bach", "2bach": "2º Bach"}


def asigna_niveles(enlaces: list[dict]) -> None:
    """Rellena 'nivel' en cada enlace mirando hacia delante.

    El PDF aparece dentro del modal y el "Cerrar" que revela su nivel viene
    justo después, así que se resuelve con una pasada de derecha a izquierda:
    se recuerda el último ancla de nivel visto y se aplica a lo anterior."""
    nivel = "sin-nivel"
    for e in reversed(enlaces):
        m = RE_ANCLA_NIVEL.search(e["href"])
        if m:
            nivel = NIVEL_DE_ANCLA[m.group(1).lower()]
        e["nivel"] = nivel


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
            rp.parse(pide(rp.url).decode("utf-8", errors="replace").splitlines())
        except Exception:
            rp.allow_all = True
        _robots_cache[origen] = rp
    try:
        return rp.can_fetch(USER_AGENT, url)
    except Exception:
        return True


def es_pdf_propio(url: str) -> bool:
    p = urlsplit(url)
    if p.netloc and DOMINIO not in p.netloc:
        return False                       # geogebra y demás: fuera
    if RE_PLACEHOLDER.search(url):
        return False                       # tema aún sin publicar
    return p.path.lower().endswith(".pdf")


def _normaliza_nivel_texto(nivel: str) -> str:
    """Solo por si algún día vuelve a hacer falta leer el nivel de un titular.
    El camino normal es asigna_niveles(), que usa las anclas de los modales."""
    n = nivel.strip().rstrip(":").strip()
    if re.search(r"contenidos generales", n, re.IGNORECASE):
        return "ESO"
    m = re.search(r"(\d)\s*º?\s*(?:de\s+)?(eso|bachillerato)", n, re.IGNORECASE)
    if m:
        etapa = "ESO" if m.group(2).lower() == "eso" else "Bach"
        return f"{m.group(1)}º {etapa}"
    return n or "sin-nivel"


def catalogo(solo_eso: bool = True) -> list[dict]:
    vistos: set[str] = set()
    encontrados: list[dict] = []
    descartados = 0
    fuera_nivel = 0
    for url_pagina, materia in SEMILLAS:
        try:
            html = pide(url_pagina).decode("utf-8", errors="replace")
        except Exception as e:
            log(f"  [aviso] no se pudo leer {url_pagina}: {e}")
            continue
        parser = ExtractorConNivel()
        try:
            parser.feed(html)
        except Exception:
            pass
        asigna_niveles(parser.enlaces)

        n = 0
        for e in parser.enlaces:
            destino = normaliza(urljoin(url_pagina, e["href"]))
            if RE_PLACEHOLDER.search(destino):
                descartados += 1
                continue
            if not es_pdf_propio(destino) or destino in vistos:
                continue
            vistos.add(destino)
            nivel = e.get("nivel", "sin-nivel")
            if solo_eso and nivel != "ESO":
                fuera_nivel += 1
                continue
            encontrados.append({
                "url": destino, "materia": materia, "nivel": nivel,
                "tema": e["tema"], "tipo": e["texto"],
                "pagina_origen": url_pagina,
            })
            n += 1
        log(f"  {n:3d} PDF — {materia}")
        time.sleep(PAUSA)

    if descartados:
        log(f"\n  ({descartados} enlaces ignorados: temas que el autor marca "
            f"como «todavía en revisión»)")
    if fuera_nivel:
        log(f"  ({fuera_nivel} PDF de Bachillerato omitidos; usa "
            f"--bachillerato si los quieres)")
    return encontrados


def sin_acentos(texto: str) -> str:
    """'Física' -> 'fisica'. Translitera en vez de borrar: si se limpiara sin
    más, 'Física' quedaría en 'f-sica' y las carpetas serían ilegibles."""
    import unicodedata
    nfkd = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def ruta_local(e: dict) -> Path:
    materia = re.sub(r"[^a-z0-9]+", "-", sin_acentos(e["materia"]).lower()).strip("-")
    nivel = re.sub(r"[^a-z0-9]+", "-",
                   sin_acentos(e["nivel"]).lower().replace("º", "")).strip("-")
    nombre = urlsplit(e["url"]).path.rsplit("/", 1)[-1]
    nombre = re.sub(r'[<>:"|?*\x00-\x1f]', "_", nombre)
    return DESTINO / materia / nivel / nombre


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Apuntes de Tiende a infinito (CC BY-NC-ND 4.0)")
    ap.add_argument("--listar", action="store_true",
                    help="no descargar, solo listar")
    ap.add_argument("--bachillerato", action="store_true",
                    help="incluir también 1º y 2º de Bachillerato "
                         "(por defecto solo ESO)")
    ap.add_argument("--force", action="store_true",
                    help="re-descargar lo ya existente")
    args = ap.parse_args()

    log("⚠ Licencia CC BY-NC-ND 4.0: la cláusula «SinDerivadas» prohíbe")
    log("  publicar adaptaciones de este material. Es citable en modo")
    log("  original (consulta, sin reproducir su texto) pero NUNCA en modo")
    log("  derivado, y por eso no entra en IDS_APROBADOS.\n")

    log("Leyendo las páginas de materia...")
    docs = catalogo(solo_eso=not args.bachillerato)
    log(f"\n{len(docs)} PDF en total.")

    if args.listar:
        log("")
        for d in docs:
            log(f"  [{d['materia']} · {d['nivel']}] {d['tema']} — {d['tipo']}")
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
                log(f"  [{i}/{len(docs)}] ERROR: {e}")
                continue
            time.sleep(PAUSA)

        filas.append({
            "ruta_local": str(destino.relative_to(DESTINO)),
            "url": d["url"], "materia": d["materia"], "nivel": d["nivel"],
            "tema": d["tema"], "tipo": d["tipo"],
            "pagina_origen": d["pagina_origen"],
            "autoria": AUTOR, "licencia": LICENCIA, "aviso": AVISO,
            "bytes": tam,
        })

    DESTINO.mkdir(parents=True, exist_ok=True)
    with (AQUI / "MANIFIESTO.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ruta_local", "url", "materia",
                                          "nivel", "tema", "tipo",
                                          "pagina_origen", "autoria",
                                          "licencia", "aviso", "bytes"])
        w.writeheader()
        w.writerows(filas)

    mb = sum(x["bytes"] for x in filas) / (1024 * 1024)
    log(f"\n=== Resumen ===")
    log(f"{len(filas)} PDF ({mb:.1f} MB) en {DESTINO}")
    for _, materia in SEMILLAS:
        n = sum(1 for x in filas if x["materia"] == materia)
        if n:
            log(f"  {n:3d}  {materia}")
    log(f"Autoría: {AUTOR}")
    log(f"Licencia: {LICENCIA} — {SITIO}")
    log("\nRecuerda: solo consulta en modo original. El validador bloquea")
    log("esta fuente en modo derivado de forma permanente, a propósito.")
    if errores:
        log(f"\nErrores: {len(errores)} (relanza para reintentarlos)")
        for u, e in errores[:10]:
            log(f"  - {u}: {e}")
    log(f"\nSiguiente paso:\n"
        f"  python3 extraccion/extraer.py fuentes/tiendeainfinito/archivos")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("\nInterrumpido. Relanza para continuar donde ibas.")
        sys.exit(130)
