import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
RESPUESTA = ROOT / "tests/fixtures/energia.txt"


class Redaccion(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        for carpeta in ("scripts", "curriculo", "colegios", "prompts"):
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
