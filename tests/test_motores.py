import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import aula
import cuentas
import motores


class Motores(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for contexto in (patch.dict(os.environ, {}, clear=True),
                         patch.object(motores,"RUTA",Path(tmp.name)/"api.json")):
            contexto.start()
            self.addCleanup(contexto.stop)

    def test_api(self):
        with patch.object(cuentas,"pedir",return_value={"data":[{"id":"texto"}]}) as peticion:
            motores.configurar("deepseek","clave-secreta","texto")
            self.assertEqual(motores.RUTA.stat().st_mode & 0o777, 0o600)
            self.assertNotIn("clave-secreta",str(cuentas.estado()))
            peticion.reset_mock()
            args=SimpleNamespace(proveedor="deepseek",sin_coste=True)
            with self.assertRaises(ValueError):
                cuentas.consultar(args,"hola",[])
            peticion.assert_not_called()
            args.sin_coste=False
            peticion.return_value={"choices":[{"finish_reason":"stop","message":{"content":"bien"}}]}
            self.assertEqual(cuentas.consultar(args,"hola",[]),"bien")
            self.assertEqual(peticion.call_args.args[0],"https://api.deepseek.com/chat/completions")
            motores.borrar("deepseek")
            self.assertFalse(cuentas.estado()["deepseek"])

    def test_destino(self):
        with patch.object(cuentas,"pedir") as peticion:
            with self.assertRaises(ValueError):
                motores.configurar("https://otro", "privada","ejemplo")
            peticion.assert_not_called()
            peticion.return_value={"data":[{"id":"permitido"}]}
            with self.assertRaises(ValueError):
                motores.configurar("openai","privada","otro")
            self.assertFalse(motores.RUTA.exists())

    def test_visual(self):
        self.assertEqual(aula.configurar(dict(revisor="agy"))["visual"],"local")
        with self.assertRaises(ValueError):
            aula.configurar(dict(revisor="agy",visual="openai"))
        with self.assertRaises(ValueError):
            aula.configurar(dict(revisor="agy",visual="grok"))

    def test_instalacion(self):
        import clientes
        with patch.object(clientes.shutil,"which",return_value=None), \
                patch.object(clientes.subprocess,"run",return_value=SimpleNamespace(stdout=b"distinto")) as llamada:
            with self.assertRaisesRegex(ValueError,"ha cambiado"):
                clientes.ejecutar("grok", instalar=True)
            self.assertEqual(llamada.call_count,1)
            with self.assertRaises(ValueError):
                clientes.ejecutar("no-existe", instalar=True)
            self.assertEqual(llamada.call_count,1)

    def test_planes(self):
        import clientes
        for p in ("grok","agy"):
            args=SimpleNamespace(proveedor=p, sin_coste=True)
            with patch.object(clientes,"sesion",return_value=False):
                with self.assertRaises(RuntimeError):
                    cuentas.consultar(args,"hola",[])
            salida = '{"event":"result","result":{"status":"SUCCESS","response":"ok"}}' if p=="agy" else "ok"
            with patch.object(clientes,"sesion",return_value=True), \
                    patch.object(clientes.subprocess,"run",return_value=SimpleNamespace(stdout=salida)) as run:
                self.assertEqual(cuentas.consultar(args,"hola",[]),"ok")
                self.assertEqual(run.call_args.args[0][0],p)
                self.assertNotIn("hola",run.call_args.args[0])

    def test_respuestas(self):
        for p in motores.SERVICIOS:
            if p in ("gemini","anthropic"):
                continue
            respuesta = dict(choices=[dict(finish_reason="stop",message=dict(content="texto"))])
            if p in ("openai","xai"):
                respuesta = dict(status="completed",output=[dict(type="message",content=[
                    dict(type="output_text",text="texto")])])
            with self.subTest(p=p),patch.object(cuentas,"pedir",return_value=respuesta) as enviar:
                self.assertEqual(motores.consultar(p,"secreto","modelo","texto",[]),"texto")
                self.assertNotIn("secreto",str(enviar.call_args.args[:2]))
                self.assertEqual(enviar.call_args.args[2]["Authorization"],"Bearer secreto")

    def test_catalogos(self):
        with patch.object(cuentas,"pedir",return_value={"models":[
                dict(name="models/gemini-texto",supportedGenerationMethods=["generateContent"]),
                dict(name="models/otro",supportedGenerationMethods=[])]}):
            self.assertEqual(motores.modelos("gemini","clave"),["gemini-texto"])
        with patch.object(cuentas,"pedir",return_value={"data":[dict(id="gpt-5-codex"),dict(id="tts-1")]}):
            self.assertEqual(motores.modelos("openai","clave"),["gpt-5-codex"])
