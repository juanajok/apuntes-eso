import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import aula
import controles
import jueces
import solapamiento


class Eficiencia(unittest.TestCase):
    def test_indice_verifica_contenido_y_rutas(self):
        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta).resolve()
            self.addCleanup(solapamiento._CACHE.pop, raiz, None)
            fuente = raiz / "uno.md"
            fuente.write_text("primero")
            fecha = fuente.stat().st_mtime_ns
            original = solapamiento.corpus(raiz)
            solapamiento.invalidar_si_cambia(raiz)
            self.assertIs(solapamiento.corpus(raiz), original)
            fuente.write_text("segundo")
            os.utime(fuente, ns=(fecha, fecha))
            solapamiento.invalidar_si_cambia(raiz)
            self.assertEqual(solapamiento.corpus(raiz).tokens, [["segundo"]])
            fuente.rename(raiz / "dos.md")
            solapamiento.invalidar_si_cambia(raiz)
            self.assertEqual(solapamiento.corpus(raiz).nombres, ["dos.md"])

    def test_objetivos_derivados_conservan_qmd(self):
        original = (ROOT / "tests/fixtures/energia.txt").read_text()
        args = aula.SimpleNamespace(**dict(aula.EJEMPLO, grupo="fisica-quimica/3eso",
                                           titulo="Energía en casa", tema=""))
        _, *datos = aula.preparar_nuevo(args)
        fm, cuerpo = aula.parte_front_matter(original)
        ficha = yaml.safe_load(fm)
        ficha.pop("objetivos")
        def entrega():
            return "---\n" + yaml.safe_dump(ficha, allow_unicode=True) + "---" + cuerpo
        self.assertEqual(aula.componer(entrega(), *datos), aula.componer(original, *datos))
        ficha["objetivos"] = ["Otro objetivo"]
        with self.assertRaisesRegex(ValueError, "trazabilidad"):
            aula.componer(entrega(), *datos)

    def test_numeracion_ambigua_se_conserva(self):
        original = (ROOT / "tests/fixtures/energia.txt").read_text()
        for texto in (original.replace("8. La primera", "La primera"),
                      original.replace("8. La primera", "7. La primera").replace("6. Multiplicamos", "5. Multiplicamos")):
            self.assertEqual(controles.reparar_numeracion(texto), texto)
            self.assertTrue(controles.numeracion_autoevaluacion(texto))

    def test_muestras_independientes(self):
        texto = "uno dos tres cuatro cinco seis siete ocho nueve diez"
        muestras = ["uno dos tres cuatro cinco", "seis siete ocho nueve diez"]
        self.assertFalse(controles.analizar(texto, muestras)["errores"])
        muestras.append(texto)
        with patch.object(controles, "tokeniza", wraps=controles.tokeniza) as llamadas:
            resultado = controles.analizar(texto, muestras)
            self.assertEqual(llamadas.call_count, 4)
        self.assertTrue(resultado["errores"])
        self.assertEqual(resultado["similitud"], controles.similitud(texto, muestras))

    def test_jueces_comparten_prefijo_y_validan_json(self):
        respuesta = '```json\n{"puntos":100,"evidencia":"Apartado 1","problemas":[]}\n```'
        with patch.object(jueces, "consultar", return_value=respuesta) as modelo:
            for nombre in ("Currículo", "Evaluación"):
                self.assertTrue(jueces.evaluar(None, nombre, "Tema", nombre)["ok"])
            a, b = [c.args[1] for c in modelo.call_args_list]
            self.assertIn("DOCUMENTO\nTema", os.path.commonprefix([a, b]))
            self.assertNotEqual(a, b)
            modelo.return_value = respuesta + " texto adicional"
            with self.assertRaises(RuntimeError):
                jueces.evaluar(None, "Rigor", "Tema")
