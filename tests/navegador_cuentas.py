"""Primera ejecución sin instalaciones reales, conexiones externas ni gastos."""
from pathlib import Path
import sys
import tempfile
from threading import Thread
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import aula


def probar(browser, url):
    pagina = browser.new_page()
    errores = []
    pagina.on("pageerror", lambda e: errores.append(str(e)))
    pagina.on("request", lambda r: errores.append(r.url) if not r.url.startswith(url) else None)
    lista = set()
    conectadas = {}
    acciones = []

    def cliente(p, instalar=False):
        acciones.append((p, instalar))
        if instalar:
            lista.add(p)
        elif p in lista:
            conectadas[p] = True

    with patch.object(aula.shutil, "which", side_effect=lambda p: p in lista), \
            patch.object(aula.clientes, "ejecutar", side_effect=cliente), \
            patch.object(aula.cuentas, "estado", side_effect=lambda: dict(conectadas)):
        pagina.goto(url)
        pagina.get_by_role("button", name="Conectar Google").click()
        assert not acciones
        pagina.get_by_text("Instalar Google Antigravity", exact=True).click()
        pagina.get_by_text("Iniciar sesión en Google", exact=True).click()
        pagina.get_by_text("Usar esta cuenta", exact=True).click()
        assert acciones == [("agy", True), ("agy", False)]
        pagina.locator(".modos label").nth(1).click()
        expect(pagina.locator("#proveedor")).to_have_value("agy")
        expect(pagina.locator("#visual")).to_have_value("local")
        conectadas["claude"] = True
        pagina.click("#cuentas")
        pagina.get_by_text("Volver al apunte",exact=True).click()
        pagina.select_option("#visual", "claude")
        expect(pagina.locator("#revisor")).to_have_value("agy")
        expect(pagina.locator("#visual")).to_have_value("claude")
        pagina.reload()
        expect(pagina.locator("#nombre")).to_have_text("La célula")
        expect(pagina.locator("#modal")).not_to_be_visible()
        assert not errores, errores
    pagina.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
        aula.SALIDA = Path(d)/"salida"
        aula.motores.RUTA = Path(d)/"motores.json"
        with aula.servidor(0) as servidor:
            url = f"http://127.0.0.1:{servidor.server_port}"
            Thread(target=servidor.serve_forever, daemon=True).start()
            for motor in sys.argv[1:] or ["chromium","firefox","webkit"]:
                navegador = getattr(pw,motor).launch()
                try:
                    probar(navegador,url)
                    print(motor,"OK",flush=True)
                finally:
                    navegador.close()
            servidor.shutdown()
