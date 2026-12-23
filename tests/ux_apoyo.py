"""Apoyo reproducible para simulaciones de usuario de Aula Clara.

Levanta un servidor aislado con ``SALIDA`` y configuración temporales, cuentas
simuladas y respuestas de IA simuladas. No toca ``~/.config`` ni ``salida/aula``
del repositorio. Sirve tanto para explorar la interfaz con Playwright como para
las pruebas de aceptación de UX.

Uso mínimo::

    from ux_apoyo import entorno_ux
    with entorno_ux("demo") as ctx:
        print(ctx.url)
        # Playwright: sync_playwright() ... page.goto(ctx.url)
"""
from contextlib import ExitStack, contextmanager
from pathlib import Path
import json
import re
import sys
import tempfile
import threading
from types import SimpleNamespace
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

import aula  # noqa: E402
import cuentas  # noqa: E402
import curriculos  # noqa: E402
import jueces  # noqa: E402
import motores  # noqa: E402
from redaccion import criterios as criterios_curriculo  # noqa: E402
from validar import parte_front_matter  # noqa: E402

FIXTURE = (ROOT / "tests/fixtures/energia.txt").read_text(encoding="utf-8")
MUESTRA = "Ejemplo — Datos de prueba"
JUEZ_OK = {"puntos": 100, "evidencia": "Apartado 1, actividad guiada (simulación)", "problemas": []}


def _codigos_fixture(permitidos):
    """Códigos que usará el fixture adaptado (1.2 y 1.3, o los permitidos equivalentes)."""
    permitidos = list(permitidos or [])
    if not permitidos:
        return ["1.2", "1.3"]
    primero = "1.2" if "1.2" in permitidos else permitidos[0]
    segundo = "1.3" if "1.3" in permitidos else (permitidos[1] if len(permitidos) > 1 else primero)
    return [primero, segundo]


def plan_simulado(datos):
    """Plan válido para el grupo y las sesiones del encargo."""
    criterios = _codigos_fixture(datos.get("criterios"))
    sesiones = int(datos.get("sesiones") or 1)
    return json.dumps(dict(
        conocimientos_previos="Conocimientos previos del curso (simulación)",
        objetivos=["Explicar el tema con un ejemplo", "Resolver una actividad sencilla", "Justificar la respuesta"],
        limites="Se trabaja con modelos sencillos.",
        secuencia=[dict(
            sesion=i, actividad=f"Actividad de la sesión {i}",
            apoyo="Ejemplo resuelto y apoyo visual",
            evidencia="Explica el resultado o justifica la respuesta",
            criterios=criterios, minutos=20,
        ) for i in range(1, sesiones + 1)],
    ), ensure_ascii=False)


def _encargo(prompt):
    encontrado = re.search(r"ENCARGO\n(\{.*?\})\n", prompt)
    if not encontrado:
        return {}
    try:
        return json.loads(encontrado.group(1))
    except ValueError:
        return {}


def respuesta_redaccion(prompt):
    """Adapta la respuesta de ejemplo al tema y a los códigos del encargo."""
    encargo = _encargo(prompt)
    permitidos = re.search(r"Códigos permitidos: ([^\n]+)", prompt)
    codigos = [c.strip() for c in permitidos.group(1).split(",")] if permitidos else ["1.2", "1.3"]
    primero, segundo = _codigos_fixture(codigos)
    titulo = encargo.get("title") or "Energía en casa"
    curso = encargo.get("curso") or "3º ESO"
    tema = encargo.get("tema") or "13"
    texto = FIXTURE
    # Conserva 1.2/1.3 si son válidos; en otro caso usa los códigos permitidos.
    for viejo, nuevo in (("1.2", primero), ("1.3", segundo)):
        if viejo != nuevo:
            texto = texto.replace(viejo, nuevo)
    texto = re.sub(r"\| Curso y tema \|[^\n]*", f"| Curso y tema | {curso} · {tema} · {titulo} |", texto)
    if titulo != "Energía en casa":
        texto = texto.replace("Energía en casa", titulo)
    return texto


def _juez_de_prompt(prompt):
    encontrado = re.search(r"RÚBRICA\n([^.]+)\.", prompt)
    return encontrado.group(1).strip() if encontrado else ""


class IA:
    """Proveedor simulado. Registra las consultas para poder medir desperdicio."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.llamadas = []
        self.por_juez = {}
        self.puntos = 100
        self.error = None
        self.error_en = None
        self.pre_revision = []

    def __call__(self, args, prompt, imagenes=()):
        if prompt.startswith("CONTROL PREVIO"):
            rol = "pre-revisión"
        elif "EVALUADOR INDEPENDIENTE" in prompt:
            nombre = _juez_de_prompt(prompt)
            rol = f"juez:{nombre}"
        elif prompt.startswith("ARCHITECT"):
            rol = "diseño"
        elif prompt.startswith("Completa únicamente la autoevaluación"):
            rol = "completar:autoevaluación"
        elif prompt.startswith("Identifica los apoyos de aprendizaje"):
            rol = "completar:apoyos"
        elif "CORRECCIÓN." in prompt:
            rol = "redacción:corrección"
        else:
            rol = "redacción"
        self.llamadas.append(dict(proveedor=getattr(args, "proveedor", "?"), rol=rol,
                                  imagenes=bool(imagenes)))
        if self.error and (not self.error_en or self.error_en in prompt):
            raise RuntimeError(self.error)
        if rol == "diseño":
            datos = json.loads(prompt.split("DATOS\n", 1)[1])
            return plan_simulado(datos)
        if rol == "pre-revisión":
            return json.dumps({"hallazgos": self.pre_revision}, ensure_ascii=False)
        if rol.startswith("juez:"):
            nombre = rol.split(":", 1)[1]
            return json.dumps(self.por_juez.get(nombre, dict(JUEZ_OK, puntos=self.puntos)), ensure_ascii=False)
        if rol == "completar:autoevaluación":
            pares = [dict(id=f"pregunta-{i}", pregunta=f"Pregunta {i} sobre el tema (simulación)",
                          solucion=f"Respuesta razonada {i} (simulación).") for i in range(1, 9)]
            return json.dumps(pares, ensure_ascii=False)
        if rol == "completar:apoyos":
            return json.dumps(dict(
                representacion="Tabla y ejemplo resuelto (simulación).",
                accion_expresion="Explicación oral o escrita con huecos (simulación).",
                implicacion="Elección de una medida para casa (simulación).",
            ), ensure_ascii=False)
        return respuesta_redaccion(prompt)


def qmd_simulado(grupo="fisica-quimica/3eso", titulo="Energía en casa", sesiones=3):
    """Compone un QMD válido para el grupo usando el fixture adaptado."""
    args = SimpleNamespace(**{**aula.EJEMPLO, "grupo": grupo, "titulo": titulo,
                              "tema": "", "sesiones": sesiones, "proveedor": "chatgpt",
                              "revisor": "chatgpt", "visual": "chatgpt", "contexto": "",
                              "programacion": "", "solo_recomendadas": False,
                              "sitios_recomendados": [], "sin_coste": True})
    _, ficha, oficiales, fuente = aula.preparar_nuevo(args)
    codigos = list(oficiales)
    if len(codigos) == 1:
        codigos = [codigos[0], codigos[0]]
    prompt = ("ENCARGO\n" + json.dumps({"title": titulo, "curso": "3º ESO", "tema": "13"},
                                        ensure_ascii=False) + "\nCódigos permitidos: " + ", ".join(codigos))
    texto = respuesta_redaccion(prompt)
    return aula.componer(texto, ficha, oficiales, fuente)


def _falso_renderizar(ruta, centro, formato, destino):
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "tema.pdf").write_bytes(b"documento pdf simulado para pruebas de interfaz\n" * 40)
    (destino / "tema.docx").write_bytes(b"documento word simulado para pruebas de interfaz\n" * 40)


def _falsas_paginas(ruta, destino):
    imagen = Path(destino) / "PDF-1.jpg"
    imagen.write_bytes(b"\xff\xd8\xff\xd9")
    return [imagen]


class Contexto:
    """Recursos de una simulación aislada."""

    def __init__(self, raiz, url, http, sesiones, ia):
        self.raiz = raiz
        self.url = url
        self.http = http
        self.sesiones = sesiones
        self.ia = ia
        self.instalados = set()
        self.acciones_cliente = []

    @property
    def llamadas(self):
        return self.ia.llamadas

    def guardar_api(self, proveedor="deepseek", modelo="modelo-simulado", clave="clave-simulada"):
        """Guarda una clave en la configuración temporal (sin red)."""
        motores.cambiar(proveedor, dict(clave=clave, modelo=modelo))

    def conectar_chatgpt(self, conectado=True):
        archivo = cuentas.ARCHIVO
        if conectado:
            archivo.parent.mkdir(parents=True, exist_ok=True)
            archivo.write_text(json.dumps({"access_token": "token-simulado"}), encoding="utf-8")
        elif archivo.exists():
            archivo.unlink()

    def sembrar(self, *, estado="revision", grupo="fisica-quimica/3eso", titulo="Energía en casa",
                sesiones=3, proveedor="chatgpt", revisor=None, visual=None, centro="neutro",
                tema="", anterior=None, errores=None, paso=None, respuesta=False, plan=False,
                documento=True, jueces=None, muestras=None, auditoria=None, **extra):
        """Crea una versión guardada y la registra en el servidor en memoria.

        Devuelve el diccionario de la tarea. Los ficheros quedan en ``salida`` temporal.
        """
        revisor = proveedor if revisor is None else revisor
        visual = (revisor if visual is None else visual)
        sin_coste = extra.pop("sin_coste", True)
        if proveedor == "local":
            revisor = visual = "local"
        datos = aula.configurar(dict(
            grupo=grupo, centro=centro, proveedor=proveedor, revisor=revisor, visual=visual,
            titulo="" if tema else titulo, sesiones=sesiones, contexto="", programacion="",
            tema=tema, sin_coste=sin_coste,
        ))
        t = aula.iniciar(datos)
        carpeta = aula.directorio(t)
        carpeta.mkdir(parents=True, exist_ok=True)
        if documento:
            texto = qmd_simulado(grupo, datos["titulo"], datos["sesiones"])
            (carpeta / "tema.qmd").write_text(texto, encoding="utf-8")
            _falso_renderizar(carpeta / "tema.qmd", centro, "ambos", carpeta)
            archivos = ["tema.qmd", "tema.docx", "tema.pdf"]
        else:
            archivos = []
            if respuesta:
                (carpeta / "respuesta.txt").write_text(FIXTURE, encoding="utf-8")
                t["respuesta_disponible"] = True
            if plan:
                curriculo, _, oficiales = curriculos.ficha(grupo, "")
                if oficiales is None:
                    oficiales = criterios_curriculo(curriculo, grupo.split("/")[1])
                (carpeta / "plan-0.json").write_text(plan_simulado(dict(
                    criterios=list(oficiales), sesiones=sesiones)), encoding="utf-8")
                t["plan_disponible"] = True
        t.update(
            archivos=archivos,
            estado=estado,
            errores=list(errores or []),
            paso=paso or {
                "revision": "Pendiente de tu aprobación", "borrador": "Borrador disponible",
                "bloqueado": "Necesita correcciones", "error": "Proceso interrumpido",
                "trabajando": "Redactando el tema", "cola": "En espera",
                "corregir": "Corrección docente necesaria", "aprobado": "Aprobado por el docente",
            }.get(estado, estado),
            inicio_operacion=t["fecha"],
            vuelta=int(extra.pop("vuelta", 0)),
        )
        t["jueces"] = list(jueces or [])
        t["muestras"] = list(muestras or [])
        if estado in ("revision", "aprobado", "corregir"):
            if not t["jueces"]:
                t["jueces"] = [dict(nombre=n, puntos=100, minimo=minimo, ok=True,
                                    evidencia="Evidencia simulada", problemas=[]) for n, minimo in jueces_umbrales()]
            if muestras is None:
                t["muestras"] = ["Ejemplo"]
            t["comprobado"] = True
            t["controles"] = dict(errores=[], avisos=[], similitud=[], calculos=1, omitidas=0,
                                  legibilidad=dict(fernandez_huerta=70.0, szigriszt=60.0, palabras=900))
            t["fuentes"] = 684
            t["gasto"] = dict(consultas=8, roles={}, bloqueos={}, primera_ronda=True, medidas=8,
                              tokens=12000, euros=None, hallazgos=0, por_hallazgo=None)
            t["tiempos"] = {"Total": 12.5, "Fuentes": 0.1, "Redacción": 8.0, "Jueces de contenido": 3.0}
        if estado == "bloqueado":
            t["comprobado"] = bool(documento)
        if auditoria is not None:
            t["auditoria"] = auditoria
        if estado == "aprobado":
            t["aprobado"] = t["fecha"]
        if anterior:
            t["anterior"] = anterior
        if documento:
            t["huella"] = aula.huella(t)
        t.update(extra)
        aula.guardar(t)
        aula.TAREAS[t["id"]] = t
        return t


def jueces_umbrales():
    return list(jueces.UMBRALES.items())


@contextmanager
def entorno_ux(perfil="demo", sesiones=None, render_real=False, api=None, instalados=()):
    """Servidor temporal aislado con IA y cuentas simuladas.

    ``sesiones`` es el mapa de cuentas conectadas (por ejemplo ``{"chatgpt": True}``).
    ``api`` guarda claves simuladas por proveedor: ``{"deepseek": "modelo-simulado"}``.
    """
    sesiones = dict({"chatgpt": True, "claude": True} if sesiones is None else sesiones)
    with tempfile.TemporaryDirectory(prefix=f"aula-ux-{perfil}-") as tmp:
        raiz = Path(tmp)
        salida = raiz / "trabajos"
        salida.mkdir()
        config = raiz / "config"
        config.mkdir()
        motores_ruta = config / "motores.json"
        cuenta_archivo = config / "cuenta.json"
        if sesiones.get("chatgpt"):
            cuenta_archivo.write_text(json.dumps({"access_token": "token-simulado"}), encoding="utf-8")
        instalados = set(instalados)
        ia = IA(None)

        def cliente_simulado(p, instalar=False):
            ctx.acciones_cliente.append((p, instalar))
            if instalar:
                ctx.instalados.add(p)
                return
            if p not in ctx.instalados:
                raise ValueError("Instala primero el programa.")
            ctx.sesiones[p] = True
            ctx.acciones_cliente.append((p, "sesion"))

        with ExitStack() as pila:
            pila.enter_context(patch.object(aula, "SALIDA", salida))
            pila.enter_context(patch.object(motores, "RUTA", motores_ruta))
            pila.enter_context(patch.object(cuentas, "ARCHIVO", cuenta_archivo))
            pila.enter_context(patch.object(cuentas, "sesion", side_effect=lambda p: bool(sesiones.get(p))))
            pila.enter_context(patch.object(cuentas, "iniciar", side_effect=lambda puerto: "about:blank"))
            pila.enter_context(patch.object(
                cuentas, "completar", side_effect=lambda datos: (sesiones.update(chatgpt=True), "bienvenida")[1]))
            pila.enter_context(patch.object(
                motores, "modelos", side_effect=lambda p, clave: ["modelo-simulado", "modelo-vision"]))
            pila.enter_context(patch("shutil.which", side_effect=lambda p: p in instalados))
            pila.enter_context(patch.object(aula.clientes, "ejecutar", side_effect=cliente_simulado))
            pila.enter_context(patch.object(aula, "consultar", side_effect=ia))
            pila.enter_context(patch.object(jueces, "consultar", side_effect=ia))
            pila.enter_context(patch.object(jueces, "muestras", return_value=(684, [MUESTRA])))
            pila.enter_context(patch.object(jueces, "comprueba_archivos", return_value=2))
            if not render_real:
                pila.enter_context(patch.object(aula, "renderizar", side_effect=_falso_renderizar))
                pila.enter_context(patch.object(jueces, "paginas", side_effect=_falsas_paginas))
            for p, modelo in (api or {}).items():
                motores.cambiar(p, dict(clave="clave-simulada", modelo=modelo))
            aula.TAREAS.clear()
            http = aula.servidor(0)
            url = f"http://127.0.0.1:{http.server_port}"
            threading.Thread(target=http.serve_forever, daemon=True).start()
            ctx = Contexto(raiz, url, http, sesiones, ia)
            ctx.instalados = instalados
            ctx.cliente_simulado = cliente_simulado
            ia.ctx = ctx
            try:
                yield ctx
            finally:
                http.shutdown()
                http.server_close()
                aula.TAREAS.clear()
