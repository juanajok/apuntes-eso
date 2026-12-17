#!/usr/bin/env python3
"""
Valida que cada apunte cumpla el checklist de APUNTES.md.

Comprueba lo que se puede comprobar mecanicamente: estructura, metadatos,
trazabilidad de fuentes, licencia y presencia de los elementos didacticos
obligatorios. Lo que NO puede comprobar (rigor de los contenidos, calidad de
los ejemplos) queda para la revision humana; el informe lo recuerda al final.

Requiere PyYAML. Uso:

    python3 scripts/validar.py                 # todos los apuntes
    python3 scripts/validar.py apuntes/matematicas/1eso/02-divisibilidad.qmd
    python3 scripts/validar.py --estricto      # los avisos tambien fallan

Codigo de salida 0 si todo pasa, 1 si hay errores. Apto para CI.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solapamiento  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DIR_APUNTES = RAIZ / "apuntes"

LICENCIAS_VALIDAS = {"CC BY-NC-SA 4.0", "CC BY-SA 4.0", "CC BY 4.0"}

MODOS = {"derivado", "original"}

# Lista blanca de fuentes aprobadas (ver fuentes/FUENTES.md), con licencia
# conocida y compatible. Solo importa en `modo: derivado`: para ADAPTAR una
# fuente (heredar su licencia) tiene que estar aquí. En `modo: original`
# cualquier fuente vale como consulta —incluida la cuarentena, con copyright
# de terceros—, porque no se reproduce su expresión; el guardián de eso es
# scripts/solapamiento.py, no esta lista. Ver APUNTES.md, "Uso de fuentes".
IDS_APROBADOS = {"mareaverde", "fiquipedia", "fisiquimicamente",
                 "edia", "descartes-edad", "fisquiweb", "edad-ministerio"}
# Deliberadamente FUERA de la lista blanca, aunque estén catalogadas y
# descargadas: su licencia lleva cláusula "SinDerivadas" (ND), que prohíbe
# publicar adaptaciones de forma permanente. Son citables en modo original
# (consulta, sin reproducir texto) y deben fallar SIEMPRE en modo derivado.
#   - fisiquimicamente-frikiexamenes : CC BY-NC-ND 4.0
#   - tiendeainfinito                : CC BY-NC-ND 4.0

# En `modo: original` el apunte no puede reproducir la expresion de la fuente.
# 10 palabras seguidas identicas es el punto en que dejan de ser formulaciones
# estandar de una definicion y empiezan a ser texto con autoria.
UMBRAL_ORIGINAL = 10

# Verbos no observables: prohibidos al formular objetivos (APUNTES.md, seccion
# "Estructura obligatoria"). La lista es deliberadamente corta y literal.
VERBOS_VAGOS = ["conocer", "entender", "saber", "comprender", "aprender",
                "asimilar", "familiarizarse"]

SECCIONES_OBLIGATORIAS = [
    ("¿Qué vas a aprender?", "objetivos"),
    ("¿Qué necesitas recordar?", "repaso previo"),
    ("Resumen", "resumen visual"),
    ("Autoevaluación", "autoevaluación"),
    ("Soluciones", "soluciones"),
]


class Informe:
    def __init__(self, ruta: Path):
        self.ruta = ruta
        self.errores: list[str] = []
        self.avisos: list[str] = []

    def error(self, msg: str) -> None:
        self.errores.append(msg)

    def aviso(self, msg: str) -> None:
        self.avisos.append(msg)

    @property
    def ok(self) -> bool:
        return not self.errores


# ---------------------------------------------------------------------------
# Front matter (lectura de campos para las reglas didácticas)
# ---------------------------------------------------------------------------

def parte_front_matter(texto: str) -> tuple[str, str]:
    if not texto.startswith("---"):
        return "", texto
    fin = texto.find("\n---", 3)
    if fin == -1:
        return "", texto
    return texto[3:fin], texto[fin + 4:]


def campos_simples(fm: str) -> dict[str, str]:
    """Claves de primer nivel con valor escalar."""
    fuera = {}
    for linea in fm.splitlines():
        if not linea or linea.startswith((" ", "\t", "#", "-")):
            continue
        if ":" in linea:
            k, _, v = linea.partition(":")
            fuera[k.strip()] = v.strip().strip('"\'')
    return fuera


def ids_de_fuentes(texto_fuentes: str) -> list[str]:
    """Extrae los valores de `id:` dentro del bloque `fuentes:`."""
    return re.findall(r"id:\s*(\S+)", texto_fuentes)


def bloque_lista(fm: str, clave: str) -> list[str]:
    """Devuelve las lineas indentadas bajo `clave:`."""
    lineas = fm.splitlines()
    fuera, dentro = [], False
    for linea in lineas:
        if re.match(rf"^{re.escape(clave)}\s*:", linea):
            dentro = True
            continue
        if dentro:
            if linea.strip() and not linea.startswith((" ", "\t", "-")):
                break
            if linea.strip():
                fuera.append(linea)
    return fuera


def _valor(bruto: str) -> str:
    """Valor de un `clave: valor` ya sin comillas ni comentario final.

    `criterio: "1.1" # inferido, no citado en donde` debe devolver `1.1`, no
    la línea entera: el comentario es documentación para quien lee el YAML,
    no parte del dato.
    """
    bruto = bruto.strip()
    if bruto.startswith('"'):
        m = re.match(r'"((?:[^"\\]|\\.)*)"', bruto)
        if m:
            return m.group(1).replace('\\"', '"')
    return bruto.split(" #", 1)[0].strip().strip('"\'')


def registros(fm: str, clave: str) -> list[dict[str, str]]:
    """Parsea una lista de mapas bajo `clave:` (front matter, subconjunto de
    YAML): cada `- campo: valor` abre un registro nuevo, y las líneas
    `    campo: valor` que siguen, más indentadas y sin `-`, se añaden al
    mismo registro. Sirve tanto para `criterios_evaluacion` (codigo/texto/
    donde) como para `trazabilidad` (objetivo/actividades/criterio)."""
    lineas = fm.splitlines()
    dentro = False
    fuera: list[dict[str, str]] = []
    actual: dict[str, str] | None = None
    for linea in lineas:
        if re.match(rf"^{re.escape(clave)}\s*:", linea):
            dentro = True
            continue
        if not dentro:
            continue
        if linea.strip() and not linea.startswith((" ", "\t")):
            break
        m = re.match(r"^\s*-\s*(\w+):\s*(.*)$", linea)
        if m:
            if actual is not None:
                fuera.append(actual)
            actual = {m.group(1): _valor(m.group(2))}
            continue
        m = re.match(r"^\s+(\w+):\s*(.*)$", linea)
        if m and actual is not None:
            actual[m.group(1)] = _valor(m.group(2))
    if actual is not None:
        fuera.append(actual)
    return fuera


def mapa_simple(fm: str, clave: str) -> dict[str, str]:
    """Como `registros`, pero para un mapa suelto (sin lista): `dua:` con
    `representacion:`, `accion_expresion:` e `implicacion:` debajo."""
    lineas = fm.splitlines()
    dentro = False
    mapa: dict[str, str] = {}
    for linea in lineas:
        if re.match(rf"^{re.escape(clave)}\s*:", linea):
            dentro = True
            continue
        if not dentro:
            continue
        if linea.strip() and not linea.startswith((" ", "\t")):
            break
        m = re.match(r"^\s+(\w+):\s*(.*)$", linea)
        if m:
            mapa[m.group(1)] = _valor(m.group(2))
    return mapa


# ---------------------------------------------------------------------------
# Comprobaciones
# ---------------------------------------------------------------------------

def valida_front_matter(fm: str, inf: Informe) -> None:
    if not fm.strip():
        inf.error("falta el front matter YAML")
        return ""

    campos = campos_simples(fm)
    for obligatorio in ("title", "asignatura", "curso", "licencia", "modo"):
        if not campos.get(obligatorio):
            inf.error(f"front matter: falta `{obligatorio}`")

    modo = campos.get("modo", "")
    if modo and modo not in MODOS:
        inf.error(f"modo desconocido: {modo!r} (usa: {', '.join(sorted(MODOS))})")

    lic = campos.get("licencia", "")
    if lic and lic not in LICENCIAS_VALIDAS:
        inf.error(f"licencia no reconocida: {lic!r} "
                  f"(validas: {', '.join(sorted(LICENCIAS_VALIDAS))})")

    fuentes = bloque_lista(fm, "fuentes")
    if not fuentes:
        inf.error("front matter: falta el bloque `fuentes` (trazabilidad)")
    else:
        texto_fuentes = "\n".join(fuentes)
        for campo in ("id", "documento", "uso"):
            if f"{campo}:" not in texto_fuentes:
                inf.error(f"front matter: cada fuente necesita `{campo}:`")

        # La lista blanca solo protege el modo derivado (adaptar = heredar
        # licencia: hace falta saber cuál es y que sea compatible). En modo
        # original CUALQUIER fuente puede citarse como consulta —incluida la
        # cuarentena, con copyright de terceros—, porque no se reproduce su
        # expresión: el guardián real ahí es el detector de solapamiento
        # (valida_solapamiento, más abajo), no esta lista. Ver APUNTES.md,
        # "Uso de fuentes: enseñan, no se copian".
        for id_fuente in ids_de_fuentes(texto_fuentes):
            if modo == "original" and id_fuente in ("decreto65-2022", "curriculo-oficial"):
                # Referencia al currículo local, sin autorizar adaptaciones.
                continue
            if id_fuente in IDS_APROBADOS:
                continue
            if modo == "original":
                inf.aviso(
                    f"fuente `{id_fuente}` no está en la lista blanca "
                    f"(probablemente cuarentena, licencia SIN VERIFICAR). "
                    f"Válido en modo original como consulta —nunca como "
                    f"texto a copiar—; scripts/solapamiento.py es el que de "
                    f"verdad lo comprueba. Asegúrate de haber extraído su "
                    f"texto a extraccion/crudo/ antes de validar.")
            else:
                inf.error(
                    f"fuente `{id_fuente}` no está en la lista blanca de "
                    f"fuentes/FUENTES.md (aprobadas: "
                    f"{', '.join(sorted(IDS_APROBADOS))}). En modo derivado "
                    f"solo se puede adaptar una fuente aprobada con licencia "
                    f"conocida. Si viene de cuarentena, o cambia el apunte a "
                    f"modo: original (consulta, sin reproducir su texto), o "
                    f"revisa su licencia y apruébala en FUENTES.md primero.")

        # Compatibilidad de licencias: solo aplica si el apunte ADAPTA la
        # fuente. Un apunte original no es obra derivada y no hereda nada.
        if (modo == "derivado" and "mareaverde" in texto_fuentes
                and lic and lic != "CC BY-NC-SA 4.0"):
            inf.error("modo derivado con fuente Marea Verde (BY-NC-SA): la "
                      "licencia del apunte debe ser CC BY-NC-SA 4.0")

    if not bloque_lista(fm, "objetivos"):
        inf.error("front matter: falta el bloque `objetivos`")

    return modo


def valida_objetivos(fm: str, inf: Informe) -> None:
    objetivos = [l.strip().lstrip("- ").strip('"\'')
                 for l in bloque_lista(fm, "objetivos")]
    if not objetivos:
        return
    if not 3 <= len(objetivos) <= 6:
        inf.error(f"{len(objetivos)} objetivos (APUNTES.md pide entre 3 y 6)")
    for obj in objetivos:
        primera = obj.split()[0].lower() if obj.split() else ""
        if primera in VERBOS_VAGOS:
            inf.error(f"objetivo con verbo no observable: {obj!r} "
                      f"(empieza por «{primera}»)")


def valida_trazabilidad(fm: str, inf: Informe) -> None:
    """Front matter, bloque `trazabilidad`: cierra objetivo -> apartado ->
    criterio (ver APUNTES.md, "Front matter: esquema formal", y
    schema/front-matter.schema.json)."""
    objetivos = [l.strip().lstrip("- ").strip('"\'')
                 for l in bloque_lista(fm, "objetivos")]
    if not objetivos:
        return  # ya lo reporta valida_front_matter

    traz = registros(fm, "trazabilidad")
    if not traz:
        inf.error("front matter: falta el bloque `trazabilidad` (objetivo -> "
                  "apartado -> criterio)")
        return

    codigos_validos = {r.get("codigo", "") for r in registros(fm, "criterios_evaluacion")}
    objetivos_en_traz = {r.get("objetivo", "") for r in traz}

    for obj in objetivos:
        if obj not in objetivos_en_traz:
            inf.error(f"trazabilidad: falta una entrada para el objetivo "
                      f"{obj!r}")

    for r in traz:
        obj = r.get("objetivo", "?")
        actividades = r.get("actividades", "")
        if not actividades or actividades == "?":
            inf.error(f"trazabilidad: sin apartado para el objetivo {obj!r}")
        criterio = r.get("criterio", "")
        if not criterio or criterio == "?":
            inf.error(f"trazabilidad: sin criterio para el objetivo {obj!r}")
            continue
        for codigo in (c.strip() for c in criterio.split(",")):
            if codigo not in codigos_validos:
                inf.error(f"trazabilidad: el criterio {codigo!r} del objetivo "
                          f"{obj!r} no está en `criterios_evaluacion`")


def valida_dua(fm: str, inf: Informe) -> None:
    """Front matter, bloque `dua`: representación, acción/expresión e
    implicación (pautas CAST). Documenta elementos DUA que el apunte ya
    tiene, no una promesa de formatos que no existen."""
    dua = mapa_simple(fm, "dua")
    if not dua:
        inf.error("front matter: falta el bloque `dua` (representación, "
                  "acción/expresión, implicación)")
        return
    for clave in ("representacion", "accion_expresion", "implicacion"):
        if not dua.get(clave):
            inf.error(f"dua: falta o está vacío `{clave}`")


def valida_estructura(cuerpo: str, inf: Informe) -> None:
    for titulo, nombre in SECCIONES_OBLIGATORIAS:
        # strip por los dos lados, no rstrip: "¿Qué vas a aprender?" conserva
        # el "¿" si solo se limpia por la derecha, y entonces el \b de abajo
        # no casa —entre un espacio y un "¿" no hay frontera de palabra—.
        patron = re.escape(titulo.strip("¿?"))
        # Con \b, para no dar por buena una sección que en realidad no está:
        # sin él, un apunte con "## Disoluciones" pero sin sección de
        # soluciones pasaría la comprobación, porque "diSOLUCIONES" contiene
        # la palabra buscada.
        if not re.search(rf"^#+\s*.*\b{patron}\b", cuerpo,
                         re.MULTILINE | re.IGNORECASE):
            inf.error(f"falta la sección de {nombre} («{titulo}»)")


def valida_didactica(cuerpo: str, inf: Informe) -> None:
    if "Error frecuente" not in cuerpo:
        inf.error("ningún «Error frecuente» señalado")

    niveles = {n: cuerpo.count(n) for n in ("●●●", "●●", "●")}
    # los recuentos se solapan: ● aparece dentro de ●● y ●●●
    basicos = niveles["●"] - 2 * niveles["●●"] + niveles["●●●"]
    if niveles["●"] == 0:
        inf.error("los ejercicios no están marcados por nivel (●/●●/●●●)")
    elif basicos <= 0:
        inf.aviso("no se detectan ejercicios de nivel básico (●)")

    if not re.search(r"Recuperaci[oó]n|Repaso espaciado", cuerpo, re.IGNORECASE):
        inf.aviso("no se detecta práctica de recuperación espaciada")

    if "esencial en 5 líneas" not in cuerpo.lower() and \
       "lo esencial" not in cuerpo.lower():
        inf.aviso("falta el resumen «lo esencial» para adaptación/repaso rápido")


def valida_autoevaluacion(cuerpo: str, inf: Informe) -> None:
    m = re.search(r"^#+\s*.*Autoevaluaci[oó]n.*$", cuerpo, re.MULTILINE | re.I)
    # \b delante de "Soluciones" no es un adorno: sin él, un encabezado tan
    # normal en química como "## 3. Disoluciones: soluto y disolvente" casa
    # con el patrón —"diSOLUCIONES"— y el validador cree que las soluciones
    # están antes que la autoevaluación.
    s = re.search(r"^#+\s*.*\bSoluciones\b.*$", cuerpo, re.MULTILINE | re.I)
    if not (m and s):
        return
    if s.start() < m.start():
        inf.error("las soluciones aparecen antes que la autoevaluación")
    bloque = cuerpo[m.end():s.start()]
    preguntas = len(re.findall(r"^ {0,2}\d+[.)][ \t]+", bloque, re.MULTILINE))
    if preguntas == 0:
        inf.error("la autoevaluación no tiene preguntas numeradas")
    elif not 8 <= preguntas <= 12:
        inf.aviso(f"{preguntas} preguntas de autoevaluación "
                  f"(APUNTES.md pide entre 8 y 12)")

    soluciones = cuerpo[s.end():]
    nivel = len(s.group()) - len(s.group().lstrip("#"))
    siguiente = re.search(r"^#{1," + str(nivel) + r"}[ \t]+", soluciones, re.M)
    if siguiente:
        soluciones = soluciones[:siguiente.start()]
    resueltas = len(re.findall(r"^ {0,2}\d+[.)][ \t]+", soluciones, re.MULTILINE))
    if preguntas and resueltas < preguntas:
        inf.error(f"{preguntas} preguntas pero solo {resueltas} soluciones")


def valida_enlaces_locales(cuerpo: str, ruta: Path, inf: Informe) -> None:
    for destino in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", cuerpo):
        if destino.startswith(("http://", "https://", "data:")):
            continue
        if not (ruta.parent / destino).exists():
            inf.error(f"imagen inexistente: {destino}")


def valida_solapamiento(ruta: Path, modo: str, inf: Informe) -> None:
    """En modo original, el apunte no puede reproducir la expresión de la fuente."""
    if not solapamiento.CRUDO.exists() or not any(solapamiento.CRUDO.rglob("*.md")):
        if modo == "original":
            inf.aviso("no se puede comprobar el solapamiento: no hay material "
                      "en extraccion/crudo/ (ejecuta extraccion/extraer.py)")
        return

    r = solapamiento.analiza(ruta, umbral=UMBRAL_ORIGINAL)
    if not r["tramos"]:
        return

    if modo == "original":
        for longitud, texto, fuente in r["tramos"][:5]:
            recorte = texto if len(texto) < 80 else texto[:77] + "..."
            inf.error(f"coincide literalmente con {fuente} "
                      f"({longitud} palabras): «{recorte}»")
        if len(r["tramos"]) > 5:
            inf.error(f"... y {len(r['tramos']) - 5} coincidencias más "
                      f"(ejecuta scripts/solapamiento.py para verlas)")
    else:
        mayor = r["tramos"][0][0]
        inf.aviso(f"reutiliza {len(r['tramos'])} tramos literales de las "
                  f"fuentes (el mayor, de {mayor} palabras). Legítimo en modo "
                  f"derivado; comprueba que la licencia lo refleja.")


# --- Sintaxis LaTeX ---------------------------------------------------------
#
# Esta comprobación no la hace un modelo de lenguaje: la hace un parser. Un
# apunte con una fórmula rota renderiza un hueco en blanco, y un hueco en
# blanco en mitad de un ejemplo resuelto es peor que no tener el ejemplo,
# porque el alumnado cree que le falta un paso que en realidad nunca existió.

# Macros que en este proyecto SIEMPRE llevan un argumento entre llaves.
MACROS_CON_ARGUMENTO = (
    "frac", "dfrac", "tfrac", "text", "mathrm", "underbrace", "overbrace",
    "sqrt", "boxed", "cancel", "overset", "underset", "hat", "vec",
)


def _formulas(cuerpo: str) -> list[str]:
    """Devuelve el contenido de cada fórmula, en bloque o en línea."""
    fuera = []
    for m in re.finditer(r"\$\$(.*?)\$\$", cuerpo, re.S):
        fuera.append(m.group(1))
    # Las de línea, sobre el texto ya sin bloques, para no partirlos por la mitad.
    resto = re.sub(r"\$\$.*?\$\$", "", cuerpo, flags=re.S)
    for m in re.finditer(r"(?<!\$)\$([^$\n]+)\$", resto):
        fuera.append(m.group(1))
    return fuera


def _cuenta_grupos(f: str, desde: int) -> int:
    """Cuántos grupos {...} consecutivos empiezan en `desde`.

    Salta los espacios y saltos de línea entre grupos: en un apunte con las
    líneas ajustadas a 80 columnas es normal que el denominador de un \frac
    empiece en la línea siguiente, y eso es LaTeX perfectamente válido.
    """
    i, grupos = desde, 0
    while i < len(f) and f[i].isspace():
        i += 1
    while i < len(f) and f[i] == "{":
        prof = 0
        while i < len(f):
            if f[i] == "{":
                prof += 1
            elif f[i] == "}":
                prof -= 1
                if prof == 0:
                    i += 1
                    grupos += 1
                    while i < len(f) and f[i].isspace():
                        i += 1
                    break
            i += 1
        else:
            break
    return grupos


def valida_latex(cuerpo: str, inf: Informe) -> None:
    if cuerpo.count("$$") % 2:
        inf.error("LaTeX: hay un `$$` sin cerrar")
        return
    sin_bloques = re.sub(r"\$\$.*?\$\$", "", cuerpo, flags=re.S)
    if sin_bloques.count("$") % 2:
        inf.error("LaTeX: hay un `$` de línea sin cerrar")

    for f in _formulas(cuerpo):
        breve = re.sub(r"\s+", " ", f).strip()[:55]
        if f.count("{") != f.count("}"):
            inf.error(f"LaTeX: llaves descompensadas en «{breve}…»")
            continue
        for macro in MACROS_CON_ARGUMENTO:
            for m in re.finditer(r"\\" + macro + r"(?![a-zA-Z])", f):
                j = m.end()
                # \sqrt admite un índice opcional entre corchetes antes
                # de la llave, p. ej. \sqrt[3]{8}.
                if macro == "sqrt" and j < len(f) and f[j] == "[":
                    cierre = f.find("]", j)
                    if cierre != -1:
                        j = cierre + 1
                if j >= len(f) or f[j] != "{":
                    inf.error(f"LaTeX: `\\{macro}` sin argumento en «{breve}…»")
                elif macro in ("frac", "dfrac", "tfrac") and \
                        _cuenta_grupos(f, j) < 2:
                    inf.error(f"LaTeX: `\\{macro}` con un solo argumento "
                              f"en «{breve}…»")
        # 10{-3} en vez de 10^{-3}: el exponente perdido por el camino.
        if re.search(r"(?<![\^_\w])\d+\{[-+]?\d", f):
            inf.error(f"LaTeX: potencia sin `^` en «{breve}…»")


# --- Andamiaje: el ejemplo a medias -----------------------------------------

def valida_andamiaje(cuerpo: str, inf: Informe) -> None:
    """APUNTES.md, sección de estructura interna, exige la secuencia
    explicación → ejemplo resuelto → ejemplo parcialmente resuelto → ejercicios.

    El ejemplo a medias es el que más se cae al redactar, porque es el único
    que no se echa de menos leyendo: el apunte parece completo sin él. Por eso
    esta comprobación es un error y no un aviso.
    """
    resueltos = len(re.findall(r"^#+\s*Ejemplo resuelto", cuerpo, re.M))
    parciales = len(re.findall(r"^#+\s*Ejemplo a medias", cuerpo, re.M))

    # Un ejemplo «a medias» sin huecos que rellenar es un ejemplo resuelto con
    # otro título. El proyecto usa tres formas de marcar el hueco, todas
    # válidas: \underline{\phantom{}} en modo matemático, guiones bajos
    # escapados y guiones bajos entre comillas invertidas.
    for m in re.finditer(r"^#+\s*Ejemplo a medias\s*$(.*?)(?=^#+\s|\Z)",
                         cuerpo, re.S | re.M):
        bloque = m.group(1)
        if not (r"\underline" in bloque or r"\_\_" in bloque
                or "`__" in bloque or "___" in bloque):
            inf.error("un «Ejemplo a medias» no deja ningún hueco: si está "
                      "resuelto entero, no es un ejemplo a medias")
    if resueltos == 0:
        inf.error("ningún «Ejemplo resuelto»")
    if parciales == 0:
        inf.error("ningún «Ejemplo a medias» (APUNTES.md exige el ejemplo "
                  "parcialmente resuelto entre el resuelto y los ejercicios)")
    elif parciales < max(1, resueltos // 3):
        inf.aviso(f"{resueltos} ejemplos resueltos y solo {parciales} a "
                  f"medias: el andamiaje se retira de golpe")


# --- Longitud del gancho ----------------------------------------------------

def valida_gancho(cuerpo: str, inf: Informe) -> None:
    """El gancho es la sección de nivel 2 anterior al apartado «1.»."""
    m = re.search(r"^## (?!\d+\.)(?!¿)(?!Ficha)(.+?)$", cuerpo, re.M)
    if not m:
        return
    resto = cuerpo[m.end():]
    fin = re.search(r"^## ", resto, re.M)
    texto = resto[:fin.start()] if fin else resto
    # No cuentan ni los avisos de seguridad ni las líneas en blanco.
    lineas = [l for l in texto.strip().splitlines()
              if l.strip() and not l.lstrip().startswith(">")]
    if len(lineas) > 14:
        inf.aviso(f"el gancho ocupa {len(lineas)} líneas (APUNTES.md pide "
                  f"unas 10)")


def valida_anexo(ruta: Path, campos: dict, cuerpo: str, inf: Informe) -> None:
    """Los anexos comparten la ficha del tema y tienen enlaces recíprocos."""
    tipo = campos.get("tipo")
    base = ruta.stem.removesuffix("-ejercicios").removesuffix("-solucionario")
    tema = ruta.parent.parent / (base + ".qmd")
    cuaderno = ruta.with_name(base + "-ejercicios.qmd")
    soluciones = ruta.with_name(base + "-solucionario.qmd")
    if ruta == cuaderno and tipo == "cuaderno_ejercicios":
        enlaces = {"apunte_relacionado": tema, "solucionario": soluciones}
    elif ruta == soluciones and tipo == "solucionario":
        enlaces = {"cuaderno_relacionado": cuaderno}
    else:
        inf.error("tipo de anexo o nombre de archivo incorrecto")
        return
    for clave, destino in enlaces.items():
        if campos.get(clave) != destino.relative_to(RAIZ).as_posix() or not destino.is_file():
            inf.error(f"enlace incorrecto o ausente: {clave}")
    if not campos.get("title") or not cuerpo.strip():
        inf.error("anexo sin título o contenido")
    if not tema.is_file():
        inf.error("falta el tema asociado")
        return
    ficha = campos_simples(parte_front_matter(tema.read_text(encoding="utf-8"))[0])
    for clave in ("asignatura", "curso", "tema", "modo", "licencia"):
        if not campos.get(clave) or campos[clave] != ficha.get(clave):
            inf.error(f"{clave} no coincide con el tema")
    valida_enlaces_locales(cuerpo, ruta, inf)
    valida_latex(cuerpo, inf)
    valida_solapamiento(ruta, campos.get("modo", ""), inf)


def valida(ruta: Path) -> Informe:
    inf = Informe(ruta)
    texto = ruta.read_text(encoding="utf-8")
    fm, cuerpo = parte_front_matter(texto)
    try:
        datos = yaml.safe_load(fm)
    except yaml.YAMLError as exc:
        inf.error(f"YAML inválido: {exc}")
        return inf
    if not isinstance(datos, dict):
        inf.error("falta la ficha YAML")
        return inf
    if DIR_APUNTES in ruta.parents:
        numero = datos.get("tema")
        if type(numero) is not int or not ruta.name.startswith(f"{numero:02}-"):
            inf.error("el número de tema no coincide con el nombre del archivo")
    if ruta.parent.name == "ejercicios" and DIR_APUNTES in ruta.parents:
        valida_anexo(ruta, campos_simples(fm), cuerpo, inf)
        return inf
    if "<!-- BORRADOR -->" in cuerpo:
        inf.error("completa la plantilla y retira la marca BORRADOR")
    modo = valida_front_matter(fm, inf)
    valida_solapamiento(ruta, modo, inf)
    valida_objetivos(fm, inf)
    valida_trazabilidad(fm, inf)
    valida_dua(fm, inf)
    valida_estructura(cuerpo, inf)
    valida_didactica(cuerpo, inf)
    valida_latex(cuerpo, inf)
    valida_andamiaje(cuerpo, inf)
    valida_gancho(cuerpo, inf)
    valida_autoevaluacion(cuerpo, inf)
    valida_enlaces_locales(cuerpo, ruta, inf)
    return inf


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description="Valida apuntes contra APUNTES.md")
    ap.add_argument("archivos", nargs="*", help="por defecto: todos")
    ap.add_argument("--estricto", action="store_true",
                    help="tratar los avisos como errores")
    args = ap.parse_args()

    rutas = ([Path(a).resolve() for a in args.archivos] if args.archivos
             else sorted(DIR_APUNTES.rglob("*.qmd")))
    rutas = [r for r in rutas if not r.name.startswith("_")]

    if not rutas:
        print("No hay apuntes que validar.")
        return 0

    fallos = 0
    for ruta in rutas:
        inf = valida(ruta)
        rel = ruta.relative_to(RAIZ) if RAIZ in ruta.parents else ruta
        if inf.errores or inf.avisos:
            print(f"\n{rel}")
            for e in inf.errores:
                print(f"  ERROR  {e}")
            for a in inf.avisos:
                print(f"  aviso  {a}")
        else:
            print(f"OK     {rel}")
        if inf.errores or (args.estricto and inf.avisos):
            fallos += 1

    print(f"\n{len(rutas) - fallos}/{len(rutas)} apuntes pasan la validación.")
    print("Recuerda: esto no verifica el rigor de los contenidos ni la "
          "calidad didáctica. Revisa a mano antes de llevarlo al aula.")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
