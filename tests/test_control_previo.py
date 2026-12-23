import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import aula
import brain
import jueces
import limites
from test_aula import plan_prueba, imagen_simulada

FIXTURE = (ROOT / "tests/fixtures/energia.txt").read_text(encoding="utf-8")
HALLAZGO = dict(dimension="Pedagogía", gravedad="media", apartado="Inicio",
                evidencia="Falta un ejemplo guiado antes de la primera práctica.",
                correccion="Añade un ejemplo guiado y recorta la actividad 3.")


def responder_pre(hallazgos=None):
    return json.dumps({"hallazgos": [HALLAZGO] if hallazgos is None else hallazgos}, ensure_ascii=False)


def archivos(ruta, centro, formato, destino):
    for ext in (".pdf", ".docx"):
        ruta.with_suffix(ext).write_text("prueba")


def plan_con_minutos(datos=None, sesiones=3, criterios=None):
    plan = json.loads(plan_prueba(datos or {"criterios": criterios or ["1.2"]}, sesiones))
    for paso in plan["secuencia"]:
        paso["minutos"] = 20
        if criterios:
            paso["criterios"] = list(criterios)
    return plan


def datos_nuevos(*, visual="local", criterios=None, materiales=None):
    extra = {"criterios": criterios} if criterios is not None else {}
    if materiales is not None:
        extra["materiales"] = materiales
    return aula.configurar(dict(aula.EJEMPLO, grupo="fisica-quimica/3eso", tema="",
                                titulo="Energía en casa", proveedor="chatgpt",
                                revisor="chatgpt", visual=visual, **extra))


class PreRevision(unittest.TestCase):
    def test_prompt_y_parseo(self):
        vistos = []
        def consultar(args, prompt, imagenes=()):
            vistos.append(prompt)
            return responder_pre()
        args = SimpleNamespace(titulo="Energía", grupo="fisica-quimica/3eso", sesiones=3,
                               proveedor="chatgpt", consumo=[], vuelta=0)
        tope = limites.para("fisica-quimica/3eso")
        hallazgos = brain.pre_revisar(consultar, args, FIXTURE, "CURRÍCULO DE PRUEBA",
                                      plan_con_minutos(), tope, referencias=[])
        self.assertEqual(len(hallazgos), 1)
        self.assertEqual(hallazgos[0]["dimension"], "Pedagogía")
        self.assertEqual(args.consumo[-1]["rol"], "Pre-revisión")
        prompt = vistos[0]
        for parte in ("CONTROL PREVIO", "RÚBRICAS DE CONTENIDO", "Currículo", "Pedagogía",
                      "PRESUPUESTO DE ALCANCE", "CURRÍCULO DE PRUEBA", "PLAN DIDÁCTICO",
                      "DOCUMENTO", "currículo o el listado oficial"):
            self.assertIn(parte, prompt)

    def test_rechaza_protocolo_invalido(self):
        args = SimpleNamespace(titulo="T", grupo="fisica-quimica/3eso", sesiones=3,
                               proveedor="chatgpt", consumo=[], vuelta=0)
        tope = limites.para("fisica-quimica/3eso")
        for respuesta in ("[]", '{"hallazgos":[{"dimension":"Otra"}]}',
                          '{"hallazgos":[{"dimension":"Rigor","gravedad":"media","apartado":"A","evidencia":"B","correccion":"C"}],"nota":1}'):
            with self.subTest(respuesta=respuesta), self.assertRaises(RuntimeError):
                brain.pre_revisar(lambda a, p, i=(): respuesta, args, "texto", "curr", {}, tope, referencias=[])

    def test_tareas_de_pre_revision_son_del_redactor(self):
        tareas = brain.tareas_pre_revision([HALLAZGO, dict(HALLAZGO, gravedad="alta", apartado="B")])
        self.assertEqual([t["apartado"] for t in tareas], ["B", "Inicio"])
        self.assertTrue(all(t["responsable"] == "Writer" for t in tareas))

    def test_prompt_de_correccion_incluye_presupuesto_y_fuentes(self):
        tope = limites.para("fisica-quimica/3eso")
        prompt = brain.prompt_redaccion("ENCARGO", plan_con_minutos(), [HALLAZGO], "BORRADOR",
                                        tope=tope, sesiones=3)
        for parte in ("FUENTES", "no aumentes", "6000 palabras", "recorta o fusiona",
                      "currículo o el listado oficial", "BORRADOR"):
            self.assertIn(parte, prompt)


class ContextoCompletar(unittest.TestCase):
    def test_autoevaluacion_recibe_plan_criterios_y_presupuesto(self):
        pares = [dict(id=f"p{i}", pregunta=f"Pregunta {i}", solucion=f"Solución {i}") for i in range(1, 9)]
        vistos = []
        args = SimpleNamespace(sesiones=3, proveedor="chatgpt", consumo=[], vuelta=0)
        def consultar(a, prompt, imagenes=()):
            vistos.append(prompt)
            return json.dumps(pares)
        tope = limites.para("fisica-quimica/3eso")
        with tempfile.TemporaryDirectory() as tmp, patch.object(aula, "SALIDA", Path(tmp)), \
                patch.object(aula, "consultar", side_effect=consultar):
            t = aula.iniciar(datos_nuevos())
            _, ficha, oficiales, fuente = aula.preparar_nuevo(SimpleNamespace(**t["datos"]))
            antes, resto = FIXTURE.split("## Autoevaluación", 1)
            _, ampliar = resto.split("## Para ampliar", 1)
            borrador = aula.componer(antes + "## Para ampliar" + ampliar, ficha, oficiales, fuente)
            resultado = aula.completar_autoevaluacion(t, args, borrador, plan=plan_con_minutos(),
                                                     criterios=["1.2"], tope=tope)
        self.assertIn("autoevaluacion:", resultado)
        for parte in ("PLAN DIDÁCTICO", "CRITERIOS DEL CURSO", "PRESUPUESTO DE ALCANCE",
                      "currículo o el listado oficial", "BORRADOR"):
            self.assertIn(parte, vistos[0])

    def test_apoyos_recibe_plan_criterios_y_presupuesto(self):
        vistos = []
        args = SimpleNamespace(sesiones=3, proveedor="chatgpt", consumo=[], vuelta=0)
        respuesta = json.dumps(dict(representacion="Tabla", accion_expresion="Oral o escrita",
                                    implicacion="Elección"))
        def consultar(a, prompt, imagenes=()):
            vistos.append(prompt)
            return respuesta
        tope = limites.para("fisica-quimica/3eso")
        with tempfile.TemporaryDirectory() as tmp, patch.object(aula, "SALIDA", Path(tmp)), \
                patch.object(aula, "consultar", side_effect=consultar):
            t = aula.iniciar(datos_nuevos())
            resultado = aula.completar_apoyos(t, args, FIXTURE, plan=plan_con_minutos(),
                                              criterios=["1.2"], tope=tope)
        self.assertIn("representacion", resultado)
        for parte in ("PLAN DIDÁCTICO", "CRITERIOS DEL CURSO", "PRESUPUESTO DE ALCANCE",
                      "CUERPO"):
            self.assertIn(parte, vistos[0])


class ControlPrevioEnPipeline(unittest.TestCase):
    def ejecutar(self, *, correccion=None, hallazgos=None, pedagogia_falla=False,
                 respuestas_correccion=None, tope=None, plan_criterios=None, criterios=None,
                 materiales=None, inicial=FIXTURE, notas=(), evaluacion_falla=False, contraste=False):
        fixture = inicial
        notas = iter(notas)
        correccion = correccion or fixture
        pendientes = list(respuestas_correccion) if respuestas_correccion is not None else None
        vistos = []
        pedagogia = {"vistas": 0}
        evaluacion = {"vistas": 0}
        tope_prueba = tope or dict(actividades=7, palabras_min=0, palabras=6000,
                                   minutos_sesion=55, grupo="fisica-quimica/3eso",
                                   etapa="eso", asignatura="fisica-quimica")
        def modelo(args, prompt, imagenes=()):
            vistos.append(prompt)
            if prompt.startswith("ARCHITECT"):
                datos = json.loads(prompt.split("DATOS\n", 1)[1])
                return json.dumps(plan_con_minutos(datos, datos["sesiones"], plan_criterios))
            if prompt.startswith("CONTROL PREVIO"):
                return responder_pre(hallazgos)
            if "CORRECCIÓN." in prompt:
                if pendientes is not None:
                    return pendientes.pop(0) if pendientes else fixture
                return correccion
            return fixture
        def juez(args, prompt, imagenes=()):
            vistos.append(prompt)
            nombre = re.search(r"RÚBRICA\n([^.]+)\.", prompt)
            nombre = nombre.group(1).strip() if nombre else ""
            if contraste and nombre == "Rigor" and args.vuelta == 0:
                return json.dumps(dict(puntos=95, evidencia="Atribución imprecisa", problemas=[
                    dict(gravedad="media", origen="fuentes", apartado="Inicio",
                         evidencia="La fuente no indica esa potencia concreta",
                         correccion="Presentar el dato como supuesto del ejemplo")]))
            if evaluacion_falla and nombre == "Evaluación" and evaluacion["vistas"] < int(evaluacion_falla):
                evaluacion["vistas"] += 1
                return json.dumps(dict(puntos=70, evidencia="Solución desalineada", problemas=[
                    dict(gravedad="media", apartado="solucion-02",
                         evidencia="La solución 2 no responde a la pregunta",
                         correccion="Alinea la solución con el enunciado",
                         operacion="sustituir", objetivo="Alinear solución y pregunta",
                         preservar=["criterios", "actividades", "resto_autoevaluacion"])]))
            if nombre == "Pedagogía":
                nota = next(notas, 100)
                if nota < 90:
                    return json.dumps(dict(puntos=nota, evidencia=f"Guía {nota}", problemas=[
                        dict(gravedad="media", apartado="Inicio", evidencia=f"Guía {nota}",
                             correccion=f"Revisar ejemplo {nota}")]))
            if pedagogia_falla and nombre == "Pedagogía" and pedagogia["vistas"] == 0:
                pedagogia["vistas"] += 1
                return json.dumps(dict(puntos=70, evidencia="Falta guía", problemas=[
                    dict(gravedad="alta", apartado="Inicio", evidencia="Falta guía",
                         correccion="Añade una guía")]))
            return json.dumps(dict(puntos=100, evidencia="Correcto", problemas=[]))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with patch.object(aula, "SALIDA", Path(tmp.name)), \
                patch.object(aula.limites, "para", return_value=tope_prueba), \
                patch.object(aula, "consultar", side_effect=modelo), \
                patch.object(jueces, "consultar", side_effect=juez), \
                patch.object(jueces, "muestras", return_value=(2, ["muestra"])), \
                patch.object(aula, "renderizar", side_effect=archivos), \
                patch.object(jueces, "comprueba_archivos", return_value=2):
            tarea = aula.iniciar(datos_nuevos(criterios=criterios, materiales=materiales))
            aula.ejecutar(tarea)
            return tarea, vistos, Path(tmp.name) / tarea["id"]

    def test_dos_recortes_dejan_tres_correcciones_de_calidad(self):
        larga = FIXTURE + "\n\n" + "ejemplo " * 1600
        tope = dict(limites.para("fisica-quimica/3eso"), palabras_min=0, palabras=1500)
        recorte = json.dumps([dict(anterior="dato " * 299 + "dato", nuevo="")])
        versiones = [FIXTURE.replace("funciona a", verbo + " a")
                     for verbo in ("trabaja", "opera", "rinde")]
        tarea, _, carpeta = self.ejecutar(
            inicial=larga + "dato " * 300, hallazgos=[], notas=[70, 75, 80, 100],
            tope=tope, respuestas_correccion=[recorte, "[]", FIXTURE, *versiones])
        self.assertEqual(tarea["estado"], "borrador", tarea.get("errores"))
        self.assertEqual([h["categoria"] for h in tarea["historial"]],
                         ["extension", "extension", "calidad", "calidad", "calidad"])
        self.assertEqual(tarea["presupuestos"]["calidad"], 3)
        self.assertEqual(len(list((carpeta / "versiones").glob("evaluada-*.qmd"))), 4)

    def test_regresion_recupera_texto_evaluado_tras_pre_revision_y_plan(self):
        revisada = FIXTURE.replace("funciona a", "trabaja a")
        peor = FIXTURE.replace("funciona a", "opera a")
        tarea, vistos, carpeta = self.ejecutar(
            respuestas_correccion=[json.dumps([dict(anterior="funciona a", nuevo="trabaja a")]),
                                   peor], notas=[80, 60])
        informe = json.loads((carpeta / "informe.json").read_text())
        self.assertEqual(tarea["estado"], "bloqueado", tarea.get("errores"))
        self.assertTrue(informe["seleccion"]["regresion"])
        self.assertEqual(informe["version_principal"], "versiones/evaluada-v0.qmd")
        texto = (carpeta / "tema.qmd").read_text()
        self.assertIn("La lámpara trabaja a 10 W.", texto)
        self.assertEqual(texto, (carpeta / informe["version_principal"]).read_text())
        self.assertTrue(any("RÚBRICA" in p and texto in p for p in vistos))
        self.assertEqual((carpeta / "respuesta.txt").read_text().strip(), revisada.strip())
        self.assertIn("La lámpara opera a 10 W.", (carpeta / "versiones/evaluada-v1.qmd").read_text())
        self.assertEqual(informe["jueces"], informe["historial"][0]["jueces"])
        self.assertEqual(informe["errores"], informe["historial"][0]["errores"])
        with patch.object(aula, "SALIDA", carpeta.parent):
            self.assertEqual(aula.ultimo_plan(informe).name, "plan-0.json")

    def test_correccion_local_reevalua_solo_dimensiones_afectadas(self):
        local = json.dumps([dict(
            anterior="2. Al dividir 250 entre 1000 obtenemos 0,25 kW.",
            nuevo="2. Al dividir 250 entre 1000 obtenemos 0,25 kW; 250 W son 0,25 kW.")])
        tarea, vistos, carpeta = self.ejecutar(
            hallazgos=[], respuestas_correccion=[local], evaluacion_falla=True)
        self.assertIn(tarea["estado"], ("revision", "borrador"), tarea.get("errores"))
        self.assertTrue(all(j.get("ok") for j in tarea["jueces"] if not j.get("no_comprobada")))
        self.assertEqual(tarea["presupuestos"]["calidad"], 1)
        rubricados = [re.search(r"RÚBRICA\n([^.]+)\.", p).group(1)
                      for p in vistos if re.search(r"RÚBRICA\n([^.]+)\.", p)]
        self.assertEqual(rubricados.count("Evaluación"), 2)
        self.assertEqual(rubricados.count("Rigor"), 2)
        self.assertEqual(rubricados.count("Currículo"), 1)
        self.assertEqual(rubricados.count("Pedagogía"), 1)
        self.assertEqual(rubricados.count("Accesibilidad"), 1)
        self.assertEqual(rubricados.count("Originalidad"), 2)
        reutilizados = [j["nombre"] for j in tarea["jueces"] if j.get("reutilizado_de") is not None]
        self.assertEqual(set(reutilizados), {"Currículo", "Pedagogía", "Accesibilidad"})
        self.assertEqual(len(tarea["jueces"]), 6)
        self.assertTrue(any("Corrección localizada" in a for a in tarea.get("avisos", [])))
        self.assertTrue((carpeta / "versiones" / "evaluada-v1.qmd").is_file())

    def test_contraste_sin_nuevas_fuentes_conserva_plan_y_corrige_fragmento(self):
        local = json.dumps([dict(anterior="La lámpara funciona a 10 W.",
                                 nuevo="Supón que la lámpara funciona a 10 W.")])
        tarea, vistos, carpeta = self.ejecutar(hallazgos=[], contraste=True,
                                               respuestas_correccion=[local])
        self.assertEqual(tarea["estado"], "borrador", tarea.get("errores"))
        self.assertEqual(sum(p.startswith("ARCHITECT") for p in vistos), 1)
        self.assertIn("Supón que la lámpara", (carpeta / "tema.qmd").read_text())
        self.assertEqual(sum(x["rol"] == "Rigor" for x in tarea["consumo"]), 2)

    def test_local_reutiliza_la_ultima_evaluacion_del_texto_base(self):
        anterior = FIXTURE.replace("funciona a", "trabaja a")
        local = json.dumps([dict(anterior="Al dividir 250", nuevo="Cuando dividimos 250")])
        tarea, _, _ = self.ejecutar(hallazgos=[], notas=[70, 100], evaluacion_falla=2,
                                    respuestas_correccion=[anterior, local])
        pedagogia = next(j for j in tarea["jueces"] if j["nombre"] == "Pedagogía")
        self.assertEqual(pedagogia.get("reutilizado_de"), 1)
        self.assertTrue(pedagogia["ok"])

    def test_local_mixta_exige_revision_completa(self):
        tareas = [dict(juez="Evaluación", apartado="Soluciones")]
        base = FIXTURE.replace("## Resumen visual", "## Comparar consumos {#act-04}\nCalcula.\n## Resumen visual")
        cambio = base.replace("Al dividir 250", "Dividiendo 250").replace("Calcula.", "Compara.")
        self.assertEqual(aula._dimensiones_reevaluar(tareas, base, cambio),
                         set(aula.DIMENSIONES_CONTENIDO))

    def test_local_descarta_y_registra_cambios_en_dos_pares_markdown(self):
        cambios = json.dumps([dict(anterior="Al dividir 250", nuevo="Dividiendo 250"),
                              dict(anterior="El kWh expresa", nuevo="El kWh indica")])
        tarea, _, carpeta = self.ejecutar(hallazgos=[], evaluacion_falla=True,
            respuestas_correccion=[cambios, FIXTURE.replace("Al dividir 250", "Dividiendo 250")])
        texto = (carpeta / "tema.qmd").read_text()
        self.assertIn("El kWh expresa", texto)
        self.assertIn("Dividiendo 250", texto)
        rechazos = (carpeta / "versiones/rechazos").glob("*-respuesta.txt")
        self.assertTrue(any(p.read_text() == cambios for p in rechazos))

    def test_proteccion_y_dimensiones_de_correccion_local(self):
        plan = plan_con_minutos()
        tareas_sol = [dict(juez="Evaluación", apartado="solucion-09", responsable="Writer",
                           preservar=["criterios", "actividades", "resto_autoevaluacion"])]
        despues = FIXTURE.replace("2. Al dividir 250 entre 1000 obtenemos 0,25 kW.",
                                  "2. Al dividir 250 entre 1000 obtenemos 0,25 kW; 250 W son 0,25 kW.")
        self.assertEqual(aula._dimensiones_reevaluar(tareas_sol, FIXTURE, despues),
                         {"Evaluación", "Rigor"})
        tareas_act = [dict(juez="Pedagogía", apartado="Actividad 1", responsable="Architect",
                           preservar=["criterios", "actividades", "resto_autoevaluacion"])]
        self.assertEqual(aula._dimensiones_reevaluar(tareas_act, FIXTURE, despues),
                         set(aula.DIMENSIONES_CONTENIDO))
        # Cambiar un criterio con preservación expresa debe rechazarse.
        fm, cuerpo = aula.parte_front_matter(FIXTURE)
        meta = yaml.safe_load(fm)
        meta["criterios_evaluacion"] = meta["criterios_evaluacion"][:1]
        cambiado = "---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False) + "---\n" + cuerpo
        with self.assertRaisesRegex(ValueError, "criterios_evaluacion"):
            aula._proteger_evidencias(FIXTURE, cambiado, tareas_sol)

    def test_pre_revision_se_registra_y_corrige_antes_de_los_jueces(self):
        tarea, vistos, carpeta = self.ejecutar()
        self.assertEqual(tarea["estado"], "borrador", tarea.get("errores"))
        p = tarea["pre_revision"]
        self.assertEqual(p["estado"], "corregida")
        self.assertTrue(p["corregida"])
        self.assertEqual(len(p["hallazgos"]), 1)
        self.assertEqual(p["hallazgos"][0]["dimension"], "Pedagogía")
        self.assertTrue(any("CONTROL PREVIO" in v for v in vistos))
        self.assertEqual([x["rol"] for x in tarea["consumo"]].count("Pre-revisión"), 1)
        self.assertTrue(tarea["comprobaciones"]["verificadas"])
        self.assertTrue(any(x["nombre"] == "Evidencia curricular" for x in tarea["comprobaciones"]["pendientes"]))
        guardado = (carpeta / "informe.json").read_text(encoding="utf-8")
        self.assertIn("pre_revision", guardado)
        self.assertIn("Falta un ejemplo guiado", guardado)
        self.assertTrue((carpeta / "versiones" / "inicial.qmd").is_file())
        self.assertTrue((carpeta / "versiones" / "aceptada-pre-revision-v0.qmd").is_file())
        registro = (carpeta / "versiones" / "registro.jsonl").read_text(encoding="utf-8")
        self.assertIn('"etiqueta": "aceptada-pre-revision-v0"', registro)

    def test_pre_revision_no_aplica_correccion_que_aumenta_carga(self):
        grande = FIXTURE + "\n\n" + "contenido añadido para empeorar la carga " * 300
        tarea, vistos, carpeta = self.ejecutar(correccion=grande)
        p = tarea["pre_revision"]
        self.assertEqual(p["estado"], "sin_correccion")
        self.assertFalse(p["corregida"])
        self.assertIn("aumenta la carga", p["motivo"])
        self.assertEqual(tarea["estado"], "borrador")
        self.assertNotIn("contenido añadido para empeorar", (carpeta / "tema.qmd").read_text(encoding="utf-8"))

    def test_guarda_version_inicial_y_rechazos_con_motivo(self):
        # El texto inicial y la propuesta rechazada deben quedar en la carpeta.
        grande = FIXTURE + "\n\n" + "relleno para aumentar la carga " * 120
        tarea, vistos, carpeta = self.ejecutar(
            respuestas_correccion=[grande, grande],
            hallazgos=[HALLAZGO])
        self.assertIn(tarea["estado"], ("borrador", "revision", "bloqueado"), tarea.get("errores"))
        inicial = carpeta / "versiones" / "inicial.qmd"
        self.assertTrue(inicial.is_file())
        registro = (carpeta / "versiones" / "registro.jsonl").read_text(encoding="utf-8")
        self.assertIn('"tipo": "version"', registro)
        self.assertIn('"etiqueta": "inicial"', registro)
        self.assertIn('"tipo": "rechazo"', registro)
        self.assertIn("aumenta la carga", registro)
        rechazos = list((carpeta / "versiones" / "rechazos").glob("*.qmd"))
        self.assertTrue(rechazos)
        self.assertIn("La lámpara funciona", rechazos[0].read_text(encoding="utf-8"))

    def test_correccion_de_juez_que_aumenta_carga_se_rechaza(self):
        grande = FIXTURE + "\n\n" + "contenido añadido tras el dictamen " * 300
        tarea, vistos, carpeta = self.ejecutar(correccion=grande, pedagogia_falla=True)
        self.assertEqual(tarea["estado"], "bloqueado")
        self.assertIn("aumenta la carga", " ".join(tarea.get("errores", [])))
        tema = (carpeta / "tema.qmd").read_text(encoding="utf-8")
        self.assertIn("## Autoevaluación", tema)
        self.assertNotIn("contenido añadido tras el dictamen", tema)
        self.assertTrue(tarea["jueces"])

    def test_pre_revision_reintenta_si_falta_una_seccion(self):
        # UX-50: la corrección por fragmentos rompe una sección; se reintenta completa.
        sin_ampliar = FIXTURE.split("## Para ampliar")[0]
        tarea, vistos, carpeta = self.ejecutar(respuestas_correccion=[sin_ampliar, sin_ampliar, FIXTURE])
        self.assertEqual(tarea["estado"], "borrador", tarea.get("errores"))
        p = tarea["pre_revision"]
        self.assertEqual(p["estado"], "corregida", p)
        self.assertTrue(p["corregida"])
        self.assertEqual(len(p["hallazgos"]), 1)
        tema = (carpeta / "tema.qmd").read_text(encoding="utf-8")
        self.assertIn("## Para ampliar", tema)
        correcciones = [v for v in vistos if "CORRECCIÓN." in v]
        self.assertEqual(len(correcciones), 3)
        self.assertIn("secciones obligatorias", correcciones[-1])
        self.assertIn("Para ampliar", correcciones[-1])

    def test_pre_revision_reintenta_si_aumenta_la_carga(self):
        # UX-51: la primera corrección cabe en el presupuesto, pero aumenta la carga.
        grande = FIXTURE + "\n\n" + "relleno para aumentar la carga " * 120
        tarea, vistos, carpeta = self.ejecutar(respuestas_correccion=[grande, grande, FIXTURE])
        self.assertEqual(tarea["estado"], "borrador", tarea.get("errores"))
        p = tarea["pre_revision"]
        self.assertEqual(p["estado"], "corregida", p)
        tema = (carpeta / "tema.qmd").read_text(encoding="utf-8")
        self.assertNotIn("relleno para aumentar la carga", tema)
        self.assertIn("## Para ampliar", tema)
        correcciones = [v for v in vistos if "CORRECCIÓN." in v]
        self.assertEqual(len(correcciones), 3)
        self.assertIn("aumenta la carga", correcciones[-1])
        self.assertIn("sin superar", correcciones[-1])
        self.assertIn("Recorta o fusiona", correcciones[-1])

    def test_minimo_es_aviso_y_no_bloquea_la_correccion(self):
        # UX-52: el mínimo de palabras se observa como aviso; no impide reducir ni aprobar.
        pequeno = FIXTURE.replace("La lámpara funciona a 10 W.", "")
        tarea, vistos, carpeta = self.ejecutar(
            respuestas_correccion=[pequeno, pequeno],
            tope=limites.para("fisica-quimica/3eso"))
        self.assertEqual(tarea["estado"], "borrador", tarea.get("errores"))
        self.assertEqual(tarea["pre_revision"]["estado"], "corregida", tarea["pre_revision"])
        self.assertTrue(tarea["comprobaciones"]["bajo_minimo"])
        self.assertLess(tarea["comprobaciones"]["carga"]["palabras"], 5000)
        tema = (carpeta / "tema.qmd").read_text(encoding="utf-8")
        self.assertNotIn("La lámpara funciona a 10 W.", tema)
        self.assertTrue(any("por debajo del mínimo" in a for a in tarea.get("avisos", [])), tarea.get("avisos"))

    def test_pre_revision_reintenta_si_falta_un_criterio_del_plan(self):
        # UX-53: la corrección debe conservar los criterios del plan vigente.
        fm, cuerpo = aula.parte_front_matter(FIXTURE)
        meta = yaml.safe_load(fm)
        meta["criterios_evaluacion"] = [c for c in meta["criterios_evaluacion"]
                                        if str(c["codigo"]) != "1.3"]
        meta["trazabilidad"] = [t for t in meta["trazabilidad"]
                               if str(t.get("criterio")) != "1.3"]
        sin_13 = "---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False) + "---\n" + cuerpo
        tarea, vistos, carpeta = self.ejecutar(
            respuestas_correccion=[sin_13, sin_13, FIXTURE],
            plan_criterios=["1.2", "1.3"])
        self.assertEqual(tarea["estado"], "borrador", tarea.get("errores"))
        self.assertEqual(tarea["pre_revision"]["estado"], "corregida", tarea["pre_revision"])
        tema = (carpeta / "tema.qmd").read_text(encoding="utf-8")
        self.assertIn("'1.3'", tema)
        correcciones = [v for v in vistos if "CORRECCIÓN." in v]
        self.assertGreaterEqual(len(correcciones), 3)
        self.assertIn("criterios_evaluacion", correcciones[-1])
        self.assertIn("plan vigente", correcciones[-1])

    def test_correccion_de_juez_reintenta_si_aumenta_la_carga(self):
        # UX-51 en la corrección dirigida por un juez: reintenta y no bloquea.
        grande = FIXTURE + "\n\n" + "relleno para aumentar la carga " * 120
        corregido = FIXTURE.replace("La lámpara funciona a 10 W.", "La lámpara trabaja a 10 W.")
        self.assertNotEqual(corregido, FIXTURE)
        tarea, vistos, carpeta = self.ejecutar(respuestas_correccion=[grande, corregido],
                                               pedagogia_falla=True, hallazgos=[])
        self.assertEqual(tarea["estado"], "borrador", tarea.get("errores"))
        self.assertEqual(tarea.get("errores", []), [])
        tema = (carpeta / "tema.qmd").read_text(encoding="utf-8")
        self.assertNotIn("relleno para aumentar la carga", tema)
        self.assertIn("La lámpara trabaja a 10 W.", tema)
        self.assertIn("## Para ampliar", tema)
        correcciones = [v for v in vistos if "CORRECCIÓN." in v]
        self.assertEqual(len(correcciones), 2)
        self.assertIn("aumenta la carga", correcciones[-1])
        self.assertIn("sin superar", correcciones[-1])
        self.assertIn("Recorta o fusiona", correcciones[-1])
        self.assertTrue(all(j.get("ok") or j.get("no_comprobada") for j in tarea["jueces"]))

    def test_practica_sin_soluciones_se_corrige_antes_de_los_jueces(self):
        from test_soluciones_practica import entrega
        tarea, vistos, carpeta = self.ejecutar(inicial=entrega(None), hallazgos=[],
                                               respuestas_correccion=[entrega()])
        self.assertEqual(tarea["estado"], "borrador", tarea.get("errores"))
        self.assertEqual([h["categoria"] for h in tarea["historial"]], ["formato"])
        correcciones = [v for v in vistos if "CORRECCIÓN." in v]
        self.assertEqual(len(correcciones), 1)
        self.assertIn("soluciones_actividades", correcciones[0].split("CORRECCIÓN.")[1])
        self.assertIn("## Soluciones de la práctica", (carpeta / "tema.qmd").read_text(encoding="utf-8"))

    def test_correccion_larga_se_recorta_sin_perder_los_arreglos(self):
        corregido = FIXTURE.replace("La lámpara funciona a 10 W.", "La lámpara trabaja a 10 W.")
        larga = corregido + "\n\n" + "relleno para aumentar la carga " * 120
        tarea, vistos, carpeta = self.ejecutar(respuestas_correccion=[larga, larga, corregido])
        # La primera respuesta no es una lista de fragmentos: se pide el texto completo.
        self.assertEqual(tarea["pre_revision"]["estado"], "corregida", tarea["pre_revision"])
        correcciones = [v for v in vistos if "CORRECCIÓN." in v]
        self.assertEqual(len(correcciones), 3)
        palabras = aula.controles.carga(FIXTURE)["palabras"]
        self.assertIn(f"El borrador tiene {palabras} palabras", correcciones[0])
        recorte = correcciones[-1]
        self.assertIn("La lámpara trabaja a 10 W.", recorte.split("\nBORRADOR\n")[1])
        self.assertIn("ya_aplicadas", recorte)
        self.assertIn("La lámpara trabaja a 10 W.", (carpeta / "tema.qmd").read_text(encoding="utf-8"))

    def test_correccion_larga_en_el_segundo_intento_tambien_se_recorta(self):
        # Spec 021: el primer intento no compone y el segundo es válido pero largo.
        rota = json.dumps([dict(anterior="## Para ampliar", nuevo="## Otra sección")])
        corregido = FIXTURE.replace("La lámpara funciona a 10 W.", "La lámpara trabaja a 10 W.")
        larga = corregido + "\n\n" + "relleno para aumentar la carga " * 120
        tarea, vistos, carpeta = self.ejecutar(respuestas_correccion=[rota, larga, corregido])
        self.assertEqual(tarea["pre_revision"]["estado"], "corregida", tarea["pre_revision"])
        self.assertEqual(sum("CORRECCIÓN." in v for v in vistos), 3)
        self.assertIn("La lámpara trabaja a 10 W.", (carpeta / "tema.qmd").read_text(encoding="utf-8"))

    def test_correccion_solo_se_recorta_una_vez(self):
        rota = json.dumps([dict(anterior="## Para ampliar", nuevo="## Otra sección")])
        larga = FIXTURE + "\n\n" + "relleno para aumentar la carga " * 120
        tarea, vistos, carpeta = self.ejecutar(respuestas_correccion=[rota, larga, larga, larga])
        self.assertEqual(tarea["pre_revision"]["estado"], "sin_correccion")
        self.assertIn("aumenta la carga", tarea["pre_revision"]["motivo"])
        self.assertEqual(sum("CORRECCIÓN." in v for v in vistos), 3)
        self.assertNotIn("relleno para", (carpeta / "tema.qmd").read_text(encoding="utf-8"))

    def test_criterios_unidad_y_trazabilidad(self):
        tarea, vistos, carpeta = self.ejecutar(criterios=["1.2", "1.3"],
                                               plan_criterios=["1.2", "1.3"])
        self.assertEqual(tarea["estado"], "borrador", tarea.get("errores"))
        programa = tarea["programacion"]
        self.assertEqual(programa["unidad"], ["1.2", "1.3"])
        self.assertNotIn("1.2", programa["restantes"])
        self.assertNotIn("1.3", programa["restantes"])
        self.assertTrue(programa["restantes"])
        self.assertTrue((carpeta / "programacion-criterios.json").is_file())
        self.assertTrue(tarea["viabilidad"]["valida"])
        self.assertTrue((carpeta / "viabilidad-0.json").is_file())
        self.assertEqual(tarea["programacion"]["evaluados"], ["1.2", "1.3"])
        fm, _ = aula.parte_front_matter((carpeta / "tema.qmd").read_text(encoding="utf-8"))
        meta = yaml.safe_load(fm)
        self.assertEqual([c["codigo"] for c in meta["criterios_evaluacion"]], ["1.2", "1.3"])
        self.assertTrue(any("Códigos permitidos" in v or "exactamente estos criterios" in v for v in vistos))
        guardado = (carpeta / "informe.json").read_text(encoding="utf-8")
        self.assertIn("programacion", guardado)
        self.assertIn("Los criterios restantes se conservan", guardado)

    def test_configurar_rechaza_criterios_ajenos(self):
        with self.assertRaisesRegex(ValueError, "no pertenecen"):
            datos_nuevos(criterios=["9.9"])

    def test_plan_exige_exactamente_los_criterios_de_la_unidad(self):
        plan = plan_con_minutos({"criterios": ["1.2"]}, 1, criterios=["1.2"])
        with self.assertRaisesRegex(ValueError, "exactamente los criterios"):
            brain.validar_plan(plan, 1, ["1.2", "1.3"], criterios_unidad=["1.2", "1.3"])
        plan2 = plan_con_minutos({"criterios": ["1.2", "1.3"]}, 1, criterios=["1.2", "1.3"])
        brain.validar_plan(plan2, 1, ["1.2", "1.3"], criterios_unidad=["1.2", "1.3"])

    def test_materiales_aportados_y_ausencia_en_los_prompts(self):
        material = "Fotograma accesible con transcripción y procedencia comprobable."
        tarea, vistos, carpeta = self.ejecutar(materiales=material)
        self.assertEqual(tarea["datos"]["materiales"], material)
        self.assertTrue(any("MATERIALES\n" + material in v for v in vistos))
        self.assertTrue(any("Usa solo estos materiales" in v for v in vistos))
        self.assertTrue(any("No supongas acceso a imágenes" in v for v in vistos))
        self.assertTrue(any("distinguen cita" in v for v in vistos))
        self.assertTrue(any("RÚBRICA" in v and "MATERIALES DISPONIBLES\n" + material in v for v in vistos))

        tarea2, vistos2, _ = self.ejecutar()
        self.assertTrue(any("No se han aportado materiales audiovisuales" in v for v in vistos2))
        self.assertTrue(any("No pidas observar" in v for v in vistos2))
        self.assertTrue(any("RÚBRICA" in v and "No se han aportado materiales audiovisuales" in v for v in vistos2))

    def test_reglas_de_materiales_terminos_tiempo_y_citas(self):
        _, vistos, _ = self.ejecutar()
        unido = " ".join(" ".join(vistos).split())
        for parte in (
            "No supongas acceso a imágenes",
            "Define los términos técnicos antes de usarlos",
            "No propongas ampliaciones de tiempo dentro de una sesión que ya consume su máximo",
            "No presentes citar como condición suficiente para reutilizar fragmentos",
            "no se ofrece ampliación de tiempo dentro de una sesión que ya consume su máximo",
        ):
            self.assertIn(parte, unido)

    def test_configurar_rechaza_materiales_excesivos(self):
        with self.assertRaisesRegex(ValueError, "6 000 caracteres"):
            datos_nuevos(materiales="x" * 6001)

    def test_viabilidad_exige_matriz_completa_y_tiene_respaldo(self):
        plan = plan_con_minutos({"criterios": ["1.2", "1.3"]}, 3, criterios=["1.2", "1.3"])
        args = SimpleNamespace(criterios=["1.2", "1.3"], titulo="Energía", grupo="fisica-quimica/3eso",
                               sesiones=3, materiales="")
        filas = [dict(criterio=c, contenido="Contenido", fuente="Dossier",
                      actividad="Actividad", producto="Producto", instrumento="Rúbrica", tiempo=20)
                 for c in ("1.2", "1.3")]
        valido = dict(criterios=[dict(codigo=c, viabilidad="viable", cobertura="evaluado",
                                      decision="Mantener", pendiente="") for c in ("1.2", "1.3")],
                      matriz=filas, faltan=[])
        self.assertEqual(brain.validar_viabilidad(valido, args, plan), [])
        self.assertTrue(brain.validar_viabilidad(dict(valido, faltan=["Falta fuente"]), args, plan))
        self.assertTrue(brain.validar_viabilidad(dict(valido, matriz=filas[:1]), args, plan))
        self.assertTrue(brain.validar_viabilidad(dict(valido, matriz=[dict(filas[0], tiempo="20"), filas[1]]), args, plan))
        # Un agente que responde JSON incompleto invalida la matriz (el pipeline rediseña).
        incompleto = brain.analizar_viabilidad(
            lambda *a, **k: json.dumps(dict(valido, faltan=["Falta fuente"])), args,
            {"curriculo": "currículo", "referencias": []}, plan,
            limites.para("fisica-quimica/3eso"))
        self.assertFalse(incompleto["valida"])
        self.assertTrue(incompleto["faltan"])
        # Una limitación declarada con cobertura parcial no bloquea: se conserva como limitación.
        parcial = dict(valido)
        parcial["criterios"] = [dict(codigo=c, viabilidad="parcial" if c == "1.2" else "viable",
                                      cobertura="trabajado_parcial" if c == "1.2" else "evaluado",
                                      decision="Trabajar 1.2 con las fuentes A-F", pendiente="Otros hitos")
                                for c in ("1.2", "1.3")]
        parcial["faltan"] = ["Faltan orígenes del lenguaje fotográfico; se declara limitación"]
        con_limites = brain.analizar_viabilidad(
            lambda *a, **k: json.dumps(parcial), args,
            {"curriculo": "currículo", "referencias": []}, plan,
            limites.para("fisica-quimica/3eso"))
        self.assertTrue(con_limites["valida"], con_limites)
        self.assertEqual(con_limites["faltan"], [])
        self.assertTrue(con_limites["limitaciones"])
        self.assertEqual(con_limites["criterios"][0]["cobertura"], "trabajado_parcial")

        # Si el agente no devuelve JSON, se usa una matriz determinista y se avisa.
        respaldo = brain.analizar_viabilidad(lambda *a, **k: "no es json", args,
                                             {"curriculo": "currículo", "referencias": []}, plan,
                                             limites.para("fisica-quimica/3eso"))
        self.assertTrue(respaldo["valida"])
        self.assertEqual(respaldo["origen"], "fallback")
        self.assertEqual({f["criterio"] for f in respaldo["matriz"]}, {"1.2", "1.3"})

    def test_rango_evaluacion_prefiere_la_mejor_version(self):
        base = dict(problemas=[dict(gravedad="media")])
        r2 = [dict(nombre="Currículo", puntos=89, minimo=95, ok=False, problemas=[base, base]),
              dict(nombre="Rigor", puntos=94, minimo=98, ok=False, problemas=[base]),
              dict(nombre="Pedagogía", puntos=95, minimo=90, ok=True, problemas=[base]),
              dict(nombre="Accesibilidad", puntos=94, minimo=85, ok=True, problemas=[base, base]),
              dict(nombre="Evaluación", puntos=85, minimo=95, ok=False, problemas=[base, base, base])]
        r3 = [dict(nombre="Currículo", puntos=80, minimo=95, ok=False, problemas=[
                  dict(gravedad="alta"), base]),
              dict(nombre="Rigor", puntos=89, minimo=98, ok=False, problemas=[base, base]),
              dict(nombre="Pedagogía", puntos=85, minimo=90, ok=False, problemas=[base, base, base]),
              dict(nombre="Accesibilidad", puntos=93, minimo=85, ok=True, problemas=[base]),
              dict(nombre="Evaluación", puntos=94, minimo=95, ok=False, problemas=[base])]
        carga2 = dict(palabras=5982, actividades=7)
        carga3 = dict(palabras=5423, actividades=7)
        rango2 = aula._rango_evaluacion(r2, carga2)
        rango3 = aula._rango_evaluacion(r3, carga3, r2)
        self.assertEqual(rango2[0], 0)
        self.assertEqual(rango2[1], -2)
        self.assertEqual(rango3[3], 4)
        self.assertLess(rango2, rango3)
        mejor = aula._elegir_mejor([dict(vuelta=2, rango=rango2), dict(vuelta=3, rango=rango3)])
        self.assertEqual(mejor["vuelta"], 2)

    def test_presupuesto_excedido_bloquea_antes_de_los_jueces(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(aula, "SALIDA", Path(tmp)):
            t = aula.iniciar(datos_nuevos())
            ruta = aula.directorio(t) / "tema.qmd"
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(FIXTURE, encoding="utf-8")
            args = SimpleNamespace(proveedor="chatgpt", automatico=True, contexto="",
                                   titulo="Energía", grupo="fisica-quimica/3eso", sesiones=3, vuelta=0)
            tope = dict(actividades=7, palabras=800, minutos_sesion=55)
            with patch.object(jueces, "muestras", return_value=(2, ["muestra"])), \
                    patch.object(aula, "valida") as valida:
                valida.return_value = SimpleNamespace(errores=[], avisos=[])
                errores = aula.revisar(t, args, FIXTURE, "currículo", ruta, None, None, None, tope)
            self.assertTrue(errores)
            self.assertTrue(any("palabras" in e for e in errores))
            self.assertIn("comprobaciones", t)
            self.assertEqual(t["jueces"], [])
            valida.assert_called_once()


if __name__ == "__main__":
    unittest.main()
