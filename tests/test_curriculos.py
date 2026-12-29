import sys
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import aula
import curriculos
from apunte import preparar
from redaccion import preparar_encargo
from types import SimpleNamespace


class Curriculo(TestCase):
    def test_studocu_solo_consulta_manual(self):
        catalogo = aula.catalogo()
        enlaces = {f["nombre"]: f["url"] for f in catalogo["referencias_manuales"]}
        self.assertEqual(enlaces.get("Studocu"), "https://www.studocu.com/es")
        self.assertFalse(any(host.endswith("studocu.com") for host in catalogo["sitios_recomendados"]))

    def test_coverage(self):
        grupos = aula.catalogo()["grupos"]
        self.assertEqual(sum(len(g["temas"]) for g in grupos), 140)
        for etapa, cursos in {"primaria": 6, "eso": 4, "bach": 2}.items():
            self.assertEqual({g["numero"] for g in grupos if g["etapa"] == etapa}, set(range(1, cursos+1)))
        for g in grupos:
            if not g["programacion"]:
                texto, _, criterios = curriculos.ficha(g["id"])
                self.assertTrue(texto)
                if criterios is not None:
                    self.assertTrue(criterios, g["id"])

    def test_nuevas_etapas(self):
        for grupo, tema in [("matematicas/1primaria", "Energía en casa"),
                            ("historia-de-espana/2bach", "Energía en casa")]:
            with self.subTest(grupo=grupo), tempfile.TemporaryDirectory() as carpeta, \
                    patch.object(aula,"SALIDA",Path(carpeta)):
                datos = aula.configurar(dict(grupo=grupo, tema="", titulo=tema, proveedor="gemini-web"))
                _, plantilla = preparar(grupo, 1, tema)
                encargo, _, criterios, referencia = preparar_encargo(SimpleNamespace(**datos), plantilla)
                self.assertIn(curriculos.curso_de(grupo), encargo)
                self.assertIn("bocm.es", referencia)
                respuesta = (Path(__file__).parent/"fixtures/energia.txt").read_text()
                import re
                codigo = next(iter(criterios))
                respuesta = re.sub(r'"\d+\.\d+"', f'"{codigo}"', respuesta)
                tarea = aula.iniciar(datos)
                aula.ejecutar(tarea, manual=respuesta)
                self.assertEqual(tarea["estado"], "borrador", tarea.get("errores"))
                self.assertEqual(set(tarea["archivos"]), {"tema.qmd","tema.docx","tema.pdf"})

    def test_programacion_propia(self):
        datos = dict(grupo="proyecto/3eso", tema="", titulo="Mi proyecto", proveedor="gemini-web")
        with self.assertRaises(ValueError):
            aula.configurar(datos)
        datos["programacion"] = "1.1 Elaborar un proyecto en equipo."
        self.assertIn(datos["programacion"], aula.encargo_manual(aula.configurar(datos)))


    def test_sitios_recomendados(self):
        import recomendadas
        sitios = ["descargas.intef.es", "www.educa2.madrid.org"]
        with self.assertRaises(ValueError):
            aula.configurar(dict(solo_recomendadas=True,sitios_recomendados=["otro.example"]))
        with self.assertRaises(ValueError):
            aula.configurar(dict(solo_recomendadas=True, revisor="codex"))
        datos = aula.configurar(dict(solo_recomendadas=True,sitios_recomendados=sitios))
        self.assertEqual(datos["sitios_recomendados"], sitios)
        with patch.object(aula.cuentas, "pedir", return_value="energía "*40) as descarga:
            lista, _ = recomendadas.extractos("fisica-quimica/3eso","Energía",sitios)
            self.assertTrue(lista)
            self.assertTrue(all(f["url"].startswith("https://descargas.intef.es/") for f in lista))
            descargas = descarga.call_count
            self.assertEqual(recomendadas.extractos("fisica-quimica/3eso","Energía",[]),([],[]))
            self.assertEqual(descarga.call_count,descargas)
            paginas, _ = recomendadas.extractos("historia-de-espana/2bach","Constitución",sitios)
            self.assertEqual(len(paginas),2)
            self.assertEqual(descarga.call_count,descargas+2)

    def test_fuentes_por_curso(self):
        import recomendadas
        sitios = ["www.apuntesmareaverde.org.es", "proyectodescartes.org"]
        with patch.object(aula.cuentas, "pedir", return_value="divisibilidad "*40) as descarga:
            lista, _ = recomendadas.extractos("matematicas/1eso", "Divisibilidad", sitios)
            self.assertEqual(len(lista), 2)
            self.assertEqual(descarga.call_count, 2)
            self.assertTrue(all(f["url"].endswith(".pdf") for f in lista))
            lista, _ = recomendadas.extractos("matematicas/4esoB", "Trigonometría", sitios)
            self.assertEqual([f["titulo"] for f in lista], ["Trigonometría · Marea Verde"])

    def test_fuentes_registradas(self):
        import recomendadas
        from urllib.parse import urlsplit

        datos = recomendadas.registro()
        sitios = set(datos["sitios"])
        destinos = {urlsplit(p["url"]).netloc for p in datos["paginas"]}
        self.assertEqual(sitios, destinos | set(recomendadas.manifestos_fuentes.MEDIOS))
        for pagina in datos["paginas"]:
            for grupo in pagina.get("grupos", []):
                self.assertIn(grupo, curriculos.grupos())

        with patch.object(aula.cuentas, "pedir", return_value="gráficos estadística "*40) as descarga:
            recursos, _ = recomendadas.extractos("matematicas/1eso", "Gráficos", ["www.ine.es"])
            self.assertEqual([r["titulo"] for r in recursos], ["Gráficos estadísticos · INE"])
            self.assertEqual(urlsplit(descarga.call_args.args[0]).query, "cid=1915")

    def test_sin_palabra_comun_no_se_adjunta(self):
        import recomendadas

        with patch.object(aula.cuentas, "pedir") as descarga:
            self.assertEqual(recomendadas.extractos("matematicas/1eso", "Zzzz inexistente", ["www.ine.es"]), ([], []))
            descarga.assert_not_called()

    def test_bancos_docentes_combinados(self):
        import recomendadas

        datos = recomendadas.registro()
        andalucia = "edea.juntadeandalucia.es"
        procomun = "procomun.intef.es"
        self.assertIn("from_gateway=true", datos["bancos_docentes"][andalucia])
        with patch.object(aula.cuentas, "pedir", return_value="fracciones "*40) as descarga:
            recursos, _ = recomendadas.extractos("matematicas/6primaria", "Fracciones", [andalucia, procomun])
            self.assertEqual(len(recursos), 3)
            self.assertTrue(any("REA Andalucía" in r["titulo"] for r in recursos))
            self.assertTrue(any("Procomún" in r["titulo"] for r in recursos))
            self.assertTrue(all("/utilidadesbr/banco" not in c.args[0] for c in descarga.call_args_list))

    def test_manifiesto_y_copia_local(self):
        import recomendadas

        with tempfile.TemporaryDirectory() as carpeta:
            raiz = Path(carpeta)
            fuente = raiz / "fuentes/edia"
            recurso = fuente / "archivos/ciencias/ecosistemas/index.html"
            recurso.parent.mkdir(parents=True)
            recurso.write_text("<main>"+"ecosistemas biodiversidad "*40+"</main>", encoding="utf-8")
            (fuente / "MANIFIESTO.csv").write_text(
                "url,ruta_local,licencia,materia,rea,curso\n"
                "https://descargas.intef.es/cedec/proyectoedia/ecosistemas/index.html,"
                "ciencias/ecosistemas/index.html,CC BY-SA 4.0,Biología y Geología,ecosistemas,1º ESO\n"
                "https://otro.example/ecosistemas/index.html,"
                "ciencias/ecosistemas/index.html,CC BY-SA 4.0,Biología y Geología,ecosistemas,1º ESO\n",
                encoding="utf-8",
            )
            with patch.object(recomendadas.manifestos_fuentes, "RAIZ", raiz), \
                    patch.object(aula.cuentas, "pedir") as descargar:
                recursos, avisos = recomendadas.extractos(
                    "biologia-geologia/1eso", "Ecosistemas", ["descargas.intef.es"],
                )
                self.assertEqual(len(recursos), 1)
                self.assertEqual(avisos, [])
                self.assertIn("ecosistemas", recursos[0]["fragmento"])
                descargar.assert_not_called()

    def test_palomeras_por_curso(self):
        sitio = "palomeras-vallecas.blogspot.com"
        with patch.object(aula.cuentas, "pedir", return_value="átomo "*40) as descarga:
            recursos, _ = aula.recomendadas.extractos("fisica-quimica/3eso", "Átomo", [sitio])
            descarga.assert_called_once()
            self.assertEqual(descarga.call_args.args[0], f"https://{sitio}/p/fyq-3-eso.html")
            self.assertTrue(recursos[0]["solo_contraste"])
            self.assertEqual(aula.recomendadas.extractos("matematicas/3eso", "Átomo", [sitio]), ([], []))
            self.assertEqual(aula.recomendadas.extractos("fisica-quimica/3eso", "Sintaxis", [sitio]), ([], []))
