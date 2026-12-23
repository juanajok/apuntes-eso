"""Pruebas de aceptación de la experiencia docente (spec 010).

Servidor temporal, cuentas e IA simuladas. No usa servicios reales ni toca la
configuración del usuario. Se ejecuta con:

    .venv/asistente/bin/python tests/navegador_ux.py chromium
"""
from pathlib import Path
import sys
import time

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import aula  # noqa: E402
import jueces  # noqa: E402
from ux_apoyo import entorno_ux  # noqa: E402


def abrir(page, ctx):
    page.goto(ctx.url)
    expect(page.locator("#cabecera")).to_contain_text("bienvenida")
    page.get_by_text("Continuar sin IA").click()
    expect(page.locator("#cabecera")).not_to_be_visible()
    expect(page.locator("#empezar")).to_be_focused()


def esperar_tarea(previas, *, timeout=90):
    inicio = time.time()
    while time.time() - inicio < timeout:
        tareas = list(aula.TAREAS.values())
        if len(tareas) > previas and tareas[-1]["estado"] not in ("cola", "trabajando"):
            return tareas[-1]
        time.sleep(0.25)
    raise AssertionError("La tarea no terminó a tiempo")


def probar_formulario(pw):
    """Catalogar sin temas, búsqueda, manual, programación, fuentes y costes."""
    with entorno_ux("ux-form", sesiones={"chatgpt": True}) as ctx:
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 920})
        errores, externas = [], []
        page.on("pageerror", lambda e: errores.append(str(e)))
        page.on("request", lambda r: externas.append(r.url) if r.url.startswith("http") and not r.url.startswith(ctx.url) else None)
        abrir(page, ctx)
        # Un grupo sin apuntes pasa a Nuevo con IA y explica el vacío.
        page.select_option("#etapa", "primaria")
        page.select_option("#materia", label="Matemáticas")
        page.select_option("#grupo", "matematicas/6primaria")
        expect(page.locator('input[name=modo][value=nuevo]')).to_be_checked()
        expect(page.locator("#deIA")).to_be_visible()
        expect(page.locator("#sinTemas")).to_be_hidden()
        expect(page.locator("#explicaModo")).to_contain_text("No hay apuntes preparados")
        expect(page.locator("#deLista")).to_be_hidden()
        # Búsqueda con feedback y Enter elige la única coincidencia.
        page.fill("#buscarTema", "fracciones")
        expect(page.locator("#ayudaTema")).to_contain_text("propuestas encontradas")
        assert page.locator("#temario option").count() > 1
        page.fill("#buscarTema", "")
        page.select_option("#temario", index=1)
        assert page.input_value("#titulo") == page.input_value("#temario") != ""
        # Sin claves no se habla de pagos. La vía manual se ofrece una sola vez.
        expect(page.locator("#pagos")).to_be_hidden()
        expect(page.locator("#usarManual")).to_be_hidden()
        page.click("#cambiarModo")
        expect(page.locator("#proveedor")).to_have_value("gemini-web")
        expect(page.locator("#cambiarModo")).to_contain_text("Volver a la redacción automática")
        expect(page.locator("#empezar")).to_contain_text("Empezar con Gemini")
        page.click("#cambiarModo")
        # Proyecto requiere programación: error por línea y filtro limpio al cambiar de grupo.
        page.select_option("#etapa", "eso")
        page.select_option("#materia", label="Proyecto")
        page.select_option("#grupo", "proyecto/3eso")
        expect(page.locator("#campoProgramacion")).to_be_visible()
        expect(page.locator("#buscarTema")).to_have_value("")
        page.fill("#titulo", "Mi proyecto")
        page.fill("#programacion", "Criterio 1.1: Diseña un proyecto.\n1.2 Expone el resultado.")
        page.click("#empezar")
        expect(page.locator("#errorProgramacion")).to_be_visible()
        expect(page.locator("#errorProgramacion")).to_contain_text("línea 1")
        expect(page.locator("#errorProgramacion")).to_contain_text("Criterio 1.1")
        page.fill("#programacion", "1.1 Diseña un proyecto.\n1.2 Expone el resultado.")
        expect(page.locator("#errorProgramacion")).to_be_hidden()
        expect(page.locator("#temario")).to_contain_text("Diseña un proyecto")
        page.fill("#buscarTema", "no existe esto")
        expect(page.locator("#temario")).to_be_disabled()
        expect(page.locator("#ayudaTema")).to_contain_text("No hay temas con esas palabras")
        page.fill("#buscarTema", "")
        previas = len(aula.TAREAS)
        page.click("#empezar")
        page.wait_for_selector("#trabajo:not([hidden])")
        nueva = esperar_tarea(previas)
        expect(page.locator("#estado")).to_have_text("Pendiente de tu aprobación", timeout=30000)
        expect(page.locator("#detalle")).to_contain_text("Programación del centro")
        expect(page.locator("#fuentes")).to_contain_text("y programación del centro")
        assert nueva["datos"]["programacion"].startswith("1.1 Diseña")
        # Fuentes recomendadas: contador y botón para usar solo el currículo.
        page.click("#crear")
        page.select_option("#etapa", "eso")
        page.select_option("#materia", label="Física y Química")
        page.select_option("#grupo", "fisica-quimica/3eso")
        page.locator(".modos label").first.click()
        expect(page.locator('input[name=modo][value=catalogo]')).to_be_checked()
        page.select_option("#tema", label="El trabajo científico, magnitudes y unidades")
        page.check("#soloRecomendadas")
        expect(page.locator("#cuentaSitios")).to_contain_text("20 de 20 sitios marcados")
        expect(page.locator("#rutaIA")).to_contain_text("20 sitios marcados")
        page.get_by_role("button", name="Usar solo el currículo").click()
        expect(page.locator("#cuentaSitios")).to_contain_text("Ningún sitio marcado")
        expect(page.locator("#rutaIA")).to_contain_text("Sin fuentes")
        expect(page.locator("#limite")).not_to_contain_text("clave de pago")
        expect(page.locator("#coste")).to_be_hidden()
        page.uncheck("#soloRecomendadas")
        # La barra fija móvil no tapa el control enfocado.
        page.set_viewport_size({"width": 320, "height": 640})
        page.locator("#tema").focus()
        caja = page.locator("#tema").bounding_box()
        barra = page.locator("#accionMovil").bounding_box()
        assert caja["y"] + caja["height"] <= barra["y"], (caja, barra)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errores, errores
        assert not externas, externas
        b.close()

    # API de pago: aviso de coste y CTA honesto si no hay revisión de páginas.
    with entorno_ux("ux-api", sesiones={}, api={"deepseek": "modelo-simulado"}) as ctx:
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 920})
        abrir(page, ctx)
        page.locator(".modos label").nth(1).click()
        page.select_option("#etapa", "eso")
        page.select_option("#materia", label="Física y Química")
        page.select_option("#grupo", "fisica-quimica/3eso")
        page.fill("#titulo", "Energía en casa")
        # Con los pagos bloqueados, la API configurada no aparece en los selectores;
        # el bloque de pagos explica por qué y permite autorizarla y seleccionarla.
        expect(page.locator("#seguro")).to_be_visible()
        expect(page.locator("#seguro")).to_be_checked()
        expect(page.locator("#apisGuardadas")).to_contain_text("No se usará ni se cobrará nada hasta que lo permitas")
        assert page.locator('#proveedor option[value="deepseek"]').count() == 0
        page.locator("#apisGuardadas button").click()
        expect(page.locator("#seguro")).not_to_be_checked()
        expect(page.locator("#proveedor")).to_have_value("deepseek")
        expect(page.locator("#revisor")).to_have_value("deepseek")
        expect(page.locator("#visual")).to_have_value("local")
        expect(page.locator("#notaVisual")).to_be_visible()
        expect(page.locator("#notaVisual")).to_contain_text("solo texto")
        assert page.locator('#visual option[value="deepseek"]').count() == 0
        expect(page.locator("#coste")).to_be_visible()
        expect(page.locator("#coste")).to_contain_text("cargos")
        expect(page.locator("#limite")).to_contain_text("clave de pago")
        expect(page.locator("#empezar")).to_contain_text("Redactar y revisar texto")
        b.close()
    print("formulario OK", flush=True)


def probar_editor(pw):
    """Edición segura, corrección por apartado, errores y permisos."""
    juzgados = [
        {"nombre": "Currículo", "puntos": 80, "minimo": 95, "ok": False,
         "evidencia": "Falta evidencia del criterio 1.2.", "problemas": [
             {"gravedad": "alta", "apartado": "2. Comparar en el mismo periodo",
              "evidencia": "La actividad 2 no pide justificar.", "correccion": "Añade una justificación."},
             {"gravedad": "media", "apartado": "Evaluación",
              "evidencia": "Revisa la evaluación.", "correccion": "Ajusta la evaluación."}]},
    ]
    with entorno_ux("ux-editor", sesiones={"chatgpt": True}) as ctx:
        t = ctx.sembrar(estado="bloqueado", jueces=juzgados,
                        paso="Hallazgos persistentes. Revisión docente necesaria",
                        errores=["Observación repetida en la ronda 3"])
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 920})
        errores = []
        page.on("pageerror", lambda e: errores.append(str(e)))
        abrir(page, ctx)
        page.click("#historial")
        page.locator(f'#lista .item[data-tarea="{t["id"]}"]').click()
        expect(page.locator("#estado")).to_contain_text("Hallazgos persistentes")
        # El botón tiene nombre accesible con el apartado.
        page.get_by_role("button", name="Corregir este apartado: «2. Comparar en el mismo periodo»").click()
        expect(page.locator("#seccionEditor")).to_be_visible()
        expect(page.locator("#seccionEditor option:checked")).to_have_text("2. Comparar en el mismo periodo")
        expect(page.locator("#estadoEditor")).to_contain_text("No has modificado")
        expect(page.get_by_role("button", name="Guardar y volver a revisar")).to_be_disabled()
        # Editar al final del apartado sin salto de línea no pega el siguiente ##.
        seccion = page.locator("#textoSeccion")
        seccion.fill(seccion.input_value() + "\nAñadido final")
        expect(page.locator("#estadoEditor")).to_contain_text("Se guardará como una versión nueva")
        page.get_by_role("button", name="Guardar y volver a revisar").click()
        expect(page.locator("#modal")).not_to_be_visible()
        nueva = esperar_tarea(1)
        assert nueva["anterior"] == t["id"]
        qmd = (aula.directorio(nueva) / "tema.qmd").read_text(encoding="utf-8")
        assert "Añadido final\n\n## " in qmd, qmd[qmd.find("Añadido final") - 80:qmd.find("Añadido final") + 120]
        expect(page.locator("#versionTrabajo")).to_contain_text("Versión 2 de 2")
        # Un hallazgo sin título coincidente no cae en silencio en la primera sección.
        page.click("#historial")
        page.locator(f'#lista .item[data-tarea="{t["id"]}"]').click()
        page.get_by_role("button", name="Corregir este apartado: «Evaluación»").click()
        expect(page.locator("#notaApartado")).to_contain_text("No se ha encontrado el apartado")
        expect(page.locator("#editor")).to_be_visible()
        expect(page.locator("#seccionEditor option:checked")).to_have_text("Ficha de la unidad")
        page.get_by_role("button", name="Cancelar").click()
        expect(page.locator("#modal")).not_to_be_visible()
        # El selector se reconstruye al añadir un ## en el texto completo.
        page.click("#editar")
        expect(page.locator("#seccionEditor")).to_be_visible()
        page.get_by_text("Ver y editar el texto completo").click()
        editor = page.locator("#editor")
        original = editor.input_value()
        editor.fill(original.replace("## 2. Comparar en el mismo periodo", "## 2 bis. Experimento\n\n## 2. Comparar en el mismo periodo"))
        page.select_option("#seccionEditor", label="Soluciones")
        assert page.locator("#textoSeccion").input_value().startswith("## Soluciones")
        # Cerrar con cambios pide confirmación; cancelar conserva el diálogo.
        page.once("dialog", lambda dialogo: dialogo.dismiss())
        page.get_by_role("button", name="Cancelar").click()
        expect(page.locator("#modal")).to_be_visible()
        page.once("dialog", lambda dialogo: dialogo.accept())
        page.get_by_role("button", name="Cancelar").click()
        expect(page.locator("#modal")).not_to_be_visible()
        expect(page.locator("#editar")).to_be_focused()
        # Error de sintaxis: se muestra en el diálogo, con foco y línea concreta.
        previas = len(aula.TAREAS)
        page.click("#editar")
        page.get_by_text("Ver y editar el texto completo").click()
        page.locator("#editor").fill(page.locator("#editor").input_value() + "\n\n[x](https://ejemplo.test)")
        page.get_by_role("button", name="Guardar y volver a revisar").click()
        expect(page.locator("#errorEditor")).to_be_visible()
        expect(page.locator("#errorEditor")).to_contain_text("[x]")
        expect(page.locator("#errorEditor")).to_be_focused()
        assert len(aula.TAREAS) == previas
        page.once("dialog", lambda dialogo: dialogo.accept())
        page.get_by_role("button", name="Cancelar").click()
        expect(page.locator("#modal")).not_to_be_visible()
        assert not errores, errores
        b.close()

    # Con pago pendiente, el botón de guardar exige autorización expresa.
    with entorno_ux("ux-pago", sesiones={"chatgpt": True}, api={"deepseek": "modelo-simulado"}) as ctx:
        t = ctx.sembrar(estado="bloqueado", proveedor="deepseek", revisor="deepseek",
                        visual="chatgpt", sin_coste=False, jueces=juzgados, documento=True)
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 920})
        abrir(page, ctx)
        page.click("#historial")
        page.locator(f'#lista .item[data-tarea="{t["id"]}"]').click()
        page.click("#editar")
        expect(page.locator("#permitirGastoEditor")).to_be_visible()
        page.locator("#textoSeccion").fill(page.locator("#textoSeccion").input_value() + "\nCambio")
        expect(page.get_by_role("button", name="Guardar y volver a revisar")).to_be_disabled()
        page.check("#permitirGastoEditor")
        expect(page.get_by_role("button", name="Guardar y volver a revisar")).to_be_enabled()
        page.once("dialog", lambda dialogo: dialogo.accept())
        page.get_by_role("button", name="Cancelar").click()
        b.close()
    print("editor OK", flush=True)


def probar_versiones(pw):
    """Versiones, aprobación informada, calidad, búsqueda, actividad y móvil."""
    with entorno_ux("ux-ver", sesiones={"chatgpt": True}) as ctx:
        v1 = ctx.sembrar(estado="revision", titulo="Tema con historial")
        v2 = ctx.sembrar(estado="aprobado", titulo="Tema con historial", anterior=v1["id"],
                         auditoria=dict(resultado="bien", nota="", independiente=True,
                                        fecha="2026-12-18T10:00:00"))
        listo = ctx.sembrar(estado="revision", titulo="Listo para aprobar")
        bio = ctx.sembrar(estado="revision", grupo="biologia-geologia/4eso", titulo="Ecología")
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 920})
        errores = []
        page.on("pageerror", lambda e: errores.append(str(e)))
        abrir(page, ctx)
        page.click("#historial")
        expect(page.locator("#lista .item")).to_have_count(4)
        # El panel cuenta la primera versión aprobada o auditada del trabajo.
        expect(page.locator("#medicion")).to_contain_text("1 de 3")
        expect(page.locator("#medicion")).to_contain_text("100 %")
        # La versión anterior no se puede aprobar y enlaza a la última.
        page.locator(f'#lista .item[data-tarea="{v1["id"]}"]').click()
        expect(page.locator("#versionTrabajo")).to_contain_text("Versión 1 de 2 · Versión anterior")
        expect(page.locator("#aprobar")).to_be_hidden()
        expect(page.locator("#avisos")).to_contain_text("Esta es una versión anterior")
        page.get_by_role("button", name="Abrir la última versión").click()
        expect(page.locator("#versionTrabajo")).to_contain_text("Versión 2 de 2 · Más reciente")
        expect(page.locator("#aprobar")).to_be_hidden()
        expect(page.locator("#estado")).to_contain_text("Aprobado")
        # Aprobar exige revisar los documentos y ofrece enlaces y cancelar.
        page.click("#historial")
        page.locator(f'#lista .item[data-tarea="{listo["id"]}"]').click()
        expect(page.locator("#estado")).to_contain_text("Pendiente")
        expect(page.locator("#versionTrabajo")).to_contain_text("Versión 1 de 1")
        page.click("#aprobar")
        expect(page.locator("#cabecera")).to_contain_text("Aprobación docente")
        expect(page.locator("#contenido a")).to_have_count(2)
        confirmar = page.get_by_role("button", name="Confirmar aprobación")
        expect(confirmar).to_be_disabled()
        page.check("#heComprobado")
        expect(confirmar).to_be_enabled()
        confirmar.click()
        expect(page.locator("#estado")).to_have_text("Aprobado por el docente")
        # Revisión docente: explica la regla y la independencia; al guardarla cuenta.
        page.click("#auditar")
        expect(page.locator("#cabecera")).to_contain_text("Revisión docente")
        expect(page.locator("#contenido")).to_contain_text("Esta versión es la que representa")
        expect(page.locator("#contenido")).to_contain_text("Solo cuenta en la tasa")
        page.select_option("#resultadoDocente", "menor")
        page.locator("#contenido textarea").fill("Revisar el título de una tabla")
        page.check("#independiente")
        page.get_by_role("button", name="Guardar revisión").click()
        expect(page.locator("#calidadTrabajo")).to_contain_text("Cambios menores")
        expect(page.locator("#calidadTrabajo")).to_contain_text("Independiente")
        # Repetir los siete controles avisa de que crea otra versión y gasta consultas.
        page.click("#revisarGuardado")
        expect(page.locator("#cabecera")).to_contain_text("Repetir los siete controles con IA")
        expect(page.locator("#contenido")).to_contain_text("consume hasta siete consultas")
        page.click("#cerrar")
        expect(page.locator("#modal")).not_to_be_visible()
        # Búsqueda natural: ordinales, orden y varios términos.
        page.click("#historial")
        expect(page.locator("#medicion")).to_contain_text("2 de 3")
        page.fill("#buscar", "4 ESO")
        expect(page.locator("#totalLista")).to_contain_text("1 de 4")
        expect(page.locator("#lista")).to_contain_text("Ecología")
        page.fill("#buscar", "Física 3º ESO")
        expect(page.locator("#totalLista")).to_contain_text("3 de 4")
        page.fill("#buscar", "Biología 4º ESO")
        expect(page.locator("#totalLista")).to_contain_text("1 de 4")
        page.fill("#buscar", "")
        # Al abrir desde Mis apuntes, la barra marca Mis apuntes.
        page.locator(f'#lista .item[data-tarea="{listo["id"]}"]').click()
        expect(page.locator("#historial")).to_have_attribute("aria-current", "page")
        expect(page.locator("#crear")).not_to_have_attribute("aria-current", "page")
        # Actividad: deshabilitado con 0, accesible y abre la tarea activa.
        page.click("#historial")
        expect(page.locator("#enCurso")).to_be_disabled()
        expect(page.locator("#enCurso")).to_have_attribute("aria-label", "En curso · 0. Sin trabajos en curso")
        activa = ctx.sembrar(estado="trabajando", titulo="En marcha", documento=False,
                             paso="Redactando el tema")
        page.evaluate("comprobarActividad()")
        expect(page.locator("#actividad")).to_have_text("En curso · 1")
        expect(page.locator("#enCurso")).to_be_enabled()
        expect(page.locator("#enCurso")).to_have_attribute("aria-label", "En curso · 1. Ver el trabajo en curso")
        page.click("#enCurso")
        expect(page.locator("#estado")).to_have_text("Redactando el tema")
        # En móvil, estado y evidencias van antes que las acciones.
        page.set_viewport_size({"width": 390, "height": 844})
        page.click("#volver")
        page.locator(f'#lista .item[data-tarea="{listo["id"]}"]').click()
        expect(page.locator("#estado")).to_contain_text("Aprobado")
        cajas = {k: page.locator(k).bounding_box() for k in ("#estado", "#resultados", "#enlaces")}
        assert cajas["#estado"]["y"] < cajas["#enlaces"]["y"], cajas
        assert cajas["#resultados"]["y"] < cajas["#enlaces"]["y"], cajas
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        # Progreso: fases locales y fase de jueces diferenciada.
        page.set_viewport_size({"width": 1440, "height": 920})
        page.click("#historial")
        local = ctx.sembrar(estado="trabajando", grupo="biologia-geologia/1eso",
                            proveedor="local", tema="06-celula", documento=False,
                            paso="Comprobando estructura y coincidencias literales")
        page.evaluate("consultar()")
        page.locator(f'#lista .item[data-tarea="{local["id"]}"]').click()
        expect(page.locator("#progresoTrabajo")).to_be_visible()
        expect(page.locator(".fasesTrabajo")).to_contain_text("Comprobación local")
        expect(page.locator(".fasesTrabajo")).not_to_contain_text("Revisar con IA")
        expect(page.locator(".fasesTrabajo .actual")).to_have_text("Comprobación local")
        expect(page.locator("#fuentes")).to_be_hidden()
        page.click("#historial")
        ia = ctx.sembrar(estado="trabajando", titulo="Con jueces", documento=False,
                         paso="Revisando el contenido en paralelo")
        page.evaluate("consultar()")
        page.locator(f'#lista .item[data-tarea="{ia["id"]}"]').click()
        expect(page.locator(".fasesTrabajo .actual")).to_have_text("Revisar con IA")
        expect(page.locator("#fuentes")).to_be_hidden()
        assert not errores, errores
        b.close()
    print("versiones OK", flush=True)


def probar_reintento(pw):
    """Reconfigurar un trabajo crea una versión enlazada, no un trabajo suelto."""
    with entorno_ux("ux-retry", sesiones={"chatgpt": True}) as ctx:
        t = ctx.sembrar(estado="revision", titulo="Tema para reintentar")
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 920})
        abrir(page, ctx)
        page.click("#historial")
        page.locator(f'#lista .item[data-tarea="{t["id"]}"]').click()
        page.click("#reintentar")
        expect(page.locator("#origenVersion")).to_be_visible()
        expect(page.locator("#origenVersion")).to_contain_text("versión nueva")
        expect(page.locator("#titulo")).to_have_value("Tema para reintentar")
        expect(page.locator('input[name=modo][value=nuevo]')).to_be_checked()
        page.click("#empezar")
        nueva = esperar_tarea(1)
        assert nueva["anterior"] == t["id"]
        expect(page.locator("#versionTrabajo")).to_contain_text("Versión 2 de 2")
        expect(page.locator("#estado")).to_have_text("Pendiente de tu aprobación", timeout=30000)
        b.close()
    print("reintento OK", flush=True)


def contenido_simulado(ok=True):
    return [dict(nombre=n, puntos=100 if ok else 70, minimo=m, ok=ok, evidencia="Evidencia",
                 problemas=[] if ok else [dict(gravedad="alta", apartado="Páginas",
                                               evidencia="Tabla cortada", correccion="Ajusta la tabla.")])
            for n, m in jueces.UMBRALES.items() if n != "Presentación"]


def probar_paginas(pw):
    """El docente revisa las páginas y registra su OK para cerrar el séptimo control."""
    with entorno_ux("ux-paginas", sesiones={"chatgpt": True}) as ctx:
        t = ctx.sembrar(estado="borrador", jueces=contenido_simulado(), muestras=["Ejemplo"],
                        revisor="chatgpt", visual="local")
        defectuosa = ctx.sembrar(estado="borrador", titulo="Con defectos",
                                 jueces=contenido_simulado(), muestras=["Ejemplo"],
                                 revisor="chatgpt", visual="local")
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 920})
        errores = []
        page.on("pageerror", lambda e: errores.append(str(e)))
        abrir(page, ctx)
        page.click("#historial")
        page.locator(f'#lista .item[data-tarea="{t["id"]}"]').click()
        expect(page.locator("#estado")).to_contain_text("Borrador disponible")
        expect(page.locator("#registrarPaginas")).to_be_visible()
        expect(page.locator("#avisoDoc")).to_contain_text("registra tu revisión de páginas")
        expect(page.locator("#aprobar")).to_be_hidden()
        page.click("#registrarPaginas")
        expect(page.locator("#cabecera")).to_contain_text("Registrar mi revisión de páginas")
        guardar = page.get_by_role("button", name="Guardar revisión de páginas")
        expect(guardar).to_be_disabled()
        page.select_option("#resultadoPaginas", "ok")
        expect(guardar).to_be_disabled()
        page.check("#heRevisadoPaginas")
        expect(guardar).to_be_enabled()
        guardar.click()
        expect(page.locator("#estado")).to_have_text("Pendiente de tu aprobación", timeout=15000)
        expect(page.locator("#resultados")).to_contain_text("Revisión docente")
        expect(page.locator("#resultados")).to_contain_text("no es una valoración de IA")
        expect(page.locator("#resultados .ok")).to_have_count(7)
        expect(page.locator("#aprobar")).to_be_visible()
        page.click("#aprobar")
        page.check("#heComprobado")
        page.get_by_role("button", name="Confirmar aprobación").click()
        expect(page.locator("#estado")).to_have_text("Aprobado por el docente")
        # Si hay defectos, la versión queda bloqueada y no se puede aprobar.
        page.click("#historial")
        page.locator(f'#lista .item[data-tarea="{defectuosa["id"]}"]').click()
        page.click("#registrarPaginas")
        page.select_option("#resultadoPaginas", "defectos")
        page.check("#heRevisadoPaginas")
        page.get_by_role("button", name="Guardar revisión de páginas").click()
        expect(page.locator("#notaPaginas")).to_be_focused()
        page.fill("#notaPaginas", "La tabla de la página 2 está cortada")
        page.get_by_role("button", name="Guardar revisión de páginas").click()
        expect(page.locator("#estado")).to_contain_text("corrige los defectos", timeout=15000)
        expect(page.locator("#aprobar")).to_be_hidden()
        expect(page.locator("#avisos")).to_contain_text("La tabla de la página 2 está cortada")
        expect(page.locator("#resultados")).to_contain_text("hay defectos")
        assert not errores, errores
        b.close()

    # Con solo DeepSeek: revisar un guardado con «Yo revisaré las páginas» (6 controles
    # de texto), registrar la revisión docente de páginas y aprobar.
    with entorno_ux("ux-revisar-paginas", sesiones={}, api={"deepseek": "modelo-simulado"}) as ctx:
        t = ctx.sembrar(estado="borrador", grupo="biologia-geologia/1eso", proveedor="local", tema="06-celula")
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 920})
        abrir(page, ctx)
        page.click("#historial")
        page.locator(f'#lista .item[data-tarea="{t["id"]}"]').click()
        page.click("#revisarGuardado")
        expect(page.locator("#cabecera")).to_contain_text("Revisar el apunte guardado")
        repetir = page.get_by_role("checkbox", name="Repetir notas a tres puntos")
        expect(repetir).not_to_be_checked()
        page.get_by_role("checkbox", name="Permitir servicios de pago para esta revisión").check()
        expect(repetir).not_to_be_checked()
        repetir.check()
        expect(page.locator("#cuentaRevision")).to_have_value("deepseek")
        expect(page.locator("#cuentaVisual option[value='local']")).to_have_count(1)
        page.select_option("#cuentaVisual", "local")
        expect(page.locator("#contenido")).to_contain_text("Las páginas de Word y PDF las revisarás tú")
        page.get_by_role("button", name="Iniciar los siete controles").click()
        nueva = esperar_tarea(1)
        assert nueva["datos"]["visual"] == "local"
        assert nueva["datos"]["repetir_cerca"] is True
        assert len(nueva["jueces"]) == 6
        expect(page.locator("#estado")).to_contain_text("Borrador disponible", timeout=15000)
        expect(page.locator("#registrarPaginas")).to_be_visible()
        page.click("#registrarPaginas")
        page.select_option("#resultadoPaginas", "ok")
        page.check("#heRevisadoPaginas")
        page.get_by_role("button", name="Guardar revisión de páginas").click()
        expect(page.locator("#estado")).to_have_text("Pendiente de tu aprobación", timeout=15000)
        page.click("#aprobar")
        page.check("#heComprobado")
        page.get_by_role("button", name="Confirmar aprobación").click()
        expect(page.locator("#estado")).to_have_text("Aprobado por el docente")
        b.close()
    print("páginas OK", flush=True)


def probar_originalidad(pw):
    """Sin fuentes adecuadas, Originalidad queda «No comprobada» y no bloquea el resto."""
    with entorno_ux("ux-originalidad", sesiones={"chatgpt": True}) as ctx:
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 920})
        errores = []
        page.on("pageerror", lambda e: errores.append(str(e)))
        abrir(page, ctx)
        page.select_option("#etapa", "bach")
        page.select_option("#materia", label="Cultura Audiovisual")
        page.select_option("#grupo", "cultura-audiovisual/1bach")
        expect(page.locator('input[name=modo][value=nuevo]')).to_be_checked()
        page.fill("#titulo", "Ejemplos de autores, géneros y obras")
        page.check("#soloRecomendadas")
        page.select_option("#visual", "local")
        page.click("#empezar")
        expect(page.locator("#estado")).to_have_text("Borrador disponible", timeout=30000)
        expect(page.locator("#avisos")).to_contain_text("Originalidad no comprobada")
        expect(page.locator("#resultados")).to_contain_text("No comprobada")
        expect(page.locator("#resultados")).to_contain_text("No había fuentes adecuadas para comparar")
        expect(page.locator("#resultados .ok")).to_have_count(5)
        expect(page.locator("#registrarPaginas")).to_be_visible()
        expect(page.locator("#aprobar")).to_be_hidden()
        t = list(aula.TAREAS.values())[-1]
        originalidad = next(j for j in t["jueces"] if j["nombre"] == "Originalidad")
        assert originalidad["no_comprobada"] is True
        assert originalidad["ok"] is None and originalidad["puntos"] is None
        assert t["muestras"] == []
        # Registra su revisión de páginas y la versión pasa a revisión docente.
        page.click("#registrarPaginas")
        page.select_option("#resultadoPaginas", "ok")
        page.check("#heRevisadoPaginas")
        page.get_by_role("button", name="Guardar revisión de páginas").click()
        expect(page.locator("#estado")).to_have_text("Pendiente de tu aprobación", timeout=15000)
        expect(page.locator("#aprobar")).to_be_visible()
        expect(page.locator("#resultados")).to_contain_text("No comprobada")
        page.click("#aprobar")
        expect(page.locator("#contenido")).to_contain_text("Originalidad: No comprobada")
        expect(page.locator("#contenido")).to_contain_text("La aprobación no certifica")
        confirmar = page.get_by_role("button", name="Confirmar aprobación")
        expect(confirmar).to_be_disabled()
        page.check("#heComprobado")
        expect(confirmar).to_be_enabled()
        confirmar.click()
        expect(page.locator("#estado")).to_have_text("Aprobado por el docente")
        expect(page.locator("#resultados")).to_contain_text("No comprobada")
        t = list(aula.TAREAS.values())[-1]
        originalidad = next(j for j in t["jueces"] if j["nombre"] == "Originalidad")
        assert originalidad["no_comprobada"] is True
        assert originalidad["ok"] is None and originalidad["puntos"] is None
        assert t["estado"] == "aprobado" and t["muestras"] == []
        guardado = (aula.directorio(t) / "informe.json").read_text(encoding="utf-8")
        assert "No comprobada" in guardado and "No había fuentes adecuadas" in guardado
        assert "no_comprobada" in guardado
        page.click("#historial")
        expect(page.locator("#lista")).to_contain_text("Originalidad no comprobada")
        assert not errores, errores
        b.close()
    print("originalidad OK", flush=True)


def probar_control(pw):
    """La pre-revisión se registra, corrige antes de los jueces y se ve en la ficha."""
    with entorno_ux("ux-control", sesiones={"chatgpt": True}) as ctx:
        hallazgo = dict(dimension="Pedagogía", gravedad="media", apartado="Inicio",
                        evidencia="Falta un ejemplo guiado antes de practicar.",
                        correccion="Añade un ejemplo y recorta la actividad final.")
        ctx.ia.pre_revision = [hallazgo]
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 920})
        errores = []
        page.on("pageerror", lambda e: errores.append(str(e)))
        abrir(page, ctx)
        page.select_option("#etapa", "eso")
        page.select_option("#materia", label="Física y Química")
        page.select_option("#grupo", "fisica-quimica/3eso")
        page.locator('input[name=modo][value=nuevo]').check()
        page.fill("#titulo", "Energía en casa")
        page.click("#empezar")
        expect(page.locator("#estado")).to_have_text("Pendiente de tu aprobación", timeout=30000)
        expect(page.locator("#preRevision")).to_be_hidden()
        page.click("#detalleRevision > summary")
        expect(page.locator("#preRevision")).to_be_visible()
        expect(page.locator("#preRevision")).to_contain_text("Primera lectura de la IA")
        expect(page.locator("#preRevision")).to_contain_text("Los fallos se corrigieron antes de los controles")
        expect(page.locator("#preRevision")).to_contain_text("Falta un ejemplo guiado")
        expect(page.locator("#preRevision")).to_contain_text("no son notas")
        expect(page.locator("#preRevision")).to_contain_text("de forma independiente")
        expect(page.locator("#comprobaciones")).to_be_visible()
        expect(page.locator("#comprobaciones")).to_contain_text("Comprobaciones automáticas")
        expect(page.locator("#comprobaciones")).to_contain_text("Verificado por comprobaciones automáticas")
        expect(page.locator("#comprobaciones")).to_contain_text("Pendiente de valoración")
        expect(page.locator("#comprobaciones")).to_contain_text("Límites: 7 actividades")
        expect(page.locator("#comprobaciones")).to_contain_text("Evidencia curricular")
        expect(page.locator("#comprobaciones")).to_contain_text("Tiempos por sesión")
        expect(page.locator("#resultados .ok")).to_have_count(7)
        roles = [x["rol"] for x in ctx.ia.llamadas]
        assert "pre-revisión" in roles, roles
        t = list(aula.TAREAS.values())[-1]
        assert t["pre_revision"]["estado"] == "corregida"
        assert t["pre_revision"]["hallazgos"][0]["evidencia"].startswith("Falta un ejemplo")
        assert t["comprobaciones"]["verificadas"] and t["comprobaciones"]["pendientes"]
        guardado = (aula.directorio(t) / "informe.json").read_text(encoding="utf-8")
        assert "pre_revision" in guardado and "Falta un ejemplo guiado" in guardado
        assert "comprobaciones" in guardado
        assert not errores, errores
        b.close()
    print("control previo OK", flush=True)


def probar_criterios(pw):
    """La unidad puede acotar criterios y conservar el resto para la programación."""
    with entorno_ux("ux-criterios", sesiones={"chatgpt": True}) as ctx:
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 920})
        errores = []
        page.on("pageerror", lambda e: errores.append(str(e)))
        abrir(page, ctx)
        page.select_option("#etapa", "eso")
        page.select_option("#materia", label="Física y Química")
        page.select_option("#grupo", "fisica-quimica/3eso")
        page.locator('input[name=modo][value=nuevo]').check()
        page.fill("#titulo", "Energía en casa")
        # Lo opcional está plegado y, al rellenarlo, el resumen lo indica.
        expect(page.locator("#criteriosUnidad")).to_be_hidden()
        expect(page.locator("#cuentaOpcionales")).to_be_hidden()
        page.click("#opcionales summary")
        page.fill("#criteriosUnidad", "1.2, 1.3")
        page.fill("#materiales", "Fotograma accesible con transcripción y procedencia comprobable.")
        page.click("#opcionales summary")
        expect(page.locator("#cuentaOpcionales")).to_have_text("2 datos añadidos")
        page.click("#empezar")
        expect(page.locator("#estado")).to_have_text("Pendiente de tu aprobación", timeout=30000)
        expect(page.locator("#comprobaciones")).to_contain_text("Criterios de esta unidad: 1.2, 1.3")
        expect(page.locator("#comprobaciones")).to_contain_text("Resto para otras unidades")
        t = list(aula.TAREAS.values())[-1]
        assert t["datos"]["materiales"] == "Fotograma accesible con transcripción y procedencia comprobable."
        assert t["programacion"]["unidad"] == ["1.2", "1.3"]
        assert "1.2" not in t["programacion"]["restantes"]
        assert t["programacion"]["restantes"]
        assert any("1.1" in c or "2.1" in c for c in t["programacion"]["restantes"])
        assert (aula.directorio(t) / "programacion-criterios.json").is_file()
        assert not errores, errores
        b.close()
    print("criterios OK", flush=True)


def main():
    with sync_playwright() as pw:
        probar_formulario(pw)
        probar_editor(pw)
        probar_versiones(pw)
        probar_reintento(pw)
        probar_paginas(pw)
        probar_originalidad(pw)
        probar_control(pw)
        probar_criterios(pw)
    print("UX OK", flush=True)


if __name__ == "__main__":
    main()
