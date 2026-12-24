import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import aula


class Cuentas(unittest.TestCase):
    def test_coste(self):
        for p in ("gemini", "anthropic"):
            for valor in (True, None, "false", 0):
                with self.assertRaises(ValueError):
                    aula.configurar(dict(revisor=p, sin_coste=valor))
            self.assertEqual(aula.configurar(dict(revisor=p, sin_coste=False))["revisor"], p)

    def test_edicion(self):
        datos = dict(tema="", titulo="Energía", proveedor="gemini", revisor="local")
        with self.assertRaises(ValueError):
            aula.configurar(datos)
        self.assertTrue(aula.configurar(datos, edicion=True)["sin_coste"])
        with self.assertRaises(ValueError):
            aula.configurar(dict(datos, revisor="gemini"), edicion=True)

    def test_asistido(self):
        datos = aula.configurar(dict(tema="", titulo="Energía", proveedor="gemini-web"))
        self.assertEqual(datos["revisor"], "local")
        self.assertIn("Energía", aula.encargo_manual(datos))
        with self.assertRaises(ValueError):
            aula.configurar(dict(revisor="gemini-web"))

    def test_stream(self):
        import cuentas
        datos = b'data: {"type":"response.output_text.delta","delta":"Hola"}\n'
        with self.assertRaises(ValueError):
            cuentas.stream(io.BytesIO(datos))
        self.assertEqual(cuentas.stream(io.BytesIO(datos+b'data: {"type":"response.completed"}\n')), "Hola")

    def test_oauth(self):
        import cuentas
        import tempfile
        import time
        import json
        import jwt
        from cryptography.hazmat.primitives.asymmetric import rsa
        from urllib.parse import urlsplit, parse_qsl
        with tempfile.TemporaryDirectory() as carpeta, patch.object(cuentas, "ARCHIVO", Path(carpeta)/"cuenta"), \
                patch.object(cuentas, "pedir") as pedir:
            params = dict(parse_qsl(urlsplit(cuentas.iniciar(1234)).query))
            self.assertEqual(params["redirect_uri"], "http://127.0.0.1:1234/auth/callback")
            self.assertEqual(params["code_challenge_method"], "S256")
            with self.assertRaises(ValueError):
                cuentas.completar(dict(state="otro"))
            pedir.assert_not_called()
            clave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(clave.public_key()))
            jwk["kid"] = "ejemplo"
            callback = dict(client_id="oaiapp_prueba", code="codigo")
            for correcto in (False, True):
                params = dict(parse_qsl(urlsplit(cuentas.iniciar(1234)).query))
                callback["state"] = params["state"]
                identidad = dict(iss=cuentas.AUTH, aud=callback["client_id"], sub="docente",
                                 exp=int(time.time())+600, nonce=params["nonce"] if correcto else "otro")
                token = jwt.encode(identidad, clave, algorithm="RS256", headers={"kid": "ejemplo"})
                pedir.side_effect = [dict(id_token=token, scope=params["scope"], access_token="secreto",
                                          refresh_token="viejo", expires_in=5), dict(keys=[jwk])]
                if correcto:
                    self.assertTrue(cuentas.completar(callback))
                else:
                    with self.assertRaises(ValueError):
                        cuentas.completar(callback)
                    self.assertNotIn("access_token", cuentas.leer())
            self.assertEqual(cuentas.ARCHIVO.stat().st_mode & 0o777, 0o600)
            self.assertNotIn("secreto", str(cuentas.estado()))
            with self.assertRaises(ValueError):
                cuentas.completar(callback)
            pedir.side_effect = [dict(access_token="nuevo", refresh_token="rotado", expires_in=3600),
                                 dict(models=[dict(visibility="list", slug="modelo")]), "respuesta", b""]
            self.assertEqual(cuentas.chatgpt("texto", []), "respuesta")
            self.assertEqual(cuentas.leer()["refresh_token"], "rotado")
            cuentas.desconectar()
            self.assertFalse(cuentas.estado()["chatgpt"])

    def test_servicios(self):
        import cuentas
        from types import SimpleNamespace
        foto = Path(__file__)
        for proveedor, salida in [
            ("gemini", dict(candidates=[dict(finishReason="STOP", content=dict(parts=[dict(text="sí")]))])),
            ("anthropic", dict(stop_reason="end_turn", content=[dict(type="text", text="sí")]))]:
            args = SimpleNamespace(proveedor=proveedor, sin_coste=True)
            entorno = {proveedor.upper()+"_API_KEY": "secreto", "AULA_"+proveedor.upper()+"_MODEL": "modelo"}
            with patch.dict(cuentas.os.environ, entorno), patch.object(cuentas,"pedir",return_value=salida) as pedir:
                with self.assertRaises(ValueError):
                    cuentas.consultar(args, "texto", [foto])
                pedir.assert_not_called()
                args.sin_coste = False
                self.assertEqual(cuentas.consultar(args, "texto", [foto]), "sí")
                self.assertNotIn("secreto", str(pedir.call_args.args[:2]))
                self.assertIn("image/jpeg", str(pedir.call_args.args[1]))
        args = SimpleNamespace(proveedor="ollama")
        with patch.dict(cuentas.os.environ, AULA_OLLAMA_MODEL="prueba"), patch.object(cuentas,"pedir") as pedir:
            pedir.side_effect = [dict(remote_host="remoto"), dict(model_info={"x":1}, capabilities=["vision"]),
                                 dict(done=True, message=dict(content="sí"))]
            with self.assertRaises(ValueError):
                cuentas.consultar(args, "texto", [foto])
            self.assertEqual(cuentas.consultar(args, "texto", [foto]), "sí")
            self.assertTrue(pedir.call_args.args[0].startswith(cuentas.LOCAL))

    def test_errores_http(self):
        import cuentas
        from urllib.error import HTTPError

        class Abridor:
            def __init__(self, codigo):
                self.codigo = codigo

            def open(self, *args, **kwargs):
                raise HTTPError("https://ejemplo.invalid/modelos", self.codigo, "error", {}, None)

        with patch.object(cuentas, "build_opener", return_value=Abridor(401)), \
                self.assertRaises(ValueError) as error:
            cuentas.pedir("https://ejemplo.invalid/modelos", headers={"Authorization": "Bearer secreto"})
        self.assertEqual(str(error.exception),
                         "La clave no es válida o ha caducado. Vuelve a copiarla desde la web del proveedor.")
        self.assertNotIn("cuota", str(error.exception).lower())
        with patch.object(cuentas, "build_opener", return_value=Abridor(403)), \
                self.assertRaises(ValueError) as error:
            cuentas.pedir("https://ejemplo.invalid/modelos", headers={"Authorization": "Bearer secreto"})
        self.assertEqual(str(error.exception),
                         "La clave no es válida o ha caducado. Vuelve a copiarla desde la web del proveedor.")
        with patch.object(cuentas, "build_opener", return_value=Abridor(429)), \
                self.assertRaises(ValueError) as error:
            cuentas.pedir("https://ejemplo.invalid/modelos", headers={"Authorization": "Bearer secreto"})
        self.assertIn("429", str(error.exception))
        self.assertIn("cuota", str(error.exception).lower())
        self.assertNotIn("no es válida", str(error.exception))

    def test_clientes_del_docente(self):
        import cuentas
        import redaccion
        import tempfile
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as carpeta, patch.dict(cuentas.os.environ, clear=True):
            cuentas.os.environ["PATH"] = carpeta
            for cliente in ("claude", "codex"):
                args = SimpleNamespace(proveedor=cliente, modelo=None, sin_coste=True)
                archivo = Path(carpeta)/cliente
                archivo.write_text(f"""#!{sys.executable}
import sys,json
from pathlib import Path
if sys.argv[1] == "auth":
    print(json.dumps(dict(loggedIn=True, authMethod="claude.ai", apiProvider="firstParty")))
elif sys.argv[1] == "login":
    print("Logged in using ChatGPT",file=sys.stderr)
elif sys.argv[1] == "exec":
    assert "--image" in sys.argv and sys.stdin.read()=="revisa"
    Path(sys.argv[sys.argv.index("--output-last-message")+1]).write_text("ok")
else:
    assert "-p" in sys.argv and "--tools" in sys.argv
    assert json.load(sys.stdin)["message"]["content"][1]["type"]=="image"
    print("ok")
""")
                archivo.chmod(0o755)
                self.assertTrue(cuentas.sesion(cliente))
                self.assertEqual(redaccion.consultar(args, "revisa", [Path(__file__)]).strip(), "ok")
                archivo.write_text(f'#!{sys.executable}\nprint("Logged in using an API key")')
                self.assertFalse(cuentas.sesion(cliente))
                with self.assertRaises(RuntimeError):
                    redaccion.consultar(args, "revisa")
