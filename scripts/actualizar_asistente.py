"""Actualiza el catálogo incrustado sin añadir dependencias al HTML."""
import json
import re
import sys

import yaml

import curriculos

from redaccion import criterios, leer
from validar import DIR_APUNTES, RAIZ, parte_front_matter


def catalogo():
    grupos = []
    for grupo, meta in sorted(curriculos.grupos().items()):
        if curriculos.necesita_programacion(grupo):
            oficiales = {}
        else:
            texto, _, oficiales = curriculos.ficha(grupo)
            if oficiales is None:
                oficiales = criterios(texto, grupo.split("/")[1])
        temas = []
        for ruta in sorted((DIR_APUNTES / grupo).glob("[0-9][0-9]-*.qmd")):
            ficha = yaml.safe_load(parte_front_matter(leer(ruta))[0])
            temas.append(dict(titulo=ficha["title"], saberes=ficha["saberes_basicos"].strip(),
                              codigos=[str(c["codigo"]) for c in ficha["criterios_evaluacion"]
                                       if str(c["codigo"]) in oficiales]))
        grupos.append(dict(materia=meta["materia"], curso=curriculos.curso_de(grupo),
                           etapa=curriculos.nivel_de(grupo)[1], referencia=meta["ley"]+" · "+meta["url"],
                           temas=temas, temario=curriculos.temario(grupo), criterios=oficiales))
    return dict(grupos=grupos, contrato=leer("prompts/redactor.md"))


if __name__ == "__main__":
    ruta = RAIZ / "Crear apuntes.html"
    html = leer(ruta)
    datos = json.dumps(catalogo(), ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    patron = r'(<script id="catalogo" type="application/json">).*?(</script>)'
    nuevo, n = re.subn(patron, lambda m: m[1]+datos+m[2], html, flags=re.S)
    if n != 1:
        sys.exit("Falta el contenedor del catálogo.")
    if "--check" in sys.argv:
        if nuevo != html:
            sys.exit("Ejecuta python scripts/actualizar_asistente.py")
    else:
        ruta.write_text(nuevo, encoding="utf-8")
