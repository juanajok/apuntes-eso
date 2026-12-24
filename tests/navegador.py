"""Prueba del HTML local con Playwright. No se conecta a servicios de IA."""
import argparse
from pathlib import Path
import tempfile

from playwright.sync_api import expect, sync_playwright

CLAVE_BORRADOR = "aula-clara-asistente"


def texto_curso(page):
    return page.locator("#curso").evaluate("e => e.options[e.selectedIndex]?.text || ''")


def empezar_de_nuevo(page):
    """Vuelve al estado inicial. Si hay cambios, confirma el reinicio."""
    page.locator("#reiniciar").click()
    if page.locator("#confirmarReinicio").is_visible():
        page.locator("#reiniciarSi").click()
    expect(page.locator("#etapa")).to_have_value("eso")
    expect(page.locator("#materia")).to_have_value("Biología y Geología")
    expect(page.locator("#curso option:checked")).to_have_text("1º ESO")
    expect(page.locator("#tema")).to_have_value("La célula")
    expect(page.locator("#sesiones")).to_have_text("3")
    expect(page.locator("#contexto")).to_have_value("")
    expect(page.locator("#qmd")).not_to_be_checked()
    expect(page.locator("#avisoClase")).to_be_hidden()
    expect(page.locator("#avisoBorrador")).to_be_hidden()
    expect(page.locator("#confirmarReinicio")).to_be_hidden()


def abrir_temario(page):
    page.locator("#ejemplos").click()
    expect(page.locator("#fondo")).to_be_visible()
    expect(page.locator("#buscar")).to_be_focused()


def seleccionar_tema(page, nombre):
    abrir_temario(page)
    page.locator("#buscar").fill(nombre)
    page.get_by_role("button", name=nombre, exact=True).click()
    expect(page.locator("#fondo")).to_be_hidden()
    expect(page.locator("#tema")).to_have_value(nombre)
    expect(page.locator("#ejemplos")).to_be_focused()


def probar(page):
    errores = []
    consola = []
    externas = []
    page.on("pageerror", lambda error: errores.append(str(error)))
    page.on("console", lambda msg: consola.append(msg.text) if msg.type == "error" else None)
    page.on("request", lambda r: externas.append(r.url) if r.url.startswith("http") else None)
    page.goto((Path(__file__).resolve().parents[1] / "Crear apuntes.html").as_uri())

    # --- Primera apertura y textos base (P03, P06, P10) --------------------
    expect(page.locator("#resumen")).to_contain_text("La célula")
    expect(page.locator("#etapa")).to_have_value("eso")
    expect(page.locator("#materia")).to_have_value("Biología y Geología")
    expect(page.locator("#curso option:checked")).to_have_text("1º ESO")
    expect(page.locator("#tema")).to_have_value("La célula")
    expect(page.locator("#sesiones")).to_have_text("3")
    expect(page.locator("#detalle")).to_contain_text("La ficha guardada «La célula»")
    expect(page.locator("#detalle")).to_contain_text("3 criterios")
    expect(page.locator("#detalle")).to_contain_text("saberes de referencia")
    expect(page.locator("#contadorTema")).to_have_text("9/120")
    expect(page.locator("#fondo")).to_be_hidden()
    expect(page.locator("#avisoBorrador")).to_be_hidden()
    expect(page.locator("footer")).to_contain_text("borrador local")
    expect(page.locator("footer")).to_contain_text("no se envían a ningún servidor")

    banner = page.locator(".completa")
    expect(banner).to_contain_text("Solo chat")
    expect(banner).to_contain_text("Con Aula Clara")
    expect(banner).to_contain_text("no se importa solo")
    expect(banner).to_contain_text("127.0.0.1:8741")
    expect(banner).to_contain_text("Abrir Aula Clara.sh")
    assert "en esta misma carpeta" not in banner.inner_text()
    expect(banner.locator("a.primary")).to_have_attribute("href", "http://127.0.0.1:8741/")

    for ancho in (320, 390, 768, 1024, 1440):
        page.set_viewport_size({"width": ancho, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), ancho
        page.screenshot(path=f"capturas/{page.context.browser.browser_type.name}/{ancho}.png", full_page=True)

    page.set_viewport_size({"width": 1440, "height": 920})

    # --- Ayuda: abrir, cerrar pulsando el fondo y devolver el foco ----------
    page.locator("#como").click()
    expect(page.locator("#fondo")).to_be_visible()
    expect(page.locator("#cerrar")).to_be_focused()
    page.locator("#fondo").click(position={"x": 4, "y": 4})
    expect(page.locator("#fondo")).to_be_hidden()
    expect(page.locator("#como")).to_be_focused()

    # --- P11 · Límites del título ------------------------------------------
    expect(page.locator("#tema")).to_have_attribute("maxlength", "120")
    page.evaluate("""Object.defineProperty(navigator,'clipboard',{configurable:true,
                     value:{writeText:async t=>{window.copia=t}}})""")
    page.locator("#tema").fill("Tema con {llaves} y <etiquetas>")
    expect(page.locator("#error")).to_be_visible()
    expect(page.locator("#error")).to_contain_text("{ } < >")
    expect(page.locator("#tema")).to_have_attribute("aria-invalid", "true")
    page.locator("#copiar").click()
    expect(page.locator("#tema")).to_be_focused()
    expect(page.locator("#copiar")).not_to_contain_text("copiado")
    assert page.evaluate("window.copia") is None
    page.locator("#tema").fill("a" * 130)
    assert len(page.locator("#tema").input_value()) == 120
    expect(page.locator("#error")).to_be_hidden()
    expect(page.locator("#contadorTema")).to_have_text("120/120")
    page.locator("#tema").evaluate("e=>{e.value='b'.repeat(121);e.dispatchEvent(new Event('input',{bubbles:true}))}")
    expect(page.locator("#error")).to_be_visible()
    expect(page.locator("#error")).to_contain_text("120")
    page.locator("#tema").fill("La célula")
    expect(page.locator("#error")).to_be_hidden()

    # --- P12 · Contraste de bordes de controles ----------------------------
    page.locator("summary").click()
    contrastes = page.evaluate("""() => {
      function rgb(s){const m=s.match(/rgba?\\(([^)]+)\\)/);if(!m)return null;
        const p=m[1].split(',').map(x=>parseFloat(x));return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1};}
      function lum(c){const f=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)};
        return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b);}
      function ratio(a,b){const l1=lum(a),l2=lum(b);return (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05);}
      function fondo(e){let n=e;while(n){const c=rgb(getComputedStyle(n).backgroundColor);
        if(c&&c.a>0.9)return c;n=n.parentElement;}return {r:255,g:255,b:255,a:1};}
      const sels=['#etapa','#materia','#curso','#tema','#contexto','.choices label span'];
      const out={};
      for(const s of sels) out[s]=[...document.querySelectorAll(s)].filter(e=>e.offsetWidth)
        .map(e=>ratio(rgb(getComputedStyle(e).borderTopColor),fondo(e)));
      return out;
    }""")
    for selector, ratios in contrastes.items():
        assert ratios, selector
        for ratio in ratios:
            assert ratio >= 3.0, (selector, ratio)
    page.locator("summary").click()

    # --- P06 · Coincidencia normalizada y vista previa ---------------------
    page.locator("#tema").fill("la celula")
    expect(page.locator("#detalle")).to_contain_text("La ficha guardada «La célula»")
    expect(page.locator("#detalle")).to_contain_text("3 criterios")
    expect(page.locator("#resumen")).to_contain_text("la celula")
    page.locator("#ver").click()
    texto = page.locator("#mensaje").input_value()
    for parte in ("Saberes de referencia:", "Criterios disponibles para esta propuesta:", "1.1. ", "3.2. ", "3.3. "):
        assert parte in texto, parte
    assert "\n6.3. " not in texto
    page.keyboard.press("Escape")
    expect(page.locator("#ver")).to_be_focused()
    page.locator("#tema").fill("Tema inventado por la docente")
    expect(page.locator("#detalle")).to_contain_text("17 criterios de evaluación")
    expect(page.locator("#detalle")).to_contain_text("no hay ficha guardada")
    page.locator("#ver").click()
    otro = page.locator("#mensaje").input_value()
    assert "6.3. " in otro
    assert "Saberes de referencia:" not in otro
    page.keyboard.press("Escape")
    expect(page.locator("#ver")).to_be_focused()
    page.locator("#tema").fill("La célula")
    expect(page.locator("#detalle")).to_contain_text("La ficha guardada «La célula»")

    # --- P04 · Buscador y cierre del temario (escritorio) ------------------
    abrir_temario(page)
    total = page.locator("#lista button").count()
    assert total > 5, total
    expect(page.locator("#cuentaLista")).to_contain_text(f"{total} temas")
    expect(page.locator('#lista button[aria-current="true"]')).to_have_text("La célula")
    page.locator("#buscar").fill("celula")
    visibles = page.locator("#lista button")
    assert 0 < visibles.count() < total, visibles.count()
    for i in range(visibles.count()):
        assert "célula" in visibles.nth(i).inner_text().lower()
    expect(page.locator("#cuentaLista")).to_contain_text("de ")
    page.locator("#buscar").fill("zzzz")
    expect(page.locator("#lista button")).to_have_count(0)
    expect(page.locator("#cuentaLista")).to_contain_text("Ningún tema")
    page.locator("#buscar").fill("")
    expect(page.locator("#lista button")).to_have_count(total)
    page.get_by_role("button", name="La célula", exact=True).click()
    expect(page.locator("#fondo")).to_be_hidden()
    expect(page.locator("#tema")).to_have_value("La célula")
    expect(page.locator("#ejemplos")).to_be_focused()

    # Lista larga: cabecera y cierre siempre visibles; filtro y teclado.
    page.select_option("#etapa", "bach")
    page.select_option("#materia", label="Historia del Mundo Contemporáneo")
    page.select_option("#curso", label="1º Bachillerato")
    expect(page.locator("#tema")).to_have_value("")
    abrir_temario(page)
    largo = page.locator("#lista button").count()
    assert largo == 130, largo
    caja = page.locator("#cerrar").bounding_box()
    assert caja and 0 <= caja["y"] and caja["y"] + caja["height"] <= 920
    # La trampa de Tab rodea el modal: del buscador al cierre y del cierre al último tema.
    page.keyboard.press("Shift+Tab")
    expect(page.locator("#cerrar")).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(page.locator("#lista button").last).to_be_focused()
    page.locator("#buscar").focus()
    page.locator("#cuerpoPanel").evaluate("e=>e.scrollTop=e.scrollHeight")
    caja = page.locator("#cerrar").bounding_box()
    assert caja and 0 <= caja["y"] and caja["y"] + caja["height"] <= 920
    titulo = page.locator("#tituloPanel").bounding_box()
    assert titulo and titulo["y"] >= 0
    buscar = page.locator("#buscar").bounding_box()
    assert buscar and 0 <= buscar["y"] and buscar["y"] + buscar["height"] <= 920
    page.locator("#buscar").fill("guerra")
    filtrados = page.locator("#lista button")
    assert 0 < filtrados.count() < largo
    expect(page.locator("#cuentaLista")).to_contain_text(f"de {largo} temas")
    primero = filtrados.first.inner_text()
    page.locator("#buscar").press("ArrowDown")
    expect(filtrados.first).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("#fondo")).to_be_hidden()
    expect(page.locator("#tema")).to_have_value(primero)
    expect(page.locator("#ejemplos")).to_be_focused()
    empezar_de_nuevo(page)

    # --- P08 · Cambios de clase: aviso, conservar o deshacer --------------
    page.locator("#tema").fill("Tema escrito a mano por la docente")
    page.locator("#materia").select_option(label="Física y Química")
    expect(page.locator("#curso option:checked")).to_have_text("2º ESO")
    expect(page.locator("#tema")).to_have_value("")
    expect(page.locator("#avisoClase")).to_be_visible()
    aviso = page.locator("#avisoClase")
    expect(aviso).to_contain_text("Física y Química")
    expect(aviso).to_contain_text("1º ESO")
    expect(aviso).to_contain_text("2º ESO")
    expect(aviso).to_contain_text("se ha borrado")
    expect(aviso).to_contain_text("Tema escrito a mano por la docente")
    expect(page.locator("#deshacer")).to_be_visible()
    page.locator("#deshacer").click()
    expect(page.locator("#materia")).to_have_value("Biología y Geología")
    expect(page.locator("#curso option:checked")).to_have_text("1º ESO")
    expect(page.locator("#tema")).to_have_value("Tema escrito a mano por la docente")
    expect(page.locator("#avisoClase")).to_be_hidden()
    expect(page.locator("#tema")).to_be_focused()

    # El tema se conserva si existe en el nuevo curso.
    page.locator("#tema").fill("")
    page.locator("#materia").select_option(label="Física y Química")
    expect(page.locator("#curso option:checked")).to_have_text("2º ESO")
    seleccionar_tema(page, "El movimiento")
    page.locator("#curso").select_option(label="3º ESO")
    expect(page.locator("#tema")).to_have_value("El movimiento")
    expect(page.locator("#avisoClase")).to_be_hidden()
    expect(page.locator("#resumen")).to_contain_text("El movimiento")
    expect(page.locator("#resumen")).to_contain_text("3º ESO")

    # El curso se conserva si existe en la nueva materia; el tema perdido se avisa.
    empezar_de_nuevo(page)
    page.locator("#materia").select_option(label="Geografía e Historia")
    expect(page.locator("#curso option:checked")).to_have_text("1º ESO")
    expect(page.locator("#tema")).to_have_value("")
    expect(page.locator("#avisoClase")).to_be_visible()
    expect(page.locator("#avisoClase")).to_contain_text("La célula")
    expect(page.locator("#avisoClase")).not_to_contain_text("no tiene 1º ESO")
    page.locator("#deshacer").click()
    expect(page.locator("#materia")).to_have_value("Biología y Geología")
    expect(page.locator("#curso option:checked")).to_have_text("1º ESO")
    expect(page.locator("#tema")).to_have_value("La célula")

    # Cambiar de etapa avisa y se puede deshacer.
    page.select_option("#etapa", "primaria")
    expect(page.locator("#avisoClase")).to_be_visible()
    expect(page.locator("#avisoClase")).to_contain_text("Primaria")
    expect(page.locator("#avisoClase")).to_contain_text("se ha borrado")
    page.locator("#deshacer").click()
    expect(page.locator("#etapa")).to_have_value("eso")
    expect(page.locator("#materia")).to_have_value("Biología y Geología")
    expect(page.locator("#curso option:checked")).to_have_text("1º ESO")
    expect(page.locator("#tema")).to_have_value("La célula")
    expect(page.locator("#avisoClase")).to_be_hidden()

    # --- P14 · Foco al llegar a los límites de sesiones --------------------
    page.locator("#menos").focus()
    page.keyboard.press("Enter")
    page.keyboard.press("Enter")
    expect(page.locator("#sesiones")).to_have_text("1")
    expect(page.locator("#menos")).to_be_disabled()
    expect(page.locator("#mas")).to_be_focused()
    for _ in range(29):
        page.keyboard.press("Enter")
    expect(page.locator("#sesiones")).to_have_text("30")
    expect(page.locator("#mas")).to_be_disabled()
    expect(page.locator("#menos")).to_be_focused()
    for _ in range(27):
        page.keyboard.press("Enter")
    expect(page.locator("#sesiones")).to_have_text("3")
    expect(page.locator("#menos")).not_to_be_disabled()
    expect(page.locator("#mas")).not_to_be_disabled()

    # --- P09 · Empezar de nuevo: confirmación y estado inicial -------------
    page.select_option("#etapa", "primaria")
    page.select_option("#materia", label="Matemáticas")
    page.locator("#tema").fill("Tema de primaria")
    page.locator("summary").click()
    page.locator("#contexto").fill("Contexto personal")
    page.locator("#qmd").check()
    page.locator("#mas").click()
    page.locator("#mas").click()
    page.get_by_text("Ampliación", exact=True).click()
    page.locator("#reiniciar").click()
    expect(page.locator("#confirmarReinicio")).to_be_visible()
    expect(page.locator("#reiniciarNo")).to_be_focused()
    page.keyboard.press("Escape")
    expect(page.locator("#confirmarReinicio")).to_be_hidden()
    expect(page.locator("#reiniciar")).to_be_focused()
    expect(page.locator("#etapa")).to_have_value("primaria")
    expect(page.locator("#tema")).to_have_value("Tema de primaria")
    page.locator("#reiniciar").click()
    page.locator("#reiniciarSi").click()
    expect(page.locator("#etapa")).to_have_value("eso")
    expect(page.locator("#materia")).to_have_value("Biología y Geología")
    expect(page.locator("#curso option:checked")).to_have_text("1º ESO")
    expect(page.locator("#tema")).to_have_value("La célula")
    expect(page.locator("#sesiones")).to_have_text("3")
    expect(page.locator('input[name="tipo"][value="Equilibrado"]')).to_be_checked()
    expect(page.locator("#contexto")).to_have_value("")
    expect(page.locator("#qmd")).not_to_be_checked()
    assert not page.locator("details").evaluate("e=>e.open")
    expect(page.locator("#avisoClase")).to_be_hidden()
    expect(page.locator("#avisoBorrador")).to_be_hidden()
    expect(page.locator("#etapa")).to_be_focused()
    page.locator("#reiniciar").click()
    expect(page.locator("#confirmarReinicio")).to_be_hidden()
    expect(page.locator("#tema")).to_have_value("La célula")
    expect(page.locator("#etapa")).to_be_focused()

    # --- P07 · Materias sin currículo y límites de contexto ----------------
    page.locator("#materia").select_option(label="Deporte")
    expect(page.locator("#curso option:checked")).to_have_text("1º ESO")
    expect(page.locator("#campoProgramacion")).to_be_visible()
    expect(page.locator("#qmd")).to_be_disabled()
    expect(page.locator("#detalle")).to_contain_text("Sin criterios oficiales")
    expect(page.locator("#ejemplos")).to_be_hidden()
    page.locator("summary").click()
    page.locator("#contexto").fill("x" * 900)
    assert len(page.locator("#contexto").input_value()) == 800
    expect(page.locator("#contadorContexto")).to_have_text("800/800")
    expect(page.locator("#avisoContexto")).to_be_visible()
    expect(page.locator("#avisoContexto")).to_contain_text("800")
    page.locator("#contexto").fill("")
    expect(page.locator("#avisoContexto")).to_be_hidden()
    page.locator("#programacion").fill(
        "1.1. Practicar deportes colectivos.\n2.1. Valorar la cooperación y el juego limpio."
    )
    page.locator("#tema").fill("Baloncesto y hábitos saludables")
    expect(page.locator("#detalle")).to_contain_text("2 criterios de la programación del centro")
    expect(page.locator("#qmd")).to_be_enabled()
    page.locator("#ver").click()
    texto = page.locator("#mensaje").input_value()
    assert "Criterios de la programación del centro:" in texto
    assert "1.1. Practicar deportes colectivos." in texto
    assert "Códigos permitidos: 1.1, 2.1" not in texto
    page.keyboard.press("Escape")
    expect(page.locator("#ver")).to_be_focused()
    page.locator("#qmd").check()
    expect(page.locator("#detalle")).to_contain_text("2 códigos permitidos")
    page.locator("#ver").click()
    qmd = page.locator("#mensaje").input_value()
    assert "Códigos permitidos: 1.1, 2.1" in qmd
    assert "1.1. Practicar deportes colectivos." in qmd
    for parte in ("¿Qué vas a aprender?", "¿Qué necesitas recordar?", "Ficha de la unidad", "Para ampliar"):
        assert parte in qmd, parte
    page.keyboard.press("Escape")
    expect(page.locator("#ver")).to_be_focused()
    page.locator("#programacion").fill("")
    expect(page.locator("#qmd")).to_be_disabled()
    expect(page.locator("#qmd")).not_to_be_checked()
    expect(page.locator("#detalle")).to_contain_text("Sin criterios oficiales")
    expect(page.locator("#qmdAyuda")).to_contain_text("No disponible")
    page.select_option("#materia", label="Biología y Geología")
    expect(page.locator("#campoProgramacion")).to_be_hidden()
    expect(page.locator("#qmd")).to_be_enabled()
    empezar_de_nuevo(page)

    # --- P10 · Autoguardado local y privacidad -----------------------------
    page.locator("#tema").fill("Tema guardado")
    page.locator("summary").click()
    page.locator("#contexto").fill("Contexto importante")
    page.locator("#qmd").check()
    page.locator("#mas").click()
    expect(page.locator("#sesiones")).to_have_text("4")
    page.reload()
    expect(page.locator("#tema")).to_have_value("Tema guardado")
    expect(page.locator("#contexto")).to_have_value("Contexto importante")
    expect(page.locator("#qmd")).to_be_checked()
    expect(page.locator("#sesiones")).to_have_text("4")
    expect(page.locator("#avisoBorrador")).to_be_visible()
    expect(page.locator("#avisoBorrador")).to_contain_text("recuperado")
    assert page.evaluate(f"localStorage.getItem('{CLAVE_BORRADOR}')") is not None
    page.locator("#descartarBorrador").click()
    expect(page.locator("#tema")).to_have_value("La célula")
    expect(page.locator("#contexto")).to_have_value("")
    expect(page.locator("#qmd")).not_to_be_checked()
    expect(page.locator("#sesiones")).to_have_text("3")
    expect(page.locator("#avisoBorrador")).to_be_hidden()
    assert page.evaluate(f"localStorage.getItem('{CLAVE_BORRADOR}')") is None
    page.reload()
    expect(page.locator("#tema")).to_have_value("La célula")
    expect(page.locator("#avisoBorrador")).to_be_hidden()

    # --- P13, P15 y P04 en móvil (320×750) ---------------------------------
    page.set_viewport_size({"width": 320, "height": 750})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    medidas = page.evaluate("""() => {
      const sels=['#como','#ejemplos','#ver','.links a','#reiniciar','#menos','#mas',
                  '#etapa','#materia','#curso','#tema','#borrar','summary'];
      const out={};
      for(const s of sels) out[s]=[...document.querySelectorAll(s)].filter(e=>e.offsetWidth)
        .map(e=>{const b=e.getBoundingClientRect();return [Math.round(b.width),Math.round(b.height)];});
      return out;
    }""")
    for selector, cajas in medidas.items():
        assert cajas, selector
        for ancho, alto in cajas:
            assert alto >= 44, (selector, ancho, alto)
    page.locator("summary").click()
    caja_qmd = page.locator("#qmd").bounding_box()
    assert caja_qmd and caja_qmd["width"] >= 24 and caja_qmd["height"] >= 24
    caja_check = page.locator("label.check").bounding_box()
    assert caja_check and caja_check["height"] >= 44
    page.locator("summary").click()

    page.locator("#como").click()
    expect(page.locator("#fondo")).to_be_visible()
    expect(page.locator("#cerrar")).to_be_focused()
    caja_panel = page.locator("#panel").bounding_box()
    caja_cerrar = page.locator("#cerrar").bounding_box()
    assert caja_panel and caja_panel["y"] >= 0 and caja_panel["y"] + caja_panel["height"] <= 750
    assert caja_cerrar and 0 <= caja_cerrar["y"] and caja_cerrar["y"] + caja_cerrar["height"] <= 750
    expect(page.locator("#ayuda")).to_contain_text("Solo chat")
    expect(page.locator("#ayuda")).to_contain_text("Aula Clara")
    expect(page.locator("#ayuda")).to_contain_text("QMD")
    assert page.locator("#cuerpoPanel").evaluate("e=>e.scrollHeight - e.clientHeight <= 1"), \
        "La ayuda debe caber completa a 320×750"
    # También con una letra ancha: la del sistema cambia de un equipo a otro.
    page.evaluate("document.body.style.fontFamily = 'Verdana, \"DejaVu Sans\", sans-serif'")
    assert page.locator("#cuerpoPanel").evaluate("e=>e.scrollHeight - e.clientHeight <= 1"), \
        "La ayuda debe caber completa a 320×750 con una letra ancha"
    page.evaluate("document.body.style.fontFamily = ''")
    ultimo = page.locator("#ayuda p").last.bounding_box()
    caja_cuerpo = page.locator("#cuerpoPanel").bounding_box()
    assert ultimo and caja_cuerpo
    assert ultimo["y"] + ultimo["height"] <= caja_cuerpo["y"] + caja_cuerpo["height"] + 1
    page.keyboard.press("Tab")
    expect(page.locator("#cerrar")).to_be_focused()
    page.keyboard.press("Escape")
    expect(page.locator("#fondo")).to_be_hidden()
    expect(page.locator("#como")).to_be_focused()

    page.select_option("#etapa", "bach")
    page.select_option("#materia", label="Historia del Mundo Contemporáneo")
    page.select_option("#curso", label="1º Bachillerato")
    expect(page.locator("#avisoClase")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    abrir_temario(page)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    buscar = page.locator("#buscar").bounding_box()
    assert buscar and 0 <= buscar["y"] and buscar["y"] + buscar["height"] <= 750
    page.locator("#cuerpoPanel").evaluate("e=>e.scrollTop=e.scrollHeight")
    caja_cerrar = page.locator("#cerrar").bounding_box()
    assert caja_cerrar and 0 <= caja_cerrar["y"] and caja_cerrar["y"] + caja_cerrar["height"] <= 750
    buscar = page.locator("#buscar").bounding_box()
    assert buscar and 0 <= buscar["y"] and buscar["y"] + buscar["height"] <= 750
    page.keyboard.press("Escape")
    expect(page.locator("#fondo")).to_be_hidden()
    expect(page.locator("#ejemplos")).to_be_focused()
    empezar_de_nuevo(page)

    # --- Regresiones: copiar, descargar y selección manual ------------------
    expect(page.locator("#resumen")).to_contain_text("La célula")
    page.locator("#materia").select_option(label="Física y Química")
    expect(page.locator("#curso option")).to_have_count(3)
    expect(page.locator("#tema")).to_have_value("")
    page.locator("#copiar").click()
    expect(page.locator("#tema")).to_be_focused()
    expect(page.locator("#error")).to_be_visible()
    page.locator("#curso").select_option(label="3º ESO")
    seleccionar_tema(page, "El movimiento")
    page.locator("#menos").click()
    page.locator("#menos").click()
    expect(page.locator("#menos")).to_be_disabled()
    page.get_by_text("Con apoyo", exact=True).click()
    page.locator("summary").click()
    page.locator("#contexto").fill("Añade un glosario")
    page.locator("#ver").click()
    expect(page.locator("#cerrar")).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(page.locator("#descarga")).to_be_focused()
    page.keyboard.press("Tab")
    expect(page.locator("#cerrar")).to_be_focused()
    texto = page.locator("#mensaje").input_value()
    for parte in ("El movimiento", "3º ESO", "1 sesión", "Añade un glosario", "pistas"):
        assert parte in texto, parte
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
    assert "Códigos permitidos:" in page.locator("#mensaje").input_value()
    assert "guía pedagógica adjunta" not in page.locator("#mensaje").input_value()
    assert "El programa añadirá" not in page.locator("#mensaje").input_value()
    assert "Autoevaluación con 8 a 12 preguntas" not in page.locator("#mensaje").input_value()
    page.keyboard.press("Escape")
    expect(page.locator("#copiar")).to_be_focused()

    assert not errores, errores
    assert not consola, consola
    assert not externas, externas


def probar_sin_almacenamiento(browser):
    """Sin localStorage, la página sigue funcionando y avisa antes de salir."""
    contexto = browser.new_context()
    page = contexto.new_page()
    errores = []
    page.on("pageerror", lambda error: errores.append(str(error)))
    page.add_init_script("Storage.prototype.setItem = function(){ throw new Error('sin almacenamiento'); };")
    page.goto((Path(__file__).resolve().parents[1] / "Crear apuntes.html").as_uri())
    page.locator("#tema").fill("Tema sin guardar")
    evento = """() => { const e = new Event('beforeunload', {cancelable:true});
                         window.dispatchEvent(e); return e.defaultPrevented; }"""
    assert page.evaluate(evento) is True, "Debe avisar antes de salir si hay cambios y no hay almacenamiento"
    page.locator("#tema").fill("La célula")
    assert page.evaluate(evento) is False, "Sin cambios no debe avisar"
    assert not errores, errores
    contexto.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("motor", choices=("chromium", "firefox", "webkit"))
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = getattr(pw, args.motor).launch()
        try:
            probar(browser.new_page())
            probar_sin_almacenamiento(browser)
        finally:
            browser.close()
