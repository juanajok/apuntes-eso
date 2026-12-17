#!/usr/bin/env python3
"""
Espejo local de los apuntes de Marea Verde.

Sitio: https://www.apuntesmareaverde.org.es/
Licencia del material: Creative Commons BY-NC-SA 3.0 (Apuntes Marea Verde).

Solo biblioteca estandar de Python 3.8+. Reanudable: si se corta, relanza y
sigue donde iba.

POR QUE ESTA VERSION RECORRE DIRECTORIOS Y NO ENLACES
-----------------------------------------------------
La version anterior rastreaba el sitio siguiendo enlaces, y se dejaba mucho
material fuera. El motivo: varias paginas de indice enlazan solo una parte de
lo que hay en sus carpetas. El caso claro es Fisica y Quimica, cuyo
index.html enlaza 3 documentos mientras que /grupos/fyq/2eso/ contiene 4; y
hay carpetas enteras (adultos, db, ec, inf, lg_ko) a las que no llega ningun
enlace desde las portadas.

El servidor tiene activado el listado de directorios de Apache ("Index of
/..."), asi que se puede recorrer el arbol de verdad. Estrategia hibrida:

  1. Se pide la URL de un directorio.
     - Si responde un listado, se enumeran sus ficheros y subdirectorios
       directamente: eso incluye lo que no enlaza nadie.
     - Si responde una pagina normal (porque hay index.html, que es lo que
       pasa en /grupos/mat/ o /grupos/fyq/), se parsean sus enlaces como
       antes.
  2. De CADA fichero descubierto se encola ademas su carpeta padre para
     intentar listarla. Este es el paso que de verdad cambia el resultado:
     basta con conocer un fichero de una carpeta para descubrir todos sus
     hermanos, aunque la pagina solo enlazara uno.

Ademas del recorrido, con --zip se descarga /grupos/name.zip (~3.6 GB), que
es un volcado del sitio publicado por sus autores, y con --comparar se
contrasta su contenido con lo que ha traido el recorrido, para ver si alguno
de los dos se deja algo.

Uso:
    python3 fuentes/mareaverde/descargar.py                    # todo
    python3 fuentes/mareaverde/descargar.py --listar           # solo mapear
    python3 fuentes/mareaverde/descargar.py --asignaturas mat  # solo /grupos/mat/
    python3 fuentes/mareaverde/descargar.py --hilos 8
    python3 fuentes/mareaverde/descargar.py --zip              # + name.zip
    python3 fuentes/mareaverde/descargar.py --comparar         # zip vs recorrido
    python3 fuentes/mareaverde/descargar.py --force            # re-descargar
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import time
import threading
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote_to_bytes, urljoin, urlsplit, urlunsplit, quote
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

# --------------------------------------------------------------------------
# Configuracion
# --------------------------------------------------------------------------

AQUI = Path(__file__).resolve().parent

HOSTS = {"www.apuntesmareaverde.org.es", "apuntesmareaverde.org.es"}
HOST = "www.apuntesmareaverde.org.es"
BASE = f"https://{HOST}"

RAIZ_MATERIAL = "/grupos/"

# Puntos de entrada del recorrido.
SEMILLAS = ["/", "/grupos/"]

# --------------------------------------------------------------------------
# Alcance del proyecto: ciencias de ESO, en castellano.
#
# Marea Verde publica material de casi todas las materias y de todos los
# niveles (Bachillerato, Selectividad, FP, personas adultas), y en gallego y
# valenciano ademas de castellano. Bajarlo entero son ~3 GB de los que la
# mayor parte no se va a usar nunca en este proyecto.
#
# Estos dos filtros se aplican POR DEFECTO. Con --todo se desactivan, por si
# algun dia hace falta el espejo completo.
# --------------------------------------------------------------------------

# Por defecto se descargan todas las asignaturas en castellano de ESO y
# Bachillerato (incluidos los enlaces de Lengua en Google Drive).
# Con --todo se incluyen también idiomas cooficiales, FP, adultos y Selectividad.
# Con --solo-eso-ciencias se recupera el recorte original (mat/fyq/cn de ESO).
ASIGNATURAS_CIENCIAS = ["mat", "fyq", "cn"]

# Niveles/secciones excluidos en modo por defecto (para evitar duplicar
# idiomas cooficiales o descargar FP/adultos/Selectividad salvo con --todo).
FUERA_DE_CASTELLANO = [
    r"/gallego/", r"/galego/", r"/valenciano/",
    r"/personas adultas/", r"/fp/", r"/otros niveles/",
    r"/selectividad/", r"/neuronas/", r"/materiales/",
]
RE_FUERA_CASTELLANO = re.compile("|".join(FUERA_DE_CASTELLANO), re.IGNORECASE)

# Carpetas y patrones extra que solo excluye --solo-eso-ciencias.
FUERA_DE_ALCANCE = [
    r"/bachillerato/", r"/selectividad/", r"/personas adultas/", r"/fp/",
    r"/otros niveles/", r"/neuronas/", r"/materiales/",
    r"/gallego/", r"/galego/", r"/valenciano/",
]
RE_FUERA_DE_ALCANCE = re.compile("|".join(FUERA_DE_ALCANCE), re.IGNORECASE)

# No basta con filtrar carpetas: en /grupos/mat/LOMLOE/ conviven, sueltos y
# al mismo nivel que los de ESO, ficheros que no son de ESO ni castellano:
#
#   00 CASIO 1BACH COMPLETO.pdf      Bachillerato
#   BC1/BC2 Soluciones.pdf           Bachillerato de Ciencias, 1o y 2o
#   BS1/BS2 Soluciones.pdf           Bachillerato de Sociales, 1o y 2o
#   3ESOExercicisCatala.pdf          catalan
#   2ESOEjerciciosCatala.pdf         catalan (en la carpeta 2ESO)
#
# Asi que el mismo criterio se aplica tambien al nombre del fichero.
FUERA_POR_NOMBRE = [
    r"\d\s*bach",                 # "1BACH", "2 BACH"
    r"bachillerato",
    r"^b[cs][12][\s_.-]",         # BC1/BC2/BS1/BS2 Soluciones
]
RE_FUERA_POR_NOMBRE = re.compile("|".join(FUERA_POR_NOMBRE), re.IGNORECASE)

# Catalan y valenciano dentro de las carpetas de Matematicas.
#
# En 1ESO el castellano usa espacios y la traduccion usa guiones bajos
# ("1 05 Fracciones.pdf" vs "1_05_Fraccions.pdf"), pero en 2ESO LOS DOS
# IDIOMAS usan guiones bajos:
#
#     2_04_Divisibilidad.pdf   castellano     2_04_DIVISIBILITAT.pdf  catalan
#     2_07_Cuerpos.pdf         castellano     2_07_Cossos.pdf         catalan
#
# Asi que no hay patron de nomenclatura del que fiarse: filtrar por guion
# bajo habria borrado material en castellano. Lo unico que distingue de
# verdad son las palabras.
#
# Y esto se aplica SOLO bajo /grupos/mat/: "nombres" es catalan para
# "numeros", pero /grupos/cn/Temario_02_nombres.htm es castellano y no debe
# caer aqui.
IDIOMA_NO_CASTELLANO = [
    r"resolucio(?!n)",            # Resolucio; "Resolucion" lleva n detras
    r"problemes", r"exercicis",
    # Catalan para "numeros". Ojo con \b: el guion bajo cuenta como caracter
    # de palabra, asi que \bnombres\b NO casa en "2_02_Nombres.pdf".
    r"(?<![a-z])nombres(?![a-z])",
    r"potencies", r"divisibilitat", r"enters", r"fraccions", r"decimals",
    r"mesura", r"figuresplanes", r"longituds", r"longitud\.",
    r"proporcions", r"grafiques", r"cossos",
    r"catal[aà]", r"galego", r"gallego", r"valenci",
    r"estadistica\s*val", r"algebrav",    # marcados con "val" o "V"
    # Serie de 1ESO en catalan. Se incluye porque 1_11_algebra.pdf y
    # 1_13_Estadistica.pdf se escriben IGUAL en los dos idiomas y no hay
    # palabra que los delate; su gemelo en castellano es "1 11 algebra.pdf",
    # con espacios. Comprobado contra el listado real de 1ESO: todos los
    # ficheros "1_NN_" de esa carpeta son de la traduccion. Es a proposito
    # que la regla sea tan estrecha (solo "1_"): en 2ESO seria destructiva.
    r"^1_\d\d_",
]
RE_IDIOMA = re.compile("|".join(IDIOMA_NO_CASTELLANO), re.IGNORECASE)

NOMBRES = {
    "mat": "Matematicas",
    "fyq": "Fisica y Quimica",
    "cn": "Biologia y Geologia",
    "lg": "Lengua castellana y Literatura",
    "lg_ko": "Lengua (version antigua)",
    "gh": "Geografia e Historia",
    "tec": "Tecnologia",
    "cla": "Cultura Clasica",
    "mu": "Musica",
    "dib": "Dibujo",
    "db": "Dibujo (carpeta alternativa)",
    "ec": "Economia",
    "ef": "Educacion Fisica",
    "inf": "Informatica",
    "adultos": "Educacion de personas adultas",
}

# El zip del sitio entero. Se excluye del recorrido normal porque son 3.6 GB
# y no es material didactico suelto: se baja aparte, con --zip.
NOMBRE_ZIP = "name.zip"
URL_ZIP = f"{BASE}/grupos/{NOMBRE_ZIP}"

# --------------------------------------------------------------------------
# Material que NO esta en el dominio principal.
# Lengua y Literatura se mudo a Google Sites y publica los libros en Google
# Drive, asi que hay que traerlos aparte.
# --------------------------------------------------------------------------
EXTRAS = [
    ("lg", "1ESO/Lengua_y_Literatura_1ESO.pdf",       "1Eo9vqokwox9NrWf1kGZ-ikgyY3cBGCB9"),
    ("lg", "2ESO/Lengua_y_Literatura_2ESO.pdf",       "1sUKRUFzlqXbj6bdTg-sxKYqXqHEQpxb6"),
    ("lg", "3ESO/Lengua_y_Literatura_3ESO.pdf",       "13DPZWrPTtHIrRZ0kvIqFrvyhjg9Y75yE"),
    ("lg", "4ESO/Lengua_y_Literatura_4ESO.pdf",       "1c8DzHmkk-3_xwTlG4ZufU1Nnha1M_ocT"),
    ("lg", "1BACH/Lengua_y_Literatura_1Bach.pdf",     "1J7nCFkllcQtBZr_fG-pMmeZ4eR_yMOAw"),
    ("lg", "2BACH/Lengua_y_Literatura_2Bach.pdf",     "1J54bMhIu-4mbPs0iH7GdYM17C7iuvkUJ"),
]

# Extensiones que se rastrean como paginas (ademas de las URL de directorio).
EXT_HTML = {".htm", ".html", ".shtml", ".php", ".asp", ""}

# Ruido, no material. Tres cosas distintas:
#
#   __ovh_icons/  iconos del listado de Apache.
#   *_archivos/   carpetas que genera Microsoft Word al guardar como HTML.
#                 Solo contienen colorschememapping.xml, filelist.xml y
#                 themedata.thmx: metadatos de estilo, ni una linea de
#                 contenido. Hay una por cada pagina del sitio.
#   *.html~       copias de seguridad del editor. El sitio esta lleno:
#   *.bak         en ej_interactivos/divisibilidad/ la mitad de los 44
#                 ficheros son .html~ o .html~~ del mismo documento.
RE_RUIDO = re.compile(
    r"/__ovh_icons/"
    r"|/cgi-bin/"
    r"|_archivos/"
    r"|~+$"                        # copias de seguridad: fichero.html~, ~~...
    r"|\.bak$",
    re.IGNORECASE)

USER_AGENT = ("Mozilla/5.0 (compatible; apuntes-mareaverde-mirror/3.0; "
              "uso personal y educativo)")

TIMEOUT = 45
REINTENTOS = 3
PAUSA = 0.2
MAX_PAGINAS = 20000

_lock = threading.Lock()


def log(m: str) -> None:
    with _lock:
        print(m, flush=True)


# --------------------------------------------------------------------------
# Parseo
# --------------------------------------------------------------------------

class ExtractorEnlaces(HTMLParser):
    """Saca href/src de una pagina. Incluye <frame>, que el sitio usa mucho."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.enlaces: list[str] = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        tag = tag.lower()
        valor = ""
        if tag in ("a", "area"):
            valor = d.get("href") or ""
        elif tag in ("frame", "iframe"):
            valor = d.get("src") or ""
        valor = valor.strip()
        if valor and not valor.lower().startswith(
                ("mailto:", "javascript:", "tel:", "#")):
            self.enlaces.append(valor)


RE_TITULO_LISTADO = re.compile(r"<title>\s*Index of\s*/", re.IGNORECASE)


def es_listado(html: str) -> bool:
    """¿Es un listado de directorio de Apache y no una página del sitio?

    Se mira el <title> ("Index of /ruta"), que es lo que genera mod_autoindex
    y no aparece en las páginas del sitio. Comprobar solo la presencia de los
    enlaces de ordenación (?C=N;O=D) sería más frágil: no salen si el listado
    está configurado sin cabeceras de columna."""
    return bool(RE_TITULO_LISTADO.search(html))


def entradas_listado(html: str, url_dir: str) -> tuple[list[str], list[str]]:
    """De un listado de Apache saca (ficheros, subdirectorios) como URLs.

    Ignora los enlaces de ordenación (?C=...), el enlace al directorio padre
    y cualquier cosa que apunte fuera del propio directorio: en los listados
    el padre aparece como un enlace normal, y seguirlo haría que el recorrido
    subiera y bajara en bucle."""
    parser = ExtractorEnlaces()
    try:
        parser.feed(html)
    except Exception:
        pass

    ficheros: list[str] = []
    directorios: list[str] = []
    for href in parser.enlaces:
        if "?C=" in href:                       # ordenación de columnas
            continue
        destino = normaliza(urljoin(url_dir, href))
        if not mismo_sitio(destino):
            continue
        if RE_RUIDO.search(destino):
            continue
        # Solo lo que cuelga de este directorio: descarta el padre y saltos.
        if not destino.startswith(url_dir) or destino == url_dir:
            continue
        (directorios if destino.endswith("/") else ficheros).append(destino)
    return ficheros, directorios


# --------------------------------------------------------------------------
# URLs
# --------------------------------------------------------------------------

def normaliza(url: str) -> str:
    p = urlsplit(url)
    netloc = p.netloc or HOST
    if netloc in HOSTS:
        netloc = HOST
    return urlunsplit((p.scheme or "https", netloc, p.path or "/", "", ""))


def mismo_sitio(url: str) -> bool:
    return urlsplit(url).netloc in HOSTS


def codifica(url: str, cod: str = "utf-8") -> str:
    """Deja el path listo para HTTP sin re-codificar lo ya codificado.

    El sitio mezcla dos convenciones: unos enlaces llevan los acentos ya
    percent-encoded (%ED) y otros los llevan como bytes crudos. Hay que
    probar utf-8 y latin-1 porque el servidor solo responde a la codificación
    con la que se subió el fichero."""
    p = urlsplit(url)
    try:
        path = quote(p.path, safe="/%:@&=+$,~!*'()", encoding=cod)
    except UnicodeEncodeError:
        return ""
    return urlunsplit((p.scheme, p.netloc, path, p.query, ""))


def variantes(url: str) -> list[str]:
    """URLs equivalentes a probar, en orden de preferencia."""
    fuera = []
    for cod in ("utf-8", "latin-1", "cp1252"):
        v = codifica(url, cod)
        if v and v not in fuera:
            fuera.append(v)
    return fuera


def texto_ruta(url: str) -> str:
    """Path decodificado. Los %XX del sitio son latin-1, no utf-8."""
    crudo = unquote_to_bytes(urlsplit(url).path)
    for cod in ("utf-8", "cp1252", "latin-1"):
        try:
            return crudo.decode(cod)
        except UnicodeDecodeError:
            continue
    return crudo.decode("latin-1", errors="replace")


def extension(url: str) -> str:
    nombre = urlsplit(url).path.rsplit("/", 1)[-1]
    return ("." + nombre.rsplit(".", 1)[-1].lower()) if "." in nombre else ""


def es_pagina(url: str) -> bool:
    return extension(url) in EXT_HTML


def carpeta_de(url: str) -> str:
    """URL del directorio que contiene a un fichero."""
    p = urlsplit(url)
    return urlunsplit((p.scheme, p.netloc, p.path.rsplit("/", 1)[0] + "/", "", ""))


def asignatura_de(url: str) -> str:
    m = re.search(r"/grupos/([^/]+)/", texto_ruta(url))
    return m.group(1) if m else "_raiz"


_SANEA = re.compile(r'[<>:"|?*\x00-\x1f]')


def ruta_local(url: str, raiz: Path) -> Path:
    path = texto_ruta(url).lstrip("/")
    if path.startswith("grupos/"):
        path = path[len("grupos/"):]
    if path.endswith("/") or not path:
        path += "index.html"
    partes = [_SANEA.sub("_", t).strip().rstrip(".") or "_" for t in path.split("/")]
    return raiz.joinpath(*partes)


def decodifica(datos: bytes) -> str:
    """Los listados van en ISO-8859-1 y las páginas mezclan codificaciones."""
    for cod in ("utf-8", "cp1252", "latin-1"):
        try:
            return datos.decode(cod)
        except UnicodeDecodeError:
            continue
    return datos.decode("latin-1", errors="replace")


# --------------------------------------------------------------------------
# Red
# --------------------------------------------------------------------------

def descarga(url: str) -> tuple[bytes, str]:
    ultimo = None
    for candidata in variantes(url):
        for intento in range(REINTENTOS):
            try:
                req = Request(candidata, headers={"User-Agent": USER_AGENT})
                with urlopen(req, timeout=TIMEOUT) as r:
                    return r.read(), r.headers.get("Content-Type", "")
            except HTTPError as e:
                ultimo = e
                if e.code in (403, 404, 410):
                    break          # esta variante no existe: probar la siguiente
            except (URLError, TimeoutError, OSError) as e:
                ultimo = e
            time.sleep(1.0 * (intento + 1))
    raise ultimo if ultimo else RuntimeError("fallo desconocido")


def descarga_drive(file_id: str) -> bytes:
    """Baja un fichero publico de Google Drive, saltando la pagina de aviso
    de 'no se puede analizar en busca de virus' que sale con archivos grandes."""
    import http.cookiejar
    from urllib.parse import urlencode
    from urllib.request import build_opener, HTTPCookieProcessor

    op = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
    op.addheaders = [("User-Agent", USER_AGENT)]
    url = ("https://drive.usercontent.google.com/download"
           f"?id={file_id}&export=download&confirm=t")

    ultimo = None
    for intento in range(REINTENTOS):
        try:
            with op.open(url, timeout=TIMEOUT) as r:
                datos = r.read()
                ctype = r.headers.get("Content-Type", "")
            if "html" not in ctype.lower():
                return datos
            html = decodifica(datos)
            m = re.search(r'<form[^>]+action="([^"]+)"', html)
            if not m:
                raise RuntimeError("Drive devolvio HTML inesperado")
            accion = m.group(1).replace("&amp;", "&")
            campos = dict(re.findall(
                r'<input[^>]+name="([^"]+)"[^>]+value="([^"]*)"', html))
            with op.open(f"{accion}?{urlencode(campos)}", timeout=TIMEOUT) as r:
                return r.read()
        except Exception as e:
            ultimo = e
            time.sleep(1.5 * (intento + 1))
    raise ultimo if ultimo else RuntimeError("fallo desconocido")


# --------------------------------------------------------------------------
# Recorrido
# --------------------------------------------------------------------------

def explora(filtro: list[str] | None,
            solo_eso_ciencias: bool = False,
            solo_castellano: bool = True) -> tuple[dict[str, dict], list[tuple]]:
    """Recorre el sitio. Devuelve ({url_fichero: info}, errores).

    Mezcla dos formas de descubrir contenido, y esa mezcla es justo lo que
    arregla el problema de la versión anterior:
      - listados de directorio, que muestran TODO lo que hay en la carpeta;
      - enlaces de las páginas, para las carpetas que sirven index.html y no
        dejan ver el listado.
    Y de cada fichero encontrado se prueba su carpeta padre, que es como
    aparecen los ficheros que no enlaza nadie."""
    pendientes: list[str] = [normaliza(BASE + s) for s in SEMILLAS]
    dirs_probados: set[str] = set()
    pags_vistas: set[str] = set()
    ficheros: dict[str, dict] = {}
    errores: list[tuple] = []
    listados = 0

    def interesa(url: str) -> bool:
        if not mismo_sitio(url) or RE_RUIDO.search(url):
            return False
        ruta = texto_ruta(url)
        # El filtro de nivel/idioma se aplica aunque no haya filtro de
        # asignatura: si no, --asignaturas mat traería toda la Selectividad.
        if solo_eso_ciencias:
            if RE_FUERA_DE_ALCANCE.search(ruta):
                return False
            nombre = ruta.rsplit("/", 1)[-1]
            if RE_FUERA_POR_NOMBRE.search(nombre):
                return False
            if "/grupos/mat/" in ruta and RE_IDIOMA.search(nombre):
                return False
        elif solo_castellano:
            if RE_FUERA_CASTELLANO.search(ruta):
                return False
            nombre = ruta.rsplit("/", 1)[-1]
            if "/grupos/mat/" in ruta and RE_IDIOMA.search(nombre):
                return False
            if "/grupos/adultos/" in ruta:
                return False
        if filtro:
            return any(f in ruta for f in filtro)
        return True

    def anota_fichero(url: str, origen: str) -> None:
        if not interesa(url):
            return
        if url.rstrip("/").endswith(NOMBRE_ZIP):
            return                     # 3.6 GB: se baja aparte, con --zip
        # Se indexa por la ruta DECODIFICADA, no por la URL cruda. El mismo
        # fichero aparece con dos URL distintas segun de donde se descubra:
        # las paginas enlazan "T5 Sistemas materiales.pdf" con %20 y los
        # listados de Apache lo dan con el espacio crudo. Indexando por la
        # URL se contaban (y descargaban) dos veces.
        clave = texto_ruta(url)
        if clave in ficheros:
            return
        ficheros[clave] = {"url": url, "origen": origen,
                           "asignatura": asignatura_de(url)}
        # Clave: probar la carpeta del fichero para encontrar a sus hermanos.
        carpeta = carpeta_de(url)
        if carpeta not in dirs_probados and interesa(carpeta):
            pendientes.append(carpeta)

    while pendientes and len(pags_vistas) + len(dirs_probados) < MAX_PAGINAS:
        url = normaliza(pendientes.pop(0))
        es_dir = url.endswith("/")
        if es_dir:
            if url in dirs_probados:
                continue
            dirs_probados.add(url)
        else:
            if url in pags_vistas:
                continue
            pags_vistas.add(url)

        if not interesa(url) and url not in (normaliza(BASE + s) for s in SEMILLAS):
            continue

        try:
            datos, ctype = descarga(url)
        except Exception as e:
            errores.append((url, str(e)))
            continue

        if "html" not in ctype.lower() and not es_dir:
            continue                        # no era una página after all
        html = decodifica(datos)

        if es_listado(html):
            listados += 1
            fich, subdirs = entradas_listado(html, url)
            for f in fich:
                anota_fichero(f, url)
                if es_pagina(f) and f not in pags_vistas:
                    pendientes.append(f)     # las páginas también se rastrean
            for d in subdirs:
                if d not in dirs_probados and interesa(d):
                    pendientes.append(d)
            log(f"  [listado] {texto_ruta(url)}  "
                f"({len(fich)} ficheros, {len(subdirs)} carpetas)")
        else:
            parser = ExtractorEnlaces()
            try:
                parser.feed(html)
            except Exception:
                pass
            nuevos = 0
            for href in parser.enlaces:
                destino = normaliza(urljoin(url, href))
                if not mismo_sitio(destino) or RE_RUIDO.search(destino):
                    continue
                if destino.endswith("/"):
                    if destino not in dirs_probados and interesa(destino):
                        pendientes.append(destino)
                elif es_pagina(destino):
                    if destino not in pags_vistas and interesa(destino):
                        pendientes.append(destino)
                else:
                    antes = len(ficheros)
                    anota_fichero(destino, url)
                    nuevos += len(ficheros) - antes
            # La propia página se guarda también: es un espejo literal, y así
            # el sitio se puede navegar en local. Las URL de directorio
            # (.../fyq/) las mapea ruta_local a .../fyq/index.html.
            anota_fichero(url, url)
            if nuevos:
                log(f"  [página]  {texto_ruta(url)}  ({nuevos} nuevos)")

        time.sleep(PAUSA)

    log(f"\n{listados} directorios listados, {len(pags_vistas)} páginas leídas.")
    return ficheros, errores


# --------------------------------------------------------------------------
# Descarga
# --------------------------------------------------------------------------

def baja_todo(ficheros: dict[str, dict], raiz: Path, force: bool,
              hilos: int) -> tuple[list[dict], list[tuple]]:
    filas: list[dict] = []
    errores: list[tuple] = []
    total = len(ficheros)
    contador = {"n": 0}

    def tarea(info: dict):
        url = info["url"]
        destino = ruta_local(url, raiz)
        with _lock:
            contador["n"] += 1
            i = contador["n"]
        if destino.exists() and destino.stat().st_size > 0 and not force:
            with _lock:
                filas.append({**info, "ruta_local": str(destino.relative_to(raiz)),
                              "bytes": destino.stat().st_size})
            if i % 100 == 0:
                log(f"  [{i}/{total}] . {destino.name}")
            return
        try:
            datos, _ = descarga(url)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(datos)
            with _lock:
                filas.append({**info, "ruta_local": str(destino.relative_to(raiz)),
                              "bytes": len(datos)})
            log(f"  [{i}/{total}] + {destino.relative_to(raiz)} "
                f"({len(datos)/1024:.0f} KB)")
        except Exception as e:
            with _lock:
                errores.append((url, str(e)))
            log(f"  [{i}/{total}] ERROR {url}: {e}")

    with ThreadPoolExecutor(max_workers=hilos) as ex:
        list(ex.map(tarea, ficheros.values()))
    return filas, errores


def guarda_extras(raiz: Path, force: bool, filtro: list[str] | None):
    """Descarga EXTRAS (Google Drive). Devuelve (filas, errores)."""
    filas, errores = [], []
    pendientes = [e for e in EXTRAS
                  if not filtro or f"/grupos/{e[0]}/" in filtro]
    if not pendientes:
        return filas, errores
    log(f"\n=== Material externo (Google Drive): {len(pendientes)} archivos ===")
    for asig, rel, file_id in pendientes:
        destino = raiz / asig / rel
        url = f"https://drive.google.com/file/d/{file_id}/view"
        if destino.exists() and destino.stat().st_size > 0 and not force:
            filas.append({"asignatura": asig, "url": url,
                          "origen": "https://sites.google.com/view/lenguamareaverde",
                          "ruta_local": str(destino.relative_to(raiz)),
                          "bytes": destino.stat().st_size})
            log(f"  . {destino.relative_to(raiz)}")
            continue
        try:
            datos = descarga_drive(file_id)
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(datos)
            filas.append({"asignatura": asig, "url": url,
                          "origen": "https://sites.google.com/view/lenguamareaverde",
                          "ruta_local": str(destino.relative_to(raiz)),
                          "bytes": len(datos)})
            log(f"  + {destino.relative_to(raiz)} ({len(datos)/1024/1024:.1f} MB)")
        except Exception as e:
            errores.append((f"drive:{file_id}", str(e)))
            log(f"  ERROR drive:{file_id}: {e}")
    return filas, errores


def baja_zip(raiz: Path, force: bool) -> Path | None:
    destino = AQUI / NOMBRE_ZIP
    if destino.exists() and destino.stat().st_size > 0 and not force:
        log(f"\nEl zip ya está: {destino} "
            f"({destino.stat().st_size/1024/1024/1024:.2f} GB)")
        return destino
    log(f"\n=== Volcado completo del sitio ({NOMBRE_ZIP}) ===")
    log("Son unos 3,6 GB publicados por los propios autores. Puede tardar.")
    try:
        datos, _ = descarga(URL_ZIP)
    except Exception as e:
        log(f"No se ha podido descargar: {e}")
        return None
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(datos)
    log(f"  + {destino} ({len(datos)/1024/1024/1024:.2f} GB)")
    return destino


def compara_con_zip(raiz: Path, zip_path: Path) -> None:
    """Contrasta lo que trajo el recorrido con lo que hay dentro del zip."""
    if not zip_path.exists():
        log(f"\nNo hay zip que comparar en {zip_path}. Lánzalo con --zip.")
        return
    log(f"\n=== Comparando recorrido vs {zip_path.name} ===")

    def clave(nombre: str) -> str:
        n = nombre.replace("\\", "/").lstrip("/")
        if n.startswith("grupos/"):
            n = n[len("grupos/"):]
        return n.lower()

    try:
        with zipfile.ZipFile(zip_path) as z:
            en_zip = {clave(i.filename) for i in z.infolist() if not i.is_dir()}
    except Exception as e:
        log(f"No se ha podido leer el zip: {e}")
        return

    en_disco = {clave(str(p.relative_to(raiz)))
                for p in raiz.rglob("*") if p.is_file()}

    solo_zip = sorted(en_zip - en_disco)
    solo_disco = sorted(en_disco - en_zip)

    log(f"  {len(en_zip)} ficheros en el zip")
    log(f"  {len(en_disco)} ficheros en el recorrido")
    log(f"  {len(en_zip & en_disco)} en ambos")
    log(f"\n  {len(solo_zip)} solo en el zip:")
    for n in solo_zip[:25]:
        log(f"    {n}")
    if len(solo_zip) > 25:
        log(f"    ... y {len(solo_zip) - 25} más")
    log(f"\n  {len(solo_disco)} solo en el recorrido "
        f"(incluye lo de Google Drive, que no está en el zip):")
    for n in solo_disco[:25]:
        log(f"    {n}")
    if len(solo_disco) > 25:
        log(f"    ... y {len(solo_disco) - 25} más")

    informe = AQUI / "COMPARACION_zip.csv"
    with informe.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["fichero", "donde"])
        for n in solo_zip:
            w.writerow([n, "solo en el zip"])
        for n in solo_disco:
            w.writerow([n, "solo en el recorrido"])
    log(f"\n  Informe completo: {informe}")


# --------------------------------------------------------------------------
# Salidas
# --------------------------------------------------------------------------

def escribe_manifiesto(filas: list[dict], raiz: Path) -> None:
    destino = AQUI / "MANIFIESTO.csv"
    with destino.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["asignatura", "ruta_local", "url",
                                          "origen", "bytes"],
                           extrasaction="ignore")
        w.writeheader()
        for fila in sorted(filas, key=lambda x: (x["asignatura"], x["ruta_local"])):
            w.writerow(fila)


def escribe_indice(filas: list[dict], raiz: Path) -> None:
    por_asig: dict[str, list[dict]] = defaultdict(list)
    for fila in filas:
        por_asig[fila["asignatura"]].append(fila)

    lineas = ["# Apuntes Marea Verde — índice del espejo local", "",
              "Material de [Apuntes Marea Verde](https://www.apuntesmareaverde.org.es/), "
              "con licencia **CC BY-NC-SA 3.0**.", "",
              f"{len(filas)} ficheros, "
              f"{sum(x['bytes'] for x in filas)/1024/1024/1024:.2f} GB.", "",
              "| Asignatura | Ficheros | Tamaño |", "|---|---:|---:|"]
    for asig in sorted(por_asig):
        items = por_asig[asig]
        mb = sum(x["bytes"] for x in items) / 1024 / 1024
        lineas.append(f"| {NOMBRES.get(asig, asig)} (`{asig}`) | "
                      f"{len(items)} | {mb:.0f} MB |")
    lineas += ["", "## Detalle por asignatura", ""]
    for asig in sorted(por_asig):
        lineas.append(f"### {NOMBRES.get(asig, asig)} (`{asig}`)")
        lineas.append("")
        for fila in sorted(por_asig[asig], key=lambda x: x["ruta_local"]):
            lineas.append(f"- `{fila['ruta_local']}`")
        lineas.append("")
    (AQUI / "INDICE.md").write_text("\n".join(lineas), encoding="utf-8")


# --------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Espejo de Apuntes Marea Verde por listados de directorio")
    ap.add_argument("--listar", action="store_true",
                    help="mapear el sitio sin descargar nada")
    ap.add_argument("--asignaturas", nargs="+", metavar="ID",
                    help="limitar a estas carpetas de /grupos/ (p. ej. mat fyq lg)")
    ap.add_argument("--solo-eso-ciencias", action="store_true",
                    help="limitar al alcance original: mat, fyq y cn de ESO")
    ap.add_argument("--todo", action="store_true",
                    help="espejo completo del sitio: todas las materias, "
                         "todos los niveles y todos los idiomas (~3 GB)")
    ap.add_argument("--hilos", type=int, default=4,
                    help="descargas simultáneas (por defecto 4)")
    ap.add_argument("--zip", action="store_true",
                    help=f"descargar además {NOMBRE_ZIP} (~3,6 GB)")
    ap.add_argument("--comparar", action="store_true",
                    help="comparar el recorrido con el contenido del zip")
    ap.add_argument("--force", action="store_true",
                    help="re-descargar lo ya existente")
    ap.add_argument("--destino", type=Path,
                    default=AQUI / "archivos")
    args = ap.parse_args()

    raiz = args.destino

    # Alcance por defecto: todas las asignaturas en castellano de ESO y Bachillerato.
    # --asignaturas lo filtra, --solo-eso-ciencias aplica el recorte antiguo y
    # --todo desactiva todos los filtros.
    if args.todo:
        asignaturas, solo_eso_ciencias, solo_castellano = None, False, False
    elif args.solo_eso_ciencias:
        asignaturas = args.asignaturas or ASIGNATURAS_CIENCIAS
        solo_eso_ciencias, solo_castellano = True, True
    else:
        asignaturas = args.asignaturas
        solo_eso_ciencias, solo_castellano = False, True
    filtro = [f"/grupos/{a}/" for a in asignaturas] if asignaturas else None

    if args.comparar and not args.zip:
        compara_con_zip(raiz, AQUI / NOMBRE_ZIP)
        return 0

    log("Recorriendo el sitio (listados de directorio + enlaces)...")
    if args.todo:
        log("Espejo COMPLETO: todas las materias, niveles e idiomas.")
    elif args.solo_eso_ciencias:
        log(f"Alcance: {', '.join(asignaturas)} — solo ESO, solo castellano.")
    elif asignaturas:
        log(f"Alcance: {', '.join(asignaturas)} — ESO y Bachillerato, castellano.")
    else:
        log("Alcance: todas las asignaturas de ESO y Bachillerato en castellano.")
        log("(usa --todo si quieres también idiomas cooficiales, FP y adultos)")
    ficheros, errores_exp = explora(filtro, solo_eso_ciencias, solo_castellano)

    por_asig: dict[str, int] = defaultdict(int)
    for info in ficheros.values():
        por_asig[info["asignatura"]] += 1
    log(f"\n{len(ficheros)} ficheros encontrados:")
    for asig in sorted(por_asig):
        log(f"  {por_asig[asig]:5d}  {NOMBRES.get(asig, asig)} ({asig})")

    if args.listar:
        # Resumen por carpeta, no los primeros N por orden alfabético: con
        # cientos de ficheros, una muestra alfabética se queda atascada en la
        # primera carpeta y da la impresión de que faltan materias enteras.
        log("\nNada descargado (--listar). Desglose por carpeta:\n")
        por_carpeta: dict[str, list[str]] = defaultdict(list)
        for info in ficheros.values():
            ruta = texto_ruta(info["url"])
            carpeta, _, nombre = ruta.rpartition("/")
            # Las URL de directorio (.../cn/) no tienen nombre: son la página
            # índice de esa carpeta, que ruta_local guarda como index.html.
            por_carpeta[carpeta].append(nombre or "(índice de la carpeta)")
        for carpeta in sorted(por_carpeta):
            nombres = sorted(por_carpeta[carpeta])
            log(f"  {carpeta}/  ({len(nombres)})")
            for n in nombres[:3]:
                log(f"      {n}")
            if len(nombres) > 3:
                log(f"      ... y {len(nombres) - 3} más")
        return 0

    log(f"\n=== Descargando con {args.hilos} hilos ===")
    filas, errores = baja_todo(ficheros, raiz, args.force, args.hilos)

    filas_extra, errores_extra = guarda_extras(raiz, args.force, filtro)
    filas += filas_extra
    errores += errores_extra + errores_exp

    escribe_manifiesto(filas, raiz)
    escribe_indice(filas, raiz)

    zip_path = None
    if args.zip:
        zip_path = baja_zip(raiz, args.force)
    if args.comparar:
        compara_con_zip(raiz, zip_path or (AQUI / NOMBRE_ZIP))

    gb = sum(x["bytes"] for x in filas) / 1024 / 1024 / 1024
    log(f"\n=== Resumen ===")
    log(f"{len(filas)} ficheros ({gb:.2f} GB) en {raiz}")
    log(f"Manifiesto: {AQUI / 'MANIFIESTO.csv'}")
    log(f"Índice:     {AQUI / 'INDICE.md'}")
    if errores:
        log(f"\nErrores: {len(errores)} (relanza para reintentarlos)")
        for u, e in errores[:15]:
            log(f"  - {u}: {e}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("\nInterrumpido. Relanza para continuar donde ibas.")
        sys.exit(130)
