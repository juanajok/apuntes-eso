"""Spec 021. Respuestas simuladas, sin consultas."""
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import aula
import comparar_instrucciones as c
from test_control_previo import FIXTURE, HALLAZGO, plan_con_minutos

TEMAS = {"T1": dict(grupo="fisica-quimica/3eso", titulo="Energía en casa", sesiones=3)}


class Comparacion(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.carpeta = Path(temporal.name) / "prueba"
        self.prompts = []
        for objeto, nombre, valor in ((c, "TEMAS", TEMAS), (aula, "SALIDA", aula.SALIDA),
                                      (aula, "consultar", aula.consultar),
                                      (c.redaccion, "consultar", self.responder)):
            parche = patch.object(objeto, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)

    def responder(self, args, prompt, imagenes=()):
        self.prompts.append((args.brazo, prompt))
        if prompt.startswith("ARCHITECT"):
            return json.dumps(plan_con_minutos())
        if prompt.startswith("CONTROL PREVIO"):
            return json.dumps(dict(hallazgos=[HALLAZGO]))
        if "CORRECCIÓN." in prompt:
            return json.dumps([dict(anterior="Al dividir 250", nuevo="Dividiendo 250")])
        return FIXTURE

    def test_los_brazos_solo_difieren_en_las_instrucciones(self):
        c.generar(self.carpeta, 8)
        self.assertEqual([b for b, _ in self.prompts], ["anterior"] * 4 + ["nueva"] * 4)
        for (_, viejo), (_, nuevo) in zip(self.prompts[:4], self.prompts[4:]):
            self.assertNotEqual(viejo, nuevo)
            for actual, anterior in c.instrucciones().values():
                nuevo = nuevo.replace(actual, anterior)
            self.assertEqual(viejo, nuevo)
        for brazo in c.BRAZOS:
            self.assertIn("Dividiendo 250", (self.carpeta / "T1" / brazo / "final.qmd").read_text())

    def test_cada_brazo_redacta_con_su_propio_plan(self):
        def responder(args, prompt, imagenes=()):
            respuesta = self.responder(args, prompt, imagenes)
            if prompt.startswith("ARCHITECT"):
                return json.dumps(dict(json.loads(respuesta), limites=f"plan de {args.brazo}"))
            return respuesta
        with patch.object(c.redaccion, "consultar", responder):
            c.generar(self.carpeta, 8)
        otro = dict(zip(c.BRAZOS, reversed(c.BRAZOS)))
        for brazo, prompt in self.prompts:
            self.assertNotIn(f"plan de {otro[brazo]}", prompt)
            if not prompt.startswith("ARCHITECT"):
                self.assertIn(f"plan de {brazo}", prompt)
        consumo = json.loads((self.carpeta / "estado.json").read_text())["consumo"]
        self.assertEqual([f["brazo"] for f in consumo], ["anterior"] * 4 + ["nueva"] * 4)

    def test_el_plan_anterior_recupera_la_regla_que_causaba_el_fallo(self):
        c.generar(self.carpeta, 8)
        viejo, nuevo = self.prompts[0][1], self.prompts[4][1]
        self.assertIn("Usa solo los datos adjuntos como evidencia", viejo)
        self.assertIn("ni detalles que no consten", viejo)
        self.assertNotIn("casos reales y conocidos", viejo)
        self.assertIn("casos reales y conocidos", nuevo)
        self.assertNotIn("casos reales y conocidos", self.prompts[1][1])

    def test_las_instrucciones_anteriores_no_llevan_el_cambio(self):
        for nombre in ("redactor", "control"):
            actual, anterior = c.instrucciones()[nombre]
            lineas = anterior.splitlines()
            self.assertEqual([x for x in actual.splitlines() if x in lineas], lineas)
            self.assertLess(len(anterior), len(actual))
        # La base ya incluye el primer cambio de la spec 021, pero no el segundo.
        self.assertIn("busca\n   un caso que la incumpla", c.instrucciones()["redactor"][1])
        for _, anterior in c.instrucciones().values():
            self.assertNotIn("«no consta» no equivale", " ".join(anterior.split()))
            self.assertNotIn("casos reales y conocidos", " ".join(anterior.split()))

    def test_corta_en_el_limite_y_reanuda_sin_repetir(self):
        with self.assertRaises(RuntimeError):
            c.generar(self.carpeta, 2)
        self.assertEqual(len(self.prompts), 2)
        c.generar(self.carpeta, 6)
        self.assertEqual(len(self.prompts), 8)
        with self.assertRaises(ValueError):
            c.generar(self.carpeta, c.TOPE)

    def test_no_reanuda_con_otras_instrucciones(self):
        with self.assertRaises(RuntimeError):
            c.generar(self.carpeta, 1)
        with patch.object(c, "huellas", return_value={}), self.assertRaises(ValueError):
            c.generar(self.carpeta, 5)

    def test_la_hoja_no_revela_el_origen_y_no_se_rehace(self):
        with self.assertRaises(ValueError):
            c.hoja(self.carpeta)
        c.generar(self.carpeta, 8)
        c.hoja(self.carpeta)
        pagina = (self.carpeta / "hoja.html").read_text()
        for pista in ("instrucciones", "brazo", "nueva\"", "hallazgos", "tokens"):
            self.assertNotIn(pista, pagina)
        self.assertEqual(pagina.count("<article"), 2)
        clave = json.loads((self.carpeta / "clave.json").read_text())["orden"]["T1"]
        self.assertEqual({v["instrucciones"] for v in clave.values()}, set(c.BRAZOS))
        with self.assertRaises(ValueError):
            c.hoja(self.carpeta)

    def test_sin_argumentos_no_consulta(self):
        filas = dict(previsto=dict(llamadas=1, entrada=1, salida=1, dolares=dict(valle=0, punta=0)))
        with patch.object(sys, "argv", ["x"]), patch.object(c, "presupuesto", return_value=filas), \
             patch("builtins.print"):
            c.main()
        self.assertEqual(self.prompts, [])


if __name__ == "__main__":
    unittest.main()
