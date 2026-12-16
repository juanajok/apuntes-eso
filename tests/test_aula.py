from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import aula
import jueces


class Controles(unittest.TestCase):
    def test_dictamen(self):
        for nombre, umbral in jueces.UMBRALES.items():
            datos = dict(puntos=umbral, evidencia="Apartado 1, actividad guiada", problemas=[])
            self.assertTrue(jueces.dictamen(nombre, datos)["ok"])
            datos["puntos"] -= 1
            self.assertFalse(jueces.dictamen(nombre, datos)["ok"])
            datos.update(puntos=100, problemas=[dict(gravedad="critica", apartado="2",
                         evidencia="Operación equivocada", correccion="Recalcular")])
            self.assertFalse(jueces.dictamen(nombre, datos)["ok"])
        for datos in ({}, {"puntos": 100}, {"puntos": True, "evidencia": "X", "problemas": []}):
            with self.assertRaises(ValueError):
                jueces.dictamen("Rigor", datos)

    def test_parametros(self):
        for datos in (dict(grupo="../"), dict(centro="../"), dict(tema="../"),
                      dict(proveedor="otra"), dict(sesiones=-1), dict(titulo="{{< include x >}}", tema="")):
            with self.assertRaises(ValueError):
                aula.configurar({**aula.EJEMPLO, **datos})

    def test_no_publicar_pendientes(self):
        with self.assertRaises(ValueError):
            aula.aprobar(dict(estado="borrador"))
        with self.assertRaises(ValueError):
            aula.aprobar(dict(estado="revision", jueces=[]))

    def test_instrucciones_activas(self):
        for valor in ('{{< include x >}}', '![img](/etc/passwd)', '~~~{python}', '---\nfilters: [x]', '<script>'):
            with self.assertRaises(ValueError):
                aula.validar_edicion(valor, "")

    def test_ciclo(self):
        respuesta = (ROOT / 'tests/fixtures/energia.txt').read_text()
        llamadas = []
        def modelo(args, prompt, imagenes=()):
            self.assertEqual(args.proveedor, "ollama" if "EVALUADOR INDEPENDIENTE" in prompt else "chatgpt")
            llamadas.append(prompt)
            if 'EVALUADOR INDEPENDIENTE' in prompt:
                nota = 45 if sum('EVALUADOR INDEPENDIENTE' in p for p in llamadas) == 1 else 100
                return json.dumps(dict(puntos=nota, evidencia='Apartado 1', problemas=[]))
            return respuesta
        with tempfile.TemporaryDirectory() as d, patch.object(aula, "SALIDA", Path(d)), \
                patch.object(aula, "consultar", modelo), patch.object(jueces, "consultar", modelo), \
                patch.object(jueces, "muestras", return_value=(2, ["muestra"])), \
                patch.object(jueces, "paginas", return_value=[Path("vista.jpg")]):
            datos = aula.configurar(dict(aula.EJEMPLO, grupo='fisica-quimica/3eso', tema='',
                                        titulo='Energía en casa', proveedor="chatgpt", revisor="ollama"))
            tarea = aula.iniciar(datos)
            aula.ejecutar(tarea)
            self.assertEqual(tarea["estado"], "revision", tarea)
            self.assertEqual(len(tarea["jueces"]), 7)
            self.assertEqual(tarea["vuelta"], 1)
            self.assertIn("CORRECCIÓN", "\n".join(llamadas))
            aula.aprobar(tarea)
            self.assertEqual(tarea["estado"], "aprobado")

    def test_juez_incompleto(self):
        with patch.object(jueces, "consultar", return_value='{"puntos": 100}'):
            with self.assertRaises(RuntimeError):
                jueces.evaluar(None, "Currículo", "Texto de prueba")

    def test_tres_correcciones_como_maximo(self):
        with tempfile.TemporaryDirectory() as d, patch.object(aula, "SALIDA", Path(d)), \
                patch.object(aula, "consultar", return_value="incompleto") as proveedor:
            tarea = aula.iniciar(aula.configurar(dict(aula.EJEMPLO, tema="", titulo="Prueba", proveedor="chatgpt")))
            aula.ejecutar(tarea)
            self.assertEqual(tarea["estado"], "bloqueado")
            self.assertEqual(proveedor.call_count, 4)
            self.assertEqual(tarea["archivos"], [])

    def test_sin_fuentes_no_se_aprueba(self):
        with tempfile.TemporaryDirectory() as d, patch.object(aula, "SALIDA", Path(d)), \
                patch.object(jueces, "muestras", return_value=(0, [])), \
                patch.object(jueces, "consultar", return_value=json.dumps(
                    dict(puntos=100, evidencia="Ejemplo de prueba", problemas=[]))), \
                patch.object(jueces, "paginas", return_value=[Path("pagina.jpg")]), \
                patch.object(aula, "renderizar") as render, \
                patch.object(jueces, "comprueba_archivos", return_value=2):
            def archivos(ruta, centro, formato, destino):
                for ext in (".pdf", ".docx"):
                    ruta.with_suffix(ext).write_text("prueba")
            render.side_effect = archivos
            tarea = aula.iniciar(aula.configurar(dict(aula.EJEMPLO, proveedor="chatgpt")))
            aula.ejecutar(tarea)
            self.assertEqual(tarea["estado"], "borrador")
            self.assertEqual(len(tarea["jueces"]), 6)
            with self.assertRaises(ValueError):
                aula.aprobar(tarea)
