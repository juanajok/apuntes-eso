"""Catálogo de materias y referencias curriculares de la Comunidad de Madrid."""
from functools import lru_cache
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CARPETA = RAIZ / "curriculo"
ETAPAS = {"primaria": "Primaria", "eso": "ESO", "bach": "Bachillerato"}
LEGADO = {"matematicas": ("Matemáticas", "123", "4esoA", "4esoB"),
          "fisica-quimica": ("Física y Química", "234"),
          "biologia-geologia": ("Biología y Geología", "134")}


@lru_cache
def leer_json(nombre):
    ruta = CARPETA / nombre
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


@lru_cache
def grupos():
    datos = dict(leer_json("catalogo-cam.json"))
    for slug, (nombre, numeros, *especiales) in LEGADO.items():
        for nivel in [n + "eso" for n in numeros] + especiales:
            datos[f"{slug}/{nivel}"] = dict(materia=nombre, ley="Decreto 65/2022",
                url="https://www.bocm.es/boletin/CM_Orden_BOCM/2022/07/26/BOCM-20220726-2.PDF",
                documento=None)
    return datos


def nivel_de(grupo):
    nivel = grupo.split("/")[1]
    return re.fullmatch(r"(\d)(primaria|eso|bach)([AB]?)", nivel).groups()


def curso_de(grupo, opcion=True):
    numero, etapa, rama = nivel_de(grupo)
    return f"{numero}º {ETAPAS[etapa]}" + (f" {rama}" if opcion and rama else "")


def necesita_programacion(grupo):
    return grupos()[grupo]["documento"] == ""


def ficha(grupo, programacion=""):
    """Devuelve el extracto, la referencia y los criterios importados."""
    meta = grupos()[grupo]
    materia, nivel = grupo.split("/")
    referencia = f'{meta["ley"]}. {meta["url"]}'
    if meta["documento"] is None:
        ruta = f"curriculo/{materia}-{nivel[:4]}.md"
        return (RAIZ / ruta).read_text(encoding="utf-8"), ruta, None
    if not meta["documento"]:
        malas = [(numero, linea.strip()) for numero, linea in enumerate(programacion.splitlines(), 1)
                 if linea.strip() and not re.match(r"^\s*\d+\.\d+\.?\s+\S", linea)]
        if malas:
            numero, linea = malas[0]
            raise ValueError(
                "Revisa la línea " + str(numero) + " de tu programación: cada criterio debe empezar "
                "por su código y un espacio, por ejemplo «1.1 Describe…». "
                f"Línea: «{linea[:80]}»"
            )
        criterios = dict(re.findall(r"^\s*(\d+\.\d+)\.?\s+([^\n]+)", programacion, re.M))
        if not criterios:
            raise ValueError("Añade al menos un criterio de tu programación, con su código y texto en una línea.")
        return programacion, referencia + " · Programación del centro aportada por el docente", criterios
    doc = leer_json("curriculos-cam.json")[meta["documento"]]
    criterios = doc["criterios"]
    texto = (f'{meta["materia"]} · {curso_de(grupo)}\n{referencia}\n\n'
             + "\n".join(f"{codigo}. {texto}" for codigo, texto in criterios.items())
             + "\n\nContenidos\n" + doc["contenidos"])
    return texto, referencia, criterios


@lru_cache
def temario(grupo):
    """Propuestas extraídas de títulos y viñetas del currículo local del curso."""
    documento = grupos()[grupo]["documento"]
    if documento == "":
        return []
    if documento is None:
        texto = ficha(grupo)[0].split("## Contenidos", 1)[-1].split("\n## ", 1)[0]
    else:
        texto = leer_json("curriculos-cam.json")[documento]["contenidos"]
    temas = []
    actual = ""
    for linea in texto.splitlines()+["– Fin"]:
        linea = re.sub(r"^.*?\s{3,}(?=[–-] )", "", linea).strip()
        marca = re.match(r"^(?:### +)?(?:[A-Z]\.\s+|[–•x-]\s+|\d+\.\s+)(.+)", linea)
        if marca:
            limpio = " ".join(actual.split()).strip(" .:;–-")
            if len(limpio)>120:
                limpio = re.split(r"[:.;]", limpio)[0].strip()
            if 3 <= len(limpio) <= 120 and not re.search(r"[{}<>|*]", limpio):
                temas.append(limpio)
            actual = marca[1]
        elif actual and linea and not actual.endswith((".",":")) and linea[0].islower():
            actual += " "+linea
    return list(dict.fromkeys(temas))
