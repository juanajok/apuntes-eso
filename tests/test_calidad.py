from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import aula
import calidad
import controles
import jueces
import calibrar


class Calidad(unittest.TestCase):
    def test_tiempo_sin_plan_exige_todas_las_actividades(self):
        cuerpo = "## Uno {#act-01}\n\n**Sesión 1 · 25 min.**\n## Dos {#act-02}\n**Sesión 1 · 30 min.**"
        self.assertEqual(controles.minutos_documento(cuerpo, 1), {"1": 55})
        self.assertIsNone(controles.minutos_documento(cuerpo, 2))
        self.assertIsNone(controles.minutos_documento(cuerpo.split("30 min")[0], 1))

    def test_segunda_lectura_ciega_y_arbitraje(self):
        args = SimpleNamespace(proveedor="chatgpt", repetir_cerca=True)
        respuestas = [json.dumps(dict(puntos=n, evidencia="prueba", problemas=[]))
                      for n in (90, 88, 89)]
        with patch.object(jueces, "consultar", side_effect=respuestas) as mock:
            j = jueces.cruzar(args, "Pedagogía", "ejemplo")
        self.assertEqual(mock.call_args_list[0].args[1], mock.call_args_list[1].args[1])
        self.assertEqual(len(j["lecturas"]), 3)
        self.assertFalse(j["ok"])
        self.assertEqual(j["estabilidad"]["rango"], 2)

    def test_no_repite_nota_holgada(self):
        args = SimpleNamespace(proveedor="chatgpt", repetir_cerca=True)
        with patch.object(jueces, "consultar", return_value=json.dumps(
                dict(puntos=100, evidencia="prueba", problemas=[]))) as mock:
            jueces.cruzar(args, "Pedagogía", "ejemplo")
        self.assertEqual(mock.call_count, 1)

    def test_comprobaciones(self):
        for buena, mala in [
            ("3*4=12", "3*4=15"),
            ("(x+2)^2=x^2+4*x+4", "(x+2)^2=x^2+4"),
            ("1 km=1000 m", "3 kg=3 m"),
            ("2 H2 + O2 -> 2 H2O", "H2 + O2 -> H2O"),
        ]:
            self.assertTrue(controles.comprobar(buena))
            self.assertFalse(controles.comprobar(mala))
        for cadena in ('__import__("os")=1', "x^999999=2", "3/0=4", "un problema", "1+2="):
            self.assertIsNone(controles.comprobar(cadena))
        self.assertTrue(controles.analizar("Comprobación: 2+3=7", [])["errores"])
        self.assertFalse(controles.analizar("¿Es correcto $2+3=7$?", [])["errores"])

    def test_estadistica(self):
        self.assertIsNone(calidad.resumen([])["aceptacion"])
        ts = [
            dict(
                id=str(n),
                estado="revision",
                datos={"grupo": "matematicas/1eso"},
                auditoria=dict(independiente=True, resultado="bien"),
            )
            for n in range(300)
        ]
        ts.append(dict(ts[0], id="edicion", anterior="0"))
        ts.append(dict(ts[1], id="otra", auditoria=dict(independiente=False, resultado="grave")))
        resultado = calidad.resumen(ts)
        self.assertEqual(resultado["auditados"], 300)
        self.assertAlmostEqual(resultado["inferior"], 99.01, places=2)
        ts[1]["auditoria"]["resultado"] = "grave"
        self.assertLess(calidad.resumen(ts)["inferior"], 99)

    def test_permisos(self):
        for extra in [
            dict(panel={"Rigor": "openai"}),
            dict(segundo="gemini"),
            dict(panel={"Rigor": "claude"}, solo_recomendadas=True),
            dict(arbitro="ollama"),
        ]:
            with self.assertRaises(ValueError):
                aula.configurar(dict(aula.EJEMPLO, revisor="chatgpt", **extra))

    def test_cruce(self):
        args = SimpleNamespace(
            proveedor="chatgpt", panel={"Rigor": "ollama"}, segundo="chatgpt", arbitro="codex"
        )
        respuestas = [dict(puntos=n, evidencia="cálculo 1", problemas=[]) for n in (100, 70, 100)]
        with patch.object(jueces, "consultar", side_effect=map(json.dumps, respuestas)) as mock:
            j = jueces.cruzar(args, "Rigor", "ejemplo")
            self.assertEqual(
                [x.args[0].proveedor for x in mock.call_args_list], ["ollama", "chatgpt", "codex"]
            )
            self.assertTrue(j["ok"])
            self.assertEqual(len(j["lecturas"]), 3)

    def test_banco(self):
        banco = list(calibrar.banco())
        self.assertEqual(len(banco), 400)
        self.assertEqual(len({c["id"] for c in banco}), 400)
        self.assertEqual(sum(bool(c["fallo"]) for c in banco), 300)
        m = calibrar.metricas([(True, True), (True, False), (False, False), (False, True)])
        self.assertEqual(m["deteccion"], 50)
        self.assertEqual(m["falsos_aprobados"], 50)

    def test_regresion_local(self):
        args = SimpleNamespace(proveedor="local", repeticiones=2, consumo=[])
        informe = calibrar.ejecutar(calibrar.banco(), args)
        self.assertEqual(informe["cobertura"], [213, 400])
        self.assertEqual(informe["resumen"]["total"]["fp"], 0)
        self.assertEqual(informe["resumen"]["total"]["fn"], 0)
        self.assertEqual(informe["reproducibilidad"], 100)
        self.assertIsNone(informe["objetivos"]["pedagogia"]["cumple"])
        copia = json.loads(json.dumps(informe))
        caso = next(k for k in copia["casos"] if "curriculo" in k)
        copia["casos"][caso]["votos"][1] = None
        self.assertEqual(calibrar.regresiones(informe, copia), [caso])

    def test_etiquetas_huella(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp:
            fichero = Path(tmp) / "panel.json"
            fila = next(calibrar.candidatos())
            self.assertFalse(fila["revisado"])
            fila.update(revisado=True, etiquetas={"Rigor": "alta"})
            fichero.write_text(json.dumps([fila]))
            caso = next(calibrar.expertos(fichero))
            self.assertTrue(caso["fallo"])
            fila["sha256"] = "cambiado"
            fichero.write_text(json.dumps([fila]))
            with self.assertRaises(ValueError):
                list(calibrar.expertos(fichero))

    def test_veto_y_penalizacion(self):
        defecto = dict(
            gravedad="alta", apartado="2", evidencia="Unidad incorrecta", correccion="Revisar el valor"
        )
        alto = dict(puntos=100, evidencia="Error de unidades", problemas=[defecto])
        limpio = dict(puntos=100, evidencia="Comprobado", problemas=[])
        args = SimpleNamespace(proveedor="chatgpt", panel={}, segundo="ollama", arbitro="codex")
        with patch.object(
            jueces, "consultar", side_effect=map(json.dumps, [limpio, alto, limpio])
        ) as mock:
            j = jueces.cruzar(args, "Rigor", "ejemplo")
            self.assertEqual(mock.call_args_list[0].args[1], mock.call_args_list[1].args[1])
            self.assertFalse(j["ok"])
            self.assertEqual(j["puntos"], 85)
            self.assertEqual(mock.call_count, 2)

    def test_consumo(self):
        from tempfile import TemporaryDirectory

        def simular(args, prompt):
            calidad.registrar(
                {"usage": {"prompt_tokens": 200, "completion_tokens": 50}, "model": "modelo"}
            )
            return "texto"

        args = SimpleNamespace(consumo=[], proveedor="gemini")
        with TemporaryDirectory() as tmp, patch.object(calidad, "TARIFAS", Path(tmp) / "tarifas.json"):
            calidad.TARIFAS.write_text('{"gemini/modelo":[1,2]}')
            calidad.llamar(simular, args, "Rigor", "texto de prueba")
            self.assertNotIn("texto de prueba", json.dumps(args.consumo))
            t = dict(consumo=args.consumo, vuelta=0, jueces=[dict(problemas=[{}, {}])])
            self.assertAlmostEqual(calidad.gasto(t)["por_hallazgo"], 0.00015)
            calidad.llamar(lambda a, p: "ok", args, "Rigor", "tema")
            self.assertIsNone(calidad.gasto(t)["euros"])

    def test_auditoria_grave(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp, patch.object(aula, "SALIDA", Path(tmp)):
            t = aula.iniciar(aula.configurar(aula.EJEMPLO))
            for ext in ("qmd", "docx", "pdf"):
                (aula.directorio(t) / ("tema." + ext)).write_text("ejemplo")
            t.update(estado="revision", huella=aula.huella(t))
            d = dict(resultado="grave", nota="Error en el apartado 1", independiente=True)
            aula.auditar(t, d)
            self.assertEqual(t["estado"], "corregir")
            self.assertEqual(calidad.resumen([t])["graves"], 1)
            with self.assertRaises(ValueError):
                aula.aprobar(t)
            with self.assertRaises(ValueError):
                aula.auditar(t, d)

    def test_antes_de_ia(self):
        from tempfile import TemporaryDirectory

        with (
            TemporaryDirectory() as tmp,
            patch.object(aula, "SALIDA", Path(tmp)),
            patch.object(jueces, "consultar") as revisar,
            patch.object(jueces, "muestras", return_value=(0, [])),
        ):
            t = aula.iniciar(aula.configurar(dict(aula.EJEMPLO, proveedor="chatgpt")))
            texto = (aula.DIR_APUNTES / "biologia-geologia/1eso/06-celula.qmd").read_text()
            aula.ejecutar(t, edicion=texto + "\nComprobación: 2+3=7\n")
            self.assertEqual(t["estado"], "bloqueado")
            self.assertIn("2+3=7", str(t["errores"]))
            revisar.assert_not_called()

    def test_juez_ciego_y_resultados(self):
        args = SimpleNamespace(proveedor="chatgpt", repeticiones=2, consumo=[])
        caso = next(calibrar.banco())
        respuestas = [
            dict(puntos=n, evidencia="Resultado del ejercicio", problemas=[]) for n in (100, 70)
        ]
        with patch.object(jueces, "consultar", side_effect=map(json.dumps, respuestas)) as mock:
            resultado = calibrar.ejecutar([caso], args)
        self.assertEqual(resultado["reproducibilidad"], 0)
        self.assertNotIn(caso["id"], mock.call_args.args[1])
        self.assertNotIn("gravedad esperada", mock.call_args.args[1])
        self.assertEqual(len(args.consumo), 2)

    def test_sin_doble_recuento_entre_modelos(self):
        t = dict(id="1", datos=dict(grupo="fisica-quimica/3eso"), estado="revision", version="a")
        t2 = dict(
            t, id="2", anterior="1", version="b", auditoria=dict(resultado="bien", independiente=True)
        )
        datos = calidad.panel([t, t2])
        self.assertEqual(datos["total"]["candidatos"], 1)
        self.assertEqual(len(datos["grupos"]), 1)
        # La primera versión auditada representa al trabajo; no se duplica.
        self.assertEqual(datos["total"]["auditados"], 1)

    def test_pares_por_familia(self):
        casos = calibrar.muestra_equilibrada(calibrar.banco(),1)
        self.assertEqual(len(casos),18)
        self.assertEqual({c["juez"] for c in casos},set(jueces.UMBRALES))
        for a,b in zip(casos[::2],casos[1::2]):
            self.assertEqual((a["numero"],a["tipo"],a["fallo"]),(b["numero"],b["tipo"],False))
            self.assertTrue(b["fallo"])

    def test_temario(self):
        for grupo in aula.catalogo()["grupos"]:
            if not grupo["programacion"]:
                self.assertTrue(grupo["temario"], grupo["id"])
            self.assertTrue(all(0<len(x)<=120 for x in grupo["temario"]))
        self.assertIn("La Hispania romana", aula.curriculos.temario("historia-de-espana/2bach"))

    def test_revision_guardada(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp, patch.object(aula,"SALIDA",Path(tmp)):
            d=aula.configurar(dict(aula.EJEMPLO,solo_recomendadas=True,sitios_recomendados=["biogeosfera.com"]))
            t=aula.iniciar(d)
            ruta=aula.directorio(t)/"tema.qmd"
            ruta.write_text("Contenido original")
            t.update(archivos=["tema.qmd"],estado="borrador")
            datos,texto=aula.revision_guardada(t,dict(revisor="chatgpt",solo_recomendadas=False))
            self.assertEqual(texto,"Contenido original")
            self.assertEqual(datos["visual"],"chatgpt")
            self.assertTrue(datos["solo_recomendadas"])
            self.assertEqual(datos["sitios_recomendados"],["biogeosfera.com"])
            self.assertEqual(t["datos"]["revisor"],"local")
            for motor in ("codex","local","gemini","deepseek"):
                with self.assertRaises(ValueError):
                    aula.revision_guardada(t,dict(revisor=motor))
            datos, _ = aula.revision_guardada(t, dict(revisor="deepseek", visual="chatgpt", sin_coste=False))
            self.assertEqual((datos["revisor"], datos["visual"]), ("deepseek", "chatgpt"))
            with self.assertRaises(ValueError):
                aula.revision_guardada(t, dict(revisor="deepseek", visual="chatgpt", sin_coste=True))
            t["huella"]={"tema.qmd":"modificado"}
            with self.assertRaises(ValueError):
                aula.revision_guardada(t,dict(revisor="chatgpt"))
