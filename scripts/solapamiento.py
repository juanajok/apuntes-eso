#!/usr/bin/env python3
"""
Detecta coincidencias literales entre un apunte y el texto de las fuentes.

Para que `modo: original` signifique algo hay que poder comprobarlo. Un LLM al
que le pones el texto fuente delante tiende a parafrasear muy pegado, y
"reescribir con sinonimos" no es contenido nuevo. Este script busca tramos de
palabras identicos entre el apunte y `extraccion/crudo/`.

Que NO es: un detector de plagio semantico. Solo ve coincidencias literales.
Que si es: una red de seguridad contra el copiado inadvertido.

Solo biblioteca estandar. Uso:

    python3 scripts/solapamiento.py apuntes/matematicas/1eso/02-divisibilidad.qmd
    python3 scripts/solapamiento.py --umbral 8 <archivo>
    python3 scripts/solapamiento.py apuntes/**/*.qmd     # el corpus se carga UNA vez


Por qué hay un índice global
----------------------------
La primera versión tokenizaba las 425 fuentes y construía un índice de n-gramas
DE CADA UNA, y lo hacía otra vez para cada apunte. Con 36 apuntes eso son 15 300
lecturas y 15 300 índices: `scripts/validar.py` tardaba 73 segundos solo en esto,
y el coste crece con el producto de apuntes por fuentes.

Ahora el corpus se tokeniza una sola vez y se indexa entero en una sola tabla
n-grama -> [(fuente, posición)], que se guarda en memoria (`_CACHE`). El primer
apunte paga la construcción; los demás solo consultan. `validar.py` no ha tenido
que cambiar: llama a `analiza()` igual que antes.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock

RAIZ = Path(__file__).resolve().parent.parent
CRUDO = RAIZ / "extraccion" / "crudo"

SEMILLA = 6      # longitud minima de n-grama para empezar a buscar
UMBRAL = 9       # tramos de esta longitud o mas se reportan
# Calibrado sobre el tema piloto: por debajo de 9 palabras solo aparecen
# formulaciones estandar inevitables ("es divisible por otro sin..."); a partir
# de 10 empiezan a salir frases con autoria reconocible. El validador usa 10
# como umbral de error en `modo: original`.

# Empaquetado de (fuente, posición) en un solo entero, para que el índice sea
# dict[int, list[int]] en vez de dict[tuple, list[tuple]]. Con 1,4 millones de
# n-gramas, esa diferencia son cientos de megas.
BITS_POS = 22                     # hasta 4 194 304 palabras por fichero
MASCARA_POS = (1 << BITS_POS) - 1


# ---------------------------------------------------------------------------
# Limpieza y tokenización
# ---------------------------------------------------------------------------

def limpia_markdown(texto: str) -> str:
    """Deja solo la prosa: fuera metadatos, formulas, codigo y sintaxis."""
    if texto.startswith("---"):
        fin = texto.find("\n---", 3)
        if fin != -1:
            texto = texto[fin + 4:]
    texto = re.sub(r"```.*?```", " ", texto, flags=re.DOTALL)   # bloques de código
    texto = re.sub(r"\$\$.*?\$\$", " ", texto, flags=re.DOTALL)  # fórmulas display
    texto = re.sub(r"\$[^$\n]*\$", " ", texto)                   # fórmulas inline
    texto = re.sub(r"<!--.*?-->", " ", texto, flags=re.DOTALL)   # comentarios
    texto = re.sub(r":::.*", " ", texto)                         # marcas de callout
    texto = re.sub(r"https?://\S+", " ", texto)
    return texto


def tokeniza(texto: str) -> list[str]:
    # sys.intern: el corpus tiene 1,4 millones de palabras pero solo unas 48 000
    # distintas. Sin internar, cada aparición es un objeto str nuevo y se van
    # unos 60 MB en copias de "de", "la" y "que". Además, comparar cadenas
    # internadas empieza por comparar punteros, que es justo lo que hace el
    # bucle de extensión millones de veces.
    return [sys.intern(t)
            for t in re.findall(r"\w+", limpia_markdown(texto).lower(),
                                re.UNICODE)]


def es_datos(tokens: list[str]) -> bool:
    """¿El tramo es una secuencia de datos y no prosa?

    Una lista de primos, una tabla de resultados o una serie de multiplos
    coinciden inevitablemente entre dos apuntes del mismo tema, y los hechos
    matematicos no son de nadie. Solo la prosa que los envuelve es expresion.
    """
    numericos = sum(1 for t in tokens if t.isdigit())
    return numericos > len(tokens) / 2


# ---------------------------------------------------------------------------
# El corpus indexado
# ---------------------------------------------------------------------------

@dataclass
class Corpus:
    """Las fuentes tokenizadas y su índice de n-gramas, listo para consultar."""

    nombres: list[str] = field(default_factory=list)
    tokens: list[list[str]] = field(default_factory=list)
    # hash(n-grama) -> posición empaquetada, o lista de ellas si hay varias.
    #
    # Dos decisiones de formato, las dos por memoria:
    #
    # 1. La clave es el hash y no la tupla. Guardar 776 000 tuplas de seis
    #    cadenas costaría cientos de megas. Las colisiones no son un problema
    #    porque antes de extender se comprueba que la semilla coincide de
    #    verdad, palabra por palabra (ver `_extiende`).
    # 2. El valor es un `int` pelado cuando el n-grama aparece una sola vez, y
    #    solo se convierte en `list` a partir de la segunda. El 79 % aparece una
    #    única vez, y una lista de un elemento ocupa más que el entero que
    #    contiene. Se lee siempre con `posiciones()`, que uniformiza los dos
    #    casos.
    indice: dict[int, int | list[int]] = field(default_factory=dict)

    huellas: dict[Path, bytes] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.nombres)

    @property
    def palabras(self) -> int:
        return sum(len(t) for t in self.tokens)

    def posiciones(self, semilla: tuple[str, ...]) -> tuple[int, ...] | list[int]:
        """Todas las posiciones donde aparece esa semilla. Vacío si no está."""
        v = self.indice.get(hash(semilla))
        if v is None:
            return ()
        return (v,) if type(v) is int else v


def construye_corpus(dir_fuentes: Path = CRUDO) -> Corpus:
    """Tokeniza e indexa todas las fuentes. Se hace UNA vez por ejecución."""
    c = Corpus()
    if not dir_fuentes.exists():
        return c

    for ruta in sorted(dir_fuentes.rglob("*.md")):
        datos = ruta.read_bytes()
        c.huellas[ruta] = hashlib.sha256(datos).digest()
        toks = tokeniza(datos.decode("utf-8", errors="replace"))
        if len(toks) > MASCARA_POS:
            # No debería pasar nunca con material de secundaria, pero un
            # truncado silencioso sería un agujero en la red de seguridad.
            raise ValueError(
                f"{ruta.name} tiene {len(toks)} palabras y no cabe en "
                f"{BITS_POS} bits. Sube BITS_POS.")
        c.nombres.append(ruta.name)
        c.tokens.append(toks)

    idx = c.indice
    for fi, toks in enumerate(c.tokens):
        base = fi << BITS_POS
        for i in range(len(toks) - SEMILLA + 1):
            h = hash(tuple(toks[i:i + SEMILLA]))
            v = idx.get(h)
            if v is None:                 # el caso mayoritario: primera vez
                idx[h] = base + i
            elif type(v) is int:          # segunda: hay que pasar a lista
                idx[h] = [v, base + i]
            else:
                v.append(base + i)
    return c


# El caché vive en el módulo, no en una función, para que `validar.py` —que
# importa este módulo y llama a analiza() una vez por apunte— pague la
# construcción del índice solo la primera vez.
_CACHE: dict[Path, Corpus] = {}


_CERROJO = Lock()


def invalidar_si_cambia(dir_fuentes: Path = CRUDO) -> None:
    """Comprueba el contenido al iniciar cada trabajo y mantiene la construcción diferida."""
    clave = dir_fuentes.resolve()
    with _CERROJO:
        anterior = _CACHE.get(clave)
        if anterior is None:
            return
        rutas = set(clave.rglob("*.md"))
        if rutas != anterior.huellas.keys() or any(
            hashlib.sha256(ruta.read_bytes()).digest() != huella
            for ruta, huella in anterior.huellas.items()
        ):
            del _CACHE[clave]


def corpus(dir_fuentes: Path = CRUDO) -> Corpus:
    clave = dir_fuentes.resolve()
    with _CERROJO:
        if clave not in _CACHE:
            _CACHE[clave] = construye_corpus(clave)
        return _CACHE[clave]


# ---------------------------------------------------------------------------
# Búsqueda de tramos
# ---------------------------------------------------------------------------

def _extiende(apunte: list[str], i: int, fuente: list[str], j: int) -> int:
    """Longitud del tramo común que empieza en apunte[i] y fuente[j].

    Devuelve 0 si la semilla no coincide de verdad: eso ocurre cuando dos
    n-gramas distintos comparten hash, y hay que descartarlo aquí.
    """
    if fuente[j:j + SEMILLA] != apunte[i:i + SEMILLA]:
        return 0
    k = SEMILLA
    na, nf = len(apunte), len(fuente)
    while i + k < na and j + k < nf and apunte[i + k] == fuente[j + k]:
        k += 1
    return k


def tramos_contra_corpus(apunte: list[str], c: Corpus,
                         umbral: int = UMBRAL) -> list[tuple[int, str, str]]:
    """Tramos maximos comunes con cualquier fuente, de `umbral` palabras o mas.

    Recorre el apunte una sola vez. Para cada posición consulta el índice global
    y, de todas las fuentes que contienen esa semilla, se queda con la extensión
    más larga DE CADA UNA: si un mismo párrafo aparece en tres ficheros, salen
    tres avisos, uno por fichero, igual que en la versión anterior.

    `cubierto` reproduce el avance de aquella versión: una vez encontrado un
    tramo en una fuente, no se vuelve a informar de los subtramos que caen
    dentro. Es por fuente, no global, porque un tramo largo en un fichero no
    debe tapar otro que empiece un poco más adelante en otro distinto.
    """
    fuera: list[tuple[int, str, str]] = []
    if len(apunte) < SEMILLA or not len(c):
        return fuera

    cubierto: dict[int, int] = {}
    tope = len(apunte) - SEMILLA

    for i in range(tope + 1):
        posiciones = c.posiciones(tuple(apunte[i:i + SEMILLA]))
        if not posiciones:
            continue

        mejor_por_fuente: dict[int, int] = {}
        for empaquetado in posiciones:
            fi = empaquetado >> BITS_POS
            if i <= cubierto.get(fi, -1):
                continue
            k = _extiende(apunte, i, c.tokens[fi], empaquetado & MASCARA_POS)
            if k > mejor_por_fuente.get(fi, 0):
                mejor_por_fuente[fi] = k

        for fi, k in mejor_por_fuente.items():
            if k == 0:                       # solo colisiones de hash
                continue
            # Se marca como cubierto aunque no llegue al umbral: el tramo existe
            # y sus subtramos no aportan nada nuevo.
            cubierto[fi] = i + k - SEMILLA
            if k >= umbral and not es_datos(apunte[i:i + k]):
                fuera.append((k, " ".join(apunte[i:i + k]), c.nombres[fi]))

    return fuera


# ---------------------------------------------------------------------------

def analiza(ruta: Path, umbral: int = UMBRAL,
            dir_fuentes: Path = CRUDO) -> dict:
    """Devuelve {'fuentes_revisadas', 'tramos': [(long, texto, fuente)], 'palabras'}."""
    apunte = tokeniza(ruta.read_text(encoding="utf-8"))
    c = corpus(dir_fuentes)
    tramos = tramos_contra_corpus(apunte, c, umbral)
    tramos.sort(reverse=True)
    return {
        "fuentes_revisadas": len(c),
        "tramos": tramos,
        "palabras": len(apunte),
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Coincidencias literales entre un apunte y las fuentes")
    ap.add_argument("archivos", nargs="+")
    ap.add_argument("--umbral", type=int, default=UMBRAL,
                    help=f"palabras seguidas a partir de las cuales se reporta "
                         f"(por defecto {UMBRAL})")
    args = ap.parse_args()

    if not CRUDO.exists() or not any(CRUDO.rglob("*.md")):
        print(f"No hay material extraído en {CRUDO.relative_to(RAIZ)}/.")
        print("Genera primero:  python3 extraccion/extraer.py <pdf>")
        return 0

    total = 0
    for a in args.archivos:
        ruta = Path(a).resolve()
        r = analiza(ruta, args.umbral)
        print(f"\n{ruta.name}  ({r['palabras']} palabras, "
              f"{r['fuentes_revisadas']} fuentes revisadas)")
        if not r["tramos"]:
            print(f"  Sin coincidencias de {args.umbral} palabras o más.")
            continue
        total += len(r["tramos"])
        for longitud, texto, fuente in r["tramos"][:15]:
            recorte = texto if len(texto) < 110 else texto[:107] + "..."
            print(f"  {longitud:3d} palabras  [{fuente}]")
            print(f"       «{recorte}»")
        if len(r["tramos"]) > 15:
            print(f"  ... y {len(r['tramos']) - 15} coincidencias más")

    print(f"\n{total} coincidencias en total.")
    if total:
        print("Revisa si son expresión propia de la fuente (hay que reescribir)\n"
              "o formulación estándar inevitable de una definición matemática.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
