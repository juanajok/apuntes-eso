#!/usr/bin/env python3
"""
Inserta en el front matter de cada apunte los dos bloques nuevos que exige
el esquema formal (ver schema/front-matter.schema.json y APUNTES.md):

  trazabilidad:  objetivo -> apartado donde se trabaja -> criterio que sirve.
  dua:           tres notas (representación, acción/expresión, implicación)
                 que documentan los elementos DUA ya presentes en el apunte.

Cómo se decidió el apartado de cada objetivo
---------------------------------------------
La primera versión de este script emparejaba cada objetivo con un apartado
por solapamiento de palabras (título y luego título+cuerpo, ponderado por
rareza). Se descartó: en unidades como "Mineral y roca no son lo mismo"
(apartado 1) esas dos palabras reaparecen en el cuerpo de casi todos los
apartados del tema, así que la heurística encontraba "coincidencias" en el
apartado equivocado con la misma confianza que en el correcto —no fallaba de
forma visible (no bajaba a REVISAR), fallaba en silencio—. Se comprobó
releyendo a mano el resultado en varios temas conocidos y apareció el mismo
patrón en uno de cada tres o cuatro apuntes.

MAPA_APARTADOS es por tanto una asignación hecha a mano, tema por tema,
leyendo la lista de apartados y de objetivos de cada apunte (no el cuerpo
completo: los títulos de apartado de este proyecto son lo bastante
descriptivos). Clave: ruta relativa del apunte. Valor: una lista con el
número de apartado que corresponde a cada objetivo, EN EL MISMO ORDEN en que
aparecen en `objetivos:`. Cuando un objetivo cubre dos apartados a la vez
("Sumar, restar, multiplicar y dividir fracciones" con apartados 4 y 5
separados), se eligió el apartado donde empieza esa práctica; no es un
defecto del apunte, es una simplificación de esta trazabilidad concreta.

El criterio de evaluación asociado NO se decide a mano: se deriva del campo
`donde` de cada `criterio_evaluacion` (que ya cita apartados explícitamente,
p. ej. "Apartado 4 y apartado 7: explicar..."), y si el apartado del objetivo
no aparece citado en ningún `donde`, se usa el criterio que más apartados
cita en total en ese tema (el criterio "paraguas" de la unidad), marcado
como inferido.

Uso:
    python3 scripts/aplicar_enriquecimiento.py             # simulación, imprime avisos
    python3 scripts/aplicar_enriquecimiento.py --aplicar   # escribe los .qmd
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR_APUNTES = RAIZ / "apuntes"

# ---------------------------------------------------------------------------
# Asignación manual objetivo -> apartado, por tema. Ver docstring del módulo.
# ---------------------------------------------------------------------------
MAPA_APARTADOS: dict[str, list[int]] = {
    "apuntes/biologia-geologia/1eso/01-trabajo-cientifico.qmd": [1, 2, 3, 4, 5],
    "apuntes/biologia-geologia/1eso/02-geosfera.qmd": [2, 2, 2, 3, 4],
    "apuntes/biologia-geologia/1eso/03-minerales-rocas.qmd": [1, 3, 4, 5, 7],
    "apuntes/biologia-geologia/1eso/04-atmosfera.qmd": [1, 2, 3, 4, 5],
    "apuntes/biologia-geologia/1eso/05-hidrosfera.qmd": [2, 3, 4, 5, 6],
    "apuntes/biologia-geologia/1eso/06-celula.qmd": [1, 2, 3, 4, 6],
    "apuntes/biologia-geologia/1eso/07-clasificacion-seres-vivos.qmd": [1, 1, 3, 4, 6],
    "apuntes/biologia-geologia/1eso/08-plantas.qmd": [1, 3, 3, 4, 6],
    "apuntes/biologia-geologia/1eso/09-animales.qmd": [1, 2, 3, 4, 5],
    "apuntes/biologia-geologia/1eso/10-ecosistemas-suelo.qmd": [1, 2, 4, 5, 6],
    "apuntes/biologia-geologia/1eso/11-cambio-climatico-sostenibilidad.qmd": [1, 3, 4, 4, 5],
    "apuntes/biologia-geologia/1eso/12-salud-habitos.qmd": [1, 2, 3, 4, 6, 5],

    "apuntes/biologia-geologia/3eso/01-trabajo-cientifico-informacion.qmd": [1, 2, 3, 4, 5],
    "apuntes/biologia-geologia/3eso/02-energia-interna.qmd": [1, 2, 3, 4, 5],
    "apuntes/biologia-geologia/3eso/03-procesos-externos.qmd": [1, 2, 3, 3, 5],
    "apuntes/biologia-geologia/3eso/04-organizacion-cuerpo-humano.qmd": [1, 1, 2, 4, 4],
    "apuntes/biologia-geologia/3eso/05-nutricion-digestivo.qmd": [1, 3, 3, 4, 6],
    "apuntes/biologia-geologia/3eso/06-nutricion-respiracion-circulacion.qmd": [1, 1, 3, 2, 4],
    "apuntes/biologia-geologia/3eso/07-funcion-relacion.qmd": [1, 3, 3, 4, 5],
    "apuntes/biologia-geologia/3eso/08-reproduccion-adolescencia.qmd": [2, 4, 5, 3, 6],
    "apuntes/biologia-geologia/3eso/09-salud-enfermedad.qmd": [1, 2, 2, 4, 4],
    "apuntes/biologia-geologia/3eso/10-inmunidad-vacunas.qmd": [1, 3, 3, 4, 5],
    "apuntes/biologia-geologia/3eso/11-sexualidad-prevencion.qmd": [1, 2, 4, 5, 6],
    "apuntes/biologia-geologia/3eso/12-habitos-salud-mental.qmd": [1, 4, 3, 5, 6],

    "apuntes/fisica-quimica/2eso/01-medida-trabajo-cientifico.qmd": [1, 2, 3, 4, 5, 6],
    "apuntes/fisica-quimica/2eso/02-estados-materia.qmd": [1, 2, 3, 4, 5],
    "apuntes/fisica-quimica/2eso/03-densidad.qmd": [1, 2, 3, 2, 4],
    "apuntes/fisica-quimica/2eso/04-mezclas-disoluciones.qmd": [1, 2, 3, 4, 5],
    "apuntes/fisica-quimica/2eso/05-atomo-elementos.qmd": [2, 3, 3, 4, 5],
    "apuntes/fisica-quimica/2eso/06-cambios-fisicos-quimicos.qmd": [1, 2, 3, 4, 5],
    "apuntes/fisica-quimica/2eso/07-movimiento.qmd": [1, 2, 3, 3, 5],
    "apuntes/fisica-quimica/2eso/08-fuerzas.qmd": [1, 3, 3, 4, 5, 6],
    "apuntes/fisica-quimica/2eso/09-energia.qmd": [1, 3, 4, 5, 6],
    "apuntes/fisica-quimica/2eso/10-calor-temperatura.qmd": [1, 1, 2, 3, 4],
    "apuntes/fisica-quimica/2eso/11-electricidad.qmd": [1, 3, 4, 4, 5],

    "apuntes/fisica-quimica/3eso/01-trabajo-cientifico-magnitudes.qmd": [1, 2, 3, 4, 6, 7],
    "apuntes/fisica-quimica/3eso/02-gases-modelo-cinetico.qmd": [1, 1, 4, 5, 4, 6],
    "apuntes/fisica-quimica/3eso/03-mezclas-disoluciones-concentracion.qmd": [1, 2, 3, 4, 6, 7],
    "apuntes/fisica-quimica/3eso/04-atomo-isotopos-tabla-periodica.qmd": [1, 2, 2, 3, 4, 5],
    "apuntes/fisica-quimica/3eso/05-iones-enlace-masa-molecular.qmd": [2, 2, 3, 3, 6, 7],
    "apuntes/fisica-quimica/3eso/06-formulacion-nomenclatura.qmd": [1, 3, 5, 2, 7],
    "apuntes/fisica-quimica/3eso/07-reacciones-quimicas-mol.qmd": [1, 2, 3, 4, 6],
    "apuntes/fisica-quimica/3eso/08-velocidad-reaccion-quimica-sociedad.qmd": [2, 3, 3, 3, 4],
    "apuntes/fisica-quimica/3eso/09-movimiento.qmd": [1, 2, 3, 4, 6],
    "apuntes/fisica-quimica/3eso/10-fuerzas-leyes-newton.qmd": [1, 2, 3, 4, 5, 6],
    "apuntes/fisica-quimica/3eso/11-energia-uso-racional.qmd": [1, 2, 3, 4, 6],
    "apuntes/fisica-quimica/3eso/12-electricidad-magnetismo.qmd": [1, 2, 4, 5, 7, 6],

    "apuntes/matematicas/1eso/01-resolver-problemas-naturales.qmd": [1, 2, 3, 4, 5],
    "apuntes/matematicas/1eso/02-divisibilidad.qmd": [1, 2, 3, 4, 4],
    "apuntes/matematicas/1eso/03-potencias-raices.qmd": [1, 3, 4, 5, 6],
    "apuntes/matematicas/1eso/04-numeros-enteros.qmd": [1, 2, 2, 3, 7],
    "apuntes/matematicas/1eso/05-fracciones.qmd": [1, 2, 3, 4, 6],
    "apuntes/matematicas/1eso/06-numeros-decimales.qmd": [1, 2, 4, 5, 6],
    "apuntes/matematicas/1eso/07-proporcionalidad-porcentajes.qmd": [1, 2, 4, 5, 6],
    "apuntes/matematicas/1eso/08-lenguaje-algebraico.qmd": [1, 2, 3, 4, 5],
    "apuntes/matematicas/1eso/09-ecuaciones-primer-grado.qmd": [1, 2, 3, 4, 5],
    "apuntes/matematicas/1eso/10-magnitudes-unidades.qmd": [1, 2, 3, 4, 5],
    "apuntes/matematicas/1eso/11-figuras-planas.qmd": [1, 2, 3, 4, 5],
    "apuntes/matematicas/1eso/12-perimetros-areas-circulo.qmd": [1, 3, 3, 5, 6],
    "apuntes/matematicas/1eso/13-coordenadas-graficas-funciones.qmd": [1, 3, 4, 4, 5],
    "apuntes/matematicas/1eso/14-estadistica-probabilidad.qmd": [1, 2, 3, 4, 5],
}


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
    fuera = []
    for tramo in re.findall(r"[Aa]partados?\s+(\d(?:[\d,\sy]*\d)?)", donde):
        fuera.extend(int(n) for n in re.findall(r"\d+", tramo))
    return fuera


def gancho_de(cuerpo: str) -> str:
    m = re.search(r"^## (?!\d+\.)(?!¿)(?!Ficha)(.+?)$", cuerpo, re.M)
    return m.group(1).strip() if m else "el gancho inicial"


def escapa(s: str) -> str:
    return s.replace('"', r"\"")


def construye_bloques(ruta: Path) -> tuple[str, list[str]]:
    """Devuelve (texto YAML a insertar, lista de avisos)."""
    rel = str(ruta.relative_to(RAIZ)).replace("\\", "/")
    texto = ruta.read_text(encoding="utf-8")
    fm, cuerpo = parte_front_matter(texto)
    objetivos = objetivos_de(fm)
    criterios = criterios_de(fm)
    apartados_dict = dict(apartados_de(cuerpo))

    apartado_a_criterios: dict[int, list[str]] = {}
    citas_por_criterio: dict[str, int] = {}
    for c in criterios:
        citas = apartados_citados(c["donde"])
        citas_por_criterio[c["codigo"]] = len(citas)
        for num in citas:
            apartado_a_criterios.setdefault(num, []).append(c["codigo"])
    criterio_general = (max(citas_por_criterio, key=citas_por_criterio.get)
                        if citas_por_criterio else None)

    avisos = []
    asignacion = MAPA_APARTADOS.get(rel)
    if asignacion is None:
        avisos.append(f"{rel}: no está en MAPA_APARTADOS, no se puede construir "
                       f"la trazabilidad")
        return "", avisos
    if len(asignacion) != len(objetivos):
        avisos.append(f"{rel}: MAPA_APARTADOS tiene {len(asignacion)} entradas "
                       f"pero hay {len(objetivos)} objetivos")
        return "", avisos

    lineas = ["trazabilidad:"]
    for obj, num in zip(objetivos, asignacion):
        titulo = apartados_dict.get(num)
        if titulo is None:
            avisos.append(f"{rel}: apartado {num} no existe en el cuerpo "
                           f"(objetivo {obj!r})")
            titulo = "?"
        criterios_ligados = apartado_a_criterios.get(num, [])
        inferido = False
        if not criterios_ligados and criterio_general:
            criterios_ligados = [criterio_general]
            inferido = True
        lineas.append(f'  - objetivo: "{escapa(obj)}"')
        lineas.append(f'    actividades: "Apartado {num} ({escapa(titulo)}), '
                       f'ejercicios de esa sección"')
        sufijo = " # inferido, no citado en `donde`" if inferido else ""
        lineas.append(f'    criterio: "{", ".join(criterios_ligados) or "?"}"{sufijo}')

    gancho = gancho_de(cuerpo)
    lineas.append("dua:")
    lineas.append(
        '  representacion: "La información va por más de un canal: texto, '
        'tablas/esquemas y el resumen visual del tema; \\"Lo esencial en '
        '5 líneas\\" da una versión reducida para repaso o adaptación."'
    )
    lineas.append(
        '  accion_expresion: "Andamiaje decreciente (ejemplo resuelto -> '
        'ejemplo a medias -> ejercicios en tres niveles ●/●●/●●●) para que '
        'cada alumno demuestre lo aprendido a su nivel; los ● se resuelven '
        'solo con la sección leída."'
    )
    lineas.append(
        f'  implicacion: "El gancho inicial (\\"{escapa(gancho)}\\") ancla '
        'el tema en una situación reconocible antes de la teoría, para '
        'sostener el interés y el sentido de la tarea."'
    )
    return "\n".join(lineas) + "\n", avisos


def aplica(ruta: Path, aplicar: bool) -> list[str]:
    bloque, avisos = construye_bloques(ruta)
    if avisos:
        return avisos
    texto = ruta.read_text(encoding="utf-8")
    fm, cuerpo = parte_front_matter(texto)
    if "\ntrazabilidad:" in fm or "\ndua:" in fm:
        return [f"{ruta}: ya tiene trazabilidad/dua, se omite"]
    nuevo_fm = fm.rstrip("\n") + "\n" + bloque
    nuevo_texto = "---" + nuevo_fm + "---" + cuerpo
    if aplicar:
        ruta.write_text(nuevo_texto, encoding="utf-8")
    return []


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("archivos", nargs="*")
    args = ap.parse_args()

    rutas = ([Path(a).resolve() for a in args.archivos] if args.archivos
              else sorted(DIR_APUNTES.rglob("*.qmd")))
    total_avisos = 0
    for ruta in rutas:
        avisos = aplica(ruta, args.aplicar)
        if avisos:
            print(f"\n{ruta.relative_to(RAIZ)}")
            for a in avisos:
                print(f"  ! {a}")
            total_avisos += len(avisos)
    print(f"\n{'Aplicado' if args.aplicar else 'Simulación'}: "
          f"{len(rutas)} archivos, {total_avisos} avisos pendientes.")
    return 1 if total_avisos else 0


if __name__ == "__main__":
    sys.exit(main())
