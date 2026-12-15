#!/usr/bin/env python3
"""
Extrae texto de los PDFs de las fuentes para usarlo como material base.

La salida de este script es material INTERMEDIO: se lee, no se edita. El apunte
final lo redacta el LLM siguiendo APUNTES.md, no se copia y pega de aquí.

Requiere pdfminer.six o pdftotext (Poppler).

Uso:
    python3 extraccion/extraer.py <ruta.pdf> [...]
    python3 extraccion/extraer.py fuentes/mareaverde/archivos/mat/LOMLOE/1ESO
"""

from __future__ import annotations

import argparse
import re
import sys
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CRUDO = RAIZ / "extraccion" / "crudo"


def limpia(texto: str) -> str:
    """Quita el ruido tipico de los PDF maquetados en Word."""
    # pies de pagina repetidos de Marea Verde
    texto = re.sub(r"www\.apuntesmareaverde\.org\.es\s*", "", texto)
    texto = re.sub(r"Ilustraciones: Banco de [Ii]m[aá]genes de INTEF\s*", "", texto)
    # lineas que solo son un numero de pagina
    texto = re.sub(r"^\s*\d{1,4}\s*$", "", texto, flags=re.MULTILINE)
    # espacios interiores que mete el PDF al justificar
    texto = re.sub(r"[ \t]{2,}", " ", texto)
    # mas de dos saltos seguidos
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip()


def extrae(pdf: Path) -> Path:
    try:
        from pdfminer.high_level import extract_text
    except ImportError:
        bruto = subprocess.check_output(
            ["pdftotext", "-enc", "UTF-8", str(pdf.resolve()), "-"], encoding="utf-8"
        )
    else:
        bruto = extract_text(str(pdf))

    destino = CRUDO / (pdf.stem + ".md")
    destino.parent.mkdir(parents=True, exist_ok=True)
    texto = limpia(bruto)
    cabecera = (f"<!-- Extraído automáticamente de: {pdf.name}\n"
                f"     MATERIAL INTERMEDIO — no editar, no copiar literalmente.\n"
                f"     Consulta fuentes/FUENTES.md para la licencia y la autoría. -->\n\n")
    destino.write_text(cabecera + texto, encoding="utf-8")
    return destino


def main() -> int:
    ap = argparse.ArgumentParser(description="PDF -> markdown crudo")
    ap.add_argument("rutas", nargs="+", help="PDFs o carpetas con PDFs")
    args = ap.parse_args()

    pdfs: list[Path] = []
    for r in args.rutas:
        p = Path(r)
        pdfs.extend(sorted(p.rglob("*.pdf")) if p.is_dir() else [p])

    if not pdfs:
        print("No se han encontrado PDFs.")
        return 1

    fallos = 0
    for pdf in pdfs:
        try:
            destino = extrae(pdf)
            print(f"  {pdf.name}  ->  {destino.relative_to(RAIZ)}")
        except Exception as e:
            fallos += 1
            print(f"  ERROR con {pdf.name}: {e}")

    print(f"\n{len(pdfs) - fallos}/{len(pdfs)} PDFs procesados en {CRUDO.relative_to(RAIZ)}/")
    return int(fallos > 0)


if __name__ == "__main__":
    sys.exit(main())
