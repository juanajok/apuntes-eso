import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import brain
import controles
import limites
import recomendadas


class Configuracion(unittest.TestCase):
    def test_valores_iniciales_por_etapa(self):
        self.assertEqual(limites.para("matematicas/6primaria")["actividades"], 6)
        self.assertEqual(limites.para("matematicas/6primaria")["palabras_min"], 4000)
        self.assertEqual(limites.para("matematicas/6primaria")["palabras"], 5000)
        self.assertEqual(limites.para("fisica-quimica/3eso")["actividades"], 7)
        self.assertEqual(limites.para("fisica-quimica/3eso")["palabras_min"], 5000)
        self.assertEqual(limites.para("cultura-audiovisual/1bach")["palabras_min"], 5000)
        self.assertEqual(limites.para("cultura-audiovisual/1bach")["palabras"], 6000)
        self.assertEqual(limites.para("matematicas/4esoA")["etapa"], "eso")
        self.assertEqual(limites.para("matematicas/4esoA")["minutos_sesion"], 55)

    def test_prioridad_etapa_asignatura_grupo(self):
        datos = {
            "por_defecto": {"actividades": 7, "palabras": 6000, "minutos_sesion": 55},
            "por_etapa": {"eso": {"actividades": 6, "palabras": 5500}},
            "por_asignatura": {"musica": {"palabras": 5200}},
            "por_grupo": {"musica/2eso": {"actividades": 5}},
        }
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "limites.json"
            ruta.write_text(json.dumps(datos), encoding="utf-8")
            valores = limites.para("musica/2eso", ruta)
            self.assertEqual((valores["actividades"], valores["palabras"]), (5, 5200))
            otro = limites.para("musica/3eso", ruta)
            self.assertEqual((otro["actividades"], otro["palabras"]), (6, 5200))
            self.assertEqual(limites.para("fisica-quimica/3eso", ruta)["palabras"], 5500)

    def test_configuracion_invalida_no_se_ignora(self):
        for datos in ({"por_defecto": {"actividades": 0}}, {"por_defecto": {"palabras": "muchas"}},
                      {"por_defecto": {"desconocido": 3}}, {"por_etapa": []},
                      {"por_defecto": {"palabras_min": 7000, "palabras": 6000}}):
            with self.subTest(datos=datos), tempfile.TemporaryDirectory() as d:
                ruta = Path(d) / "limites.json"
                ruta.write_text(json.dumps(datos), encoding="utf-8")
                with self.assertRaises(ValueError):
                    limites.para("fisica-quimica/3eso", ruta)

    def test_presupuesto_y_regla_de_fuentes(self):
        tope = limites.para("fisica-quimica/3eso")
        texto = limites.texto_presupuesto(tope, 3)
        for parte in ("Sesiones: 3", "Actividades: como máximo 7", "entre 5000 y 6000 palabras",
                      "referencia pedagógica", "se avisará", "minutos", "no aumentes",
                      "currículo o el listado oficial"):
            self.assertIn(parte, texto)
        self.assertIn("currículo o el listado oficial", recomendadas.REGLA_FUENTES)
        self.assertIn("sin inventar", recomendadas.SIN_BUSQUEDA)

    def test_excede_y_aumenta(self):
        tope = dict(actividades=7, palabras=6000, minutos_sesion=55)
        self.assertEqual(limites.excede(dict(palabras=6000, actividades=7, actividades_plan=7), tope), [])
        exceso = limites.excede(dict(palabras=6001, actividades=8, actividades_plan=9), tope)
        self.assertEqual(len(exceso), 3)
        self.assertEqual(limites.bajo_minimo(dict(palabras=4999), dict(tope, palabras_min=5000))[0],
                         "El texto tiene 4999 palabras y el mínimo es 5000.")
        self.assertEqual(limites.bajo_minimo(dict(palabras=5000), dict(tope, palabras_min=5000)), [])
        anterior = dict(palabras=5000, actividades=5, actividades_plan=5)
        self.assertFalse(limites.aumenta(dict(palabras=4500, actividades=5, actividades_plan=5), anterior))
        self.assertTrue(limites.aumenta(dict(palabras=5001, actividades=5, actividades_plan=5), anterior))
        self.assertIn("palabras", limites.detalle_aumento(dict(palabras=5001, actividades=5, actividades_plan=5), anterior))
        rango = dict(actividades=7, palabras_min=5000, palabras=6000, minutos_sesion=55)
        # El mínimo es un aviso: reducir por debajo de 5.000 no se bloquea si no aumenta la carga.
        self.assertFalse(limites.problemas_correccion(
            dict(palabras=4800, actividades=7, actividades_plan=7),
            dict(palabras=5200, actividades=7, actividades_plan=7), rango))
        self.assertFalse(limites.problemas_correccion(
            dict(palabras=5350, actividades=7, actividades_plan=7),
            dict(palabras=5200, actividades=7, actividades_plan=7), rango))
        self.assertTrue(limites.problemas_correccion(
            dict(palabras=5400, actividades=8, actividades_plan=7),
            dict(palabras=5200, actividades=7, actividades_plan=7), rango))
        self.assertTrue(limites.problemas_correccion(
            dict(palabras=5400, actividades=7, actividades_plan=8),
            dict(palabras=5200, actividades=7, actividades_plan=7), rango))
        self.assertFalse(limites.problemas_correccion(
            dict(palabras=4300, actividades=7, actividades_plan=7),
            dict(palabras=4500, actividades=7, actividades_plan=7), rango))
        self.assertTrue(limites.problemas_correccion(
            dict(palabras=5500, actividades=7, actividades_plan=7),
            dict(palabras=4500, actividades=7, actividades_plan=7), rango))
        self.assertFalse(limites.problemas_correccion(
            dict(palabras=4600, actividades=7, actividades_plan=7),
            dict(palabras=4500, actividades=7, actividades_plan=7), rango))


class Plan(unittest.TestCase):
    def plan(self, pasos=7, minutos=5):
        pasos_plan = []
        for i in range(pasos):
            paso = dict(sesion=1, actividad=f"Actividad {i}", apoyo="Apoyo",
                        evidencia="Evidencia", criterios=["1.2"])
            if minutos is not None:
                paso["minutos"] = minutos
            pasos_plan.append(paso)
        return dict(conocimientos_previos="previos", limites="límites",
                    objetivos=["Explicar", "Resolver"], secuencia=pasos_plan)

    def test_limites_de_actividades_y_tiempo(self):
        tope = dict(actividades=7, palabras=6000, minutos_sesion=55)
        brain.validar_plan(self.plan(), 1, ["1.2"], limites=tope)
        with self.assertRaisesRegex(ValueError, "actividades"):
            brain.validar_plan(self.plan(8), 1, ["1.2"], limites=tope)
        with self.assertRaisesRegex(ValueError, "minutos"):
            brain.validar_plan(self.plan(minutos=None), 1, ["1.2"], limites=tope)
        with self.assertRaisesRegex(ValueError, "minutos"):
            brain.validar_plan(self.plan(pasos=3, minutos=30), 1, ["1.2"], limites=tope)
        # Un plan antiguo sin minutos sigue siendo válido cuando no se exige presupuesto.
        brain.validar_plan(self.plan(minutos=None), 1, ["1.2"])


class CargaYComprobaciones(unittest.TestCase):
    def test_carga_mide_cuerpo_y_anclas(self):
        texto = "---\ntitle: Prueba\n---\n" + "palabra " * 20 + "\n## Actividad {#act-uno}\n\n## Otra {#act-dos}\n"
        medido = controles.carga(texto, dict(secuencia=[{}, {}]))
        self.assertEqual(medido["actividades"], 2)
        self.assertEqual(medido["actividades_plan"], 2)
        self.assertEqual(medido["anclas"], ["act-dos", "act-uno"])
        self.assertGreater(medido["palabras"], 15)

    def test_comprobaciones_distingue_verificado_y_pendiente(self):
        texto = (ROOT / "tests/fixtures/energia.txt").read_text(encoding="utf-8")
        tope = dict(actividades=7, palabras=6000, minutos_sesion=55)
        plan = dict(secuencia=[dict(sesion=1, minutos=20, criterios=["1.2"], actividad="A",
                                    apoyo="B", evidencia="C")])
        informe = type("I", (), {"errores": [], "avisos": []})()
        control = dict(calculos=2, omitidas=1, errores=[], avisos=[], similitud=[])
        salida = controles.comprobaciones(texto, plan, tope, control=control, informe=informe,
                                         referencias=None, originalidad="no_comprobada")
        nombres_ver = {x["nombre"] for x in salida["verificadas"]}
        nombres_pen = {x["nombre"] for x in salida["pendientes"]}
        self.assertIn("Estructura y ficha", nombres_ver)
        self.assertIn("Cálculos", nombres_ver)
        self.assertIn("Carga", nombres_ver)
        self.assertIn("Tiempos por sesión", nombres_ver)
        self.assertIn("Evidencia curricular", nombres_pen)
        self.assertIn("Originalidad", nombres_pen)
        self.assertIn("Presentación visual", nombres_pen)
        self.assertIn("No comprobada", next(x["detalle"] for x in salida["pendientes"] if x["nombre"] == "Originalidad"))
        self.assertEqual(salida["excedido"], [])

    def test_comprobaciones_sin_minutos_avisa_pendiente(self):
        texto = (ROOT / "tests/fixtures/energia.txt").read_text(encoding="utf-8")
        tope = dict(actividades=7, palabras=800, minutos_sesion=55)
        plan = dict(secuencia=[dict(sesion=1, criterios=["1.2"], actividad="A", apoyo="B", evidencia="C")])
        salida = controles.comprobaciones(texto, plan, tope)
        self.assertTrue(salida["excedido"])
        self.assertIn("Tiempos por sesión", {x["nombre"] for x in salida["pendientes"]})


if __name__ == "__main__":
    unittest.main()
