from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import json

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import aula
import brain
from threading import Barrier, Lock
from types import SimpleNamespace
import jueces


def plan_prueba(dossier, sesiones):
    return json.dumps(dict(
        conocimientos_previos="Operaciones básicas", objetivos=["Explicar la energía"],
        limites="Se trabaja con modelos sencillos",
        secuencia=[dict(sesion=i, actividad="Resolver una actividad", apoyo="Ejemplo resuelto",
                        evidencia="Explica el resultado", minutos=20,
                        criterios=["1.2"] if "1.2" in dossier["criterios"] else dossier["criterios"][:1])
                   for i in range(1, sesiones + 1)],
    ))




def viabilidad_prueba(plan):
    filas = []
    for paso in plan["secuencia"]:
        for codigo in paso["criterios"]:
            filas.append(dict(criterio=codigo, contenido=paso["actividad"], fuente="Currículo",
                              actividad=paso["actividad"], producto=paso["evidencia"],
                              instrumento="Rúbrica", tiempo=paso["minutos"]))
    criterios = sorted({c for p in plan["secuencia"] for c in p["criterios"]})
    return dict(criterios=[dict(codigo=c, viabilidad="viable", cobertura="evaluado",
                                decision="Mantener", pendiente="") for c in criterios],
                matriz=filas, faltan=[])


def respuesta_architect(args, prompt):
    datos = json.loads(prompt.split("DATOS\n", 1)[1])
    return plan_prueba(datos, args.sesiones)


def imagen_simulada(ruta, carpeta):
    imagen = Path(carpeta) / "PDF-1.jpg"
    imagen.write_bytes(b"pagina simulada")
    return [imagen]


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
        consultas = Lock()
        def modelo(args, prompt, imagenes=()):
            self.assertEqual(args.proveedor, "ollama" if "EVALUADOR INDEPENDIENTE" in prompt else "chatgpt")
            with consultas:
                llamadas.append(prompt)
                ronda = sum("ARCHITECT" in p for p in llamadas)
            if prompt.startswith("ARCHITECT"):
                return respuesta_architect(args, prompt)
            if "EVALUADOR INDEPENDIENTE" in prompt:
                falla = ronda == 1 and "\nPedagogía." in prompt
                problemas = [dict(gravedad="alta", apartado="Práctica",
                                  evidencia="Falta una actividad guiada",
                                  correccion="Añadir práctica guiada")] if falla else []
                return json.dumps(dict(puntos=100, evidencia="Apartado 1", problemas=problemas))
            if "CORRECCIÓN" in prompt:
                return respuesta.replace(
                    "¿Qué aparato gana la carrera?", "¿Qué aparato consume más energía?", 1)
            return respuesta
        with tempfile.TemporaryDirectory() as d, patch.object(aula, "SALIDA", Path(d)), \
                patch.object(aula, "consultar", modelo), patch.object(jueces, "consultar", modelo), \
                patch.object(jueces, "muestras", return_value=(2, ["muestra"])), \
                patch.object(jueces, "paginas", side_effect=imagen_simulada):
            datos = aula.configurar(dict(aula.EJEMPLO, grupo='fisica-quimica/3eso', tema='',
                                        titulo='Energía en casa', proveedor="chatgpt", revisor="ollama"))
            tarea = aula.iniciar(datos)
            aula.ejecutar(tarea)
            self.assertEqual(tarea["estado"], "revision", tarea)
            self.assertEqual(len(tarea["jueces"]), 7)
            self.assertEqual(tarea["vuelta"], 1)
            self.assertIn("CORRECCIÓN", "\n".join(llamadas))
            self.assertEqual(sum(p.startswith("ARCHITECT") for p in llamadas), 2)
            self.assertEqual(tarea["historial"][0]["correcciones"][0]["responsable"], "Architect")
            carpeta = aula.directorio(tarea)
            for artefacto in ("encargo.json", "dossier-0.json", "plan-0.json", "plan-1.json"):
                self.assertTrue((carpeta / artefacto).is_file())
            aula.aprobar(tarea)
            self.assertEqual(tarea["estado"], "aprobado")

    def test_numeracion_se_corrige_antes_de_los_jueces(self):
        respuesta = (ROOT / "tests/fixtures/energia.txt").read_text()
        viejo = "7. La primera opción evita"
        nuevo = "8. La primera opción evita"
        incorrecta = respuesta.replace(nuevo, viejo)
        def modelo(args, prompt):
            if prompt.startswith("ARCHITECT"):
                return respuesta_architect(args, prompt)
            return "```markdown\n" + incorrecta + "\n```"

        with tempfile.TemporaryDirectory() as d, patch.object(aula, "SALIDA", Path(d)), \
                patch.object(aula, "consultar", side_effect=modelo), \
                patch.object(aula, "revisar", side_effect=RuntimeError("Llegó a los jueces")) as revisar:
            tarea = aula.iniciar(aula.configurar(dict(aula.EJEMPLO, tema="", titulo="Energía en casa",
                                        grupo="fisica-quimica/3eso", proveedor="chatgpt")))
            aula.ejecutar(tarea)
            revisar.assert_called_once()
            self.assertEqual(tarea["vuelta"], 0)
            self.assertEqual(tarea["historial"], [])
            self.assertEqual([f["rol"] for f in tarea["consumo"]],
                             ["Diseño didáctico", "Viabilidad", "Redacción"])
            args = aula.SimpleNamespace(**tarea["datos"])
            _, ficha, oficiales, fuente = aula.preparar_nuevo(args)
            self.assertEqual(revisar.call_args.args[2], aula.componer(respuesta, ficha, oficiales, fuente))

    def test_continuar_borrador_sin_autoevaluacion_solo_pide_pares(self):
        respuesta = (ROOT / "tests/fixtures/energia.txt").read_text()
        antes, evaluacion = respuesta.split("## Autoevaluación", 1)
        _, ampliar = evaluacion.split("## Para ampliar", 1)
        incompleto = antes + "## Para ampliar" + ampliar
        datos = aula.configurar(dict(aula.EJEMPLO, tema="", titulo="Energía en casa",
                                     grupo="fisica-quimica/3eso", proveedor="chatgpt"))
        _, ficha, oficiales, fuente = aula.preparar_nuevo(SimpleNamespace(**datos))
        borrador = aula.componer(incompleto, ficha, oficiales, fuente)
        anterior = dict(texto=borrador, jueces=[], errores=[
            "falta la sección de autoevaluación («Autoevaluación»)",
            "falta la sección de soluciones («Soluciones»)",
        ])
        pares = [dict(id=f"item-{i}", pregunta=f"Pregunta de prueba {i}",
                      solucion=f"Solución de prueba {i}") for i in range(1, 9)]
        dictamen = json.dumps(dict(puntos=100, evidencia="Documento completo", problemas=[]))

        def responder(args, prompt):
            if prompt.startswith("CONTROL PREVIO"):
                return '{"hallazgos":[]}'
            return json.dumps(pares)

        with tempfile.TemporaryDirectory() as d, patch.object(aula, "SALIDA", Path(d)), \
                patch.object(aula, "consultar", side_effect=responder) as writer, \
                patch.object(jueces, "consultar", return_value=dictamen) as juez, \
                patch.object(jueces, "muestras", return_value=(2, ["muestra"])), \
                patch.object(jueces, "paginas", side_effect=imagen_simulada):
            tarea = aula.iniciar(datos)
            aula.ejecutar(tarea, continuar=anterior)
            self.assertEqual(tarea["estado"], "revision", tarea.get("errores"))
            self.assertEqual([x["rol"] for x in tarea["consumo"]].count("Completar autoevaluación"), 1)
            self.assertEqual([x["rol"] for x in tarea["consumo"]].count("Pre-revisión"), 1)
            self.assertTrue(any("Completa únicamente la autoevaluación" in c.args[1] for c in writer.call_args_list))
            self.assertEqual(juez.call_count, 7)
            nuevo = (aula.directorio(tarea) / "tema.qmd").read_text()
            _, cuerpo = aula.parte_front_matter(nuevo)
            _, original = aula.parte_front_matter(borrador)
            self.assertEqual(cuerpo.split("## Autoevaluación", 1)[0].strip(),
                             original.split("## Para ampliar", 1)[0].strip())
            self.assertIn("8. Pregunta de prueba 8", cuerpo)
            self.assertIn("8. Solución de prueba 8", cuerpo)

    def test_fragmentos_disjuntos_se_aplican_sobre_el_original(self):
        borrador = "antes EQ uno | EQ dos después"
        cambios = [dict(anterior="EQ dos", nuevo="fin"), dict(anterior="EQ uno", nuevo="EQ dos")]
        self.assertEqual(brain.aplicar_fragmentos(borrador, json.dumps(cambios)), "antes EQ dos | fin después")

    def test_rechaza_fragmentos_ambiguos_solapados_o_inexistentes(self):
        borrador = "antes EQ uno | EQ dos después"
        for cambios in (
            [dict(anterior="EQ", nuevo="x")],
            [dict(anterior="EQ uno", nuevo="x"), dict(anterior="uno |", nuevo="y")],
            [dict(anterior="equivocado", nuevo="x")],
            [dict(anterior=borrador, nuevo="x")],
            [dict(anterior="EQ dos", nuevo="EQ dos")],
        ):
            with self.subTest(cambios=cambios), self.assertRaises(ValueError):
                brain.aplicar_fragmentos(borrador, json.dumps(cambios))

    def test_reutiliza_solo_dictamenes_de_la_misma_entrada(self):
        revision = SimpleNamespace(consumo=[], dictamenes_previos={}, vuelta=0)
        encargos = [("Rigor", "Fuente A"), ("Evaluación", "")]

        def juzgar(args, nombre, texto, contexto):
            args.consumo.append(nombre)
            return dict(nombre=nombre, ok=nombre != "Rigor")

        with patch.object(jueces, "cruzar", side_effect=juzgar) as consultar:
            brain.revisar_contenido(revision, "QMD", encargos)
            revision.vuelta = 1
            repetidos = brain.revisar_contenido(revision, "QMD", encargos)
            self.assertEqual(consultar.call_count, 2)
            self.assertFalse(repetidos[0]["ok"])
            self.assertEqual([j["reutilizado_de"] for j in repetidos], [0, 0])
            actualizados = brain.revisar_contenido(revision, "QMD", [("Rigor", "Fuente B"), encargos[1]])
            self.assertEqual(consultar.call_count, 3)
            self.assertNotIn("reutilizado_de", actualizados[0])
            self.assertEqual(actualizados[1]["reutilizado_de"], 0)
            brain.revisar_contenido(revision, "QMD corregido", encargos)
            self.assertEqual(consultar.call_count, 5)
            self.assertEqual(len(revision.consumo), 5)

    def test_preparacion_visual_simultanea_conserva_el_orden(self):
        barrera = Barrier(2, timeout=5)

        def ejecutar(cmd, **opciones):
            if cmd[0] == "libreoffice":
                barrera.wait()
                return
            prefijo = cmd[-1]
            if prefijo.name == "PDF":
                barrera.wait()
            prefijo.with_name(prefijo.name + "-2.jpg").touch()
            prefijo.with_name(prefijo.name + "-1.jpg").touch()

        with tempfile.TemporaryDirectory() as d, patch.object(jueces.subprocess, "run", side_effect=ejecutar):
            vistas = Path(d) / "vistas"
            vistas.mkdir()
            paginas = jueces.paginas(Path(d) / "tema.qmd", vistas)
        self.assertEqual([p.name for p in paginas], ["PDF-1.jpg", "PDF-2.jpg", "Word-1.jpg", "Word-2.jpg"])

    def test_referencias_didacticas_y_cobertura_del_plan(self):
        meta = dict(criterios_evaluacion=[dict(codigo="1.2", donde="#act-consumo")],
                    trazabilidad=[dict(actividades="#act-ausente")])
        plan = dict(secuencia=[dict(criterios=["1.2", "1.3"])])
        fallos = aula.controles.referencias_didacticas(meta, "## Consumo {#act-consumo}", plan)
        self.assertEqual(len(fallos), 2)
        self.assertIn("1.3", fallos[0])
        self.assertIn("act-ausente", fallos[1])
        meta["criterios_evaluacion"].append(dict(codigo="1.3", donde="#act-consumo"))
        meta["trazabilidad"][0]["actividades"] = "#act-consumo"
        self.assertEqual(aula.controles.referencias_didacticas(meta, "## Consumo {#act-consumo}", plan), [])

    def test_lotes_visuales_reutiliza_solo_imagenes_identicas(self):
        args = SimpleNamespace(proveedor="ollama", lotes_visuales={}, vuelta=0)
        contenidos = [b"original"] * 7

        def paginas(ruta, carpeta):
            archivos = [Path(carpeta) / f"PDF-{n}.jpg" for n in range(7)]
            for archivo, contenido in zip(archivos, contenidos):
                archivo.write_bytes(contenido)
            return archivos

        ok = dict(puntos=100, evidencia="Páginas completas", problemas=[])
        with patch.object(jueces, "paginas", side_effect=paginas), patch.object(jueces, "evaluar", return_value=ok) as evaluar:
            jueces.visual(args, None)
            self.assertEqual(evaluar.call_count, 2)
            contenidos[-1] = b"cambio"
            args.vuelta = 1
            resultado = jueces.visual(args, None)
            self.assertEqual(evaluar.call_count, 3)
            self.assertEqual(resultado["lecturas"][0]["reutilizado_de"], 0)
            self.assertNotIn("reutilizado_de", resultado["lecturas"][1])

    def test_contexto_reducido_no_cambia_decision_de_originalidad(self):
        args = SimpleNamespace(proveedor="ollama", contrastar_originalidad=True)
        completo = dict(ok=True, puntos=100)
        reducido = dict(ok=False, puntos=70)
        texto = "---\nfuentes: [Referencia]\nobjetivos: [Metadato prescindible]\n---\nContenido"
        with patch.object(jueces, "evaluar", side_effect=[completo, reducido]) as evaluar:
            informe = jueces.cruzar(args, "Originalidad", texto, "Muestras")
        self.assertTrue(informe["ok"])
        self.assertFalse(informe["contraste_contexto"]["coincide"])
        segundo = evaluar.call_args.args[2]
        self.assertIn("Referencia", segundo)
        self.assertIn("Contenido", segundo)
        self.assertNotIn("Metadato prescindible", segundo)
        self.assertEqual(evaluar.call_args.args[3], "Muestras")

    def test_limite_del_proveedor_se_aplica_al_dictamen(self):
        from threading import BoundedSemaphore
        args = SimpleNamespace(proveedor="ollama", limites_proveedor={"ollama": BoundedSemaphore(1)})

        def comprobar(motor, nombre, texto, contexto):
            self.assertFalse(args.limites_proveedor["ollama"].acquire(blocking=False))
            return dict(ok=True, puntos=100)

        with patch.object(jueces, "evaluar", side_effect=comprobar):
            jueces.cruzar(args, "Rigor", "texto")
            jueces.cruzar(args, "Rigor", "texto")

    def test_juez_incompleto(self):
        with patch.object(jueces, "consultar", return_value='{"puntos": 100}'):
            with self.assertRaises(RuntimeError):
                jueces.evaluar(None, "Currículo", "Texto de prueba")

    def test_respuesta_identica_detiene_el_ciclo_y_conserva_el_texto(self):
        with tempfile.TemporaryDirectory() as d, patch.object(aula, "SALIDA", Path(d)), \
                patch.object(aula, "consultar", side_effect=lambda a, p: respuesta_architect(a, p)
                             if p.startswith("ARCHITECT") else "incompleto") as proveedor:
            tarea = aula.iniciar(aula.configurar(dict(aula.EJEMPLO, tema="", titulo="Prueba", proveedor="chatgpt")))
            aula.ejecutar(tarea)
            self.assertEqual(tarea["estado"], "bloqueado")
            self.assertEqual(proveedor.call_count, 5)
            self.assertEqual(aula.recuperar_version(tarea)["texto"], "incompleto")
            self.assertTrue(tarea["plan_disponible"])
            self.assertEqual(tarea["archivos"], [])

    def test_plan_anterior_sin_texto_no_repite_diseno_y_solo_repara_dua(self):
        import yaml
        original = (ROOT / "tests/fixtures/energia.txt").read_text()
        fm, cuerpo = aula.parte_front_matter(original)
        ficha = yaml.safe_load(fm)
        dua = ficha.pop("dua")
        ficha.pop("objetivos")
        incompleto = "---\n" + yaml.safe_dump(ficha, allow_unicode=True) + "---" + cuerpo
        d = aula.configurar(dict(aula.EJEMPLO, grupo="fisica-quimica/3eso", tema="",
                                  titulo="Energía en casa", proveedor="chatgpt", revisor="local"))
        with tempfile.TemporaryDirectory() as tmp, patch.object(aula, "SALIDA", Path(tmp)), \
                patch.object(aula, "consultar", side_effect=[incompleto, json.dumps(dua)]) as modelo, \
                patch.object(aula, "revisar", side_effect=RuntimeError("Hasta aquí")) as validar:
            padre = aula.iniciar(d)
            plan = json.loads(plan_prueba({"criterios":["1.2"]}, d["sesiones"]))
            brain.guardar(aula.directorio(padre), "plan-0.json", plan)
            tarea = aula.iniciar(d)
            aula.ejecutar(tarea, continuar=aula.recuperar_version(padre))
            self.assertEqual(modelo.call_count, 2)
            self.assertEqual([x["rol"] for x in tarea["consumo"]], ["Redacción","Completar apoyos"])
            self.assertEqual(tarea["vuelta"], 0)
            self.assertNotIn("CURRÍCULO", modelo.call_args.args[1])
            validar.assert_called_once()
            self.assertEqual(aula.parte_front_matter(validar.call_args.args[2])[1].strip(), cuerpo.strip())
            self.assertEqual(aula.recuperar_version(tarea)["plan"], plan)

    def test_una_correccion_rota_conserva_el_plan_y_dictamen_del_borrador(self):
        original = (ROOT / "tests/fixtures/energia.txt").read_text()
        datos = aula.configurar(dict(aula.EJEMPLO, grupo="fisica-quimica/3eso", tema="",
                                      titulo="Energía en casa", proveedor="chatgpt"))
        plan = json.loads(plan_prueba({"criterios":["1.2"]}, datos["sesiones"]))
        revisado = dict(plan, objetivos=["Otro objetivo"])
        juicio = dict(nombre="Pedagogía", ok=False, problemas=[
            dict(apartado="Inicio", evidencia="Falta apoyo", correccion="Añadir un ejemplo")])
        def revisar(t, *args):
            t["jueces"] = [juicio]
            return ["Revisar el inicio"]
        with tempfile.TemporaryDirectory() as tmp, patch.object(aula,"SALIDA",Path(tmp)), \
                patch.object(aula,"revisar",side_effect=revisar), \
                patch.object(aula,"consultar",side_effect=[
                    json.dumps(plan), json.dumps(viabilidad_prueba(plan)), original,
                    json.dumps(revisado), json.dumps(viabilidad_prueba(revisado)), "roto", "roto"]):
            tarea = aula.iniciar(datos)
            aula.ejecutar(tarea)
            self.assertEqual(tarea["estado"], "bloqueado")
            recuperada = aula.recuperar_version(tarea)
            self.assertEqual(recuperada["jueces"], [juicio])
            self.assertEqual(recuperada["plan"], plan)
            self.assertIn("## Autoevaluación", recuperada["texto"])
            self.assertIn("Revisar el inicio", recuperada["errores"])
            self.assertTrue(any("Se esperaba una ficha YAML" in e or "Se conserva la versión anterior" in e
                                for e in recuperada["errores"]), recuperada["errores"])

    def test_jueces_concurrentes_y_consumo_ordenado(self):
        barrera = Barrier(3, timeout=5)

        def juzgar(args, nombre, texto, contexto):
            barrera.wait()
            args.consumo.append(nombre)
            return nombre

        revision = SimpleNamespace(consumo=[])
        nombres = ("Rigor", "Pedagogía", "Evaluación")
        with patch.object(jueces, "cruzar", side_effect=juzgar):
            informe = brain.revisar_contenido(revision, "QMD", [(n, "") for n in nombres])
        self.assertEqual(informe, list(nombres))
        self.assertEqual(revision.consumo, list(nombres))

    def test_plan_rechaza_criterios_ajenos(self):
        plan = json.loads(plan_prueba({"criterios": ["9.9"]}, 2))
        with self.assertRaises(ValueError):
            brain.validar_plan(plan, 2, ["1.1"])

    def test_ampliacion_mantiene_muestras_fuera_de_la_redaccion(self):
        muestra = dict(url="muestra", solo_contraste=True)
        args = SimpleNamespace(grupo="fisica-quimica/3eso", titulo="Energía", sitios_recomendados=["sitio"])
        hallazgo = dict(evidencia="Falta una fuente sobre potencia", origen="fuentes")
        fuente = dict(url="fuente")
        with patch.object(brain.recomendadas, "extractos", return_value=([fuente], [])) as extraer:
            dossier = brain.ampliar_dossier(args, dict(referencias=[muestra], avisos=[]), [hallazgo])
        self.assertIn("potencia", extraer.call_args.args[1])
        self.assertEqual(dossier["referencias"], [muestra, fuente])
        self.assertEqual(brain.fuentes_redaccion(dossier), [fuente])

    def test_sin_fuentes_originalidad_no_comprobada(self):
        with tempfile.TemporaryDirectory() as d, patch.object(aula, "SALIDA", Path(d)), \
                patch.object(jueces, "muestras", return_value=(0, [])), \
                patch.object(jueces, "consultar", return_value=json.dumps(
                    dict(puntos=100, evidencia="Ejemplo de prueba", problemas=[]))), \
                patch.object(jueces, "paginas", side_effect=imagen_simulada), \
                patch.object(aula, "renderizar") as render, \
                patch.object(jueces, "comprueba_archivos", return_value=2):
            def archivos(ruta, centro, formato, destino):
                for ext in (".pdf", ".docx"):
                    ruta.with_suffix(ext).write_text("prueba")
            render.side_effect = archivos
            tarea = aula.iniciar(aula.configurar(dict(aula.EJEMPLO, proveedor="chatgpt")))
            aula.ejecutar(tarea)
            self.assertEqual(tarea["estado"], "revision")
            self.assertEqual(len(tarea["jueces"]), 7)
            originalidad = next(j for j in tarea["jueces"] if j["nombre"] == "Originalidad")
            self.assertTrue(originalidad["no_comprobada"])
            self.assertIsNone(originalidad["puntos"])
            self.assertIsNone(originalidad["ok"])
            self.assertEqual(brain.correcciones([], [originalidad]), [])
            self.assertEqual(tarea["muestras"], [])
            self.assertTrue(any("Originalidad no comprobada" in aviso for aviso in tarea["avisos"]))
            aula.aprobar(tarea)
            self.assertEqual(tarea["estado"], "aprobado")
            self.assertEqual(next(j for j in tarea["jueces"] if j["nombre"] == "Originalidad")["no_comprobada"], True)

    def test_continuar_parte_del_borrador_y_hallazgos(self):
        respuesta = (ROOT / 'tests/fixtures/energia.txt').read_text()
        mensajes = []
        def modelo(args, prompt, imagenes=()):
            mensajes.append(prompt)
            if 'EVALUADOR INDEPENDIENTE' in prompt:
                return json.dumps(dict(puntos=100, evidencia='Apartado 1', problemas=[]))
            if '{"anterior":' in prompt:
                return json.dumps([dict(anterior="fragmento inexistente", nuevo="x")])
            return respuesta
        anterior = dict(texto='TEXTO DEL BORRADOR ANTERIOR', errores=['error anterior'], jueces=[])
        with tempfile.TemporaryDirectory() as d, patch.object(aula, 'SALIDA', Path(d)), \
                patch.object(aula, 'consultar', modelo), patch.object(jueces, 'consultar', modelo), \
                patch.object(jueces, 'muestras', return_value=(2, ['muestra'])), \
                patch.object(jueces, "paginas", side_effect=imagen_simulada):
            datos = aula.configurar(dict(aula.EJEMPLO, grupo='fisica-quimica/3eso', tema='',
                                        titulo='Energía en casa', proveedor='chatgpt', revisor='ollama'))
            tarea = aula.iniciar(datos)
            aula.ejecutar(tarea, continuar=anterior)
            self.assertEqual(tarea['estado'], 'revision', tarea.get('errores'))
            self.assertIn('TEXTO DEL BORRADOR ANTERIOR', mensajes[0])
            self.assertIn('error anterior', mensajes[0])
            self.assertIn('{"anterior":', mensajes[0])
            self.assertIn('Devuelve el tema completo.', mensajes[1])
            self.assertIn('TEXTO DEL BORRADOR ANTERIOR', mensajes[1])
            self.assertEqual(len(tarea['jueces']), 7)

    def test_jueces_informan_cuando_terminan(self):
        from types import SimpleNamespace
        import threading
        publicados = []
        permitir = threading.Event()
        def juicio(args, nombre, texto, contexto):
            if nombre == 'Rigor':
                self.assertTrue(permitir.wait(5))
            return dict(nombre=nombre, ok=True, puntos=100, problemas=[], evidencia='Comprobado')
        def publicar(j):
            publicados.append(j['nombre'])
            if j['nombre'] == 'Pedagogía':
                permitir.set()
        args = SimpleNamespace(consumo=[], simultaneas=2, al_terminar_juez=publicar)
        with patch.object(jueces, 'cruzar', side_effect=juicio):
            resultados = aula.brain.revisar_contenido(args, 'texto', [('Rigor', ''), ('Pedagogía', '')])
        self.assertEqual(publicados, ['Pedagogía', 'Rigor'])
        self.assertEqual([x['nombre'] for x in resultados], ['Rigor', 'Pedagogía'])
