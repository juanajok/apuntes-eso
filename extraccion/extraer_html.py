#!/usr/bin/env python3
"""
Extrae el texto de paginas HTML a markdown crudo, para las comprobaciones
de scripts/solapamiento.py.

Hermano de extraer.py (que hace lo mismo con PDF). Aqui la fuente son webs
estaticas descargadas, tipicamente los REA de eXeLearning del Proyecto EDIA.

Descarta lo que no es contenido: <script>, <style>, <nav>, <header>,
<footer>, y la barra de navegacion lateral que eXeLearning repite identica en
todas las paginas de un mismo recurso (si no se quitara, solapamiento.py
encontraria coincidencias falsas entre paginas del mismo REA).

Solo biblioteca estandar. Uso:

    python3 extraccion/extraer_html.py fuentes/edia/archivos
    python3 extraccion/extraer_html.py <fichero.html>
"""

from __future__ import annotations

import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CRUDO = RAIZ / "extraccion" / "crudo"

CABECERA = (
    "<!-- MATERIAL INTERMEDIO — no editar, no copiar literalmente.\n"
    "     Generado por extraccion/extraer_html.py desde: {origen}\n"
    "     Sirve solo para que scripts/solapamiento.py pueda comprobar que\n"
    "     los apuntes no reproducen texto de la fuente. -->\n\n"
)

# Etiquetas cuyo contenido nunca es texto útil del recurso. `title` entra
# aquí porque es metadato, no contenido: al ser distinto en cada página
# sobreviviría al filtro de plantilla y ensuciaría el texto extraído.
IGNORAR = {"script", "style", "nav", "header", "footer", "noscript",
           "svg", "form", "button", "select", "textarea", "title", "head"}

BLOQUE = {"p", "div", "section", "article", "main", "br", "tr", "li",
          "table", "blockquote", "figure", "figcaption",
          "h1", "h2", "h3", "h4", "h5", "h6"}

ENCABEZADO = {"h1": "#", "h2": "##", "h3": "###",
              "h4": "####", "h5": "#####", "h6": "######"}


class ExtractorTexto(HTMLParser):
    """Convierte HTML a texto plano con encabezados y listas marcados."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.trozos: list[str] = []
        self._ignorando = 0
        self._encabezado: str | None = None
        self._en_li = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in IGNORAR:
            self._ignorando += 1
            return
        if self._ignorando:
            return
        if tag in ENCABEZADO:
            self.trozos.append("\n\n")
            self._encabezado = ENCABEZADO[tag]
            self.trozos.append(self._encabezado + " ")
        elif tag == "li":
            self.trozos.append("\n- ")
            self._en_li = True
        elif tag in BLOQUE:
            self.trozos.append("\n")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in IGNORAR:
            self._ignorando = max(0, self._ignorando - 1)
            return
        if self._ignorando:
            return
        if tag in ENCABEZADO:
            self._encabezado = None
            self.trozos.append("\n")
        elif tag == "li":
            self._en_li = False
        elif tag in BLOQUE:
            self.trozos.append("\n")

    def handle_data(self, data):
        if self._ignorando:
            return
        texto = re.sub(r"\s+", " ", data)
        if texto.strip():
            self.trozos.append(texto)

    def resultado(self) -> str:
        texto = "".join(self.trozos)
        texto = re.sub(r"[ \t]+", " ", texto)
        texto = re.sub(r" *\n *", "\n", texto)
        texto = re.sub(r"\n{3,}", "\n\n", texto)
        return texto.strip()


def quita_navegacion(paginas: dict[Path, str]) -> dict[Path, str]:
    """Elimina las líneas que se repiten en casi todas las páginas de un mismo
    recurso: son la navegación lateral de eXeLearning, no contenido.

    Se aplica por carpeta (un REA = una carpeta). El umbral es 60% de las
    páginas: por debajo podría ser una frase legítimamente repetida en un par
    de apartados, por encima es plantilla."""
    if len(paginas) < 3:
        return paginas                      # muy pocas para inferir plantilla

    cuenta: dict[str, int] = {}
    for texto in paginas.values():
        for linea in set(l.strip() for l in texto.splitlines() if l.strip()):
            cuenta[linea] = cuenta.get(linea, 0) + 1

    umbral = max(2, int(len(paginas) * 0.6))
    plantilla = {l for l, n in cuenta.items() if n >= umbral}

    limpias: dict[Path, str] = {}
    for ruta, texto in paginas.items():
        filtrado = [l for l in texto.splitlines()
                    if l.strip() not in plantilla]
        limpias[ruta] = re.sub(r"\n{3,}", "\n\n", "\n".join(filtrado)).strip()
    return limpias


def procesa_carpeta(carpeta: Path) -> list[tuple[Path, str]]:
    """Extrae todas las páginas de una carpeta (= un REA) quitando plantilla."""
    ficheros = sorted(p for p in carpeta.glob("*.htm*") if p.is_file())
    if not ficheros:
        return []
    textos: dict[Path, str] = {}
    for f in ficheros:
        parser = ExtractorTexto()
        try:
            parser.feed(f.read_text(encoding="utf-8", errors="replace"))
        except Exception as e:
            print(f"  [aviso] {f.name}: {e}", flush=True)
            continue
        textos[f] = parser.resultado()
    return sorted(quita_navegacion(textos).items())


def nombre_salida(ruta: Path, raiz: Path) -> str:
    """fuentes/edia/archivos/biologia_geologia/celulamania/index.html
       -> biologia_geologia__celulamania.md   (un .md por REA, no por página)"""
    rel = ruta.relative_to(raiz) if raiz in ruta.parents else Path(ruta.name)
    partes = list(rel.parts[:-1]) or [ruta.stem]
    return "__".join(partes) + ".md"


def main() -> int:
    ap = argparse.ArgumentParser(
        description="HTML → markdown crudo para comprobar solapamiento")
    ap.add_argument("ruta", type=Path, help="fichero .html o carpeta")
    ap.add_argument("--salida", type=Path, default=CRUDO,
                    help=f"carpeta de salida (por defecto {CRUDO})")
    args = ap.parse_args()

    origen = args.ruta.resolve()
    if not origen.exists():
        print(f"No existe: {origen}")
        return 1

    args.salida.mkdir(parents=True, exist_ok=True)

    if origen.is_file():
        carpetas = [origen.parent]
        raiz = origen.parent.parent
    else:
        # cada carpeta con .html es un recurso independiente
        carpetas = sorted({p.parent for p in origen.rglob("*.htm*")})
        raiz = origen

    if not carpetas:
        print("No se han encontrado ficheros HTML.")
        return 1

    total_pag = 0
    for carpeta in carpetas:
        paginas = procesa_carpeta(carpeta)
        if not paginas:
            continue
        partes = []
        for ruta, texto in paginas:
            if texto.strip():
                partes.append(f"<!-- {ruta.name} -->\n\n{texto}")
        if not partes:
            continue
        salida = args.salida / nombre_salida(paginas[0][0], raiz)
        salida.write_text(
            CABECERA.format(origen=carpeta) + "\n\n---\n\n".join(partes),
            encoding="utf-8")
        total_pag += len(partes)
        print(f"  + {salida.name}  ({len(partes)} páginas)", flush=True)

    print(f"\n{total_pag} páginas extraídas de {len(carpetas)} recurso(s) "
          f"en {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
