"""Prueba de aceptación con servidor local, materiales reales y perfil temporal."""
from pathlib import Path
import json
import re
import sys
from unittest.mock import patch
import tempfile
from threading import Thread
from urllib.request import urlopen, Request
from urllib.error import HTTPError

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import aula
import jueces
from test_aula import plan_prueba


def probar(browser, url, motor, tmp):
    page = browser.new_page()
    errores = []
    page.on("pageerror", lambda e: errores.append(str(e)))
    page.on("request", lambda r: errores.append(r.url) if r.url.startswith("http") and not r.url.startswith(url) else None)
    page.goto(url)
    expect(page.locator("#cabecera")).to_contain_text("bienvenida")
    page.set_viewport_size(dict(width=320,height=810))
    assert page.locator("#modal").evaluate("m => m.scrollWidth <= m.clientWidth")
    page.set_viewport_size(dict(width=1280,height=960))
    page.screenshot(path=f"capturas/aula/{motor}/bienvenida.png")
    with patch.object(aula.cuentas,"pedir",return_value={"data":[{"id":"texto"}]}):
        page.get_by_text("Tengo una clave de acceso (API)").click()
        page.select_option("#servicioApi","deepseek")
        page.fill("#claveApi","secreto-prueba")
        page.get_by_text("Comprobar la clave").click()
        expect(page.locator("#modeloApi")).to_have_value("texto")
        page.get_by_text("Guardar en este equipo", exact=True).click()
        expect(page.locator("#cabecera")).to_have_text("Servicio guardado")
        assert "secreto-prueba" not in page.content()
        page.get_by_text("Volver al apunte",exact=True).click()
        page.click("#cuentas")
        page.get_by_text("Tengo una clave de acceso (API)").click()
        page.select_option("#servicioApi","deepseek")
        page.get_by_text("Eliminar la clave guardada").click()
        page.get_by_text("Sí, eliminar de este equipo").click()
        expect(page.locator("#cabecera")).to_have_text("Mis cuentas")
        assert not aula.motores.leer()
        page.click("#cerrar")
    expect(page.locator("#nombre")).to_have_text("La célula")
    page.select_option("#etapa","primaria")
    page.select_option("#materia",label="Matemáticas")
    page.select_option("#grupo","matematicas/6primaria")
    expect(page.locator('input[name=modo][value=nuevo]')).to_be_checked()
    expect(page.locator("#deIA")).to_be_visible()
    expect(page.locator("#explicaModo")).to_contain_text("No hay apuntes preparados")
    expect(page.locator("#sinTemas")).to_be_hidden()
    page.fill("#buscarTema","fracciones")
    expect(page.locator("#ayudaTema")).to_contain_text("propuestas encontradas")
    assert page.locator("#temario option").count()>1
    page.fill("#buscarTema","")
    page.select_option("#temario",index=1)
    assert page.input_value("#titulo")==page.input_value("#temario")!=""
    assert page.evaluate('encargo().tema')==""
    page.select_option("#temario",value="")
    expect(page.locator("#titulo")).to_have_value("")
    page.select_option("#etapa","bach")
    page.select_option("#materia",label="Historia de España")
    expect(page.locator("#grupo")).to_have_value("historia-de-espana/2bach")
    page.select_option("#etapa","eso")
    page.select_option("#materia",label="Biología y Geología")
    page.locator(".modos label").first.click()
    page.select_option("#tema","06-celula")
    for ancho in (320, 390, 768, 1024, 1440):
        page.set_viewport_size(dict(width=ancho, height=920))
        page.screenshot(path=f"capturas/aula/{motor}/{ancho}.png", full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), ancho
    page.locator(".modos label").nth(1).click()
    page.locator("#titulo").fill("Energía en casa")
    expect(page.locator("#nombre")).to_have_text("Energía en casa")
    expect(page.locator("#proveedor")).to_have_value("chatgpt")
    expect(page.locator("#revisor")).to_have_value("chatgpt")
    expect(page.locator("#empezar")).to_contain_text("Redactar y revisar")
    page.screenshot(path=f"capturas/aula/{motor}/nuevo.png", full_page=True)
    page.click("#cuentas")
    expect(page.locator("#contenido")).to_contain_text("ChatGPT conectado")
    page.get_by_role("button", name="Usar Claude Code", exact=False).click()
    expect(page.locator("#revisor")).to_have_value("claude")
    page.reload()
    page.locator(".modos label").nth(1).click()
    expect(page.locator("#proveedor")).to_have_value("claude")
    expect(page.locator("#revisor")).to_have_value("claude")
    page.select_option("#proveedor","codex")
    expect(page.locator("#revisor")).to_have_value("codex")
    page.select_option("#proveedor","chatgpt")
    page.fill("#titulo","Energía en casa")
    page.locator("#reparto summary").click()
    page.select_option("#segundo","claude")
    page.select_option("#arbitro","codex")
    expect(page.locator("#destinos")).to_contain_text("Claude")
    assert page.evaluate("encargo().arbitro") == "codex"
    page.select_option("#juez1","claude")
    assert page.evaluate("encargo().panel.Rigor") == "claude"
    expect(page.locator("#segundo")).to_have_value("")
    page.set_viewport_size(dict(width=320,height=810))
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.set_viewport_size(dict(width=1440,height=920))
    page.check("#soloRecomendadas")
    assert page.evaluate("revisoresExtra(encargo()).length") == 0
    expect(page.locator("#sitiosAprobados input:checked")).to_have_count(len(aula.recomendadas.registro()["sitios"]))
    page.uncheck("#sitiosAprobados input[value='www.educa2.madrid.org']")
    page.check("#sitiosAprobados input[value='www.educa2.madrid.org']")
    expect(page.locator("#sitiosAprobados input:checked")).to_have_count(len(aula.recomendadas.registro()["sitios"]))
    assert not page.locator('#proveedor option[value="codex"]').count()
    page.uncheck("#soloRecomendadas")
    assert not page.locator('#revisor option[value="gemini"]').count()
    page.uncheck("#seguro")
    page.select_option("#revisor", "gemini")
    page.check("#seguro")
    expect(page.locator("#revisor")).to_have_value("local")
    page.click("#cambiarModo")
    expect(page.locator("#guiaIA")).to_contain_text("otra pestaña")
    page.select_option("#proveedor", "claude-web")
    expect(page.locator("#empezar")).to_contain_text("Empezar con Claude")
    page.select_option("#proveedor", "gemini-web")
    page.get_by_role("button", name="Empezar con Gemini").click()
    expect(page.locator("#contenido")).to_contain_text("Ctrl + V")
    expect(page.locator("#contenido .abrirChat")).to_have_attribute("href", "https://gemini.google.com/app")
    page.set_viewport_size(dict(width=320, height=800))
    assert page.locator("#modal").evaluate("m => m.scrollWidth <= m.clientWidth")
    page.set_viewport_size(dict(width=1440, height=920))
    page.screenshot(path=f"capturas/aula/{motor}/gemini.png")
    expect(page.locator("#contenido textarea").first).to_have_value(re.compile("Energía en casa"))
    page.fill("#respuesta", "incompleto")
    page.click("#contenido button:last-of-type")
    expect(page.locator("#contenido .warn")).to_be_visible()
    # Cerrar con una respuesta pegada pide confirmación una sola vez.
    preguntas = []
    page.once("dialog", lambda d: (preguntas.append(d.message), d.accept()))
    page.click("#cerrar")
    expect(page.locator("#modal")).to_be_hidden()
    assert len(preguntas) == 1 and "respuesta" in preguntas[0], preguntas
    page.locator(".modos label").first.click()
    page.select_option("#revisor", "local")
    page.locator("#materia").select_option(label="Física y Química")
    page.locator("#grupo").select_option("fisica-quimica/3eso")
    page.locator("#tema").select_option(label="El movimiento")
    expect(page.locator("#nombre")).to_have_text("El movimiento")
    page.locator("#materia").select_option(label="Biología y Geología")
    page.locator("#tema").select_option(label="La célula")
    page.locator("#centro").select_option("sangabriel")
    page.locator("#empezar").click()
    expect(page.locator("#estado")).to_have_text("Borrador disponible", timeout=90000)
    expect(page.locator("#aprobar")).to_be_hidden()
    page.screenshot(path=f"capturas/aula/{motor}/revision.png", full_page=True)
    page.locator("#enlaces details summary").click()
    for archivo in ("tema.docx","tema.pdf","tema.qmd","informe.json"):
        with page.expect_download() as descarga:
            page.locator(f'a[href$="{archivo}"]').click()
        destino = tmp / archivo
        descarga.value.save_as(destino)
        assert destino.stat().st_size > 100
    if motor == "chromium":
        with tempfile.TemporaryDirectory() as carpeta:
            vistas = jueces.paginas(tmp / "tema.qmd", carpeta)
            assert all(p.stat().st_size > 100 for p in vistas)
            print("Páginas de Word y PDF:", len(vistas), flush=True)
    page.locator("#editar").click()
    assert "Ficha de la unidad" in page.locator("#textoSeccion").input_value()
    page.get_by_text("Ver y editar el texto completo").click()
    assert "Ficha de la unidad" in page.locator("#editor").input_value()
    page.locator("#editor").fill(page.locator("#editor").input_value() + "\n\nRepaso para el viernes.")
    page.get_by_role("button", name="Guardar y volver a revisar").click()
    expect(page.locator("#modal")).not_to_be_visible()
    anterior = next(iter(aula.TAREAS))
    expect(page.locator(f'#enlaces a[href$="tema.pdf"]:not([href*="{anterior}"])')).to_be_visible(timeout=90000)
    expect(page.locator("#estado")).to_have_text("Borrador disponible")
    segunda = list(aula.TAREAS)[1]
    assert "Repaso para el viernes" in (tmp / "trabajos" / segunda / "tema.qmd").read_text()
    assert "Repaso para el viernes" not in (tmp / "tema.qmd").read_text()
    page.locator("#historial").click()
    expect(page.locator(".item")).to_have_count(2)
    page.fill("#buscar","celula")
    expect(page.locator(".item")).to_have_count(2)
    page.select_option("#filtroEstado","aprobado")
    expect(page.locator(".item")).to_have_count(0)
    page.get_by_text("Sin resultados. Quitar filtros").click()
    expect(page.locator("#buscar")).to_be_focused()
    page.locator(".item").first.click()
    expect(page.locator("#estado")).to_have_text("Borrador disponible")
    page.go_back()
    expect(page.locator("#lista")).to_be_visible()
    page.go_forward()
    expect(page.locator("#enlaces a").first).to_be_visible()
    page.reload()
    expect(page.locator("#enlaces a").first).to_be_visible()
    assert len(aula.TAREAS)==2
    probar_revision(page)
    assert not errores, errores
    print(motor, "OK", flush=True)


def probar_revision(page):
    # Sin acceso a cuentas ni servicios de IA. La composición y los clics son reales.
    respuesta = (ROOT / "tests/fixtures/energia.txt").read_text()
    dictamen = '{"puntos": 100, "evidencia": "Ejercicio 1 (simulación)", "problemas": []}'
    llamadas = []
    def simular(prompt, fotos):
        llamadas.append((prompt, bool(fotos)))
        if prompt.startswith("ARCHITECT"):
            datos = json.loads(prompt.split("DATOS\n", 1)[1])
            return plan_prueba(datos, datos["sesiones"])
        if prompt.startswith("CONTROL PREVIO"):
            return '{"hallazgos":[]}'
        return dictamen if "EVALUADOR INDEPENDIENTE" in prompt else respuesta
    with patch.object(aula.cuentas, "chatgpt", side_effect=simular), \
            patch.object(jueces, "muestras", return_value=(1, ["Ejemplo — Datos de prueba"])):
        page.locator("#crear").click()
        page.locator("#materia").select_option(label="Física y Química")
        page.locator("#grupo").select_option("fisica-quimica/3eso")
        page.locator(".modos label").nth(1).click()
        page.select_option("#temario",label="El movimiento")
        expect(page.locator("#titulo")).to_have_value("El movimiento")
        assert page.evaluate('encargo().tema')==""
        page.locator("#titulo").fill("Energía en casa")
        expect(page.locator("#temario")).to_have_value("")
        expect(page.locator("#rutaIA")).to_contain_text("Originalidad")
        expect(page.locator("#proveedor")).to_have_value("chatgpt")
        expect(page.locator("#revisor")).to_have_value("chatgpt")
        page.locator("#empezar").click()
        expect(page.locator("#modal")).not_to_be_visible()
        expect(page.locator("#estado")).to_have_text("Pendiente de tu aprobación", timeout=120000)
        assert len(llamadas) >= 9 and llamadas[-1][1]
        assert llamadas[0][0].startswith("ARCHITECT")
        expect(page.locator("#resultados .ok")).to_have_count(7)
        inicial = list(aula.TAREAS.values())[-1]
        anterior = (aula.directorio(inicial)/"tema.qmd").read_bytes()
        llamadas.clear()
        page.click("#revisarGuardado")
        page.select_option("#cuentaRevision","chatgpt")
        page.select_option("#cuentaVisual","claude")
        expect(page.locator("#cuentaVisual")).to_have_value("claude")
        page.select_option("#cuentaVisual","chatgpt")
        page.get_by_role("button", name="Iniciar los siete controles").click()
        expect(page.locator("#modal")).not_to_be_visible()
        expect(page.locator("#enlaces a[href$='tema.pdf']:not([href*='"+inicial["id"]+"'])")).to_be_visible(timeout=120000)
        expect(page.locator("#estado")).to_have_text("Pendiente de tu aprobación",timeout=120000)
        final=list(aula.TAREAS.values())[-1]
        assert final["anterior"]==inicial["id"]
        assert (aula.directorio(final)/"tema.qmd").read_bytes()==anterior
        assert len(final["jueces"])==7 and llamadas and all("EVALUADOR INDEPENDIENTE" in p for p,_ in llamadas)
        page.get_by_role("button",name="← Mis apuntes").click()
        page.locator("#lista .item").first.click()
        expect(page.locator("#aprobar")).to_be_visible()
        page.locator("#aprobar").click()
        page.check("#heComprobado")
        page.get_by_role("button", name="Confirmar aprobación").click()
        expect(page.locator("#estado")).to_have_text("Aprobado por el docente")
        expect(page.locator("#aprobar")).to_be_hidden()
        page.locator("#calidadTrabajo summary").click()
        expect(page.locator("#calidadTrabajo")).to_contain_text("consultas de IA")
        page.click("#auditar")
        page.select_option("#resultadoDocente","menor")
        page.locator("#contenido textarea").fill("Revisar el título de la tabla")
        page.check("#independiente")
        page.get_by_role("button",name="Guardar revisión").click()
        expect(page.locator("#calidadTrabajo")).to_contain_text("Cambios menores")
        page.click("#historial")
        expect(page.locator("#medicion")).to_contain_text("1 de 1")
        page.locator("#medicion > details > summary").click()
        page.set_viewport_size(dict(width=320,height=810))
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
        aula.SALIDA = Path(d) / "trabajos"
        with aula.servidor(0) as servidor:
            patch.object(aula.motores, "RUTA", Path(d)/"motores.json").start()
            patch.object(aula.cuentas, "estado", return_value=dict(chatgpt=True, claude=True, codex=True, ollama="", gemini="prueba", anthropic="")).start()
            url = f"http://127.0.0.1:{servidor.server_port}"
            Thread(target=servidor.serve_forever, daemon=True).start()
            try:
                urlopen(Request(url + "/crear", data=b"{}", headers={"Origin":"http://otro.test","X-Aula":"1"}))
                raise AssertionError("Origen externo aceptado")
            except HTTPError as error:
                assert error.code == 403
            for motor in sys.argv[1:] or ["chromium"]:
                aula.TAREAS.clear()
                b = getattr(pw, motor).launch()
                try:
                    with patch.object(aula.cuentas, "estado", return_value={}):
                        sin = b.new_page()
                        sin.goto(url)
                        sin.get_by_text("Continuar sin IA").click()
                        sin.set_viewport_size(dict(width=320, height=750))
                        sin.select_option("#etapa", "bach")
                        sin.select_option("#materia", label="Historia de España")
                        sin.locator(".modos label").nth(1).click()
                        sin.fill("#buscarTema", "hispania")
                        sin.select_option("#temario", label="La Hispania romana")
                        assert sin.evaluate("document.documentElement.scrollWidth <= innerWidth")
                        sin.locator("#empezarMovil").click()
                        expect(sin.locator("#contenido")).to_contain_text("Conectar ChatGPT")
                        sin.close()
                    probar(b, url, motor, Path(d))
                finally:
                    b.close()
            servidor.shutdown()
