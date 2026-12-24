import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

import yaml

ROOT = Path(__file__).resolve().parents[1]
RESPUESTA = ROOT / "tests/fixtures/energia.txt"


class Redaccion(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        for carpeta in ("scripts", "curriculo", "colegios", "prompts", "config"):
            shutil.copytree(ROOT / carpeta, self.repo / carpeta)
        for archivo in ("APUNTES.md", "_plantilla_apunte.qmd"):
            shutil.copy(ROOT / archivo, self.repo)
        for grupo in ("fisica-quimica/3eso", "matematicas/4esoA", "matematicas/4esoB"):
            (self.repo / "apuntes" / grupo).mkdir(parents=True)
        self.destino = self.repo / "apuntes/fisica-quimica/3eso/13-energia-en-casa.qmd"
        self.env = dict(os.environ, HOME=tmp.name, XDG_CACHE_HOME=tmp.name,
                        PATH=tmp.name + os.pathsep + os.environ["PATH"])

    def cli(self, *args, entrada="", error=False, grupo="fisica-quimica/3eso"):
        cmd = [sys.executable, "scripts/apunte.py", "redactar", grupo, "13",
               "Energía en casa", "--sesiones", "3", *args]
        r = subprocess.run(cmd, input=entrada, cwd=self.repo, env=self.env,
                           capture_output=True, text=True, timeout=100)
        self.assertEqual(bool(r.returncode), error, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def test_encargo(self):
        texto = self.cli("--proveedor", "prompt", "--contexto", "Grupo bilingüe")
        for parte in ("Grupo bilingüe", "Energía en casa", "3º ESO",
                      "Carga cognitiva", "Uso racional de la energía"):
            self.assertIn(parte, texto)
        self.assertFalse(self.destino.exists())

    def test_monta_autoevaluacion_desde_pares_y_exporta(self):
        _, yaml_original, cuerpo = RESPUESTA.read_text().split("---", 2)
        datos = yaml.safe_load(yaml_original)
        datos["autoevaluacion"] = [
            dict(id=f"item-{i}", pregunta=f"Enunciado {i} del ejemplo" + (
                "\n\n1. Primera opción\n2. Segunda opción" if i == 1 else ""),
                solucion=f"Respuesta {i} razonada" + (
                    "\n\nComprobación: 2+2=4" if i == 1 else ""))
            for i in range(1, 13)
        ]
        datos["soluciones_actividades"] = [
            dict(actividad=a, huecos="Palabra que falta", ejercicios=["Primera", "Segunda", f"Pauta {i} de la práctica"])
            for i, a in enumerate(("1. De la potencia al consumo", "2. Comparar en el mismo periodo",
                                   "3. ¿Qué cambio merece la pena?"), 1)]
        antes, resto = cuerpo.split("## Autoevaluación", 1)
        _, despues = resto.split("## Para ampliar", 1)
        nuevo_cuerpo = antes + "## Para ampliar" + despues
        entrega = "---\n" + yaml.safe_dump(datos, allow_unicode=True) + "---\n" + nuevo_cuerpo
        self.cli("--proveedor", "entrada", "--exportar", entrada=entrega)
        resultado = self.destino.read_text()
        preguntas, soluciones = resultado.split("## Autoevaluación\n", 1)[1].split("## Soluciones\n", 1)
        for i in range(1, 13):
            self.assertIn(f"\n{i}. Enunciado {i} del ejemplo", preguntas)
            self.assertIn(f"\n{i}. Respuesta {i} razonada", soluciones)
        self.assertIn("    2. Segunda opción", preguntas)
        self.assertIn("    Comprobación: 2+2=4", soluciones)
        self.assertNotIn("autoevaluacion:", resultado)
        pdf = list((self.repo / "salida").rglob("*.pdf"))[0]
        texto_pdf = subprocess.check_output(["pdftotext", pdf, "-"], text=True)
        self.assertIn("Segunda opción", texto_pdf)
        self.assertIn("Respuesta 12 razonada", texto_pdf)
        self.assertIn("Pauta 3 de la práctica", texto_pdf)
        docx = next((self.repo / "salida").rglob("*.docx"))
        with ZipFile(docx) as archivo:
            documento = archivo.read("word/document.xml").decode()
        self.assertIn("Segunda opción", documento)
        self.assertIn("Respuesta 12 razonada", documento)
        self.assertIn("Pauta 3 de la práctica", documento)

    def test_rechaza_pares_incompletos_duplicados_y_secciones_dobles(self):
        _, yaml_original, cuerpo = RESPUESTA.read_text().split("---", 2)
        datos = yaml.safe_load(yaml_original)
        pares = [dict(id=f"item-{i}", pregunta="Pregunta", solucion="Respuesta") for i in range(8)]
        antes, resto = cuerpo.split("## Autoevaluación", 1)
        _, despues = resto.split("## Para ampliar", 1)
        nuevo_cuerpo = antes + "## Para ampliar" + despues
        casos = [
            (pares, cuerpo, "El programa monta"),
            ([dict(pares[0], solucion=""), *pares[1:]], nuevo_cuerpo, "Falta solucion"),
            ([pares[1], *pares[1:]], nuevo_cuerpo, "válido y único"),
            (pares[:7], nuevo_cuerpo, "entre 8 y 12"),
            ([dict(pares[0], pregunta="```{python}\n1+1\n```"), *pares[1:]],
             nuevo_cuerpo, "marcado no admitido"),
        ]
        for lista, texto, motivo in casos:
            with self.subTest(motivo=motivo):
                datos["autoevaluacion"] = lista
                entrega = "---\n" + yaml.safe_dump(datos, allow_unicode=True) + "---\n" + texto
                self.assertIn(motivo, self.cli("--proveedor", "entrada", entrada=entrega, error=True))

    def test_errores(self):
        correcto = RESPUESTA.read_text()
        for entrada in ("", correcto.replace('"1.2"', '"99.9"'), correcto + "\n{{< include secreto >}}",
                        correcto.replace("Ejemplo resuelto", "Caso"), correcto + "\n```{python}\n1\n```"):
            with self.subTest(fin=entrada[-30:]):
                aviso = self.cli("--proveedor", "entrada", entrada=entrada, error=True)
                self.assertNotIn("Traceback", aviso)
                self.assertFalse(self.destino.exists())

    def test_proveedores(self):
        for proveedor in ("claude", "codex"):
            exe = self.repo / proveedor
            exe.write_text(f"""#!{sys.executable}
import sys
from pathlib import Path
prompt = sys.stdin.read()
assert 'Energía en casa' in prompt
respuesta = Path({str(RESPUESTA)!r}).read_text() if 'CORRECCIÓN' in prompt else 'incompleto'
if "revisor docente" in prompt:
    respuesta = '{{"errores": []}}'
if '--output-last-message' in sys.argv:
    Path(sys.argv[sys.argv.index('--output-last-message') + 1]).write_text(respuesta)
else:
    print(respuesta)
""")
            exe.chmod(0o755)
            self.cli("--proveedor", proveedor, "--modelo", "prueba")
            ficha = yaml.safe_load(self.destino.read_text().split("---", 2)[1])
            self.assertEqual(ficha["sesiones_estimadas"], 3)
            self.assertIn("Resolver los problemas fisicoquímicos", ficha["criterios_evaluacion"][0]["texto"])
            self.cli("--proveedor", proveedor, error=True)
            self.destino.unlink()

    def test_publicar(self):
        self.cli("--proveedor", "entrada", "--exportar", "--centro", "sangabriel",
                 entrada=RESPUESTA.read_text())
        ruta = self.repo / "salida/sangabriel" / self.destino.relative_to(self.repo / "apuntes")
        self.assertTrue(ruta.with_suffix(".docx").is_file())
        pdf = subprocess.check_output(["pdftotext", ruta.with_suffix(".pdf"), "-"], text=True)
        self.assertIn("Energía en casa", pdf)
        self.assertIn("Soluciones", pdf)

    def test_revision_bloqueante(self):
        exe = self.repo / "claude"
        exe.write_text(f"""#!{sys.executable}
import sys
from pathlib import Path
if 'revisor docente' in sys.stdin.read():
    print('{{"errores":["Respuesta incorrecta en ejercicio 8"]}}')
else:
    print(Path({str(RESPUESTA)!r}).read_text())
""")
        exe.chmod(0o755)
        self.assertIn("ejercicio 8", self.cli("--proveedor", "claude", error=True))
        self.assertFalse(self.destino.exists())

    def test_opciones_matematicas(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.pop, 0)
        from redaccion import criterios
        texto = (ROOT / "curriculo/matematicas-4eso.md").read_text()
        a, b = [criterios(texto, nivel) for nivel in ("4esoA", "4esoB")]
        self.assertNotEqual(a["1.1"], b["1.1"])
        self.assertEqual(a["9.1"], b["9.1"])

    def test_rechaza_pocas_preguntas(self):
        texto = RESPUESTA.read_text().replace("8. ¿Qué ahorra", "¿Qué ahorra")
        self.cli("--proveedor", "entrada", entrada=texto, error=True)
        self.assertFalse(self.destino.exists())
