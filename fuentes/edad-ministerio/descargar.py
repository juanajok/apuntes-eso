#!/usr/bin/env python3
"""
Descarga los libros de ED@D del Ministerio de Educacion (via CIDEAD).

    http://recursostic.educacion.es/secundaria/edad/

POR QUE ESTA FUENTE, SI YA TENEMOS descartes-edad
-------------------------------------------------
Son el mismo proyecto, pero NO el mismo catalogo, y esa diferencia es justo
la que hacia falta.

"descartes-edad" baja la version que mantiene la Red Educativa Digital
Descartes en proyectodescartes.org, que cubre Matematicas 1o-4o, Ciencias de
la Naturaleza 1o-2o y Fisica y Quimica 3o-4o. Ahi NO hay Biologia y Geologia
de 3o ni de 4o.

Esta es la publicacion original del Ministerio, que si las tiene:

    Ciencias de la Naturaleza   1o ESO, 2o ESO
    Biologia y Geologia         3o ESO, 4o ESO   <- el hueco del catalogo

Biologia y Geologia de 4o ESO era la unica casilla del proyecto sin ninguna
fuente aprobada: los 15 ficheros que habia venian de cuarentena (material
editorial de Palomeras-Vallecas y BioGeosfera). Con esto queda cubierta con
licencia en regla.

Licencia: CC BY-NC-SA 3.0 Espana, declarada al pie de todas las paginas del
sitio, "Ministerio de Educacion, Cultura y Deporte, 2011". Misma familia
NC-SA que Marea Verde, Descartes y FisQuiWeb.

El material es de 2011 y sigue el curriculo de la LOE, no la LOMLOE. Como
referencia de alcance, secuencia y nivel es perfectamente util —la genetica
mendeliana y la tectonica de placas no han cambiado—, pero NO sirve para
sacar de ahi los criterios de evaluacion: esos salen del Decreto 65/2022.

Cada curso se publica como un ZIP con el libro entero en HTML. El servidor
es antiguo y va lento, asi que el timeout es generoso.

Solo biblioteca estandar. Uso:

    python3 fuentes/edad-ministerio/descargar.py --listar
    python3 fuentes/edad-ministerio/descargar.py
    python3 fuentes/edad-ministerio/descargar.py --curso 4esobiologia
    python3 fuentes/edad-ministerio/descargar.py --force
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
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

AQUI = Path(__file__).resolve().parent
DESTINO = AQUI / "archivos"

BASE = "http://recursostic.educacion.es/secundaria/edad/"

AUTOR = "Ministerio de Educación, Cultura y Deporte (proyecto ED@D, con CIDEAD)"
LICENCIA = "CC BY-NC-SA 3.0 España"
SITIO = "http://recursostic.educacion.es/secundaria/edad/"

# (fichero_zip, materia, curso). Incluye todas las materias de ESO publicadas
# en recursostic.educacion.es/secundaria/edad/. Con --solo-biologia se limita
# al recorte original (CCNN 1º-2º y Biología y Geología 3º-4º ESO).
CURSOS = [
    ("1esobiologia", "Ciencias de la Naturaleza", "1º ESO"),
    ("2esobiologia", "Ciencias de la Naturaleza", "2º ESO"),
    ("3esobiologia", "Biología y Geología", "3º ESO"),
    ("4esobiologia", "Biología y Geología", "4º ESO"),
    ("1esomatematicas", "Matemáticas", "1º ESO"),
    ("2esomatematicas", "Matemáticas", "2º ESO"),
    ("3esomatematicas", "Matemáticas", "3º ESO"),
    ("4esomatematicasA", "Matemáticas A", "4º ESO"),
    ("4esomatematicasB", "Matemáticas B", "4º ESO"),
    ("3esofisicaquimica", "Física y Química", "3º ESO"),
    ("4esofisicaquimica", "Física y Química", "4º ESO"),
    ("2esolengualiteratura", "Lengua Castellana y Literatura", "2º ESO"),
    ("3esolengualiteratura", "Lengua Castellana y Literatura", "3º ESO"),
    ("4esolengualiteratura", "Lengua Castellana y Literatura", "4º ESO"),
    ("3esohistoria", "Geografía e Historia", "3º ESO"),
    ("4esohistoria", "Geografía e Historia", "4º ESO"),
    ("3esoingles", "Inglés", "3º ESO"),
    ("4esoingles", "Inglés", "4º ESO"),
    ("4esoetica", "Ética / Valores", "4º ESO"),
    ("4esotecnologia", "Tecnología", "4º ESO"),
]

USER_AGENT = ("Mozilla/5.0 (compatible; apuntes-ciencias-eso/1.0; "
              "uso educativo)")
TIMEOUT = 180          # el servidor es lento y los ZIP son grandes
REINTENTOS = 2
PAUSA = 1.0


def log(m: str) -> None:
    print(m, flush=True)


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
        time.sleep(3.0 * (intento + 1))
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
            rp.parse(pide(rp.url).decode("utf-8", errors="replace").splitlines())
        except Exception:
            rp.allow_all = True
        _robots_cache[origen] = rp
    try:
        return rp.can_fetch(USER_AGENT, url)
    except Exception:
        return True


def descomprime(datos: bytes, carpeta: Path) -> int:
    """Descomprime el ZIP en carpeta. Devuelve nº de ficheros escritos.

    Ignora rutas absolutas o con '..': la fuente es de fiar, pero un
    descompresor que no lo compruebe es un error latente gratuito."""
    n = 0
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        raiz = carpeta.resolve()
        for info in z.infolist():
            if info.is_dir():
                continue
            destino = (carpeta / info.filename).resolve()
            if not str(destino).startswith(str(raiz)):
                log(f"      [aviso] ruta sospechosa ignorada: {info.filename}")
                continue
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(z.read(info))
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Libros ED@D del Ministerio (CC BY-NC-SA 3.0 España)")
    ap.add_argument("--listar", action="store_true",
                    help="no descargar, solo listar")
    ap.add_argument("--curso", action="append",
                    choices=[c[0] for c in CURSOS],
                    help="limitar a un curso (repetible)")
    ap.add_argument("--solo-biologia", action="store_true",
                    help="limitar a Ciencias Naturales / Biología y Geología")
    ap.add_argument("--force", action="store_true",
                    help="re-descargar lo ya existente")
    args = ap.parse_args()

    cursos = [c for c in CURSOS if not args.curso or c[0] in args.curso]
    if args.solo_biologia:
        cursos = [c for c in cursos if c[0].endswith("biologia")]

    log("Libros ED@D del Ministerio de Educación (proyecto con CIDEAD).")
    log(f"Licencia: {LICENCIA}\n")
    for slug, materia, curso in cursos:
        log(f"  {materia} — {curso}")
        log(f"      {BASE}{slug}.zip")

    if args.listar:
        log("\nNada descargado (--listar).")
        log("\nOJO: material de 2011, currículo LOE. Sirve como referencia de")
        log("alcance, secuencia y nivel, pero los criterios de evaluación hay")
        log("que sacarlos del Decreto 65/2022, no de aquí.")
        return 0

    filas, errores = [], []
    for i, (slug, materia, curso) in enumerate(cursos, 1):
        url = f"{BASE}{slug}.zip"
        carpeta = DESTINO / slug
        log(f"\n[{i}/{len(cursos)}] {materia} — {curso}")

        if carpeta.exists() and any(carpeta.rglob("*")) and not args.force:
            n = sum(1 for p in carpeta.rglob("*") if p.is_file())
            tam = sum(p.stat().st_size for p in carpeta.rglob("*") if p.is_file())
            log(f"    . ya estaba ({n} ficheros)")
        else:
            if not permitido(url):
                errores.append((url, "robots.txt lo prohíbe"))
                log("    robots.txt lo prohíbe")
                continue
            try:
                log("    descargando ZIP (el servidor es lento, paciencia)...")
                datos = pide(url)
                log(f"    {len(datos)/1024/1024:.1f} MB, descomprimiendo...")
                n = descomprime(datos, carpeta)
                tam = sum(p.stat().st_size for p in carpeta.rglob("*") if p.is_file())
                log(f"    + {n} ficheros, {tam/1024/1024:.1f} MB")
            except Exception as e:
                errores.append((url, str(e)))
                log(f"    ERROR: {e}")
                continue
            time.sleep(PAUSA)

        filas.append({
            "ruta_local": slug, "url": url, "materia": materia,
            "curso": curso, "autoria": AUTOR, "licencia": LICENCIA,
            "curriculo": "LOE (2011) — no LOMLOE",
            "ficheros": n, "bytes": tam,
        })

    DESTINO.mkdir(parents=True, exist_ok=True)
    with (AQUI / "MANIFIESTO.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ruta_local", "url", "materia",
                                          "curso", "autoria", "licencia",
                                          "curriculo", "ficheros", "bytes"])
        w.writeheader()
        w.writerows(filas)

    mb = sum(x["bytes"] for x in filas) / 1024 / 1024
    log(f"\n=== Resumen ===")
    log(f"{len(filas)} libros ({mb:.1f} MB) en {DESTINO}")
    for fila in filas:
        log(f"  {fila['materia']} {fila['curso']}: {fila['ficheros']} ficheros")
    log(f"Autoría: {AUTOR}")
    log(f"Licencia: {LICENCIA} — {SITIO}")
    log("\nCurrículo LOE (2011), no LOMLOE: úsalo como referencia de alcance,")
    log("secuencia y nivel; los criterios de evaluación, del Decreto 65/2022.")
    if errores:
        log(f"\nErrores: {len(errores)} (relanza para reintentarlos)")
        for u, e in errores:
            log(f"  - {u}: {e}")
    log(f"\nSiguiente paso:\n"
        f"  python3 extraccion/extraer_html.py fuentes/edad-ministerio/archivos")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("\nInterrumpido. Relanza para continuar donde ibas.")
        sys.exit(130)
