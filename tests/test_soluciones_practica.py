"""Spec 021. Los huecos y ejercicios de las actividades llevan solución."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import aula
import controles
import redaccion

FIXTURE = (RAIZ / "tests/fixtures/energia.txt").read_text(encoding="utf-8")
APARTADOS = ("1. De la potencia al consumo", "2. Comparar en el mismo periodo", "3. ¿Qué cambio merece la pena?")


def entrega(practica="completa", cuerpo=lambda c: c):
    """El fixture con la autoevaluación en pares, como la pide el encargo."""
    fm, texto = aula.parte_front_matter(FIXTURE)
    ficha = yaml.safe_load(fm)
    ficha["autoevaluacion"] = [dict(id=f"item-{i}", pregunta=f"Pregunta {i}", solucion=f"Respuesta {i}")
                               for i in range(1, 9)]
    if practica == "completa":
        practica = [dict(actividad=a, huecos=f"Huecos de {i}", ejercicios=[f"Práctica {i}.{n}" for n in (1, 2, 3)])
                    for i, a in enumerate(APARTADOS, 1)]
    if practica is not None:
        ficha["soluciones_actividades"] = practica
    antes, resto = texto.split("## Autoevaluación", 1)
    texto = antes + "## Para ampliar" + resto.split("## Para ampliar", 1)[1]
    return "---\n" + yaml.safe_dump(ficha, allow_unicode=True, sort_keys=False) + "---" + cuerpo(texto)


def practica():
    return yaml.safe_load(aula.parte_front_matter(entrega())[0])["soluciones_actividades"]


class SolucionesPractica(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        args = SimpleNamespace(**dict(aula.EJEMPLO, grupo="fisica-quimica/3eso", titulo="Energía en casa", tema=""))
        _, *cls.datos = aula.preparar_nuevo(args)

    def componer(self, texto, **opciones):
        return redaccion.componer(texto, *self.datos, **opciones)

    def test_monta_las_soluciones_despues_de_la_autoevaluacion(self):
        texto = self.componer(entrega())
        redaccion.comprobar(texto, Path("13-energia.qmd"))
        self.assertIsNone(controles.numeracion_autoevaluacion(texto))
        bloque = texto.split("\n## Soluciones de la práctica\n")[1].split("\n## Para ampliar")[0]
        self.assertLess(texto.index("\n## Soluciones\n"), texto.index("\n## Soluciones de la práctica\n"))
        for i, apartado in enumerate(APARTADOS, 1):
            self.assertIn("### " + apartado, bloque)
            self.assertIn(f"**Huecos.** Huecos de {i}", bloque)
            self.assertIn(f"- ●●● Práctica {i}.3", bloque)
        self.assertNotIn("soluciones_actividades", texto)

    def test_reconoce_actividades_por_su_identificador(self):
        datos = practica()
        datos[0]["actividad"] = "#act-01"
        texto = self.componer(entrega(datos, lambda c: c.replace(
            "## 1. De la potencia al consumo", "## 1. De la potencia al consumo {#act-01}")))
        self.assertIn("### 1. De la potencia al consumo\n", texto)
        self.assertEqual(texto.count("{#act-01}"), 1)

    def test_recoloca_los_identificadores_mal_puestos(self):
        datos = practica()
        datos[0]["actividad"] = "act-01"
        bien = "## 1. De la potencia al consumo {#act-01}\n"
        esperado = self.componer(entrega(datos, lambda c: c.replace("## 1. De la potencia al consumo\n", bien)))
        self.assertIn("\n" + bien, esperado)
        for mal in ("## {#act-01} 1. De la potencia al consumo\n", "## 1. De la potencia {#act-01} al consumo\n"):
            with self.subTest(mal):
                self.assertEqual(self.componer(entrega(datos, lambda c: c.replace(
                    "## 1. De la potencia al consumo\n", mal))), esperado)

    def test_no_toca_otros_encabezados_ni_el_texto(self):
        for linea in ("## Título {#act-01}", "## {#act-01} Título {#act-02}", "## {#act-01}", "## {#fig-a} Título",
                      "Texto {#act-01} normal", "## Título {#act-01 .clase}"):
            with self.subTest(linea):
                self.assertEqual(redaccion.recolocar_identificadores(linea + "\n\nSigue"), linea + "\n\nSigue")
        self.assertEqual(redaccion.recolocar_identificadores("### Actividad 1 {#act-1}: comparar"),
                         "### Actividad 1: comparar {#act-1}")

    def test_rechaza_practica_sin_resolver(self):
        def cambiado(**cambios):
            datos = practica()
            datos[1].update(cambios)
            return datos
        casos = [(None, "2. Comparar en el mismo periodo"), (practica()[:2], "3. ¿Qué cambio merece la pena?"),
                 (cambiado(ejercicios=["Una", "Dos"]), "3 ejercicios y 2 soluciones"),
                 (cambiado(huecos=""), "huecos"), (cambiado(ejercicios=["Una", "", "Tres"]), "ejercicio 2"),
                 (cambiado(actividad="Inventada"), "Inventada"), (practica() + practica()[:1], "repetida"),
                 (cambiado(huecos="## Título"), "marcado"), ("texto", "lista")]
        for datos, motivo in casos:
            with self.subTest(motivo), self.assertRaisesRegex(ValueError, motivo.replace("?", r"\?")):
                self.componer(entrega(datos))

    def test_un_borrador_antiguo_se_puede_corregir_sin_ellas(self):
        antiguo = entrega(None)
        texto = self.componer(antiguo, exigir_practica=aula._exige_practica(antiguo))
        self.assertNotIn("## Soluciones de la práctica", texto)
        self.assertTrue(aula._exige_practica(None))
        self.assertTrue(aula._exige_practica(entrega()))

    def test_las_comprobaciones_avisan_si_faltan(self):
        def estado(texto):
            salida = controles.comprobaciones(texto)
            return [k for k in ("verificadas", "pendientes")
                    if any(x["nombre"] == "Soluciones de la práctica" for x in salida[k])]
        self.assertEqual(estado(self.componer(entrega())), ["verificadas"])
        self.assertEqual(estado(self.componer(FIXTURE)), ["pendientes"])

    def test_todos_los_encargos_piden_las_soluciones(self):
        for ruta in ("prompts/redactor.md", "Crear apuntes.html"):
            texto = (RAIZ / ruta).read_text(encoding="utf-8")
            if ruta.endswith("html"):
                texto = texto.split('id="logica"')[1]
            with self.subTest(ruta):
                self.assertIn("soluciones_actividades:", texto)
        self.assertIn("cada hueco y ejercicio", " ".join(
            (RAIZ / "prompts/control.md").read_text(encoding="utf-8").split()))


if __name__ == "__main__":
    unittest.main()
