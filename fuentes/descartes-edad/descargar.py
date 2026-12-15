#!/usr/bin/env python3
"""
Descarga las unidades didacticas de ESO del proyecto ED@D (RED Descartes).

    https://proyectodescartes.org/EDAD/

Educacion Digital con Descartes es una obra derivada del proyecto ED@D del
Ministerio de Educacion, mantenida por la Red Educativa Digital Descartes.
Licencia CC BY-NC-SA 4.0, declarada al pie de cada pagina de curso: la misma
que Marea Verde, asi que son compatibles entre si en modo derivado, pero
NO con las fuentes CC BY-SA (Cedec/EDIA, FiQuiPedia, FisiQuimicamente).
En modo original, que es el flujo normal del proyecto, esto da igual.

Cobertura ESO (solo castellano; la web tiene ademas catalan, gallego y
valenciano, que quedan fuera):

    Matematicas             1o, 2o, 3o (academicas y aplicadas),
                            4o (academicas y aplicadas)
    Ciencias de la Naturaleza  1o, 2o
    Fisica y Quimica        3o, 4o

Cada unidad es una web interactiva (DescartesJS) que se descarga en ZIP
generado al vuelo por descargar.php. El script:

    1. Lee la pagina indice de cada curso.
    2. Extrae los enlaces descargar.php?nombre=<unidad>.zip
    3. Baja el ZIP y lo descomprime en archivos/<materia>/<unidad>/

Se descomprime porque el ZIP por si solo no le sirve al pipeline: lo que
necesita extraccion/extraer_html.py son las paginas HTML de dentro.

Solo biblioteca estandar. Uso:

    python3 fuentes/descartes-edad/descargar.py --listar
    python3 fuentes/descartes-edad/descargar.py
    python3 fuentes/descartes-edad/descargar.py --materia matematicas
    python3 fuentes/descartes-edad/descargar.py --conservar-zip
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import time
import urllib.robotparser as robotparser
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qs
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

AQUI = Path(__file__).resolve().parent
DESTINO = AQUI / "archivos"

BASE = "https://proyectodescartes.org/EDAD/"
AUTOR = "RED Descartes (obra derivada del proyecto ED@D del Ministerio de Educación)"
LICENCIA = "CC BY-NC-SA 4.0"
SITIO = "https://proyectodescartes.org/EDAD/"

# (pagina_indice, materia, curso, variante)
CURSOS = [
    ("mat_1eso_cast-LOMCE.htm", "matematicas", "1º ESO", ""),
    ("mat_2eso_cast-LOMCE.htm", "matematicas", "2º ESO", ""),
    ("mat_3eso_cast_acad.htm", "matematicas", "3º ESO", "académicas"),
    ("mat_3eso_cast_apli.htm", "matematicas", "3º ESO", "aplicadas"),
    ("mat_4eso_cast_acad.htm", "matematicas", "4º ESO", "académicas"),
    ("mat_4eso_cast_apli.htm", "matematicas", "4º ESO", "aplicadas"),
    ("ciencias_1eso.htm", "ciencias_naturaleza", "1º ESO", ""),
    ("ciencias_2eso.htm", "ciencias_naturaleza", "2º ESO", ""),
    ("fyq_3eso.htm", "fisica_quimica", "3º ESO", ""),
    ("fyq_4eso.htm", "fisica_quimica", "4º ESO", ""),
]

MATERIAS = {
    "matematicas": "Matemáticas",
    "ciencias_naturaleza": "Ciencias de la Naturaleza",
    "fisica_quimica": "Física y Química",
}

USER_AGENT = ("Mozilla/5.0 (compatible; apuntes-ciencias-eso/1.0; "
              "uso educativo)")
TIMEOUT = 120          # el ZIP se genera al vuelo, puede tardar
REINTENTOS = 2
PAUSA = 0.5


def log(m: str) -> None:
    print(m, flush=True)


# ---------------------------------------------------------------------------

class ExtractorUnidades(HTMLParser):
    """Recoge (url_zip, titulo) de una página índice de curso.

    En la tabla, el enlace al ZIP y el enlace al título de la unidad son
    distintos <a> de la misma fila. Se emparejan por el nombre de la unidad,
    que aparece en ambas URLs, en vez de por posición en el HTML: así el
    emparejado no se rompe si cambia el maquetado de la tabla."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.zips: dict[str, str] = {}      # unidad -> url del zip
        self.titulos: dict[str, str] = {}   # unidad -> título legible
        self._en_a = False
        self._href = ""
        self._texto: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        href = (dict(attrs).get("href") or "").strip()
        if not href:
            return
        self._en_a = True
        self._href = href
        self._texto = []

        if "descargar.php" in href:
            q = parse_qs(urlsplit(href).query)
            nombre = (q.get("nombre") or [""])[0]
            unidad = re.sub(r"\.zip$", "", nombre, flags=re.IGNORECASE)
            if unidad:
                # Las páginas índice cuelgan de BASE, así que los href
                # relativos ("materiales_didacticos/descargar.php?...")
                # resuelven contra BASE, no contra materiales_didacticos/.
                self.zips[unidad] = urljoin(BASE, href)

    def handle_data(self, data):
        if self._en_a:
            self._texto.append(data)

    def handle_endtag(self, tag):
        if tag.lower() != "a" or not self._en_a:
            return
        texto = " ".join(self._texto).strip()
        m = re.search(r"materiales_didacticos/([^/]+)/index\.htm", self._href)
        if m and texto:
            self.titulos.setdefault(m.group(1), texto)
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
        time.sleep(2.0 * (intento + 1))
    raise ultimo if ultimo else RuntimeError("fallo desconocido")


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


def catalogo(cursos: list[tuple]) -> list[dict]:
    """[{materia, curso, variante, unidad, titulo, url_zip}] de todos los cursos."""
    encontrados: list[dict] = []
    for pagina, materia, curso, variante in cursos:
        url = BASE + pagina
        try:
            html = pide(url).decode("utf-8", errors="replace")
        except Exception as e:
            log(f"  [aviso] no se pudo leer {pagina}: {e}")
            continue
        parser = ExtractorUnidades()
        try:
            parser.feed(html)
        except Exception:
            pass
        etiqueta = f"{MATERIAS[materia]} {curso}" + (f" ({variante})" if variante else "")
        log(f"  {len(parser.zips):3d} unidades — {etiqueta}")
        for unidad, url_zip in sorted(parser.zips.items()):
            encontrados.append({
                "materia": materia, "curso": curso, "variante": variante,
                "unidad": unidad,
                "titulo": parser.titulos.get(unidad, unidad),
                "url_zip": url_zip, "pagina_indice": url,
            })
        time.sleep(PAUSA)
    return encontrados


def descomprime(datos: bytes, carpeta: Path) -> int:
    """Descomprime el ZIP en carpeta. Devuelve nº de ficheros escritos.

    Ignora rutas absolutas o con '..' (zip slip): el contenido viene de una
    fuente conocida, pero un descompresor que no lo compruebe es un error
    latente que no cuesta nada evitar."""
    n = 0
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            destino = (carpeta / info.filename).resolve()
            if not str(destino).startswith(str(carpeta.resolve())):
                log(f"      [aviso] ruta sospechosa ignorada: {info.filename}")
                continue
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(z.read(info))
            n += 1
    return n


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Unidades ESO de Descartes ED@D (CC BY-NC-SA 4.0)")
    ap.add_argument("--listar", action="store_true",
                    help="no descargar, solo listar el catálogo")
    ap.add_argument("--materia", action="append", choices=sorted(MATERIAS),
                    help="limitar a una materia (repetible)")
    ap.add_argument("--conservar-zip", action="store_true",
                    help="guardar también el .zip además de descomprimirlo")
    ap.add_argument("--force", action="store_true",
                    help="re-descargar lo ya existente")
    args = ap.parse_args()

    materias = set(args.materia) if args.materia else set(MATERIAS)
    cursos = [c for c in CURSOS if c[1] in materias]

    log("Leyendo las páginas índice de cada curso...")
    unidades = catalogo(cursos)
    log(f"\n{len(unidades)} unidades didácticas en total.")

    if args.listar:
        log("")
        for u in unidades:
            var = f" ({u['variante']})" if u["variante"] else ""
            log(f"  [{MATERIAS[u['materia']]} {u['curso']}{var}] {u['titulo']}")
            log(f"      {u['unidad']}")
        return 0

    if not unidades:
        log("Nada que descargar. ¿Ha cambiado la estructura de la web?")
        return 1

    filas, errores = [], []
    for i, u in enumerate(unidades, 1):
        carpeta = DESTINO / u["materia"] / u["unidad"]
        etiqueta = f"{MATERIAS[u['materia']]} {u['curso']} — {u['titulo']}"

        if carpeta.exists() and any(carpeta.rglob("*")) and not args.force:
            log(f"  [{i}/{len(unidades)}] . {u['unidad']}")
            n_ficheros = sum(1 for _ in carpeta.rglob("*") if _.is_file())
            tam = sum(f.stat().st_size for f in carpeta.rglob("*") if f.is_file())
        else:
            if not permitido(u["url_zip"]):
                errores.append((u["url_zip"], "robots.txt lo prohíbe"))
                log(f"  [{i}/{len(unidades)}] robots.txt lo prohíbe")
                continue
            try:
                log(f"  [{i}/{len(unidades)}] + {u['unidad']} (generando ZIP...)")
                datos = pide(u["url_zip"])
                if args.conservar_zip:
                    zpath = DESTINO / u["materia"] / f"{u['unidad']}.zip"
                    zpath.parent.mkdir(parents=True, exist_ok=True)
                    zpath.write_bytes(datos)
                n_ficheros = descomprime(datos, carpeta)
                tam = sum(f.stat().st_size for f in carpeta.rglob("*") if f.is_file())
                log(f"      {n_ficheros} ficheros, {tam/1024/1024:.1f} MB")
            except Exception as e:
                errores.append((u["url_zip"], str(e)))
                log(f"      ERROR: {e}")
                continue
            time.sleep(PAUSA)

        filas.append({
            "ruta_local": str(carpeta.relative_to(DESTINO)),
            "unidad": u["unidad"], "titulo": u["titulo"],
            "materia": MATERIAS[u["materia"]], "curso": u["curso"],
            "variante": u["variante"], "url_zip": u["url_zip"],
            "pagina_indice": u["pagina_indice"],
            "autoria": AUTOR, "licencia": LICENCIA,
            "ficheros": n_ficheros, "bytes": tam,
        })

    DESTINO.mkdir(parents=True, exist_ok=True)
    with (AQUI / "MANIFIESTO.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[
            "ruta_local", "unidad", "titulo", "materia", "curso", "variante",
            "url_zip", "pagina_indice", "autoria", "licencia", "ficheros",
            "bytes"])
        w.writeheader()
        w.writerows(filas)

    mb = sum(x["bytes"] for x in filas) / (1024 * 1024)
    log(f"\n=== Resumen ===")
    log(f"{len(filas)} unidades ({mb:.1f} MB) en {DESTINO}")
    for mat in sorted(materias):
        n = sum(1 for x in filas if x["materia"] == MATERIAS[mat])
        if n:
            log(f"  {n:3d}  {MATERIAS[mat]}")
    log(f"Autoría: {AUTOR}")
    log(f"Licencia: {LICENCIA} — {SITIO}")
    log("\nOJO con la licencia: NC-SA, la misma que Marea Verde. Compatible")
    log("con ella en modo derivado, pero NO con las fuentes CC BY-SA")
    log("(Cedec/EDIA, FiQuiPedia, FisiQuímicamente). En modo original, que")
    log("es el flujo normal del proyecto, esto no supone ningún problema.")
    if errores:
        log(f"\nErrores: {len(errores)} (relanza para reintentarlos)")
        for u, e in errores[:10]:
            log(f"  - {u}: {e}")
    log(f"\nSiguiente paso: extraer el texto para comprobar solapamiento:\n"
        f"  python3 extraccion/extraer_html.py fuentes/descartes-edad/archivos")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("\nInterrumpido. Relanza para continuar donde ibas.")
        sys.exit(130)
