#!/usr/bin/env python3
"""Añade a colegios/<centro>/reference.docx los DOS estilos que Pandoc da
por sentado que existen en cualquier reference-doc, y que casi ninguna
plantilla de Word normal trae:

- «Table» (estilo de tabla): Pandoc SOLO aplica bordes/color a las tablas
  si el reference.docx trae un estilo de tabla llamado exactamente
  «Table». Si no existe, todas las tablas —incluida la ficha de la
  unidad y el resumen visual de cada apunte— salen con el estilo
  «Normal Table»: sin bordes ni color, como texto suelto.
- «Compact» (estilo de párrafo): Pandoc pone TODOS los párrafos dentro de
  celdas de tabla con el estilo de párrafo «Compact». Si ese estilo no
  existe en el reference.docx, Word suele apañárselas con un párrafo
  normal, pero LibreOffice calcula mal la altura de las filas: la tabla
  sale con las celdas en blanco y el contenido real "se escapa" fuera de
  la tabla, como párrafos sueltos justo debajo — exactamente lo que se
  veía en los .docx generados antes de este arreglo.

Referencia: https://pandoc.org/MANUAL.html#option--reference-doc

Uso:
    python3 scripts/arreglar_estilo_tabla.py sangabriel
    python3 scripts/arreglar_estilo_tabla.py sangabriel --forzar   # sobrescribe si ya existen

Colores del estilo «Table»: se leen de colegios/<centro>/identidad.yml
(colores.borde, colores.fondo_pale, colores.primario); si identidad.yml
no define alguno, se usa un gris neutro. Se guarda una copia de
seguridad reference.docx.bak antes de tocar nada (se sobrescribe cada
vez que se ejecuta el script, no se acumulan copias).
"""
from __future__ import annotations

import re
import shutil
import sys
import zipfile
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("Falta PyYAML. Instálalo con: pip install pyyaml --break-system-packages")

RAIZ = Path(__file__).resolve().parent.parent

COLOR_BORDE_DEFECTO = "999999"
COLOR_FONDO_DEFECTO = "F2F2F2"
COLOR_PRIMARIO_DEFECTO = "333333"

ESTILO_COMPACT_XML = (
    '<w:style w:type="paragraph" w:customStyle="1" w:styleId="Compact">'
    '<w:name w:val="Compact"/><w:basedOn w:val="BodyText"/><w:qFormat/>'
    '<w:pPr><w:spacing w:before="36" w:after="36"/></w:pPr></w:style>'
)


def _sin_almohadilla(valor: str) -> str:
    return valor.lstrip("#").upper()


def cargar_colores(centro: str) -> dict:
    identidad_path = RAIZ / "colegios" / centro / "identidad.yml"
    if not identidad_path.exists():
        sys.exit(f"No existe {identidad_path.relative_to(RAIZ)}.")
    cfg = yaml.safe_load(identidad_path.read_text(encoding="utf-8")) or {}
    colores = cfg.get("colores") or {}
    return {
        "borde": _sin_almohadilla(colores.get("borde", COLOR_BORDE_DEFECTO)),
        "fondo_pale": _sin_almohadilla(colores.get("fondo_pale", COLOR_FONDO_DEFECTO)),
        "primario": _sin_almohadilla(colores.get("primario", COLOR_PRIMARIO_DEFECTO)),
    }


def estilo_table_xml(borde: str, fondo_pale: str, primario: str) -> str:
    return (
        '<w:style w:type="table" w:styleId="Table"><w:name w:val="Table"/>'
        '<w:basedOn w:val="TableNormal"/><w:uiPriority w:val="1"/>'
        '<w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
        '<w:tblPr><w:tblStyleRowBandSize w:val="1"/><w:tblStyleColBandSize w:val="1"/>'
        '<w:tblInd w:w="0" w:type="dxa"/><w:tblBorders>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        '</w:tblBorders><w:tblCellMar><w:top w:w="60" w:type="dxa"/>'
        '<w:left w:w="108" w:type="dxa"/><w:bottom w:w="60" w:type="dxa"/>'
        '<w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr>'
        '<w:tblStylePr w:type="firstRow"><w:pPr><w:spacing w:before="0" w:after="0" '
        f'w:line="240" w:lineRule="auto"/></w:pPr><w:rPr><w:b/><w:bCs/><w:color w:val="{primario}"/></w:rPr>'
        '<w:tblPr/><w:tcPr><w:tcBorders>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{primario}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:insideH w:val="nil"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'</w:tcBorders><w:shd w:val="clear" w:color="auto" w:fill="{fondo_pale}"/></w:tcPr></w:tblStylePr>'
        '<w:tblStylePr w:type="band1Horz"><w:tblPr/><w:tcPr><w:tcBorders>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{borde}"/>'
        f'</w:tcBorders><w:shd w:val="clear" w:color="auto" w:fill="F7FAFA"/></w:tcPr></w:tblStylePr>'
        '<w:tblStylePr w:type="firstCol"><w:rPr><w:b/><w:bCs/></w:rPr></w:tblStylePr>'
        "</w:style>"
    )


def _quitar_estilo(styles_xml: str, style_id: str) -> str:
    return re.sub(
        rf'<w:style [^>]*w:styleId="{style_id}"[^>]*>.*?</w:style>',
        "",
        styles_xml,
        count=1,
        flags=re.S,
    )


def arreglar(centro: str, forzar: bool) -> None:
    ref_path = RAIZ / "colegios" / centro / "reference.docx"
    if not ref_path.exists():
        sys.exit(f"No existe {ref_path.relative_to(RAIZ)}.")

    with zipfile.ZipFile(ref_path) as z:
        nombres = z.namelist()
        if "word/styles.xml" not in nombres:
            sys.exit(f"{ref_path.relative_to(RAIZ)} no tiene word/styles.xml; ¿es un .docx válido?")
        styles_xml = z.read("word/styles.xml").decode("utf-8")
        resto = {n: z.read(n) for n in nombres if n != "word/styles.xml"}

    tiene_table = 'w:styleId="Table"' in styles_xml
    tiene_compact = 'w:styleId="Compact"' in styles_xml

    if tiene_table and tiene_compact and not forzar:
        print(
            f"«{centro}»: reference.docx ya tiene los estilos «Table» y «Compact»; "
            f"no toco nada (usa --forzar para regenerarlos)."
        )
        return

    if tiene_table and forzar:
        styles_xml = _quitar_estilo(styles_xml, "Table")
        tiene_table = False
    if tiene_compact and forzar:
        styles_xml = _quitar_estilo(styles_xml, "Compact")
        tiene_compact = False

    if "</w:styles>" not in styles_xml:
        sys.exit("word/styles.xml no tiene la etiqueta de cierre </w:styles> esperada; abortando.")

    colores = cargar_colores(centro)
    añadidos = []
    if not tiene_table:
        nuevo = estilo_table_xml(colores["borde"], colores["fondo_pale"], colores["primario"])
        styles_xml = styles_xml.replace("</w:styles>", nuevo + "</w:styles>")
        añadidos.append("Table")
    if not tiene_compact:
        styles_xml = styles_xml.replace("</w:styles>", ESTILO_COMPACT_XML + "</w:styles>")
        añadidos.append("Compact")

    copia = ref_path.with_suffix(".docx.bak")
    shutil.copy2(ref_path, copia)

    with zipfile.ZipFile(ref_path, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre, contenido in resto.items():
            z.writestr(nombre, contenido)
        z.writestr("word/styles.xml", styles_xml.encode("utf-8"))

    print(f"«{centro}»: estilos añadidos a {ref_path.relative_to(RAIZ)}: {', '.join(añadidos)}.")
    print(f"Copia de seguridad del original: {copia.relative_to(RAIZ)}")
    if "Table" in añadidos:
        print("Colores usados en «Table»:", colores)


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(
            "Uso: python3 scripts/arreglar_estilo_tabla.py <centro> [--forzar]\n"
            "Ejemplo: python3 scripts/arreglar_estilo_tabla.py sangabriel"
        )
    centro = sys.argv[1]
    forzar = "--forzar" in sys.argv[2:]
    arreglar(centro, forzar)


if __name__ == "__main__":
    main()
