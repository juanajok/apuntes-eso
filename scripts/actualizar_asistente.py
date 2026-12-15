"""Actualiza el catálogo incrustado sin añadir dependencias al HTML."""
import json
import re
import sys

import yaml

from redaccion import criterios, leer
from validar import DIR_APUNTES, RAIZ, parte_front_matter


def catalogo():
    grupos = []
    for carpeta in sorted(DIR_APUNTES.glob("*/*eso*")):
        materia, nivel = carpeta.parts[-2:]
        fuentes = leer(f"curriculo/{materia}-{nivel[:4]}.md")
        oficiales = criterios(fuentes, nivel)
        temas = []
        for ruta in sorted(carpeta.glob("[0-9][0-9]-*.qmd")):
            ficha = yaml.safe_load(parte_front_matter(leer(ruta))[0])
            temas.append(dict(titulo=ficha["title"], saberes=ficha["saberes_basicos"].strip(),
                              codigos=[str(c["codigo"]) for c in ficha["criterios_evaluacion"]
                                       if str(c["codigo"]) in oficiales]))
        if temas:
            nombre = "Matemáticas" if materia == "matematicas" else ficha["asignatura"]
            curso = ficha["curso"] + (" " + nivel[-1] if nivel[-1] in "AB" else "")
            grupos.append(dict(materia=nombre, curso=curso, temas=temas, criterios=oficiales))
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
