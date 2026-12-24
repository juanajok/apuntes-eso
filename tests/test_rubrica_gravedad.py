"""Spec 020. Todas las respuestas son simuladas."""
import hashlib
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import estabilidad as e
import jueces

TEXTO = "## 1. El calor\n\nEl **calor** y la temperatura son\nla misma magnitud. Responde a la pregunta 3."
DE_TEXTO = ("Currículo", "Rigor", "Pedagogía", "Accesibilidad", "Evaluación")


def problema(gravedad="alta", **cambios):
    return {**dict(gravedad=gravedad, apartado="1", evidencia="Confunde dos magnitudes",
                   correccion="Distinguirlas", cita="El calor y la temperatura son la misma magnitud",
                   consecuencia="Aprende algo falso"), **cambios}


def datos(*problemas, puntos=100, **cambios):
    return {**dict(puntos=puntos, evidencia="Apartado 1", problemas=list(problemas),
                   comprobaciones_pendientes=[], evaluable=True), **cambios}


def encargo(nombre, **opciones):
    vistos = []

    def consultar(args, prompt, imagenes=()):
        vistos.append(prompt)
        return json.dumps(datos())
    args = SimpleNamespace(proveedor="deepseek", consumo=[], **opciones)
    with patch.object(jueces, "consultar", consultar):
        resultado = jueces.evaluar(args, nombre, TEXTO, "contexto")
    return vistos[0], resultado


class RubricaGravedad(unittest.TestCase):
    def test_desactivada_el_encargo_no_cambia(self):
        # Huella del contrato usado en las 45 lecturas.
        self.assertEqual(hashlib.sha256(jueces.CONTRATO.encode()).hexdigest(), "d245835dc442b21555f5b8f4facb743941657eb8b417c9c3a6afef76693585da")
        for nombre in jueces.UMBRALES:
            esperado = (f"{jueces.CONTRATO}\nDOCUMENTO\n{TEXTO}\nFIN DEL DOCUMENTO\n"
                        f"CONTEXTO\ncontexto\nRÚBRICA\n{nombre}. {jueces.RUBRICAS[nombre]}")
            prompt, resultado = encargo(nombre)
            self.assertEqual(prompt, esperado)
            self.assertNotIn("rubrica", resultado)

    def test_activada_define_gravedades_y_retira_la_regla_de_evidencia(self):
        for nombre in DE_TEXTO:
            prompt, resultado = encargo(nombre, rubrica=True)
            self.assertNotIn("indícalo como problema alto", prompt)
            for clave in ("cita", "consecuencia", "comprobaciones_pendientes", "evaluable"):
                self.assertIn(f'"{clave}"', prompt)
            self.assertEqual(resultado["rubrica"], jueces.VERSION_GRAVEDAD)

    def test_no_se_aplica_a_presentacion_ni_originalidad(self):
        for nombre in ("Presentación", "Originalidad"):
            self.assertEqual(encargo(nombre, rubrica=True)[0], encargo(nombre)[0])

    def test_umbrales_y_descuentos_no_cambian(self):
        for gravedad, puntos in dict(critica=70, alta=85, media=95, baja=99).items():
            j = jueces.dictamen("Accesibilidad", datos(problema(gravedad)), TEXTO)
            self.assertEqual(j["puntos"], puntos)
            self.assertEqual(j["minimo"], 85)
            self.assertEqual(j["ok"], gravedad in ("media", "baja"))

    def test_alta_sin_cita_o_consecuencia_invalida_el_dictamen(self):
        for gravedad in ("alta", "critica"):
            for cambio in (dict(cita="Una frase que no aparece"), dict(cita=""), dict(cita=None),
                           dict(cita="El"), dict(consecuencia=" "), dict(consecuencia=None)):
                with self.subTest(gravedad=gravedad, **cambio), self.assertRaises(ValueError):
                    jueces.dictamen("Rigor", datos(problema(gravedad, **cambio)), TEXTO)

    def test_la_cita_admite_saltos_enfasis_y_comillas(self):
        for cita in ("«El calor y la temperatura son la misma magnitud»", "el calor  y la\ntemperatura",
                     "El **calor** y la temperatura"):
            j = jueces.dictamen("Rigor", datos(problema(cita=cita)), TEXTO)
            self.assertTrue(j["problemas"][0]["cita_localizada"])

    def test_media_sin_cita_se_conserva_y_se_marca(self):
        j = jueces.dictamen("Pedagogía", datos(problema("media", cita="No está en el texto")), TEXTO)
        self.assertFalse(j["problemas"][0]["cita_localizada"])
        self.assertEqual(j["puntos"], 95)

    def test_lo_no_comprobable_se_declara_sin_descuento(self):
        j = jueces.dictamen("Rigor", datos(comprobaciones_pendientes=["No se ve la figura 2"]), TEXTO)
        self.assertEqual(j["comprobaciones_pendientes"], ["No se ve la figura 2"])
        self.assertTrue(j["ok"])

    def test_dimension_no_evaluable_no_aprueba_ni_recibe_nota(self):
        j = jueces.dictamen("Rigor", datos(evaluable=False, comprobaciones_pendientes=["Falta el texto"]), TEXTO)
        self.assertFalse(j["ok"])
        self.assertIsNone(j["puntos"])
        # Esa marca cuenta como revisada en la app: es la excepción de Originalidad.
        self.assertNotIn("no_comprobada", j)

    def test_dictamen_incompleto_se_rechaza(self):
        for cambio in (dict(evaluable=None), dict(evaluable=False), dict(comprobaciones_pendientes="x"),
                       dict(comprobaciones_pendientes=[""])):
            with self.subTest(**cambio), self.assertRaises(ValueError):
                jueces.dictamen("Rigor", datos(**cambio), TEXTO)

    def test_no_puede_activarse_en_una_revision_real(self):
        args = SimpleNamespace(proveedor="deepseek", consumo=[], rubrica=True)
        with patch.object(jueces, "consultar") as consulta, self.assertRaises(ValueError):
            jueces.cruzar(args, "Rigor", TEXTO)
        consulta.assert_not_called()


class MedicionConRubrica(unittest.TestCase):
    def test_medir_solo_la_activa_si_se_pide(self):
        casos = {"A": dict(texto=TEXTO, encargos={"Rigor": "r"})}
        for pedida in (False, True):
            with patch.object(e.jueces, "evaluar", return_value={}) as juez:
                list(e.medir(casos, 1, rubrica=pedida))
            self.assertEqual(juez.call_args.args[0].rubrica, pedida)

    def test_no_se_mezclan_lecturas_de_distinta_rubrica(self):
        casos = {"A": dict(sha256="x", contextos={"Rigor": "y"})}
        with TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / "previo.json"
            for guardada, pedida in ((None, True), (jueces.VERSION_GRAVEDAD, False), ("otra", True)):
                archivo.write_text(json.dumps(dict(casos=casos, lecturas=[], rubrica=guardada)))
                with self.subTest(guardada=guardada), self.assertRaises(ValueError):
                    e.recuperar(archivo, casos, "m", rubrica=pedida)
            archivo.write_text(json.dumps(dict(casos=casos, lecturas=[], rubrica=jueces.VERSION_GRAVEDAD)))
            self.assertEqual(e.recuperar(archivo, casos, "m", rubrica=True), [])

    def test_el_informe_registra_version_y_no_evaluables(self):
        casos = {"A": dict(grupo="g", texto=TEXTO, encargos={})}
        consumo = [dict(entrada=1, salida=1, segundos=1, euros=None)]
        bien = dict(jueces.dictamen("Rigor", datos(), TEXTO), caso="A", dimension="Rigor", consumo=consumo)
        nada = dict(jueces.dictamen("Rigor", datos(evaluable=False, comprobaciones_pendientes=["Falta"]), TEXTO),
                    caso="A", dimension="Rigor", consumo=consumo)
        with TemporaryDirectory() as carpeta:
            destino = Path(carpeta) / "m"
            e.guardar(destino, casos, [bien, nada, bien], "prueba", rubrica=True)
            r = json.loads(destino.with_suffix(".json").read_text())
            self.assertEqual(r["rubrica"], jueces.VERSION_GRAVEDAD)
            self.assertEqual(r["no_evaluables"], 1)
            self.assertEqual(r["trios"], 0)
            self.assertEqual(r["casos"]["A"]["metricas"]["Rigor"]["notas"], [100, 100])


if __name__ == "__main__":
    unittest.main()
