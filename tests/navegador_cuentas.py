"""Primera ejecución, Mis cuentas y claves de API sin instalaciones reales.

Usa el banco aislado ``tests/ux_apoyo.py``: servidor temporal, cuentas e IA
simuladas, sin red, sin gasto y sin tocar ``~/.config`` ni ``salida/aula``.
"""
from pathlib import Path
import re
import sys
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))
import aula  # noqa: E402
import cuentas  # noqa: E402
import motores  # noqa: E402
from ux_apoyo import entorno_ux  # noqa: E402


def abrir(browser, url, ancho=1280, alto=900):
    pagina = browser.new_page(viewport=dict(width=ancho, height=alto))
    errores = []
    pagina.on("pageerror", lambda e: errores.append(str(e)))
    pagina.on("request", lambda r: errores.append(r.url) if r.url.startswith("http") and not r.url.startswith(url) else None)
    pagina.goto(url)
    expect(pagina.locator("#inicio")).to_be_visible()
    return pagina, errores


def modelos_simulados(p, clave):
    if clave == "clave-mala":
        raise ValueError("La clave no es válida o ha caducado. Vuelve a copiarla desde la web del proveedor.")
    return ["modelo-uno", "modelo-dos"]


def probar_base(browser):
    """Recorrido existente: conexión, API, borrado y creación de un trabajo."""
    with entorno_ux("base", sesiones={}, instalados=()) as ctx:
        pagina, errores = abrir(browser, ctx.url)
        expect(pagina.locator("#cabecera")).to_contain_text("bienvenida")
        pagina.get_by_text("Ver más opciones", exact=False).click()
        pagina.get_by_role("button", name="Conectar Google", exact=False).click()
        assert not ctx.acciones_cliente
        pagina.get_by_role("button", name="Instalar Google Antigravity", exact=True).click()
        pagina.get_by_role("button", name="Iniciar sesión en Google", exact=True).click()
        pagina.get_by_role("button", name="Usar esta cuenta", exact=True).click()
        assert ctx.acciones_cliente == [("agy", True), ("agy", False), ("agy", "sesion")], ctx.acciones_cliente
        pagina.locator(".modos label").nth(1).click()
        expect(pagina.locator("#proveedor")).to_have_value("agy")
        expect(pagina.locator("#visual")).to_have_value("local")
        ctx.sesiones["claude"] = True
        pagina.click("#cuentas")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        pagina.get_by_text("Volver al apunte", exact=True).click()
        pagina.select_option("#visual", "claude")
        expect(pagina.locator("#revisor")).to_have_value("agy")
        expect(pagina.locator("#visual")).to_have_value("claude")
        pagina.reload()
        expect(pagina.locator("#nombre")).to_have_text("La célula")
        expect(pagina.locator("#modal")).not_to_be_visible()
        pagina.set_viewport_size(dict(width=320, height=660))
        pagina.click("#accesoIA")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        pagina.get_by_text("Tengo una clave de acceso (API)").click()
        expect(pagina.locator("#cabecera")).to_have_text("Configura una clave de API")
        with patch.object(motores, "modelos", side_effect=modelos_simulados):
            pagina.select_option("#servicioApi", "deepseek")
            pagina.fill("#claveApi", "secreto-local")
            pagina.press("#claveApi", "Enter")
            pagina.fill("#buscarModelo", "uno")
            expect(pagina.locator("#modeloApi")).to_have_value("modelo-uno")
            pagina.get_by_role("button", name="Guardar en este equipo", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Servicio guardado")
            pagina.click("#cerrar")
            pagina.click("#accesoIA")
            expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
            pagina.get_by_role("button", name="Configurar DeepSeek", exact=False).click()
            expect(pagina.locator("#cabecera")).to_have_text("Configura una clave de API")
            pagina.get_by_role("button", name="Cambiar modelo con la clave guardada", exact=True).click()
            expect(pagina.locator("#modeloApi")).to_have_value("modelo-uno")
            pagina.fill("#buscarModelo", "ausente")
            expect(pagina.get_by_role("button", name="Guardar en este equipo", exact=True)).to_be_disabled()
            pagina.fill("#buscarModelo", "dos")
            pagina.get_by_role("button", name="Guardar en este equipo", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Servicio guardado")
            pagina.locator("#modal").get_by_role("button", name="Permitir cargos y usar DeepSeek", exact=False).click()
            expect(pagina.locator("#cabecera")).to_contain_text("Permitir cargos y usar DeepSeek")
            pagina.locator("#modal").get_by_role("button", name="Sí, permitir cargos y usar DeepSeek", exact=True).click()
            expect(pagina.locator("#modal")).not_to_be_visible()
            # En «Del catálogo» la revisión sigue siendo local (B-08); el coste no aparece.
            expect(pagina.locator("#nombre")).to_have_text("La célula")
            expect(pagina.locator("#revisor")).to_have_value("local")
            expect(pagina.locator("#coste")).to_be_hidden()
            expect(pagina.locator("#seguro")).not_to_be_checked()
            assert aula.motores.credenciales("deepseek") == ("secreto-local", "modelo-dos")
            assert "secreto-local" not in pagina.content()
        pagina.check("#seguro")
        expect(pagina.locator("#apisGuardadas")).to_contain_text("DeepSeek")
        expect(pagina.locator("#revisor")).to_have_value("local")
        pagina.click("#apisGuardadas button")
        expect(pagina.locator("#seguro")).not_to_be_checked()
        expect(pagina.locator("#revisor")).to_have_value("deepseek")
        expect(pagina.locator("#modal")).not_to_be_visible()
        aula.motores.borrar("deepseek")
        pagina.check("#seguro")
        pagina.locator(".modos label").nth(1).click()
        pagina.fill("#titulo", "   ")
        pagina.click("#empezar")
        expect(pagina.locator("#titulo")).to_be_focused()
        pagina.fill("#titulo", "Las plantas")
        pagina.click("#opcionales summary")
        pagina.fill("#contexto", "Actividades en parejas")
        pagina.click("#irResumen")
        expect(pagina.locator("#nombre")).to_be_focused()
        pagina.click("#irDatos")
        expect(pagina.locator("#titulo")).to_be_focused()
        expect(pagina.locator("#contexto")).to_have_value("Actividades en parejas")
        assert pagina.evaluate("document.documentElement.scrollWidth <= innerWidth")
        tarea = aula.iniciar(aula.configurar(aula.EJEMPLO))
        aula.TAREAS[tarea["id"]] = tarea
        try:
            pagina.reload()
            expect(pagina.locator("#actividad")).to_have_text("En curso · 1")
            pagina.click("#enCurso")
            expect(pagina.locator("#estado")).to_have_text("En espera")
            aula.actualizar(tarea, estado="trabajando", paso="Redactando el tema")
            # Una instancia antigua no anuncia la consulta individual.
            pagina.evaluate("delete catalogo.actividad")
            pagina.route("**/tareas/" + tarea["id"], lambda ruta: ruta.fulfill(status=404))
            pagina.evaluate("consultar()")
            expect(pagina.locator("#estado")).to_have_text("Redactando el tema")
            expect(pagina.locator("#error")).to_be_hidden()
            tarea["datos"].update(tema="", proveedor="chatgpt")
            aula.actualizar(tarea, estado="bloqueado", paso="Necesita correcciones",
                            errores=["Revisa objetivos y DUA."], plan_disponible=True)
            pagina.evaluate("consultar()")
            expect(pagina.locator("#resultados")).to_be_hidden()
            expect(pagina.locator("#avisoDoc")).to_contain_text("plan de clase")
            pagina.click("#continuarCorrecciones")
            expect(pagina.locator("#cabecera")).to_contain_text("Redactar desde el plan")
            pagina.click("#cerrar")
            aula.actualizar(tarea, respuesta_disponible=True)
            pagina.evaluate("consultar()")
            expect(pagina.locator("#enlaces a[href$='respuesta.txt']")).to_be_visible()
            expect(pagina.locator("#continuarCorrecciones")).to_have_text("Reparar el texto con IA")
            aula.actualizar(tarea, estado="borrador", paso="Terminado")
            pagina.evaluate("consultar()")
            expect(pagina.locator("#actividad")).to_have_text("En curso · 0")
            expect(pagina.locator("#enCurso")).to_be_disabled()
            pagina.click("#historial")
            expect(pagina.locator("#lista")).to_contain_text("La célula")
        finally:
            aula.TAREAS.pop(tarea["id"])
        assert not errores, errores
        pagina.close()


def probar_bienvenida(browser):
    """H-01, H-02, H-07, H-16: coste antes de avanzar, vía manual y móvil."""
    with entorno_ux("bienvenida", sesiones={}, instalados=()) as ctx:
        pagina, errores = abrir(browser, ctx.url, 320, 660)
        expect(pagina.locator("#cabecera")).to_contain_text("bienvenida")
        contenido = pagina.locator("#contenido")
        expect(contenido).to_contain_text("Usa tu plan")
        expect(contenido).to_contain_text("Usa tu suscripción")
        expect(contenido).to_contain_text("Solo texto")
        expect(contenido).to_contain_text("Texto y páginas")
        expect(contenido).to_contain_text("Instala Google Antigravity")
        expect(contenido).to_contain_text("cuota de tu suscripción")
        expect(contenido).to_contain_text("pueden cobrar por consulta")
        expect(contenido).to_contain_text("Solo se instala un programa si lo eliges")
        expect(contenido).to_contain_text("¿No sabes cuál elegir?")
        # H-16: «Continuar sin IA» se conserva y aclara; hay «Volver al apunte».
        expect(contenido).to_contain_text("Podrás conectar una cuenta cuando quieras")
        expect(pagina.get_by_text("Volver al apunte", exact=True)).to_be_visible()
        # H-02: vía manual visible como opción de primera clase.
        manual = pagina.get_by_role("button", name="Crear un tema nuevo sin configurar cuentas", exact=False)
        expect(manual).to_be_visible()
        expect(manual).to_contain_text("Gemini o Claude en otra pestaña")
        expect(manual).to_contain_text("Sin coste")
        # H-01/H-07: empezar sin cuenta se ve sin desplazar el diálogo en 320×660.
        api = pagina.get_by_text("Continuar sin IA", exact=True)
        caja = api.bounding_box()
        modal = pagina.locator("#modal").bounding_box()
        assert caja and modal, (caja, modal)
        assert caja["y"] >= modal["y"], (caja, modal)
        assert caja["y"] + caja["height"] <= modal["y"] + modal["height"], (caja, modal)
        assert pagina.locator("#modal").evaluate("m => m.scrollWidth <= m.clientWidth")
        assert pagina.evaluate("document.documentElement.scrollWidth <= innerWidth")
        # H-02: la opción manual deja Nuevo con IA + Gemini y enfoca el título.
        manual.click()
        expect(pagina.locator("#modal")).not_to_be_visible()
        expect(pagina.locator('input[name="modo"][value="nuevo"]')).to_be_checked()
        expect(pagina.locator("#proveedor")).to_have_value("gemini-web")
        expect(pagina.locator("#tipoFlujo")).to_have_text("Redacción manual en otra pestaña")
        expect(pagina.locator("#empezar")).to_contain_text("Empezar con Gemini")
        expect(pagina.locator("#titulo")).to_be_focused()
        # H-02 con el modal abierto desde Mis cuentas y fuentes recomendadas activas.
        pagina.check("#soloRecomendadas")
        pagina.click("#accesoIA")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        expect(pagina.locator("#contenido")).to_contain_text("Se desactivará")
        pagina.get_by_role("button", name="Crear un tema nuevo sin configurar cuentas", exact=False).click()
        expect(pagina.locator("#modal")).not_to_be_visible()
        expect(pagina.locator("#soloRecomendadas")).not_to_be_checked()
        expect(pagina.locator('input[name="modo"][value="nuevo"]')).to_be_checked()
        expect(pagina.locator("#proveedor")).to_have_value("gemini-web")
        expect(pagina.locator("#titulo")).to_be_focused()
        # H-01: tras usar la vía manual no se promete facturación de API.
        expect(pagina.locator("#limite")).not_to_contain_text("clave de pago")
        # H-02: preferirManual también funciona desde #usarManual con el modal cerrado.
        pagina.get_by_role("button", name="Volver a la redacción automática", exact=True).click()
        expect(pagina.locator("#usarManual")).to_be_visible()
        pagina.check("#soloRecomendadas")
        pagina.locator("#usarManual").click()
        expect(pagina.locator("#soloRecomendadas")).not_to_be_checked()
        expect(pagina.locator("#proveedor")).to_have_value("gemini-web")
        expect(pagina.locator("#tipoFlujo")).to_contain_text("manual")
        expect(pagina.locator("#titulo")).to_be_focused()
        assert not errores, errores
        pagina.close()


def probar_conectar(browser):
    """H-11, H-06, H-08 y B-08 al conectar Google (cuenta solo-texto)."""
    with entorno_ux("conectar", sesiones={}, instalados=()) as ctx:
        pagina, errores = abrir(browser, ctx.url)
        expect(pagina.locator("#cabecera")).to_contain_text("bienvenida")
        pagina.get_by_text("Ver más opciones", exact=False).click()
        pagina.get_by_role("button", name="Conectar Google", exact=False).click()
        expect(pagina.locator("#cabecera")).to_contain_text("Conectar Google")
        # H-11: sin instalar no se ofrece comprobar la sesión.
        expect(pagina.get_by_role("button", name="Comprobar mi sesión", exact=True)).to_have_count(0)
        expect(pagina.get_by_role("button", name="Instalar Google Antigravity", exact=True)).to_be_visible()
        expect(pagina.locator("#contenido .eyebrow")).to_have_attribute("aria-label", re.compile(r"^Paso 1 de 2:"))
        pagina.get_by_role("button", name="Instalar Google Antigravity", exact=True).click()
        expect(pagina.get_by_role("button", name="Iniciar sesión en Google", exact=True)).to_be_visible()
        expect(pagina.get_by_role("button", name="Comprobar mi sesión", exact=True)).to_have_count(1)
        # H-06: el error asíncrono enfoca el mensaje con role=alert.
        pagina.get_by_role("button", name="Comprobar mi sesión", exact=True).click()
        mensaje = pagina.locator("#mensajeGuia")
        expect(mensaje).to_be_focused()
        expect(mensaje).to_have_attribute("role", "alert")
        expect(mensaje).to_contain_text("Aún no encontramos tu sesión")
        expect(mensaje).to_contain_text("Iniciar sesión en Google")
        # Conectar y completar: cuenta solo-texto (H-08).
        pagina.get_by_role("button", name="Iniciar sesión en Google", exact=True).click()
        expect(pagina.locator("#cabecera")).to_have_text("Cuenta lista para texto")
        expect(pagina.locator("#contenido .eyebrow")).to_contain_text("2 de 2")
        expect(pagina.locator("#contenido .eyebrow")).not_to_contain_text("Todo preparado")
        expect(pagina.locator("#contenido .eyebrow")).to_have_attribute("aria-label", re.compile(r"^Paso 2 de 2:"))
        expect(pagina.locator("#contenido")).to_contain_text("falta una cuenta para las páginas")
        expect(pagina.locator("#contenido")).not_to_contain_text("Redactar y revisar")
        expect(pagina.locator("#contenido")).not_to_contain_text("Todo preparado")
        expect(pagina.locator("#cabecera")).to_be_focused()
        # B-08: en «Del catálogo» usar la cuenta deja la revisión local.
        pagina.get_by_role("button", name="Usar esta cuenta", exact=True).click()
        expect(pagina.locator("#modal")).not_to_be_visible()
        expect(pagina.locator("#revisor")).to_have_value("local")
        expect(pagina.locator("#seguro")).to_be_checked()
        expect(pagina.locator("#limite")).not_to_contain_text("clave de pago")
        # En «Nuevo con IA» sí se elige la cuenta; al ser solo texto falta páginas.
        pagina.locator(".modos label").nth(1).click()
        expect(pagina.locator("#proveedor")).to_have_value("agy")
        expect(pagina.locator("#revisor")).to_have_value("agy")
        expect(pagina.locator("#visual")).to_have_value("local")
        expect(pagina.locator("#rutaIA")).to_contain_text("Falta elegir una cuenta para las páginas")
        expect(pagina.locator("#limite")).not_to_contain_text("clave de pago")
        # H-01/H-08: «Mis cuentas» marca capacidad y ofrece gestión de la sesión.
        pagina.click("#accesoIA")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        contenido = pagina.locator("#contenido")
        expect(contenido).to_contain_text("Google conectado")
        expect(contenido).to_contain_text("Solo texto")
        expect(contenido).to_contain_text("Texto y páginas")
        pagina.get_by_role("button", name="Gestionar Google · Antigravity", exact=True).click()
        expect(pagina.locator("#cabecera")).to_have_text("Gestionar Google · Antigravity")
        expect(pagina.locator("#contenido")).to_contain_text("se gestiona desde el propio programa")
        expect(pagina.locator("#contenido")).to_contain_text("cerrar sesión")
        expect(pagina.locator("#contenido")).to_contain_text("Aula Clara no guarda tu contraseña")
        pagina.get_by_role("button", name="← Volver a mis cuentas", exact=True).click()
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        assert not errores, errores
        pagina.close()


def probar_api(browser):
    """H-03, H-04, H-06, H-08, H-09, H-10 y H-12 en el flujo de clave API."""
    with entorno_ux("api", sesiones={}, instalados=()) as ctx:
        pagina, errores = abrir(browser, ctx.url)
        expect(pagina.locator("#cabecera")).to_contain_text("bienvenida")
        pagina.get_by_text("Continuar sin IA", exact=True).click()
        pagina.locator(".modos label").nth(1).click()
        pagina.click("#accesoIA")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        pagina.get_by_text("Tengo una clave de acceso (API)").click()
        expect(pagina.locator("#cabecera")).to_have_text("Configura una clave de API")
        # H-09: pregunta clara, ayuda y servicios agrupados.
        expect(pagina.locator("#contenido")).to_contain_text("¿Con qué servicio quieres usar la clave?")
        expect(pagina.locator("#contenido")).to_contain_text("Si te han dado una clave de DeepSeek, elige DeepSeek")
        expect(pagina.locator("#servicioApi optgroup")).to_have_count(2)
        # Sin servicio elegido no se puede pegar la clave: evita enviarla a otro proveedor.
        expect(pagina.locator("#servicioApi")).to_have_value("")
        expect(pagina.locator("#claveApi")).to_have_count(0)
        pagina.select_option("#servicioApi", "deepseek")
        expect(pagina.locator("#contenido")).to_contain_text("¿Qué es una clave de API?")
        expect(pagina.locator("#claveApi")).to_have_attribute("type", "password")
        pagina.get_by_text("Mostrar la clave", exact=False).click()
        expect(pagina.locator("#claveApi")).to_have_attribute("type", "text")
        pagina.get_by_text("Mostrar la clave", exact=False).click()
        with patch.object(motores, "modelos", side_effect=modelos_simulados):
            # H-12/H-06: error 401 comprensible, anunciado y enfocado.
            pagina.fill("#claveApi", "clave-mala")
            pagina.get_by_role("button", name="Comprobar la clave", exact=True).click()
            mensaje = pagina.locator("#mensajeGuia")
            expect(mensaje).to_be_focused()
            expect(mensaje).to_have_attribute("role", "alert")
            expect(mensaje).to_contain_text("La clave no es válida o ha caducado. Vuelve a copiarla desde la web del proveedor.")
            expect(mensaje).not_to_contain_text("cuota")
            assert "clave-mala" not in pagina.content()
            # H-03: con clave válida, Escape pide confirmación y «Seguir configurando» conserva todo.
            pagina.fill("#claveApi", "clave-validada")
            pagina.get_by_role("button", name="Comprobar la clave", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Elige el modelo")
            expect(pagina.locator("#contenido .eyebrow")).to_contain_text("2 de 3")
            expect(pagina.locator("#contenido .eyebrow")).not_to_contain_text("3 de 3")
            expect(pagina.locator("#modeloApi")).to_have_value("")
            expect(pagina.locator("#faltaModelo")).to_be_visible()
            assert "clave-validada" not in pagina.content()
            pagina.keyboard.press("Escape")
            expect(pagina.locator("#modal")).to_be_visible()
            expect(pagina.locator("#cabecera")).to_contain_text("Cerrar sin guardar")
            expect(pagina.locator("#contenido")).to_contain_text("clave de DeepSeek")
            expect(pagina.locator("#contenido")).to_contain_text("aún no la has guardado")
            expect(pagina.locator("#contenido .eyebrow")).to_have_text("Clave sin guardar")
            pagina.get_by_role("button", name="Seguir configurando", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Configura una clave de API")
            expect(pagina.locator("#servicioApi")).to_have_value("deepseek")
            expect(pagina.locator("#claveApi")).to_have_value("clave-validada")
            assert "clave-validada" not in pagina.content()
            # H-03: volver desde «Elige el modelo» conserva servicio y clave.
            pagina.get_by_role("button", name="Comprobar la clave", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Elige el modelo")
            pagina.get_by_role("button", name="← Volver a la clave de API", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Configura una clave de API")
            expect(pagina.locator("#servicioApi")).to_have_value("deepseek")
            expect(pagina.locator("#claveApi")).to_have_value("clave-validada")
            # Guardar el modelo; el paso final es 3 de 3 y no promete páginas.
            pagina.get_by_role("button", name="Comprobar la clave", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Elige el modelo")
            pagina.fill("#buscarModelo", "dos")
            expect(pagina.locator("#modeloApi")).to_have_value("modelo-dos")
            pagina.get_by_role("button", name="Guardar en este equipo", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Servicio guardado")
            expect(pagina.locator("#contenido .eyebrow")).to_contain_text("3 de 3")
            expect(pagina.locator("#contenido")).to_contain_text("falta una cuenta para las páginas")
            expect(pagina.locator("#contenido button.primary")).to_have_count(1)
            # H-04: confirmación explícita antes de permitir cargos.
            expect(pagina.locator("#seguro")).to_be_checked()
            modal = pagina.locator("#modal")
            modal.get_by_role("button", name="Permitir cargos y usar DeepSeek", exact=False).click()
            expect(pagina.locator("#cabecera")).to_contain_text("Permitir cargos y usar DeepSeek")
            expect(pagina.locator("#contenido")).to_contain_text("cargos")
            expect(pagina.locator("#contenido")).to_contain_text("solo revisa texto")
            expect(pagina.locator("#seguro")).to_be_checked()
            pagina.get_by_role("button", name="No, volver", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Servicio guardado")
            expect(pagina.locator("#seguro")).to_be_checked()
            modal.get_by_role("button", name="Permitir cargos y usar DeepSeek", exact=False).click()
            modal.get_by_role("button", name="Sí, permitir cargos y usar DeepSeek", exact=True).click()
            expect(pagina.locator("#modal")).not_to_be_visible()
            expect(pagina.locator("#seguro")).not_to_be_checked()
            expect(pagina.locator("#revisor")).to_have_value("deepseek")
            expect(pagina.locator("#visual")).to_have_value("local")
            expect(pagina.locator("#coste")).to_contain_text("DeepSeek")
            expect(pagina.locator("#coste")).to_contain_text("modelo-dos")
            expect(pagina.locator("#limite")).to_contain_text("clave de pago")
            expect(pagina.locator("#explica")).to_contain_text("solo revisa texto")
            assert aula.motores.credenciales("deepseek") == ("clave-validada", "modelo-dos")
            assert "clave-validada" not in pagina.content()
            # H-04: con clave guardada, una sola acción primaria y usar separado de configurar.
            pagina.click("#accesoIA")
            expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
            expect(pagina.locator("#contenido")).to_contain_text("Solo texto")
            expect(pagina.locator("#contenido")).to_contain_text("modelo-dos")
            pagina.get_by_role("button", name="Configurar DeepSeek", exact=False).click()
            expect(pagina.locator("#cabecera")).to_have_text("Configura una clave de API")
            primarios = pagina.locator("#contenido button.primary")
            expect(primarios).to_have_count(1)
            expect(primarios).to_contain_text("Cambiar modelo con la clave guardada")
            usar = pagina.locator("#modal").get_by_role("button", name="Permitir cargos y usar DeepSeek", exact=False)
            expect(usar).to_have_class("cuenta")
            expect(pagina.locator("#contenido")).to_contain_text("Solo texto")
            usar.click()
            expect(pagina.locator("#cabecera")).to_contain_text("Permitir cargos y usar DeepSeek")
            pagina.get_by_role("button", name="No, volver", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Configura una clave de API")
            expect(pagina.locator("#seguro")).not_to_be_checked()
            pagina.locator("#modal").get_by_role("button", name="Permitir cargos y usar DeepSeek", exact=False).click()
            pagina.locator("#modal").get_by_role("button", name="Sí, permitir cargos y usar DeepSeek", exact=True).click()
            expect(pagina.locator("#modal")).not_to_be_visible()
            expect(pagina.locator("#revisor")).to_have_value("deepseek")
            # H-03/H-10: borrar la clave; volver no borra y al borrar se re-marca el bloqueo.
            pagina.click("#accesoIA")
            expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
            pagina.get_by_role("button", name="Configurar DeepSeek", exact=False).click()
            expect(pagina.locator("#cabecera")).to_have_text("Configura una clave de API")
            pagina.get_by_role("button", name="Eliminar la clave guardada", exact=True).click()
            expect(pagina.locator("#cabecera")).to_contain_text("¿Eliminar la clave de DeepSeek?")
            expect(pagina.locator("#contenido .eyebrow")).to_have_text("Clave guardada")
            pagina.get_by_role("button", name="← Volver a la clave de API", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Configura una clave de API")
            assert aula.motores.credenciales("deepseek")[0] == "clave-validada"
            pagina.get_by_role("button", name="Eliminar la clave guardada", exact=True).click()
            pagina.get_by_role("button", name="Sí, eliminar de este equipo", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
            expect(pagina.locator("#seguro")).to_be_checked()
            expect(pagina.locator("#revisor")).to_have_value("local")
            expect(pagina.locator("#limite")).not_to_contain_text("clave de pago")
            assert not aula.motores.leer()
            pagina.click("#cerrar")
        assert not errores, errores
        pagina.close()


def probar_cierre(browser):
    """H-03: cerrar con X/«Volver al apunte» sin guardar y descartar la clave."""
    with entorno_ux("cierre", sesiones={}, instalados=()) as ctx:
        pagina, errores = abrir(browser, ctx.url)
        expect(pagina.locator("#cabecera")).to_contain_text("bienvenida")
        with patch.object(motores, "modelos", side_effect=modelos_simulados):
            pagina.get_by_text("Tengo una clave de acceso (API)").click()
            pagina.select_option("#servicioApi", "deepseek")
            pagina.fill("#claveApi", "clave-temporal")
            pagina.get_by_role("button", name="Comprobar la clave", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Elige el modelo")
            pagina.click("#cerrar")
            expect(pagina.locator("#cabecera")).to_contain_text("Cerrar sin guardar")
            pagina.get_by_role("button", name="Cerrar sin guardar", exact=True).click()
            expect(pagina.locator("#modal")).not_to_be_visible()
            pagina.click("#accesoIA")
            expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
            pagina.get_by_text("Tengo una clave de acceso (API)").click()
            expect(pagina.locator("#servicioApi")).to_have_value("")
            expect(pagina.locator("#claveApi")).to_have_count(0)
            # «Volver al apunte» con una clave validada sin guardar también confirma.
            pagina.select_option("#servicioApi", "deepseek")
            pagina.fill("#claveApi", "clave-temporal")
            pagina.get_by_role("button", name="Comprobar la clave", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Elige el modelo")
            pagina.get_by_role("button", name="← Volver a la clave de API", exact=True).click()
            pagina.get_by_role("button", name="← Volver a mis cuentas", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
            pagina.get_by_text("Volver al apunte", exact=True).click()
            expect(pagina.locator("#cabecera")).to_contain_text("Cerrar sin guardar")
            pagina.get_by_role("button", name="Seguir configurando", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Configura una clave de API")
            expect(pagina.locator("#servicioApi")).to_have_value("deepseek")
            expect(pagina.locator("#claveApi")).to_have_value("clave-temporal")
            pagina.keyboard.press("Escape")
            expect(pagina.locator("#cabecera")).to_contain_text("Cerrar sin guardar")
            pagina.get_by_role("button", name="Cerrar sin guardar", exact=True).click()
            expect(pagina.locator("#modal")).not_to_be_visible()
            assert "clave-temporal" not in pagina.content()
            # Al reabrir no queda borrador.
            pagina.click("#accesoIA")
            expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
            pagina.get_by_text("Tengo una clave de acceso (API)").click()
            expect(pagina.locator("#servicioApi")).to_have_value("")
            expect(pagina.locator("#claveApi")).to_have_count(0)
        assert not errores, errores
        pagina.close()


def probar_gestion(browser):
    """H-05, H-17 y B-08 con cuentas conectadas; gestión y desconexión de ChatGPT."""
    with entorno_ux("gestion", sesiones={"chatgpt": True, "claude": True},
                    api={"deepseek": "modelo-simulado"}, instalados=("claude",)) as ctx:
        pagina, errores = abrir(browser, ctx.url)
        expect(pagina.locator("#cabecera")).to_contain_text("bienvenida")
        pagina.get_by_text("Continuar sin IA", exact=True).click()
        # B-08: usar una cuenta en «Del catálogo» desde Mis cuentas deja la revisión local.
        pagina.click("#accesoIA")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        pagina.get_by_role("button", name="Usar ChatGPT", exact=False).click()
        expect(pagina.locator("#modal")).not_to_be_visible()
        expect(pagina.locator("#revisor")).to_have_value("local")
        expect(pagina.locator("#seguro")).to_be_checked()
        expect(pagina.locator("#limite")).not_to_contain_text("clave de pago")
        pagina.locator(".modos label").nth(1).click()
        expect(pagina.locator("#proveedor")).to_have_value("chatgpt")
        expect(pagina.locator("#revisor")).to_have_value("chatgpt")
        # H-17: resumen al usar una cuenta en «Nuevo con IA».
        pagina.click("#accesoIA")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        # Lo conectado va primero, con su estado, su uso y su gestión juntos.
        expect(pagina.locator("#contenido .estadoCuentas")).to_have_text("Tienes 3 cuentas listas para usar.")
        expect(pagina.locator("#contenido h3")).to_have_text(["Tus cuentas", "Conectar otra cuenta", "Sin conectar nada"])
        chatgpt = pagina.locator(".cuentaConectada", has_text="ChatGPT conectado")
        expect(chatgpt).to_contain_text("En uso en este apunte")
        expect(chatgpt.get_by_role("button", name="Gestionar ChatGPT", exact=True)).to_be_visible()
        expect(pagina.locator(".cuentaConectada", has_text="Claude conectado")).not_to_contain_text("En uso")
        expect(pagina.locator("#contenido .eyebrow")).to_have_count(0)
        pagina.get_by_role("button", name="Usar Claude Code", exact=False).click()
        expect(pagina.locator("#modal")).not_to_be_visible()
        expect(pagina.locator("#revisor")).to_have_value("claude")
        expect(pagina.locator("#avisoUsoCuenta")).to_contain_text("Se usará Claude Code")
        expect(pagina.locator("#avisoUsoCuenta")).to_be_in_viewport()
        expect(pagina.locator("#avisoUsoCuenta")).to_contain_text("texto y las páginas")
        # H-10: usar una API y después un plan recalcula «Bloquear los servicios de pago» y #limite.
        pagina.click("#accesoIA")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        expect(pagina.locator("#contenido")).to_contain_text("DeepSeek")
        expect(pagina.locator("#contenido")).to_contain_text("Solo texto")
        pagina.locator("#modal").get_by_role("button", name="Permitir cargos y usar DeepSeek", exact=False).click()
        expect(pagina.locator("#cabecera")).to_contain_text("Permitir cargos")
        pagina.get_by_role("button", name="Sí, permitir cargos y usar DeepSeek", exact=True).click()
        expect(pagina.locator("#modal")).not_to_be_visible()
        expect(pagina.locator("#seguro")).not_to_be_checked()
        expect(pagina.locator("#revisor")).to_have_value("deepseek")
        expect(pagina.locator("#limite")).to_contain_text("clave de pago")
        expect(pagina.locator("#avisoUsoCuenta")).to_contain_text("Se usará DeepSeek")
        pagina.click("#accesoIA")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        pagina.get_by_role("button", name="Usar ChatGPT", exact=False).click()
        expect(pagina.locator("#modal")).not_to_be_visible()
        expect(pagina.locator("#seguro")).to_be_checked()
        expect(pagina.locator("#revisor")).to_have_value("chatgpt")
        expect(pagina.locator("#limite")).not_to_contain_text("clave de pago")
        # H-05: gestionar ChatGPT conectado, desconectar con confirmación y acuse.
        pagina.click("#accesoIA")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        pagina.get_by_role("button", name="Gestionar ChatGPT", exact=True).click()
        expect(pagina.locator("#cabecera")).to_have_text("Gestionar ChatGPT")
        expect(pagina.locator("#contenido")).to_contain_text("ChatGPT conectado")
        expect(pagina.locator("#contenido")).to_contain_text("Gestionar uso en ChatGPT")
        expect(pagina.locator("#contenido .eyebrow")).to_contain_text("Tu cuenta")
        expect(pagina.locator("#contenido .eyebrow")).not_to_contain_text("Conecta tu cuenta")
        llamadas = []

        def desconectar():
            llamadas.append(1)
            cuentas.ARCHIVO.unlink(missing_ok=True)

        with patch.object(cuentas, "desconectar", side_effect=desconectar):
            pagina.get_by_role("button", name="Desconectar ChatGPT", exact=True).click()
            expect(pagina.locator("#cabecera")).to_contain_text("¿Desconectar ChatGPT?")
            expect(pagina.locator("#contenido")).to_contain_text("Dejarás de usar tu plan")
            expect(pagina.locator("#contenido")).to_contain_text("Se borrará la sesión")
            assert llamadas == []
            pagina.get_by_role("button", name="No, volver", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Gestionar ChatGPT")
            assert llamadas == []
            pagina.get_by_role("button", name="Desconectar ChatGPT", exact=True).click()
            pagina.get_by_role("button", name="Sí, desconectar ChatGPT", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("ChatGPT desconectado")
            expect(pagina.locator("#contenido")).to_contain_text("Hemos borrado la sesión")
            expect(pagina.locator("#cabecera")).to_be_focused()
            assert llamadas == [1]
            pagina.get_by_role("button", name="Volver a mis cuentas", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
            expect(pagina.locator("#contenido")).not_to_contain_text("ChatGPT conectado")
            expect(pagina.locator("#contenido")).not_to_contain_text("Gestionar ChatGPT")
            expect(pagina.get_by_role("button", name="Conectar ChatGPT", exact=False)).to_be_visible()
            # H-05: Claude Code conectado explica cómo se gestiona y cierra la sesión.
            pagina.get_by_role("button", name="Gestionar Claude Code · Mi suscripción", exact=True).click()
            expect(pagina.locator("#cabecera")).to_contain_text("Gestionar Claude Code")
            expect(pagina.locator("#contenido")).to_contain_text("se gestiona desde el propio programa")
            expect(pagina.locator("#contenido")).to_contain_text("cerrar sesión")
            expect(pagina.locator("#contenido")).to_contain_text("Aula Clara no guarda tu contraseña")
            # H-06: error asíncrono al comprobar una sesión que sigue activa.
            pagina.get_by_role("button", name="Comprobar de nuevo", exact=True).click()
            expect(pagina.locator("#mensajeGuia")).to_be_focused()
            expect(pagina.locator("#mensajeGuia")).to_have_attribute("role", "alert")
            expect(pagina.locator("#mensajeGuia")).to_contain_text("Seguimos detectando la sesión")
            pagina.get_by_role("button", name="← Volver a mis cuentas", exact=True).click()
            expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        assert not errores, errores
        pagina.close()


def probar_chatgpt(browser):
    """H-11, H-06 y H-08 con ChatGPT: comprobar solo tras iniciar el acceso."""
    with entorno_ux("chatgpt", sesiones={}, instalados=()) as ctx:
        pagina, errores = abrir(browser, ctx.url)
        expect(pagina.locator("#cabecera")).to_contain_text("bienvenida")
        pagina.get_by_role("button", name="Conectar ChatGPT", exact=False).click()
        expect(pagina.locator("#cabecera")).to_contain_text("Conectar ChatGPT")
        # H-11: antes de iniciar el acceso no se ofrece comprobar la sesión.
        expect(pagina.get_by_role("button", name="Comprobar mi sesión", exact=True)).to_have_count(0)
        expect(pagina.get_by_role("button", name="Continuar con ChatGPT", exact=True)).to_be_visible()
        pagina.get_by_role("button", name="Continuar con ChatGPT", exact=True).click()
        expect(pagina.get_by_role("button", name="Comprobar mi sesión", exact=True)).to_have_count(1)
        for otra in list(pagina.context.pages):
            if otra != pagina:
                otra.close()
        pagina.get_by_role("button", name="Comprobar mi sesión", exact=True).click()
        mensaje = pagina.locator("#mensajeGuia")
        expect(mensaje).to_be_focused()
        expect(mensaje).to_have_attribute("role", "alert")
        expect(mensaje).to_contain_text("Aún no encontramos tu sesión")
        expect(mensaje).to_contain_text("ChatGPT")
        # Simular que el acceso se completó y comprobar con éxito.
        ctx.conectar_chatgpt(True)
        pagina.get_by_role("button", name="Comprobar mi sesión", exact=True).click()
        expect(pagina.locator("#cabecera")).to_have_text("Tu cuenta está lista")
        expect(pagina.locator("#contenido .eyebrow")).to_contain_text("2 de 2")
        expect(pagina.locator("#contenido .eyebrow")).to_contain_text("Todo preparado")
        expect(pagina.locator("#contenido .eyebrow")).to_have_attribute("aria-label", re.compile(r"^Paso 2 de 2:"))
        expect(pagina.locator("#contenido")).to_contain_text("cuota de tu plan")
        expect(pagina.locator("#contenido")).to_contain_text("texto y las páginas")
        expect(pagina.locator("#contenido")).not_to_contain_text("falta una cuenta para las páginas")
        expect(pagina.locator("#cabecera")).to_be_focused()
        pagina.get_by_role("button", name="Usar esta cuenta", exact=True).click()
        expect(pagina.locator("#modal")).not_to_be_visible()
        expect(pagina.locator("#revisor")).to_have_value("local")
        pagina.locator(".modos label").nth(1).click()
        expect(pagina.locator("#proveedor")).to_have_value("chatgpt")
        expect(pagina.locator("#revisor")).to_have_value("chatgpt")
        expect(pagina.locator("#visual")).to_have_value("chatgpt")
        expect(pagina.locator("#empezar")).to_contain_text("Redactar y revisar")
        expect(pagina.locator("#limite")).not_to_contain_text("clave de pago")
        assert not errores, errores
        pagina.close()


def probar_vuelta_chatgpt(browser):
    """Al volver de la pestaña de ChatGPT la sesión se detecta sin pulsar nada."""
    with entorno_ux("vuelta", sesiones={}, instalados=()) as ctx:
        pagina, errores = abrir(browser, ctx.url)
        pagina.get_by_role("button", name="Conectar ChatGPT", exact=False).click()
        pagina.get_by_role("button", name="Continuar con ChatGPT", exact=True).click()
        expect(pagina.get_by_role("button", name="Comprobar mi sesión", exact=True)).to_be_visible()
        pagina.evaluate("window.dispatchEvent(new Event('focus'))")
        expect(pagina.locator("#cabecera")).to_have_text("Conectar ChatGPT")
        ctx.conectar_chatgpt(True)
        pagina.wait_for_function("!buscandoSesion")
        pagina.evaluate("window.dispatchEvent(new Event('focus'))")
        expect(pagina.locator("#cabecera")).to_have_text("Tu cuenta está lista")
        assert not errores, errores
        pagina.close()


def probar_catalogo_api(browser):
    """B-08/H-10: usar una API desde Mis cuentas en catálogo no cambia la revisión local."""
    with entorno_ux("catalogo-api", sesiones={"chatgpt": True}, api={"deepseek": "modelo-simulado"}) as ctx:
        pagina, errores = abrir(browser, ctx.url)
        expect(pagina.locator("#cabecera")).to_contain_text("bienvenida")
        pagina.get_by_text("Continuar sin IA", exact=True).click()
        pagina.click("#accesoIA")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        pagina.locator("#modal").get_by_role("button", name="Permitir cargos y usar DeepSeek", exact=False).click()
        expect(pagina.locator("#cabecera")).to_contain_text("Permitir cargos")
        pagina.get_by_role("button", name="Sí, permitir cargos y usar DeepSeek", exact=True).click()
        expect(pagina.locator("#modal")).not_to_be_visible()
        expect(pagina.locator("#revisor")).to_have_value("local")
        expect(pagina.locator("#coste")).to_be_hidden()
        expect(pagina.locator("#seguro")).not_to_be_checked()
        expect(pagina.locator("#limite")).not_to_contain_text("clave de pago")
        expect(pagina.locator("#avisoUsoCuenta")).to_contain_text("Los temas del catálogo se comprueban en este equipo")
        # Al pasar a Nuevo con IA se recupera la preferencia y se permite el uso con cargos.
        pagina.locator(".modos label").nth(1).click()
        expect(pagina.locator("#proveedor")).to_have_value("deepseek")
        expect(pagina.locator("#revisor")).to_have_value("deepseek")
        expect(pagina.locator("#visual")).to_have_value("local")
        expect(pagina.locator("#coste")).to_contain_text("DeepSeek")
        expect(pagina.locator("#limite")).to_contain_text("clave de pago")
        assert not errores, errores
        pagina.close()


def probar_compatibilidad(browser):
    """H-14: «Mis cuentas» no ofrece APIs incompatibles y explica el motivo."""
    with entorno_ux("compat", sesiones={}, api={"mistral": "modelo-simulado"}) as ctx:
        pagina, errores = abrir(browser, ctx.url)
        expect(pagina.locator("#cabecera")).to_contain_text("bienvenida")
        pagina.get_by_text("Continuar sin IA", exact=True).click()
        pagina.check("#soloRecomendadas")
        pagina.click("#accesoIA")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        contenido = pagina.locator("#contenido")
        expect(contenido).not_to_contain_text("Permitir cargos y usar Mistral")
        expect(contenido).not_to_contain_text("Configurar Mistral")
        expect(contenido).to_contain_text("no se pueden usar")
        pagina.get_by_text("Tengo una clave de acceso (API)").click()
        pagina.select_option("#servicioApi", "mistral")
        expect(pagina.locator("#cabecera")).to_have_text("Configura una clave de API")
        expect(pagina.locator("#contenido")).to_contain_text("no se puede usar")
        expect(pagina.locator("#contenido")).to_contain_text("Limitar la búsqueda a sitios recomendados")
        expect(pagina.get_by_role("button", name="Permitir cargos y usar Mistral", exact=False)).to_have_count(0)
        # La pantalla de incompatibilidad permite salir al formulario o al apunte.
        pagina.evaluate("usarApi('mistral')")
        expect(pagina.locator("#cabecera")).to_have_text("Esta cuenta no admite las fuentes seleccionadas")
        expect(pagina.get_by_role("button", name="Cambiar las fuentes en el formulario", exact=True)).to_be_visible()
        expect(pagina.get_by_role("button", name="← Volver a mis cuentas", exact=True)).to_be_visible()
        expect(pagina.get_by_role("button", name="Volver al apunte", exact=True)).to_be_visible()
        pagina.get_by_role("button", name="Cambiar las fuentes en el formulario", exact=True).click()
        expect(pagina.locator("#modal")).not_to_be_visible()
        expect(pagina.locator("#soloRecomendadas")).to_be_focused()
        pagina.uncheck("#soloRecomendadas")
        pagina.click("#accesoIA")
        expect(pagina.locator("#cabecera")).to_have_text("Mis cuentas")
        expect(pagina.locator("#contenido")).to_contain_text("Configurar Mistral")
        assert not errores, errores
        pagina.close()


def probar(browser):
    for prueba in (probar_base, probar_bienvenida, probar_conectar, probar_api,
                   probar_cierre, probar_gestion, probar_chatgpt,
                   probar_vuelta_chatgpt, probar_catalogo_api,
                   probar_compatibilidad):
        prueba(browser)


if __name__ == "__main__":
    with sync_playwright() as pw:
        for motor in sys.argv[1:] or ["chromium", "firefox", "webkit"]:
            navegador = getattr(pw, motor).launch()
            try:
                probar(navegador)
                print(motor, "OK", flush=True)
            finally:
                navegador.close()
