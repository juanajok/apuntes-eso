#!/usr/bin/env python3
"""
Propone un borrador de trazabilidad objetivo -> apartado -> criterio para
cada apunte, cruzando tres cosas que YA existen en el front matter y el
cuerpo:

  1. Los `objetivos` (verbo + qué).
  2. Los apartados numerados del cuerpo ("## 3. Ley de Ohm").
  3. El campo `donde` de cada `criterio_evaluacion`, que casi siempre nombra
     ya el apartado ("Apartado 4 y apartado 7: explicar...").

El cruce criterio->apartado es exacto (se parsea el número que el propio
`donde` ya cita). El cruce objetivo->apartado es una heurística de solapamiento
de palabras (quitando verbos y palabras vacías): cuando la confianza es baja,
el script lo marca como REVISAR en vez de inventar una respuesta.

No escribe nada por sí mismo: imprime, por archivo, el bloque YAML propuesto
y la lista de huecos que hay que resolver a mano. `aplicar_trazabilidad.py`
es el que de verdad inserta el bloque ya revisado.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR_APUNTES = RAIZ / "apuntes"

VERBOS = {
    "explicar", "comparar", "relacionar", "calcular", "aplicar", "describir",
    "distinguir", "identificar", "clasificar", "resolver", "justificar",
    "interpretar", "elaborar", "argumentar", "analizar", "diseñar",
    "proponer", "utilizar", "valorar", "reconocer", "formular", "expresar",
}
VACIAS = {
    "de", "la", "el", "los", "las", "un", "una", "y", "en", "a", "su", "sus",
    "que", "con", "para", "por", "del", "al", "o", "e", "entre", "sobre",
    "como", "se", "lo", "mediante", "partir",
}


def normaliza(s: str) -> set[str]:
    """Bolsa de raíces (7 primeros caracteres tras quitar acentos): un
    lematizador de verdad es excesivo aquí, y un prefijo de 7 basta para
    emparejar "eléctrica"/"electrización" o "resistencia"/"resistencias"
    sin colisionar con palabras no relacionadas."""
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    palabras = re.findall(r"[a-z0-9]+", s)
    return {p[:7] for p in palabras if p not in VACIAS and p not in VERBOS and len(p) > 2}


def parte_front_matter(texto: str) -> tuple[str, str]:
    if not texto.startswith("---"):
        return "", texto
    fin = texto.find("\n---", 3)
    if fin == -1:
        return "", texto
    return texto[3:fin], texto[fin + 4:]


def bloque_lista(fm: str, clave: str) -> list[str]:
    lineas = fm.splitlines()
    fuera, dentro = [], False
    for linea in lineas:
        if re.match(rf"^{re.escape(clave)}\s*:", linea):
            dentro = True
            continue
        if dentro:
            if linea.strip() and not linea.startswith((" ", "\t", "-")):
                break
            if linea.strip():
                fuera.append(linea)
    return fuera


def objetivos_de(fm: str) -> list[str]:
    return [l.strip().lstrip("- ").strip('"\'') for l in bloque_lista(fm, "objetivos")]


def criterios_de(fm: str) -> list[dict]:
    """Parsea `criterios_evaluacion:` a mano (es una lista de mapas, no de escalares)."""
    lineas = fm.splitlines()
    dentro = False
    criterios: list[dict] = []
    actual: dict | None = None
    for linea in lineas:
        if re.match(r"^criterios_evaluacion\s*:", linea):
            dentro = True
            continue
        if not dentro:
            continue
        if linea.strip() and not linea.startswith((" ", "\t")):
            break
        m = re.match(r"^\s*-\s*codigo:\s*(.+)$", linea)
        if m:
            if actual:
                criterios.append(actual)
            actual = {"codigo": m.group(1).strip().strip('"\''), "donde": ""}
            continue
        m = re.match(r"^\s*donde:\s*(.+)$", linea)
        if m and actual is not None:
            actual["donde"] = m.group(1).strip().strip('"\'')
    if actual:
        criterios.append(actual)
    return criterios


def apartados_de(cuerpo: str) -> list[tuple[int, str]]:
    return [(int(n), t.strip()) for n, t in
            re.findall(r"^##\s+(\d+)\.\s*(.+?)\s*$", cuerpo, re.M)]


def apartados_citados(donde: str) -> list[int]:
    """Extrae los números de apartado citados en `donde`, incluidas listas
    como "Apartados 2, 3 y 4" o menciones repetidas "apartado 4 y apartado 7"."""
    fuera = []
    for tramo in re.findall(r"[Aa]partados?\s+(\d(?:[\d,\sy]*\d)?)", donde):
        fuera.extend(int(n) for n in re.findall(r"\d+", tramo))
    return fuera


def mejor_apartado(objetivo: str, apartados: list[tuple[int, str]]) -> tuple[int | None, int]:
    palabras_obj = normaliza(objetivo)
    mejor, mejor_score = None, 0
    for num, titulo in apartados:
        score = len(palabras_obj & normaliza(titulo))
        if score > mejor_score:
            mejor, mejor_score = num, score
    return mejor, mejor_score


def procesa(ruta: Path) -> None:
    texto = ruta.read_text(encoding="utf-8")
    fm, cuerpo = parte_front_matter(texto)
    objetivos = objetivos_de(fm)
    criterios = criterios_de(fm)
    apartados = apartados_de(cuerpo)

    apartado_a_criterios: dict[int, list[str]] = {}
    citas_por_criterio: dict[str, int] = {}
    for c in criterios:
        citas = apartados_citados(c["donde"])
        citas_por_criterio[c["codigo"]] = len(citas)
        for num in citas:
            apartado_a_criterios.setdefault(num, []).append(c["codigo"])

    # Criterio "paraguas" del tema: el que más apartados cita explícitamente.
    # Se usa solo como último recurso, para un apartado que no aparece en
    # ningún `donde` pero que evidentemente sigue sirviendo al criterio
    # general de la unidad (comprender/explicar el fenómeno correspondiente).
    criterio_general = (max(citas_por_criterio, key=citas_por_criterio.get)
                        if citas_por_criterio else None)

    print(f"\n### {ruta.relative_to(RAIZ)}")
    print(f"apartados detectados: {apartados}")
    lineas_yaml = ["trazabilidad:"]
    huecos = []
    for obj in objetivos:
        num, score = mejor_apartado(obj, apartados)
        titulo = dict(apartados).get(num, "?")
        criterios_ligados = apartado_a_criterios.get(num, [])
        inferido = False
        if not criterios_ligados and criterio_general:
            criterios_ligados = [criterio_general]
            inferido = True
        confianza = "OK" if (score >= 1 and num) else "REVISAR"
        if confianza == "REVISAR":
            huecos.append((obj, num, titulo, score, criterios_ligados))
        lineas_yaml.append(f'  - objetivo: "{obj}"')
        lineas_yaml.append(f'    actividades: "Apartado {num} ({titulo})"' if num
                            else '    actividades: "?"')
        sufijo = " (inferido, no citado en `donde`)" if inferido else ""
        lineas_yaml.append(f'    criterio: "{", ".join(criterios_ligados) or "?"}"{sufijo}')
    print("\n".join(lineas_yaml))
    if huecos:
        print("  ! REVISAR:")
        for obj, num, titulo, score, crit in huecos:
            print(f"    - {obj!r} -> apartado {num} {titulo!r} "
                  f"(score={score}, criterios={crit})")


def main() -> int:
    rutas = ([Path(a).resolve() for a in sys.argv[1:]] if len(sys.argv) > 1
              else sorted(DIR_APUNTES.rglob("*.qmd")))
    for ruta in rutas:
        procesa(ruta)
    return 0


if __name__ == "__main__":
    sys.exit(main())
