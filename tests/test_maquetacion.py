import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from apunte import preparar_maquetacion


def tabla(largo=60, columnas=5):
    def fila(datos):
        return "| " + " | ".join(datos[:columnas]) + " |\n"
    return (fila(["Caso", "Estilo", "Formato", "Rasgos", "Límite"])
            + fila([":---", "---", "---:", ":---:", "---"])
            + fila(["Uno", "Realismo", "Drama", "a" * largo, "Duda"])
            + fila(["Dos", "Romanticismo", "Retrato", "Detalle", "Hipótesis"]))


class Maquetacion(unittest.TestCase):
    def test_umbral_inclusivo_y_orden(self):
        avisos = []
        resultado = preparar_maquetacion(tabla(), avisos)
        self.assertEqual(resultado, "**Uno**  \n**Estilo** · Realismo · **Formato** · Drama · "
                         "**Rasgos** · " + "a" * 60 + " · **Límite** · Duda\n\n"
                         "**Dos**  \n**Estilo** · Romanticismo · **Formato** · Retrato · "
                         "**Rasgos** · Detalle · **Límite** · Hipótesis\n")
        self.assertEqual(len(avisos), 1)
        self.assertEqual(preparar_maquetacion(resultado), resultado)

    def test_exclusiones(self):
        for texto in (tabla(59), tabla(columnas=4), tabla().replace("Drama", "12,5 %"),
                      tabla().replace("Duda", "☐"), tabla().replace("Duda", "[ ]"),
                      tabla().replace("Duda", "A | B"), tabla().replace("Duda", "___")):
            with self.subTest(texto=texto):
                self.assertIn("| Caso |", preparar_maquetacion(texto))

    def test_codigo_literal_y_salto_solo_en_resumen(self):
        bloque = "~~~~markdown\n" + tabla() + "___\n~~~\n~~~~\n"
        literal = "```\n" + tabla() + "```\n"
        fuente = bloque + literal + "\n## Resumen visual\n\n" + tabla() + "\n## Otra\n\n" + tabla()
        salida = preparar_maquetacion(fuente)
        self.assertTrue(salida.startswith(bloque + literal))
        self.assertEqual(salida.count("#pagebreak()"), 1)
        self.assertEqual(salida.count('w:type="page"'), 1)
        self.assertEqual(salida.count("**Uno**"), 2)
        self.assertEqual(preparar_maquetacion(salida), salida)

    def test_conserva_tablas_con_pie_o_referencia(self):
        for texto in (tabla() + "\n: Comparación {#tbl-casos}\n\nVer @tbl-casos.\n",
                      tabla() + ": Comparación\n", tabla() + "\nTable: Comparación\n",
                      ": Comparación\n\n" + tabla(),
                      "::: {#tbl-casos}\n\n" + tabla() + "\nComparación\n\n:::\n"):
            with self.subTest(texto=texto):
                avisos = []
                self.assertEqual(preparar_maquetacion(texto, avisos), texto)
                self.assertEqual(avisos, [])
        aviso = "::: {.callout-note}\n" + tabla() + ":::\n"
        self.assertIn("**Uno**", preparar_maquetacion(aviso))

    def test_no_duplica_la_negrita(self):
        resultado = preparar_maquetacion(tabla().replace("Uno", "**Uno**").replace("Estilo", "**Estilo**"))
        self.assertIn("**Uno**  \n**Estilo** · Realismo", resultado)
        self.assertNotIn("****", resultado)
