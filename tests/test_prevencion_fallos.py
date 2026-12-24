"""Spec 021. Sin llamadas: solo se comprueba lo que recibe cada agente."""
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import brain
import estabilidad
import jueces
import redaccion

FIGURA = '![Las [tres] células\ncomparadas.](figuras/celulas.svg){#fig-c fig-alt="Tres células"}'
SIN_MATERIALES = ("\nMATERIALES\nNo se han aportado materiales audiovisuales ni fotográficos; si el documento "
                  "pide observar imágenes o sonidos, es un defecto de accesibilidad y rigor.")


class Figuras(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.carpeta = Path(temporal.name) / "tema"
        (self.carpeta / "figuras").mkdir(parents=True)
        (self.carpeta / "figuras/celulas.svg").write_text("<svg/>")
        (self.carpeta.parent / "ajena.svg").write_text("<svg/>")

    def test_sin_figuras_el_contexto_no_cambia(self):
        self.assertEqual(jueces.contexto_materiales("", "Texto", self.carpeta), SIN_MATERIALES)
        self.assertEqual(jueces.contexto_materiales("Ficha", "Texto", self.carpeta),
                         "\nMATERIALES DISPONIBLES\nFicha")

    def test_avisa_de_las_figuras_entregadas_una_sola_vez(self):
        for materiales in ("", "Ficha"):
            contexto = jueces.contexto_materiales(materiales, FIGURA + "\n\n" + FIGURA, self.carpeta)
            self.assertEqual(contexto.count("figuras/celulas.svg"), 1)
            self.assertIn("no es un defecto", contexto)

    def test_no_da_por_entregado_lo_que_no_esta(self):
        for ruta in ("figuras/falta.svg", "../ajena.svg", "https://ejemplo.org/a.svg", "figuras"):
            with self.subTest(ruta):
                self.assertEqual(jueces.contexto_materiales("", f"![x]({ruta})", self.carpeta), SIN_MATERIALES)

    def test_la_medicion_usa_el_mismo_aviso_que_la_app(self):
        ruta = estabilidad.RUTAS["A"]
        if not (estabilidad.RAIZ / ruta).exists():
            self.skipTest("Sin catálogo.")
        for contexto in estabilidad.caso(ruta)["encargos"].values():
            self.assertIn("figuras/celulas-comparadas.svg", contexto)

    def test_los_jueces_de_la_app_reciben_el_aviso(self):
        import aula
        ruta = self.carpeta / "tema.qmd"
        vistos = {}

        def capturar(args, texto, encargos):
            vistos.update(encargos)
            return [dict(nombre=n, ok=True, puntos=100, problemas=[]) for n, _ in encargos]
        args = SimpleNamespace(proveedor="deepseek", contexto="", titulo="t", grupo="biologia-geologia/1eso",
                               sesiones=1, materiales="", texto_base="", vuelta=0)
        t = dict(id="x", avisos=[], jueces=[], consumo=[])
        informe = SimpleNamespace(avisos=[], errores=[])
        with patch.object(aula, "valida", return_value=informe), \
             patch.object(aula, "actualizar", side_effect=lambda t, **k: t.update(k)), \
             patch.object(aula.calidad, "etapa", side_effect=lambda t, n, f, *a, **k: f(*a, **k)), \
             patch.object(aula.controles, "analizar", return_value=dict(errores=[], avisos=[], similitud=[])), \
             patch.object(aula.controles, "comprobaciones", return_value=dict(excedido=[])), \
             patch.object(aula.solapamiento, "corpus", return_value=[]), \
             patch.object(aula.brain, "revisar_contenido", side_effect=capturar):
            aula.revisar(t, args, FIGURA, "currículo", ruta, referencias=[])
        self.assertEqual(set(vistos), set(brain.DIMENSIONES_PREVIAS))
        for contexto in vistos.values():
            self.assertIn("figuras/celulas.svg", contexto)


class Encargos(unittest.TestCase):
    def test_el_redactor_delimita_reglas_y_contrasta_el_resumen(self):
        args = SimpleNamespace(sesiones=2, grupo="fisica-quimica/3eso", contexto="", titulo="t", materiales="")
        encargo = " ".join(redaccion.preparar_encargo(
            args, (RAIZ / "_plantilla_apunte.qmd").read_text(encoding="utf-8"))[0].split())
        self.assertIn("busca un caso que la incumpla", encargo)
        self.assertIn("Contrasta el resumen visual y «Lo esencial» con la explicación", encargo)

    def test_el_control_previo_busca_los_mismos_fallos(self):
        vistos = []

        def consultar(args, prompt, imagenes=()):
            vistos.append(" ".join(prompt.split()))
            return json.dumps(dict(hallazgos=[]))
        args = SimpleNamespace(titulo="t", grupo="fisica-quimica/3eso", sesiones=2, consumo=[], proveedor="x")
        tope = brain.limites.para(args.grupo)
        self.assertEqual(brain.pre_revisar(consultar, args, "Texto", "c", {}, tope), [])
        self.assertIn("busca un contraejemplo", vistos[0])
        self.assertIn("el resumen, «Lo esencial» y las soluciones no contradicen ni simplifican en falso", vistos[0])

    def test_quien_planifica_y_quien_redacta_pueden_usar_casos_reales(self):
        vistos = []

        def consultar(args, prompt, imagenes=()):
            vistos.append(" ".join(prompt.split()))
            return "{}"
        args = SimpleNamespace(sesiones=2, grupo="biologia-geologia/1eso", contexto="", titulo="t", materiales="",
                               consumo=[], proveedor="x")
        with self.assertRaises(RuntimeError):
            brain.disenar(consultar, args, dict(curriculo="c", fuente="f", criterios=["1.1"], referencias=[]))
        vistos.append(" ".join(redaccion.preparar_encargo(
            args, (RAIZ / "_plantilla_apunte.qmd").read_text(encoding="utf-8"))[0].split()))
        for encargo in vistos:
            self.assertIn("casos reales y conocidos", encargo)
            self.assertIn("aunque no figuren en el currículo", encargo)
            self.assertIn("No inventes", encargo)
            # Esta frase llevaba a evitar cualquier hecho ausente del currículo.
            self.assertNotIn("ni detalles que no consten", encargo)

    def test_lo_que_no_consta_no_se_da_por_ausente(self):
        for nombre in ("redactor", "control"):
            encargo = " ".join((RAIZ / f"prompts/{nombre}.md").read_text(encoding="utf-8").split())
            with self.subTest(nombre):
                self.assertIn("«no consta» no equivale a «no tiene»", encargo)


if __name__ == "__main__":
    unittest.main()
