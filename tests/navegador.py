"""Prueba del HTML local con Playwright. No se conecta a servicios de IA."""
import argparse
from pathlib import Path
import tempfile

from playwright.sync_api import expect, sync_playwright


def probar(page):
    errores = []
    externas = []
    page.on("pageerror", lambda error: errores.append(str(error)))
    page.on("request", lambda r: externas.append(r.url) if r.url.startswith("http") else None)
    page.goto((Path(__file__).resolve().parents[1] / "Crear apuntes.html").as_uri())
    expect(page.locator("#resumen")).to_contain_text("La célula")
    for ancho in (320, 390, 768, 1024, 1440):
        page.set_viewport_size({"width": ancho, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), ancho
        page.screenshot(path=f"capturas/{page.context.browser.browser_type.name}/{ancho}.png", full_page=True)
    page.locator("#materia").select_option(label="Física y Química")
    expect(page.locator("#curso option")).to_have_count(3)
    expect(page.locator("#tema")).to_have_value("")
    page.locator("#copiar").click()
    expect(page.locator("#tema")).to_be_focused()
    page.locator("#curso").select_option(label="3º ESO")
    page.locator("#ejemplos").click()
    page.get_by_role("button", name="El movimiento", exact=True).click()
    page.locator("#menos").click()
    page.locator("#menos").click()
    expect(page.locator("#menos")).to_be_disabled()
    page.get_by_text("Con apoyo", exact=True).click()
    page.locator("summary").click()
    page.locator("#contexto").fill("Añade un glosario")
    page.locator("#ver").click()
    texto = page.locator("#mensaje").input_value()
    for parte in ("El movimiento", "3º ESO", "1 sesión", "Añade un glosario", "pistas"):
        assert parte in texto
    with page.expect_download() as descarga:
        page.locator("#descarga").click()
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / "mensaje.txt"
        descarga.value.save_as(ruta)
        assert ruta.read_text() == texto
    page.keyboard.press("Escape")
    expect(page.locator("#ver")).to_be_focused()
    page.evaluate("""Object.defineProperty(navigator,'clipboard',{configurable:true,
                     value:{writeText:async t=>{window.copia=t}}})""")
    page.locator("#copiar").click()
    expect(page.locator("#copiar")).to_contain_text("copiado")
    assert page.evaluate("window.copia") == texto
    page.locator("#qmd").check()
    page.evaluate("navigator.clipboard.writeText=async()=>{throw Error()};document.execCommand=()=>false")
    page.locator("#copiar").click()
    expect(page.locator("#mensaje")).to_be_focused()
    assert "criterios_evaluacion:" in page.locator("#mensaje").input_value()
    page.keyboard.press("Escape")
    page.locator("#reiniciar").click()
    expect(page.locator("#contexto")).to_have_value("")
    expect(page.locator("#tema")).to_have_value("")
    page.select_option("#etapa","bach")
    page.select_option("#materia",label="Historia de España")
    page.click("#ejemplos")
    page.get_by_role("button",name="La Hispania romana",exact=True).click()
    expect(page.locator("#tema")).to_have_value("La Hispania romana")
    assert not errores, errores
    assert not externas, externas


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("motor", choices=("chromium", "firefox", "webkit"))
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = getattr(pw, args.motor).launch()
        try:
            probar(browser.new_page())
        finally:
            browser.close()
