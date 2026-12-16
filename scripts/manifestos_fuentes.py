"""Selección en los índices obtenidos por los descargadores del repositorio."""
import csv
from pathlib import Path
import re
from urllib.parse import urlsplit

from curriculos import RAIZ, curso_de, grupos

MEDIOS = {
    "gitlab.com": ("fiquipedia", "/fiquipedia/drive.fiquipedia/-/raw/main/content/home/"),
    "fisquiweb.es": ("fisquiweb", "/Apuntes/"),
    "descargas.intef.es": ("edia", "/cedec/proyectoedia/"),
    "tiendeainfinito.com": ("tiendeainfinito", "/wp-content/uploads/"),
}
NOMBRES = {"edia": "EDIA", "fiquipedia": "FiQuiPedia", "fisquiweb": "FisQuiWeb",
           "tiendeainfinito": "Tiende a infinito"}
MAXIMO = 10 * 1024 * 1024


def candidatos(grupo, sitio):
    fuente, prefijo = MEDIOS[sitio]
    raiz = RAIZ / "fuentes" / fuente
    manifiesto = raiz / "MANIFIESTO.csv"
    if not manifiesto.is_file():
        return
    curso = curso_de(grupo, opcion=False)
    with manifiesto.open(encoding="utf-8-sig", newline="") as archivo:
        for fila in csv.DictReader(archivo):
            url = urlsplit(fila["url"])
            if (url.scheme, url.netloc) != ("https", sitio) or not url.path.startswith(prefijo):
                continue
            licencias = ("CC BY-NC-ND",) if fuente == "tiendeainfinito" else ("CC BY-SA", "CC BY-NC-SA")
            if not fila.get("licencia", "").startswith(licencias):
                continue
            relativa = Path(fila["ruta_local"])
            if relativa.is_absolute() or ".." in relativa.parts:
                continue
            nombre = relativa.stem
            if fuente == "fiquipedia":
                grupo_fq = re.match(r"^FQ([234])-", nombre)
                if not grupo_fq or grupo != f"fisica-quimica/{grupo_fq[1]}eso":
                    continue
                if relativa.suffix.lower() != ".pdf":
                    continue
            elif fuente == "fisquiweb":
                if not grupo.startswith("fisica-quimica/") or fila["curso"] != curso or fila["formato"] != "pdf":
                    continue
            elif fuente == "tiendeainfinito":
                materias = {"Matemáticas": "matematicas", "Física": "fisica-quimica", "Química": "fisica-quimica"}
                if (fila["nivel"] != "ESO" or not grupo.endswith(("eso", "esoA", "esoB"))
                        or materias.get(fila["materia"]) != grupo.split("/")[0]
                        or relativa.suffix.lower() != ".pdf"):
                    continue
                nombre = fila["tema"]
            else:
                if (fila["curso"] != curso or fila["materia"] != grupos()[grupo]["materia"]
                        or relativa.name != "index.html"):
                    continue
                nombre = fila["rea"]
            nombre = re.sub(r"(?<=[A-Za-záéíóú])\d+$", "", nombre)
            temas = re.sub(r"(?<=[a-záéíóú])(?=[A-ZÁÉÍÓÚ])", " ", nombre).replace("_", " ")
            local = raiz / "archivos" / relativa
            yield dict(url=fila["url"], titulo=f"{temas} · {NOMBRES[fuente]}",
                       temas=temas, grupos=[grupo], solo_contraste=fuente == "tiendeainfinito",
                       local=local if local.resolve().is_relative_to((raiz / "archivos").resolve()) else None)
