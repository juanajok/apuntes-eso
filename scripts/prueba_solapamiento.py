#!/usr/bin/env python3
"""Pruebas del detector de solapamiento.

Se ejecuta solo:

    python3 scripts/prueba_solapamiento.py

Por qué existe: `solapamiento.py` es la red de seguridad que sostiene la
política del proyecto —los apuntes son originales y hay que poder demostrarlo—.
Si algún día deja de detectar, nada más avisa. Y al pasar de un índice por
fuente a un índice global apareció además un camino que ninguna comprobación
sobre el corpus real puede recorrer: la colisión de hash. Aquí se fuerza a mano.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solapamiento as s  # noqa: E402


fallos: list[str] = []


def comprueba(condicion: bool, descripcion: str) -> None:
    print(f"  {'ok  ' if condicion else 'FALLO'}  {descripcion}")
    if not condicion:
        fallos.append(descripcion)


def corpus_de_prueba(tmp: Path) -> s.Corpus:
    """Un corpus pequeño y controlado, con casos preparados."""
    (tmp / "fuente_a.md").write_text(
        "La energia interna del planeta procede sobre todo de la "
        "desintegracion radiactiva de ciertos elementos del interior.\n",
        encoding="utf-8")
    # El mismo párrafo en dos ficheros: tiene que avisar por los dos.
    (tmp / "fuente_b.md").write_text(
        "Antes de nada, la energia interna del planeta procede sobre todo de "
        "la desintegracion radiactiva de ciertos elementos del interior.\n",
        encoding="utf-8")
    (tmp / "fuente_c.md").write_text(
        "Los primeros veinte numeros primos son 2 3 5 7 11 13 17 19 23 29 31 "
        "37 41 43 47 53 59 61 67 71 y siguen.\n",
        encoding="utf-8")
    s._CACHE.clear()
    return s.corpus(tmp)


def main() -> int:
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        c = corpus_de_prueba(tmp)

        print("\nCorpus de prueba")
        comprueba(len(c) == 3, "carga las tres fuentes")
        comprueba(c.palabras > 0, "tokeniza algo")

        print("\nDetección básica")
        copiado = s.tokeniza(
            "La energia interna del planeta procede sobre todo de la "
            "desintegracion radiactiva de ciertos elementos.")
        tramos = s.tramos_contra_corpus(copiado, c)
        comprueba(bool(tramos), "detecta un párrafo copiado")
        if tramos:
            comprueba(max(t[0] for t in tramos) >= 15,
                      "mide bien la longitud del tramo")
        fuentes = {t[2] for t in tramos}
        comprueba(fuentes == {"fuente_a.md", "fuente_b.md"},
                  "avisa una vez por cada fuente que lo contiene")

        print("\nTexto original")
        propio = s.tokeniza(
            "El calor del interior viene en su mayor parte de que ciertos "
            "atomos se desintegran y sueltan energia al hacerlo.")
        comprueba(not s.tramos_contra_corpus(propio, c),
                  "no da falso positivo con texto reescrito de verdad")

        print("\nUmbral")
        corto = s.tokeniza("procede sobre todo de la desintegracion radiactiva")
        comprueba(not s.tramos_contra_corpus(corto, c, umbral=9),
                  "por debajo del umbral no se reporta")
        comprueba(bool(s.tramos_contra_corpus(corto, c, umbral=6)),
                  "bajando el umbral, el mismo tramo sí aparece")

        print("\nExención de datos")
        datos = s.tokeniza(
            "son 2 3 5 7 11 13 17 19 23 29 31 37 41 43 47 53 59 61 67 71")
        comprueba(not s.tramos_contra_corpus(datos, c),
                  "una lista de primos no cuenta como copia")

        print("\nColisión de hash")
        # Se inyecta a mano una posición que NO corresponde a la semilla: es lo
        # que ocurriría si dos n-gramas distintos compartieran hash. El detector
        # debe descartarla al comprobar la semilla palabra por palabra, no
        # reportar un tramo inventado ni reventar.
        # Se usa un fragmento de EXACTAMENTE una semilla: así no hay más
        # coincidencias legítimas que puedan enmascarar el resultado.
        corta = copiado[:s.SEMILLA]
        semilla = tuple(corta)
        h = hash(semilla)
        original = c.indice.get(h)
        # Se sustituyen las posiciones buenas por una sola que apunta al inicio
        # de fuente_c, donde el texto es completamente distinto. Si el detector
        # se fiara del hash, informaría de un tramo que no existe.
        c.indice[h] = [(2 << s.BITS_POS) | 0]
        comprueba(s.tramos_contra_corpus(corta, c, umbral=s.SEMILLA) == [],
                  "una colisión de hash no produce ningún tramo falso")
        c.indice[h] = original
        comprueba(s.tramos_contra_corpus(corta, c, umbral=s.SEMILLA) != [],
                  "y con el índice restaurado vuelve a detectar")

        print("\nRepresentación del índice")
        # El índice guarda un int cuando el n-grama es único y una lista cuando
        # se repite. Los dos caminos tienen que leerse igual.
        unicos = [v for v in c.indice.values() if type(v) is int]
        listas = [v for v in c.indice.values() if type(v) is list]
        comprueba(bool(unicos) and bool(listas),
                  "convive el formato int y el formato lista")
        comprueba(len(c.posiciones(semilla)) >= 2,
                  "posiciones() uniformiza los dos formatos")
        comprueba(c.posiciones(("palabra", "que", "no", "existe", "en", "nada"))
                  == (), "una semilla ausente devuelve vacío")

        print("\nCaché")
        s._CACHE.clear()
        primera = s.corpus(tmp)
        segunda = s.corpus(tmp)
        comprueba(primera is segunda, "el corpus se construye una sola vez")

    print()
    if fallos:
        print(f"{len(fallos)} prueba(s) fallidas:")
        for f in fallos:
            print(f"  - {f}")
        return 1
    print("Todas las pruebas pasan.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
