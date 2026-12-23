"""Regresiones de claridad para docentes: textos internos, botones y separación."""
import re
import sys

from playwright.sync_api import expect, sync_playwright

from ux_apoyo import entorno_ux


def abrir(navegador, url, ancho):
    pagina = navegador.new_context(viewport=dict(width=ancho, height=800), locale="es-ES").new_page()
    pagina.goto(url)
    expect(pagina.locator("#accesoIA")).to_be_enabled()
    if pagina.locator("#modal").is_visible():
        pagina.keyboard.press("Escape")
    return pagina


JUECES = ["Currículo", "Rigor", "Pedagogía", "Originalidad", "Accesibilidad", "Evaluación"]


def probar_ficha(navegador, ancho):
    """«Qué hacer ahora» solo nombra botones visibles y cada control se explica."""
    seis = [dict(nombre=n, puntos=100, minimo=90, ok=True, evidencia="Correcto", problemas=[]) for n in JUECES]
    malo = [dict(nombre="Rigor", puntos=70, minimo=98, ok=False, evidencia="Hay un dato incorrecto.", problemas=[
        dict(apartado="Ficha de la unidad", evidencia="La duración no coincide.",
             correccion="Revisar el dato", gravedad="alta")])]
    casos = [("revision", {}, "Falta tu visto bueno"), ("aprobado", {}, "listo para clase"),
             ("borrador", {}, "Es un borrador"), ("borrador", dict(jueces=seis), "revises cómo han quedado"),
             ("borrador", dict(jueces=malo), "Hay cosas que corregir"),
             ("borrador", dict(proveedor="local", tema="06-celula", grupo="biologia-geologia/1eso"), "Es un borrador"),
             ("bloqueado", dict(jueces=malo), "Hay cosas que corregir"), ("corregir", {}, "error importante"),
             ("error", dict(documento=False), "No se llegó a crear"),
             ("bloqueado", dict(documento=False, respuesta=True), "se guardó parte"),
             ("bloqueado", dict(documento=False, plan=True), "se guardó parte")]
    with entorno_ux(sesiones={"chatgpt": True}) as ctx:
        p = abrir(navegador, ctx.url, ancho)
        errores = []
        p.on("pageerror", lambda e: errores.append(str(e)))
        for estado, extra, frase in casos:
            t = ctx.sembrar(estado=estado, **extra)
            p.evaluate("id => abrir(id)", t["id"])
            guia = p.locator("#siguiente")
            expect(guia).to_contain_text(frase)
            for boton in re.findall("«(.+?)»", guia.inner_text()):
                if boton == "Corregir":
                    expect(p.locator("#resultados .badge.warn").first).to_contain_text("Corregir")
                else:
                    expect(p.locator(".acciones").get_by_role("button", name=boton, exact=True)).to_be_visible()
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), (estado, ancho)
            if extra.get("documento", True):
                expect(p.locator("#resultados summary small")).to_have_count(7)
                expect(p.locator("#enlaces a[href$='tema.qmd']")).to_be_hidden()
            if extra.get("jueces") is malo:
                abierto = p.locator("#resultados details[open]")
                expect(abierto).to_contain_text("Ficha de la unidad · Importancia alta")
                hueco = abierto.evaluate("d => d.querySelector('p').getBoundingClientRect().top"
                                         " - d.querySelector('summary').getBoundingClientRect().bottom")
                assert hueco >= 0, f"El texto tapa la pregunta del control ({hueco}px)"
            if estado == "revision":
                aprobar = p.locator("#aprobar").bounding_box()["y"]
                assert aprobar < p.locator("#editar").bounding_box()["y"]
                if ancho < 760:
                    assert p.locator("#resultados").bounding_box()["y"] < aprobar
        t = ctx.sembrar(estado="trabajando", documento=False)
        p.evaluate("id => abrir(id)", t["id"])
        expect(p.locator("#progresoTrabajo")).to_be_visible()
        expect(p.locator("#siguiente")).to_be_hidden()
        assert not errores, errores


def probar_apoyos(navegador, ancho):
    """Biblioteca vacía, ayuda por preguntas y símbolos del editor."""
    with entorno_ux(sesiones={"chatgpt": True}) as ctx:
        p = abrir(navegador, ctx.url, ancho)
        errores = []
        p.on("pageerror", lambda e: errores.append(str(e)))
        p.click("#historial")
        primero = p.get_by_role("button", name="Crear mi primer apunte")
        expect(primero).to_be_visible()
        expect(p.locator("#buscar")).to_be_hidden()
        expect(p.locator("#medicion")).to_be_hidden()
        primero.click()
        expect(p.locator("#inicio")).to_be_visible()
        # Cada respuesta se abre por separado y sus accesos llevan al sitio indicado.
        for pregunta, boton, destino in (("¿Cómo corrijo un apunte?", "Abrir Mis apuntes", "#anteriores h1"),
                                         ("¿Por dónde empiezo?", "Ir a Crear apunte", "#inicio h1")):
            p.click("#ayuda")
            expect(p.locator(".preguntas details")).to_have_count(7)
            expect(p.locator(".preguntas details p").first).to_be_hidden()
            p.get_by_text(pregunta, exact=True).click()
            p.get_by_role("button", name=boton).click()
            expect(p.locator("#modal")).to_be_hidden()
            expect(p.locator(destino)).to_be_focused()
        p.click("#ayuda")
        p.get_by_text("¿Necesito una cuenta de IA?", exact=True).click()
        p.locator(".preguntas").get_by_role("button", name="Abrir Mis cuentas").click()
        expect(p.locator("#cabecera")).to_have_text("Mis cuentas")
        p.keyboard.press("Escape")
        # Con apuntes vuelven los filtros; la guía del editor sigue al texto visible.
        t = ctx.sembrar(estado="revision")
        p.click("#historial")
        expect(p.locator("#lista .item")).to_have_count(1)
        expect(p.locator("#buscar")).to_be_visible()
        p.evaluate("id => abrir(id)", t["id"])
        p.click("#editar")
        guia = p.locator("#guiaSimbolos")
        expect(guia.locator("dl")).to_be_hidden()
        guia.locator("summary").click()
        p.fill("#textoSeccion", "## Prueba\n\nUna **palabra** y $2^3$.")
        expect(guia.locator("code")).to_have_text(["## Título", "**palabra**", "$10^{-3}$"])
        p.fill("#textoSeccion", "## Prueba\n\n::: {.callout-note}\n- *uno*\n:::\n\n| a | b |")
        expect(guia.locator("code")).to_have_text(["## Título", "*palabra*", "- elemento", "| dato | dato |", "::: … :::"])
        assert p.evaluate("document.querySelector('#modal').scrollWidth <= document.querySelector('#modal').clientWidth")
        assert not errores, errores


def main(nombre="chromium"):
    with sync_playwright() as pw:
        navegador = getattr(pw, nombre).launch()
        for ancho in (1280, 390):
            probar_ficha(navegador, ancho)
            probar_apoyos(navegador, ancho)
            boton = "#empezar" if ancho > 760 else "#empezarMovil"
            with entorno_ux(sesiones={}) as ctx:
                p = abrir(navegador, ctx.url, ancho)
                p.locator("input[value=nuevo]").check(force=True)
                expect(p.locator(boton)).to_have_text("Abrir Mis cuentas")
                p.locator(boton).click()
                expect(p.locator("#cabecera")).to_have_text("Mis cuentas")
                expect(p.locator("#errorTitulo")).to_be_hidden()
            with entorno_ux(sesiones={"chatgpt": True}) as ctx:
                ctx.sembrar(estado="revision")
                p = abrir(navegador, ctx.url, ancho)
                p.locator("input[value=nuevo]").check(force=True)
                p.locator(boton).click()
                expect(p.locator("#errorTitulo")).to_be_visible()
                hueco = p.evaluate("""() => document.getElementById('apoyo').closest('label')
                    .getBoundingClientRect().top - document.getElementById('errorTitulo').getBoundingClientRect().bottom""")
                assert hueco >= 12, f"El aviso queda pegado al campo siguiente ({hueco}px)"
                # Lo opcional llega plegado y al reutilizar un apunte con datos se abre.
                expect(p.locator("#opcionales")).not_to_have_attribute("open", "")
                expect(p.locator("#tituloRevision")).to_have_text("2. Quién lo escribe y lo revisa")
                p.locator("#historial").click()
                p.locator("#lista .item").first.click()
                p.locator("#aprobar").click()
                texto = p.locator("#contenido").inner_text()
                assert "null" not in texto and "undefined" not in texto, texto
                p.keyboard.press("Escape")
                p.evaluate("""() => configurar({...tareas[0].datos,
                    contexto: 'Equilibrado. Incluye un glosario'})""")
                expect(p.locator("#contexto")).to_be_visible()
                expect(p.locator("#contexto")).to_have_value("Incluye un glosario")
                expect(p.locator("#cuentaOpcionales")).to_have_text("1 dato añadido")
        navegador.close()
    print(nombre, "docente OK")


if __name__ == "__main__":
    main(*sys.argv[1:])
