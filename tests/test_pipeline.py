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
GRUPO = "fisica-quimica/3eso"
TEMA = Path("apuntes", GRUPO, "02-gases-modelo-cinetico.qmd")


class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        for carpeta in ("scripts", "colegios", "curriculo", "config"):
            shutil.copytree(ROOT / carpeta, self.repo / carpeta)
        shutil.copy(ROOT / "_plantilla_apunte.qmd", self.repo)
        shutil.copytree(ROOT / TEMA.parent, self.repo / TEMA.parent)
        self.env = dict(os.environ, HOME=tmp.name, XDG_CACHE_HOME=tmp.name)

    def cli(self, *args, error=False):
        r = subprocess.run([sys.executable, "scripts/apunte.py", *args],
                           cwd=self.repo, capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode != 0, error, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def crear(self):
        self.cli("crear", GRUPO, "13", "Presión: ¿qué cambia?")
        return Path("apuntes", GRUPO, "13-presion-que-cambia.qmd")

    def test_crear(self):
        ruta = self.repo / self.crear()
        texto = ruta.read_text()
        meta = yaml.safe_load(texto.split("---", 2)[1])
        self.assertEqual(meta["title"], "Presión: ¿qué cambia?")
        self.assertEqual(meta["tema"], 13)
        self.assertEqual(meta["curso"], "3º ESO")
        self.assertEqual(meta["asignatura"], "Física y Química")
        self.assertIn("curriculo/fisica-quimica-3eso.md", meta["curriculo"])
        self.assertIn("BORRADOR", self.cli("generar", ruta, error=True))
        self.cli("crear", GRUPO, "13", "Otro", error=True)
        self.cli("crear", "../otro", "1", "Otro", error=True)
        self.assertEqual(ruta.read_text(), texto)
        self.assertFalse((self.repo / "salida").exists())

    def test_documentos(self):
        ruta = self.crear()
        # El docente completa la ficha con un tema real en el entorno de prueba.
        texto = (ROOT / TEMA).read_text().replace("tema: 2\n", "tema: 13\n", 1)
        (self.repo / ruta).write_text(texto)
        self.cli("generar", ruta, "--centro", "sangabriel")
        base = self.repo / "salida/sangabriel" / ruta.relative_to("apuntes")
        pdf = base.with_suffix(".pdf")
        docx = base.with_suffix(".docx")
        with ZipFile(docx) as z:
            self.assertIsNone(z.testzip())
            xml = z.read("word/document.xml").decode()
            self.assertIn("Los gases", xml)
            self.assertIn("oMath", xml)
            self.assertTrue(any(n.endswith(".svg") for n in z.namelist()))
            self.assertIn(b"Gabriel", b"".join(z.read(n) for n in z.namelist()
                                               if n.startswith("word/header")))
        contenido = subprocess.check_output(["pdftotext", pdf, "-"], text=True)
        for frase in ("Los gases", "Colegio San Gabriel", "Boyle", "Soluciones"):
            self.assertIn(frase, contenido)
        self.assertIn(b"A4", subprocess.check_output(["pdfinfo", pdf]))
        extractor = self.repo / "extraccion/extraer.py"
        extractor.parent.mkdir()
        shutil.copy(ROOT / "extraccion/extraer.py", extractor)
        subprocess.run([sys.executable, extractor, pdf], check=True, capture_output=True)
        crudo = extractor.parent / "crudo" / (pdf.stem + ".md")
        self.assertIn("Boyle", crudo.read_text())
        crudo.unlink()
        self.assertEqual((self.repo / ruta).read_text(), texto)
        self.assertFalse(list((self.repo / "apuntes").rglob("*.docx")))
        anterior = docx.read_bytes()
        self.env["PATH"] = ""
        self.cli("generar", ruta, "--centro", "sangabriel", error=True)
        self.assertEqual(docx.read_bytes(), anterior)

    def test_anexos(self):
        carpeta = self.repo / TEMA.parent / "ejercicios"
        for tipo, formato in (("ejercicios", "docx"), ("solucionario", "pdf")):
            ruta = carpeta / f"{TEMA.stem}-{tipo}.qmd"
            self.cli("generar", ruta, "--centro", "ieslafortuna", "--formato", formato)
            base = self.repo / "salida/ieslafortuna" / GRUPO / "ejercicios"
            self.assertEqual(len(list(base.glob(ruta.stem + ".*"))), 1)
            self.assertTrue((base / ruta.with_suffix("." + formato).name).is_file())
        ruta.write_text(ruta.read_text().replace("cuaderno_relacionado:", "roto:"))
        self.assertIn("cuaderno_relacionado", self.cli("generar", ruta, error=True))

    def test_figura_ausente(self):
        (self.repo / TEMA.parent / "figuras/ley-boyle.svg").unlink()
        self.assertIn("imagen inexistente", self.cli("generar", TEMA, error=True))

    def test_numero_incoherente(self):
        tema = self.repo / TEMA
        tema.write_text(tema.read_text().replace("tema: 2\n", "tema: 3\n", 1))
        self.assertIn("número de tema", self.cli("generar", tema, error=True))

    def test_yaml_invalido(self):
        tema = self.repo / TEMA
        tema.write_text(tema.read_text().replace("tema: 2\n", "tema: [\n", 1))
        r = subprocess.run([sys.executable, "scripts/validar.py", tema],
                           cwd=self.repo, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("YAML", r.stdout)

    def test_pdf_inexistente(self):
        r = subprocess.run([sys.executable, ROOT / "extraccion/extraer.py",
                            self.repo / "ausente.pdf"], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ausente.pdf", r.stdout)
