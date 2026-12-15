#!/usr/bin/env python3
"""
Descarga el material de elaboracion propia de FiQuiPedia para ESO.

FiQuiPedia (Enrique Garcia Simon) es un PORTAL DE ENLACES, no un repositorio:
su autor lo dice explicitamente en la pagina de licenciamiento, "en general no
almaceno recursos, sino que los enlazo". Rastrear la web traeria material de
decenas de dominios ajenos con licencias dispares (incluida cc-by-nc-nd, que no
es reutilizable).

Sus materiales propios si estan centralizados, en un repositorio GitLab:
    https://gitlab.com/fiquipedia/drive.fiquipedia

Este script baja de ahi solo lo de elaboracion propia de nivel ESO, que es
CC BY-SA 4.0 y por tanto compatible con este proyecto.

Solo biblioteca estandar. Uso:

    python3 fuentes/fiquipedia/descargar.py --listar    # ver que bajaria
    python3 fuentes/fiquipedia/descargar.py
    python3 fuentes/fiquipedia/descargar.py --todo-eso  # amplia el filtro
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

AQUI = Path(__file__).resolve().parent
DESTINO = AQUI / "archivos"

PROYECTO = "fiquipedia%2Fdrive.fiquipedia"
RAMA = "main"
API = f"https://gitlab.com/api/v4/projects/{PROYECTO}/repository"
RAW = "https://gitlab.com/fiquipedia/drive.fiquipedia/-/raw/{rama}/{ruta}"

AUTOR = "Enrique García Simón"
LICENCIA = "CC BY-SA 4.0"
SITIO = "https://www.fiquipedia.es/"

# Rutas del repositorio que contienen material propio de nivel ESO.
INCLUIR = [
    r"apuntes-elaboracion-propia-[234]-eso",
    r"recursos-fisica-y-quimica-[234]-eso",
    r"ampliacion-fisica-y-quimica-4-eso",
    r"/FQ[234][-_]",                       # convención de nombre: FQ3-Pizarras-...
    r"pruebas-libres-graduado-eso",        # ejercicios propios de nivel ESO
]

# Con --todo-eso se añaden materiales generales que aplican a ESO.
INCLUIR_AMPLIADO = [
    r"/recursos/quimica/(estados-de-oxidacion|recursos-tabla-periodica|"
    r"recursos-estructura-del-atomo|recursos-ajuste-reacciones-quimicas)/",
    r"/recursos/(energia|calor)/",
    r"/recursos/fisica/(cinematica|recursos-dinamica)/",
    r"recursos-apuntes-formulacion",
]

# Nunca: niveles superiores y material de terceros que él aloja.
EXCLUIR = [
    r"oposicion", r"/pau", r"olimpiada", r"bachillerato", r"premios-extraord",
    r"selectividad", r"/2bach", r"universidad",
]

EXT_VALIDAS = {".pdf", ".odt", ".ods", ".odp", ".doc", ".docx", ".zip"}

USER_AGENT = ("Mozilla/5.0 (compatible; apuntes-ciencias-eso/1.0; "
              "uso educativo)")
TIMEOUT = 60
REINTENTOS = 3
PAUSA = 0.3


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
        time.sleep(1.5 * (intento + 1))
    raise ultimo if ultimo else RuntimeError("fallo desconocido")


def arbol() -> list[dict]:
    """Listado recursivo del repositorio, paginado."""
    todo: list[dict] = []
    pagina = 1
    while True:
        url = (f"{API}/tree?recursive=true&per_page=100"
               f"&page={pagina}&ref={RAMA}")
        datos = json.loads(pide(url).decode("utf-8"))
        if not datos:
            break
        todo.extend(datos)
        log(f"  listadas {len(todo)} entradas...")
        pagina += 1
        time.sleep(PAUSA)
        if pagina > 200:                      # tope de seguridad
            log("  [aviso] demasiadas páginas, corto el listado")
            break
    return todo


def interesa(ruta: str, patrones: list[str]) -> bool:
    if Path(ruta).suffix.lower() not in EXT_VALIDAS:
        return False
    bajo = ruta.lower()
    if any(re.search(p, bajo) for p in EXCLUIR):
        return False
    return any(re.search(p, bajo, re.IGNORECASE) for p in patrones)


def ruta_local(ruta_repo: str) -> Path:
    """content/home/recursos/... -> archivos/recursos/..."""
    limpia = re.sub(r"^content/home/", "", ruta_repo)
    return DESTINO / limpia


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Material propio de FiQuiPedia (ESO) desde GitLab")
    ap.add_argument("--listar", action="store_true", help="no descargar, solo listar")
    ap.add_argument("--todo-eso", action="store_true",
                    help="incluir también material general aplicable a ESO")
    ap.add_argument("--force", action="store_true", help="re-descargar lo existente")
    args = ap.parse_args()

    patrones = INCLUIR + (INCLUIR_AMPLIADO if args.todo_eso else [])

    log("Listando el repositorio drive.fiquipedia (puede tardar un minuto)...")
    try:
        entradas = arbol()
    except Exception as e:
        log(f"\nNo se ha podido leer el repositorio: {e}")
        log("Alternativa sin API, con git:\n"
            "  git clone --filter=blob:none --sparse "
            "https://gitlab.com/fiquipedia/drive.fiquipedia.git\n"
            "  cd drive.fiquipedia && git sparse-checkout set "
            "'content/home/recursos/recursos-por-materia-curso'")
        return 1

    ficheros = [e["path"] for e in entradas
                if e.get("type") == "blob" and interesa(e["path"], patrones)]
    ficheros.sort()

    log(f"\n{len(ficheros)} ficheros seleccionados de {len(entradas)} entradas.")
    if not ficheros:
        log("Nada que descargar. ¿Ha cambiado la estructura del repositorio?")
        return 1

    if args.listar:
        for f in ficheros:
            log(f"  {f}")
        return 0

    filas, errores = [], []
    for i, ruta in enumerate(ficheros, 1):
        destino = ruta_local(ruta)
        url = RAW.format(rama=RAMA, ruta=quote(ruta))
        if destino.exists() and destino.stat().st_size > 0 and not args.force:
            filas.append({"ruta_local": str(destino.relative_to(DESTINO)),
                          "url": url, "autor": AUTOR, "licencia": LICENCIA,
                          "bytes": destino.stat().st_size})
            log(f"  [{i}/{len(ficheros)}] . {destino.name}")
            continue
        try:
            datos = pide(url)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(datos)
            filas.append({"ruta_local": str(destino.relative_to(DESTINO)),
                          "url": url, "autor": AUTOR, "licencia": LICENCIA,
                          "bytes": len(datos)})
            log(f"  [{i}/{len(ficheros)}] + {destino.name} "
                f"({len(datos)/1024:.0f} KB)")
        except Exception as e:
            errores.append((ruta, str(e)))
            log(f"  [{i}/{len(ficheros)}] ERROR {ruta}: {e}")
        time.sleep(PAUSA)

    DESTINO.mkdir(parents=True, exist_ok=True)
    with (AQUI / "MANIFIESTO.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ruta_local", "url", "autor",
                                          "licencia", "bytes"])
        w.writeheader()
        w.writerows(filas)

    mb = sum(x["bytes"] for x in filas) / (1024 * 1024)
    log(f"\n=== Resumen ===")
    log(f"{len(filas)} ficheros ({mb:.1f} MB) en {DESTINO}")
    log(f"Autoría: {AUTOR} — {LICENCIA} — {SITIO}")
    if errores:
        log(f"Errores: {len(errores)} (relanza para reintentarlos)")
        for r, e in errores[:10]:
            log(f"  - {r}: {e}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("\nInterrumpido. Relanza para continuar donde ibas.")
        sys.exit(130)
